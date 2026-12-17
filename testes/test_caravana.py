"""A caravana da estrada: vai e volta sozinha, é atacada, paga quem andou junto e nunca some do mundo."""
import math
import unittest

from cardinal import caravana as cv
from cardinal import historia, terreno
from cardinal import zona_viva as zv
from testes.test_divida import Jogo, cb_de

PROIBIDAS = ("juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro")


def cena(semente=1, pessoas=1):
    """Uma zona sem bichos, com a caravana e gente que anda ao lado."""
    v = zv.ZonaViva("campo_aberto", 1, lambda *a: None, lambda c, p: {}, terreno=terreno.da_zona("campo_aberto"))
    v.criaturas = []
    fim = {"chegou": [], "perdeu": []}
    c = cv.Caravana(semente, lambda d, q, p: fim["chegou"].append((d, q, p)), lambda d, p: fim["perdeu"].append((d, p)))
    v.ao_passar = c.passar
    js = [v.entrar(f"p{i}", cb_de("guerreiro")) for i in range(pessoas)]
    return v, c, js, fim


def andar_junto(v, c, js, ate, mata=True):
    while v.t < ate:
        for j in js:
            j.pos = j.desejado = (c.pos[0] + 2, c.pos[1])
            j.hp = 100
        if mata:
            for b in [b for b in v.criaturas if b.viva]:
                b.vida, b.estado = 0.0, "morta"
        v.avancar(v.t + 0.1)
        if c.estado == "parada" and v.t > cv.DESCANSO + 5:
            return


class TestCaravana(unittest.TestCase):
    def test_a_rota_esta_livre(self):
        t = terreno.da_zona("campo_aberto")
        for s in range(0, int(cv.COMPRIMENTO), 4):
            self.assertIsNotNone(t.livre_perto(cv.ponto(s)[0], 1.5), s)

    def test_quem_acompanha_chega_e_recebe(self):
        v, c, js, fim = cena()
        andar_junto(v, c, js, 900)
        self.assertEqual(len(fim["chegou"]), 1)
        destino, carga, pids = fim["chegou"][0]
        self.assertEqual((destino, pids), ("pouso", ["p0"]))
        self.assertGreater(carga, 0.8)
        momentos = [e["momento"] for e in v.eventos if e["tipo"] == "caravana"]
        for m in ("parte", "conversa", "ataque", "salva", "chegou"):
            self.assertIn(m, momentos)
        self.assertEqual((c.destino, c.estado), ("vila", "parada"))
        self.assertEqual([b for b in v.criaturas if b.viva], [])

    def test_quem_so_aparece_no_fim_nao_recebe(self):
        v, c, js, fim = cena()
        js[0].pos = js[0].desejado = (0, 60)
        while c.estado == "parada" or c.s < cv.COMPRIMENTO - 30:
            c.emboscada = None
            v.avancar(v.t + 0.1)
        andar_junto(v, c, js, v.t + 60)
        self.assertEqual(fim["chegou"][0][2], [])

    def test_lobos_soltos_levam_a_carga_e_a_caravana_continua(self):
        v, c, js, fim = cena()
        while c.estado != "atacada":
            js[0].pos = js[0].desejado = (c.pos[0] + 2, c.pos[1])
            v.avancar(v.t + 0.1)
        self.assertTrue(2 <= len(c.lobos) <= 5)
        for b in c.lobos:
            self.assertTrue(b.errante)
        antes = c.carga
        js[0].pos = js[0].desejado = (c.pos[0] + 30, c.pos[1])           # foi embora e deixou
        t = v.t
        while c.estado == "atacada" and v.t < t + 200:
            js[0].hp = 100
            v.avancar(v.t + 0.1)
        self.assertLess(c.carga, antes)
        self.assertEqual(c.estado, "andando")
        self.assertEqual([b for b in v.criaturas if b.viva], [])

    def test_sem_ninguem_as_vezes_se_perde_e_sempre_volta(self):
        perdeu = 0
        for s in range(24):
            v, c, js, fim = cena(s)
            js[0].pos = js[0].desejado = (-300.0, -240.0)
            for _ in range(4):
                v.avancar(v.t + 100)
            perdeu += len(fim["perdeu"])
            self.assertEqual(fim["perdeu"] and fim["perdeu"][0][1], [] if fim["perdeu"] else [])
            self.assertIn(c.estado, ("parada", "andando"))
        self.assertTrue(4 <= perdeu <= 20, perdeu)

    def test_no_jogo_de_verdade_paga_e_traz_ferro_uma_vez_por_dia(self):
        g = Jogo()
        t, zid, v = g.novo()
        zc = g.s.zonas_compartilhadas["campo_aberto"]
        c, moedas, ferro = zc["caravana"], v.moedas, g.s.ciclo.mundo.recursos["ferro"]
        with g.s.trava:
            c.ao_chegar("vila", 1.0, [v.pid])
            c.ao_chegar("vila", 1.0, [v.pid])
        self.assertEqual(v.moedas, moedas + 72)
        self.assertAlmostEqual(g.s.ciclo.mundo.recursos["ferro"], ferro + 16.0)
        g.por(v, (0.0, -10.0))
        r = g.passo(t, zid)
        self.assertEqual((r["caravana"]["estado"], r["caravana"]["destino"]), ("parada", "pouso"))
        g.por(v, (-300.0, -240.0))
        self.assertIsNone(g.passo(t, zid)["caravana"])

    def test_textos(self):
        for nome in dir(historia):
            if "CARAVANA" in nome:
                for x in (lambda q: q if isinstance(q, tuple) else (q,))(getattr(historia, nome)):
                    self.assertFalse(any(ch.isdigit() for ch in x), x)
                    self.assertFalse(any(p in x.lower() for p in PROIBIDAS), x)


if __name__ == "__main__":
    unittest.main()
