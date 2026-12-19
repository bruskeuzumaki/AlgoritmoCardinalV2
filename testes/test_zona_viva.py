"""Zona viva compartilhada: criaturas do território, aggro, coleira, golpe pesado, reaparecimento, vários jogadores,
ameaça, recompensa por participação, grupos e reanimação."""

import math
import unittest

from cardinal import zona_viva as zv
from cardinal.bestiario import BESTIARIO
from cardinal.combate_gestos import HP_DO_JOGADOR
from cardinal.zona_viva import (ALCANCE_DE_REANIMAR, CAIDO_MAX, COLEIRA, PONTO_DE_RENASCER, RENASCER_SOZINHO,
                                RENASCIMENTO, TEMPO_DE_REANIMAR, VIDA_AO_REANIMAR, ErroDaZona, ZonaViva,
                                pontos_de_origem, raio_de_aggro, traduzir)
from cardinal.servico import ErroDoServico, Servico
from testes.test_combate_classico import cb_de

M = {m.id: m for m in BESTIARIO}


def zona_com(monstro_id, semente=5, grupos=None):
    abates, quedas = [], []

    def ao_abater(c, pids):
        abates.append((c.monstro.id, tuple(pids)))
        return {p: {"xp": 1.0, "drops": []} for p in pids}

    z = ZonaViva("campo_aberto", semente, lambda: (M[monstro_id], M[monstro_id].patamar, False), ao_abater,
                 quedas.append, (grupos or {}).get)
    return z, abates, quedas


def ir_ate(z, pid, alvo, folga=2.0):
    """Leva o jogador até perto de um ponto, passo a passo."""
    j = z.jogadores[pid]
    while math.dist(j.pos, alvo) > folga:
        z.aplicar(pid, {"tipo": "posicao", "x": alvo[0], "z": alvo[1] - folga * 0.6})
        z.avancar(z.t + 0.5)
        if z.t > 300:
            raise AssertionError("não chegou")


def bater_ate_matar(z, pids, c, habilidade="golpe_firme", limite=240):
    for _ in range(limite):
        for pid in pids:
            z.aplicar(pid, {"tipo": "posicao", "x": c.pos[0], "z": c.pos[1] - 1.5})
            z.aplicar(pid, {"tipo": "habilidade", "id": habilidade, "alvo": c.id})
        z.avancar(z.t + 0.5)
        if not c.viva:
            return
    raise AssertionError("não matou")


def eventos_de(z, pid, tipo):
    return [e for e in z.retrato(pid)["eventos"] if e["tipo"] == tipo]


class TestAtrasoDaRede(unittest.TestCase):
    """Quem corre não pode ser puxado de volta porque a rede ou o servidor engasgou."""

    def zona(self):
        v = zv.ZonaViva("campo_aberto", 5, lambda: None, lambda c, p: {})
        return v, v.entrar("a", cb_de("guerreiro"))

    def test_recupera_um_engasgo_na_hora(self):
        v, j = self.zona()
        v.avancar(1.0)
        v.aplicar("a", {"tipo": "posicao", "x": 4.2, "z": 0.0})            # 0,6 s de corrida chegando de uma vez
        v.avancar(1.1)
        self.assertAlmostEqual(j.pos[0], 4.2, places=2)

    def test_a_media_continua_limitada(self):
        v, j = self.zona()
        v.avancar(1.0)
        for i in range(50):
            v.aplicar("a", {"tipo": "posicao", "x": 150.0, "z": 0.0})
            v.avancar(1.0 + (i + 1) * 0.1)
        self.assertLess(j.pos[0], 7.0 * 1.3 * (5.0 + zv.FOLEGO) + 0.5)


class TestInvestidaComAtraso(unittest.TestCase):
    """A posição de antes da investida pode chegar depois dela: não pode puxar o jogador de volta."""

    def preparar(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos, folga=14.0)
        j = z.jogadores["a"]
        antes, salto = j.pos, z.retrato("a")["jogador"]["salto"]
        z.aplicar("a", {"tipo": "habilidade", "id": "investida", "alvo": c.id})
        self.assertGreater(math.dist(antes, j.pos), 5.0)
        return z, j, antes, salto

    def test_posicao_atrasada_com_salto_antigo_e_ignorada(self):
        z, j, antes, salto = self.preparar()
        chegada = j.pos
        self.assertEqual(z.retrato("a")["jogador"]["salto"], salto + 1)
        z.avancar(z.t + 0.8)
        z.aplicar("a", {"tipo": "posicao", "x": antes[0], "z": antes[1], "salto": salto})
        z.avancar(z.t + 1.0)
        self.assertLess(math.dist(j.pos, chegada), 0.01)

    def test_depois_de_saber_do_salto_anda_normalmente(self):
        z, j, antes, salto = self.preparar()
        z.aplicar("a", {"tipo": "posicao", "x": antes[0], "z": antes[1], "salto": salto + 1})
        z.avancar(z.t + 3.0)
        self.assertLess(math.dist(j.pos, antes), 0.5)

    def test_cliente_que_nao_manda_salto(self):
        z, j, antes, _ = self.preparar()
        chegada = j.pos
        z.aplicar("a", {"tipo": "posicao", "x": antes[0], "z": antes[1]})
        z.avancar(z.t + 0.6)
        self.assertLess(math.dist(j.pos, chegada), 0.01)
        z.aplicar("a", {"tipo": "posicao", "x": antes[0], "z": antes[1]})      # passada a folga, é vontade dele
        z.avancar(z.t + 3.0)
        self.assertLess(math.dist(j.pos, antes), 0.5)

    def test_traduzir_confere_o_salto(self):
        cb = cb_de("guerreiro")
        self.assertEqual(traduzir([{"tipo": "posicao", "t": 1, "x": 0, "z": 0, "salto": 2}], cb)[0]["salto"], 2)
        self.assertNotIn("salto", traduzir([{"tipo": "posicao", "t": 1, "x": 0, "z": 0}], cb)[0])
        for ruim in ("2", 1.5, True, -1):
            with self.assertRaises(ErroDaZona):
                traduzir([{"tipo": "posicao", "t": 1, "x": 0, "z": 0, "salto": ruim}], cb)


class TestZona(unittest.TestCase):
    def test_varias_criaturas_espalhadas(self):
        z, _, _ = zona_com("lobo_cinzento")
        self.assertGreaterEqual(len([c for c in z.criaturas if c.viva]), 8)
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
        z.entrar("a", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos, folga=raio_de_aggro(c.monstro) - 1.0)
        z.avancar(z.t + 0.2)
        self.assertEqual(c.estado, "combate")
        self.assertEqual(c.alvo, "a")
        zc, _, _ = zona_com("coelho_chifrudo")
        zc.entrar("a", cb_de("guerreiro"))
        cc = zc.criaturas[0]
        ir_ate(zc, "a", cc.pos, folga=1.5)
        zc.avancar(zc.t + 2.0)
        self.assertEqual(cc.estado, "ociosa")

    def test_abater_recompensa_e_reaparece(self):
        z, abates, _ = zona_com("coelho_chifrudo")
        z.entrar("a", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos)
        bater_ate_matar(z, ["a"], c)
        self.assertEqual(abates, [("coelho_chifrudo", ("a",))])
        ab = eventos_de(z, "a", "abateu")
        self.assertEqual(len(ab), 1)
        self.assertEqual(ab[0]["xp"], 1.0)
        z.avancar(z.t + RENASCIMENTO + 1)
        self.assertTrue(c.viva)

    def test_coleira_faz_desistir_e_curar(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos, folga=3.0)
        z.avancar(z.t + 0.5)
        self.assertEqual(c.estado, "combate")
        longe = (c.ponto[0] + (COLEIRA + 20) * (1 if c.ponto[0] < 0 else -1), c.ponto[1])
        for _ in range(80):
            z.aplicar("a", {"tipo": "posicao", "x": longe[0], "z": longe[1]})
            z.avancar(z.t + 0.5)
            if c.estado != "combate":
                break
        self.assertIn(c.estado, ("voltando", "ociosa"))
        z.avancar(z.t + 15)
        self.assertEqual(c.estado, "ociosa")
        self.assertEqual(c.vida, c.vida_total)
        self.assertEqual(c.ameaca, {})

    def test_golpe_pesado_tem_aviso(self):
        z, _, _ = zona_com("javali_de_ferro")
        z.entrar("a", cb_de("guardiao"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos)
        for _ in range(400):
            z.avancar(z.t + 0.05)
            if c.pesado_ate > z.t:
                break
        self.assertGreater(c.pesado_ate, z.t)
        self.assertTrue(eventos_de(z, "a", "monstro_conjurando"))

    def test_jogador_sozinho_cai_e_renasce_na_vila(self):
        z, _, quedas = zona_com("javali_de_ferro")
        z.entrar("a", cb_de("aprendiz"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos)
        for _ in range(600):
            z.aplicar("a", {"tipo": "posicao", "x": c.pos[0], "z": c.pos[1] - 1.5})
            z.avancar(z.t + 0.5)
            if quedas:
                break
        self.assertEqual(quedas, ["a"])
        j = z.jogadores["a"]
        self.assertTrue(j.caido(z.t))
        self.assertLessEqual(j.caido_ate - z.t, RENASCER_SOZINHO)
        z.avancar(z.t + RENASCER_SOZINHO + 1)
        self.assertFalse(j.caido(z.t))
        self.assertEqual(j.hp, HP_DO_JOGADOR)
        self.assertEqual(j.pos, PONTO_DE_RENASCER)

    def test_sem_alvo_e_fora_de_alcance(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        z.aplicar("a", {"tipo": "habilidade", "id": "golpe_firme", "alvo": None})
        z.aplicar("a", {"tipo": "habilidade", "id": "golpe_firme", "alvo": z.criaturas[0].id})
        self.assertEqual([e["motivo"] for e in eventos_de(z, "a", "falhou")], ["nenhum alvo", "fora de alcance"])

    def test_atacar_comeca_a_luta_sem_gastar_habilidade(self):
        z, abates, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        j, c = z.jogadores["a"], z.criaturas[0]
        c.estado, c.pos = "ociosa", c.ponto
        j.pos = j.desejado = (c.ponto[0], c.ponto[1] - 2.0)
        j.embainhada = True
        z.aplicar("a", {"tipo": "atacar", "alvo": c.id})
        self.assertFalse(j.embainhada)
        z.avancar(z.t + 0.3)
        self.assertEqual(["automatico"], [e["fonte"] for e in eventos_de(z, "a", "dano")])
        self.assertEqual(("combate", c.id, True), (c.estado, z.retrato("a")["jogador"]["atacando"], z.retrato("a")["jogador"]["ao_alcance"]))
        self.assertEqual({}, j.recargas)

    def test_atacar_de_longe_espera_chegar_perto(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        j, c = z.jogadores["a"], z.criaturas[0]
        c.estado, c.pos = "ociosa", (j.pos[0], j.pos[1] + 30.0)
        z.aplicar("a", {"tipo": "atacar", "alvo": c.id})
        z.avancar(z.t + 0.2)
        self.assertEqual(([], False, "ociosa"), (eventos_de(z, "a", "dano"), z.retrato("a")["jogador"]["ao_alcance"], c.estado))

    def test_quem_foge_so_apanha_se_mandarem_de_novo(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        j, c = z.jogadores["a"], z.criaturas[0]
        c.estado, c.pos = "ociosa", c.ponto
        j.pos = j.desejado = (c.ponto[0], c.ponto[1] - 1.0)
        z.aplicar("a", {"tipo": "atacar", "alvo": c.id})
        c.foge, c.vida = True, zv.VIDA_DE_FUGIR * c.vida_total + 0.5 * z._golpe(j, c) * zv.FATOR_AUTOMATICO
        z.avancar(z.t + 0.1)
        self.assertEqual(("fugindo", ""), (c.estado, z.retrato("a")["jogador"]["atacando"]))
        n, j.prox_auto = len(eventos_de(z, "a", "dano")), 0.0
        c.pos, c.vida = j.pos, c.vida_total * 0.1
        z.avancar(z.t + 0.1)
        self.assertEqual(n, len(eventos_de(z, "a", "dano")))
        z.aplicar("a", {"tipo": "atacar", "alvo": c.id})
        z.avancar(z.t + 0.1)
        self.assertEqual(n + 1, len(eventos_de(z, "a", "dano")))

    def test_trocar_de_alvo_leva_o_golpe_so_para_quem_ja_o_ataca(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        j, (c, d) = z.jogadores["a"], z.criaturas[:2]
        z.aplicar("a", {"tipo": "atacar", "alvo": c.id})
        z.aplicar("a", {"tipo": "alvo", "id": d.id})
        self.assertEqual(c.id, j.engajado)                                  # só olhar um bicho quieto não puxa briga
        z._provocar(d, "a", 1.0)
        z.aplicar("a", {"tipo": "alvo", "id": d.id})
        self.assertEqual(d.id, j.engajado)

    def test_entradas_invalidas(self):
        cb = cb_de("guerreiro")
        for e in ({"t": 1, "tipo": "voar"}, {"t": -1, "tipo": "cancelar"},
                  {"t": 1, "tipo": "habilidade", "id": "heranca_da_forja_primordial"},
                  {"t": 1, "tipo": "posicao", "x": 1e5, "z": 0}, {"t": 1, "tipo": "alvo", "id": 7},
                  {"t": 1, "tipo": "reanimar"}, {"t": 1, "tipo": "atacar"}):
            with self.assertRaises(ErroDaZona):
                traduzir([e], cb)


class TestVariosJogadores(unittest.TestCase):
    def test_eventos_privados_so_para_o_dono(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))
        z.aplicar("a", {"tipo": "habilidade", "id": "golpe_firme", "alvo": None})
        self.assertEqual(len(eventos_de(z, "a", "falhou")), 1)
        self.assertEqual(eventos_de(z, "b", "falhou"), [])
        r = z.retrato("b")
        self.assertEqual([o["id"] for o in r["outros"]], ["a"])
        self.assertEqual(r["jogador"]["id"], "b")

    def test_so_quem_feriu_ganha_recompensa(self):
        z, abates, _ = zona_com("coelho_chifrudo")
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))       # fica parado perto: não participa
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos)
        ir_ate(z, "b", c.pos, folga=3.0)
        bater_ate_matar(z, ["a"], c)
        self.assertEqual(abates, [("coelho_chifrudo", ("a",))])
        self.assertEqual(len(eventos_de(z, "a", "abateu")), 1)
        self.assertEqual(eventos_de(z, "b", "abateu"), [])
        vista = eventos_de(z, "b", "abatida")
        self.assertEqual(len(vista), 1)
        self.assertEqual(vista[0]["participantes"], ["a"])
        self.assertNotIn("xp", vista[0])

    def test_dois_que_ferem_ganham_os_dois_e_o_mundo_sente_uma_vez(self):
        z, abates, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos)
        ir_ate(z, "b", c.pos)
        bater_ate_matar(z, ["a", "b"], c)
        self.assertEqual(len(abates), 1)
        self.assertEqual(abates[0][1], ("a", "b"))
        self.assertEqual(len(eventos_de(z, "a", "abateu")), 1)
        self.assertEqual(len(eventos_de(z, "b", "abateu")), 1)

    def test_criatura_persegue_quem_tem_mais_ameaca(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("aprendiz"))
        z.entrar("b", cb_de("guerreiro"))
        c = z.criaturas[0]
        c.estado = "combate"
        c.ameaca = {"a": 5.0}
        z._escolher_alvo(c)
        self.assertEqual(c.alvo, "a")
        z.jogadores["b"].pos = c.pos
        z._ferir(z.jogadores["b"], c, 20.0, "teste")
        self.assertEqual(c.alvo, "b")
        z.jogadores["b"].caido_ate = z.t + 10        # caído não é perseguido
        z._escolher_alvo(c)
        self.assertEqual(c.alvo, "a")
        z.sair("a")
        z._escolher_alvo(c)
        self.assertIsNone(c.alvo)

    def test_retrato_marca_contra_quem(self):
        z, _, _ = zona_com("lobo_cinzento")
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos, folga=3.0)
        z.avancar(z.t + 0.2)
        ca = next(x for x in z.retrato("a")["criaturas"] if x["id"] == c.id)
        cbb = next(x for x in z.retrato("b")["criaturas"] if x["id"] == c.id)
        self.assertTrue(ca["contra_voce"])
        self.assertFalse(cbb["contra_voce"])
        self.assertEqual(cbb["alvo_de"], "a")


class TestLutaLonge(unittest.TestCase):
    def test_golpe_em_bicho_que_nao_se_ve_nao_chega_a_quem_esta_longe(self):
        """Visto no jogo em 17/12/2026: com muitos companheiros, os números das lutas deles subiam no corpo de quem estava longe."""
        z, _, _ = zona_com("lobo_cinzento")
        for pid in ("perto", "longe"):
            z.entrar(pid, cb_de("guerreiro"))
        c = z.criaturas[0]
        z.jogadores["perto"].pos = z.jogadores["perto"].desejado = (c.pos[0], c.pos[1] - 2.0)
        z.jogadores["longe"].pos = z.jogadores["longe"].desejado = (c.pos[0] + zv.VISTA_DOS_BICHOS + 20.0, c.pos[1])
        z._ferir(z.jogadores["perto"], c, 1.0, "automatico")
        self.assertEqual((len(eventos_de(z, "perto", "dano")), eventos_de(z, "longe", "dano")), (1, []))
        z._ferir(z.jogadores["perto"], c, 1e9, "automatico")
        self.assertEqual((len(eventos_de(z, "perto", "abateu")), eventos_de(z, "longe", "abatida")), (1, []))


class TestReanimar(unittest.TestCase):
    def _caido(self, grupos):
        z, _, _ = zona_com("lobo_cinzento", grupos=grupos)
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))
        c = z.criaturas[0]
        ir_ate(z, "a", c.pos, folga=3.0)
        ir_ate(z, "b", c.pos, folga=3.0)
        z.jogadores["a"].hp = 0.1
        z.jogadores["a"].defesa_ate = -1
        for _ in range(400):
            z.avancar(z.t + 0.1)
            if z.jogadores["a"].caido(z.t):
                break
        self.assertTrue(z.jogadores["a"].caido(z.t))
        return z

    def test_com_aliado_espera_mais_e_e_reanimado(self):
        z = self._caido({"a": "g1", "b": "g1"})
        a, b = z.jogadores["a"], z.jogadores["b"]
        self.assertGreater(a.caido_ate - z.t, CAIDO_MAX - 1)
        b.pos = b.desejado = (a.pos[0] + ALCANCE_DE_REANIMAR - 1, a.pos[1])
        for c in z.criaturas:                    # tira as criaturas do campo para a canalização não ser interrompida
            c.estado, c.renasce_em = "morta", z.t + 999
        z.aplicar("b", {"tipo": "reanimar", "alvo": "a"})
        self.assertTrue(eventos_de(z, "b", "reanimando"))
        z.avancar(z.t + TEMPO_DE_REANIMAR + 0.1)
        self.assertFalse(a.caido(z.t))
        self.assertAlmostEqual(a.hp, HP_DO_JOGADOR * VIDA_AO_REANIMAR, delta=2.0)
        self.assertTrue(eventos_de(z, "a", "reanimado"))

    def test_mexer_interrompe_e_fora_do_grupo_nao_pode(self):
        z = self._caido({"a": "g1", "b": "g1"})
        a, b = z.jogadores["a"], z.jogadores["b"]
        b.pos = b.desejado = (a.pos[0] + 1, a.pos[1])
        for c in z.criaturas:
            c.estado, c.renasce_em = "morta", z.t + 999
        z.aplicar("b", {"tipo": "reanimar", "alvo": "a"})
        z.avancar(z.t + 0.5)
        z.aplicar("b", {"tipo": "posicao", "x": b.pos[0] + 10, "z": b.pos[1]})
        z.avancar(z.t + TEMPO_DE_REANIMAR)
        self.assertTrue(a.caido(z.t))
        self.assertTrue(any(e["motivo"] == "você se moveu" for e in eventos_de(z, "b", "interrompida")))
        z2 = self._caido({})
        z2.jogadores["b"].pos = z2.jogadores["a"].pos
        z2.aplicar("b", {"tipo": "reanimar", "alvo": "a"})
        self.assertTrue(any("grupo" in e["motivo"] for e in eventos_de(z2, "b", "falhou")))
        self.assertLessEqual(z2.jogadores["a"].caido_ate - z2.t, RENASCER_SOZINHO)

    def test_caido_pode_pedir_para_renascer(self):
        z = self._caido({"a": "g1", "b": "g1"})
        z.aplicar("a", {"tipo": "renascer"})
        a = z.jogadores["a"]
        self.assertFalse(a.caido(z.t))
        self.assertEqual(a.pos, PONTO_DE_RENASCER)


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

    def tearDown(self):
        for zid, z in list(self.s.zonas_vivas.items()):
            self.s.sair_da_zona(zid, z["token"])

    def viva(self):
        return self.s.zonas_compartilhadas["campo_aberto"]["viva"]

    def test_entrar_lutar_e_o_mundo_sente(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        ini = self.s.entrar_na_zona(tk, "campo_aberto")
        zid = ini["zona_viva"]
        self.assertEqual(ini["nome"], "Campo Aberto")
        self.assertGreaterEqual(len(ini["retrato"]["criaturas"]), 8)
        self.assertEqual(ini["retrato"]["jogador"]["id"], ini["id"])
        alvo = min((c for c in self.viva().criaturas if c.viva), key=lambda c: math.dist(c.pos, (0, 0)))
        antes = self.s.ciclo.aberto.disponivel(alvo.monstro.id)
        habs = {h.id for h in self.s.visitantes[tk].combatente.habilidades}
        abate = []
        for _ in range(400):
            self.rel.t += 0.25
            agora = self.rel.t - self.s.zonas_vivas[zid]["inicio"]
            ent = [{"tipo": "posicao", "t": agora, "x": alvo.pos[0], "z": alvo.pos[1] - 2.0},
                   {"tipo": "alvo", "t": agora, "id": alvo.id}]
            ent += [{"tipo": "habilidade", "t": agora, "id": h, "alvo": alvo.id}
                    for h in ("investida", "golpe_firme", "lamina_ressoante") if h in habs]
            r = self.s.entradas_da_zona(zid, tk, ent, 0)
            abate = [e for e in r["eventos"] if e["tipo"] == "abateu" and e["criatura"] == alvo.id]
            if abate:
                break
        self.assertTrue(abate)
        self.assertGreater(abate[0]["xp"], 0)
        self.assertNotIn("para", abate[0])
        if not alvo.errante:
            self.assertEqual(self.s.ciclo.aberto.disponivel(alvo.monstro.id), antes - 1)
        fim = self.s.sair_da_zona(zid, tk)
        self.assertGreaterEqual(fim["abates"], 1)
        self.assertNotIn(zid, self.s.zonas_vivas)
        self.assertNotIn("campo_aberto", self.s.zonas_compartilhadas)      # vazia: dorme

    def test_nao_ocupa_mais_que_o_territorio(self):
        tk = self.s.novo_visitante("guerreiro")["token"]
        self.s.entrar_na_zona(tk, "campo_aberto")
        cont = {}
        for c in self.viva().criaturas:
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

    def test_dois_visitantes_na_mesma_zona_cada_um_no_seu_relogio(self):
        a = self.s.novo_visitante("guerreiro")
        ia = self.s.entrar_na_zona(a["token"], "campo_aberto")
        self.rel.t += 40.0
        b = self.s.novo_visitante("guardiao")
        ib = self.s.entrar_na_zona(b["token"], "campo_aberto")
        self.assertEqual(len(self.viva().jogadores), 2)
        self.assertAlmostEqual(ib["retrato"]["t"], 0.0, places=1)          # relógio do b começa na entrada dele
        self.assertEqual([o["apelido"] for o in ib["retrato"]["outros"]], [a["apelido"]])
        self.assertFalse(any(e["n"] <= max((x["n"] for x in ia["retrato"]["eventos"]), default=0)
                             and e["tipo"] == "apareceu" for e in ib["retrato"]["eventos"]))
        self.rel.t += 1.0
        ra = self.s.entradas_da_zona(ia["zona_viva"], a["token"], [{"tipo": "posicao", "t": 40.9, "x": 3, "z": 3}], 0)
        rb = self.s.entradas_da_zona(ib["zona_viva"], b["token"], [{"tipo": "posicao", "t": 0.9, "x": -3, "z": 3}], 0)
        self.assertAlmostEqual(ra["t"], 41.0, places=1)
        self.assertAlmostEqual(rb["t"], 1.0, places=1)
        self.assertNotIn(a["token"], str(rb))                                # o token nunca vaza

    def test_ocioso_sai_da_zona(self):
        a = self.s.novo_visitante("guerreiro")
        ia = self.s.entrar_na_zona(a["token"], "campo_aberto")
        b = self.s.novo_visitante("guerreiro")
        ib = self.s.entrar_na_zona(b["token"], "campo_aberto")
        for _ in range(8):
            self.rel.t += 10.0
            t = self.rel.t - self.s.zonas_vivas[ib["zona_viva"]]["inicio"]
            self.s.entradas_da_zona(ib["zona_viva"], b["token"], [{"tipo": "cancelar", "t": t}], 0)
        self.assertNotIn(ia["zona_viva"], self.s.zonas_vivas)
        self.assertEqual(list(self.viva().jogadores), [ib["id"]])


class TestGrupos(unittest.TestCase):
    def setUp(self):
        self.rel = _Relogio()
        self.s = Servico(semente=3, dias=2, relogio=self.rel, n_jogadores=8)
        self.a, self.b, self.c = (self.s.novo_visitante("guerreiro") for _ in range(3))

    def test_apelido(self):
        self.assertTrue(self.a["apelido"])
        p = self.s.mudar_apelido(self.a["token"], "  Kirito  ")
        self.assertEqual(p["apelido"], "Kirito")
        with self.assertRaises(ErroDoServico):
            self.s.mudar_apelido(self.b["token"], "kirito")
        for ruim in ("ab", "x" * 30, "<script>", 7):
            with self.assertRaises(ErroDoServico):
                self.s.mudar_apelido(self.b["token"], ruim)

    def test_convidar_aceitar_sair(self):
        self.s.mudar_apelido(self.b["token"], "Asuna")
        g = self.s.convidar(self.a["token"], "asuna")
        self.assertTrue(g["grupo"]["voce_lidera"])
        conv = self.s.grupo(self.b["token"])["convites"]
        self.assertEqual(len(conv), 1)
        g = self.s.aceitar_convite(self.b["token"], conv[0]["grupo"])
        self.assertEqual(len(g["grupo"]["membros"]), 2)
        self.assertNotIn(self.a["token"], str(g))
        with self.assertRaises(ErroDoServico):
            self.s.convidar(self.c["token"], "Asuna")        # já está num grupo
        self.s.sair_do_grupo(self.a["token"])                # sobra um: o grupo se desfaz
        self.assertIsNone(self.s.grupo(self.b["token"])["grupo"])

    def test_recusar_convite(self):
        self.s.mudar_apelido(self.b["token"], "Silica")
        gid = self.s.convidar(self.a["token"], "Silica")["grupo"]["id"]
        self.assertEqual(self.s.recusar_convite(self.b["token"], gid)["convites"], [])
        with self.assertRaises(ErroDoServico):
            self.s.aceitar_convite(self.b["token"], gid)
        self.assertEqual(self.s.recusar_convite(self.b["token"], None)["convites"], [])     # lixo não derruba

    def test_convite_vence(self):
        self.s.mudar_apelido(self.b["token"], "Klein")
        gid = self.s.convidar(self.a["token"], "Klein")["grupo"]["id"]
        self.rel.t += 500
        with self.assertRaises(ErroDoServico):
            self.s.aceitar_convite(self.b["token"], gid)

    def test_grupo_vale_na_zona(self):
        self.s.mudar_apelido(self.b["token"], "Agil")
        gid = self.s.convidar(self.a["token"], "Agil")["grupo"]["id"]
        self.s.aceitar_convite(self.b["token"], gid)
        self.s.entrar_na_zona(self.a["token"], "campo_aberto")
        ib = self.s.entrar_na_zona(self.b["token"], "campo_aberto")
        outro = ib["retrato"]["outros"][0]
        self.assertTrue(outro["grupo"])
        self.assertEqual(ib["retrato"]["jogador"]["grupo"], gid)
        self.assertEqual(self.s.grupo(self.a["token"])["grupo"]["membros"][1]["zona"], "campo_aberto")


if __name__ == "__main__":
    unittest.main()
