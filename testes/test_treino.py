import math
import unittest

from cardinal.combate import Arma
from cardinal.combate_gestos import GESTOS, NORMAL, Combatente, Ritmo, agenda, reproduzir
from cardinal.habilidades import HABILIDADES
from cardinal.protocolo import ponto_fraco
from cardinal.servico import LICOES, ErroDoServico, Servico, ritmo_do_aprendiz


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def novo(preset="guerreiro"):
    r = Relogio()
    s = Servico(semente=5, dias=20, relogio=r)
    return s, r, s.novo_visitante(preset)


def jogar_licao(s, r, token, ini, qual, ate=120.0):
    """Um jogador atento, pela API, que faz o que a lição pede."""
    ja = set()
    ult = -9.0
    snap = None
    habil = False
    while r.t < ate:
        r.t = round(r.t + 0.2, 3)
        novas = []
        if snap:
            for a in snap["ataques"]:
                k = a["t_impacto"]
                if k in ja:
                    continue
                if qual in ("esquiva", "final") and r.t >= a["t_impacto"] - a["aviso"] + 0.3 and r.t < a["t_impacto"] - 0.06:
                    ja.add(k)
                    novas.append({"tipo": "defesa", "t": r.t, "acao": "esquivar", "lado": -1 if a["lado"] != -1 else 1})
                elif qual == "aparo" and r.t >= a["t_impacto"] - 0.2 and r.t < a["t_impacto"] - 0.03:
                    ja.add(k)
                    novas.append({"tipo": "defesa", "t": r.t, "acao": "aparar", "lado": a["lado"]})
        if not novas and qual == "habilidade" and not habil and r.t > 1.4:
            habil = True
            pts = [[x * 0.8, y * 0.8, r.t - 0.6 + 0.04 * i] for i, (x, y) in enumerate(GESTOS["corte_firme"])]
            novas.append({"tipo": "traco", "habilidade": "golpe_firme", "pontos": pts})
        elif not novas and qual in ("golpe", "final") and r.t - ult >= 0.55:
            ult = r.t
            fx = ponto_fraco(r.t - 0.05, ini["semente"])
            novas.append({"tipo": "traco", "pontos": [[fx, -0.5, r.t - 0.1], [fx, 0.2, r.t]]})
        snap = s.entradas(ini["luta"], token, novas)
        if snap["encerrada"]:
            return snap
    raise AssertionError("a lição não terminou")


class TestRitmo(unittest.TestCase):
    def test_o_ritmo_normal_e_o_jogo_de_sempre(self):
        a = agenda(0.5, 42, 1)
        self.assertEqual(a[0].t_impacto, 1.8)
        self.assertEqual(agenda(0.5, 42, 1, ritmo=NORMAL), a)

    def test_ritmo_lento_da_mais_tempo_e_mesmos_lados(self):
        lento = Ritmo(aviso_extra=1.5, atraso_inicial=1.2, espaco_extra=2.2)
        n, l = agenda(0.5, 42, 1), agenda(0.5, 42, 1, ritmo=lento)
        self.assertEqual(l[0].t_impacto, 3.0)
        self.assertAlmostEqual(l[0].aviso - n[0].aviso, 1.5)
        self.assertEqual([a.lado for a in n[:3]], [a.lado for a in l[:3]])
        self.assertEqual(agenda(0.5, 42, 1, ritmo=Ritmo(atacar=False)), [])

    def test_piso_de_hp_ninguem_cai_no_treino(self):
        cb = [Combatente("x", 1.0)]
        res = reproduzir(cb, 0.9, 7, [], patamar=2.0, ritmo=Ritmo(piso_hp=True))
        self.assertEqual(res.derrubados, [])
        self.assertGreaterEqual(res.hp[0], 1.0)
        res2 = reproduzir(cb, 0.9, 7, [], patamar=2.0)
        self.assertEqual(res2.derrubados, [0])

    def test_desfechos_dos_ataques(self):
        cb = [Combatente("x", 3.0)]
        a = agenda(0.2, 9, 1)
        log = [{"t": round(a[0].t_impacto - 0.5, 3), "quem": 0, "acao": "esquivar", "lado": -1 if a[0].lado != -1 else 1}]
        res = reproduzir(cb, 0.2, 9, log, ate=a[1].t_impacto + 0.01)
        self.assertEqual([d for _, d in res.desfechos], ["esquivou", "levou"])

    def test_aprendiz_encurta_a_ajuda_e_some(self):
        avisos = [ritmo_do_aprendiz(n).aviso_extra for n in range(7)]
        self.assertEqual(avisos[0], 0.5)
        self.assertTrue(all(a > b for a, b in zip(avisos[:5], avisos[1:6])))
        self.assertEqual(ritmo_do_aprendiz(5), NORMAL)
        self.assertEqual(ritmo_do_aprendiz(99), NORMAL)


class TestLicoes(unittest.TestCase):
    def test_cada_licao_termina_so_quando_o_servidor_viu_o_que_ela_pede(self):
        for lc in LICOES:
            s, r, v = novo("guerreiro")
            ini = s.iniciar_treino(v["token"], lc["id"])
            self.assertEqual(ini["licao"]["id"], lc["id"])
            snap = jogar_licao(s, r, v["token"], ini, lc["id"])
            self.assertTrue(snap["licao"]["cumprida"], lc["id"])
            fim = s.concluir(ini["luta"], v["token"])
            self.assertTrue(fim["cumprida"])
            self.assertIn(lc["id"], fim["jogador"]["licoes_feitas"])

    def test_quem_fica_parado_nao_cumpre(self):
        s, r, v = novo()
        ini = s.iniciar_treino(v["token"], "esquiva")
        for _ in range(20):
            r.t += 0.5
            snap = s.entradas(ini["luta"], v["token"], [])
        self.assertEqual(snap["licao"]["progresso"], 0)
        self.assertFalse(snap["encerrada"])
        with self.assertRaises(ErroDoServico) as c:
            s.concluir(ini["luta"], v["token"])
        self.assertEqual(int(c.exception.status), 409)

    def test_o_cliente_nao_declara_a_licao_cumprida(self):
        s, r, v = novo()
        ini = s.iniciar_treino(v["token"], "golpe")
        r.t = 1.0
        snap = s.entradas(ini["luta"], v["token"], [{"tipo": "toque", "t": 0.9, "x": 0, "y": 0, "cumprida": True}])
        self.assertEqual(snap["licao"]["progresso"], 0)

    def test_golpe_longe_do_ponto_nao_conta(self):
        s, r, v = novo()
        ini = s.iniciar_treino(v["token"], "golpe")
        r.t = 1.0
        fx = ponto_fraco(0.9, ini["semente"])
        longe = -0.95 if fx > 0 else 0.95
        snap = s.entradas(ini["luta"], v["token"], [{"tipo": "traco", "pontos": [[longe, -0.5, 0.85], [longe, 0.2, 0.95]]}])
        self.assertEqual(snap["licao"]["progresso"], 0)

    def test_treino_nao_toca_no_mundo_nem_da_recompensa(self):
        s, r, v = novo()
        antes = {m.id: s.ciclo.aberto.disponivel(m.id) for m in __import__("cardinal.bestiario", fromlist=["BESTIARIO"]).BESTIARIO}
        ini = s.iniciar_treino(v["token"], "final")
        snap = jogar_licao(s, r, v["token"], ini, "final")
        self.assertTrue(snap["venceu"])
        fim = s.concluir(ini["luta"], v["token"])
        self.assertNotIn("xp", fim)
        self.assertEqual(fim["jogador"]["xp"], 0.0)
        self.assertEqual(fim["jogador"]["inventario"], [])
        self.assertEqual((fim["jogador"]["vitorias"], fim["jogador"]["derrotas"]), (0, 0))
        self.assertEqual(antes, {k: s.ciclo.aberto.disponivel(k) for k in antes})

    def test_treino_nao_gasta_o_aprendiz(self):
        s, r, v = novo()
        ini = s.iniciar_treino(v["token"], "golpe")
        jogar_licao(s, r, v["token"], ini, "golpe")
        s.concluir(ini["luta"], v["token"])
        real = s.iniciar_luta(v["token"], "campo_aberto")
        self.assertEqual(real["ajuda_de_aprendiz"], 0.5)

    def test_primeira_luta_real_tem_aviso_mais_longo(self):
        s, r, v = novo()
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        r.t = 2.0
        snap = s.entradas(ini["luta"], v["token"], [])
        self.assertGreater(snap["ataques"][0]["aviso"], 1.2)

    def test_licao_desconhecida_e_token_ruim(self):
        s, r, v = novo()
        with self.assertRaises(ErroDoServico):
            s.iniciar_treino(v["token"], "voar")
        with self.assertRaises(ErroDoServico):
            s.iniciar_treino("x", "golpe")

    def test_regras_publicas_listam_as_licoes_em_ordem(self):
        self.assertEqual([l["id"] for l in LICOES], ["golpe", "esquiva", "aparo", "habilidade", "final"])
        for l in LICOES:
            self.assertEqual(set(l["texto"]), {"mouse", "teclado"})


if __name__ == "__main__":
    unittest.main()
