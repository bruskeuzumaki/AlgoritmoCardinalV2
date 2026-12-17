"""Cada caminho tem a sua guarda: o servidor conta aos outros qual é o de cada um."""
import unittest

from testes.test_divida import cb_de, zona


class TestPostura(unittest.TestCase):
    def test_vai_no_retrato_de_quem_e_no_dos_outros(self):
        v = zona()
        v.entrar("a", cb_de("ferreiro")).postura = "ferreiro"
        v.entrar("b", cb_de("guardiao")).postura = "guardiao"
        self.assertEqual(v.retrato("a")["jogador"]["postura"], "ferreiro")
        self.assertEqual([o["postura"] for o in v.retrato("a")["outros"]], ["guardiao"])


if __name__ == "__main__":
    unittest.main()
