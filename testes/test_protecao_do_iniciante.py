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


class TestEntradaDasRuinas(unittest.TestCase):
    def test_ha_um_degrau_de_entrada_mais_fraco_que_a_sentinela(self):
        ruinas = {m.id: m for m in monstros_da_zona("ruinas_antigas")}
        self.assertLess(ruinas["aprendiz_de_pedra"].perigo, ruinas["sentinela_de_pedra"].perigo)
        self.assertEqual(ruinas["aprendiz_de_pedra"].patamar, ruinas["sentinela_de_pedra"].patamar)

    def test_quem_chega_com_o_poder_minimo_encontra_o_aprendiz_e_o_forte_so_os_mais_duros(self):
        ruinas = monstros_da_zona("ruinas_antigas")
        self.assertIn("aprendiz_de_pedra", {m.id for m in monstros_ao_alcance(ruinas, 3.0, C)})
        forte = {m.id for m in monstros_ao_alcance(ruinas, 6.0, C)}
        self.assertNotIn("aprendiz_de_pedra", forte)
        self.assertIn("sentinela_de_pedra", forte)

    def test_saida_de_entrada_e_curta_e_nao_enfrenta_o_chefe(self):
        import random
        from cardinal.cacada_livre import MundoAberto, expedicao
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=3, ferraria=True)
        ids = [j.id for j in c.jogadores][:3]
        grupo = [(c.personagens[i], 0.9) for i in ids]
        for p, _ in grupo:   # poder logo acima do mínimo da zona
            p.arma = None
        import cardinal.cacada_livre as cl
        original = cl.poder_base
        cl.poder_base = lambda *a, **k: 3.0
        try:
            for semente in range(40):
                e = expedicao("ruinas_antigas", grupo, c.classes, MundoAberto(), random.Random(semente), C)
                self.assertLessEqual(e.encontros, C.entrada_encontros)
                self.assertFalse(e.chefe_abatido)
        finally:
            cl.poder_base = original
