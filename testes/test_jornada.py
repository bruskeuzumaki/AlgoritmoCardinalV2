"""A jornada: um passo de cada vez, cumpridos pelo que se faz. E o registro que fala como o mundo."""
import re
import unittest

from cardinal import historia, informante, jornada, mapa, obras
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo
from testes.test_obras import crua


def passo(g, t, zid):
    r = g.s.entradas_da_zona(zid, t, [], 0)
    return r["jornada"] and r["jornada"]["passo"]


class TestJornada(unittest.TestCase):
    def test_textos(self):
        self.assertEqual(len(historia.JORNADA), len(jornada.PASSOS))
        ditos = [historia.dito_do_abate(m, "O Bicho", d, k) for m in ("lobo_cinzento", "coelho_chifrudo", "javali_de_ferro", "outro")
                 for d in ([], [("pele_de_lobo", "normal")], [("pele_de_lobo", "rara"), ("presa_afiada", "normal")]) for k in range(6)]
        ditos += [historia.dito_do_avanco(m, "O Bicho", k) for m in ("lobo_cinzento", "coelho_chifrudo", "javali_de_ferro", "outro") for k in range(4)]
        for x in [x for p in historia.JORNADA for x in p] + ditos:
            self.assertIsNone(re.search(r"[\d{}_]", x), x)
            for p in ("sorte", "juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro"):
                self.assertNotIn(p, x.lower(), x)

    def test_duas_mortes_seguidas_nao_dizem_a_mesma_coisa(self):
        for m in ("lobo_cinzento", "coelho_chifrudo", "javali_de_ferro"):
            for k in range(12):
                self.assertNotEqual(historia.dito_do_abate(m, "x", [], k), historia.dito_do_abate(m, "x", [], k + 1))

    def test_do_acordar_ao_pouso(self):
        g = Jogo()
        t, zid, v = g.novo()
        self.assertEqual(passo(g, t, zid), 1)
        g.por(v, (12.0, 0.0))
        g.s.quadro_da_guilda(t)                                   # o cliente pede o quadro de longe: isso não é falar com ela
        self.assertEqual(passo(g, t, zid), 1)
        g.por(v, jornada.MESTRA)
        g.s.quadro_da_guilda(t)
        self.assertEqual(passo(g, t, zid), 2)
        v.vitorias = jornada.ABATES
        v.inventario.append(("pele_de_lobo", "normal"))
        self.assertEqual(passo(g, t, zid), 3)
        g.s.vender_saque(t)
        self.assertEqual(passo(g, t, zid), 4)                     # o veio: sem ferro, a jornada espera
        v.inventario.append(("ferro_bruto", "normal"))
        self.assertEqual(passo(g, t, zid), 5)
        v.obras.append(obras.completar({**crua(nota=60), "id": 1, "autor": v.pid, "trincou": True}, "normal"))
        self.assertEqual(passo(g, t, zid), 5)
        v.obras[0]["trincou"] = False
        self.assertEqual(passo(g, t, zid), 6)
        jornada.viver(v.jornada, "lobo")
        self.assertEqual(passo(g, t, zid), 7)
        v.fornalhas.append("encruzilhada")
        self.assertEqual(passo(g, t, zid), 8)
        g.s.zonas_compartilhadas["campo_aberto"]["caravana"].andados[v.pid] = 50.0
        self.assertEqual(passo(g, t, zid), 9)
        antes = v.moedas
        g.por(v, informante.POSTO)
        g.s.informante(t, zid)
        for _ in range(2):                                                    # o tutorial acaba, e a tela não: alguém tem algo a oferecer
            self.assertEqual(g.s.entradas_da_zona(zid, t, [], 0)["jornada"]["qual"], "oferta")
            self.assertEqual(v.moedas, antes + jornada.MOEDAS_NO_FIM)         # uma vez só
        fins = [e for e in g.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos if e["tipo"] == "jornada"]
        self.assertEqual([(e["fim"], e["moedas"]) for e in fins], [(False, 0)] * 8 + [(False, jornada.MOEDAS_NO_FIM)])

    def test_quem_ja_fez_nao_faz_de_novo(self):
        g = Jogo()
        t, zid, v = g.novo()
        v.vitorias, v.moedas = 40, 90
        v.fornalhas.append("encruzilhada")
        jornada.viver(v.jornada, "mestra")
        self.assertEqual(passo(g, t, zid), 4)
        self.assertEqual(sum(e["tipo"] == "jornada" for e in g.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos), 1)

    def test_chegar_ao_pouso_sem_a_caravana_tambem_vale(self):
        dela = {**jornada.nova(), "passo": 7, "fatos": ["oria"]}
        jornada.andar_nela(dela, abates=0, moedas=0, obras=[], pid="a", fornalhas=[], ouvido=informante.novo())
        self.assertEqual(dela["passo"], 9)

    def test_dispensar_e_chamar_de_volta(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.s.seguir_jornada(t, False)
        self.assertIsNone(passo(g, t, zid))
        v.vitorias = 9
        jornada.viver(v.jornada, "mestra")
        self.assertIsNone(passo(g, t, zid))
        g.s.seguir_jornada(t, True)
        self.assertEqual(passo(g, t, zid), 3)                     # o que se fez dispensado continua feito
        for torto in (None, 1, "sim"):
            with self.assertRaises(ErroDoServico):
                g.s.seguir_jornada(t, torto)

    def test_as_marcas_ficam_onde_o_texto_diz(self):
        for p in jornada.PASSOS:
            if p not in ("caravana", "prova", "classe"):              # as árvores se abrem em qualquer lugar
                self.assertIn(p, jornada.ONDE)
        self.assertGreater(jornada.ONDE["caca"][0][1], 0)         # ao norte da vila
        self.assertLess(jornada.ONDE["fornalha"][0][1], -100)     # ao sul
        self.assertEqual(jornada.ONDE["lobo"][0], next(r.centro for r in mapa.REGIOES["campo_aberto"] if r.id == "mata"))

    def test_ela_se_guarda_com_o_personagem(self):
        g = Jogo()
        t, _, v = g.novo()
        jornada.viver(v.jornada, "mestra")
        v.jornada["passo"] = 1
        r = g.s._registro(v, "m")
        self.assertEqual(g.s._do_registro(t, r).jornada, v.jornada)
        r.pop("jornada")
        self.assertEqual(g.s._do_registro(t, r).jornada, jornada.nova())


if __name__ == "__main__":
    unittest.main()
