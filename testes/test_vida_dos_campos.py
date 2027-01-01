"""A vida de cada campo: os do pé da vila em 1, os de longe em 1,3; e o que não é de campo nenhum fica como era."""
import unittest

from cardinal import mapa, masmorra, previsao
from cardinal.bestiario import BESTIARIO
from cardinal.combate_gestos import VIDA_DO_MONSTRO
from cardinal.zona_viva import Criatura
from testes.test_divida import Jogo

LOBO = next(m for m in BESTIARIO if m.id == "lobo_cinzento")


class TestVidaDosCampos(unittest.TestCase):
    def test_perto_da_vila_nao_muda_e_longe_aguenta_mais(self):
        self.assertEqual({k for k, x in mapa.VIDA_DO_CAMPO.items() if x == 1.0}, {"baixada", "mata", "lombada"})
        g = Jogo()
        g.novo("aprendiz")
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        vistos = set()
        for c in viva.criaturas:
            if c.monstro is not None and c.regiao:
                vistos.add(c.regiao)
                self.assertAlmostEqual(c.vida_total, VIDA_DO_MONSTRO * viva._M(c) * mapa.VIDA_DO_CAMPO[c.regiao])
        self.assertTrue(vistos & {"baixada", "mata", "lombada"} and vistos - {"baixada", "mata", "lombada"}, vistos)

    def test_encontro_de_uma_pessoa_so_tem_a_medida_dele(self):
        g = Jogo()
        _, _, v = g.novo("aprendiz")
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = Criatura("x", (0.0, 0.0), dono=v.pid, regiao="cinzal")
        viva._vestir_criatura(c, LOBO, 1.0, True)
        self.assertAlmostEqual(c.vida_total, VIDA_DO_MONSTRO * viva._M(c))

    def test_a_conta_de_quem_calibra_segue_o_lugar(self):
        g = Jogo()
        cb = g.novo("guerreiro")[2].combatente
        aqui, la = previsao.luta(cb, 1.0, LOBO), previsao.luta(cb, 1.0, LOBO, masmorra.VIDA_DAQUI, masmorra.MAO_DAQUI)
        self.assertGreaterEqual(la.golpes, masmorra.VIDA_DAQUI * (aqui.golpes - 1))
        self.assertGreater(la.golpes, aqui.golpes)


if __name__ == "__main__":
    unittest.main()
