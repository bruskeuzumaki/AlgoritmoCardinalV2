"""O mapa do Campo Aberto e as criaturas, a perseguição e a investida respeitando os obstáculos."""

import math
import random
import unittest

from cardinal.bestiario import BESTIARIO
from cardinal.servico import Servico
from cardinal.terreno import Terreno, comprimento, cortar_no_fim, da_zona
from cardinal.zona_viva import AREA, COLEIRA, INICIO_DO_JOGADOR, PONTO_DE_RENASCER, SEM_CAMINHO_MAX, ZonaViva, pontos_de_origem
from testes.test_combate_classico import cb_de

M = {m.id: m for m in BESTIARIO}


def desenho(*linhas):
    """Mapa de 1 m por célula; a última linha do desenho é o sul (z = 0). '#' é obstáculo."""
    return Terreno((0.0, 0.0), 1.0, [[x != "#" for x in l] for l in reversed(linhas)])


# 40 x 40 m com um muro no meio (x de 10 a 29, z = 20) e um poço fechado no canto
MURO = desenho(*(["." * 40] * 19 + ["." * 10 + "#" * 20 + "." * 10] + ["." * 40] * 15 + ["#####" + "." * 35] + ["#...#" + "." * 35] * 3 + ["#####" + "." * 35]))


def zona(terreno, monstro="lobo_cinzento"):
    z = ZonaViva("campo_aberto", 5, lambda: (M[monstro], M[monstro].patamar, False), lambda c, pids: {}, terreno=terreno)
    return z


def por(c, p):
    """Põe a criatura num ponto, como se morasse ali."""
    c.pos = c.ponto = c.destino = p


class TestTerreno(unittest.TestCase):
    def test_reta_e_caminho_em_volta_do_muro(self):
        a, b = (20.5, 15.5), (20.5, 25.5)
        self.assertFalse(MURO.reta(a, b))
        self.assertTrue(MURO.reta(a, (25.5, 15.5)))
        c = MURO.caminho(a, b)
        self.assertEqual((c[0], c[-1]), (a, b))
        self.assertGreater(comprimento(c), 20)
        self.assertLess(comprimento(c), 30)
        for p, q in zip(c, c[1:]):
            self.assertTrue(MURO.reta(p, q), (p, q))

    def test_lugar_fechado_nao_tem_caminho(self):
        self.assertIsNone(MURO.caminho((20.5, 10.5), (2.5, 2.5)))

    def test_livre_perto(self):
        self.assertEqual(MURO.livre_perto((20.5, 10.5)), (20.5, 10.5))
        p = MURO.livre_perto((20.5, 20.5))
        self.assertTrue(MURO.livre(p))
        self.assertLessEqual(math.dist(p, (20.5, 20.5)), 1.01)
        self.assertFalse(MURO.livre((-5, 3)))

    def test_cortar_no_fim(self):
        self.assertEqual(cortar_no_fim([(0, 0), (10, 0), (10, 5)], 2), [(0, 0), (10, 0), (10, 3)])
        self.assertEqual(cortar_no_fim([(0, 0), (1, 0)], 5), [(0, 0)])


class TestCampoAberto(unittest.TestCase):
    def setUp(self):
        self.t = da_zona("campo_aberto")

    def test_vila_livre_e_porta_alcancavel(self):
        for p in (INICIO_DO_JOGADOR, PONTO_DE_RENASCER):
            self.assertTrue(self.t.livre(p))
        self.assertIsNotNone(self.t.caminho(INICIO_DO_JOGADOR, (6.0, 74.5)))          # a escada da Porta
        self.assertFalse(self.t.livre((-13.5, 33.0)))                                  # dentro do chalé
        self.assertIsNone(da_zona("zona_que_nao_existe"))

    def test_criaturas_nascem_em_chao_livre(self):
        for semente in range(60):
            pts = pontos_de_origem(semente, terreno=self.t)
            self.assertGreaterEqual(len(pts), 8)
            self.assertTrue(all(self.t.livre(p) for p in pts))
        sem_mapa = [p for s in range(60) for p in pontos_de_origem(s)]
        self.assertTrue(any(not self.t.livre(p) for p in sem_mapa))                    # o defeito que existia

    def test_caminhos_do_campo_sao_validos_e_rapidos(self):
        rng = random.Random(3)
        livres = []
        while len(livres) < 60:
            p = (rng.uniform(AREA[0], AREA[1]), rng.uniform(AREA[2], AREA[3]))
            if self.t.livre(p):
                livres.append(p)
        for a, b in zip(livres[::2], livres[1::2]):
            c = self.t.caminho(a, b)
            if math.dist(a, b) <= COLEIRA:
                self.assertIsNotNone(c, (a, b))
            for p, q in zip(c or [], (c or [])[1:]):
                self.assertTrue(self.t.reta(p, q))

    def test_o_servidor_usa_o_mapa(self):
        s = Servico(semente=3, dias=3, n_jogadores=12)
        tok = s.novo_visitante("guerreiro")["token"]
        r = s.entrar_na_zona(tok, "campo_aberto")["retrato"]
        self.assertTrue(all(self.t.livre(c["pos"]) for c in r["criaturas"] if c["estado"] != "morta"))


class TestCriaturasNoTerreno(unittest.TestCase):
    def test_perseguicao_contorna_o_muro(self):
        z = zona(MURO)
        c = z.criaturas[0]
        z.criaturas = [c]
        por(c, (20.5, 24.5))
        j = z.entrar("a", cb_de("guerreiro"))
        j.pos = j.desejado = (20.5, 17.5)
        z._provocar(c, "a", 50.0)
        chegou = False
        for _ in range(300):
            z.avancar(z.t + 0.05)
            self.assertTrue(MURO.livre(c.pos), c.pos)
            j.hp = 100.0
            chegou = chegou or math.dist(c.pos, j.pos) < 3.0 and c.pos[1] < 20
        self.assertTrue(chegou)

    def test_vagando_nao_entra_em_obstaculo(self):
        z = zona(MURO, "coelho_chifrudo")
        c = z.criaturas[0]
        z.criaturas = [c]
        por(c, (20.5, 18.5))
        for _ in range(2400):
            z.avancar(z.t + 0.05)
            self.assertTrue(MURO.livre(c.pos), c.pos)

    def test_sem_passagem_desiste(self):
        z = zona(MURO)
        c = z.criaturas[0]
        z.criaturas = [c]
        por(c, (12.5, 2.5))
        j = z.entrar("a", cb_de("guerreiro"))
        j.pos = j.desejado = (2.5, 2.5)                       # dentro do poço
        z._provocar(c, "a", 50.0)
        z.avancar(SEM_CAMINHO_MAX + 1.5)
        self.assertIn("desistiu", [e["tipo"] for e in z.retrato("a")["eventos"]])


class TestInvestidaNoTerreno(unittest.TestCase):
    def investir(self, de, para):
        z = zona(MURO)
        c = z.criaturas[0]
        z.criaturas = [c]
        por(c, para)
        j = z.entrar("a", cb_de("guerreiro"))
        j.pos = j.desejado = de
        z.aplicar("a", {"tipo": "habilidade", "id": "investida", "alvo": c.id})
        return z, j, c

    def test_em_campo_livre_vai_reto(self):
        z, j, c = self.investir((20.5, 5.5), (20.5, 17.5))
        self.assertAlmostEqual(math.dist(j.pos, c.pos), 1.8, places=2)
        self.assertEqual(len(z.retrato("a")["jogador"]["trajeto"]), 2)

    def test_contorna_por_perto(self):
        z, j, c = self.investir((8.5, 15.5), (13.5, 24.5))
        r = z.retrato("a")["jogador"]
        self.assertGreaterEqual(len(r["trajeto"]), 3)
        self.assertLess(math.dist(j.pos, c.pos), 2.0)
        for p, q in zip(j.trajeto, j.trajeto[1:]):
            self.assertTrue(MURO.reta(p, q))

    def test_sem_caminho_falha_sem_gastar(self):
        z, j, c = self.investir((12.5, 2.5), (2.5, 2.5))
        self.assertEqual(j.pos, (12.5, 2.5))
        self.assertEqual(j.recargas, {})
        self.assertIn("sem caminho", [e for e in z.retrato("a")["eventos"] if e["tipo"] == "falhou"][0]["motivo"])


if __name__ == "__main__":
    unittest.main()
