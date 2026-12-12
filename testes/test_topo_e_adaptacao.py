"""Zona de topo, adaptação da masmorra e alerta de lendários."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.adaptacao import FAIXA_DA_ZONA, GestaoDeAdaptacao
from cardinal.bestiario import BESTIARIO, ZONAS, ZONAS_DE_MASMORRA


def monstros_da_zona(z):
    return [m for m in BESTIARIO if m.zona == z]
from cardinal.cacada_livre import CAPACIDADE, ENCONTROS, PODER_MINIMO_DA_ZONA, MundoAberto
from cardinal.constituicao import CONSTITUICAO as C


class TestZonaDeTopo(unittest.TestCase):
    def test_a_zona_existe_e_e_a_mais_dificil(self):
        self.assertIn("coracao_da_forja", ZONAS)
        self.assertIn("coracao_da_forja", ZONAS_DE_MASMORRA)
        self.assertEqual(max(PODER_MINIMO_DA_ZONA.values()), PODER_MINIMO_DA_ZONA["coracao_da_forja"])
        pat = {z: max(m.patamar for m in monstros_da_zona(z)) for z in ZONAS_DE_MASMORRA}
        self.assertEqual(max(pat.values()), pat["coracao_da_forja"])

    def test_tem_chefe_comum_capacidade_e_encontros(self):
        itens = monstros_da_zona("coracao_da_forja")
        self.assertTrue(any(m.chefe for m in itens) and any(not m.chefe for m in itens))
        for m in itens:
            self.assertIn(m.id, CAPACIDADE)
        self.assertIn("coracao_da_forja", ENCONTROS)

    def test_so_o_chefe_solta_lendario_tambem_la(self):
        for m in monstros_da_zona("coracao_da_forja"):
            if m.raridade_max == "lendaria":
                self.assertTrue(m.chefe)

    def test_a_zona_tem_faixa_e_estouro_proprios(self):
        self.assertEqual(4, FAIXA_DA_ZONA["coracao_da_forja"])
        self.assertIn("coracao_da_forja", dict(C.estouro_escala_da_zona))


class TestAdaptacao(unittest.TestCase):
    def test_quem_caca_na_faixa_certa_nunca_soma_excesso(self):
        g = GestaoDeAdaptacao(C)
        for _ in range(500):
            g.registrar("dungeon", [1, 2])
        self.assertEqual(0.0, g.excesso["dungeon"])

    def test_grupo_com_alguem_perto_da_faixa_nao_conta(self):
        g = GestaoDeAdaptacao(C)
        g.registrar("dungeon", [4, 2])   # o mais fraco está só 1 faixa acima
        self.assertEqual(0.0, g.excesso["dungeon"])

    def test_caca_muito_acima_faz_a_masmorra_se_adaptar_ate_o_teto(self):
        m, g = MundoAberto(), GestaoDeAdaptacao(C)
        for d in range(1, 200):
            for _ in range(5):
                g.registrar("dungeon", [4, 4])
            g.fechar_dia(d, m)
        self.assertEqual(C.adaptacao_nivel_max, m.adaptacao["dungeon"])
        self.assertNotIn("ruinas_antigas", m.adaptacao)

    def test_sem_os_fortes_a_adaptacao_se_desfaz_sozinha(self):
        m, g = MundoAberto(), GestaoDeAdaptacao(C)
        for d in range(1, 100):
            for _ in range(5):
                g.registrar("dungeon", [4, 4])
            g.fechar_dia(d, m)
        self.assertGreater(m.adaptacao.get("dungeon", 0), 0)
        for d in range(100, 400):
            g.fechar_dia(d, m)
        self.assertNotIn("dungeon", m.adaptacao)

    def test_o_patamar_da_luta_sobe_com_a_adaptacao(self):
        import inspect
        from cardinal import cacada_livre
        self.assertIn("mundo.adaptacao.get(alvo.zona", inspect.getsource(cacada_livre.expedicao))

    def test_masmorra_adaptada_reabastece_mais_rapido_so_os_comuns(self):
        a, b = MundoAberto(), MundoAberto()
        b.adaptacao["dungeon"] = 2
        for m in a.atual:
            a.atual[m] = b.atual[m] = 0.0
        a.avancar(); b.avancar()
        self.assertAlmostEqual(a.atual["golem_de_minerio"] * 2.0, b.atual["golem_de_minerio"])   # +50% por nível, nível 2
        self.assertEqual(a.atual["rei_golem"], b.atual["rei_golem"])    # o chefe não muda
        self.assertEqual(a.atual["lobo_cinzento"], b.atual["lobo_cinzento"])   # outras zonas também não

    def test_nao_conhece_jogadores(self):
        g = GestaoDeAdaptacao(C)
        for nome in ("personagens", "classes", "jogadores", "atributos"):
            self.assertFalse(hasattr(g, nome))


class TestAlertaDeLendarios(unittest.TestCase):
    def test_alerta_so_com_agregado_e_sem_nomes_e_rearma_com_histerese(self):
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=3, ferraria=True)
        self.assertEqual(0.0, c.fracao_lendaria())
        c._alerta_de_lendarios(1)
        self.assertEqual([], c.alertas_ao_admin)
        ids = sorted(c.personagens)[:4]   # 4 de 60 = 6,7%
        for j in ids:
            c.personagens[j].classes["combate"] = "guerreiro_lendaria"
        c._alerta_de_lendarios(2)
        c._alerta_de_lendarios(3)         # não repete enquanto segue acima
        self.assertEqual(1, len(c.alertas_ao_admin))
        self.assertEqual({"dia", "tipo", "fracao"}, set(c.alertas_ao_admin[0]))
        for j in ids:
            del c.personagens[j].classes["combate"]
        c._alerta_de_lendarios(4)
        for j in ids:
            c.personagens[j].classes["combate"] = "guerreiro_lendaria"
        c._alerta_de_lendarios(5)
        self.assertEqual(2, len(c.alertas_ao_admin))


class TestEpicaMaisDificil(unittest.TestCase):
    def test_epica_e_lendaria_de_combate_pedem_mais(self):
        from cardinal.classes import CLASSES_INICIAIS
        d = {x.id: x for x in CLASSES_INICIAIS}
        epica = d["guerreiro_epica"].condicoes
        lend = d["guerreiro_lendaria"].condicoes
        self.assertGreaterEqual(max(c["min"] for c in epica if c["contador"] == "chefes_abatidos"), 18)
        self.assertGreaterEqual(max(c["min"] for c in lend if c["contador"] == "chefes_abatidos"), 35)


if __name__ == "__main__":
    unittest.main()
