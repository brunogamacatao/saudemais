"""
Cópia de texto para a área de transferência.

No Windows acessa a WinAPI diretamente via ctypes (sem subprocesso).
No macOS usa pbcopy; no Linux usa xclip.
"""

import subprocess
import sys


def copiar(texto: str) -> bool:
    """Copia *texto* para o clipboard. Retorna True em caso de sucesso."""
    if sys.platform == "win32":
        return _win32(texto)
    elif sys.platform == "darwin":
        return _subprocess(["pbcopy"], texto.encode("utf-8"))
    else:
        return _subprocess(["xclip", "-selection", "clipboard"], texto.encode("utf-8"))


# ── Implementações ────────────────────────────────────────────────────────────

def _win32(texto: str) -> bool:
    """WinAPI via ctypes — zero subprocesso, sem latência."""
    import ctypes
    import ctypes.wintypes  # noqa: F401  (necessário para inicializar tipos)

    CF_UNICODETEXT = 13
    GMEM_MOVEABLE  = 0x0002

    k32 = ctypes.windll.kernel32
    u32 = ctypes.windll.user32

    k32.GlobalAlloc.restype      = ctypes.c_void_p
    k32.GlobalLock.restype       = ctypes.c_void_p
    k32.GlobalFree.restype       = ctypes.c_void_p
    k32.GlobalAlloc.argtypes     = [ctypes.c_uint, ctypes.c_size_t]
    k32.GlobalLock.argtypes      = [ctypes.c_void_p]
    k32.GlobalUnlock.argtypes    = [ctypes.c_void_p]
    k32.GlobalFree.argtypes      = [ctypes.c_void_p]
    u32.OpenClipboard.argtypes   = [ctypes.c_void_p]
    u32.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]

    try:
        encoded = (texto + "\x00").encode("utf-16-le")
        nbytes  = len(encoded)

        h_mem = k32.GlobalAlloc(GMEM_MOVEABLE, nbytes)
        if not h_mem:
            return False

        ptr = k32.GlobalLock(h_mem)
        if not ptr:
            k32.GlobalFree(h_mem)
            return False

        ctypes.memmove(ptr, encoded, nbytes)
        k32.GlobalUnlock(h_mem)

        if not u32.OpenClipboard(None):
            k32.GlobalFree(h_mem)
            return False

        u32.EmptyClipboard()
        u32.SetClipboardData(CF_UNICODETEXT, h_mem)
        u32.CloseClipboard()
        return True

    except Exception:
        return False


def _subprocess(cmd: list[str], data: bytes) -> bool:
    try:
        subprocess.run(cmd, input=data, check=True)
        return True
    except Exception:
        return False
