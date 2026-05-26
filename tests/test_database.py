"""
Testes unitários para clinica_tuss.database.

Usa banco em memória (:memory:) para que cada teste seja isolado
e não deixe arquivos no sistema de arquivos.
"""

import sqlite3
import unittest
from pathlib import Path
from unittest.mock import patch

# Aponta o DB para :memory: antes de importar
_MEMORY = Path(":memory:")

from clinica_tuss.database import DB, normalizar


def _make_db() -> DB:
    """Cria um banco em memória com seed completo."""
    return DB(Path(":memory:"))


class TestNormalizar(unittest.TestCase):
    def test_remove_acento(self):
        self.assertEqual(normalizar("Hemoglobina Glicada"), "HEMOGLOBINA GLICADA")

    def test_maiusculo(self):
        self.assertEqual(normalizar("tsh"), "TSH")

    def test_cedilha(self):
        self.assertEqual(normalizar("Urocultura"), "UROCULTURA")

    def test_string_vazia(self):
        self.assertEqual(normalizar(""), "")

    def test_caracteres_especiais_mantidos(self):
        # sinais que não são acentos devem ser preservados
        self.assertIn("+", normalizar("Ca+"))


class TestSeed(unittest.TestCase):
    def setUp(self):
        self.db = _make_db()

    def tearDown(self):
        self.db.close()

    def test_grupos_carregados(self):
        grupos = self.db.grupos()
        self.assertGreater(len(grupos), 0)

    def test_exames_carregados(self):
        agrupados = self.db.todos_exames_agrupados()
        self.assertGreater(len(agrupados), 0)
        # verifica que nenhum grupo está vazio
        for nome_grupo, exames in agrupados.items():
            self.assertGreater(len(exames), 0, f"Grupo {nome_grupo!r} está vazio")

    def test_declaracoes_carregadas(self):
        decls = self.db.declaracoes()
        self.assertGreater(len(decls), 0)

    def test_schema_version(self):
        versao = self.db.conn.execute(
            "SELECT valor FROM meta WHERE chave='schema_version'"
        ).fetchone()[0]
        self.assertEqual(versao, "1")

    def test_hemograma_presente(self):
        agrupado = self.db.todos_exames_agrupados()
        codigos = [cod for exames in agrupado.values() for cod, _ in exames]
        self.assertIn("40304361", codigos)


class TestGrupos(unittest.TestCase):
    def setUp(self):
        self.db = _make_db()

    def tearDown(self):
        self.db.close()

    def test_adicionar_grupo(self):
        n_antes = len(self.db.grupos())
        self.db.adicionar_grupo("Novo Grupo Teste")
        self.assertEqual(len(self.db.grupos()), n_antes + 1)

    def test_adicionar_grupo_retorna_id(self):
        grupo_id = self.db.adicionar_grupo("Grupo ID Teste")
        self.assertIsInstance(grupo_id, int)
        self.assertGreater(grupo_id, 0)

    def test_renomear_grupo(self):
        grupo_id = self.db.adicionar_grupo("Nome Antigo")
        self.db.renomear_grupo(grupo_id, "Nome Novo")
        nomes = [g["nome"] for g in self.db.grupos()]
        self.assertIn("Nome Novo", nomes)
        self.assertNotIn("Nome Antigo", nomes)

    def test_remover_grupo(self):
        grupo_id = self.db.adicionar_grupo("Grupo Para Remover")
        self.db.remover_grupo(grupo_id)
        nomes = [g["nome"] for g in self.db.grupos()]
        self.assertNotIn("Grupo Para Remover", nomes)

    def test_remover_grupo_em_cascata_remove_exames(self):
        grupo_id = self.db.adicionar_grupo("Grupo Cascata")
        self.db.adicionar_exame(grupo_id, "99999999", "Exame Cascata")
        self.db.remover_grupo(grupo_id)
        # exame não deve mais existir
        row = self.db.conn.execute(
            "SELECT * FROM exames WHERE codigo='99999999'"
        ).fetchone()
        self.assertIsNone(row)

    def test_grupo_nome_unico(self):
        self.db.adicionar_grupo("Grupo Unico")
        with self.assertRaises(Exception):
            self.db.adicionar_grupo("Grupo Unico")


class TestExames(unittest.TestCase):
    def setUp(self):
        self.db = _make_db()
        self.grupo_id = self.db.adicionar_grupo("Grupo Teste")

    def tearDown(self):
        self.db.close()

    def test_adicionar_exame(self):
        self.db.adicionar_exame(self.grupo_id, "11111111", "Exame Alpha")
        exames = self.db.exames_do_grupo(self.grupo_id)
        codigos = [e["codigo"] for e in exames]
        self.assertIn("11111111", codigos)

    def test_nome_norm_gerado(self):
        self.db.adicionar_exame(self.grupo_id, "22222222", "Ácido Úrico")
        row = self.db.conn.execute(
            "SELECT nome_norm FROM exames WHERE codigo='22222222'"
        ).fetchone()
        self.assertEqual(row["nome_norm"], "ACIDO URICO")

    def test_alterar_exame(self):
        self.db.adicionar_exame(self.grupo_id, "33333333", "Nome Original")
        exame_id = self.db.conn.execute(
            "SELECT id FROM exames WHERE codigo='33333333'"
        ).fetchone()[0]
        self.db.alterar_exame(exame_id, "33333334", "Nome Alterado", self.grupo_id)
        row = self.db.conn.execute(
            "SELECT * FROM exames WHERE id=?", (exame_id,)
        ).fetchone()
        self.assertEqual(row["codigo"], "33333334")
        self.assertEqual(row["nome"], "Nome Alterado")
        self.assertEqual(row["nome_norm"], "NOME ALTERADO")

    def test_remover_exame(self):
        self.db.adicionar_exame(self.grupo_id, "44444444", "Exame Para Remover")
        exame_id = self.db.conn.execute(
            "SELECT id FROM exames WHERE codigo='44444444'"
        ).fetchone()[0]
        self.db.remover_exame(exame_id)
        row = self.db.conn.execute(
            "SELECT * FROM exames WHERE id=?", (exame_id,)
        ).fetchone()
        self.assertIsNone(row)

    def test_ordem_incrementa(self):
        self.db.adicionar_exame(self.grupo_id, "55555551", "Alpha")
        self.db.adicionar_exame(self.grupo_id, "55555552", "Beta")
        exames = self.db.exames_do_grupo(self.grupo_id)
        ordens = [e["ordem"] for e in exames]
        self.assertEqual(ordens, sorted(ordens))


class TestBusca(unittest.TestCase):
    def setUp(self):
        self.db = _make_db()

    def tearDown(self):
        self.db.close()

    def test_busca_por_nome_parcial(self):
        resultado = self.db.buscar_exames("hemo")
        codigos = [c for exames in resultado.values() for c, _ in exames]
        self.assertIn("40304361", codigos)  # Hemograma

    def test_busca_por_codigo(self):
        resultado = self.db.buscar_exames("40304361")
        codigos = [c for exames in resultado.values() for c, _ in exames]
        self.assertIn("40304361", codigos)

    def test_busca_sem_acento(self):
        # digitar "hemoglobina" deve encontrar "Hemoglobina Glicada"
        resultado = self.db.buscar_exames("hemoglobina")
        codigos = [c for exames in resultado.values() for c, _ in exames]
        self.assertIn("40302733", codigos)

    def test_busca_maiusculo_minusculo(self):
        resultado_min = self.db.buscar_exames("tsh")
        resultado_mai = self.db.buscar_exames("TSH")
        self.assertEqual(resultado_min, resultado_mai)

    def test_busca_sem_resultado(self):
        resultado = self.db.buscar_exames("xyzxyzxyz")
        self.assertEqual(resultado, {})

    def test_busca_retorna_agrupado(self):
        resultado = self.db.buscar_exames("tsh")
        # resultado deve ser dict de listas de tuplas
        for grupo, exames in resultado.items():
            self.assertIsInstance(grupo, str)
            for item in exames:
                self.assertIsInstance(item, tuple)
                self.assertEqual(len(item), 2)

    def test_fts_atualiza_apos_adicionar(self):
        grupo_id = self.db.adicionar_grupo("Grupo FTS")
        self.db.adicionar_exame(grupo_id, "77777777", "Exame Especial FTS")
        resultado = self.db.buscar_exames("especial")
        codigos = [c for exames in resultado.values() for c, _ in exames]
        self.assertIn("77777777", codigos)

    def test_fts_atualiza_apos_remover(self):
        grupo_id = self.db.adicionar_grupo("Grupo FTS Remove")
        self.db.adicionar_exame(grupo_id, "88888888", "Exame Removivel")
        exame_id = self.db.conn.execute(
            "SELECT id FROM exames WHERE codigo='88888888'"
        ).fetchone()[0]
        self.db.remover_exame(exame_id)
        resultado = self.db.buscar_exames("removivel")
        codigos = [c for exames in resultado.values() for c, _ in exames]
        self.assertNotIn("88888888", codigos)


class TestDeclaracoes(unittest.TestCase):
    def setUp(self):
        self.db = _make_db()

    def tearDown(self):
        self.db.close()

    def test_declaracao_seed_presente(self):
        decls = self.db.declaracoes()
        titulos = [d["titulo"] for d in decls]
        self.assertIn("Boa Saúde Física e Mental", titulos)

    def test_adicionar_declaracao(self):
        n_antes = len(self.db.declaracoes())
        self.db.adicionar_declaracao("Atestado Teste", "Declaro que $NOME...")
        self.assertEqual(len(self.db.declaracoes()), n_antes + 1)

    def test_alterar_declaracao(self):
        self.db.adicionar_declaracao("Decl Original", "Template original")
        decl_id = self.db.conn.execute(
            "SELECT id FROM declaracoes WHERE titulo='Decl Original'"
        ).fetchone()[0]
        self.db.alterar_declaracao(decl_id, "Decl Alterada", "Template novo")
        row = self.db.conn.execute(
            "SELECT * FROM declaracoes WHERE id=?", (decl_id,)
        ).fetchone()
        self.assertEqual(row["titulo"],   "Decl Alterada")
        self.assertEqual(row["template"], "Template novo")

    def test_remover_declaracao(self):
        self.db.adicionar_declaracao("Decl Remover", "...")
        decl_id = self.db.conn.execute(
            "SELECT id FROM declaracoes WHERE titulo='Decl Remover'"
        ).fetchone()[0]
        self.db.remover_declaracao(decl_id)
        row = self.db.conn.execute(
            "SELECT * FROM declaracoes WHERE id=?", (decl_id,)
        ).fetchone()
        self.assertIsNone(row)

    def test_titulo_unico(self):
        self.db.adicionar_declaracao("Titulo Unico", "...")
        with self.assertRaises(Exception):
            self.db.adicionar_declaracao("Titulo Unico", "outro")

    def test_template_com_placeholders(self):
        template = "Atendo $NOME, CPF $CPF, em $DIA às $HORA."
        self.db.adicionar_declaracao("Com Placeholders", template)
        row = self.db.conn.execute(
            "SELECT template FROM declaracoes WHERE titulo='Com Placeholders'"
        ).fetchone()
        self.assertEqual(row["template"], template)


class TestConfig(unittest.TestCase):
    """Testes do módulo config (sem tocar no sistema de arquivos real)."""

    def test_carregar_retorna_dict_vazio_sem_arquivo(self):
        from clinica_tuss import config
        with patch.object(config, "config_path") as mock_path:
            mock_path.return_value = Path("/nao/existe/config.json")
            resultado = config.carregar()
        self.assertEqual(resultado, {})

    def test_salvar_e_carregar(self):
        import tempfile, json
        from clinica_tuss import config
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            tmp = Path(f.name)
        try:
            with patch.object(config, "config_path", return_value=tmp):
                config.salvar({"x": 100, "y": 200})
                resultado = config.carregar()
            self.assertEqual(resultado["x"], 100)
            self.assertEqual(resultado["y"], 200)
        finally:
            tmp.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
