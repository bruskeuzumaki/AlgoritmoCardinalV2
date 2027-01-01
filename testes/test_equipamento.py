"""A tela de equipamento: a conta do dano fecha com o número grande, e a arma que todos recebem tem nome, rosto e força."""
import itertools
import unittest

from cardinal import obras, previsao
from cardinal.caminhos import CAMINHOS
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


if __name__ == "__main__":
    unittest.main()
