"""Estouro da Dungeon: pressão, chamado, transbordo, contenção e dissipação."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import BESTIARIO, monstros_da_zona
from cardinal.cacada_livre import CAPACIDADE, MundoAberto
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.estouro import ALERTA, CALMA, ESTOURO, GestaoDeEstouro


def dias(g, mundo, n, d0=1):
    ev = []
    for d in range(d0, d0 + n):
        mundo.avancar()
        ev += g.fechar_dia(d, mundo)
    return ev


class TestPressao(unittest.TestCase):
    def test_masmorra_cheia_e_sem_conquista_gera_alerta_e_depois_estouro(self):
        m, g = MundoAberto(), GestaoDeEstouro(C)
        ev = dias(g, m, C.estouro_dias_alerta)
        self.assertEqual(g.estados["dungeon"].fase, ALERTA)
        self.assertIn("dungeon", g.convocadas())
        ev += dias(g, m, C.estouro_dias_estouro - C.estouro_dias_alerta, C.estouro_dias_alerta + 1)
        self.assertEqual(g.estados["dungeon"].fase, ESTOURO)
        self.assertIn("dungeon", m.transbordando)
        self.assertTrue(m.campo_devastado)
        self.assertIn("estouro", {e.tipo for e in ev})

    def test_zonas_de_elite_demoram_mais(self):
        m, g = MundoAberto(), GestaoDeEstouro(C)
        dias(g, m, C.estouro_dias_estouro)
        self.assertEqual(g.estados["dungeon"].fase, ESTOURO)
        self.assertNotEqual(g.estados["ruinas_antigas"].fase, ESTOURO)

    def test_caca_regular_mantem_a_calma(self):
        m, g = MundoAberto(), GestaoDeEstouro(C)
        for d in range(1, 200):
            m.avancar()
            for mid in ("golem_de_minerio", "elemental_de_brasa"):   # cerca de 5 abates por dia
                for _ in range(3):
                    if m.disponivel(mid):
                        m.abater(mid)
            g.fechar_dia(d, m)
        self.assertEqual(g.estados["dungeon"].fase, CALMA)

    def test_conquistar_zera_a_pressao_sem_alarde(self):
        m, g = MundoAberto(), GestaoDeEstouro(C)
        dias(g, m, 20)
        chefe = monstros_da_zona("dungeon", chefe=True)[0]
        m.abater(chefe.id)
        ev = g.fechar_dia(21, m)
        self.assertEqual(g.estados["dungeon"].pressao, 0)
        self.assertEqual([e for e in ev if e.zona == "dungeon"], [])


class TestEstouro(unittest.TestCase):
    def _estourado(self):
        m, g = MundoAberto(), GestaoDeEstouro(C)
        dias(g, m, C.estouro_dias_estouro)
        return m, g

    def test_o_campo_nao_se_regenera_e_e_devastado(self):
        m, g = self._estourado()
        antes = m.atual["lobo_cinzento"]
        dias(g, m, 3, C.estouro_dias_estouro + 1)
        self.assertLess(m.atual["lobo_cinzento"], antes)

    def test_conquista_conte_o_estouro(self):
        m, g = self._estourado()
        m.abater(monstros_da_zona("dungeon", chefe=True)[0].id)
        ev = g.fechar_dia(C.estouro_dias_estouro + 1, m)
        self.assertIn("contido", {e.tipo for e in ev})
        self.assertNotIn("dungeon", m.transbordando)
        self.assertFalse(m.campo_devastado and not m.transbordando)

    def test_matar_a_horda_conte_o_estouro(self):
        m, g = self._estourado()
        for mid in ("golem_de_minerio", "elemental_de_brasa"):
            while m.disponivel(mid) > 2:
                m.abater(mid)
        ev = g.fechar_dia(C.estouro_dias_estouro + 1, m)
        self.assertIn("contido", {e.tipo for e in ev})

    def test_sem_ninguem_o_estouro_se_dissipa_e_o_mundo_continua(self):
        m, g = self._estourado()
        ev = dias(g, m, C.estouro_duracao_max, C.estouro_dias_estouro + 1)
        self.assertIn("dissipado", {e.tipo for e in ev})
        self.assertEqual(g.estados["dungeon"].fase, CALMA)
        self.assertNotIn("dungeon", m.transbordando)
        self.assertGreater(m.atual["lobo_cinzento"], 0)   # o campo volta a se regenerar

    def test_monstros_transbordados_aparecem_no_campo(self):
        from cardinal.classes import CLASSES_INICIAIS, Personagem, RegistroDeClasses
        from cardinal.cacada_livre import expedicao
        m, g = self._estourado()
        reg = RegistroDeClasses(CLASSES_INICIAIS)
        p = Personagem("p")
        visto = False
        for k in range(80):
            exp = expedicao("campo_aberto", [(p, 0.9)], reg, m, random.Random(k), C, gestos=False)
            visto = visto or any(a in ("golem_de_minerio", "elemental_de_brasa") for a in exp.abates)
            m.atual.update({mid: float(CAPACIDADE[mid]) for mid in CAPACIDADE})
        self.assertTrue(visto)


class TestIsolamento(unittest.TestCase):
    def test_o_estouro_nao_conhece_jogadores(self):
        g = GestaoDeEstouro(C)
        for nome in ("personagens", "classes", "jogadores", "atributos", "niveis"):
            self.assertFalse(hasattr(g, nome))


if __name__ == "__main__":
    unittest.main()
