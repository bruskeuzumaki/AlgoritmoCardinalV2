"""A previsão da tela da forja tem de bater com a luta de verdade: número errado na tela é promessa quebrada."""
import unittest

from cardinal import previsao
from estudos.lamina import BICHO, LUTAS, lutar
from testes.test_divida import Jogo


class TestPrevisao(unittest.TestCase):
    def test_bate_com_a_luta_da_zona(self):
        g = Jogo()
        for metal, nota in ((None, 0), ("ferro_bruto", 30), ("ferro_bruto", 90), ("ferro_refinado", 70), ("aco", 90)):
            for bicho, nivel in LUTAS:
                lutas = [lutar(g, bicho, nivel, metal, nota, True) for _ in range(5)]
                venceu = [x for x in lutas if x[0]]
                p = previsao.luta(*self._quem(g, nivel, metal, nota), BICHO[bicho])
                self.assertEqual(p.vence, len(venceu) * 2 > len(lutas), (metal, nota, bicho, p, lutas))
                if venceu:
                    self.assertEqual(p.golpes, venceu[0][0], (metal, nota, bicho, p, venceu))

    def test_o_dano_da_tela_e_o_que_sai_na_luta(self):
        g = Jogo()
        for metal, nota in ((None, 0), ("ferro_bruto", 60), ("aco", 90)):
            cb, fio = self._quem(g, 5, metal, nota)
            g.s.nivel_de_teste = 5
            golpes = lutar(g, "coelho_chifrudo", 5, metal, nota, True)[0]
            self.assertEqual(golpes, previsao.luta(cb, fio, BICHO["coelho_chifrudo"]).golpes)
            self.assertAlmostEqual(previsao.dano(cb, fio) / previsao.dano(cb, 1.0), fio)

    @staticmethod
    def _quem(g, nivel, metal, nota):
        from cardinal import obras
        from testes.test_obras import crua
        g.s.nivel_de_teste = nivel
        v = g.novo("aprendiz")[2]
        return v.combatente, obras.fio(obras.completar(crua(material=metal, nota=nota), "normal")) if metal else 1.0


if __name__ == "__main__":
    unittest.main()
