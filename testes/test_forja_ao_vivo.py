"""Forja ao vivo: mouse, teclado e (depois) VR falam a mesma língua e batem com a mesma lei."""

import math
import unittest

from cardinal.balanco import limite_pelo_curso
from cardinal.ferraria import RECEITAS
from cardinal.ferraria.ao_vivo import (CARGA_PLENA, ELEVACAO_MINIMA, INTERVALO_ENTRE_BATIDAS, VELOCIDADE_PLENA,
                                       ErroDeProtocoloDaForja, cor_do_revenimento, medir_batida, medir_lixa,
                                       medir_lixa_tecla, reproduzir, traduzir)
from cardinal.ferraria.sessao import ErroDeForja
from cardinal.servico import ErroDoServico, Servico


def balanco(x, altura, t_impacto, descida=0.15, subida=0.4, x_final=None):
    """Trajetória de um martelo: sobe até `altura`, desce em `descida` segundos e cruza a peça."""
    xf = x if x_final is None else x_final
    pts = [[x, 0.02, t_impacto - descida - subida]]
    for i in range(1, 6):
        pts.append([x, 0.02 + (altura - 0.02) * i / 5, t_impacto - descida - subida + subida * i / 5])
    for i in range(1, 9):
        k = i / 8
        pts.append([x + (xf - x) * k, altura * (1 - k) - 0.01 * k, t_impacto - descida + descida * k])
    return {"tipo": "batida", "pontos": pts}


class TestBalancoDoMartelo(unittest.TestCase):
    def test_golpe_acontece_no_contato_e_a_forca_vem_da_descida(self):
        g = medir_batida([tuple(p) for p in balanco(0.5, 0.5, 2.0)["pontos"]])
        self.assertEqual(g["tipo"], "martelar")
        self.assertAlmostEqual(g["t"], 2.0, places=2)
        self.assertAlmostEqual(g["posicao"], 0.5, places=3)
        self.assertGreater(g["forca"], 0.5)

    def test_descida_lenta_e_golpe_leve(self):
        forte = medir_batida([tuple(p) for p in balanco(0.5, 0.5, 2.0, descida=0.1)["pontos"]])
        leve = medir_batida([tuple(p) for p in balanco(0.5, 0.5, 2.0, descida=0.8)["pontos"]])
        self.assertLess(leve["forca"], forte["forca"] / 2)

    def test_peteleco_de_mouse_sem_levantar_o_martelo_nao_vale_golpe_cheio(self):
        # um traço curtíssimo mas "rapidíssimo" na tela: o curso limita a velocidade
        g = medir_batida([tuple(p) for p in balanco(0.5, 0.1, 2.0, descida=0.001)["pontos"]])
        self.assertLessEqual(g["vel"], limite_pelo_curso(0.1) + 1e-6)
        self.assertLess(g["forca"], 0.65)
        cheio = medir_batida([tuple(p) for p in balanco(0.5, 0.6, 2.0, descida=0.001)["pontos"]])
        self.assertEqual(cheio["forca"], 1.0)

    def test_finta_toque_leve_e_bigorna(self):
        sobe = [(0.5, 0.1, 1.0), (0.5, 0.4, 1.2), (0.5, 0.2, 1.4)]
        self.assertEqual(medir_batida(sobe)["tipo"], "finta")
        encosta = [(0.5, ELEVACAO_MINIMA / 2, 1.0), (0.5, -0.01, 1.3)]
        self.assertEqual(medir_batida(encosta)["tipo"], "toque_leve")
        fora = medir_batida([tuple(p) for p in balanco(1.3, 0.5, 2.0)["pontos"]])
        self.assertEqual(fora["tipo"], "bigorna")

    def test_o_cliente_nao_escolhe_a_forca(self):
        e = {**balanco(0.5, 0.3, 2.0, descida=0.6), "forca": 1.0, "vel": 9}
        (a,) = traduzir([e])
        self.assertLess(a["forca"], 0.5)

    def test_batidas_rapidas_demais_sao_descartadas(self):
        ev = traduzir([balanco(0.3, 0.5, 2.0), balanco(0.4, 0.5, 2.0 + INTERVALO_ENTRE_BATIDAS / 2),
                       balanco(0.5, 0.5, 2.0 + INTERVALO_ENTRE_BATIDAS * 1.1)])
        self.assertEqual([round(a["posicao"], 1) for a in ev], [0.3, 0.5])

    def test_teclado_carrega_a_forca_segurando(self):
        (a,) = traduzir([{"tipo": "batida_carregada", "t0": 1.0, "t": 1.0 + CARGA_PLENA / 2, "x": 0.25}])
        self.assertAlmostEqual(a["forca"], 0.5, places=3)
        (b,) = traduzir([{"tipo": "batida_carregada", "t0": 1.0, "t": 1.0 + 3 * CARGA_PLENA, "x": 0.25}])
        self.assertEqual(b["forca"], 1.0)

    def test_mouse_e_teclado_alcancam_a_mesma_forca_maxima(self):
        mouse = medir_batida([tuple(p) for p in balanco(0.5, 0.8, 2.0, descida=0.05)["pontos"]])
        (tecla,) = traduzir([{"tipo": "batida_carregada", "t0": 1.0, "t": 3.0, "x": 0.5}])
        self.assertEqual(mouse["forca"], tecla["forca"])

    def test_entradas_impossiveis_sao_recusadas(self):
        ruins = [
            {"tipo": "batida", "pontos": [[0.5, 0.5, 1.0]]},
            {"tipo": "batida", "pontos": [[0.5, 3.0, 1.0], [0.5, -0.1, 1.1]]},
            {"tipo": "batida", "pontos": [[0.5, 0.5, 2.0], [0.5, -0.1, 1.0]]},
            {"tipo": "batida_carregada", "t0": 1.0, "t": 9.0, "x": 0.5},
            {"tipo": "batida_carregada", "t0": 1.0, "t": 1.5, "x": 1.4},
            {"tipo": "temperar", "t": 1.0, "meio": "lava"},
            {"tipo": "fole", "t": 1.0, "nivel": 2},
            {"tipo": "teletransporte", "t": 1.0},
        ]
        for e in ruins:
            with self.assertRaises(ErroDeProtocoloDaForja, msg=str(e)):
                traduzir([e])


class TestLixaERevenimento(unittest.TestCase):
    def test_lixa_boa_cobre_a_peca_firme_e_no_ritmo(self):
        boa, ruim = [], []
        for i in range(120):        # 4 s, 3 inversões por segundo, ao longo da peça toda
            t = i / 30
            boa.append((0.5 + 0.48 * math.sin(2 * math.pi * 1.5 * t), 0.0, t))
            ruim.append((0.2 + 0.05 * math.sin(2 * math.pi * 1.5 * t), 0.15 * math.sin(7 * t), t))
        sb, pb = medir_lixa(boa)
        _, pr = medir_lixa(ruim)
        self.assertGreater(pb, 0.85)
        self.assertLess(pr, pb - 0.3)
        self.assertAlmostEqual(sb, 119 / 30, places=1)

    def test_lixa_no_teclado_premia_alternancia_regular(self):
        boa = [[1.0 + i * 0.25, -1 if i % 2 else 1] for i in range(16)]
        ruim = [[1.0 + i * 0.25 + (0.2 if i % 3 == 0 else 0), 1] for i in range(16)]
        self.assertGreater(medir_lixa_tecla(boa)[1], 0.9)
        self.assertLess(medir_lixa_tecla(ruim)[1], 0.5)

    def test_cor_do_revenimento_vem_do_tempo_sobre_o_fogo(self):
        self.assertIsNone(cor_do_revenimento(2.0))
        self.assertEqual(cor_do_revenimento(9.0), "palha_clara")
        self.assertEqual(cor_do_revenimento(19.0), "azul")


class _Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def _ferreiro(servico, relogio, token, receita="ferradura", material="ferro_refinado", teclado=False):
    """Um jogador roteirizado: aquece até o laranja, bate onde está mais grosso, volta ao fogo quando
    a cor apaga, termina a peça e lixa. Mouse (balanço) ou teclado (carga)."""
    from cardinal import minerio
    if receita in minerio.CUSTO_DA_PECA:                       # a forja gasta o metal: o roteiro traz o dele
        servico.visitantes[token].inventario += [(material, "normal")] * minerio.custo_no_metal(receita, material)
    ini = servico.iniciar_forja(token, receita, material, "teclado" if teclado else "mouse")
    f, alvo, inicio = ini["forja"], RECEITAS[receita]["perfil_alvo"], relogio.t
    agora = lambda: relogio.t - inicio

    def mandar(*entradas):
        return servico.entradas_da_forja(f, token, list(entradas))

    def esperar(s):
        relogio.t += s
        return mandar()

    def aquecer_ate(cores):
        mandar({"tipo": "peca", "t": agora(), "onde": "fogo"})
        for _ in range(400):
            r = esperar(1.0)
            if r["cor"] in cores:
                break
        return mandar({"tipo": "peca", "t": agora(), "onde": "bigorna"})

    mandar({"tipo": "fole", "t": agora(), "nivel": 0.65})
    r = aquecer_ate(("laranja", "amarelo"))
    for _ in range(300):
        folga = [e - a for e, a in zip(r["perfil"], alvo)]
        i = max(range(8), key=lambda k: folga[k])
        if folga[i] < 0.025:
            break
        if r["cor"] in ("fria", "vermelho escuro", "vermelho cereja"):
            r = aquecer_ate(("laranja", "amarelo"))
        relogio.t += 0.8
        x = (i + 0.5) / 8
        if teclado:
            forca = min(1.0, folga[i] / 0.12 + 0.15)
            r = mandar({"tipo": "batida_carregada", "t0": agora() - forca * CARGA_PLENA, "t": agora(), "x": x})
        else:
            altura = 0.6 if folga[i] > 0.08 else 0.25
            descida = 0.1 if folga[i] > 0.08 else 0.35
            r = mandar(balanco(x, altura, agora(), descida=descida))
    relogio.t += 1.0
    if RECEITAS[receita]["requer_tempera"]:
        aquecer_ate(("vermelho claro", "laranja"))
        mandar({"tipo": "temperar", "t": agora(), "meio": "oleo"})
        relogio.t += 12.0
        mandar({"tipo": "revenir", "t0": agora() - 11.5, "t": agora()})
    else:
        mandar({"tipo": "normalizar", "t": agora()})
    t0 = agora() + 0.3
    if teclado:
        relogio.t += 0.3 + 30 * 0.25
        mandar({"tipo": "lixa_tecla", "toques": [[t0 + i * 0.25, -1 if i % 2 else 1] for i in range(31)]})
    else:
        pts = [[0.5 + 0.48 * math.sin(2 * math.pi * 1.5 * (i / 30)), 0.0, t0 + i / 30] for i in range(560)]
        relogio.t += 0.3 + 559 / 30
        mandar({"tipo": "lixa", "pontos": pts})
    relogio.t += 0.2
    return servico.concluir_forja(f, token)


class TestForjaNoServico(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.relogio = _Relogio()
        cls.s = Servico(semente=3, dias=3, relogio=cls.relogio, n_jogadores=12)

    def novo(self):
        return self.s.novo_visitante("ferreiro")["token"]

    def test_ferradura_bem_feita_no_mouse_e_no_teclado(self):
        for teclado in (False, True):
            r = _ferreiro(self.s, self.relogio, self.novo(), teclado=teclado)
            self.assertFalse(r["item"]["trincou"])
            self.assertGreaterEqual(r["item"]["nota"], 55, (teclado, r))
            self.assertEqual(r["jogador"]["obras"][-1]["receita"], "ferradura")
            self.assertEqual(r["dispositivo"], "teclado" if teclado else "mouse")

    def test_faca_temperada_e_revenida(self):
        r = _ferreiro(self.s, self.relogio, self.novo(), receita="faca", material="aco")
        self.assertFalse(r["item"]["trincou"])
        self.assertGreaterEqual(r["item"]["nota"], 45, r)

    def test_a_peca_esfria_na_bigorna_e_esquenta_no_fogo(self):
        tk = self.novo()
        self.s.visitantes[tk].inventario += [("aco", "normal")]
        ini = self.s.iniciar_forja(tk, "ferradura", "aco")
        f = ini["forja"]
        self.s.entradas_da_forja(f, tk, [{"tipo": "peca", "t": 0.0, "onde": "fogo"}])
        self.relogio.t += 60
        quente = self.s.entradas_da_forja(f, tk, [])
        self.s.entradas_da_forja(f, tk, [{"tipo": "peca", "t": 60.0, "onde": "bigorna"}])
        self.relogio.t += 60
        fria = self.s.entradas_da_forja(f, tk, [])
        self.assertGreater(quente["incandescencia"], fria["incandescencia"])

    def test_martelar_no_fogo_ou_depois_da_tempera_e_recusado_sem_deixar_rastro(self):
        tk = self.novo()
        self.s.visitantes[tk].inventario += [("aco", "normal")]
        f = self.s.iniciar_forja(tk, "ferradura", "aco")["forja"]
        self.s.entradas_da_forja(f, tk, [{"tipo": "peca", "t": 0.0, "onde": "fogo"}])
        self.relogio.t += 1.0
        with self.assertRaises(ErroDoServico) as c:
            self.s.entradas_da_forja(f, tk, [balanco(0.5, 0.5, 1.0)])
        self.assertEqual(c.exception.status, 422)
        self.assertEqual(len(self.s.forjas[f].entradas), 1)

    def test_acao_do_futuro_e_recusada(self):
        tk = self.novo()
        self.s.visitantes[tk].inventario += [("aco", "normal")]
        f = self.s.iniciar_forja(tk, "ferradura", "aco")["forja"]
        with self.assertRaises(ErroDoServico):
            self.s.entradas_da_forja(f, tk, [{"tipo": "peca", "t": 30.0, "onde": "fogo"}])

    def test_nao_ha_xp_drop_nem_efeito_no_mundo(self):
        tk = self.novo()
        antes = self.s.perfil(tk)
        dia = self.s.ciclo.dia
        r = _ferreiro(self.s, self.relogio, tk)
        self.assertEqual((r["jogador"]["xp"], r["jogador"]["inventario"]), (antes["xp"], antes["inventario"]))
        self.assertEqual(self.s.ciclo.dia, dia)


class TestReproducao(unittest.TestCase):
    def test_mesmas_entradas_dao_a_mesma_peca(self):
        ev = traduzir([{"tipo": "peca", "t": 0.0, "onde": "fogo"}, {"tipo": "peca", "t": 50.0, "onde": "bigorna"},
                       balanco(0.5, 0.5, 51.0), balanco(0.3, 0.5, 52.0), {"tipo": "normalizar", "t": 53.0}])
        a, _, _ = reproduzir(RECEITAS["ferradura"], "aco", ev, 60.0)
        b, _, _ = reproduzir(RECEITAS["ferradura"], "aco", ev, 60.0)
        self.assertEqual(a.espessura, b.espessura)
        self.assertEqual(a.finalizar().score, b.finalizar().score)

    def test_lixar_a_peca_quente_e_um_erro(self):
        ev = traduzir([{"tipo": "lixa", "pontos": [[0.1, 0.0, 1.0], [0.9, 0.0, 1.5], [0.1, 0.0, 2.0]]}])
        with self.assertRaises(ErroDeForja):
            reproduzir(RECEITAS["ferradura"], "aco", ev, 3.0)


if __name__ == "__main__":
    unittest.main()
