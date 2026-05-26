"""
Gerenciamento de configuração do usuário (config.json).

Responsabilidades:
- Resolver o diretório de dados da aplicação (AppData / ~/.config)
- Ler e gravar preferências como posição e tamanho da janela
"""

import json
import sys
from pathlib import Path


def app_dir() -> Path:
    """Retorna (e cria se necessário) o diretório de dados da aplicação."""
    if sys.platform == "win32":
        base = Path.home() / "AppData" / "Roaming"
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path.home() / ".config"
    folder = base / "ClinicaTUSS"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def config_path() -> Path:
    return app_dir() / "config.json"


def db_path() -> Path:
    return app_dir() / "dados.db"


def carregar() -> dict:
    """Lê config.json; retorna {} em caso de erro ou arquivo ausente."""
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except Exception:
        return {}


def salvar(dados: dict) -> None:
    """Grava dados em config.json silenciosamente."""
    try:
        config_path().write_text(json.dumps(dados, indent=2), encoding="utf-8")
    except Exception:
        pass
