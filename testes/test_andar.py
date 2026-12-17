"""As terras do primeiro Andar: dá para chegar a tudo a pé, e as fornalhas só levam quem já as acendeu."""
import json
import math
import unittest

from cardinal import andar, mapa, terreno, vestigios
from cardinal import zona_viva as zv
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo


class TestTerras(unittest.TestCase):
    def setUp(self):
        self.t = terreno.da_zona("campo_aberto")

    def test_o_chao_cobre_o_andar_inteiro(self):
        self.assertEqual((self.t.ox, self.t.oz), andar.CANTO)
        self.assertEqual(self.t.n * self.t.cel, andar.LADO)

    def test_da_para_chegar_a_pe_a_cada_lugar(self):
        # o mapa de chão só marca o que se alcança andando a partir da vila
        for f in andar.FORNALHAS:
            self.assertTrue(self.t.livre(andar.chegada(f)), f.id)
            self.assertFalse(self.t.livre(f.pos), f.id)
            self.assertLessEqual(math.dist(andar.chegada(f), f.pos), andar.ALCANCE)
        for _, nome, p in andar.LUGARES:
            self.assertIsNotNone(self.t.livre_perto(p, 6.0), nome)

    def test_as_estradas_estao_livres(self):
        for linha in andar.CAMINHOS:
            presas = total = 0
            for a, b in zip(linha, linha[1:]):
                for k in range(20):
                    total += 1
                    presas += self.t.livre_perto((a[0] + (b[0] - a[0]) * k / 20, a[1] + (b[1] - a[1]) * k / 20), 2.5) is None
            self.assertLess(presas / total, 0.02, linha[0])

    def test_a_ponte_se_atravessa(self):
        px, pz = andar.PONTE
        self.assertIsNotNone(self.t.caminho((px + 6.5, pz + 20.0), (px - 6.5, pz - 20.0)))

    def test_o_vale_da_vila_nao_mudou(self):
        vale = terreno.Terreno.ler(terreno.PASTA / "vale_da_vila.json")
        fx, fz = andar.FORNALHAS[0].pos
        dif = sum(vale._ok(i, j) and not self.t.livre(vale._centro((i, j))) for i in range(4, vale.n - 4) for j in range(4, vale.m - 4)
                  if math.dist(vale._centro((i, j)), (fx, fz)) > 3)
        self.assertLess(dif, 40)

    def test_vestigios_e_fornalhas_nao_se_atropelam(self):
        for f in andar.FORNALHAS:
            for v in vestigios.VESTIGIOS:
                if v.zona == "campo_aberto":
                    self.assertGreater(math.dist(f.pos, v.pos), andar.ALCANCE + vestigios.ALCANCE)


class TestMapaLargo(unittest.TestCase):
    def test_quem_ja_tinha_mapa_nao_perde_nada(self):
        antigo = f"{(1 << (9 * 32 + 16)) | (1 << (20 * 32 + 3)):x}"             # duas células da grade de 32 x 32
        self.assertTrue(mapa.viu(antigo, (2.5, 7.5)))
        self.assertTrue(mapa.viu(antigo, (-62.5, 62.5)))
        novo = mapa.olhar(antigo, (0.0, -300.0))
        self.assertTrue(novo.startswith(mapa.MARCA))
        self.assertTrue(mapa.viu(novo, (2.5, 7.5)))
        self.assertTrue(mapa.viu(novo, (0.0, -330.0)))

    def test_quem_esta_longe_nao_pesa_no_retrato(self):
        g = Jogo()
        t, zid, v = g.novo()
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.assertEqual(sum(c.viva for c in viva.criaturas), 27)
        r = g.passo(t, zid)
        self.assertLess(len(r["criaturas"]), 14)
        longe = next(c for c in viva.criaturas if c.regiao == "cinzal")
        antes = longe.pos
        viva.avancar(viva.t + 20)
        self.assertEqual(longe.pos, antes)                                   # dorme enquanto ninguém chega perto


class TestFornalhas(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.t, self.zid, self.v = self.g.novo()
        self.s = self.g.s

    def ir(self, fid):
        self.g.por(self.v, andar.chegada(andar._de(fid)))

    def test_so_se_acende_de_perto(self):
        self.g.por(self.v, (0.0, 20.0))
        with self.assertRaises(ErroDoServico):
            self.s.acender_fornalha(self.t, self.zid)

    def test_acender_viajar_e_guardar(self):
        self.ir("encruzilhada")
        with self.assertRaises(ErroDoServico):
            self.s.viajar(self.t, self.zid, "vila")                           # esta ainda está fria
        r = self.s.acender_fornalha(self.t, self.zid)
        self.assertTrue(r["nova"] and r["texto"])
        self.assertFalse(self.s.acender_fornalha(self.t, self.zid)["nova"])
        with self.assertRaises(ErroDoServico):
            self.s.viajar(self.t, self.zid, "pouso")                          # nunca esteve lá
        self.s.viajar(self.t, self.zid, "vila")
        j = self.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[self.v.pid]
        self.assertLess(math.dist(j.pos, andar.FORNALHAS[0].pos), 4.5)
        guardado = json.loads(json.dumps(self.s._registro(self.v, self.s.mundo_id)))
        self.assertEqual(self.s._do_registro(self.t, guardado).fornalhas, ["encruzilhada"])

    def test_nao_se_foge_de_luta_pelo_fogo(self):
        self.ir("vila")
        self.v.fornalhas.append("pouso")
        viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = next(c for c in viva.criaturas if c.viva)
        c.estado, c.alvo = "combate", self.v.pid
        with self.assertRaises(ErroDoServico):
            self.s.viajar(self.t, self.zid, "pouso")

    def test_o_mapa_nao_denuncia_fornalha_que_nao_se_viu(self):
        self.g.passo(self.t, self.zid)
        nomes = [p["nome"] for p in self.s.mapa(self.t)["lugares"]]
        self.assertIn("Fornalha da Vila", nomes)
        self.assertNotIn("Fornalha do Pouso", nomes)

    def test_os_textos_nao_tem_numero(self):
        for f in andar.FORNALHAS:
            self.assertFalse(any(ch.isdigit() for ch in f.nome + f.texto))


if __name__ == "__main__":
    unittest.main()
