"""As combinações: uma classe prepara, outra aproveita. Quem prepara não ganha o bônus que deixou para os outros."""
import unittest

from cardinal import artes, habilidades
from testes.test_artes import tipos, usar, zona

H = habilidades.HABILIDADES


def tontear(z, quem="p0"):
    z.jogadores[quem].pos = (0.0, 9.0)                               # dentro do alcance da investida
    c = z.criaturas[0]
    z._efeito(z.jogadores[quem], H["investida"], c)
    return c


class TestTonto(unittest.TestCase):
    def test_o_bicho_tonto_apanha_mais_de_quem_nao_o_deixou_assim(self):
        z = zona("guerreiro", "cacador")
        c = z.criaturas[0]
        base = z._golpe(z.jogadores["p1"], c)
        tontear(z)
        self.assertGreater(c.atordoada_ate, z.t)
        self.assertAlmostEqual(z._golpe(z.jogadores["p1"], c) / base, 1.0 + artes.TONTO_FERE)

    def test_quem_deixou_tonto_nao_ganha_o_proprio_bonus(self):
        z = zona("guerreiro", "cacador")
        c = z.criaturas[0]
        base = z._golpe(z.jogadores["p0"], c)
        tontear(z)
        self.assertAlmostEqual(z._golpe(z.jogadores["p0"], c), base)

    def test_passado_o_tonto_o_bonus_acaba(self):
        z = zona("guerreiro", "cacador")
        c = tontear(z)
        base = z._golpe(z.jogadores["p1"], c) / (1.0 + artes.TONTO_FERE)
        z.t = c.atordoada_ate + 0.1
        self.assertAlmostEqual(z._golpe(z.jogadores["p1"], c), base)


class TestBando(unittest.TestCase):
    def _luta(self, *quem):
        z = zona(*quem)
        c = z.criaturas[0]
        for pid in z.jogadores:
            z._provocar(c, pid, 1.0)
        c.pos = c.destino = (0.0, 6.0)
        return z, c

    def test_a_coura_chama_o_bicho_para_o_guardiao_e_o_reune(self):
        z, c = self._luta("guardiao", "mago")
        z.jogadores["p1"].reserva = 0.0
        c.ameaca["p1"] = 50.0                                         # o mago era o alvo
        z._escolher_alvo(c)
        self.assertEqual(c.alvo, "p1")
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        self.assertEqual(c.alvo, "p0")
        self.assertGreater(c.reunida_ate, z.t)
        self.assertTrue(z.retrato("p1")["criaturas"][0]["reunida"])

    def test_a_chuva_de_fogo_do_mago_fere_mais_o_bando_reunido(self):
        def dano(reunido):
            z, c = self._luta("guardiao", "mago")
            z.jogadores["p1"].reserva = 100.0
            if reunido:
                z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
            z.jogadores["p1"].calor = 100.0
            usar(z, "p1", "chuva_de_forja", esperar=2.0)
            return next(e["valor"] for e in tipos(z, "dano") if e["fonte"] == "chuva_de_forja")
        self.assertAlmostEqual(dano(True) / dano(False), 1.0 + artes.REUNIDO_FERE, 2)

    def test_um_aviso_por_arte_e_nao_um_por_bicho(self):
        z = zona("guardiao", "mago", bichos=3)
        for c in z.criaturas:
            c.pos = c.destino = (0.0, 6.0)
            for pid in z.jogadores:
                z._provocar(c, pid, 1.0)
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        z.jogadores["p1"].reserva = 100.0
        usar(z, "p1", "chuva_de_forja", esperar=2.0)
        self.assertEqual(len(tipos(z, "combinou")), 1)

    def test_bicho_de_outro_grupo_nao_e_puxado(self):
        z = zona("guardiao", "mago")
        c = z.criaturas[0]
        c.pos = c.destino = (0.0, 6.0)
        z.entrar("estranho", __import__("estudos.caminhos", fromlist=["x"]).combatente("guerreiro"))
        z.grupo_de = lambda p: "g" if p in ("p0", "p1") else None
        z._provocar(c, "estranho", 5.0)
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        self.assertLess(c.reunida_ate, 0)

    def test_quem_reuniu_nao_ganha_o_bonus_sozinho(self):
        z, c = self._luta("guardiao")
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        self.assertEqual(z._reunido(z.jogadores["p0"], c), 1.0)

    def test_chefe_de_andar_nao_e_reunido(self):
        z = zona("guardiao", "mago", monstro="rei_golem")
        c = z.criaturas[0]
        z._provocar(c, "p1", 1.0)
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        self.assertLess(c.reunida_ate, 0)

    def test_o_bonus_some_quando_o_bicho_renasce(self):
        z, c = self._luta("guardiao", "mago")
        z._efeito(z.jogadores["p0"], H["couraca_de_ferro"], None)
        c.atordoada_de = "p0"
        z._vestir_criatura(c, c.monstro, c.patamar, False)
        self.assertEqual((c.reunida_ate < 0, c.reunida_de, c.atordoada_de), (True, "", ""))


class TestBrasa(unittest.TestCase):
    def _reparar(self, *quem):
        z = zona(*quem)
        z.ao_reparar = lambda pid, raio, quanto: 1
        z.jogadores["p1"].reserva = 10.0
        z._efeito(z.jogadores["p0"], H["reparo_de_campo"], None)
        return z

    def test_o_reparo_do_ferreiro_devolve_calor_ao_mago(self):
        z = self._reparar("ferreiro", "mago")
        self.assertAlmostEqual(z.jogadores["p1"].reserva, 10.0 + artes.CALOR_DO_REPARO)
        self.assertEqual([(e["jogador"], e["com"]) for e in tipos(z, "combinou")], [("p1", "p0")])

    def test_quem_nao_junta_calor_nao_ganha_nada(self):
        z = self._reparar("ferreiro", "guerreiro")
        self.assertEqual(tipos(z, "combinou"), [])

    def test_o_ferreiro_nao_se_aquece_sozinho(self):
        z = self._reparar("ferreiro", "mago")
        self.assertEqual(z.jogadores["p0"].reserva, 0.0)

    def test_nao_passa_de_cem_nem_fere_o_mago(self):
        z = zona("ferreiro", "mago")
        z.ao_reparar = lambda pid, raio, quanto: 1
        m = z.jogadores["p1"]
        m.reserva, hp = 90.0, m.hp
        z._efeito(z.jogadores["p0"], H["reparo_de_campo"], None)
        self.assertEqual((m.reserva, m.hp), (100.0, hp))

    def test_a_sacerdotisa_nao_ganha_voz(self):
        z = zona("ferreiro", "sacerdotisa")
        z.ao_reparar = lambda pid, raio, quanto: 1
        antes = z.jogadores["p1"].reserva
        z._efeito(z.jogadores["p0"], H["reparo_de_campo"], None)
        self.assertEqual((z.jogadores["p1"].reserva, tipos(z, "combinou")), (antes, []))

    def test_longe_demais_nao_chega(self):
        z = zona("ferreiro", "mago")
        z.ao_reparar = lambda pid, raio, quanto: 1
        z.jogadores["p1"].pos = (60.0, 0.0)
        antes = z.jogadores["p1"].reserva
        z._efeito(z.jogadores["p0"], H["reparo_de_campo"], None)
        self.assertEqual(z.jogadores["p1"].reserva, antes)


if __name__ == "__main__":
    unittest.main()
