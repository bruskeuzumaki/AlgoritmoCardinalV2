"""Zona viva: várias criaturas do território, aggro, coleira, golpe pesado, reaparecimento e o mundo sentindo."""

import math
import unittest

from cardinal.bestiario import BESTIARIO, monstros_da_zona
from cardinal.combate_gestos import HP_DO_JOGADOR
from cardinal.zona_viva import (COLEIRA, PONTO_DE_RENASCER, RENASCIMENTO, ErroDaZona, ZonaViva, pontos_de_origem,
                                raio_de_aggro, traduzir)
from cardinal.servico import ErroDoServico, Servico
from testes.test_combate_classico import cb_de

M = {m.id: m for m in BESTIARIO}


def zona_com(monstro_id, cb=None, semente=5):
    abates, quedas = [], []
    z = ZonaViva(cb or cb_de("guerreiro"), "campo_aberto", semente, lambda: (M[monstro_id], M[monstro_id].patamar, False),
                 lambda c: abates.append(c.monstro.id) or {"xp": 1.0, "drops": []}, lambda: quedas.append(1))
    return z, abates, quedas


def ir_ate(z, alvo, folga=2.0):
    """Leva o jogador até perto de um ponto, passo a passo."""
    while math.dist(z.j.pos, alvo) > folga:
        z.aplicar({"tipo": "posicao", "t": z.t, "x": alvo[0], "z": alvo[1] - folga * 0.6})
        z.avancar(z.t + 0.5)
        if z.t > 300:
            raise AssertionError("não chegou")


class TestZona(unittest.TestCase):
    def test_varias_criaturas_espalhadas(self):
        z, _, _ = zona_com("lobo_cinzento")
        vivas = [c for c in z.criaturas if c.viva]
        self.assertGreaterEqual(len(vivas), 8)
        pts = pontos_de_origem(5)
        self.assertTrue(all(math.dist(a, b) >= 9.0 for i, a in enumerate(pts) for b in pts[i + 1:]))

    def test_criaturas_vagam_mas_ficam_perto_do_ponto(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.avancar(60.0)
        for c in z.criaturas:
            self.assertEqual(c.estado, "ociosa")
            self.assertLessEqual(math.dist(c.pos, c.ponto), 5.5)

    def test_aggro_por_proximidade_e_coelho_pacifico(self):
        self.assertEqual(raio_de_aggro(M["coelho_chifrudo"]), 0.0)
        z, _, _ = zona_com("lobo_cinzento")
        c = z.criaturas[0]
        ir_ate(z, c.pos, folga=raio_de_aggro(c.monstro) - 1.0)
        z.avancar(z.t + 0.2)
        self.assertEqual(c.estado, "combate")
        zc, _, _ = zona_com("coelho_chifrudo")
        cc = zc.criaturas[0]
        ir_ate(zc, cc.pos, folga=1.5)
        zc.avancar(zc.t + 2.0)
        self.assertEqual(cc.estado, "ociosa")

    def test_abater_recompensa_e_reaparece(self):
        z, abates, _ = zona_com("coelho_chifrudo")
        c = z.criaturas[0]
        ir_ate(z, c.pos, folga=2.0)
        z.aplicar({"tipo": "alvo", "t": z.t, "id": c.id})
        for _ in range(120):
            z.aplicar({"tipo": "posicao", "t": z.t, "x": c.pos[0], "z": c.pos[1] - 1.5})
            z.aplicar({"tipo": "habilidade", "t": z.t, "id": "golpe_firme", "alvo": c.id})
            z.avancar(z.t + 0.5)
            if not c.viva:
                break
        self.assertFalse(c.viva)
        self.assertEqual(abates, ["coelho_chifrudo"])
        self.assertTrue(any(e["tipo"] == "abateu" for e in z.eventos))
        z.avancar(z.t + RENASCIMENTO + 1)
        self.assertTrue(c.viva)

    def test_coleira_faz_desistir_e_curar(self):
        z, _, _ = zona_com("lobo_cinzento")
        c = z.criaturas[0]
        ir_ate(z, c.pos, folga=3.0)
        z.avancar(z.t + 0.5)
        self.assertEqual(c.estado, "combate")
        longe = (c.ponto[0] + (COLEIRA + 20) * (1 if c.ponto[0] < 0 else -1), c.ponto[1])
        for _ in range(80):
            z.aplicar({"tipo": "posicao", "t": z.t, "x": longe[0], "z": longe[1]})
            z.avancar(z.t + 0.5)
            if c.estado != "combate":
                break
        self.assertIn(c.estado, ("voltando", "ociosa"))
        z.avancar(z.t + 15)
        self.assertEqual(c.estado, "ociosa")
        self.assertEqual(c.vida, c.vida_total)

    def test_golpe_pesado_tem_aviso(self):
        z, _, _ = zona_com("javali_de_ferro", cb_de("guardiao"))
        c = z.criaturas[0]
        ir_ate(z, c.pos, folga=2.0)
        aviso = None
        for _ in range(400):
            z.avancar(z.t + 0.05)
            if c.pesado_ate > z.t:
                aviso = z.t
                break
        self.assertIsNotNone(aviso)
        self.assertTrue(any(e["tipo"] == "monstro_conjurando" for e in z.eventos))

    def test_jogador_cai_e_renasce_na_vila(self):
        z, _, quedas = zona_com("javali_de_ferro", cb_de("aprendiz"))
        c = z.criaturas[0]
        ir_ate(z, c.pos, folga=2.0)
        for _ in range(600):
            z.aplicar({"tipo": "posicao", "t": z.t, "x": c.pos[0], "z": c.pos[1] - 1.5})
            z.avancar(z.t + 0.5)
            if quedas:
                break
        self.assertEqual(len(quedas), 1)
        self.assertTrue(z.caido)
        z.avancar(z.t + 6)
        self.assertFalse(z.caido)
        self.assertEqual(z.j.hp, HP_DO_JOGADOR)
        self.assertEqual(z.j.pos, PONTO_DE_RENASCER)

    def test_sem_alvo_e_fora_de_alcance(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.aplicar({"tipo": "habilidade", "t": 0.0, "id": "golpe_firme", "alvo": None})
        z.aplicar({"tipo": "habilidade", "t": 0.0, "id": "golpe_firme", "alvo": z.criaturas[0].id})
        motivos = [e["motivo"] for e in z.eventos if e["tipo"] == "falhou"]
        self.assertEqual(motivos, ["nenhum alvo", "fora de alcance"])

    def test_entradas_invalidas(self):
        cb = cb_de("guerreiro")
        for e in ({"t": 1, "tipo": "voar"}, {"t": -1, "tipo": "cancelar"}, {"t": 1, "tipo": "habilidade", "id": "heranca_da_forja_primordial"},
                  {"t": 1, "tipo": "posicao", "x": 1e5, "z": 0}, {"t": 1, "tipo": "alvo", "id": 7}):
            with self.assertRaises(ErroDaZona):
                traduzir([e], cb)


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

    def test_entrar_lutar_e_o_mundo_sente(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        ini = self.s.entrar_na_zona(tk, "campo_aberto")
        zid = ini["zona_viva"]
        self.assertEqual(ini["nome"], "Campo Aberto")
        criaturas = ini["retrato"]["criaturas"]
        self.assertGreaterEqual(len(criaturas), 8)
        viva = self.s.zonas_vivas[zid]["viva"]
        alvo = min((c for c in viva.criaturas if c.viva), key=lambda c: math.dist(c.pos, (0, 0)))
        antes = self.s.ciclo.aberto.disponivel(alvo.monstro.id)
        t0 = 0.0
        r = None
        for _ in range(400):
            self.rel.t += 0.25
            agora = self.rel.t - self.s.zonas_vivas[zid]["inicio"]
            ent = [{"tipo": "posicao", "t": agora, "x": alvo.pos[0], "z": alvo.pos[1] - 2.0},
                   {"tipo": "alvo", "t": agora, "id": alvo.id}]
            for h in ("investida", "golpe_firme", "lamina_ressoante"):
                if self.s.visitantes[tk].combatente.habilidades and any(x.id == h for x in self.s.visitantes[tk].combatente.habilidades):
                    ent.append({"tipo": "habilidade", "t": agora, "id": h, "alvo": alvo.id})
            r = self.s.entradas_da_zona(zid, tk, ent, 0)
            if any(e["tipo"] == "abateu" and e["criatura"] == alvo.id for e in r["eventos"]):
                break
        abate = [e for e in r["eventos"] if e["tipo"] == "abateu"]
        self.assertTrue(abate)
        self.assertGreater(abate[0]["xp"], 0)
        if not abate[0].get("errante") and not alvo.errante:
            self.assertEqual(self.s.ciclo.aberto.disponivel(alvo.monstro.id), antes - 1)
        fim = self.s.sair_da_zona(zid, tk)
        self.assertGreaterEqual(fim["abates"], 1)
        self.assertNotIn(zid, self.s.zonas_vivas)

    def test_nao_ocupa_mais_que_o_territorio(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        zid = self.s.entrar_na_zona(tk, "campo_aberto")["zona_viva"]
        viva = self.s.zonas_vivas[zid]["viva"]
        cont = {}
        for c in viva.criaturas:
            if c.viva and not c.errante:
                cont[c.monstro.id] = cont.get(c.monstro.id, 0) + 1
        for mid, n in cont.items():
            self.assertLessEqual(n, self.s.ciclo.aberto.disponivel(mid))

    def test_acao_do_futuro_recusada(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        zid = self.s.entrar_na_zona(tk, "campo_aberto")["zona_viva"]
        with self.assertRaises(ErroDoServico):
            self.s.entradas_da_zona(zid, tk, [{"tipo": "cancelar", "t": 50.0}])

    def test_eventos_desde(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        ini = self.s.entrar_na_zona(tk, "campo_aberto")
        ultimo = max(e["n"] for e in ini["retrato"]["eventos"])
        r = self.s.entradas_da_zona(ini["zona_viva"], tk, [], ultimo)
        self.assertTrue(all(e["n"] > ultimo for e in r["eventos"]))


if __name__ == "__main__":
    unittest.main()
