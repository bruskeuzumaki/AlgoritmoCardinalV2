"""O mapa de cada pessoa, as regiões de caça e as missões marcadas."""

import json
import math
import re
import unittest

from cardinal import mapa, terreno
from cardinal import zona_viva as zv
from cardinal.servico import CONTRATOS, Servico
from testes.test_divida import Jogo


class TestRegioes(unittest.TestCase):
    def test_todo_contrato_tem_para_onde_apontar(self):
        for c in CONTRATOS:
            onde = mapa.regioes_da_missao({"tipo": "caca", "zona": c["zona"], "monstro": c["monstro"]})
            self.assertEqual(len(onde), 3)                  # um perto da vila e dois nas terras largas
            self.assertEqual(mapa.regiao_de(c["monstro"], c["zona"]).id, onde[0])
        self.assertEqual(len(mapa.regioes_da_missao({"tipo": "caca", "zona": "campo_aberto", "monstro": ""})), 9)
        self.assertEqual(mapa.regioes_da_missao({"tipo": "encomenda"}), [])

    def test_regioes_nao_se_misturam_e_ficam_fora_da_vila(self):
        rs = mapa.REGIOES["campo_aberto"]
        for i, a in enumerate(rs):
            self.assertGreater(math.dist(a.centro, zv.INICIO_DO_JOGADOR), a.raio + 10)
            for b in rs[i + 1:]:
                self.assertGreater(math.dist(a.centro, b.centro), a.raio + b.raio)

    def test_os_pontos_cabem_em_qualquer_semente(self):
        t = terreno.da_zona("campo_aberto")
        for s in range(40):
            z = zv.ZonaViva("campo_aberto", s, lambda r: None, lambda c, p: {}, terreno=t, regioes=tuple((r.id, r.centro, r.raio) for r in mapa.REGIOES["campo_aberto"]))
            self.assertEqual(len(z.criaturas), 27, s)
            for c in z.criaturas:
                r = next(r for r in mapa.REGIOES["campo_aberto"] if r.id == c.regiao)
                self.assertLessEqual(math.dist(c.ponto, r.centro), r.raio)
                self.assertTrue(t.livre(c.ponto))           # o mapa de chão só marca o que se alcança a pé

    def test_cada_bicho_mora_no_seu_lugar(self):
        g = Jogo()
        g.novo()
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        certo = total = 0
        for _ in range(60):
            for c in viva.criaturas:
                viva._povoar(c)
                if c.monstro is None:
                    continue                  # um ponto a mais, que o conselho pode ocupar um dia
                total += 1
                certo += c.monstro.id == next(r.nativo for r in mapa.REGIOES["campo_aberto"] if r.id == c.regiao)
        self.assertGreater(certo / total, 0.8)


class TestExplorar(unittest.TestCase):
    def test_o_mapa_se_desenha_andando_e_sobrevive(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.passo(t, zid)
        m = g.s.mapa(t)
        self.assertEqual((len(m["visto"]), len(m["visto"][0])), (mapa.CELULAS, mapa.CELULAS))
        antes = sum(l.count("1") for l in m["visto"])
        self.assertGreater(antes, 12)
        g.por(v, (20.0, 5.0))
        g.passo(t, zid)
        self.assertGreater(sum(l.count("1") for l in g.s.mapa(t)["visto"]), antes)
        r = json.loads(json.dumps(g.s._registro(v, g.s.mundo_id)))
        self.assertEqual(g.s._do_registro(t, r).mapas, v.mapas)

    def test_o_que_nao_foi_visto_nao_se_denuncia(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.passo(t, zid)
        txt = json.dumps(g.s.mapa(t), ensure_ascii=False).lower()
        for p in ("capela", "ruínas", "vestig", "lampião"):
            self.assertNotIn(p, txt)
        g.por(v, (-12.0, -26.0))
        g.passo(t, zid)
        self.assertIn("A capela sem porta", [p["nome"] for p in g.s.mapa(t)["lugares"]])

    def test_fora_do_mapa_nao_quebra(self):
        self.assertFalse(mapa.viu(mapa.olhar("", (500.0, 500.0)), (0.0, 0.0)))
        self.assertFalse(mapa.viu("", (-500.0, 0.0)))

    def test_boato_sem_numero(self):
        self.assertEqual(len({mapa.fartura(n) for n in (0, 4, 20)}), 3)
        for n in (0, 4, 20):
            self.assertIsNone(re.search(r"\d", mapa.fartura(n)))


class TestMissoes(unittest.TestCase):
    def test_a_missao_aceita_vem_com_a_regiao(self):
        g = Jogo()
        t, _, _ = g.novo()
        q = g.s.aceitar_pedido(t, "contrato:lobo_cinzento")
        self.assertEqual((q["meus"][0]["regioes"], q["meus"][0]["monstro"]), (["mata", "bosque", "cinzal"], "lobo_cinzento"))


if __name__ == "__main__":
    unittest.main()
