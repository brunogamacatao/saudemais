"""
Testes unitários para clinica_tuss.clipboard.

Não acessa o clipboard real — usa mocks para verificar
qual função/comando seria chamado em cada plataforma.
"""

import sys
import unittest
from unittest.mock import MagicMock, patch, call


class TestClipboardWindows(unittest.TestCase):
    """Testa o caminho win32 via ctypes mockado."""

    def _run_win32(self, texto: str) -> bool:
        """Executa _win32() com ctypes completamente mockado."""
        mock_k32 = MagicMock()
        mock_u32 = MagicMock()

        # GlobalAlloc retorna handle não-nulo
        mock_k32.GlobalAlloc.return_value = 0xDEADBEEF
        # GlobalLock retorna ponteiro não-nulo
        mock_k32.GlobalLock.return_value  = 0xCAFEBABE
        # OpenClipboard bem-sucedido
        mock_u32.OpenClipboard.return_value = 1

        mock_windll = MagicMock()
        mock_windll.kernel32 = mock_k32
        mock_windll.user32   = mock_u32

        import ctypes
        with patch("ctypes.windll", mock_windll, create=True), \
             patch("ctypes.memmove"):
            from clinica_tuss.clipboard import _win32
            return _win32(texto)

    def test_retorna_true_em_sucesso(self):
        resultado = self._run_win32("Hemograma")
        self.assertTrue(resultado)

    def test_retorna_false_se_global_alloc_falha(self):
        mock_k32 = MagicMock()
        mock_u32 = MagicMock()
        mock_k32.GlobalAlloc.return_value = 0   # falha

        mock_windll = MagicMock()
        mock_windll.kernel32 = mock_k32
        mock_windll.user32   = mock_u32

        import ctypes
        with patch("ctypes.windll", mock_windll, create=True):
            from clinica_tuss.clipboard import _win32
            resultado = _win32("teste")
        self.assertFalse(resultado)

    def test_retorna_false_se_global_lock_falha(self):
        mock_k32 = MagicMock()
        mock_u32 = MagicMock()
        mock_k32.GlobalAlloc.return_value = 0xDEADBEEF
        mock_k32.GlobalLock.return_value  = 0  # falha

        mock_windll = MagicMock()
        mock_windll.kernel32 = mock_k32
        mock_windll.user32   = mock_u32

        import ctypes
        with patch("ctypes.windll", mock_windll, create=True):
            from clinica_tuss.clipboard import _win32
            resultado = _win32("teste")
        self.assertFalse(resultado)

    def test_retorna_false_se_open_clipboard_falha(self):
        mock_k32 = MagicMock()
        mock_u32 = MagicMock()
        mock_k32.GlobalAlloc.return_value  = 0xDEADBEEF
        mock_k32.GlobalLock.return_value   = 0xCAFEBABE
        mock_u32.OpenClipboard.return_value = 0  # falha

        mock_windll = MagicMock()
        mock_windll.kernel32 = mock_k32
        mock_windll.user32   = mock_u32

        import ctypes
        with patch("ctypes.windll", mock_windll, create=True), \
             patch("ctypes.memmove"):
            from clinica_tuss.clipboard import _win32
            resultado = _win32("teste")
        self.assertFalse(resultado)


class TestClipboardSubprocess(unittest.TestCase):
    """Testa _subprocess (macOS / Linux)."""

    def test_retorna_true_em_sucesso(self):
        with patch("subprocess.run") as mock_run:
            mock_run.return_value = MagicMock(returncode=0)
            from clinica_tuss.clipboard import _subprocess
            resultado = _subprocess(["pbcopy"], b"teste")
        self.assertTrue(resultado)
        mock_run.assert_called_once_with(["pbcopy"], input=b"teste", check=True)

    def test_retorna_false_em_excecao(self):
        with patch("subprocess.run", side_effect=FileNotFoundError("pbcopy not found")):
            from clinica_tuss.clipboard import _subprocess
            resultado = _subprocess(["pbcopy"], b"teste")
        self.assertFalse(resultado)


class TestCopiarRoteamento(unittest.TestCase):
    """Testa se copiar() chama a função correta por plataforma."""

    def test_windows_chama_win32(self):
        with patch("sys.platform", "win32"), \
             patch("clinica_tuss.clipboard._win32", return_value=True) as mock_fn:
            from clinica_tuss import clipboard
            clipboard.copiar("teste")
            mock_fn.assert_called_once_with("teste")

    def test_macos_chama_pbcopy(self):
        with patch("sys.platform", "darwin"), \
             patch("clinica_tuss.clipboard._subprocess", return_value=True) as mock_fn:
            from clinica_tuss import clipboard
            clipboard.copiar("teste")
            mock_fn.assert_called_once_with(["pbcopy"], "teste".encode("utf-8"))

    def test_linux_chama_xclip(self):
        with patch("sys.platform", "linux"), \
             patch("clinica_tuss.clipboard._subprocess", return_value=True) as mock_fn:
            from clinica_tuss import clipboard
            clipboard.copiar("teste")
            mock_fn.assert_called_once_with(
                ["xclip", "-selection", "clipboard"], "teste".encode("utf-8")
            )


if __name__ == "__main__":
    unittest.main()
