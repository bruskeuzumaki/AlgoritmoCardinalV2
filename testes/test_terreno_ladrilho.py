"""A2.4 (servidor): cada zona de ladrilho tem o chão livre e os campos de caça dela, e ladrilho sem campo não tem bicho nenhum."""

import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cardinal import mapa, terreno
from testes.test_divida import Jogo
from testes.test_travessia import LESTE, VIZINHO, com_vizinho


def _chao(origem, n=16, celula=1.0, livre="1"):
    """Um chão pequeno, todo livre, no formato de cardinal/mapas/*.json."""
    return {"origem": list(origem), "celula": celula, "colunas": n, "linhas": [f"{int('1' * n, 2):0{n // 4}x}" if livre == "1" else "0" * (n // 4) for _ in range(n)]}


class TestArquivoDoTerreno(unittest.TestCase):
    def test_nome_de_arquivo_sem_dois_pontos_nem_virgula(self):
        self.assertEqual(terreno.arquivo_da_zona("campo_aberto"), "campo_aberto")
        self.assertEqual(terreno.arquivo_da_zona("campo_aberto:1,0"), "campo_aberto_1_0")
        self.assertEqual(terreno.arquivo_da_zona("campo_aberto:-1,2"), "campo_aberto_-1_2")

    def test_zona_de_ladrilho_acha_o_mapa_dela_e_sem_mapa_e_chao_livre(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "campo_aberto_1_0.json").write_text(json.dumps(_chao((LESTE, 0.0))), encoding="utf-8")
            with mock.patch.object(terreno, "PASTA", Path(d)):
                terreno.da_zona.cache_clear()
                try:
                    t = terreno.da_zona("campo_aberto:1,0")
                    self.assertIsNotNone(t)
                    self.assertEqual((t.ox, t.oz), (LESTE, 0.0))
                    self.assertTrue(t.livre((LESTE + 3.0, 3.0)))
                    self.assertIsNone(terreno.da_zona("campo_aberto:2,0"))
                finally:
                    terreno.da_zona.cache_clear()

    def test_o_mapa_do_vale_continua_o_mesmo(self):
        t = terreno.da_zona("campo_aberto")
        self.assertEqual((t.ox, t.oz), mapa.CANTO)


class TestZonaDeLadrilho(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.t, self.zid, self.v = self.g.novo()

    def atravessar(self):
        j = self.g.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[self.v.pid]
        j.pos = j.desejado = (LESTE + 3.0, 0.0)
        self.g.passo(self.t, self.zid)
        return self.g.s.zonas_compartilhadas["campo_aberto:1,0"]["viva"]

    def test_ladrilho_sem_campo_de_caca_nao_tem_bicho(self):
        with com_vizinho():
            viva = self.atravessar()
            self.assertEqual(viva.criaturas, [])
        origem = self.g.s.zonas_compartilhadas.get("campo_aberto")
        self.assertIsNone(origem)                                    # a pessoa era a única lá: a zona dormiu

    def test_o_vale_continua_com_as_criaturas_de_sempre(self):
        viva = self.g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.assertEqual(sum(c.viva for c in viva.criaturas), 27)

    def test_ladrilho_com_campo_de_caca_povoa_so_dentro_dele(self):
        regiao = mapa.Regiao("campina_leste", "Campina do Leste", (LESTE + 120.0, 0.0), 30.0, "coelho_chifrudo")
        with com_vizinho(), mock.patch.dict(mapa.REGIOES, {VIZINHO.zona: (regiao,)}):
            viva = self.atravessar()
            vivos = [c for c in viva.criaturas if c.monstro is not None]          # pontos vagos (sem monstro) a zona sempre guarda
            self.assertGreater(len(vivos), 0)
            for c in vivos:
                self.assertEqual(c.regiao, "campina_leste")
                self.assertLessEqual(math.dist(c.pos, regiao.centro), regiao.raio + 1.0)
                self.assertEqual(mapa.ladrilho(c.pos), (1, 0))

    def test_o_bicho_e_o_nativo_da_regiao_do_ladrilho(self):
        regiao = mapa.Regiao("campina_leste", "Campina do Leste", (LESTE + 120.0, 0.0), 30.0, "lobo_cinzento")
        with com_vizinho(), mock.patch.dict(mapa.REGIOES, {VIZINHO.zona: (regiao,)}), mock.patch("cardinal.servico.CHANCE_DO_NATIVO", 1.0):
            viva = self.atravessar()
            vivos = [c for c in viva.criaturas if c.monstro is not None]
            self.assertGreater(len(vivos), 0)
            self.assertEqual({c.monstro.id for c in vivos}, {"lobo_cinzento"})

    def test_a_zona_do_ladrilho_nasce_com_o_chao_do_ladrilho(self):
        regiao = mapa.Regiao("campina_leste", "Campina do Leste", (LESTE + 120.0, 0.0), 30.0, "coelho_chifrudo")
        n = 400                                  # 200 m x 200 m a partir de (LESTE + 90, -30), células de 0,5 m: só as linhas de z = -10 a 10 são chão livre
        bloqueado = {"origem": [LESTE + 90.0, -30.0], "celula": 0.5, "colunas": n,
                     "linhas": [f"{int('1' * n, 2):0{n // 4}x}" if 40 <= j < 80 else "0" * (n // 4) for j in range(n)]}
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "campo_aberto_1_0.json").write_text(json.dumps(bloqueado), encoding="utf-8")
            with mock.patch.object(terreno, "PASTA", Path(d)), com_vizinho(), mock.patch.dict(mapa.REGIOES, {VIZINHO.zona: (regiao,)}):
                terreno.da_zona.cache_clear()
                try:
                    viva = self.atravessar()
                    self.assertIsNotNone(viva.terreno)
                    vivos = [c for c in viva.criaturas if c.monstro is not None]
                    self.assertGreater(len(vivos), 0)
                    for c in vivos:
                        self.assertTrue(viva.terreno.livre(c.pos), c.pos)
                        self.assertTrue(-10.0 <= c.pos[1] < 10.0, c.pos)            # só nasce na faixa livre do chão do ladrilho
                finally:
                    terreno.da_zona.cache_clear()


if __name__ == "__main__":
    unittest.main()
