"""Testes de clinica_tuss.tuss_online (rede sempre mockada)."""

import unittest
from unittest.mock import patch

from clinica_tuss import tuss_online


def _item(codigo, nome, fim="-"):
    return {"id": codigo, "display_name": nome, "extras": {"fim_vigencia": fim}}


class TestBuscar(unittest.TestCase):
    def test_filtra_vigentes_e_deduplica(self):
        paginas = {
            1: [_item("40805018", "RX - Tórax - 1 incidência "),
                _item("11111111", "RX - Tórax antigo", fim="2015-01-01"),
                _item("40805018", "RX - Tórax - 1 incidência ")],
        }
        with patch.object(tuss_online, "_pagina", lambda t, p: paginas.get(p, [])):
            r = tuss_online.buscar("torax")
        self.assertEqual(r, [("40805018", "RX - Tórax - 1 incidência")])

    def test_multiplas_palavras_filtra_localmente(self):
        chamadas = []

        def fake(termo, pagina):
            chamadas.append(termo)
            return [_item("1", "RX - Tórax - 2 incidências"),
                    _item("2", "Drenagem de pneumotórax")] if pagina == 1 else []

        with patch.object(tuss_online, "_pagina", fake):
            r = tuss_online.buscar("rx torax")
        self.assertEqual([c for c, _ in r], ["1"])
        self.assertEqual(chamadas[0], "TORAX")  # palavra mais longa

    def test_termo_vazio_nao_consulta(self):
        with patch.object(tuss_online, "_pagina", side_effect=AssertionError):
            self.assertEqual(tuss_online.buscar("   "), [])

    def test_erro_de_rede_propaga(self):
        with patch.object(tuss_online, "_pagina",
                          side_effect=tuss_online.TussOnlineError("x")):
            with self.assertRaises(tuss_online.TussOnlineError):
                tuss_online.buscar("torax")


if __name__ == "__main__":
    unittest.main()
