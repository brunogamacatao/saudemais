"""
Testes unitários para clinica_tuss.ui.tab_exames.

Foco: comportamento do canvas (scroll) durante buscas.

Estratégia: Tkinter exige uma janela raiz para criar widgets, mas não
precisa exibir nada na tela. Usamos `Tk.withdraw()` para manter a janela
oculta e `update_idletasks()` para forçar o processamento do layout sem
entrar no loop de eventos.
"""

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
import tkinter as tk


def _make_db():
    """Banco em memória com seed completo."""
    from clinica_tuss.database import DB
    return DB(Path(":memory:"))


def _make_tab(root, db):
    """Instancia TabExames dentro de um Frame visível para o canvas calcular geometria."""
    from clinica_tuss.ui.tab_exames import TabExames
    tab = TabExames(root, db)
    tab.pack(fill="both", expand=True)
    root.update_idletasks()
    return tab


class TestScrollReset(unittest.TestCase):
    """
    Verifica que o canvas volta ao topo (yview == 0.0) sempre que
    uma nova busca é executada, independente da posição anterior.
    """

    @classmethod
    def setUpClass(cls):
        """Cria uma janela Tk oculta compartilhada por todos os testes da classe."""
        cls.root = tk.Tk()
        cls.root.withdraw()   # sem janela visível na tela

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.db  = _make_db()
        self.tab = _make_tab(self.root, self.db)

    def tearDown(self):
        self.tab.destroy()
        self.db.close()

    # ── helpers ──────────────────────────────────────────────────────────────

    def _scroll_down(self):
        """Simula o usuário descendo o scroll para o final da lista."""
        self.tab._canvas.yview_moveto(1.0)
        self.root.update_idletasks()

    def _posicao_scroll(self) -> float:
        """Retorna a fração do topo visível do canvas (0.0 = início, 1.0 = fim)."""
        return self.tab._canvas.yview()[0]

    def _buscar(self, termo: str):
        """Dispara uma busca e aguarda o processamento."""
        self.tab.busca_var.set(termo)
        # aplica o filtro diretamente (sem aguardar o debounce de 80ms)
        self.tab.aplicar_filtro()
        self.root.update_idletasks()

    # ── testes ────────────────────────────────────────────────────────────────

    def test_scroll_volta_ao_topo_apos_busca(self):
        """
        BUG REPORT: slider não volta ao topo após uma busca.

        Pré-condição : canvas deslocado para baixo
        Ação         : busca que retorna poucos resultados
        Esperado     : canvas volta para yview == 0.0
        """
        self._scroll_down()
        self.assertGreater(
            self._posicao_scroll(), 0.0,
            "Pré-condição falhou: canvas deveria estar deslocado antes da busca",
        )

        self._buscar("tsh")   # retorna poucos resultados

        self.assertAlmostEqual(
            self._posicao_scroll(), 0.0, places=2,
            msg="Canvas deveria voltar ao topo após a busca, mas permaneceu deslocado",
        )

    def test_scroll_volta_ao_topo_apos_limpar_busca(self):
        """
        Complementar: limpar o campo de busca (exibir todos os exames)
        também deve voltar ao topo.
        """
        self._buscar("tsh")
        self._scroll_down()

        self._buscar("")   # limpa — exibe lista completa

        self.assertAlmostEqual(
            self._posicao_scroll(), 0.0, places=2,
            msg="Canvas deveria voltar ao topo ao limpar a busca",
        )

    def test_scroll_volta_ao_topo_em_buscas_consecutivas(self):
        """
        Buscas consecutivas diferentes devem sempre resetar o scroll,
        mesmo que o usuário role entre elas.
        """
        buscas = ["hemo", "tsh", "vit", "psa"]
        for termo in buscas:
            self._buscar(termo)
            self._scroll_down()
            self._buscar(termo + "x")   # sem resultado — lista vazia
            self.assertAlmostEqual(
                self._posicao_scroll(), 0.0, places=2,
                msg=f"Canvas não voltou ao topo após buscar '{termo}x'",
            )

    def test_scroll_volta_ao_topo_quando_busca_sem_resultado(self):
        """
        Mesmo quando a busca não retorna nenhum exame, o canvas
        deve estar no topo (exibindo a mensagem 'Nenhum exame encontrado').
        """
        self._scroll_down()
        self._buscar("xyzxyzxyz")

        self.assertAlmostEqual(
            self._posicao_scroll(), 0.0, places=2,
            msg="Canvas deveria estar no topo mesmo sem resultados",
        )

    def test_scroll_comeca_no_topo_na_inicializacao(self):
        """
        Regressão: ao abrir o app (sem nenhuma busca),
        o canvas deve começar no topo.
        """
        self.assertAlmostEqual(
            self._posicao_scroll(), 0.0, places=2,
            msg="Canvas deveria iniciar no topo",
        )


class TestScrollNaoRegressaoFuncionalidade(unittest.TestCase):
    """
    Garante que o fix do scroll não quebra a funcionalidade de busca.
    """

    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        self.db  = _make_db()
        self.tab = _make_tab(self.root, self.db)

    def tearDown(self):
        self.tab.destroy()
        self.db.close()

    def _buscar(self, termo: str):
        self.tab.busca_var.set(termo)
        self.tab.aplicar_filtro()
        self.root.update_idletasks()

    def _widgets_visiveis(self) -> list[str]:
        """Retorna os textos dos Labels visíveis no frame da lista."""
        textos = []
        for widget in self.tab._frame_lista.winfo_children():
            for filho in widget.winfo_children():
                if isinstance(filho, tk.Label) and filho.cget("text"):
                    textos.append(filho.cget("text"))
        return textos

    def test_resultados_continuam_corretos_apos_fix(self):
        """Busca retorna os exames esperados mesmo com o reset de scroll."""
        self._buscar("tsh")
        textos = self._widgets_visiveis()
        self.assertTrue(
            any("40316521" in t for t in textos),
            "Código do TSH deveria aparecer nos resultados",
        )

    def test_lista_completa_exibida_sem_busca(self):
        """Sem termo de busca, todos os grupos devem ser renderizados."""
        self._buscar("")
        # Conta Labels com cor de cabeçalho de grupo (ACCENT2 = #7eb8f7)
        cabecalhos = [
            filho
            for w in self.tab._frame_lista.winfo_children()
            if isinstance(w, tk.Frame)
            for filho in w.winfo_children()
            if isinstance(filho, tk.Label) and filho.cget("foreground") == "#7eb8f7"
        ]
        self.assertGreater(
            len(cabecalhos), 0,
            "Pelo menos um cabeçalho de grupo deveria ser visível",
        )


if __name__ == "__main__":
    unittest.main()
