"""
Testes de clinica_tuss.ui.tab_exames: a busca NÃO filtra a lista; ela
destaca grupos/exames que casam e rola até o primeiro (grupo tem prioridade).

Tk exige uma raiz, mas ela fica oculta (withdraw) e usamos update_idletasks().
"""

import unittest
from pathlib import Path
import tkinter as tk

from clinica_tuss.constants import MATCH


def _make_db():
    from clinica_tuss.database import DB
    return DB(Path(":memory:"))


class _Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.geometry("420x300")   # janela baixa: a lista precisa rolar
        cls.root.withdraw()

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def setUp(self):
        from clinica_tuss.ui.tab_exames import TabExames
        self.db  = _make_db()
        self.tab = TabExames(self.root, self.db)
        self.tab.pack(fill="both", expand=True)
        self.root.update_idletasks()
        self.total_rows = sum(len(g["rows"]) for g in self.tab._grupos_ui)

    def tearDown(self):
        self.tab.destroy()
        self.db.close()

    def buscar(self, termo: str):
        self.tab.busca_var.set(termo)
        self.tab.aplicar_filtro()
        self.root.update_idletasks()

    def topo(self) -> float:
        return self.tab._canvas.yview()[0]

    def rows_visiveis(self) -> int:
        return sum(
            1 for g in self.tab._grupos_ui for r in g["rows"]
            if r["frame"].winfo_manager()
        )

    def grupo(self, nome: str) -> dict:
        return next(g for g in self.tab._grupos_ui if g["lbl"].cget("text") == nome.upper())


class TestBuscaPorGrupo(_Base):
    def test_rola_ate_o_grupo_e_destaca(self):
        self.buscar("ists")
        g = self.grupo("ISTs")
        self.assertEqual(self.tab._alvos, [g])
        self.assertEqual(g["lbl"].cget("bg"), MATCH)
        self.assertGreater(self.topo(), 0.0)

    def test_lista_nao_e_filtrada(self):
        self.buscar("ists")
        self.assertEqual(self.rows_visiveis(), self.total_rows)

    def test_grupo_tem_prioridade_sobre_exame(self):
        # "tsh" casa o grupo "TSH / T4" e o exame TSH: o alvo é só o grupo,
        # mas o exame também fica destacado
        self.buscar("tsh")
        self.assertEqual(self.tab._alvos, [self.grupo("TSH / T4")])
        self.assertTrue(any(
            r["bg"] == MATCH for r in self.grupo("TSH / T4")["rows"]
        ))


class TestBuscaPorExame(_Base):
    def test_destaca_so_o_exame_e_nao_remove_nada(self):
        self.buscar("hemograma")
        alvos = self.tab._alvos
        self.assertTrue(alvos)
        self.assertTrue(all("lbl_nome" in a for a in alvos))
        self.assertTrue(all(a["bg"] == MATCH for a in alvos))
        destacadas = [r for g in self.tab._grupos_ui for r in g["rows"] if r["bg"] == MATCH]
        self.assertEqual(len(destacadas), len(alvos))
        self.assertEqual(self.rows_visiveis(), self.total_rows)

    def test_busca_por_codigo(self):
        self.buscar("40316521")
        self.assertTrue(any(a["codigo"] == "40316521" for a in self.tab._alvos))

    def test_sem_acento_e_caixa(self):
        self.buscar("TORAX")
        self.assertTrue(any("Tórax" in a["nome"] for a in self.tab._alvos))


class TestNavegacao(_Base):
    def test_enter_cicla_e_contador(self):
        self.buscar("anti")
        n = len(self.tab._alvos)
        self.assertGreater(n, 1)
        self.assertEqual(self.tab._lbl_contador.cget("text"), f"1/{n}")
        self.tab._navegar(1)
        self.assertEqual(self.tab._idx, 1 % n)
        self.tab._navegar(-1)
        self.assertEqual(self.tab._idx, 0)
        self.tab._navegar(-1)
        self.assertEqual(self.tab._idx, n - 1)

    def test_navegar_sem_alvos_nao_quebra(self):
        self.buscar("xyzxyz")
        self.tab._navegar(1)
        self.assertEqual(self.tab._lbl_contador.cget("text"), "")


class TestLimparEBotaoOnline(_Base):
    def test_limpar_remove_destaques_e_volta_ao_topo(self):
        self.buscar("ists")
        self.buscar("")
        self.assertEqual(self.tab._destacados, [])
        self.assertAlmostEqual(self.topo(), 0.0, places=2)
        self.assertTrue(all(
            r["bg"] != MATCH for g in self.tab._grupos_ui for r in g["rows"]
        ))
        self.assertEqual(self.tab._lbl_contador.cget("text"), "")

    def test_buscas_consecutivas_trocam_destaque(self):
        self.buscar("tsh")
        self.buscar("hemograma")
        nomes = [r["nome"] for g in self.tab._grupos_ui for r in g["rows"] if r["bg"] == MATCH]
        self.assertTrue(nomes)
        self.assertTrue(all("hemograma" in n.lower() for n in nomes))

    def test_sem_resultado_mantem_lista_e_mostra_botao_online(self):
        self.buscar("xyzxyzxyz")
        self.assertEqual(self.rows_visiveis(), self.total_rows)
        self.assertTrue(self.tab._online.winfo_manager())

    def test_com_resultado_esconde_botao_online(self):
        self.buscar("xyzxyzxyz")
        self.buscar("hemograma")
        self.assertFalse(self.tab._online.winfo_manager())


class TestRecarregar(_Base):
    def test_novo_exame_aparece_e_busca_e_reaplicada(self):
        gid = self.db.grupos()[0]["id"]
        self.buscar("zzznovoexame")
        self.assertFalse(self.tab._alvos)
        self.db.adicionar_exame(gid, "99999999", "ZzzNovoExame")
        self.tab.recarregar()
        self.assertTrue(any(a["codigo"] == "99999999" for a in self.tab._alvos))
        self.assertEqual(self.rows_visiveis(), self.total_rows + 1)


if __name__ == "__main__":
    unittest.main()
