"""Combate clássico (alvo selecionado): mesmas regras de poder do gesto, outra forma de agir."""

import math
import unittest

from cardinal.combate import poder_base
from cardinal.combate_classico import (ALCANCE_CORPO, INICIO_DO_MONSTRO, RECARGA_GLOBAL, VELOCIDADE_DE_CORRIDA,
                                       ErroDoClassico, barra_de_habilidades, reproduzir, tecnica, traduzir)
from cardinal.combate_gestos import Combatente
from cardinal.habilidades import HABILIDADES
from cardinal.servico import PRESETS, ErroDoServico, Servico


def cb_de(preset):
    p = PRESETS[preset]
    return Combatente(preset, poder_base(p["classe"], p["arma"], p["nivel"]),
                      tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], p["calor"])


def jogador_roteirizado(cb, perigo, semente, patamar=1.0, usar_habilidades=True):
    """Anda até o monstro e usa a habilidade mais forte que estiver pronta e ao alcance."""
    log, t = [], 0.0
    barra = sorted((h for h in cb.habilidades if h.gesto), key=lambda h: -h.potencia)
    while t < 90:
        r = reproduzir(cb, perigo, semente, traduzir(log, cb), t, patamar)
        if r.encerrada:
            return r, log
        d = math.dist(r.jogador, r.monstro)
        if d > 3.0 and not r.conjurando:
            log.append({"t": t, "tipo": "posicao", "x": r.monstro[0], "z": r.monstro[1] - 2.0})
        if usar_habilidades and not r.conjurando and t >= r.gcd_ate:
            for h in barra:
                tc = tecnica(h)
                if r.recargas.get(h.id, 0) <= t and r.calor >= h.custo_calor and tc.alcance_min <= d <= tc.alcance_max:
                    log.append({"t": t, "tipo": "habilidade", "id": h.id})
                    break
        t = round(t + 0.25, 3)
    return reproduzir(cb, perigo, semente, traduzir(log, cb), 90, patamar), log


class TestRegras(unittest.TestCase):
    def setUp(self):
        self.cb = cb_de("guerreiro")

    def test_monstro_espera_ate_o_jogador_chegar_perto(self):
        r = reproduzir(self.cb, 0.2, 5, [], 5.0)
        self.assertFalse(r.aggro)
        self.assertEqual(r.hp, 100.0)
        self.assertEqual(tuple(r.monstro), INICIO_DO_MONSTRO)

    def test_ataque_automatico_ao_alcance(self):
        log = traduzir([{"t": 0.0, "tipo": "posicao", "x": 0.0, "z": 12.0}], self.cb)
        r = reproduzir(self.cb, 0.2, 5, log, 6.0)
        self.assertTrue(r.aggro)
        self.assertTrue(any(e["tipo"] == "dano" and e["fonte"] == "automatico" for e in r.eventos))

    def test_fora_de_alcance_e_recarga_global(self):
        log = traduzir([{"t": 0.0, "tipo": "habilidade", "id": "golpe_firme"},
                        {"t": 0.0, "tipo": "habilidade", "id": "investida"},
                        {"t": 0.5, "tipo": "habilidade", "id": "golpe_firme"}], self.cb)
        r = reproduzir(self.cb, 0.2, 5, log, 1.0)
        motivos = [e["motivo"] for e in r.eventos if e["tipo"] == "falhou"]
        self.assertIn("fora de alcance", motivos)          # golpe firme a 14 m
        self.assertIn("ainda não está pronto", motivos)     # recarga global depois da investida
        self.assertAlmostEqual(r.gcd_ate, RECARGA_GLOBAL)

    def test_investida_leva_ate_o_alvo_e_atordoa(self):
        log = traduzir([{"t": 0.0, "tipo": "habilidade", "id": "investida"}], self.cb)
        r = reproduzir(self.cb, 0.2, 5, log, 0.5)
        self.assertLess(math.dist(r.jogador, r.monstro), ALCANCE_CORPO)
        self.assertGreater(r.atordoado_ate, 0.5)

    def test_conjuracao_e_interrompida_ao_se_mexer(self):
        log = traduzir([{"t": 0.0, "tipo": "posicao", "x": 0.0, "z": 12.0},
                        {"t": 3.0, "tipo": "habilidade", "id": "lamina_ressoante"},
                        {"t": 3.3, "tipo": "posicao", "x": 5.0, "z": 12.0}], self.cb)
        r = reproduzir(self.cb, 0.2, 5, log, 5.0)
        self.assertTrue(any(e["tipo"] == "interrompida" and e["motivo"] == "você se moveu" for e in r.eventos))

    def test_teletransporte_vira_corrida(self):
        log = traduzir([{"t": 0.0, "tipo": "posicao", "x": 150.0, "z": 0.0}], self.cb)
        r = reproduzir(self.cb, 0.2, 5, log, 1.0)
        self.assertLessEqual(r.jogador[0], VELOCIDADE_DE_CORRIDA * 1.3 + 0.2)

    def test_entradas_impossiveis(self):
        for e in ({"t": 1, "tipo": "habilidade", "id": "heranca_da_forja_primordial"}, {"t": 1, "tipo": "voar"},
                  {"t": 999, "tipo": "posicao", "x": 0, "z": 0}, {"t": 1, "tipo": "posicao", "x": 1e6, "z": 0}):
            with self.assertRaises(ErroDoClassico):
                traduzir([e], self.cb)

    def test_reproducao_deterministica(self):
        a, _ = jogador_roteirizado(self.cb, 0.5, 9, 1.5)
        b, _ = jogador_roteirizado(self.cb, 0.5, 9, 1.5)
        self.assertEqual((a.venceu, a.t, a.hp), (b.venceu, b.t, b.hp))

    def test_barra_mostra_so_habilidades_ativas(self):
        ids = [b["id"] for b in barra_de_habilidades(cb_de("ferreiro"))]
        self.assertEqual(ids, ["brasa_na_lamina", "martelo_de_batalha"])


class TestEquilibrio(unittest.TestCase):
    def test_classe_mais_forte_vence_o_que_a_fraca_perde(self):
        aprendiz, guardiao = cb_de("aprendiz"), cb_de("guardiao")
        self.assertTrue(jogador_roteirizado(aprendiz, 0.0, 3)[0].venceu)            # coelho
        self.assertFalse(jogador_roteirizado(aprendiz, 0.5, 3, 1.5)[0].venceu)      # sentinela
        self.assertTrue(jogador_roteirizado(guardiao, 0.5, 3, 1.5)[0].venceu)

    def test_habilidades_ajudam(self):
        cb = cb_de("ferreiro")
        com, _ = jogador_roteirizado(cb, 0.35, 4)
        sem, _ = jogador_roteirizado(cb, 0.35, 4, usar_habilidades=False)
        self.assertLess(com.t if com.venceu else 999, sem.t if sem.venceu else 999)


class _Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestNoServico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rel = _Relogio()
        cls.s = Servico(semente=3, dias=3, relogio=cls.rel, n_jogadores=12)

    def test_luta_completa_e_recompensa(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        ini = self.s.iniciar_classico(tk, "campo_aberto")
        self.assertEqual(ini["modo"], "classico")
        self.assertIn("investida", [b["id"] for b in ini["barra"]])
        l, t0 = ini["luta"], self.rel.t
        self.s.entradas_classico(l, tk, [{"tipo": "habilidade", "t": 0.0, "id": "investida"}])
        for _ in range(200):
            self.rel.t += 0.5
            r = self.s.entradas_classico(l, tk, [])
            if r["encerrada"]:
                break
        fim = self.s.concluir(l, tk)
        self.assertTrue(fim["venceu"])
        self.assertEqual(fim["modo"], "classico")
        self.assertGreater(fim["xp"], 0)

    def test_modos_nao_se_misturam(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        l = self.s.iniciar_classico(tk, "campo_aberto")["luta"]
        with self.assertRaises(ErroDoServico):
            self.s.entradas(l, tk, [])

    def test_acao_do_futuro_recusada_sem_rastro(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        l = self.s.iniciar_classico(tk, "campo_aberto")["luta"]
        with self.assertRaises(ErroDoServico):
            self.s.entradas_classico(l, tk, [{"tipo": "posicao", "t": 30.0, "x": 0, "z": 1}])
        self.assertEqual(self.s.lutas[l].entradas, [])


if __name__ == "__main__":
    unittest.main()


class TestZonaVazia(unittest.TestCase):
    def test_zona_limpa_pelos_simulados_ainda_tem_um_errante(self):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        ab = s.ciclo.aberto
        from cardinal.bestiario import monstros_da_zona
        for m in monstros_da_zona("campo_aberto", False):
            while ab.disponivel(m.id) >= 1:
                ab.abater(m.id)
        tk = s.novo_visitante("guerreiro")["token"]
        ini = s.iniciar_classico(tk, "campo_aberto")
        self.assertTrue(ini["monstro"]["errante"])
        self.assertTrue(s.lutas[ini["luta"]].errante)
