"""O Cavaleiro da Dívida, a fuga dos bichos vencidos, a espada embainhada e a palavra entre jogadores."""

import json
import math
import re
import unittest

from cardinal import divida as dv
from cardinal import historia as h
from cardinal import zona_viva as zv
from cardinal.bestiario import BESTIARIO
from cardinal.servico import ErroDoServico, Servico
from testes.test_combate_classico import cb_de
from testes.test_zona_viva import _Relogio

LOBO = next(m for m in BESTIARIO if m.id == "lobo_cinzento")


def zona(**k):
    v = zv.ZonaViva("campo_aberto", 5, lambda: (LOBO, 1.0, True), lambda c, pids: {p: {"xp": 1.0, "drops": []} for p in pids})
    v.criaturas = v.criaturas[:1]
    return v


class TestTextos(unittest.TestCase):
    def test_sem_numeros_nem_segredos(self):
        textos = [v for k, v in vars(h).items() if k.startswith(("CAVALEIRO", "PALAVRA", "NOTICIA", "ESPADA", "LEMBRANCA", "TEXTO_DA")) and isinstance(v, str)]
        self.assertGreater(len(textos), 15)
        for t in textos:
            self.assertIsNone(re.search(r"\d", t), t)
            for p in ("sorte", "juramentado", "trinco", "velkar", "faísca", "velandro"):
                self.assertNotIn(p, t.lower(), t)


class TestFuga(unittest.TestCase):
    def preparar(self):
        v = zona()
        c = v.criaturas[0]
        j = v.entrar("a", cb_de("guerreiro"))
        j.pos = j.desejado = (c.pos[0] + 2, c.pos[1])
        c.foge = True
        poupou = []
        v.ao_poupar = poupou.append
        v._ferir(j, c, c.vida_total * 0.8, "teste")
        return v, c, j, poupou

    def test_quem_deixa_ir_poupou(self):
        v, c, j, poupou = self.preparar()
        self.assertEqual(c.estado, "fugindo")
        d = math.dist(c.pos, j.pos)
        v.avancar(v.t + 3)
        self.assertGreater(math.dist(c.pos, j.pos), d + 5)
        self.assertTrue(c.viva)                         # nem o golpe automático a persegue
        v.avancar(v.t + 4)
        self.assertEqual(poupou, ["a"])
        self.assertEqual(c.estado in ("voltando", "ociosa"), True)

    def test_quem_persegue_nao_poupou(self):
        v, c, j, poupou = self.preparar()
        v._ferir(j, c, 0.5, "teste")
        v.avancar(v.t + 8)
        self.assertEqual(poupou, [])


class TestEmbainhar(unittest.TestCase):
    def test_guarda_e_saca_ao_usar_habilidade(self):
        v = zona()
        j = v.entrar("a", cb_de("guerreiro"))
        c = v.criaturas[0]
        v.aplicar("a", {"tipo": "arma", "guardada": True})
        self.assertTrue(v.retrato("a")["jogador"]["embainhada"])
        j.pos = j.desejado = (c.pos[0] + 2, c.pos[1])
        v.aplicar("a", {"tipo": "habilidade", "id": "golpe_firme", "alvo": c.id})
        self.assertFalse(j.embainhada)

    def test_entrada_malformada(self):
        with self.assertRaises(zv.ErroDaZona):
            zv.traduzir([{"t": 0, "tipo": "arma", "guardada": 1}], cb_de("guerreiro"))


class Jogo:
    """Um mundo com jogadores de verdade, no relógio da mão."""

    def __init__(self, ano=20, banco=None):
        self.r = _Relogio()
        self.s = Servico(semente=3, dias=5, relogio=self.r, n_jogadores=8, ano_da_divida=ano, banco=banco)
        self.desde = {}

    def novo(self, preset="guerreiro"):
        t = self.s.novo_visitante(preset)["token"]
        z = self.s.entrar_na_zona(t, "campo_aberto")
        self.desde[t] = 0
        return t, z["zona_viva"], self.s.visitantes[t]

    def j(self, v):
        return self.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[v.pid]

    def por(self, v, p):
        self.j(v).pos = self.j(v).desejado = p

    def passo(self, t, zid, dt=0.1, *entradas):
        self.r.t += dt
        ses = self.s.zonas_vivas[zid]
        agora = self.r.t - ses["inicio"]
        r = self.s.entradas_da_zona(zid, t, [{**e, "t": agora} for e in entradas], self.desde[t])
        for e in r["eventos"]:
            self.desde[t] = max(self.desde[t], e["n"])
        self.ultimos = [e for e in r["eventos"] if e["tipo"] in ("cavaleiro", "falhou", "palavra")]
        return r

    def ate_a_oferta(self, t, zid, v):
        dv.anotar(v.divida, "levantou")
        dv.anotar(v.divida, "acompanhou")
        self.por(v, dv.DIANTE)
        self.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        for _ in range(int(dv.ESPERA_NA_CAPELA / .5) + 2):
            r = self.passo(t, zid, .5)
        return r

    def ate_o_dia(self, t, zid, v, segura=2.5):
        self.ate_a_oferta(t, zid, v)
        self.passo(t, zid, .1, {"tipo": "usar", "id": "erguer"})
        n = int(segura / .5)
        for _ in range(n):
            self.passo(t, zid, .5)
        self.passo(t, zid, .01, {"tipo": "usar", "id": "golpear"})
        for _ in range(20):
            self.s.avancar_dia()
        return self.passo(t, zid)


class TestEncontro(unittest.TestCase):
    def test_so_aparece_para_quem_fez_por_merecer(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.por(v, dv.DIANTE)

        def esperar(segundos):
            for _ in range(int(segundos / .5)):
                r = g.passo(t, zid, .5)
            return r

        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        self.assertIsNone(esperar(dv.ESPERA_NA_CAPELA + 2)["cavaleiro"]["pos"])
        for falta in ("levantou", "acompanhou"):
            v.divida.update(levantou=falta != "levantou", acompanhou=falta != "acompanhou")
            self.assertIsNone(esperar(dv.ESPERA_NA_CAPELA + 2)["cavaleiro"]["pos"])
        v.divida.update(levantou=True, acompanhou=True)
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": False})
        self.assertIsNone(esperar(dv.ESPERA_NA_CAPELA + 2)["cavaleiro"]["pos"])
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        self.assertIsNone(esperar(dv.ESPERA_NA_CAPELA - 3)["cavaleiro"]["pos"])           # parar um instante não basta
        r = esperar(5)
        self.assertEqual((r["cavaleiro"]["postura"], r["cavaleiro"]["pode"]), ("ajoelhado", "golpear"))

    def test_levantar_alguem_e_trazer_a_carroca_inteira_contam(self):
        g = Jogo()
        t, zid, v = g.novo()
        self.assertEqual((v.divida["levantou"], v.divida["acompanhou"]), (False, False))
        g.s.zonas_compartilhadas["campo_aberto"]["viva"].ao_levantar(v.pid)
        self.assertEqual((v.divida["levantou"], v.divida["acompanhou"]), (True, False))
        car = g.s.zonas_compartilhadas["campo_aberto"]["caravana"]
        with g.s.trava:
            car.ao_chegar("pouso", 1.0, [v.pid])                  # a ida não conta: só quem a traz de volta à vila
            self.assertFalse(v.divida["acompanhou"])
            car.ao_chegar("vila", 1.0, [v.pid])
        self.assertTrue(v.divida["acompanhou"])

    def test_a_conta_do_banco_esquece_as_condutas_antigas(self):
        d = dv.lida({"fase": "devida", "poupou": True, "cumpriu": True, "levantou": True, "vence": 99})
        self.assertEqual((d["fase"], d["vence"], d["levantou"]), ("devida", 99, True))
        self.assertNotIn("poupou", d)
        self.assertNotIn("cumpriu", d)

    def test_rondar_pela_capela_devagar_nao_conta_como_esperar(self):
        g = Jogo()
        t, zid, v = g.novo()
        v.divida.update(levantou=True, acompanhou=True)
        g.por(v, dv.DIANTE)
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        for i in range(120):
            g.por(v, (dv.DIANTE[0] + i * 0.1 % 2.0, dv.DIANTE[1]))      # 1 m/s, em passos de 0,1 s
            r = g.passo(t, zid, .1)
        self.assertIsNone(r["cavaleiro"]["pos"])

    def test_cair_ou_lutar_zera_a_espera(self):
        g = Jogo()
        t, zid, v = g.novo()
        v.divida.update(levantou=True, acompanhou=True)
        g.por(v, dv.DIANTE)
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        for _ in range(int((dv.ESPERA_NA_CAPELA - 2) / .5)):
            g.passo(t, zid, .5)
        g.j(v).caido_ate = g.r.t + 1.0 if hasattr(g.j(v), "caido_ate") else 0
        g.passo(t, zid, .5)
        self.assertIsNone(g.passo(t, zid, .5)["cavaleiro"]["pos"])

    def test_quem_anda_na_capela_nao_o_encontra(self):
        g = Jogo()
        t, zid, v = g.novo()
        v.divida.update(levantou=True, acompanhou=True)
        g.por(v, dv.DIANTE)
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        for i in range(30):
            g.por(v, (dv.DIANTE[0] + (i % 2) * 0.8, dv.DIANTE[1]))
            r = g.passo(t, zid, .5)
        self.assertIsNone(r["cavaleiro"]["pos"])

    def test_os_outros_nao_o_veem(self):
        g = Jogo()
        a, za, va = g.novo()
        b, zb, vb = g.novo()
        g.ate_a_oferta(a, za, va)
        g.por(vb, dv.DIANTE)
        r = g.passo(b, zb)
        self.assertIsNone(r["cavaleiro"]["pos"])
        self.assertEqual(g.ultimos, [])

    def test_recusar_nao_custa_nada(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.ate_a_oferta(t, zid, v)
        g.por(v, (-5.0, -20.0))
        g.passo(t, zid)
        self.assertEqual(g.ultimos[0]["momento"], "recusa")
        g.por(v, dv.DIANTE)
        g.j(v).embainhada = True
        self.assertIsNone(g.passo(t, zid)["cavaleiro"]["pos"])
        for _ in range(dv.DESCANSO):
            g.s.avancar_dia()
        for _ in range(int(dv.ESPERA_NA_CAPELA / .5) + 2):
            r = g.passo(t, zid, .5)
        self.assertIsNotNone(r["cavaleiro"]["pos"])

    def test_a_forca_e_medida_no_servidor(self):
        for segura, forca in ((0.5, 0.2), (2.5, 1.0), (6.0, 1.0)):
            g = Jogo()
            t, zid, v = g.novo()
            g.ate_o_dia(t, zid, v, segura)
            self.assertAlmostEqual(v.divida["forca"], forca, delta=0.06)
            self.assertEqual(v.divida["fase"], "cobranca")

    def test_ele_aparece_ao_longe_e_cada_vez_mais_perto(self):
        g = Jogo(ano=100)
        t, zid, v = g.novo()
        g.ate_a_oferta(t, zid, v)
        g.passo(t, zid, .1, {"tipo": "usar", "id": "erguer"})
        g.passo(t, zid, 1.0, {"tipo": "usar", "id": "golpear"})
        g.por(v, (0.0, 0.0))

        def visita():
            for _ in range(600):
                g.j(v).hp = 100
                r = g.passo(t, zid, .5)
                c = r["cavaleiro"]
                if c["pos"] and g.s.zonas_compartilhadas["campo_aberto"]["viva"].t > g.s.zonas_vivas[zid]["encontro"].some_em:
                    return math.dist(c["pos"], r["jogador"]["pos"])
            self.fail("ele não apareceu")
        longe = visita()
        for _ in range(80):
            g.s.avancar_dia()
        g.s.zonas_vivas[zid]["encontro"].visita = None
        self.assertLess(visita(), longe - 15)

    def test_ajoelhar_muda_o_mundo_uma_vez_so(self):
        g = Jogo()
        espadas = []
        for i in range(2):
            t, zid, v = g.novo()
            r = g.ate_o_dia(t, zid, v)
            self.assertEqual(r["cavaleiro"]["pode"], "desafiar")
            g.passo(t, zid, .1, {"tipo": "usar", "id": "ajoelhar"})
            self.assertIn("espada", g.ultimos[-1]["motivo"])
            g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
            g.passo(t, zid, .1, {"tipo": "usar", "id": "ajoelhar"})
            for _ in range(52):
                g.passo(t, zid)
            self.assertEqual(v.divida["fase"], "")
            self.assertGreaterEqual(g.j(v).hp, 1.0)
            self.assertFalse(g.j(v).caido(g.s.zonas_compartilhadas["campo_aberto"]["viva"].t))
            self.assertEqual(v.conquistas, {"divida_em_paz": 1})
            espadas.append(v.obras[-1]["nome"])
        self.assertEqual(espadas, [h.ESPADA_DO_CAVALEIRO, h.LEMBRANCA_DO_CAVALEIRO])
        self.assertEqual([e["tipo"] for e in g.s.eventos].count("juramento"), 1)
        self.assertEqual(list(g.s.ciclo.mundo.juramentos_desfeitos), ["divida"])
        self.assertTrue(g.s.perfil(t)["armas"][0]["vista"])
        self.assertEqual([g.s.perfil(x)["armas"][0]["unica"] for x in g.desde], [True, False])
        self.assertEqual(g.s.perfil(t)["armas"][0]["icone"], "devolvida")

    def test_levantar_antes_da_hora_vira_duelo_que_so_ele_ve(self):
        g = Jogo()
        t, zid, v = g.novo()
        b, zb, vb = g.novo()
        g.ate_o_dia(t, zid, v)
        g.passo(t, zid, .1, {"tipo": "arma", "guardada": True})
        g.passo(t, zid, .1, {"tipo": "usar", "id": "ajoelhar"})
        g.por(v, (-18.0, -26.0))
        g.passo(t, zid)
        r = g.passo(t, zid)
        self.assertIn(dv.ID, [c["id"] for c in r["criaturas"]])
        g.desde[b] = 0
        g.por(vb, (-19.0, -25.5))
        rb = g.passo(b, zb, .1, {"tipo": "habilidade", "id": "golpe_firme", "alvo": dv.ID})
        self.assertNotIn(dv.ID, [c["id"] for c in rb["criaturas"]])
        self.assertFalse([e for e in rb["eventos"] if e.get("criatura") == dv.ID])
        self.assertEqual(g.ultimos[-1]["motivo"], "nenhum alvo")

    def test_quem_nao_vem_e_procurado(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.ate_o_dia(t, zid, v)
        g.por(v, (0.0, -6.0))
        for _ in range(310):
            g.j(v).hp = 100
            g.passo(t, zid, 1.0)
            if v.divida["fase"] == "duelo":
                break
        self.assertEqual(v.divida["fase"], "duelo")
        c = g.s.zonas_compartilhadas["campo_aberto"]["viva"].criatura(dv.ID)
        self.assertLess(math.dist(c.pos, (0, -6)), 8)

    def test_cair_no_duelo_tambem_salda(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.ate_o_dia(t, zid, v)
        g.passo(t, zid, .1, {"tipo": "usar", "id": "desafiar"})
        for _ in range(900):
            g.passo(t, zid)
            if v.divida["fase"] == "":
                break
        self.assertEqual((v.divida["fase"], v.divida["vezes"], v.conquistas), ("", 1, {}))
        self.assertIsNone(g.s.zonas_compartilhadas["campo_aberto"]["viva"].criatura(dv.ID))

    def test_a_conta_sobrevive_ao_salvamento(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.ate_a_oferta(t, zid, v)
        g.passo(t, zid, .1, {"tipo": "usar", "id": "erguer"})
        g.passo(t, zid, 2.0, {"tipo": "usar", "id": "golpear"})
        r = json.loads(json.dumps(g.s._registro(v, g.s.mundo_id)))
        self.assertEqual(g.s._do_registro(t, r).divida, v.divida)
        r["mundo_id"] = "outro"
        r["divida"]["vence"] = 9999
        self.assertLessEqual(g.s._do_registro(t, r).divida["vence"], g.s.ciclo.dia + 20)

    def test_a_marca_protege_da_surpresa(self):
        v = zona()
        c = v.criaturas[0]
        j = v.entrar("a", cb_de("guerreiro"))
        v.avisados.add("a")
        j.pos = j.desejado = (c.pos[0] + 2, c.pos[1])
        v.avancar(1.6)
        self.assertEqual([e["tipo"] for e in v.eventos if e["tipo"] in ("hesitou", "ferido")][:1], ["hesitou"])


class TestPalavra(unittest.TestCase):
    def grupo(self):
        g = Jogo()
        a, za, va = g.novo()
        b, zb, vb = g.novo()
        g.s.convidar(a, vb.apelido)
        g.s.aceitar_convite(b, g.s.grupo(b)["convites"][0]["grupo"])
        return g, (a, za, va), (b, zb, vb)

    def test_antes_do_juramento_desfeito_nao_vale(self):
        g, (a, _, va), (b, _, vb) = self.grupo()
        self.assertFalse(g.s.grupo(a)["grupo"]["palavras"])
        with self.assertRaises(ErroDoServico):
            g.s.dar_palavra(a, vb.pid)

    def test_os_dois_precisam_querer_e_levantar_fica_mais_rapido(self):
        g, (a, za, va), (b, zb, vb) = self.grupo()
        g.s.ciclo.mundo.juramentos_desfeitos["divida"] = 1
        g.s.dar_palavra(a, vb.pid)
        self.assertEqual([m["palavra"] for m in g.s.grupo(b)["grupo"]["membros"]], ["recebida", ""])
        self.assertEqual(va.palavra, "")
        g.s.dar_palavra(b, va.pid)
        self.assertEqual((va.palavra, vb.palavra), (vb.pid, va.pid))
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.assertEqual(viva._tempo_de_reanimar(va.pid, vb.pid), zv.TEMPO_DE_REANIMAR / 2)
        g.s.sair_do_grupo(b)
        self.assertEqual((va.palavra, vb.palavra, va.sem_palavra_ate, vb.sem_palavra_ate), ("", "", 0, 0))

    def test_abandonar_quem_caiu_quebra(self):
        g, (a, za, va), (b, zb, vb) = self.grupo()
        g.s.ciclo.mundo.juramentos_desfeitos["divida"] = 1
        g.s.dar_palavra(a, vb.pid)
        g.s.dar_palavra(b, va.pid)
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        g.j(vb).caido_ate = viva.t + 30
        g.s.sair_da_zona(za, a)
        self.assertEqual((va.palavra, vb.palavra), ("", ""))
        self.assertGreater(va.sem_palavra_ate, g.s.ciclo.dia)
        self.assertEqual(vb.sem_palavra_ate, 0)
        g.s.entrar_na_zona(a, "campo_aberto")
        with self.assertRaises(ErroDoServico):
            g.s.dar_palavra(b, va.pid)


if __name__ == "__main__":
    unittest.main()
