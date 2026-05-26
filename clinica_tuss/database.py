"""
Camada de acesso ao banco de dados SQLite.

Responsabilidades:
- Criar e migrar o schema
- Popular o banco na primeira execução (seed)
- CRUD de grupos, exames e declarações
- Busca full-text via FTS5
"""

import sqlite3
import unicodedata
from pathlib import Path

from .constants import EXAMES_INICIAIS, DECLARACOES_INICIAIS

SCHEMA_VERSION = 1


# ── Utilitário ────────────────────────────────────────────────────────────────

def normalizar(texto: str) -> str:
    """Remove acentos e converte para maiúsculas — usado no índice de busca."""
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.upper()


# ── Classe principal ──────────────────────────────────────────────────────────

class DB:
    """Gerencia a conexão e todas as operações no banco de dados."""

    def __init__(self, caminho: Path):
        self.conn = sqlite3.connect(str(caminho))
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._migrar()

    # ── Schema e migrações ────────────────────────────────────────────────────

    def _migrar(self) -> None:
        existe = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='meta'"
        ).fetchone()

        if existe is None:
            self._criar_schema()
            self._seed()
        else:
            versao = int(
                self.conn.execute(
                    "SELECT valor FROM meta WHERE chave='schema_version'"
                ).fetchone()[0]
            )
            if versao < SCHEMA_VERSION:
                self._upgrade(versao)

    def _criar_schema(self) -> None:
        self.conn.executescript("""
            CREATE TABLE meta (
                chave TEXT PRIMARY KEY,
                valor TEXT NOT NULL
            );

            CREATE TABLE grupos (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                nome  TEXT    NOT NULL UNIQUE,
                ordem INTEGER NOT NULL DEFAULT 0
            );

            CREATE TABLE exames (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                grupo_id  INTEGER NOT NULL REFERENCES grupos(id) ON DELETE CASCADE,
                codigo    TEXT    NOT NULL,
                nome      TEXT    NOT NULL,
                nome_norm TEXT    NOT NULL,
                ordem     INTEGER NOT NULL DEFAULT 0
            );

            CREATE INDEX idx_exames_grupo ON exames(grupo_id);
            CREATE INDEX idx_exames_norm  ON exames(nome_norm);

            -- Índice full-text sincronizado por triggers
            CREATE VIRTUAL TABLE exames_fts USING fts5(
                codigo,
                nome_norm,
                content='exames',
                content_rowid='id',
                tokenize='unicode61'
            );

            CREATE TRIGGER exames_ai AFTER INSERT ON exames BEGIN
                INSERT INTO exames_fts(rowid, codigo, nome_norm)
                VALUES (new.id, new.codigo, new.nome_norm);
            END;

            CREATE TRIGGER exames_ad AFTER DELETE ON exames BEGIN
                INSERT INTO exames_fts(exames_fts, rowid, codigo, nome_norm)
                VALUES ('delete', old.id, old.codigo, old.nome_norm);
            END;

            CREATE TRIGGER exames_au AFTER UPDATE ON exames BEGIN
                INSERT INTO exames_fts(exames_fts, rowid, codigo, nome_norm)
                VALUES ('delete', old.id, old.codigo, old.nome_norm);
                INSERT INTO exames_fts(rowid, codigo, nome_norm)
                VALUES (new.id, new.codigo, new.nome_norm);
            END;

            CREATE TABLE declaracoes (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo   TEXT NOT NULL UNIQUE,
                template TEXT NOT NULL
            );
        """)
        self.conn.execute(
            "INSERT INTO meta VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),)
        )
        self.conn.commit()

    def _upgrade(self, versao_atual: int) -> None:
        """Ponto de extensão para migrações futuras.

        Exemplo de uso futuro:
            if versao_atual < 2:
                self.conn.execute("ALTER TABLE exames ADD COLUMN ativo INTEGER DEFAULT 1")
        """
        self.conn.execute(
            "UPDATE meta SET valor=? WHERE chave='schema_version'",
            (str(SCHEMA_VERSION),),
        )
        self.conn.commit()

    def _seed(self) -> None:
        """Popula o banco com os dados iniciais."""
        for ordem_g, (grupo, exames) in enumerate(EXAMES_INICIAIS.items()):
            self.conn.execute(
                "INSERT INTO grupos(nome, ordem) VALUES (?, ?)", (grupo, ordem_g)
            )
            grupo_id = self.conn.execute(
                "SELECT id FROM grupos WHERE nome=?", (grupo,)
            ).fetchone()[0]
            for ordem_e, (codigo, nome) in enumerate(exames):
                self.conn.execute(
                    "INSERT INTO exames(grupo_id, codigo, nome, nome_norm, ordem) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (grupo_id, codigo, nome, normalizar(nome), ordem_e),
                )
        for titulo, template in DECLARACOES_INICIAIS:
            self.conn.execute(
                "INSERT INTO declaracoes(titulo, template) VALUES (?, ?)",
                (titulo, template),
            )
        self.conn.commit()

    # ── Grupos ────────────────────────────────────────────────────────────────

    def grupos(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM grupos ORDER BY ordem, nome"
        ).fetchall()

    def adicionar_grupo(self, nome: str) -> int:
        ordem = self.conn.execute(
            "SELECT COALESCE(MAX(ordem), 0) + 1 FROM grupos"
        ).fetchone()[0]
        self.conn.execute(
            "INSERT INTO grupos(nome, ordem) VALUES (?, ?)", (nome, ordem)
        )
        self.conn.commit()
        return self.conn.execute(
            "SELECT id FROM grupos WHERE nome=?", (nome,)
        ).fetchone()[0]

    def renomear_grupo(self, grupo_id: int, novo_nome: str) -> None:
        self.conn.execute(
            "UPDATE grupos SET nome=? WHERE id=?", (novo_nome, grupo_id)
        )
        self.conn.commit()

    def remover_grupo(self, grupo_id: int) -> None:
        self.conn.execute("DELETE FROM grupos WHERE id=?", (grupo_id,))
        self.conn.commit()

    # ── Exames ────────────────────────────────────────────────────────────────

    def exames_do_grupo(self, grupo_id: int) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM exames WHERE grupo_id=? ORDER BY ordem, nome",
            (grupo_id,),
        ).fetchall()

    def todos_exames_agrupados(self) -> dict[str, list[tuple[str, str]]]:
        """Retorna {nome_grupo: [(codigo, nome)]} — formato consumido pela UI."""
        resultado: dict[str, list[tuple[str, str]]] = {}
        for g in self.grupos():
            exames = self.exames_do_grupo(g["id"])
            if exames:
                resultado[g["nome"]] = [(e["codigo"], e["nome"]) for e in exames]
        return resultado

    def buscar_exames(self, termo: str) -> dict[str, list[tuple[str, str]]]:
        """Busca por prefixo no FTS5 (código ou nome normalizado)."""
        norm  = normalizar(termo)
        # FTS5: "termo"* = prefixo exato; termo* = prefixo tokenizado
        query = f'"{norm}"* OR {norm}*'
        rows  = self.conn.execute(
            """
            SELECT e.codigo, e.nome, g.nome AS grupo
              FROM exames_fts
              JOIN exames e ON exames_fts.rowid = e.id
              JOIN grupos  g ON e.grupo_id = g.id
             WHERE exames_fts MATCH ?
             ORDER BY g.ordem, e.ordem
            """,
            (query,),
        ).fetchall()

        resultado: dict[str, list[tuple[str, str]]] = {}
        for r in rows:
            resultado.setdefault(r["grupo"], []).append((r["codigo"], r["nome"]))
        return resultado

    def adicionar_exame(self, grupo_id: int, codigo: str, nome: str) -> None:
        ordem = self.conn.execute(
            "SELECT COALESCE(MAX(ordem), 0) + 1 FROM exames WHERE grupo_id=?",
            (grupo_id,),
        ).fetchone()[0]
        self.conn.execute(
            "INSERT INTO exames(grupo_id, codigo, nome, nome_norm, ordem) "
            "VALUES (?, ?, ?, ?, ?)",
            (grupo_id, codigo, nome, normalizar(nome), ordem),
        )
        self.conn.commit()

    def alterar_exame(
        self, exame_id: int, codigo: str, nome: str, grupo_id: int
    ) -> None:
        self.conn.execute(
            "UPDATE exames SET codigo=?, nome=?, nome_norm=?, grupo_id=? WHERE id=?",
            (codigo, nome, normalizar(nome), grupo_id, exame_id),
        )
        self.conn.commit()

    def remover_exame(self, exame_id: int) -> None:
        self.conn.execute("DELETE FROM exames WHERE id=?", (exame_id,))
        self.conn.commit()

    # ── Declarações ───────────────────────────────────────────────────────────

    def declaracoes(self) -> list[sqlite3.Row]:
        return self.conn.execute(
            "SELECT * FROM declaracoes ORDER BY titulo"
        ).fetchall()

    def adicionar_declaracao(self, titulo: str, template: str) -> None:
        self.conn.execute(
            "INSERT INTO declaracoes(titulo, template) VALUES (?, ?)",
            (titulo, template),
        )
        self.conn.commit()

    def alterar_declaracao(self, decl_id: int, titulo: str, template: str) -> None:
        self.conn.execute(
            "UPDATE declaracoes SET titulo=?, template=? WHERE id=?",
            (titulo, template, decl_id),
        )
        self.conn.commit()

    def remover_declaracao(self, decl_id: int) -> None:
        self.conn.execute("DELETE FROM declaracoes WHERE id=?", (decl_id,))
        self.conn.commit()

    # ── Ciclo de vida ─────────────────────────────────────────────────────────

    def close(self) -> None:
        self.conn.close()
