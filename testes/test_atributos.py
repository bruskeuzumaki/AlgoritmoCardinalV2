"""Os atributos: pontos por nível e qualidade, o ciclo que volta ao nível 1, o que cada um muda na luta, e as lutas que não os sentem."""
import json
import re
import unittest

from cardinal import atributos as at
from cardinal import combate_classico as classico
from cardinal import estrada, historia, jornada, previsao, silencio
from cardinal.combate_gestos import HP_DO_JOGADOR, Combatente
from cardinal.habilidades import HABILIDADES
from cardinal.progressao import xp_de_abate
from cardinal.servico import ErroDoServico
from cardinal.zona_viva import Criatura
from testes.test_divida import LOBO, Jogo, zona


def quem(degrau="aprendiz", nivel=1, **postos):
    e = {**estrada.nova(), "degrau": degrau, "nivel": nivel}
    e["atributos"] = {"guardados": 0 if degrau == "aprendiz" else 35, "postos": postos}
    return e


def com(caminho="guerreiro", **postos):
    """Um combatente do primeiro nível da classe, com estes pontos."""
    e = quem("normal", 8, **postos)
    cb = Combatente("x", estrada.poder(e, caminho), estrada.habilidades(e, caminho), estrada.arma(e, caminho), 0.0, caminho)
    for dom, vale in at.dons(e, caminho, HP_DO_JOGADOR).items():
        setattr(cb, dom, vale)
    return cb


class TestPontos(unittest.TestCase):
    def test_quantos_cada_nivel_da(self):
        self.assertEqual([at.total(quem(nivel=n)) for n in (1, 2, 8)], [0, 5, 35])
        self.assertEqual([at.total(quem("normal", n)) for n in (1, 2, 8)], [40, 45, 75])
        self.assertEqual(sorted(at.POR_NIVEL.values()), list(at.POR_NIVEL.values()))             # qualidade maior nunca dá menos
        self.assertEqual(at.total({}), 0)

    def test_o_nivel_volta_a_1_e_os_pontos_ficam(self):
        e = quem(nivel=8, forca=20)
        m = estrada.escolher(e, "mago")
        self.assertEqual((e["nivel"], at.total(e), at.livres(e)), (1, 40, 40))                   # e escolher a classe devolve todos
        self.assertEqual(m["pontos"], {"ganhou": 5, "livres": 40, "tinha": 35, "principal": "Inteligência"})
        e["nivel"] = 8
        at.por(e, {"inteligencia": 50})
        antes = at.total(e)
        estrada._virar(e, "incomum")
        self.assertEqual((e["nivel"], at.total(e) - antes, at.postos(e, "inteligencia")), (1, 7, 50))      # subir de qualidade não dispara, não tira, e não desmancha
        e["nivel"] = 2
        self.assertEqual(at.total(e) - antes, 14)

    def test_subir_de_nivel_conta_os_pontos_no_aviso(self):
        e = quem()
        mudou = estrada.ganhar(e, "aprendiz", estrada.CUSTO["aprendiz"][0])
        self.assertEqual(mudou[-1]["pontos"], {"ganhou": 5, "livres": 5})
        self.assertEqual(estrada.resumo(e, "aprendiz")["pontos"], 5)
        self.assertEqual(estrada.ganhar(e, "aprendiz", 0.5), [])

    def test_o_oficio_nao_da_pontos(self):
        e = quem()
        e["oficio"] = {"id": "ferreiro", "degrau": "normal", "nivel": 8, "xp": 0.0}
        estrada._virar(e["oficio"], "incomum")
        self.assertEqual(at.total(e), 0)

    def test_hibrido_nao_passa_de_quem_seguiu_uma_classe_so(self):
        puro, rara = quem("rara", 6), quem("rara", 6)
        rara["hibrido"] = {"id": "ferreiro_de_batalha", "nivel": 6}
        self.assertEqual(at.total(rara), at.total(puro))
        incomum = quem("incomum", 8)
        antes = at.total(incomum)
        incomum["hibrido"] = {"id": "ferreiro_de_batalha", "nivel": 1}
        self.assertEqual(at.total(incomum), antes + 10)

    def test_por_e_tudo_ou_nada(self):
        e = quem(nivel=3)
        for ruim in (None, {}, [], {"sorte": 1}, {"forca": -1}, {"forca": True}, {"forca": 1.5}, {"forca": 0}, {"forca": 11}, {"forca": 6, "vitalidade": 5}):
            with self.assertRaises(at.ErroDosAtributos):
                at.por(e, ruim)
            self.assertEqual(at.livres(e), 10)
        at.por(e, {"forca": 4, "vitalidade": 6, "destreza": 0})
        self.assertEqual((at.livres(e), e["atributos"]["postos"]), (0, {"forca": 4, "vitalidade": 6}))
        with self.assertRaises(at.ErroDosAtributos):
            at.por({}, {"forca": 1})

    def test_sugerido_usa_tudo_e_segue_a_classe(self):
        self.assertEqual(at.sugerir(quem("normal", 1), "mago"), {"inteligencia": 24, "vitalidade": 16})
        self.assertEqual(at.sugerir(quem(), "aprendiz"), {})
        for postos in ({"forca": 35}, {"vitalidade": 35}, {"destreza": 20}):
            e = quem("normal", 2, **postos)
            s = at.sugerir(e, "guerreiro")
            self.assertEqual(sum(s.values()), at.livres(e))
            at.por(e, s)
        um_a_um = quem("normal", 1)
        for n in range(1, 9):
            um_a_um["nivel"] = n
            at.por(um_a_um, at.sugerir(um_a_um, "cacador"))
        self.assertEqual(at.postos(um_a_um, "destreza"), 45)                                     # nível a nível ou de uma vez, dá no mesmo

    def test_quem_prova_um_caminho_usa_o_maior_que_tem(self):
        e = quem(nivel=6, forca=20, destreza=5)
        self.assertEqual(at.principal(e, "aprendiz"), "forca")
        e["prova"] = "mago"
        self.assertEqual(at.dons(e, "mago", 100.0)["golpe"], 1.2)
        e["prova"] = ""
        self.assertEqual(at.dons(e, "mago", 100.0)["golpe"], 1.0)

    def test_ler_um_personagem_salvo(self):
        for degrau, guardados in (("aprendiz", 0), ("normal", 35), ("incomum", 75), ("rara", 131)):
            e = quem(degrau, 2)
            at.conferir(e, False)
            self.assertEqual(e["atributos"], {"guardados": guardados, "postos": {}})
        e = quem("normal", 1, forca=500, sorte=3)                                                 # os números mudaram para menos: distribui de novo
        at.conferir(e, True)
        self.assertEqual(at.livres(e), 40)


class TestNaLuta(unittest.TestCase):
    def por_na_zona(self, cb, v=None):
        v = v or zona()
        j, c = v.entrar("a", cb), v.criaturas[0]
        return v, j, c

    def test_golpe_e_previsao_sobem_juntos(self):
        for caminho, qual in (("guerreiro", "forca"), ("mago", "inteligencia"), ("cacador", "destreza"), ("sacerdotisa", "espirito")):
            sem, tem, outro = com(caminho), com(caminho, **{qual: 30}), com(caminho, vitalidade=30)
            golpes = [v._golpe(j, c) for v, j, c in map(self.por_na_zona, (sem, tem, outro))]
            self.assertAlmostEqual(golpes[1] / golpes[0], 1.3)
            self.assertAlmostEqual(golpes[2], golpes[0])
            self.assertAlmostEqual(previsao.dano(tem, 1.0) / previsao.dano(sem, 1.0), 1.3)

    def test_vida(self):
        v, j, _ = self.por_na_zona(com(vitalidade=20))
        self.assertEqual((j.hp, j.vida, v.retrato("a")["jogador"]["hp_max"]), (160.0, 160.0, 160.0))
        j.hp = 80.0
        j.cb.vida = 200.0
        v.mudou("a")
        self.assertEqual((j.hp, j.vida), (100.0, 200.0))                                          # a mesma parte: pôr pontos não cura
        j.hp = 0.0
        v._renascer(j)
        self.assertEqual(j.hp, 200.0)

    def test_a_mesma_ferida_tira_menos_de_quem_tem_mais_vida(self):
        v, j, c = self.por_na_zona(com(vitalidade=50))
        v._sofrer(c, j, 50.0, "golpe")
        self.assertEqual(j.hp, 200.0)

    def test_guarda_passo_habilidades_e_folego(self):
        v, j, _ = self.por_na_zona(com(forca=50, destreza=40, inteligencia=100, espirito=50))
        for h in ("guarda", "passo_para_o_lado", "folego"):
            j.gcd, j.hp = 0.0, 10.0
            v.aplicar("a", {"tipo": "habilidade", "id": h, "alvo": None})
        self.assertAlmostEqual(j.defesa_vale, 0.85)
        self.assertAlmostEqual(j.recargas["passo_para_o_lado"] - v.t, 14.0 / 1.2)
        self.assertAlmostEqual(j.recargas["folego"] - v.t, 24.0 / 2.0)
        self.assertAlmostEqual(j.hp, 10.0 + 30.0 * 1.5)
        barra = {b["id"]: b["recarga"] for b in classico.barra_de_habilidades(j.cb)}
        self.assertAlmostEqual(barra["passo_para_o_lado"], round(14.0 / 1.2, 2))                  # a barra mostra a recarga dela
        j.cb.guarda_mais, j.gcd = 5.0, 0.0
        j.recargas.clear()
        v.aplicar("a", {"tipo": "habilidade", "id": "guarda", "alvo": None})
        self.assertEqual(j.defesa_vale, at.GUARDA_MAX)                                            # nunca segura tudo

    def test_a_experiencia_nao_olha_para_os_pontos(self):
        sem, tem = com(), com(forca=40, vitalidade=35)
        self.assertEqual(sem.poder, tem.poder)
        self.assertEqual(xp_de_abate(LOBO.perigo, 1.0, sem.poder), xp_de_abate(LOBO.perigo, 1.0, tem.poder))


class TestLutasDaRegraVelha(unittest.TestCase):
    """O Guardião da Pedreira e o Cavaleiro foram medidos sem atributos: a luta tem de ser a mesma, com a vida maior na mesma proporção."""
    def test_guardiao(self):
        partes = []
        for cb in (com(), com(forca=30, vitalidade=40, espirito=40, destreza=40)):
            s = silencio.Silencio(5, {"fim": ""}, lambda p, v: None, lambda p, e: {}, por_lugar=1e6)
            j = s.entrar("a", cb)
            golpe = s._golpe(j, s.ele)
            s._acertar(s.ele, j, 1.0, "golpe")
            ferida = 1 - j.hp / j.vida
            s._curar(j, j, 10.0, "folego")
            s.aplicar("a", {"tipo": "habilidade", "id": "passo_para_o_lado", "alvo": None})
            partes.append([round(x, 6) for x in (golpe, ferida, j.hp / j.vida, j.recargas.get("passo_para_o_lado", 0) - s.t)])
        self.assertEqual(partes[0], partes[1])
        self.assertGreater(partes[0][1], 0)

    def test_cavaleiro(self):
        partes = []
        for cb in (com(), com(forca=30, vitalidade=40, espirito=40)):
            v = zona()
            j = v.entrar("a", cb)
            c = Criatura("cavaleiro", (0.0, 0.0), dono="a", cobra=True)
            v.criaturas.append(c)
            v._vestir_criatura(c, LOBO, 1.0, True)
            golpe = v._golpe(j, c)
            v._acertar(c, j, 1.0, "golpe")
            ferida = 1 - j.hp / j.vida
            v._curar(j, j, 5.0, "folego")
            partes.append([round(x, 6) for x in (golpe, ferida, j.hp / j.vida)])
        self.assertEqual(partes[0], partes[1])


class TestServico(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.g.s.nivel_de_teste = 5
        self.t, self.zid, self.v = self.g.novo("aprendiz")
        self.s = self.g.s

    def test_por_os_pontos(self):
        p = self.s.perfil(self.t)["atributos"]
        self.assertEqual((p["tem"], p["livres"], p["principal"], p["sugerido"], p["por_nivel"]), (True, 20, "forca", {"forca": 12, "vitalidade": 8}, 5))
        self.assertEqual([x["valor"] for x in p["lista"]], [10] * 5)
        r = self.s.nos_atributos(self.t, "por", {"forca": 10, "vitalidade": 5})
        self.assertEqual(r["atributos"]["livres"], 5)
        j = self.g.j(self.v)
        self.assertEqual((j.cb.golpe, j.vida, j.hp), (1.1, 115.0, 115.0))
        self.assertEqual(self.s.nos_atributos(self.t, "sugerido")["atributos"]["livres"], 0)
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "por", {"forca": 1})
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "zerar")
        visto = self.g.passo(self.t, self.zid, 0.1)
        self.assertEqual(visto["estrada"]["pontos"], 0)

    def test_os_efeitos_da_tela_sao_os_da_luta(self):
        self.s.nos_atributos(self.t, "por", {"forca": 7, "vitalidade": 6, "destreza": 7})
        ef = {x["nome"]: x for x in self.s.perfil(self.t)["atributos"]["efeitos"]}
        cb = self.v.combatente

        def conta(x):
            n = 1 + x["por"] * x["postos"]
            return x["cheio"] * n if x["como"] == "cresce" else x["cheio"] / n
        self.assertAlmostEqual(conta(ef["Golpe com a espada"]), previsao.NA_TELA * previsao.dano(cb, cb.fio), 1)
        self.assertAlmostEqual(conta(ef["Vida"]), previsao.NA_TELA * cb.vida, 1)
        self.assertAlmostEqual(conta(ef["A Guarda segura"]), 100 * (HABILIDADES["guarda"].tecnica.valor + cb.guarda_mais), 2)
        self.assertAlmostEqual(conta(ef["O Passo para o Lado volta em"]), HABILIDADES["passo_para_o_lado"].tecnica.recarga / cb.passo, 2)

    def test_nao_no_meio_da_luta(self):
        viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = viva.criaturas[0]
        c.dono = None
        viva._provocar(c, self.v.pid, 1.0)
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "por", {"forca": 1})

    def test_a_mestra_devolve_por_moedas(self):
        self.s.nos_atributos(self.t, "por", {"forca": 20})
        self.v.moedas = 25
        self.g.por(self.v, (jornada.MESTRA[0] + 60.0, jornada.MESTRA[1]))
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "refazer")
        self.g.por(self.v, jornada.MESTRA)
        self.assertEqual(self.s.quadro_da_guilda(self.t)["refazer"], 20)
        gasto = self.s.ciclo.moedas_de_treino
        r = self.s.nos_atributos(self.t, "refazer")
        self.assertEqual((r["moedas"], r["atributos"]["livres"], self.s.ciclo.moedas_de_treino - gasto), (5, 20, 20))
        self.assertEqual(self.g.j(self.v).vida, 100.0)
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "refazer")                                              # não há o que devolver
        self.s.nos_atributos(self.t, "por", {"forca": 20})
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(self.t, "refazer")                                              # faltam moedas
        self.assertEqual(self.v.moedas, 5)
        self.assertIsNone(re.search(r"\d", historia.MESTRA_REFAZ))

    def test_guarda_e_volta(self):
        self.s.nos_atributos(self.t, "por", {"espirito": 3, "vitalidade": 9})
        r = json.loads(json.dumps(self.s._registro(self.v, self.s.mundo_id)))
        v = self.s._do_registro(self.t, r)
        self.assertEqual((v.estrada["atributos"], v.combatente.vida), (self.v.estrada["atributos"], 127.0))
        del r["estrada"]["atributos"]                                                            # de antes dos atributos
        self.assertEqual(at.livres(self.s._do_registro(self.t, r).estrada), 20)
        nova = self.s._do_registro(self.t, r).estrada["atributos"]["postos"]
        self.assertIsNot(nova, self.s._do_registro(self.t, r).estrada["atributos"]["postos"])

    def test_personagem_pronto_nao_tem_pontos(self):
        t, _, v = self.g.novo("guardiao")
        p = self.s.perfil(t)["atributos"]
        self.assertEqual((p["tem"], p["livres"], v.combatente.vida, v.combatente.golpe), (False, 0, 100.0, 1.0))
        with self.assertRaises(ErroDoServico):
            self.s.nos_atributos(t, "por", {"forca": 1})


class OConteudoAcompanha(unittest.TestCase):
    """O autor, 31/12/2026: missão e inimigo nivelam com a qualidade da classe e com o nível, e a experiência é equivalente, para não desmotivar."""

    def test_todo_nivel_de_toda_classe_tem_bicho_que_paga_a_experiencia_cheia(self):
        from cardinal.bestiario import BESTIARIO
        from cardinal.progressao import xp_de_abate
        bichos = [m for m in (BESTIARIO.values() if isinstance(BESTIARIO, dict) else BESTIARIO) if not m.chefe]
        cheia = xp_de_abate(1.0, 99.0, 1.0)
        for degrau, custo in estrada.CUSTO.items():
            for caminho in ("aprendiz",) if degrau == "aprendiz" else tuple(estrada.ESTRADAS):
                for nivel in range(1, len(custo) + 2):
                    poder = estrada.poder({**estrada.nova(), "degrau": degrau, "nivel": nivel}, caminho)
                    melhor = max(xp_de_abate(m.perigo, m.patamar, poder) for m in bichos)
                    self.assertGreaterEqual(melhor, cheia * .99, f"{caminho} {degrau} {nivel}: falta criatura à altura; crie o conteúdo antes de abrir o nível")


if __name__ == "__main__":
    unittest.main()


class DaRevisao(unittest.TestCase):
    """Achados do revisor independente, 31/12/2026."""

    def test_na_prova_o_sugerido_vai_para_o_atributo_que_a_tela_mostra(self):
        e = quem(nivel=6, forca=5)
        e["prova"] = "mago"
        self.assertEqual(set(at.sugerir(e, "mago")) - {"vitalidade"}, {"forca"})

    def test_quem_esta_na_luta_sem_ser_o_alvo_nao_poe_pontos(self):
        g = Jogo()
        t, _, v = g.novo("aprendiz")
        v.estrada["nivel"] = 3
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = viva.criaturas[0]
        c.estado, c.alvo, c.ameaca = "combate", "outra", {v.pid: 5.0}
        with self.assertRaises(ErroDoServico):
            g.s.nos_atributos(t, "sugerido")
        c.estado, c.ameaca = "solta", {}
        self.assertEqual(g.s.nos_atributos(t, "sugerido")["atributos"]["livres"], 0)
        with self.assertRaisesRegex(ErroDoServico, "pontos livres"):
            g.s.nos_atributos(t, "sugerido")

    def test_no_topo_a_tela_nao_promete_mais_pontos(self):
        for degrau, n in estrada.NIVEIS.items():
            self.assertEqual(estrada.pontos_do_proximo(quem(degrau, n)), 0)
            self.assertEqual(estrada.pontos_do_proximo(quem(degrau, 1)), at.POR_NIVEL[degrau])
        fundiu = {**quem("rara", 6), "hibrido": {"id": next(iter(estrada.HIBRIDOS)), "nivel": 1, "xp": 0.0}}
        self.assertEqual(estrada.pontos_do_proximo(fundiu), at.total({**fundiu, "hibrido": {**fundiu["hibrido"], "nivel": 2}}) - at.total(fundiu))


class TestGuardiaoDoAco(unittest.TestCase):
    """O autor, 31/12/2026: o atributo principal dele dá menos dano que o dos outros, e mais defesa."""

    def test_menos_golpe_e_mais_defesa_do_que_o_guerreiro_com_os_mesmos_pontos(self):
        e = quem("normal", 8, forca=45)
        dele, outro = at.dons(e, "guardiao", 100.0), at.dons(e, "guerreiro", 100.0)
        self.assertLess(dele["golpe"], outro["golpe"])
        self.assertGreater(dele["golpe"], 1.0)
        self.assertEqual(outro["aguenta"], 1.0)
        self.assertAlmostEqual(dele["aguenta"], 1.36)

    def test_a_defesa_vale_no_campo_e_nao_nas_lutas_da_regra_velha(self):
        g = Jogo()
        g.s.normal_de_teste = ("guardiao", 8)
        t, _, v = g.novo("aprendiz")
        viva, j = g.s.zonas_compartilhadas["campo_aberto"]["viva"], g.j(v)
        levou = {}
        for cobra in (False, True):
            for aguenta in (1.0, 2.0):
                c = viva.criaturas[0]
                c.cobra, j.cb.aguenta, j.hp = cobra, aguenta, j.vida
                viva._sofrer(c, j, 10.0, "comum")
                levou[cobra, aguenta] = j.vida - j.hp
        viva.criaturas[0].cobra = False
        self.assertAlmostEqual(levou[False, 2.0], levou[False, 1.0] / 2)
        self.assertAlmostEqual(levou[True, 2.0], levou[True, 1.0])

    def test_a_janela_diz_o_que_ele_ganha(self):
        g = Jogo()
        g.s.normal_de_teste = ("guardiao", 1)
        t, _, _ = g.novo("aprendiz")
        a = g.s.perfil(t)["atributos"]
        linha = next(x for x in a["efeitos"] if x["depois"] == "% menos")
        self.assertEqual((linha["de"], linha["zero"]), ("forca", "tudo"))
        self.assertIn("apanha menos", next(x for x in a["lista"] if x["principal"])["faz"])


class TestFichasDasClasses(unittest.TestCase):
    """A tela em que se escolhe a classe."""

    def test_cada_classe_diz_tudo_o_que_se_aprende_ate_o_nivel_8(self):
        p = estrada.para_ver({**estrada.nova(), "nivel": 8}, "aprendiz")
        self.assertEqual(len(p["caminhos"]), 5)
        for c in p["caminhos"]:
            self.assertEqual({x["id"] for x in c["aprende"] if x["id"]}, {h for d, _, h in estrada.ESTRADAS[c["id"]]["aprende"] if d == "normal"})
            self.assertEqual([x["nivel"] for x in c["aprende"]], sorted(x["nivel"] for x in c["aprende"]))
            self.assertTrue(all(x["nome"] and x["faz"] and "{" not in x["faz"] for x in c["aprende"]))
            self.assertIn("35 pontos", c["nivel"])

    def test_o_que_vem_depois_do_comum_continua_escondido(self):
        p = json.dumps(estrada.para_ver({**estrada.nova(), "nivel": 8}, "aprendiz"), ensure_ascii=False)
        for f in estrada.ESTRADAS.values():
            for d, _, h in f["aprende"]:
                if d != "normal":
                    self.assertNotIn(HABILIDADES[h].nome, p)
            self.assertNotIn(f["escolheu"], p)
        self.assertNotRegex(p, r"(?i)incomum|abates|interrompeu")

    def test_toda_arte_do_nivel_1_funciona_com_a_arma_que_se_recebe(self):
        from cardinal.combate import _aplicavel
        for c, f in estrada.ESTRADAS.items():
            e = {**estrada.nova(), "degrau": "normal"}
            for d, n, h in f["aprende"]:
                if d == "normal":
                    self.assertTrue(_aplicavel(HABILIDADES[h], estrada.arma(e, c), 0.0), f"{c}: {h} não funciona na classe comum")

    def test_a_couraca_nao_estraga_a_muralha(self):
        g = Jogo()
        g.s.normal_de_teste = ("guardiao", 8)
        t, _, v = g.novo("aprendiz")
        viva, j = g.s.zonas_compartilhadas["campo_aberto"]["viva"], g.j(v)
        viva._efeito(j, HABILIDADES["muralha"], None)                 # 60% por 5 s
        agora = viva.t
        viva.t = agora + 1.0
        viva._efeito(j, HABILIDADES["couraca_de_ferro"], None)        # 40% por 6 s, até agora + 7
        self.assertEqual(j.defesa_vale, 0.6)
        viva.t = agora + 5.5                                          # a Muralha acabou; a Couraça ainda vale
        j.hp = j.vida
        c = viva.criaturas[0]
        viva._sofrer(c, j, 10.0, "comum")
        self.assertAlmostEqual(j.vida - j.hp, 10.0 * 0.6 / j.cb.aguenta)
        viva.t = agora + 7.5
        j.hp = j.vida
        viva._sofrer(c, j, 10.0, "comum")
        self.assertAlmostEqual(j.vida - j.hp, 10.0 / j.cb.aguenta)


class TestJeitosDeCrescer(unittest.TestCase):
    """O autor, 31/12/2026: a sugestão era sempre principal e Vitalidade; com efeitos secundários, mais de um jeito vale."""

    def test_cada_classe_tem_pelo_menos_dois_e_todos_usam_todos_os_pontos(self):
        for c in ("aprendiz", *estrada.ESTRADAS):
            e = quem("aprendiz" if c == "aprendiz" else "normal", 8)
            oferecidos = at.jeitos(e, c)
            self.assertGreaterEqual(len(oferecidos), 2, c)
            self.assertEqual(len({json.dumps(j["pontos"], sort_keys=True) for j in oferecidos}), len(oferecidos), c)
            for j in oferecidos:
                self.assertEqual(sum(j["pontos"].values()), at.livres(e))
                self.assertTrue(j["nome"] and j["ganha"] and j["perde"])

    def test_subindo_de_nivel_em_nivel_se_chega_a_mesma_divisao(self):
        for jeito in ("resistente", "agil", "engenhoso", "feroz"):
            e = quem("normal", 1)
            for nivel in range(1, 9):
                e["nivel"] = nivel
                at.por(e, at.sugerir(e, "guerreiro", jeito))
            de_uma_vez = at.sugerir(quem("normal", 8), "guerreiro", jeito)
            for k in at.NOMES:
                self.assertLessEqual(abs(at.postos(e, k) - de_uma_vez.get(k, 0)), 1, (jeito, k))

    def test_a_janela_reconhece_o_jeito_de_quem_ja_cresceu(self):
        e = quem("normal", 4)
        self.assertFalse(any(j["seu"] for j in at.jeitos(e, "sacerdotisa")))
        at.por(e, at.sugerir(e, "sacerdotisa", "engenhoso"))
        self.assertEqual([j["id"] for j in at.jeitos(e, "sacerdotisa") if j["seu"]], ["engenhoso"])

    def test_o_efeito_forte_e_de_quem_escolhe_o_atributo_em_segundo(self):
        e = quem("normal", 8, destreza=30, inteligencia=30)
        self.assertEqual(at.dons(e, "cacador", 100.0)["mao"], 1.0)                   # o principal dele já dá o golpe
        self.assertAlmostEqual(at.dons(e, "guerreiro", 100.0)["mao"], 1.24)
        self.assertAlmostEqual(at.dons(e, "mago", 100.0)["artes"], 1.09)
        self.assertAlmostEqual(at.dons(e, "guerreiro", 100.0)["artes"], 1.30)

    def test_a_destreza_apressa_o_golpe_comum_e_nao_nas_lutas_da_regra_velha(self):
        g = Jogo()
        g.s.normal_de_teste = ("guerreiro", 8)
        t, _, v = g.novo("aprendiz")
        viva, j = g.s.zonas_compartilhadas["campo_aberto"]["viva"], g.j(v)
        j.cb.mao = 1.25
        self.assertAlmostEqual(viva._depressa(j), 1.25)
        viva._sempre_velha = True
        self.assertAlmostEqual(viva._depressa(j), 1.0)

    def test_poucos_pontos_de_destreza_ja_apressam_o_golpe(self):
        """A zona anda em passos de 0,05 s: o que sobra de um intervalo tem de passar ao seguinte."""
        from cardinal.zona_viva import PASSO
        g = Jogo()
        g.s.normal_de_teste = ("guerreiro", 8)
        _, _, v = g.novo("aprendiz")
        viva, j = g.s.zonas_compartilhadas["campo_aberto"]["viva"], g.j(v)
        for pontos in (0, 1, 3, 10):
            j.cb.mao = 1.0 + at.RITMO * pontos
            viva.t = 0.0
            j.prox_auto, golpes = 0.0, 0
            for k in range(round(600 / PASSO)):
                viva.t = k * PASSO
                if viva.t >= j.prox_auto:
                    j.prox_auto = viva._desde(j) + 2.0 / viva._depressa(j)
                    golpes += 1
            self.assertAlmostEqual(golpes / 300.0, j.cb.mao, delta=0.006)

    def test_dois_jeitos_iguais_nao_aparecem_duas_vezes(self):
        e = quem("normal", 8)
        at.por(e, at.sugerir(e, "mago"))
        e["atributos"]["postos"]["vitalidade"] -= 1
        pontos = [json.dumps(j["pontos"], sort_keys=True) for j in at.jeitos(e, "mago")]
        self.assertEqual(len(pontos), len(set(pontos)))
