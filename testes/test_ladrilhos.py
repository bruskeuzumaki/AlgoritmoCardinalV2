"""A2.3a: quais ladrilhos existem e o que acontece com quem chega na borda."""

import unittest

from cardinal import acervo, ladrilhos, mapa
from cardinal.ladrilhos import BARRA, FICA, PASSA


class TestLadrilhos(unittest.TestCase):
    def test_so_o_ladrilho_de_origem_existe_hoje(self):
        self.assertEqual([e.t for e in ladrilhos.LADRILHOS], [(0, 0)])
        self.assertEqual(ladrilhos.zona_do((0, 0)), "campo_aberto")
        self.assertEqual(ladrilhos.ladrilho_da_zona("campo_aberto"), (0, 0))
        self.assertIsNone(ladrilhos.zona_do((1, 0)))
        self.assertIsNone(ladrilhos.ladrilho_da_zona("dungeon"))

    def test_o_retangulo_e_o_andar_de_hoje(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        self.assertEqual((x0, z0), mapa.CANTO)
        self.assertEqual((x1 - x0, z1 - z0), (mapa.LADO, mapa.LADO))
        self.assertEqual(mapa.ladrilho((x0 + 1, z0 + 1)), (0, 0))
        self.assertEqual(ladrilhos.retangulo((1, 0))[0], x1)

    def test_dentro_do_ladrilho_fica(self):
        self.assertEqual(ladrilhos.conferir((0.0, 0.0), (0, 0)), (FICA, (0.0, 0.0)))

    def test_borda_de_ladrilho_vazio_barra_e_poe_de_volta_dentro(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        for pos in ((x1 + 3, 0.0), (x0 - 3, 0.0), (0.0, z1 + 3), (0.0, z0 - 3), (x1 + 9, z1 + 9)):
            como, onde = ladrilhos.conferir(pos, (0, 0))
            self.assertEqual(como, BARRA, pos)
            self.assertEqual(mapa.ladrilho(onde), (0, 0), pos)

    def test_em_luta_nunca_passa(self):
        como, onde = ladrilhos.conferir((0.0, 0.0), (1, 0), em_luta=True)
        self.assertEqual(como, BARRA)
        self.assertEqual(mapa.ladrilho(onde), (1, 0))

    def test_passa_para_vizinho_que_existe(self):
        extra = ladrilhos.Existente((1, 0), "campo_aberto:1,0", "Vizinho")
        ladrilhos._POR_T[(1, 0)] = extra
        try:
            x1 = ladrilhos.retangulo((0, 0))[2]
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (0, 0)), (PASSA, (1, 0)))
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (0, 0), em_luta=True)[0], BARRA)
            self.assertEqual(ladrilhos.conferir((x1 - 2, 0.0), (1, 0))[0], PASSA)           # e volta
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (1, 0))[0], FICA)
        finally:
            del ladrilhos._POR_T[(1, 0)]

    def test_arquivo_torto_diz_o_arquivo(self):
        with self.assertRaises(acervo.ErroNoAcervo):
            with acervo.conferindo("andar1/ladrilhos"):
                {}["ladrilhos"]


if __name__ == "__main__":
    unittest.main()
