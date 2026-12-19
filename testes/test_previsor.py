"""O previsor: a conta de uma rede treinada fora do jogo, só com a biblioteca padrão, e o que o conselho faz com ela."""
import datetime
import json
import unittest
from unittest import mock

from cardinal import acervo, previsor
from cardinal import conselho as cs
from testes.test_conselho import HOJE, dias


def ficha_de_mentira():
    """Uma rede de um neurônio que só olha o log do passo: dá para conferir a conta à mão."""
    rede = {"w1": [[0.0, 0.0, 0.0, 0.0, 1.0, 0.0]], "b1": [0.0], "w2": [2.0], "b2": 0.0}
    return {"bichos": ["a", "b", "c"], "redes": [rede, rede], "faixas": {"limites_da_queda": [0.5], "limites_das_pessoas": [20], "sobra": [[[-0.1, 0.1], [-0.2, 0.2]], [[-0.05, 0.05], [-0.1, 0.1]]]}}


class TestConta(unittest.TestCase):
    def test_a_conta_bate_com_a_feita_a_mao(self):
        import math
        p = previsor.Previsor(ficha_de_mentira())
        # passo de 0,9 -> r = ln 0,9; o neurônio vê só r, a saída é 2 * tanh(r), e o que se soma ao logit é r * softplus(saída)
        r = math.log(0.9)
        delta = r * math.log1p(math.exp(2 * math.tanh(r)))
        v = p.prever("a", 0.30, 1.0, 0.9, 40)
        self.assertAlmostEqual(v["queda_depois"], previsor.sigmoide(previsor.logit(0.30) + delta), places=3)
        self.assertEqual(v["discordancia"], 0.0)                                  # as duas redes são iguais
        self.assertLess(v["queda_depois"], 0.30)

    def test_a_faixa_vem_do_erro_medido_no_canto_certo(self):
        p = previsor.Previsor(ficha_de_mentira())
        pouco = p.prever("a", 0.30, 1.0, 1.0, 8)        # pouca gente jogando, queda abaixo de 50%: sobra de -0,1 a 0,1
        muito = p.prever("a", 0.30, 1.0, 1.0, 60)
        self.assertAlmostEqual(pouco["faixa"][1] - pouco["queda_depois"], 0.1, places=2)
        self.assertAlmostEqual(muito["faixa"][1] - muito["queda_depois"], 0.05, places=2)
        self.assertLess(muito["faixa"][1] - muito["faixa"][0], pouco["faixa"][1] - pouco["faixa"][0])

    def test_mais_dificil_nunca_faz_cair_menos(self):
        p = previsor.Previsor(ficha_de_mentira())
        p.redes = [{"w1": [[1.0, -1.0, 0.5, 3.0, -2.0, 4.0]], "b1": [-1.0], "w2": [-5.0], "b2": -3.0}]         # pesos à toa, até contrários
        for q in (0.01, 0.2, 0.5, 0.9):
            self.assertLess(p.prever("a", q, 1.0, 0.9, 40)["queda_depois"], q + 1e-9)
            self.assertGreater(p.prever("a", q, 1.0, 1.1, 40)["queda_depois"], q - 1e-9)

    def test_ficha_torta_e_recusada_na_porta(self):
        import copy
        bom = ficha_de_mentira()
        tortas = []
        for mexer in (lambda f: f.update(redes=[]), lambda f: f["faixas"].update(sobra=[[[0, 0]]]), lambda f: f["redes"][0].update(b2=float("nan")),
                      lambda f: f["redes"][0].update(w1=[[1.0]]), lambda f: f.update(bichos=["a"])):
            f = copy.deepcopy(bom)
            mexer(f)
            tortas.append(f)
        for f in tortas:
            with self.assertRaises(acervo.ErroNoAcervo):
                previsor.Previsor(f)
            with mock.patch.object(acervo, "ler", return_value=f):
                self.assertIsNone(previsor.carregar())

    def test_o_limite_de_meio_por_cento_nao_vira_o_contrario(self):
        p = previsor.carregar()
        self.assertLessEqual(p.prever("lobo_cinzento", 0.2, 1.0, 0.9, 30)["queda_depois"], 0.2)
        self.assertGreaterEqual(p.prever("lobo_cinzento", 0.2, 1.0, 1.1, 30)["queda_depois"], 0.2)
        self.assertLessEqual(p.prever("lobo_cinzento", 0.006, 1.0, 0.9, 30)["queda_depois"], 0.006)

    def test_se_o_previsor_falha_a_proposta_sai_so_com_a_direcao(self):
        class Quebrado:
            def prever(self, *a):
                raise ZeroDivisionError
        c = cs.Conselho()
        c.previsor = Quebrado()
        [p] = c.analisar(dias("bosque", 60, 50), HOJE)
        self.assertTrue(p.simulacao["metodo"].startswith("só a direção"))

    def test_nao_inventa_o_que_nao_sabe(self):
        p = previsor.Previsor(ficha_de_mentira())
        self.assertIsNone(p.prever("dragao", 0.3, 1.0, 0.9, 40))
        self.assertIsNone(p.prever("a", 0.3, 1.0, 0.9, 0))        # ninguém jogou
        self.assertIsNone(p.prever("a", 0.3, 0.0, 0.9, 40))

    def test_zero_e_cem_por_cento_nao_quebram_a_conta(self):
        p = previsor.Previsor(ficha_de_mentira())
        for q in (0.0, 1.0):
            v = p.prever("a", q, 1.0, 1.1, 40)
            self.assertTrue(0.0 <= v["faixa"][0] <= v["queda_depois"] <= v["faixa"][1] <= 1.0, v)


class TestArquivo(unittest.TestCase):
    def test_o_mundo_traz_um_previsor_inteiro_e_honesto(self):
        p = previsor.carregar()
        self.assertIsNotNone(p)
        ficha = json.loads((acervo.MUNDOS / acervo.MUNDO / "previsor.json").read_text(encoding="utf-8"))
        self.assertIn("mentira", ficha["aviso"])
        self.assertEqual(set(p.bichos), {r.nativo for r in cs.CAMPOS.values()})
        n_in = len(p.bichos) + 3
        for r in p.redes:
            self.assertTrue(all(len(linha) == n_in for linha in r["w1"]) and len(r["w1"]) == len(r["b1"]) == len(r["w2"]))
        m = p.medidas
        self.assertLess(m["erro_do_modelo"], m["erro_de_nada_muda"])                # ao menos serve mais do que dizer que nada muda
        self.assertGreater(m["faixa_cobre_na_pratica"], 0.85)

    def test_a_direcao_esta_certa_nos_passos_do_jogo(self):
        p = previsor.carregar()
        for bicho in p.bichos:
            for q in (0.06, 0.15, 0.30, 0.50):
                alivia, aperta = p.prever(bicho, q, 1.0, 0.9, 40), p.prever(bicho, q, 1.0, 1.1, 40)
                self.assertLess(alivia["queda_depois"], q + 0.005, (bicho, q))
                self.assertGreater(aperta["queda_depois"], q - 0.005, (bicho, q))
                self.assertLess(alivia["queda_depois"], aperta["queda_depois"])
                self.assertLessEqual(alivia["faixa"][0], alivia["queda_depois"])

    def test_sem_arquivo_ou_com_arquivo_torto_ele_cala(self):
        self.assertIsNone(previsor.carregar("mundo_que_nao_existe"))
        with mock.patch.object(acervo, "ler", return_value={"bichos": ["a"]}):
            self.assertIsNone(previsor.carregar())


class TestNoConselho(unittest.TestCase):
    def test_a_proposta_traz_quanto_e_com_que_faixa(self):
        [p] = cs.Conselho().analisar(dias("bosque", 60, 50), HOJE)
        s = p.simulacao
        self.assertEqual(s["confianca"], "baixa")
        self.assertIn("mentira", s["metodo"])
        self.assertLess(s["queda_depois"], s["queda_agora"])
        self.assertLessEqual(s["faixa"][0], s["queda_depois"])
        self.assertGreaterEqual(s["faixa"][1], s["queda_depois"])

    def test_sem_o_previsor_ele_volta_a_dizer_so_a_direcao(self):
        c = cs.Conselho()
        c.previsor = None
        [p] = c.analisar(dias("bosque", 60, 50), HOJE)
        self.assertTrue(p.simulacao["metodo"].startswith("só a direção"))
        self.assertNotIn("queda_depois", p.simulacao)

    def test_nao_endurece_se_a_faixa_passa_do_limite(self):
        class Medroso:
            def prever(self, *a):
                return {"queda_agora": 0.01, "queda_depois": 0.2, "faixa": [0.1, cs.CAI_DEMAIS + 0.05], "discordancia": 0.0}
        c = cs.Conselho()
        c.previsor = Medroso()
        self.assertEqual(c.analisar(dias("cinzal", 900, 3, pessoas=60), HOJE), [])
        c = cs.Conselho()
        self.assertEqual(len(c.analisar(dias("cinzal", 900, 3, pessoas=60), HOJE)), 1)       # com o previsor de verdade, o passo é pequeno e passa

    def test_depois_do_sim_ele_confere_o_que_previu(self):
        c = cs.Conselho()
        linhas = dias("bosque", 60, 50)
        [p] = c.analisar(linhas, HOJE)
        c.admin.aprovar(p.id, cs.AUTOR, cs.dia_de(HOJE))
        depois = HOJE + datetime.timedelta(days=20)
        m = c.medir_depois(p, linhas + dias("bosque", 100, 8, quando=depois), depois)
        self.assertEqual(m["previsto"], p.simulacao["queda_depois"])
        self.assertEqual(m["erro_da_previsao"], round(m["depois"] - m["previsto"], 3))
        self.assertIsInstance(m["dentro_da_faixa"], bool)

    def test_ele_so_recebe_agregado(self):
        import inspect
        self.assertEqual(list(inspect.signature(previsor.Previsor.prever).parameters), ["self", "bicho", "queda", "de", "para", "pessoas"])


if __name__ == "__main__":
    unittest.main()
