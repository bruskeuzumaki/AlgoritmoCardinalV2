"""A dupla da porta do Depósito: quem ela espera, o que responde, a arma que recebe e a espera por quem sumiu lá dentro."""
import json
import math
import re
import tempfile
import unittest

import companheiro
from cardinal import dupla, estrada, historia, jornada, masmorra, obras, previsao, vestigios
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import Jogo, _Relogio
from testes.test_obras import crua


class Porta(Jogo):
    """Uma pessoa diante da porta, e os dois no lugar deles."""

    def __init__(self, classe="mago", passo="dupla", banco=None):
        super().__init__(banco=banco)
        self.t, self.zid, self.v = self.novo("aprendiz")
        if classe:
            self.s._nascer_normal(self.v, classe, 1)
        jornada.comecar_em(self.v.jornada, passo)
        self.por(self.v, (40.0, 1.0))
        self.deles = {}
        for preset, (nome, onde) in dupla.QUEM.items():
            o = self.s.visitantes[self.s.novo_companheiro(preset, dupla.NIVEL)["token"]]
            self.s.entrar_na_zona(o.token, "campo_aberto")
            self.por(o, onde)
            self.deles[nome] = o

    def manter(self):
        for z in self.s.zonas_vivas.values():                    # ninguém some por falta de notícia
            z["contato"] = self.r.t

    def ouvir(self, segundos=12.0):
        ditos = []
        for _ in range(int(segundos / .5)):
            self.manter()
            r = self.s.entradas_da_zona(self.zid, self.t, [], self.desde[self.t])
            self.r.t += .5
            self.desde[self.t] = max([self.desde[self.t], *(e["n"] for e in r["eventos"])])
            ditos += [(e["canal"], e["apelido"], e["texto"]) for e in r["eventos"] if e["tipo"] == "fala"]
            self.r_ = r
        return ditos

    def entrar(self, onde):
        z = self.s.entrar_na_zona(self.t, onde)
        self.zid, self.desde[self.t] = z["zona_viva"], 0

    def juntar(self, nomes=dupla.NOMES):
        for n in nomes:
            self.s.convidar(self.t, n)
            self.s.aceitar_convite(self.deles[n].token, self.s.grupo_de_token[self.t])

    def dar_a_ela(self, **k):
        o = obras.completar({**crua(**k), "autor": self.v.pid}, "rara")
        self.v.obras.append(o)
        return o

    def dele(self, nome):
        return next(m for m in self.s.grupo(self.t)["grupo"]["membros"] if m["apelido"] == nome)


def dito(nome, quando):
    return historia.DUPLA[quando][nome]


class TestTextos(unittest.TestCase):
    def test_cada_conversa_tem_a_fala_dos_dois_e_cabe_no_balao(self):
        for quando, xs in historia.DUPLA.items():
            self.assertEqual(set(xs), set(dupla.NOMES), quando)
            for x in xs.values():
                self.assertLessEqual(len(x), 180, x)
                self.assertIsNone(re.search(r"[\d{}_]", x), x)
                for p in ("sorte", "juramentado", "trinco", "velkar", "faísca", "velandro", "aldric", "golem", "nível"):
                    self.assertNotIn(p, x.lower(), x)

    def test_o_lugar_deles_fica_ao_lado_da_porta(self):
        for _, onde in dupla.QUEM.values():
            self.assertLess(math.dist(onde, masmorra.DIANTE_DA_BOCA), dupla.PERTO)

    def test_nenhum_dos_dois_cura(self):
        g = Porta()
        for o in g.deles.values():
            self.assertFalse([h.id for h in o.combatente.habilidades if getattr(h, "cura", 0)])


class TestNascer(unittest.TestCase):
    def test_nasce_na_classe_comum_no_nivel_pedido_e_com_os_pontos_postos(self):
        g = Jogo()
        v = g.s.visitantes[g.s.novo_companheiro("guerreiro", 4)["token"]]
        self.assertEqual((v.estrada["degrau"], v.estrada["nivel"], v.preset, v.companheiro), ("normal", 4, "guerreiro", True))
        self.assertEqual(estrada.resumo(v.estrada, v.preset).get("pontos", 0), 0)

    def test_pedidos_tortos(self):
        g = Jogo()
        for preset, nivel in (("guerreiro", 0), ("guerreiro", 9), ("guerreiro", True), ("guerreiro", "3"), ("guerreiro", None), ("aprendiz", 3), ("nada", 3), ([], 3)):
            with self.assertRaises(ErroDoServico, msg=(preset, nivel)) as e:
                g.s.novo_companheiro(preset, nivel)
            self.assertEqual(e.exception.status, 400)

    def test_no_mundo_oficial_nao_existe(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            b.tornar_oficial()
            s = Servico(semente=3, dias=2, relogio=_Relogio(), n_jogadores=8, banco=b)
            with self.assertRaises(ErroDoServico) as e:
                s.novo_companheiro("guerreiro", 3)
            self.assertEqual((e.exception.status, len(s.visitantes)), (400, 0))
            b.fechar()

    def test_a_forca_e_fixa(self):
        g = Porta()
        o = g.deles["Mécia"]
        antes = json.dumps(o.estrada, sort_keys=True)
        g.s._viver(o, 5000.0)
        self.assertEqual(json.dumps(o.estrada, sort_keys=True), antes)

    def test_o_nome_deles_e_so_deles(self):
        g = Jogo()
        t, _, _ = g.novo("aprendiz")
        for n in ("Mécia", "  mécia ", "SOEIRO"):
            with self.assertRaises(ErroDoServico):
                g.s.mudar_apelido(t, n)

    def test_quem_pede_a_dupla_de_novo_recebe_a_mesma_com_a_arma(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Porta(banco=b)
            g.juntar()
            o = g.dar_a_ela(id=7)
            g.s.armar(g.t, g.deles["Mécia"].pid, 7)
            token = g.deles["Mécia"].token
            self.assertEqual(g.s.novo_companheiro("guerreiro", 3)["token"], token)
            g.s.salvar(com_mundo=True)
            s2 = Servico(semente=3, dias=5, relogio=_Relogio(), n_jogadores=8, banco=b)
            self.assertEqual(s2.novo_companheiro("guerreiro", 3)["token"], token)
            v2 = s2.visitantes[token]
            self.assertTrue(v2.companheiro)
            self.assertEqual(s2._na_mao(v2)["nome"], o["nome"])
            self.assertTrue(next(x for x in s2._visitante(g.t).obras if x["id"] == 7)["emprestada"])
            b.fechar()


    def test_com_o_nome_tomado_a_dupla_continua_sendo_a_mesma(self):
        g = Jogo()
        v = g.novo("aprendiz")[2]
        v.apelido = "Mécia"                                      # alguém que já se chamava assim
        a = g.s.novo_companheiro("guerreiro", 3)["token"]
        self.assertNotEqual(a, v.token)
        self.assertEqual(g.s.novo_companheiro("guerreiro", 3)["token"], a)
        self.assertEqual((g.s.visitantes[a].da_porta, len(g.s.visitantes)), ("guerreiro", 2))

    def test_com_a_chave_do_companheiro_ninguem_mexe_no_que_ele_carrega(self):
        g = Porta()
        t = g.deles["Mécia"].token
        for rota in ("/api/arma/empunhar", "/api/leilao/por", "/api/guilda/vender", "/api/grupo/armar", "/api/rota_que_ainda_vai_existir"):
            with self.assertRaises(ErroDoServico, msg=rota):
                g.s.conferir_quem(rota, t)
            g.s.conferir_quem(rota, g.t)
        g.s.conferir_quem("/api/zona/entradas", t)


class TestConversa(unittest.TestCase):
    def test_antes_da_classe_falam_recusam_e_pedem_que_volte(self):
        g = Porta(classe="", passo="porta")
        self.assertEqual(g.ouvir(3.0), [])                       # longe, ninguém fala
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual(g.ouvir(), [("perto", n, dito(n, "cedo")) for n in dupla.NOMES])
        for n in dupla.NOMES:
            with self.assertRaises(ErroDoServico) as e:
                g.s.convidar(g.t, n)
            self.assertIn(dito(n, "cedo_convite"), str(e.exception))
        self.assertNotIn(g.t, g.s.grupo_de_token)

    def test_so_quem_chegou_ouve_e_nao_repetem_a_toa(self):
        g = Porta()
        outra, zid2, v2 = g.novo("aprendiz")
        g.por(v2, (40.0, 1.0))
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual(len(g.ouvir()), 2)
        r = g.s.entradas_da_zona(zid2, outra, [], 0)
        self.assertEqual([e for e in r["eventos"] if e["tipo"] == "fala"], [])
        self.assertEqual(g.ouvir(), [])
        g.por(g.v, (40.0, 1.0)); g.ouvir(1.0)
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual(g.ouvir(5.0), [])                       # voltou logo: já conversaram
        g.por(g.v, (40.0, 1.0)); g.ouvir(dupla.DESCANSO)
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual(len(g.ouvir()), 2)

    def test_quem_escolhe_a_classe_ali_ouve_a_outra_conversa(self):
        g = Porta(classe="", passo="porta")
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        g.ouvir()
        g.s._nascer_normal(g.v, "cacador", 1)
        self.assertEqual([x[2] for x in g.ouvir()], [dito(n, "pronta") for n in dupla.NOMES])

    def test_quem_silenciou_nao_ouve(self):
        g = Porta()
        g.v.silenciados[g.deles["Mécia"].pid] = "Mécia"
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual([x[1] for x in g.ouvir()], ["Soeiro"])


class TestGrupo(unittest.TestCase):
    def test_o_passo_pede_os_dois_e_depois_a_tarefa_segue_a_dupla(self):
        g = Porta()
        g.ouvir(1.0)
        self.assertEqual((g.r_["jornada"]["qual"], g.r_["jornada"]["feitos"], g.r_["jornada"]["total_do_passo"]), ("dupla", 0, 2))
        g.juntar(("Mécia",))
        g.ouvir(1.0)
        self.assertEqual(g.r_["jornada"]["feitos"], 1)
        g.juntar(("Soeiro",))
        ditos = g.ouvir()
        self.assertEqual([x[2] for x in ditos], [dito(n, "pede_arma") for n in dupla.NOMES])
        self.assertEqual(ditos[0][0], "grupo")
        self.assertEqual(g.r_["jornada"]["fazer"], historia.DUPLA_FAZER["armar"])
        for i, n in enumerate(dupla.NOMES):
            g.dar_a_ela(id=i + 1)
            g.s.armar(g.t, g.deles[n].pid, i + 1)
        g.ouvir(1.0)
        self.assertEqual(g.r_["jornada"]["fazer"], historia.DUPLA_FAZER["descer"])
        for o in g.deles.values():
            g.s.sair_do_grupo(o.token)
        g.ouvir(1.0)
        self.assertEqual((g.r_["jornada"]["qual"], g.r_["jornada"]["fazer"]), ("fundo", historia.FAZER[-1]))

    def test_onde_nao_ha_dupla_ninguem_manda_chamar_ninguem(self):
        g = Porta(passo="porta")
        for o in g.deles.values():
            g.s._fechar_zona(next(k for k, z in g.s.zonas_vivas.items() if z["token"] == o.token))
        g.por(g.v, masmorra.DIANTE_DA_BOCA)
        g.ouvir(1.0)
        self.assertEqual((g.r_["jornada"]["qual"], g.r_["jornada"]["fazer"]), ("fundo", historia.FAZER[-1]))
        fim = [e for e in g.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos if e["tipo"] == "jornada"][-1]
        self.assertFalse(fim["fim"])
        g.s.entrar_na_zona(g.deles["Mécia"].token, "campo_aberto")      # um dia a dupla chega
        g.ouvir(1.0)
        self.assertEqual(g.r_["jornada"]["qual"], "dupla")

    def test_quem_manda_no_grupo_e_gente(self):
        g = Porta()
        g.juntar()
        outra = g.novo("aprendiz")[0]
        gid = g.s.grupo_de_token[g.t]
        g.s.convites.setdefault(outra, {})[gid] = {"de": g.t, "expira": g.r.t + 60}
        g.s.aceitar_convite(outra, gid)
        g.s.sair_do_grupo(g.t)
        self.assertEqual(g.s.grupos[gid]["lider"], outra)

    def test_quem_ja_tinha_acabado_o_capitulo_ganha_o_passo_novo(self):
        g = Porta()
        g.v.jornada.update(passo=23, fatos=["fim"])
        g.ouvir(1.0)
        self.assertEqual(g.r_["jornada"]["qual"], "dupla")

    def test_convite_de_dentro_e_recusado_e_descer_so_nao_e_impedido(self):
        g = Porta()
        g.por(g.v, masmorra.BOCA)
        g.entrar("dungeon")
        with self.assertRaises(ErroDoServico) as e:
            g.s.convidar(g.t, "Mécia")
        self.assertIn(dito("Mécia", "de_dentro"), str(e.exception))

    def test_quem_some_la_dentro_e_esperada_e_quem_sai_andando_nao(self):
        g = Porta()
        g.juntar()
        g.por(g.v, masmorra.BOCA)
        g.entrar("dungeon")
        for o in g.deles.values():
            g.s.entrar_na_zona(o.token, "dungeon")
        g.entrar("campo_aberto")                                 # por vontade: a última notícia dela é de agora
        self.assertNotIn("sumiu_la", g.s.grupo(g.deles["Mécia"].token)["grupo"]["membros"][0])
        g.entrar("dungeon")
        g.r.t += 20.0                                            # o jogo caiu, e ela voltou antes de o servidor dar falta
        for z in g.s.zonas_vivas.values():
            if z["token"] != g.t:
                z["contato"] = g.r.t
        g.s._falas.clear()
        g.entrar("campo_aberto")
        ela = next(m for m in g.s.grupo(g.deles["Mécia"].token)["grupo"]["membros"] if m["id"] == g.v.pid)
        self.assertEqual((ela["sumiu_la"], ela["zona"]), (True, "campo_aberto"))
        self.assertEqual([x[2] for x in g.ouvir(9.0)], [dito(n, "la_embaixo") for n in dupla.NOMES])
        g.entrar("dungeon")                                      # de qualquer lugar: o grupo espera lá
        self.assertNotIn("sumiu_la", next(m for m in g.s.grupo(g.t)["grupo"]["membros"] if m["id"] == g.v.pid))


class TestArma(unittest.TestCase):
    def setUp(self):
        self.g = Porta()
        self.g.juntar()
        self.m = self.g.deles["Mécia"]

    def test_ela_empunha_e_bate_conforme_a_peca(self):
        g, m = self.g, self.m
        antes = previsao.dano(m.combatente, m.combatente.fio)
        o = g.dar_a_ela(id=3)
        g.dar_a_ela(id=4, receita="cajado")                      # não é arma dela
        visto = g.dele("Mécia")
        self.assertIsNone(visto["arma"])
        self.assertEqual([p["id"] for p in visto["pode_dar"]], [3])
        r = g.s.armar(g.t, m.pid, 3)
        self.assertIn(o["nome"], r["texto"])
        depois = previsao.dano(m.combatente, m.combatente.fio)
        self.assertAlmostEqual(depois / antes, obras.fio(o))
        self.assertTrue(g.j(m).arma)                             # os outros veem a lâmina na mão dela
        visto = g.dele("Mécia")
        self.assertEqual((visto["arma"]["nome"], visto["arma"]["sua"], visto["arma"]["dano"], visto["pode_dar"]), (o["nome"], True, previsao.na_tela(depois), []))
        self.assertNotIn(3, [x["id"] for x in g.s.perfil(g.t)["armas"]])

    def test_trocar_e_pedir_de_volta_nao_perde_nada(self):
        g, m = self.g, self.m
        a, b = g.dar_a_ela(id=3, nota=50.0), g.dar_a_ela(id=5, nota=90.0)
        g.s.armar(g.t, m.pid, 3)
        g.s._na_mao(m)["vividos"]["abates"] = 9                  # viveu na mão dela
        g.s.armar(g.t, m.pid, 5)
        self.assertEqual((a["entregue"], a["vividos"]["abates"], a["id"]), (False, 9, 3))
        self.assertNotIn("emprestada", a)
        self.assertEqual(len(m.obras), 1)
        g.s.armar(g.t, m.pid, 0)
        self.assertEqual((b["entregue"], len(m.obras), m.combatente.fio), (False, 0, 1.0))
        self.assertEqual([o["id"] for o in g.v.obras], [3, 5])
        with self.assertRaises(ErroDoServico):
            g.s.armar(g.t, m.pid, 0)

    def test_a_peca_emprestada_nao_gasta_e_nao_e_podada(self):
        g, m = self.g, self.m
        o = g.dar_a_ela(id=3)
        g.s.armar(g.t, m.pid, 3)
        g.s.zonas_compartilhadas["campo_aberto"]["viva"].ao_cair(m.pid)
        self.assertEqual(g.s._na_mao(m)["durabilidade"], 1.0)
        for i in range(200):
            g.v.obras.append({**crua(id=100 + i), "entregue": True})
        g.s._visitante(g.t)
        self.assertIn(o, g.v.obras)

    def test_a_de_outra_pessoa_volta_a_outra_pessoa(self):
        g, m = self.g, self.m
        g.dar_a_ela(id=3)
        g.s.armar(g.t, m.pid, 3)
        g.s.sair_do_grupo(m.token)
        t2, _, v2 = g.novo("aprendiz")
        g.s._nascer_normal(v2, "mago", 1)
        g.s.convidar(t2, "Mécia")
        g.s.aceitar_convite(m.token, g.s.grupo_de_token[t2])
        with self.assertRaises(ErroDoServico):
            g.s.armar(t2, m.pid, 0)                              # não é dela
        v2.obras.append(obras.completar({**crua(id=1), "autor": v2.pid}, "rara"))
        g.s.armar(t2, m.pid, 1)
        self.assertFalse(g.v.obras[0]["entregue"])

    def test_dar_e_tirar_sem_parar_nao_enche_a_fila_de_falas(self):
        g, m = self.g, self.m
        g.dar_a_ela(id=3)
        for _ in range(10):
            g.s.armar(g.t, m.pid, 3)
            g.s.armar(g.t, m.pid, 0)
        ditos = [x for x in g.ouvir() if x[1] == "Mécia"]
        self.assertEqual([x[2] for x in ditos], [dito("Mécia", "devolveu")])

    def test_a_queda_do_servidor_nao_perde_nem_dobra_a_peca(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Porta(banco=b)
            g.juntar()
            g.dar_a_ela(id=3)
            g.s.salvar(com_mundo=True)
            m = g.deles["Mécia"]

            def quantas():
                s2 = Servico(semente=3, dias=5, relogio=_Relogio(), n_jogadores=8, banco=b)
                dela = [o["id"] for o in s2._visitante(g.t).obras if not o.get("entregue")]
                return len(dela), len(s2._visitante(m.token).obras)
            for acao, espera in ((3, (0, 1)), (0, (1, 0))):
                g.s._apareceram.clear()
                g.s.armar(g.t, m.pid, acao)
                g.s._apareceram.discard(m.token)                 # o programa dela ainda não pediu nada
                g.s.salvar()                                     # o salvamento de cada 5 s, sem pedir o mundo
                self.assertEqual(quantas(), espera)
            b.fechar()

    def test_emprestada_que_ninguem_tem_volta_e_a_que_ja_voltou_nao_dobra(self):
        g, m = self.g, self.m
        o = g.dar_a_ela(id=3)
        g.s.armar(g.t, m.pid, 3)
        g.s._restaurar_emprestadas(g.v, [])
        self.assertTrue(o["entregue"])                           # está com ela
        copia = {**m.obras[0], "_emprestada": 3}
        m.obras.clear()
        g.s._restaurar_emprestadas(g.v, [copia])
        self.assertTrue(o["entregue"])                           # espera na caixa
        g.s._restaurar_emprestadas(g.v, [])
        self.assertEqual((o["entregue"], "emprestada" in o), (False, False))
        g.s._receber_obra(g.v, copia)                            # uma caixa de foto mais velha
        self.assertEqual(len(g.v.obras), 1)

    def test_ela_devolve_mesmo_sem_estar_com_a_peca_na_mao(self):
        g, m = self.g, self.m
        o = g.dar_a_ela(id=3)
        g.s.armar(g.t, m.pid, 3)
        m.empunhada = 0
        g.s.armar(g.t, m.pid, 0)
        self.assertEqual((o["entregue"], m.obras), (False, []))

    def test_pedidos_tortos(self):
        g, m = self.g, self.m
        g.dar_a_ela(id=3)
        g.dar_a_ela(id=4, receita="cajado")
        g.dar_a_ela(id=5, trincou=True)
        for pid, oque in ((m.pid, 4), (m.pid, 5), (m.pid, 99), (m.pid, True), (m.pid, "3"), (m.pid, None), (g.v.pid, 3), ("j0", 3), (None, 3), ([], 3)):
            with self.assertRaises(ErroDoServico, msg=(pid, oque)):
                g.s.armar(g.t, pid, oque)
        g.s.sair_do_grupo(m.token)
        with self.assertRaises(ErroDoServico):
            g.s.armar(g.t, m.pid, 3)
        self.assertFalse(any(o.get("emprestada") for o in g.v.obras))

    def test_a_da_propria_mao_nao_se_entrega_sem_guardar(self):
        g = Porta("guerreiro")
        g.juntar()
        g.dar_a_ela(id=3)
        g.s.empunhar(g.t, 3)
        self.assertEqual(g.dele("Mécia")["pode_dar"], [])
        with self.assertRaises(ErroDoServico):
            g.s.armar(g.t, g.deles["Mécia"].pid, 3)


class TestEsperaDoPrograma(unittest.TestCase):
    def test_espera_dez_minutos_por_quem_sumiu_e_segue_quem_anda(self):
        f = companheiro.espera_por_quem_sumiu
        self.assertEqual(f(None, "dungeon", None, 5.0), (False, None))
        self.assertEqual(f({"zona": "campo_aberto"}, "dungeon", None, 5.0), (False, None))                       # subiu andando: vão atrás
        self.assertEqual(f({"zona": ""}, "dungeon", None, 5.0), (True, 5.0))
        self.assertEqual(f({"zona": "campo_aberto", "sumiu_la": True}, "dungeon", 5.0, 300.0), (True, 5.0))
        self.assertEqual(f({"zona": ""}, "dungeon", 5.0, 5.0 + dupla.ESPERA), (False, 5.0))                      # cansaram
        self.assertEqual(f({"zona": "dungeon"}, "dungeon", 5.0, 300.0), (False, None))


class TestUltimoPasso(unittest.TestCase):
    def descer(self, armar=False):
        g = Porta()
        g.juntar()
        if armar:
            for i, n in enumerate(dupla.NOMES):
                g.dar_a_ela(id=i + 1)
                g.s.armar(g.t, g.deles[n].pid, i + 1)
        g.ouvir(9.0)
        g.por(g.v, masmorra.BOCA)
        g.entrar("dungeon")
        for o in g.deles.values():
            g.por(o, masmorra.BOCA)
            g.s.entrar_na_zona(o.token, "dungeon")
        g.ouvir(9.0)
        return g, next(z["viva"] for k, z in g.s.zonas_compartilhadas.items() if k.startswith("dungeon"))

    def test_o_martelo_so_aparece_com_o_capataz_resolvido_e_o_passo_se_cumpre_no_campo(self):
        g, viva = self.descer()
        onde = next(x for x in vestigios.VESTIGIOS if x.id == vestigios.MARTELO).pos
        perto = (onde[0], onde[1] - 1.5)
        self.assertTrue(viva.terreno.livre(perto))
        viva.jogadores[g.v.pid].pos = viva.jogadores[g.v.pid].desejado = perto
        g.ouvir(.5)
        self.assertEqual(g.r_["vestigios"], [])
        with self.assertRaises(ErroDoServico):
            g.s.examinar(g.zid, g.t, vestigios.MARTELO)
        with g.s.trava:
            viva._ferir(viva.jogadores[g.v.pid], viva.criatura(masmorra.REI), 1e6, "x")
        ditos = g.ouvir(9.0)
        self.assertEqual([x[2] for x in ditos], [dito(n, "acabou") for n in dupla.NOMES])
        self.assertEqual((g.r_["masmorra"]["fazer"], g.r_["masmorra"]["falta_ver"]), (historia.LA_DENTRO[0], True))
        achado = g.s.examinar(g.zid, g.t, vestigios.MARTELO)
        self.assertTrue(achado["sabe"] and achado["falta"])
        g.ouvir(.5)
        self.assertEqual((g.r_["masmorra"]["fazer"], g.r_["masmorra"]["falta_ver"]), (historia.LA_DENTRO[1], False))
        self.assertEqual(jornada.PASSOS[g.v.jornada["passo"]], "fundo")       # ainda não: falta voltar
        g.entrar("campo_aberto")
        g.ouvir(.5)
        self.assertEqual(g.r_["jornada"]["qual"], "depois")
        fim = [e for e in g.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos if e["tipo"] == "jornada"][-1]
        self.assertEqual((fim["fim"], fim["treme"], fim["letreiro"], fim["tarefa"]), (True, True, historia.FIM_DO_CAPITULO[0], historia.FAZER[-1]))
        self.assertEqual(fim["texto"], historia.NO_FUNDO_COM_ELES[1])

    def test_quem_foi_ao_fundo_sem_eles_nao_e_mandado_chama_los(self):
        g = Porta()
        g.v.vestigios.append(vestigios.MARTELO)
        g.ouvir(.5)
        self.assertEqual(g.r_["jornada"]["qual"], "depois")
        fim = [e for e in g.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos if e["tipo"] == "jornada"][-1]
        self.assertEqual((fim["tarefa"], fim["texto"]), (historia.FAZER[-1], historia.JORNADA[-1][2]))
        self.assertNotIn("Soeiro", fim["texto"])

    def test_quando_todos_caem_eles_dizem_por_que(self):
        for armar, qual in ((False, "perdeu_estrada"), (True, "perdeu_armada")):
            g, viva = self.descer(armar)
            for p in viva.portas:
                viva.portas[p] = True
            for qual_, ditos in (("t1", []), (masmorra.REI, [dito(n, qual) for n in dupla.NOMES])):      # diante dos outros, calam: falam dele
                c = viva.criatura(qual_)
                viva._provocar(c, g.v.pid, 1.0)
                for j in viva.jogadores.values():
                    viva._renascer(j)
                    j.pos = j.desejado = (0.0, 80.0) if qual_ == masmorra.REI else (0.0, 20.0)
                for j in viva.jogadores.values():
                    j.hp = .1
                    viva._acertar(c, j, 1.0, "ataque")
                self.assertEqual([x[2] for x in g.ouvir(9.0)], ditos)

    def test_as_tochas_os_dois_avisam_a_tempo(self):
        g, viva = self.descer()
        viva.ao_dizer("tochas")
        self.assertEqual([x[2] for x in g.ouvir(3.0)], [dito(n, "tochas") for n in dupla.NOMES])      # antes de o teto cair


class TestAbrigo(unittest.TestCase):
    def r(self, dela=None, resta=4.0, caido=False):
        return {"masmorra": {"conta": {"resta": resta, "abrigos": [[-10.0, 73.0], [10.0, 73.0]]}},
                "outros": [{"id": "ela", "pos": dela, "caido": caido}] if dela else []}

    def test_vai_para_a_coluna_dela_se_da_tempo_ou_para_a_mais_perto(self):
        vai = companheiro.onde_se_abrigar
        self.assertEqual(vai(self.r(), [-5.0, 80.0], "ela"), [-10.0, 73.0])
        self.assertEqual(vai(self.r([8.0, 74.0]), [-2.0, 80.0], "ela"), [10.0, 73.0])
        self.assertEqual(vai(self.r([8.0, 74.0], resta=1.0), [-5.0, 80.0], "ela"), [-10.0, 73.0])
        self.assertEqual(vai(self.r([8.0, 74.0], caido=True), [-5.0, 80.0], "ela"), [-10.0, 73.0])
        self.assertIsNone(vai({"masmorra": {"conta": None}, "outros": []}, [0.0, 80.0], "ela"))
        self.assertIsNone(vai({"outros": []}, [0.0, 80.0], "ela"))


class TestNoSalaoDoRei(unittest.TestCase):
    """O autor, 01/01/2027: "não foi possível fazer a mecânica porque os dois do grupo ficavam batendo no close-range com ele"."""
    CHAO = masmorra.terreno_da_planta()

    def r(self, mira, colunas=(True,) * 4, rachada=0.0, estado="combate"):
        return {"masmorra": {"colunas": list(colunas), "rachada": rachada}, "criaturas": [{"id": "rei", "estado": estado, "alvo_de": mira, "pos": [0.0, 84.0]}]}

    def test_mirou_nele_ele_leva_a_pancada_a_uma_coluna_de_pe(self):
        onde = companheiro.no_salao_do_rei(self.r("eu", (False, True, True, True)), self.CHAO, [-3.0, 80.0], "eu")
        perto = min(((math.dist(onde, k), i) for i, k in enumerate(masmorra.COLUNAS)))
        self.assertNotEqual(perto[1], 0)                         # a que já caiu não serve
        self.assertLess(perto[0], masmorra.RAIO_DA_PANCADA + masmorra.RAIO_DA_COLUNA - 1.0)
        for k in masmorra.COLUNAS:
            self.assertTrue(self.CHAO.livre(tuple(companheiro.no_salao_do_rei(self.r("eu", tuple(x == k for x in masmorra.COLUNAS)), self.CHAO, [0.0, 80.0], "eu"))))

    def test_com_a_pancada_no_ar_ninguem_volta_para_dentro_dela(self):
        for mira in ("eu", "ela"):
            r = self.r(mira)
            r["masmorra"]["pancadas"] = [{"pos": [-5.0, 80.0], "raio": 4.5}]
            self.assertEqual(companheiro.no_salao_do_rei(r, self.CHAO, [-3.0, 75.0], "eu"), [-3.0, 75.0])

    def test_mirou_noutra_pessoa_ele_abre_espaco(self):
        for x, z in ((1.0, 83.0), (0.0, 86.0), (-2.0, 84.0), (0.0, 81.5)):
            onde = companheiro.no_salao_do_rei(self.r("ela"), self.CHAO, [x, z], "eu")
            self.assertGreaterEqual(math.dist(onde, (0.0, 84.0)), companheiro.LONGE_DO_REI)
            self.assertTrue(self.CHAO.livre(tuple(onde)))

    def test_rachou_ou_acabaram_as_colunas_e_eles_batem(self):
        self.assertIsNone(companheiro.no_salao_do_rei(self.r("eu", rachada=5.0), self.CHAO, [0.0, 80.0], "eu"))
        self.assertIsNone(companheiro.no_salao_do_rei(self.r("eu", (False,) * 4), self.CHAO, [0.0, 80.0], "eu"))
        self.assertIsNone(companheiro.no_salao_do_rei(self.r("eu", estado="ociosa"), self.CHAO, [0.0, 80.0], "eu"))
