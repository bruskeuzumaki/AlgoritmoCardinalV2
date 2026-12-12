import unittest

from cardinal.bestiario import monstros_da_zona
from cardinal.cacada_livre import monstros_ao_alcance
from cardinal.combate import p_vitoria
from cardinal.constituicao import CONSTITUICAO as C


class TestProtecaoDoIniciante(unittest.TestCase):
    def setUp(self):
        self.campo = monstros_da_zona("campo_aberto")

    def ids(self, poder):
        return {m.id for m in monstros_ao_alcance(self.campo, poder, C)}

    def test_quem_acabou_de_comecar_so_encontra_o_que_consegue_vencer(self):
        achados = monstros_ao_alcance(self.campo, 1.1, C)
        self.assertTrue(all(p_vitoria(1.1, m.perigo, m.patamar) >= C.protecao_vitoria_min for m in achados))
        self.assertNotIn("javali_de_ferro", self.ids(1.1))
        self.assertIn("coelho_chifrudo", self.ids(1.1))

    def test_quem_ja_e_forte_nao_perde_tempo_com_o_trivial_e_enfrenta_os_fortes(self):
        self.assertNotIn("coelho_chifrudo", self.ids(2.5))
        self.assertIn("javali_de_ferro", self.ids(2.5))

    def test_a_zona_nunca_fica_sem_monstros(self):
        for poder in (0.1, 1.0, 3.0, 50.0):
            self.assertTrue(monstros_ao_alcance(self.campo, poder, C))

    def test_o_coelho_so_solta_o_comum_e_pode_acabar_sem_prender_ninguem(self):
        coelho = next(m for m in self.campo if m.id == "coelho_chifrudo")
        self.assertEqual("normal", coelho.raridade_max)
        self.assertGreaterEqual(p_vitoria(1.1, coelho.perigo, coelho.patamar), 0.85)


if __name__ == "__main__":
    unittest.main()
