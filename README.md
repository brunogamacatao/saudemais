# ⚕ Clínica TUSS

Aplicativo desktop para **telemedicina**: consulta rápida de códigos TUSS e geração de declarações médicas.

Desenvolvido em Python puro com Tkinter e SQLite — **zero dependências externas em runtime**.

---

## Funcionalidades

| Aba | Funcionalidade |
|-----|---------------|
| **Exames** | Busca em tempo real por nome ou código TUSS; clique copia o código para o clipboard instantaneamente |
| **Declaração** | Seleciona um modelo, preenche nome/CPF e copia o texto formatado com data e hora |
| **Configurações** | Adiciona, edita e remove exames (por grupo) e modelos de declaração |

- Janela posicionada na metade direita da tela (ideal para uso ao lado do sistema de telemedicina)
- Posição e tamanho da janela são salvos automaticamente entre sessões
- Banco de dados local em `%APPDATA%\ClinicaTUSS\dados.db` (Windows) — seus dados nunca saem do computador

---

## Pré-requisitos

- **Python 3.11+**
- Tkinter (incluso no instalador oficial do Python para Windows; no Linux: `sudo apt install python3-tk`)
- Sem dependências externas de runtime (`tkinter`, `sqlite3` e `ctypes` são stdlib)

---

## Instalação para desenvolvimento

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/clinica-tuss.git
cd clinica-tuss

# (Opcional) crie um ambiente virtual
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux

# Instale dependências de desenvolvimento
pip install -e ".[dev]"

# Execute
python main.py
```

---

## Executar os testes

```bash
# Windows
scripts\run_tests.bat

# macOS / Linux
chmod +x scripts/run_tests.sh
./scripts/run_tests.sh

# Ou diretamente
python -m pytest tests/ -v
```

Os testes usam banco em memória (`:memory:`) — nenhum arquivo é criado no disco.

---

## Gerar o executável (.exe)

### Windows

```bat
scripts\build_windows.bat
```

O arquivo `dist\ClinicaTUSS.exe` pode ser copiado para qualquer computador Windows sem instalar Python.

### macOS / Linux

```bash
chmod +x scripts/build_unix.sh
./scripts/build_unix.sh
```

### Tela de splash (opcional)

O PyInstaller suporta uma tela de carregamento exibida enquanto o executável descomprime e inicia.
Para gerar um splash placeholder:

```bash
pip install pillow
python clinica_tuss/assets/splash_generator.py
```

Substitua `clinica_tuss/assets/splash.png` pela arte final antes de buildar.
O ícone do executável fica em `clinica_tuss/assets/icon.ico` (Windows) ou `icon.png` (Unix).

> **Sem splash?** Remova a flag `--splash` do script de build correspondente.

---

## Estrutura do projeto

```
clinica-tuss/
├── main.py                        # Ponto de entrada
├── pyproject.toml                 # Metadados e dependências
├── .gitignore
├── README.md
│
├── clinica_tuss/                  # Pacote principal
│   ├── __init__.py
│   ├── __main__.py                # Permite: python -m clinica_tuss
│   ├── constants.py               # Cores, fontes e dados de seed
│   ├── config.py                  # AppData / config.json
│   ├── database.py                # SQLite + FTS5 (toda lógica de dados)
│   ├── clipboard.py               # Cópia para área de transferência (WinAPI / pbcopy / xclip)
│   │
│   ├── ui/                        # Interface gráfica (Tkinter)
│   │   ├── __init__.py
│   │   ├── app.py                 # Janela principal
│   │   ├── styles.py              # Estilos ttk centralizados
│   │   ├── tab_exames.py          # Aba de busca e cópia de códigos
│   │   ├── tab_declaracao.py      # Aba de geração de declarações
│   │   ├── tab_config.py          # Aba de configurações (CRUD)
│   │   └── dialogs.py             # Diálogos modais (exame, declaração)
│   │
│   └── assets/                    # Ícones e splash
│       ├── icon.ico               # Ícone Windows
│       ├── icon.png               # Ícone Unix
│       ├── splash.png             # Tela de carregamento
│       └── splash_generator.py    # Script para gerar splash placeholder
│
├── tests/
│   ├── __init__.py
│   ├── test_database.py           # Testes da camada de dados (36 casos)
│   └── test_clipboard.py          # Testes do clipboard com mocks
│
└── scripts/
    ├── build_windows.bat          # Build do .exe no Windows
    ├── build_unix.sh              # Build do binário no macOS/Linux
    ├── run_tests.bat              # Roda os testes no Windows
    └── run_tests.sh               # Roda os testes no Unix
```

---

## Banco de dados

O SQLite é criado automaticamente na primeira execução em:

| Sistema | Caminho |
|---------|---------|
| Windows | `%APPDATA%\ClinicaTUSS\dados.db` |
| macOS   | `~/Library/Application Support/ClinicaTUSS/dados.db` |
| Linux   | `~/.config/ClinicaTUSS/dados.db` |

### Schema resumido

```
grupos       (id, nome, ordem)
exames       (id, grupo_id → grupos, codigo, nome, nome_norm, ordem)
exames_fts   virtual FTS5 — sincronizada por triggers automáticos
declaracoes  (id, titulo, template)
meta         (chave, valor)  ← guarda versão do schema para migrações
```

### Adicionar uma migração futura

Em `database.py`, método `_upgrade`:

```python
def _upgrade(self, versao_atual: int) -> None:
    if versao_atual < 2:
        self.conn.execute("ALTER TABLE exames ADD COLUMN ativo INTEGER DEFAULT 1")
    # ...
    self.conn.execute("UPDATE meta SET valor=? WHERE chave='schema_version'", ("2",))
    self.conn.commit()
```

Incremente também `SCHEMA_VERSION = 2` no topo do arquivo.

---

## Placeholders das declarações

| Placeholder | Substituído por |
|-------------|----------------|
| `$NOME`     | Nome do paciente |
| `$CPF`      | CPF do paciente |
| `$DIA`      | Data do atendimento (`dd/mm/aaaa`) |
| `$HORA`     | Hora do atendimento (`HH:MM`) |

---

## Licença

MIT — veja [LICENSE](LICENSE) para detalhes.
