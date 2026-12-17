"""O conserto, a bolsa e o casebre de quem joga de verdade: gasta-se moeda, ganha-se conforto, e nada se perde."""
import json
import tempfile
import unittest

from cardinal import andar, casebre, historia, obras, terreno
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import Jogo
from testes.test_obras import crua

COMUM, RARO = ("pele_de_lobo", "normal"), ("nucleo_de_brasa", "rara")


def com_lamina(g, autor=None, nota=100.0):
    t, zid, v = g.novo()
    v.obras.append(obras.completar({**crua(nota=nota), "autor": autor or v.pid}, "rara"))
    g.s.empunhar(t, 1)
    return t, zid, v


def cair(g, v):
    viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
    viva.ao_cair(v.pid)
    return [e for e in viva.eventos if e["tipo"] == "desgaste" and e.get("para") == v.pid]


class TestConserto(unittest.TestCase):
    def test_a_queda_gasta_so_o_ganho_da_lamina(self):
        g = Jogo()
        t, _, v = com_lamina(g)
        cheio, (o,) = v.combatente.poder, v.obras
        nua = cheio / (1 + obras.ganho_da_nota(o))
        self.assertEqual(len(cair(g, v)), 1)
        self.assertLess(v.combatente.poder, cheio)
        for _ in range(10):
            cair(g, v)
        self.assertEqual((o["durabilidade"], obras.estado(o)), (0.0, "cega"))
        self.assertAlmostEqual(v.combatente.poder, nua * (1 + 0.08 * C.durabilidade_piso))      # nunca menos que isto
        self.assertTrue(obras.pode_empunhar(o))

    def test_sem_lamina_propria_nada_se_gasta(self):
        g = Jogo()
        _, _, v = g.novo()
        self.assertEqual(cair(g, v), [])

    def test_consertar_custa_e_a_propria_mao_devolve_inteira(self):
        for autor, ate in ((None, 1.0), ("cavaleiro", C.reparo_restaura_npc)):
            g = Jogo()
            t, _, v = com_lamina(g, autor)
            with self.assertRaises(ErroDoServico):
                g.s.consertar(t, 1)
            cair(g, v), cair(g, v)
            preco = g.s.perfil(t)["armas"][0]["conserto"]
            self.assertGreater(preco, 0)
            with self.assertRaisesRegex(ErroDoServico, "faltam"):
                g.s.consertar(t, 1)
            v.moedas, antes = preco + 5, g.s.ciclo.moedas_de_reparo
            p = g.s.consertar(t, 1)
            self.assertEqual((p["moedas"], p["armas"][0]["durabilidade"], p["armas"][0]["conserto"]), (5, ate, 0))
            self.assertEqual(g.s.ciclo.moedas_de_reparo, antes + preco)            # saiu do mundo

    def test_pedido_torto(self):
        g = Jogo()
        t, zid, v = com_lamina(g)
        for x in (None, [], {}, "1", 99):
            with self.assertRaises(ErroDoServico):
                g.s.consertar(t, x)
        g.por(v, andar.SOLEIRA)
        for campos in ({"acao": []}, {"acao": "vender"}, {"acao": "guardar", "material": [], "raridade": "normal"}, {"acao": "tirar", "material": "x", "raridade": "y", "quantos": -1}):
            with self.assertRaises(ErroDoServico):
                g.s.casebre(t, zid, **campos)


class TestBolsa(unittest.TestCase):
    def test_cheia_fica_o_mais_raro_e_nada_do_que_havia_de_bom_some(self):
        bolsa = [COMUM] * C.bolsa_max
        self.assertEqual(casebre.recolher(bolsa, [COMUM]), ([], 1))
        self.assertEqual(casebre.recolher(bolsa, [RARO, COMUM]), ([RARO], 2))
        self.assertEqual((len(bolsa), bolsa.count(RARO)), (C.bolsa_max, 1))

    def test_quem_ja_carregava_mais_nao_perde(self):
        bolsa = [RARO] * (C.bolsa_max + 30)
        self.assertEqual(casebre.recolher(bolsa, [COMUM]), ([], 1))
        self.assertEqual(len(bolsa), C.bolsa_max + 30)


class TestCasebre(unittest.TestCase):
    def na_soleira(self, g, moedas=0):
        t, zid, v = g.novo()
        g.por(v, andar.SOLEIRA)
        v.moedas = moedas
        return t, zid, v

    def test_comprar_guardar_tirar(self):
        g = Jogo()
        t, zid, v = self.na_soleira(g, 299)
        r = g.s.casebre(t, zid)
        self.assertEqual((r["minha"], r["preco"], r["texto"]), (False, 300, historia.CASEBRE_A_VENDA))
        for acao, erro in (("comprar", "faltam 1"), ("guardar", "não é seu")):
            with self.assertRaisesRegex(ErroDoServico, erro):
                g.s.casebre(t, zid, acao, *COMUM)
        v.moedas = 310
        self.assertEqual(g.s.casebre(t, zid, "comprar")["jogador"]["moedas"], 10)
        v.inventario = [COMUM] * 25 + [RARO]
        r = g.s.casebre(t, zid, "guardar", *RARO)
        self.assertEqual([x["material"] for x in r["bau"]], [RARO[0]])
        r = g.s.casebre(t, zid, "guardar", *COMUM, 99)
        self.assertEqual((len(r["bau"]), r["cabe"], len(v.inventario)), (20, 20, 6))
        with self.assertRaisesRegex(ErroDoServico, "cheio"):
            g.s.casebre(t, zid, "guardar", *COMUM)
        g.s.vender_saque(t)                                            # a Guilda leva a bolsa; o baú, não
        self.assertEqual(len(g.s.casebre(t, zid, "tirar", *RARO)["bau"]), 19)
        self.assertEqual(v.inventario, [RARO])
        with self.assertRaisesRegex(ErroDoServico, "já é seu"):
            g.s.casebre(t, zid, "comprar")

    def test_so_na_soleira(self):
        g = Jogo()
        t, zid, v = self.na_soleira(g, 300)
        g.por(v, (0.0, 0.0))
        with self.assertRaisesRegex(ErroDoServico, "encruzilhada"):
            g.s.casebre(t, zid, "comprar")
        self.assertEqual(v.moedas, 300)

    def test_manutencao_atraso_e_acerto(self):
        g = Jogo()
        t, zid, v = self.na_soleira(g, 300)
        g.s.casebre(t, zid, "comprar")
        v.inventario = [COMUM] * 2
        g.s.casebre(t, zid, "guardar", *COMUM)
        for _ in range(8):
            g.s.avancar_dia()
        self.assertTrue(v.casa["atrasada"])
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.assertEqual(sum(e["tipo"] == "casa" for e in viva.eventos), 1)
        with self.assertRaisesRegex(ErroDoServico, "em dia"):
            g.s.casebre(t, zid, "guardar", *COMUM)
        g.s.casebre(t, zid, "tirar", *COMUM)                           # o que é seu sai sempre
        self.assertEqual(v.casa["nivel"], 1)
        v.moedas = 3
        r = g.s.casebre(t, zid)
        self.assertEqual((r["atrasada"], v.moedas), (False, 2))

    def test_quem_esta_fora_nao_paga(self):
        g = Jogo()
        t, zid, v = self.na_soleira(g, 400)
        g.s.casebre(t, zid, "comprar")
        g.s.sair_da_zona(zid, t)
        for _ in range(30):
            g.s.avancar_dia()
        self.assertEqual((v.moedas, v.casa["atrasada"]), (100, False))

    def test_sobrevive_ao_servidor_e_a_personagem_de_antes(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Jogo(banco=b)
            t, zid, v = self.na_soleira(g, 300)
            g.s.casebre(t, zid, "comprar")
            v.inventario = [RARO]
            g.s.casebre(t, zid, "guardar", *RARO)
            g.s.salvar(com_mundo=True)
            s2 = Servico(semente=3, dias=5, n_jogadores=8, banco=b)
            self.assertEqual([tuple(x) for x in s2._visitante(t).casa["bau"]], [RARO])
            velho = s2._registro(s2._visitante(t), s2.mundo_id)
            velho.pop("casa")
            self.assertEqual(s2._do_registro("outro", json.loads(json.dumps(velho))).casa, casebre.nova())
            b.fechar()

    def test_o_lugar_existe(self):
        t = terreno.da_zona("campo_aberto")
        self.assertTrue(t.livre(andar.SOLEIRA))
        self.assertFalse(t.livre(andar.CASEBRE[0]))
        self.assertIsNotNone(t.caminho(andar.SOLEIRA, andar.chegada(andar.FORNALHAS[1])))

    def test_textos(self):
        textos = [historia.CASEBRE_A_VENDA, historia.CASEBRE_COMPRADO, historia.CASEBRE_ATRASADO, *historia.CASEBRE_NOTAS, historia.BOLSA_CHEIA, *historia.LAMINA_GASTA.values(),
                  historia.LAMINA_CAIU, historia.CONSERTO_DA_SUA_MAO, historia.CONSERTO_DE_OUTRA_MAO]
        for x in textos:
            self.assertFalse(any(ch.isdigit() for ch in x), x)
            self.assertFalse(any(p in x.lower() for p in ("juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro")), x)
        self.assertEqual(len({casebre.nota(d, "j1234") for d in range(40)}), len(historia.CASEBRE_NOTAS))


if __name__ == "__main__":
    unittest.main()
