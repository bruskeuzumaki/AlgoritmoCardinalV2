"""A tela de equipamento: a conta do dano fecha com o número grande, e a arma que todos recebem tem nome, rosto e força."""
import itertools
import unittest

from cardinal import obras, previsao
from cardinal.caminhos import CAMINHOS
from cardinal.servico import ErroDoServico
from testes.test_dupla import Porta

CLASSES = {"guerreiro": "espada_curta", "guardiao": "espada_curta", "mago": "cajado", "cacador": "arco", "sacerdotisa": "sino"}


class TestDeOndeVem(unittest.TestCase):
    def test_as_partes_somam_o_fio_em_todo_metal_nota_raridade_e_desgaste(self):
        for metal, nota, rara, gasto in itertools.product(obras.METAL, (0, 37.5, 88, 100), ("normal", "incomum", "rara", "epica", "lendaria"), (1.0, .4, 0.0)):
            for receita in obras.ARMA_DE:
                o = obras.completar({"id": 1, "receita": receita, "material": metal, "nota": nota, "trincou": False, "nascenca": 0, "titulo": "", "autor": "x"}, rara)
                o["durabilidade"] = gasto
                partes = obras.de_onde_vem(o)
                self.assertAlmostEqual(1 + sum(partes.values()), obras.fio(o), places=9)
                self.assertLessEqual(partes["desgaste"], 1e-9)
                self.assertGreaterEqual(min(partes["metal"], partes["nota"], partes["raridade"]), 0)


class TestConta(unittest.TestCase):
    def test_a_conta_fecha_com_o_dano_da_ficha_nas_cinco_classes(self):
        for classe, receita in CLASSES.items():
            g = Porta(classe)
            for i, (metal, nota) in enumerate((("ferro_bruto", 12), ("aco", 88)), 1):
                g.dar_a_ela(id=i, receita=receita, material=metal, nota=nota)["durabilidade"] = .5
            p = g.s.perfil(g.t)
            self.assertEqual(len(p["armas"]), 2, classe)
            for a in p["armas"]:
                self.assertEqual(sum(u["quanto"] for u in a["conta"]), a["dano"], (classe, a["material"]))
                self.assertEqual(a["conta"][0]["quanto"], p["arma_comum"]["dano"])
                self.assertTrue(all(u["de"] and "{" not in u["de"] for u in a["conta"]))
                self.assertLess(a["conta"][-1]["quanto"], 0)                # o fio gasto aparece, e tira

    def test_arma_de_outra_classe_nao_tem_conta(self):
        g = Porta("mago")
        g.dar_a_ela(id=1, receita="espada_curta")
        a = g.s.perfil(g.t)["armas"][0]
        self.assertTrue(a["porque_nao"])
        self.assertEqual((a["dano"], a["conta"]), (0, []))

    def test_diz_de_quem_foi_a_mao(self):
        g = Porta("guerreiro")
        g.dar_a_ela(id=1, nota=80)
        g.dar_a_ela(id=2, nota=80)["autor"] = "outra pessoa"
        ditos = {a["id"]: " ".join(u["de"] for u in a["conta"]) for a in g.s.perfil(g.t)["armas"]}
        self.assertIn("A sua mão", ditos[1])
        self.assertIn("quem forjou", ditos[2])


class TestArmaComum(unittest.TestCase):
    def test_todo_caminho_tem_a_sua(self):
        for classe in (*CLASSES, "aprendiz"):
            g = Porta("" if classe == "aprendiz" else classe)
            c = g.s.perfil(g.t)["arma_comum"]
            self.assertEqual(c["dano"], previsao.na_tela(previsao.dano(g.v.combatente, 1.0)))
            self.assertIn("comum", c["nome"])
            self.assertEqual(obras.ARMA_DE[c["vista"].split("|")[0]], CAMINHOS[classe].na_mao, c["vista"])


class TestTrocouDeClasse(unittest.TestCase):
    """A espada do Aprendiz não fica presa na mão de quem virou Mago."""

    def test_ela_sai_da_mao_e_pode_ser_dada_ou_leiloada(self):
        g = Porta("guerreiro")
        o = g.dar_a_ela(id=1, nota=80)
        g.v.inventario.append(("couro_da_loba", "incomum"))
        g.s.empunhar(g.t, 1)
        g.s.prender(g.t, 1, "couro_da_loba")
        with self.assertRaisesRegex(ErroDoServico, "guarde"):
            g.s.leilao_anunciar(g.t, 1, 2)
        g.v.preset = "mago"
        a = g.s.perfil(g.t)["armas"][0]
        self.assertFalse(a["na_mao"])
        self.assertEqual(a["complemento"] != "", True)
        g.s.prender(g.t, 1, "")                                  # de outra classe, e o couro sai inteiro
        self.assertIsNone(o["complemento"])
        self.assertEqual(g.s._id_na_mao(g.v), 0)
        g.juntar()
        self.assertIn(1, [p["id"] for p in g.dele("Mécia")["pode_dar"]])
        g.s.leilao_anunciar(g.t, 1, 2)

    def test_o_couro_nao_tem_preco_e_o_apagado_se_diz(self):
        g = Porta("mago")
        g.v.inventario[:] = [("couro_da_loba", "incomum"), ("presa_afiada", "normal"), ("presa_afiada", "incomum"), ("pele_de_lobo", "normal")]
        i = g.s.perfil(g.t)["inventario"]
        self.assertEqual(i[0]["valor"], 0)
        self.assertGreater(i[3]["valor"], 0)
        self.assertEqual([x["apagado"] for x in i], [False, True, False, False])


class TestPalavraDaQualidade(unittest.TestCase):
    def test_qualidade_e_raridade_nao_dividem_palavra(self):
        from cardinal import oficio, raridade
        nomes = {nome.lower() for _, nome in oficio.TIERS}
        self.assertFalse(nomes & set(raridade.RARIDADES))

    def test_peca_antiga_muda_de_palavra_so_na_tela(self):
        g = Porta("guerreiro")
        o = g.dar_a_ela(id=1, nota=78)
        o["qualidade"] = "Rara"
        p = g.s.perfil(g.t)
        self.assertEqual((p["armas"][0]["qualidade"], p["armas"][0]["raridade"], p["obras"][0]["qualidade"]), ("Ótima", o["raridade"], "Ótima"))
        self.assertEqual(o["qualidade"], "Rara")


if __name__ == "__main__":
    unittest.main()
