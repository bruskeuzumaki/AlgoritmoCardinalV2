"""Testes do combate por gestos: reprodução autoritativa, anti-trapaça e precisão do traçado."""

from __future__ import annotations

import copy
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.combate import Arma, poder_do_monstro
from cardinal.combate_gestos import (GESTOS, Combatente, ErroDeLuta, agenda, jogar, precisao_do_gesto,
                                     reproduzir, validar_log)
from cardinal.habilidades import HABILIDADES


def taxa(poder, perigo, habil, n=60, grupo=1, hab=()):
    v = 0
    for k in range(n):
        cbs = [Combatente(str(i), poder, tuple(hab), Arma("incomum", 70, True), 100.0) for i in range(grupo)]
        v += reproduzir(cbs, perigo, k, jogar(cbs, [habil] * grupo, perigo, k, random.Random(k))).venceu
    return v / n


class TestPrecisao(unittest.TestCase):
    def test_o_proprio_desenho_e_perfeito_em_qualquer_posicao_e_tamanho(self):
        for g, pts in GESTOS.items():
            self.assertAlmostEqual(1.0, precisao_do_gesto(pts, g))
            movido = [(2 * x + 0.3, 2 * y - 0.2) for x, y in pts]
            self.assertAlmostEqual(1.0, precisao_do_gesto(movido, g), places=6)

    def test_outro_gesto_ou_direcao_invertida_perde_precisao(self):
        self.assertLess(precisao_do_gesto(GESTOS["investida"], "juramento"), 0.35)
        self.assertLess(precisao_do_gesto(GESTOS["golpe_de_martelo"][::-1], "golpe_de_martelo"), 0.35)

    def test_tremor_reduz_gradualmente(self):
        rng = random.Random(1)
        def com_ruido(s):
            return [(x + rng.gauss(0, s), y + rng.gauss(0, s)) for x, y in GESTOS["juramento"]]
        a, b = precisao_do_gesto(com_ruido(0.02), "juramento"), precisao_do_gesto(com_ruido(0.15), "juramento")
        self.assertGreater(a, b)

    def test_toda_habilidade_com_gesto_tem_desenho(self):
        for h in HABILIDADES.values():
            if h.gesto:
                self.assertIn(h.gesto, GESTOS)


class TestValidacao(unittest.TestCase):
    def base(self):
        return [{"t": 1.0, "quem": 0, "acao": "golpear", "vel": 5.0, "mira": 0.0}]

    def teste_ok(self):
        validar_log(self.base(), 1)

    def test_recusa_o_impossivel(self):
        casos = []
        for campo, val in (("vel", 40.0), ("vel", float("nan")), ("mira", 3.0), ("t", -1.0), ("t", 999.0), ("quem", 5)):
            e = self.base(); e[0][campo] = val; casos.append(e)
        rapido = self.base() + [{"t": 1.1, "quem": 0, "acao": "golpear", "vel": 5.0, "mira": 0.0}]
        desordem = [{"t": 2.0, "quem": 0, "acao": "aparar", "lado": 0}, {"t": 1.0, "quem": 0, "acao": "aparar", "lado": 0}]
        casos += [rapido, desordem, [{"t": 1.0, "quem": 0, "acao": "voar"}]]
        for log in casos:
            with self.assertRaises(ErroDeLuta, msg=str(log)):
                validar_log(log, 1)

    def test_traco_que_teletransporta_ou_sai_do_alcance(self):
        pts = [list(p) for p in GESTOS["investida"]]
        pts[5] = [pts[5][0] + 1.5, pts[5][1]]
        for tr in (pts, [[9.0, 9.0]] * 12, [[0, 0]] * 3):
            log = [{"t": 1.0, "quem": 0, "acao": "habilidade", "id": "investida", "tracado": tr}]
            with self.assertRaises(ErroDeLuta):
                validar_log(log, 1)


class TestReproducao(unittest.TestCase):
    def setUp(self):
        self.cb = [Combatente("a", 2.0)]
        self.log = jogar(self.cb, [0.6], 0.4, 11, random.Random(5))

    def test_determinista_e_o_log_nao_muda(self):
        antes = copy.deepcopy(self.log)
        a, b = reproduzir(self.cb, 0.4, 11, self.log), reproduzir(self.cb, 0.4, 11, self.log)
        self.assertEqual(a, b)
        self.assertEqual(antes, self.log)

    def test_cliente_nao_inventa_vitoria(self):
        """Sem golpes no log, o monstro não perde vida, por mais que o cliente 'declare'."""
        r = reproduzir(self.cb, 0.4, 11, [])
        self.assertFalse(r.venceu)
        self.assertGreater(r.vida_do_monstro, 0)

    def test_sem_folego_a_acao_nao_acontece(self):
        """60 golpes a cada 0,26 s não rendem 60 golpes: o fôlego trava o ritmo."""
        log = [{"t": 0.5 + 0.26 * i, "quem": 0, "acao": "golpear", "vel": 8.0, "mira": 0.0} for i in range(60)]
        cb = [Combatente("a", 1.0)]
        r = reproduzir(cb, 1.0, 3, log)
        M = poder_do_monstro(1.0)
        pen = min(1.0, 1.2 * (1.0 / M) ** 0.7)
        dano = 62.0 * M - r.vida_do_monstro
        sem_limite = 60 * 4.0 * 1.0 * pen * 1.4
        self.assertGreater(dano, 0)
        self.assertLess(dano, 0.7 * sem_limite)

    def test_habilidade_sem_calor_ou_sem_classe_nao_vale(self):
        h = HABILIDADES["golpe_de_forja"]
        tr = [list(p) for p in GESTOS[h.gesto]]
        log = [{"t": 1.0, "quem": 0, "acao": "habilidade", "id": h.id, "tracado": tr}]
        sem_classe = reproduzir([Combatente("a", 3.0, (), Arma("rara", 80, True), 100.0)], 0.5, 1, log)
        sem_calor = reproduzir([Combatente("a", 3.0, (h,), Arma("rara", 80, True), 0.0)], 0.5, 1, log)
        com = reproduzir([Combatente("a", 3.0, (h,), Arma("rara", 80, True), 100.0)], 0.5, 1, log)
        self.assertEqual([], sem_classe.habilidades_usadas)
        self.assertEqual([], sem_calor.habilidades_usadas)
        self.assertEqual(1, len(com.habilidades_usadas))
        self.assertLess(com.vida_do_monstro, sem_classe.vida_do_monstro)
        self.assertAlmostEqual(40.0, 100.0 - com.calor_restante[0])

    def test_habilidade_hibrida_exige_a_propria_obra(self):
        h = HABILIDADES["golpe_de_forja"]
        tr = [list(p) for p in GESTOS[h.gesto]]
        log = [{"t": 1.0, "quem": 0, "acao": "habilidade", "id": h.id, "tracado": tr}]
        alheia = reproduzir([Combatente("a", 3.0, (h,), Arma("rara", 80, False), 100.0)], 0.5, 1, log)
        self.assertEqual([], alheia.habilidades_usadas)

    def test_gesto_ruim_desperdica_calor_e_nao_da_dano(self):
        h = HABILIDADES["golpe_de_forja"]
        errado = [list(p) for p in GESTOS["investida"]]
        log = [{"t": 1.0, "quem": 0, "acao": "habilidade", "id": h.id, "tracado": errado}]
        r = reproduzir([Combatente("a", 3.0, (h,), Arma("rara", 80, True), 100.0)], 0.5, 1, log)
        self.assertEqual(1, r.falhas_de_gesto)
        self.assertEqual([], r.habilidades_usadas)
        self.assertAlmostEqual(60.0, r.calor_restante[0])

    def test_agenda_depende_so_da_semente(self):
        self.assertEqual(agenda(0.5, 9, 2), agenda(0.5, 9, 2))
        self.assertNotEqual(agenda(0.5, 9, 2), agenda(0.5, 10, 2))


class TestEquilibrio(unittest.TestCase):
    def test_mais_poder_vence_mais(self):
        M = poder_do_monstro(0.5)
        t = [taxa(r * M, 0.5, 0.6) for r in (0.5, 0.8, 1.2, 2.0)]
        self.assertEqual(t, sorted(t))
        self.assertGreater(t[-1] - t[0], 0.5)

    def test_habilidade_do_jogador_importa_a_mesma_classe(self):
        M = poder_do_monstro(0.5)
        fraco, forte = taxa(M, 0.5, 0.2), taxa(M, 0.5, 0.9)
        self.assertGreater(forte, fraco + 0.3)

    def test_nao_ha_jogador_invencivel_nem_luta_garantida(self):
        """Poder muito abaixo do monstro perde mesmo com gestos perfeitos."""
        self.assertLess(taxa(0.25 * poder_do_monstro(0.9), 0.9, 1.0), 0.2)

    def test_grupo_ajuda_mas_o_monstro_cresce(self):
        M = poder_do_monstro(0.6)
        s, g = taxa(0.6 * M, 0.6, 0.55, grupo=1), taxa(0.6 * M, 0.6, 0.55, grupo=3)
        self.assertGreater(g, s)
        self.assertLess(g, 1.0 + 1e-9)


class TestNoCiclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=3, ferraria=True).rodar(120)

    def test_as_expedicoes_usam_gestos_e_ha_mortes_e_vitorias(self):
        self.assertTrue(self.c.combate_por_gestos)
        ex = self.c.expedicoes
        self.assertTrue(any(e.morreu for e in ex))
        self.assertTrue(any(e.vitorias for e in ex))
        taxa_de_morte = sum(e.morreu for e in ex) / len(ex)
        self.assertTrue(0.05 < taxa_de_morte < 0.6, taxa_de_morte)

    def test_calor_nunca_fica_negativo(self):
        self.assertTrue(all(p.calor >= 0 for p in self.c.personagens.values()))

    def test_deterministico(self):
        o = Ciclo(seed=3, ferraria=True).rodar(120)
        self.assertEqual([(e.zona, e.vitorias, e.morreu) for e in self.c.expedicoes],
                         [(e.zona, e.vitorias, e.morreu) for e in o.expedicoes])

    def test_o_cardinal_nao_enxerga_o_combate(self):
        for parte in (self.c.mundo, self.c.guilda, self.c.motor, self.c.telemetria):
            self.assertFalse(hasattr(parte, "expedicoes"))

    def test_modo_abstrato_continua_disponivel(self):
        c = Ciclo(seed=3, ferraria=True, combate_por_gestos=False).rodar(30)
        self.assertFalse(c.combate_por_gestos)
        self.assertTrue(c.expedicoes)


class TestTracoSintetico(unittest.TestCase):
    def test_o_jogador_sintetico_nunca_gera_traco_invalido(self):
        import math
        import random
        from cardinal.combate_gestos import GESTOS, PASSO_MAXIMO_DO_TRACO, _traco_do_jogador
        rng = random.Random(1)
        for gesto in GESTOS:
            for _ in range(3000):
                tr = _traco_do_jogador(gesto, rng.random(), rng)
                for a, b in zip(tr, tr[1:]):
                    self.assertLessEqual(math.hypot(b[0] - a[0], b[1] - a[1]), PASSO_MAXIMO_DO_TRACO)


if __name__ == "__main__":
    unittest.main()
