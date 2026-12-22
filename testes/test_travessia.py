"""A2.3b: quem chega à borda de um ladrilho passa para a zona vizinha (se ela existe e a pessoa não luta), ou é posto de volta dentro.

No jogo de verdade só existe o ladrilho (0, 0); aqui um vizinho (1, 0) é inventado só para o teste.
"""

import unittest
from unittest import mock

from cardinal import ladrilhos, mapa
from cardinal import zona_viva as zv
from testes.test_divida import Jogo

VIZINHO = ladrilhos.Existente((1, 0), "campo_aberto:1,0", "Vizinho de teste")
LESTE = ladrilhos.retangulo((0, 0))[2]


def com_vizinho():
    return mock.patch.multiple(ladrilhos, _POR_T={**ladrilhos._POR_T, (1, 0): VIZINHO}, _POR_ZONA={**ladrilhos._POR_ZONA, VIZINHO.zona: VIZINHO})


class TestBorda(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.t, self.zid, self.v = self.g.novo()

    def viva(self, chave="campo_aberto"):
        return self.g.s.zonas_compartilhadas[chave]["viva"]

    def por(self, x, z=0.0):
        j = self.viva(self.g.s.zonas_vivas[self.zid]["zona"]).jogadores[self.v.pid]
        j.pos = j.desejado = (x, z)

    def onde(self):
        ses = self.g.s.zonas_vivas[self.zid]
        return ses["zona"], self.viva(ses["zona"]).jogadores[self.v.pid].pos

    def test_borda_sem_vizinho_poe_de_volta_dentro_e_nao_muda_de_zona(self):
        self.por(LESTE + 30.0)
        self.g.passo(self.t, self.zid)
        zona, pos = self.onde()
        self.assertEqual(zona, "campo_aberto")
        self.assertLess(pos[0], LESTE)
        self.assertEqual(mapa.ladrilho(pos), (0, 0))

    def test_com_vizinho_a_pessoa_passa_no_mesmo_ponto_e_na_mesma_sessao(self):
        with com_vizinho():
            self.por(LESTE + 3.0, 10.0)
            r = self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto:1,0")
            self.assertEqual(pos, (LESTE + 3.0, 10.0))
            self.assertEqual(self.g.s.zonas_vivas[self.zid]["zona"], "campo_aberto:1,0")
            self.assertEqual(r["jogador"]["id"], self.v.pid)
            self.assertNotIn("campo_aberto", self.g.s.zonas_compartilhadas)          # ninguém mais lá: a zona dorme
            self.assertNotIn("caravana", self.g.s.zonas_compartilhadas["campo_aberto:1,0"])      # a caravana é uma só

    def test_o_relogio_do_cliente_nao_pula_ao_atravessar(self):
        with com_vizinho():
            antes = self.g.passo(self.t, self.zid, 1.0)["t"]
            self.por(LESTE + 3.0)
            depois = self.g.passo(self.t, self.zid, 1.0)["t"]
            seguinte = self.g.passo(self.t, self.zid, 1.0)["t"]
            self.assertAlmostEqual(depois - antes, 1.0, delta=0.05)
            self.assertAlmostEqual(seguinte - depois, 1.0, delta=0.05)

    def test_os_eventos_continuam_numerados_para_o_cliente(self):
        with com_vizinho():
            ultimo = 0
            for _ in range(3):
                r = self.g.passo(self.t, self.zid, 0.5)
                ultimo = max([ultimo] + [e["n"] for e in r["eventos"]])
            self.por(LESTE + 3.0)
            self.g.desde[self.t] = ultimo
            self.g.passo(self.t, self.zid, 0.5)
            ses = self.g.s.zonas_vivas[self.zid]
            self.viva(ses["zona"])._ev("teste", para=self.v.pid)
            r = self.g.passo(self.t, self.zid, 0.5)
            novos = [e["n"] for e in r["eventos"] if e["tipo"] == "teste"]
            self.assertEqual(len(novos), 1)
            self.assertGreater(novos[0], ultimo)

    def test_em_luta_nao_cruza(self):
        with com_vizinho(), mock.patch.object(zv.ZonaViva, "em_combate", return_value=True):
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertLess(pos[0], LESTE)

    def test_zona_cheia_do_outro_lado_deixa_a_pessoa_onde_estava(self):
        original, de_origem = zv.ZonaViva.entrar, self.viva()

        def entrar(viva, *a, **k):
            if viva is not de_origem:
                raise ValueError("cheia")
            return original(viva, *a, **k)

        with com_vizinho(), mock.patch.object(zv.ZonaViva, "entrar", entrar):
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertLess(pos[0], LESTE)
            self.assertNotIn("campo_aberto:1,0", self.g.s.zonas_compartilhadas)

    def test_volta_para_a_zona_de_origem(self):
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            self.por(LESTE - 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertEqual(pos[0], LESTE - 3.0)
            self.assertIn("caravana", self.g.s.zonas_compartilhadas["campo_aberto"])

    def test_sair_da_zona_depois_de_atravessar_fecha_a_zona_nova(self):
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            self.g.s.sair_da_zona(self.zid, self.t)
            self.assertNotIn("campo_aberto:1,0", self.g.s.zonas_compartilhadas)
            self.assertNotIn(self.zid, self.g.s.zonas_vivas)


if __name__ == "__main__":
    unittest.main()
