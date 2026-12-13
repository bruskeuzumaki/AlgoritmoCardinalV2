"""Mutação evolutiva dos chefes de masmorra."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import BESTIARIO, FORMAS_EVOLUIDAS, monstros_da_zona, nome_do_chefe
from cardinal.cacada_livre import Expedicao, MundoAberto
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.estouro import GestaoDeEstouro
from cardinal.mutacao import GestaoDeMutacao


def correr(g, m, n, d0=1, rng=None, estouro=None):
    rng = rng or random.Random(1)
    ev = []
    for d in range(d0, d0 + n):
        m.avancar()
        ev += g.fechar_dia(d, m, rng)
        if estouro:
            estouro.fechar_dia(d, m)
        else:
            m.abates_do_dia.clear()
    return ev


class TestMutacao(unittest.TestCase):
    def test_sem_condicoes_nao_ha_mutacao(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        correr(g, m, C.mutacao_dias_lotada - 1)
        self.assertEqual({}, m.mutacao)

    def test_com_condicoes_o_chefe_evolui_e_respeita_o_teto(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        correr(g, m, 400)
        self.assertEqual(C.mutacao_nivel_max, m.mutacao["dungeon"])
        self.assertTrue(all(v <= C.mutacao_nivel_max for v in m.mutacao.values()))

    def test_uma_so_condicao_nao_basta(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        for d in range(1, 30):   # cacando sempre o bastante para a masmorra nunca lotar; mortes decaem
            m.avancar()
            for mid in ("golem_de_minerio", "elemental_de_brasa"):
                while m.disponivel(mid) > 8:
                    m.abater(mid)
            g.fechar_dia(d, m, random.Random(d))
        self.assertNotIn("dungeon", m.mutacao)

    def test_mortes_dentro_da_masmorra_contam_como_condicao(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        for _ in range(3):
            g.registrar(Expedicao("dungeon", ["a", "b"], morreu=True))
        self.assertGreaterEqual(g._sinais["dungeon"].mortes, C.mutacao_mortes_limiar)
        g.registrar(Expedicao("campo_aberto", ["a"], morreu=True))   # fora de masmorra não conta
        self.assertNotIn("campo_aberto", g._sinais)

    def test_derrotar_o_chefe_desfaz_a_mutacao(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        correr(g, m, 120)
        self.assertIn("dungeon", m.mutacao)
        m.abater(monstros_da_zona("dungeon", chefe=True)[0].id)
        ev = g.fechar_dia(121, m, random.Random(1))
        self.assertIn("derrotado", {e.tipo for e in ev})
        self.assertNotIn("dungeon", m.mutacao)

    def test_mutacao_acelera_o_estouro(self):
        a, b = MundoAberto(), MundoAberto()
        ga, gb = GestaoDeEstouro(C), GestaoDeEstouro(C)
        b.mutacao["dungeon"] = 2
        for d in range(1, 31):
            for m, g in ((a, ga), (b, gb)):
                m.avancar(); g.fechar_dia(d, m)
        self.assertGreater(gb.estados["dungeon"].pressao, ga.estados["dungeon"].pressao)

    def test_formas_evoluidas_tem_nome_para_cada_nivel(self):
        for ch in (m for m in BESTIARIO if m.chefe):
            self.assertIn(ch.id, FORMAS_EVOLUIDAS)
            self.assertEqual(C.mutacao_nivel_max, len(FORMAS_EVOLUIDAS[ch.id]))
            self.assertEqual(ch.nome, nome_do_chefe(ch, 0))
            self.assertNotEqual(ch.nome, nome_do_chefe(ch, 1))

    def test_patamar_do_chefe_mutante_sobe_na_luta(self):
        import inspect
        from cardinal import cacada_livre
        src = inspect.getsource(cacada_livre.expedicao)
        self.assertIn("mundo.mutacao.get(alvo.zona", src)

    def test_a_mutacao_nao_conhece_jogadores_nem_condicoes_expostas(self):
        g = GestaoDeMutacao(C)
        for nome in ("personagens", "classes", "jogadores", "atributos", "niveis"):
            self.assertFalse(hasattr(g, nome))
        from cardinal.mutacao import EventoDeMutacao
        self.assertEqual({"dia", "zona", "tipo", "nivel", "texto"}, set(EventoDeMutacao.__dataclass_fields__))


class TestNoCiclo(unittest.TestCase):
    def test_a_telemetria_e_o_jogador_nao_veem_as_condicoes(self):
        from cardinal.modelos import Evento
        self.assertFalse({"mortes", "mutacao", "condicoes"} & set(Evento.__dataclass_fields__))


def conquistar(g, m, dia, zona="dungeon", mortes=0):
    """Um dia em que o chefe da zona cai; `mortes` aventureiros caem antes na zona."""
    chefe = monstros_da_zona(zona, chefe=True)[0]
    for _ in range(mortes):
        g.registrar(Expedicao(zona, ["a", "b"], morreu=True))
    m.abates_do_dia[chefe.id] = 1
    ev = g.fechar_dia(dia, m, random.Random(1))
    m.abates_do_dia.clear()
    return ev


class TestChefeAprende(unittest.TestCase):
    def test_conquistas_faceis_em_serie_fazem_o_chefe_voltar_mais_forte(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        ev = []
        for i in range(C.mutacao_conquistas_faceis):
            ev = conquistar(g, m, 10 + i * 6)
        self.assertEqual(1, m.mutacao["dungeon"])
        self.assertTrue(any(e.tipo == "mutou" for e in ev))

    def test_com_baixas_a_sequencia_nao_conta_e_o_chefe_continua_normal(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        for i in range(C.mutacao_conquistas_faceis + 3):
            conquistar(g, m, 10 + i * 6, mortes=1)   # uma morte antes de cada conquista
        self.assertEqual({}, m.mutacao)

    def test_conquistas_espalhadas_demais_nao_acumulam(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        for i in range(C.mutacao_conquistas_faceis + 3):
            conquistar(g, m, 10 + i * 20)            # a cada 20 dias: fora da janela de 60
        self.assertEqual({}, m.mutacao)

    def test_o_chefe_aprende_ate_o_teto_e_nunca_alem(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        dia = 10
        for _ in range(6):
            for _ in range(C.mutacao_conquistas_faceis):
                conquistar(g, m, dia)
                dia += 6
            dia += C.mutacao_intervalo_min
            self.assertLessEqual(m.mutacao.get("dungeon", 0), C.mutacao_nivel_max)
        self.assertEqual(C.mutacao_nivel_max, m.mutacao["dungeon"])

    def test_respeita_o_intervalo_minimo_entre_mutacoes(self):
        m, g = MundoAberto(), GestaoDeMutacao(C)
        g._sinais["dungeon"].ultima_mutacao = 40
        for i in range(C.mutacao_conquistas_faceis):
            conquistar(g, m, 42 + i)                 # todas dentro do intervalo de 45 dias
        self.assertEqual({}, m.mutacao)


if __name__ == "__main__":
    unittest.main()
