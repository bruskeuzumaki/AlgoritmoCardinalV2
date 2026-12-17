"""Ória compra o que as pessoas viram e vende o que os outros viram; o que ninguém confirmou é boato, e pode estar torto."""
import math
import tempfile
import unittest

from cardinal import andar, historia, informante as inf, mapa, terreno
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import Jogo

VIGIA = "fornalha:vigia"
PROIBIDAS = ("juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro")


def diante(g, moedas=100):
    t, zid, v = g.novo()
    g.por(v, inf.POSTO)
    g.passo(t, zid)
    v.moedas = moedas
    return t, zid, v


class TestSaberes(unittest.TestCase):
    def test_o_que_existe(self):
        self.assertEqual(len(inf.SABERES), 8)
        self.assertEqual(len({s.id for s in inf.SABERES}), 8)
        self.assertEqual(len({s.vago for s in inf.SABERES}), 5)             # as quatro fornalhas soam iguais; cada lugar tem o seu boato
        self.assertTrue(terreno.da_zona("campo_aberto").livre(inf.POSTO))

    def test_o_boato_aponta_perto_ou_torto_e_e_sempre_o_mesmo(self):
        tortos = retos = 0
        for m in range(40):
            for s in inf.SABERES:
                p = inf.onde_dizem(s, f"m{m}")
                self.assertEqual(p, inf.onde_dizem(s, f"m{m}"))
                erro = math.dist(p, s.pos) / math.dist(inf.POSTO, s.pos)
                tortos, retos = tortos + (erro > .5), retos + (erro < .2)
        self.assertGreater(retos, 1.4 * tortos)
        self.assertGreater(tortos, 60)

    def test_rumo(self):
        x, z = inf.POSTO
        self.assertTrue(inf.rumo((x, z + 900)).startswith("ao norte, quase"))
        self.assertTrue(inf.rumo((x - 100, z)).startswith("a oeste, aqui"))
        self.assertTrue(inf.rumo((x + 300, z - 300)).startswith("a sudeste, longe"))

    def test_quem_conta_confirma_para_todos(self):
        g = Jogo()
        ta, za, a = diante(g)
        tb, zb, b = diante(g)
        g.s.ciclo.dia = 0
        while VIGIA not in [x["id"] for x in g.s.informante(ta, za)["vende"]]:
            g.s.ciclo.dia += 1
        oferta = next(x for x in g.s.informante(ta, za)["vende"] if x["id"] == VIGIA)
        self.assertEqual((oferta["certeza"], oferta["preco"]), ("boato", 4))
        self.assertNotIn("Vigia", str(oferta["nome"]))
        r = g.s.informante(ta, za, "comprar", VIGIA)
        self.assertEqual(r["moedas"], 96)
        self.assertIn("Dizem", r["dito"])
        self.assertIn("mp_boato", [x["icone"] for x in g.s.mapa(ta)["lugares"]])
        with self.assertRaises(ErroDoServico):
            g.s.informante(ta, za, "comprar", VIGIA)
        with self.assertRaises(ErroDoServico):
            g.s.informante(tb, zb, "contar", VIGIA)                     # não esteve lá
        b.fornalhas.append("vigia")
        r = g.s.informante(tb, zb, "contar", VIGIA)
        self.assertEqual((r["moedas"], g.s.ciclo.mundo.saberes), (115, {VIGIA: 1}))
        with self.assertRaises(ErroDoServico):
            g.s.informante(tb, zb, "contar", VIGIA)
        r = g.s.informante(ta, za)                                       # o boato virou certeza, de graça
        self.assertIn("Fornalha do Vigia", r["dito"])
        self.assertEqual(r["moedas"], 96)
        marca = next(x for x in g.s.mapa(ta)["lugares"] if x["icone"] == "mp_certo")
        self.assertEqual((marca["nome"], tuple(marca["pos"])), ("Fornalha do Vigia", andar._de("vigia").pos))
        self.assertEqual(g.s.informante(ta, za)["dito"], "")

    def test_a_marca_some_quando_se_ve(self):
        dela, s = {"contou": [], "sabe": {VIGIA: "certo"}}, next(s for s in inf.SABERES if s.id == VIGIA)
        self.assertEqual(len(inf.no_mapa(dela, "", [], "m")), 1)
        self.assertEqual(inf.no_mapa(dela, mapa.olhar("", s.pos), [], "m"), [])

    def test_nao_vende_o_que_a_pessoa_ja_viu_e_um_dia_acaba(self):
        visto = ""
        for s in inf.SABERES:
            visto = mapa.olhar(visto, s.pos)
        todas = [f.id for f in andar.FORNALHAS]
        self.assertEqual(inf.a_venda(inf.novo(), {}, visto, todas, 5), [])
        self.assertEqual(len(inf.para_contar(inf.novo(), {}, visto, todas, [])), 8)
        dela, total = inf.novo(), 0
        for s in inf.SABERES:
            total += inf.contar(dela, s.id, inf.para_contar(dela, {}, visto, todas, []), {}, 0)[0]
        self.assertLessEqual(total, 8 * 15)                              # renda que acaba
        self.assertEqual(inf.para_contar(dela, {}, visto, todas, []), [])

    def test_inscricao_ela_escuta_e_nao_vende(self):
        g = Jogo()
        t, zid, v = diante(g)
        v.vestigios = ["lampiao"]
        r = g.s.informante(t, zid, "contar", "pedra")
        self.assertEqual((r["dito"], r["moedas"], g.s.ciclo.mundo.saberes), (historia.INFORMANTE_PEDRA, 100, {}))
        self.assertNotIn("pedra", [x["id"] for x in r["conte"]])
        v.vestigios = ["a", "b", "c", "d", "e"]
        self.assertEqual(g.s.informante(t, zid, "contar", "pedra")["dito"], historia.INFORMANTE_PEDRAS)

    def test_longe_e_torto(self):
        g = Jogo()
        t, zid, v = diante(g, 3)
        for campos in ({"acao": []}, {"acao": "comprar", "sobre": []}, {"acao": "contar", "sobre": {}}, {"acao": "comprar", "sobre": "pedra"}):
            with self.assertRaises(ErroDoServico):
                g.s.informante(t, zid, **campos)
        com = g.s.informante(t, zid)["vende"][0]["id"]
        with self.assertRaisesRegex(ErroDoServico, "faltam 1 moedas"):
            g.s.informante(t, zid, "comprar", com)
        g.por(v, (0.0, 0.0))
        with self.assertRaisesRegex(ErroDoServico, "perto"):
            g.s.informante(t, zid)

    def test_o_que_se_sabe_sobrevive(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Jogo(banco=b)
            t, zid, v = diante(g)
            v.fornalhas.append("vigia")
            g.s.informante(t, zid, "contar", VIGIA)
            g.s.salvar(com_mundo=True)
            s2 = Servico(semente=3, dias=5, n_jogadores=8, banco=b)
            self.assertEqual(s2.ciclo.mundo.saberes, {VIGIA: 1})
            self.assertEqual(s2._visitante(t).ouvido["contou"], [VIGIA])
            b.fechar()

    def test_textos(self):
        textos = [historia.INFORMANTE_PRIMEIRA, historia.INFORMANTE_PEDRA, historia.INFORMANTE_PEDRAS, historia.INFORMANTE_CONFIRMOU, historia.INFORMANTE_MENTIRA, *historia.INFORMANTE_DIAS,
                  *historia.INFORMANTE_FUNDO, *historia.INFORMANTE_NOVIDADE, *historia.INFORMANTE_JA_SABIA, *historia.INFORMANTE_CARAVANA, *(inf.dizer(s, c, "m") for s in inf.SABERES for c in ("boato", "certo"))]
        for x in textos:
            self.assertFalse(any(ch.isdigit() for ch in x), x)
            self.assertFalse(any(p in x.lower() for p in PROIBIDAS), x)


if __name__ == "__main__":
    unittest.main()
