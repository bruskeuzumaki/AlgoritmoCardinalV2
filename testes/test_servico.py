import json
import threading
import unittest
import urllib.error
import urllib.request

from cardinal.bestiario import BESTIARIO
from cardinal.protocolo import ponto_fraco
from cardinal.servico import ErroDoServico, Servico, criar_servidor

class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def novo(preset="aprendiz"):
    r = Relogio()
    s = Servico(semente=5, dias=30, relogio=r)
    v = s.novo_visitante(preset)
    return s, r, v


def jogar_ate_o_fim(s, r, token, luta, semente, bom=True, passo=0.25):
    """Um jogador de verdade, pela API: lê os avisos do retrato e esquiva; golpeia o ponto fraco."""
    ja = set()
    ultimo_golpe = -9.0
    snap = None
    while r.t < 90:
        r.t = round(r.t + passo, 3)
        novas = []
        if snap:
            for a in snap["ataques"]:
                chave = a["t_impacto"]
                if bom and chave not in ja and r.t >= a["t_impacto"] - a["aviso"] + 0.3 and r.t < a["t_impacto"] - 0.06:
                    ja.add(chave)
                    lado = -1 if a["lado"] != -1 else 1
                    novas.append({"tipo": "defesa", "t": r.t, "acao": "esquivar", "lado": lado})
        if not novas and r.t - ultimo_golpe >= 0.55:
            ultimo_golpe = r.t
            fx = ponto_fraco(r.t - 0.05, semente)
            novas.append({"tipo": "traco", "pontos": [[fx, -0.5, r.t - 0.1], [fx, 0.2, r.t]]})
        snap = s.entradas(luta, token, novas)
        if snap["encerrada"]:
            return snap
    raise AssertionError("a luta não terminou")


class TestLutaPelaApi(unittest.TestCase):
    def test_um_jogador_competente_vence_um_monstro_facil_e_o_mundo_sente(self):
        s, r, v = novo("guerreiro")
        antes = s.ciclo.aberto.disponivel("coelho_chifrudo") + s.ciclo.aberto.disponivel("lobo_cinzento") + s.ciclo.aberto.disponivel("javali_de_ferro")
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        snap = jogar_ate_o_fim(s, r, v["token"], ini["luta"], ini["semente"])
        self.assertTrue(snap["venceu"])
        fim = s.concluir(ini["luta"], v["token"])
        self.assertTrue(fim["venceu"])
        self.assertGreater(fim["xp"], 0)
        depois = s.ciclo.aberto.disponivel("coelho_chifrudo") + s.ciclo.aberto.disponivel("lobo_cinzento") + s.ciclo.aberto.disponivel("javali_de_ferro")
        self.assertEqual(antes - 1, depois)
        self.assertEqual(fim["jogador"]["vitorias"], 1)

    def test_quem_so_fica_parado_perde(self):
        s, r, v = novo("aprendiz")
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        for _ in range(400):
            r.t += 0.25
            snap = s.entradas(ini["luta"], v["token"], [])
            if snap["encerrada"]:
                break
        self.assertTrue(snap["encerrada"])
        self.assertFalse(snap["venceu"])
        fim = s.concluir(ini["luta"], v["token"])
        self.assertEqual((fim["venceu"], fim["xp"], fim["drops"]), (False, 0.0, []))

    def test_o_retrato_mostra_o_perigo_e_o_estado_certo(self):
        s, r, v = novo()
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        r.t = 3.5      # o aprendiz tem ajuda: o primeiro ataque só cai depois de 2,8 s
        snap = s.entradas(ini["luta"], v["token"], [])
        self.assertLess(snap["jogador"]["hp"], 100.0)           # o primeiro ataque já caiu e ninguém defendeu
        self.assertEqual(snap["monstro"]["vida"], 1.0)

    def test_golpe_causa_dano_e_gasta_folego(self):
        s, r, v = novo("guerreiro")
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        r.t = 0.5
        fx = ponto_fraco(0.45, ini["semente"])
        snap = s.entradas(ini["luta"], v["token"], [{"tipo": "traco", "pontos": [[fx, -0.5, 0.4], [fx, 0.2, 0.5]]}])
        self.assertLess(snap["monstro"]["vida"], 1.0)
        self.assertGreater(snap["dano_do_lote"], 0)
        self.assertLess(snap["jogador"]["folego"], 100.0)
        self.assertEqual(snap["traduzidas"][0]["acao"], "golpear")

    def test_habilidade_gasta_calor_e_entra_em_recarga(self):
        s, r, v = novo("ferreiro")
        ini = s.iniciar_luta(v["token"], "campo_aberto")
        from cardinal.combate_gestos import GESTOS
        r.t = 1.2
        pts = [[x * 0.8, y * 0.8, 0.2 + 0.05 * i] for i, (x, y) in enumerate(GESTOS["golpe_de_brasa"])]
        snap = s.entradas(ini["luta"], v["token"], [{"tipo": "traco", "habilidade": "brasa_na_lamina", "pontos": pts}])
        self.assertLess(snap["jogador"]["calor"], 80.0)
        self.assertIn("brasa_na_lamina", snap["jogador"]["recarga"])


class TestTrapaca(unittest.TestCase):
    def setUp(self):
        self.s, self.r, self.v = novo("guerreiro")
        self.ini = self.s.iniciar_luta(self.v["token"], "campo_aberto")
        self.tk, self.lu = self.v["token"], self.ini["luta"]

    def _recusa(self, entradas, esperado=422):
        with self.assertRaises(ErroDoServico) as c:
            self.s.entradas(self.lu, self.tk, entradas)
        self.assertEqual(int(c.exception.status), esperado)

    def test_acao_do_futuro(self):
        self.r.t = 1.0
        self._recusa([{"tipo": "toque", "t": 30.0, "x": 0, "y": 0}])

    def test_acao_datada_do_passado_depois_de_ver_o_resultado(self):
        self.r.t = 5.0
        self._recusa([{"tipo": "toque", "t": 1.0, "x": 0, "y": 0}])

    def test_lote_recusado_nao_deixa_rastro(self):
        self.r.t = 1.0
        self._recusa([{"tipo": "toque", "t": 1.0, "x": 0, "y": 0}, {"tipo": "toque", "t": 99, "x": 0, "y": 0}])
        snap = self.s.entradas(self.lu, self.tk, [])
        self.assertEqual(snap["traduzidas"], [])
        self.assertEqual(len(self.s.lutas[self.lu].entradas), 0)

    def test_outro_jogador_nao_mexe_na_minha_luta(self):
        outro = self.s.novo_visitante("aprendiz")["token"]
        with self.assertRaises(ErroDoServico):
            self.s.entradas(self.lu, outro, [])
        with self.assertRaises(ErroDoServico):
            self.s.concluir(self.lu, outro)

    def test_nao_conclui_luta_em_andamento_nem_duas_vezes(self):
        self.r.t = 1.0
        with self.assertRaises(ErroDoServico) as c:
            self.s.concluir(self.lu, self.tk)
        self.assertEqual(int(c.exception.status), 409)

    def test_cliente_nao_impoe_resultado(self):
        self.r.t = 1.0
        self.s.entradas(self.lu, self.tk, [{"tipo": "toque", "t": 0.9, "x": 0, "y": 0, "venceu": True, "dano": 1e9}])
        self.assertFalse(self.s.entradas(self.lu, self.tk, [])["venceu"])

    def test_token_invalido(self):
        with self.assertRaises(ErroDoServico):
            self.s.iniciar_luta("xxx", "campo_aberto")


class TestMundo(unittest.TestCase):
    def test_mundo_publico_nao_vaza_nada_de_jogador(self):
        s, _, _ = novo()
        m = s.mundo_publico()
        self.assertEqual([z["id"] for z in m["zonas"]], ["campo_aberto", "dungeon", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja"])
        texto = json.dumps(m).lower()
        for proibido in ("sorte", "saldo", "habilidade", "j0", "jogador"):
            self.assertNotIn(proibido, texto)

    def test_o_mundo_avanca_e_publica_eventos_publicos(self):
        s, _, _ = novo()
        d = s.ciclo.dia
        for _ in range(40):
            s.avancar_dia()
        self.assertEqual(s.ciclo.dia, d + 40)
        self.assertTrue(all(e["tipo"] in ("rumor", "estouro", "mare", "mutacao", "feito") for e in s.eventos))


class TestHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s = Servico(semente=5, dias=20)
        cls.srv = criar_servidor(cls.s, "127.0.0.1", 0)
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.s.parar()
        cls.srv.shutdown()
        cls.srv.server_close()

    def chamar(self, rota, corpo=None):
        req = urllib.request.Request(self.url + rota, data=None if corpo is None else json.dumps(corpo).encode(),
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_fluxo_completo(self):
        st, mundo = self.chamar("/api/mundo")
        self.assertEqual(st, 200)
        self.assertEqual(len(mundo["zonas"]), 5)
        st, j = self.chamar("/api/jogador", {"preset": "guerreiro"})
        self.assertEqual(st, 200)
        st, ini = self.chamar("/api/luta/iniciar", {"token": j["token"], "zona": "campo_aberto"})
        self.assertEqual(st, 200)
        st, snap = self.chamar("/api/luta/entradas", {"token": j["token"], "luta": ini["luta"], "entradas": []})
        self.assertEqual(st, 200)
        self.assertIn("jogador", snap)
        st, e = self.chamar("/api/luta/entradas", {"token": j["token"], "luta": ini["luta"],
                                                   "entradas": [{"tipo": "toque", "t": 500, "x": 0, "y": 0}]})
        self.assertEqual(st, 422)

    def test_erros_sao_json(self):
        self.assertEqual(self.chamar("/api/jogador", {"preset": "rei"})[0], 400)
        self.assertEqual(self.chamar("/api/luta/iniciar", {"token": "x", "zona": "campo_aberto"})[0], 401)
        self.assertEqual(self.chamar("/api/nada")[0], 404)

    def test_o_cliente_e_servido_e_nao_escapa_da_pasta(self):
        for rota, esperado in (("/", 200), ("/..%2f..%2fREADME.md", 404), ("/cliente/../servidor.py", 404)):
            try:
                with urllib.request.urlopen(self.url + rota, timeout=10) as r:
                    st = r.status
            except urllib.error.HTTPError as e:
                st = e.code
            self.assertEqual(st, esperado, rota)


if __name__ == "__main__":
    unittest.main()
