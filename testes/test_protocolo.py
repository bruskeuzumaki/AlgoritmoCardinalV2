import math
import unittest

from cardinal.combate import Arma
from cardinal.combate_gestos import GESTOS, Combatente
from cardinal.habilidades import HABILIDADES
from cardinal.protocolo import (ErroDeProtocolo, comando_de_voz, parametros_do_ponto_fraco, ponto_fraco,
                                regras_publicas, traduzir)

CB = Combatente("j", 3.0, (HABILIDADES["golpe_firme"], HABILIDADES["juramento_de_aco"]), Arma("incomum", 60.0))
SEM = 1234


def traco(pontos, t0=1.0, dur=0.2, **extra):
    n = len(pontos)
    return {"tipo": "traco", "pontos": [[x, y, t0 + dur * i / (n - 1)] for i, (x, y) in enumerate(pontos)], **extra}


class TestGolpe(unittest.TestCase):
    def test_golpe_no_ponto_fraco_tem_mira_quase_zero(self):
        fx = ponto_fraco(1.1, SEM)
        (a,) = traduzir([traco([(fx, -0.6), (fx, 0.2)])], [CB], SEM)
        self.assertEqual(a["acao"], "golpear")
        self.assertLess(abs(a["mira"]), 0.15)

    def test_golpe_longe_do_ponto_fraco_erra_a_mira(self):
        fx = ponto_fraco(1.1, SEM)
        longe = -0.9 if fx > 0 else 0.9
        (a,) = traduzir([traco([(longe, -0.6), (longe, 0.2)])], [CB], SEM)
        self.assertGreater(abs(a["mira"]), 0.5)

    def test_velocidade_vem_do_comprimento_e_da_duracao_e_tem_teto(self):
        (lento,) = traduzir([traco([(0, -0.6), (0, 0.2)], dur=0.8)], [CB], SEM)
        (rapido,) = traduzir([traco([(0, -1.0), (0, 0.5)], dur=0.001)], [CB], SEM)
        self.assertAlmostEqual(lento["vel"], 1.0, places=1)
        self.assertEqual(rapido["vel"], 12.0)          # a mão do mouse não passa do limite humano

    def test_peteleco_curto_nao_vira_golpe_cheio(self):
        # mesmo rapidíssimo na tela, um traço curto é limitado pelo curso do braço (balanco.py)
        (curto,) = traduzir([traco([(0, -0.1), (0, 0.03)], dur=0.001)], [CB], SEM)
        self.assertLess(curto["vel"], 4.0)

    def test_o_cliente_nao_escolhe_a_mira(self):
        (a,) = traduzir([{**traco([(0.9, -0.5), (0.9, 0.2)]), "mira": 0.0, "vel": 9}], [CB], SEM)
        self.assertNotEqual(a["mira"], 0.0)

    def test_ponto_fraco_e_deterministico_e_limitado(self):
        self.assertEqual(parametros_do_ponto_fraco(SEM), parametros_do_ponto_fraco(SEM))
        self.assertTrue(all(abs(ponto_fraco(t / 10, SEM)) <= 0.6 + 1e-9 for t in range(900)))


class TestDefesas(unittest.TestCase):
    def test_arrastar_a_partir_do_chao_e_esquiva_para_o_lado(self):
        for dx, lado in ((-0.6, -1), (0.6, 1), (0.0, 0)):
            (a,) = traduzir([traco([(0, 0.7), (dx, 0.95)])], [CB], SEM)
            self.assertEqual((a["acao"], a["lado"]), ("esquivar", lado))

    def test_toque_apara_na_faixa(self):
        for x, lado in ((-0.8, -1), (0.0, 0), (0.8, 1)):
            (a,) = traduzir([{"tipo": "toque", "t": 2.0, "x": x, "y": 0.0}], [CB], SEM)
            self.assertEqual((a["acao"], a["lado"]), ("aparar", lado))

    def test_defesa_direta_do_teclado_ou_da_voz(self):
        (a,) = traduzir([{"tipo": "defesa", "t": 1.0, "acao": "esquivar", "lado": 1}], [CB], SEM)
        self.assertEqual((a["acao"], a["lado"]), ("esquivar", 1))

    def test_voz(self):
        self.assertEqual(comando_de_voz("Esquiva esquerda"), {"tipo": "defesa", "acao": "esquivar", "lado": -1})
        self.assertEqual(comando_de_voz("aparar no centro")["lado"], 0)
        self.assertEqual(comando_de_voz("apara direita")["acao"], "aparar")
        self.assertIsNone(comando_de_voz("bom dia"))
        self.assertIsNone(comando_de_voz("esquiva"))


class TestHabilidade(unittest.TestCase):
    def test_gesto_bem_desenhado_tem_precisao_alta(self):
        pts = [(x * 0.8, y * 0.8) for x, y in GESTOS["juramento"]]
        (a,) = traduzir([traco(pts, dur=1.0, habilidade="juramento_de_aco")], [CB], SEM)
        self.assertEqual(a["acao"], "habilidade")
        self.assertGreater(a["precisao"], 0.9)

    def test_gesto_errado_tem_precisao_baixa(self):
        (a,) = traduzir([traco([(-0.5, 0), (0.5, 0)], dur=1.0, habilidade="juramento_de_aco")], [CB], SEM)
        self.assertLess(a["precisao"], 0.35)

    def test_habilidade_que_o_personagem_nao_tem(self):
        with self.assertRaises(ErroDeProtocolo):
            traduzir([traco([(0, 0), (0.5, 0.5)], habilidade="lamina_eterna")], [CB], SEM)

    def test_tracado_resultante_cabe_no_braco(self):
        pts = [(x * 0.8, y * 0.8) for x, y in GESTOS["juramento"]]
        (a,) = traduzir([traco(pts, dur=1.0, habilidade="juramento_de_aco")], [CB], SEM)
        self.assertEqual(len(a["tracado"]), 24)


class TestRecusas(unittest.TestCase):
    def test_entradas_rapidas_demais_sao_descartadas(self):
        e = [{"tipo": "toque", "t": 1.0, "x": 0, "y": 0}, {"tipo": "toque", "t": 1.1, "x": 0, "y": 0},
             {"tipo": "toque", "t": 1.3, "x": 0, "y": 0}]
        self.assertEqual([a["t"] for a in traduzir(e, [CB], SEM)], [1.0, 1.3])

    def test_malformadas(self):
        ruins = [{"tipo": "teletransporte"}, {"tipo": "toque", "t": float("nan"), "x": 0, "y": 0},
                 {"tipo": "toque", "t": 1, "x": 9, "y": 0}, {"tipo": "toque", "t": 999, "x": 0, "y": 0},
                 {"tipo": "defesa", "t": 1, "acao": "esquivar", "lado": 7}, {"tipo": "defesa", "t": 1, "acao": "voar", "lado": 0},
                 traco([(0, 0), (0.001, 0)]), {"tipo": "traco", "pontos": [[0, 0, 1]]},
                 {"tipo": "traco", "pontos": [[0, 0, 2], [0.5, 0, 1]]}, "texto", {"tipo": "toque", "t": True, "x": 0, "y": 0}]
        for r in ruins:
            with self.assertRaises(ErroDeProtocolo, msg=str(r)):
                traduzir([r], [CB], SEM)

    def test_regras_publicas_nao_trazem_o_que_decide_a_luta(self):
        r = regras_publicas()
        self.assertIn("gestos", r)
        texto = str(r).lower()
        for proibido in ("dano", "vida_do_monstro", "perigo", "sorte"):
            self.assertNotIn(proibido, texto)


if __name__ == "__main__":
    unittest.main()
