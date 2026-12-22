"""
Busca de procedimentos na terminologia TUSS (tabela 22) via API pública da ANS.

A ANS expõe a TUSS no Open Concept Lab (OCL). Não requer autenticação.
Somente stdlib; as funções aqui são bloqueantes — chame-as fora da thread da UI.
"""

import json
import urllib.error
import urllib.parse
import urllib.request

from .database import normalizar

BASE_URL    = "https://consulta-ocl.apps.sa-1a.mendixcloud.com/rest/oclservice/ANS/concepts"
TABELA_PROC = "tuss-22"          # Procedimentos e eventos em saúde
MAX_PAGINAS = 5
TIMEOUT     = 10


class TussOnlineError(Exception):
    """Falha de rede ou resposta inválida ao consultar a ANS."""


def _pagina(termo: str, pagina: int) -> list[dict]:
    qs  = urllib.parse.urlencode({"page": pagina, "q": termo})
    url = f"{BASE_URL}/{TABELA_PROC}?{qs}"
    req = urllib.request.Request(url, headers={"User-Agent": "ClinicaTUSS"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        raise TussOnlineError(str(exc)) from exc
    if not isinstance(dados, list):
        raise TussOnlineError("resposta inesperada da API")
    return dados


def buscar(termo: str) -> list[tuple[str, str]]:
    """Retorna [(codigo, nome)] de procedimentos vigentes que casam com o termo.

    A API só aceita um trecho contínuo; com várias palavras consultamos pela
    mais longa e filtramos localmente por todas (sem acentos/maiúsculas).
    """
    palavras = [p for p in normalizar(termo).split() if p]
    if not palavras:
        return []
    consulta = max(palavras, key=len)

    resultado: list[tuple[str, str]] = []
    vistos: set[str] = set()
    for pagina in range(1, MAX_PAGINAS + 1):
        itens = _pagina(consulta, pagina)
        if not itens:
            break
        for it in itens:
            codigo = str(it.get("id", "")).strip()
            nome   = str(it.get("display_name", "")).strip()
            vigente = (it.get("extras") or {}).get("fim_vigencia", "-") in ("-", "", None)
            if not codigo or not nome or not vigente or codigo in vistos:
                continue
            nome_norm = normalizar(nome)
            if all(p in nome_norm or p in codigo for p in palavras):
                vistos.add(codigo)
                resultado.append((codigo, nome))
    return resultado
