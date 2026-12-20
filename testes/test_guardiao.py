"""O primeiro Guardião: a preparação de todos, as três fases numa tentativa só, o outro fim e o que fica na pedra."""
import json
import math
import tempfile
import unittest

from cardinal import guardiao as gd
from cardinal import historia, obras, silencio as si
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from cardinal.terreno import da_zona
from testes.test_combate_classico import cb_de
from testes.test_divida import Jogo
from testes.test_obras import crua

TOTAL = 9000.0


def salao(n=1, fase=1, mundo=None, **k):
    """Medido para cinco, com a vida inteira em TOTAL."""
    z = si.Silencio(5, {"fim": "", "comeco": fase} if mundo is None else mundo, lambda p, v: None, lambda p, e: {}, grupo_de=lambda p: "g", por_lugar=TOTAL / 5, **k)
    for i in range(n):
        z.entrar(f"p{i}", cb_de("guerreiro"))
        por(z, f"p{i}", (i * 1.5 - 2.0, 24.0))
    return z


def por(z, pid, onde):
    j = z.jogadores[pid]
    j.pos = j.desejado = tuple(onde)
    z._antes.pop(pid, None)
    j.hp = 100.0
    return j


def andar(z, pid, v, segundos, ate=None):
    """Anda de um lado para o outro a `v` m/s, mandando posições dez vezes por segundo."""
    j, t, lado = z.jogadores[pid], z.t, 1
    while z.t < t + segundos:
        x = j.desejado[0] + lado * v * 0.1
        if abs(x) > 8:
            lado = -lado
        j.desejado = (x, j.desejado[1])
        z.avancar(z.t + 0.1)


def tipos(z, oque=None):
    return [e for e in z.eventos if e["tipo"] == oque] if oque else [e["tipo"] for e in z.eventos]


class TestPlanta(unittest.TestCase):
    def test_tudo_se_alcanca(self):
        t = si.terreno_da_planta()
        for p in (si.SAIDA, si.TRONO, *si.CORRENTES.values()):
            self.assertIsNotNone(t.caminho(si.CHEGADA, t.livre_perto(p, 1.0)), p)
        for a in si.ABRIGOS:
            self.assertFalse(t.livre(a))

    def test_a_pedreira_se_alcanca(self):
        t = da_zona("campo_aberto")
        self.assertTrue(t.livre(gd.PEDREIRA) and t.livre(gd.DIANTE))
        self.assertIsNotNone(t.caminho((312.0, -543.0), gd.PEDREIRA))


class TestBarulho(unittest.TestCase):
    def test_andar_de_leve_nao_soa_e_correr_sim(self):
        z = salao()
        andar(z, "p0", 2.8, 4.0)
        self.assertLess(z.barulho["p0"], si.OUVE)
        self.assertEqual(z.ele.estado, "ociosa")
        andar(z, "p0", 6.8, 3.0)
        self.assertGreater(max(z.barulho["p0"], z.agito["p0"]), 10)
        self.assertEqual(z.ele.estado, "combate")

    def test_ele_caca_o_mais_barulhento_e_esquece_quem_cala(self):
        z = salao(2)
        z.soar(z.jogadores["p1"], 90)
        z.avancar(0.3)
        self.assertEqual(z.ele.alvo, "p1")
        z.soar(z.jogadores["p0"], 100)
        z.avancar(0.5)
        self.assertEqual(z.ele.alvo, "p0")
        por(z, "p0", (-15, 18)), por(z, "p1", (15, 18))
        z.batida_em = math.inf
        z.ele.pos = (0.0, 50.0)                               # longe: de perto ele acha pelo tato, sem precisar ouvir
        visto = []
        for _ in range(12):
            z.avancar(z.t + 0.5)
            visto.append(z.ele.alvo)
        self.assertIn(None, visto)

    def test_a_corrente_o_leva(self):
        z = salao(2)
        z.soar(z.jogadores["p0"], 60)
        z.avancar(0.2)
        j = por(z, "p1", (-16.0, 28.0))
        z.usar(j, "corrente1")
        z.soar(z.jogadores["p0"], 90)
        z.avancar(z.t + 1.0)
        self.assertEqual(z.rastro["pos"], si.CORRENTES["corrente1"])
        z.usar(j, "corrente1")
        self.assertIn("balança", z.eventos[-1]["motivo"])

    def test_so_a_batida_o_abre(self):
        z = salao(2)
        tirado = []
        z.ao_ferir = lambda p, v: tirado.append(v)
        z._acordar()
        z.avancar(0.1)
        z.ele.alvo = "p0"
        for pid in ("p0", "p1"):
            z._ferir(z.jogadores[pid], z.ele, 100.0, "x")
        z.batida_ate = z.t + 5
        z._ferir(z.jogadores["p0"], z.ele, 100.0, "x")
        self.assertEqual([round(x) for x in tirado], [20, 60, 150])


class TestFases(unittest.TestCase):
    def test_cada_salao_tem_a_sua_vida_e_enquanto_ele_muda_nada_entra(self):
        mundo = {"fim": ""}
        a, b = salao(mundo=mundo), salao(mundo=mundo)
        for z in (a, b):
            z._acordar()
            z.avancar(0.1)
        a.batida_ate = 10
        a._ferir(a.jogadores["p0"], a.ele, TOTAL * 0.23, "x")        # x1,5 = pouco mais de um terço
        a.avancar(0.3), b.avancar(0.3)
        self.assertEqual((a.fase, b.fase, b.vida), (2, 1, TOTAL))
        self.assertEqual(len(tipos(a, "fase")), 1)
        vida = a.vida
        a._ferir(a.jogadores["p0"], a.ele, 500.0, "x")
        self.assertEqual(a.vida, vida)

    def test_se_todos_caem_ele_volta_inteiro(self):
        chegou = []
        z = salao(ao_chegar_a=lambda resta, acabou: chegou.append((round(resta, 2), acabou)))
        z._acordar()
        z.batida_ate = 10
        z._ferir(z.jogadores["p0"], z.ele, TOTAL * 0.5, "x")           # x1,5 = três quartos
        z.avancar(z.t + 0.1)
        self.assertEqual((z.fase, chegou), (3, [(0.25, False)]))
        z.abrigos[2] = False
        por(z, "p0", (0, 0))
        z.avancar(z.t + 4)
        self.assertEqual((z.ele.estado, z.vida, z.fase, z.abrigos), ("ociosa", TOTAL, 1, [True] * 6))
        self.assertEqual(chegou[-1], (0.25, True))

    def test_quem_entra_antes_de_a_passagem_fechar_aumenta_a_vida_e_nao_cura(self):
        z = si.Silencio(5, {"fim": "", "ensaio": 0}, lambda p, v: None, lambda p, e: {}, por_lugar=100.0)
        self.assertEqual(z.vida, 1000.0)
        z.vida = 500.0
        z._medir_para(20)
        self.assertEqual((z.vida, z.vida_total), (1000.0, 2000.0))

    def test_so_tem_parte_quem_fez_alguma_coisa(self):
        z = salao(3)
        quem = []
        z.ao_vencer = lambda p, e: quem.extend(p) or {}
        z._acordar()
        z.usar(por(z, "p1", si.CORRENTES["corrente1"]), "corrente1")
        z.batida_ate = 10
        z._ferir(z.jogadores["p0"], z.ele, 1e9, "x")
        self.assertEqual(quem, ["p0", "p1"])

    def test_a_passagem_se_fecha_para_quem_esta_fora(self):
        z = salao(2)
        z._acordar()
        z.acordou_em = z.t - si.FECHA_EM                              # o assalto teve o seu tempo de entrar
        j = por(z, "p1", (0, 8))
        j.desejado = (0, 20)
        z.avancar(z.t + 2)
        self.assertLess(j.pos[1], si.PASSAGEM)
        z = salao(2)
        z._acordar()
        j = por(z, "p1", (0, 12.5))
        j.desejado = (0, 16)
        z.avancar(z.t + 2)
        self.assertGreater(j.pos[1], si.PASSAGEM)

    def test_quem_cala_respira_e_quem_nao_cala_apanha(self):
        z = salao(2, fase=2)
        z._acordar()
        por(z, "p0", (-15, 18)).hp = 50.0
        por(z, "p1", (15, 18))
        z.batida_em = 999
        z.pedido_em = z.t + 0.1
        z.avancar(z.t + si.AVISO_DO_PEDIDO + 0.5)
        z.soar(z.jogadores["p1"], 80)
        z.avancar(z.t + si.PEDIDO_DURA)
        self.assertEqual(z.jogadores["p0"].hp, 65.0)
        self.assertLess(z.jogadores["p1"].hp, 75.0)
        self.assertEqual(sum(e["golpe"] == "pedido" for e in tipos(z, "acertou")), 1)         # uma vez só

    def test_a_sala_repete_a_habilidade(self):
        z = salao(fase=2)
        z._acordar()
        por(z, "p0", (0, 31.5))
        z.aplicar("p0", {"tipo": "habilidade", "id": "golpe_firme", "alvo": si.ELE})
        self.assertIn("eco", [p["tipo"] for p in z.pancadas])

    def test_na_terceira_ele_procura_quem_esta_quieto(self):
        z = salao(2, fase=3)
        z._acordar()
        z.grito_em = math.inf
        for _ in range(30):
            z.soar(z.jogadores["p0"], 60)
            z.avancar(z.t + 0.2)
        self.assertEqual(z.ele.alvo, "p1")

    def test_so_a_pedra_segura_o_grito_e_ela_cai(self):
        z = salao(2, fase=3)
        z._acordar()
        z.ele.pos = (0.0, 34.0)
        por(z, "p0", (-16.5, 36.3))                                   # atrás da pedra do oeste
        por(z, "p1", (0.0, 48.0))
        z._gritar(z.ele, z.no_salao())
        self.assertEqual(z.jogadores["p0"].hp, 100.0)
        self.assertLess(z.jogadores["p1"].hp, 60.0)
        self.assertEqual(z.abrigos, [True, True, False, True, True, True])
        z._gritar(z.ele, z.no_salao())
        self.assertLess(z.jogadores["p0"].hp, 60.0)                   # a pedra já caiu

    def test_atras_da_pedra(self):
        self.assertTrue(si.atras_da_pedra((0, 0), (0, 10), (0, 5)))
        self.assertFalse(si.atras_da_pedra((0, 0), (0, 3), (0, 5)))
        self.assertFalse(si.atras_da_pedra((0, 0), (10, 10), (0, 5)))

    def test_ninguem_o_atordoa(self):
        z = salao()
        z._acordar()
        por(z, "p0", (0, 25))
        z.aplicar("p0", {"tipo": "habilidade", "id": "investida", "alvo": si.ELE})
        self.assertLessEqual(z.ele.atordoada_ate, z.t)
        self.assertGreater(z.jogadores["p0"].salto, 0)

    def test_sacar_a_espada_volta_a_luta(self):
        z = salao()
        z._acordar()
        z.aplicar("p0", {"tipo": "arma", "guardada": True})
        self.assertIsNone(z.jogadores["p0"].engajado)
        z.aplicar("p0", {"tipo": "arma", "guardada": False})
        self.assertEqual(z.jogadores["p0"].engajado, si.ELE)

    def test_textos(self):
        textos = [historia.GUARDIAO_BATIDA, historia.GUARDIAO_GRITO, historia.GUARDIAO_PESO, historia.GUARDIAO_RECOLHE, historia.GUARDIAO_CAIU, historia.GUARDIAO_EM_PAZ, historia.GUARDIAO_ECO, historia.NOTICIA_GUARDIAO_CAIU,
                  historia.NOTICIA_GUARDIAO_PAZ, historia.NOTICIA_BLOCO_SUBIU, historia.PEDREIRA_PARADA, historia.PEDREIRA_PRONTA, historia.PEDREIRA_ABERTA, historia.PEDREIRA_DEPOIS,
                  *historia.GUARDIAO_ACORDA, *historia.GUARDIAO_FASES, *historia.GUARDIAO_PEDE, *historia.GUARDIAO_CALA, *historia.NOTICIA_FASE, *historia.PEDREIRA_ELO]
        for x in textos:
            self.assertFalse(any(c.isdigit() for c in x), x)
            self.assertFalse(any(p in x.lower() for p in ("juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro", "sorte")), x)


class TestOPeso(unittest.TestCase):
    def com_peso(self, n, tamanho, lugares):
        z = salao(n, mundo={"fim": "", "ensaio": tamanho})
        z._acordar()
        z.batida_em, z.ele.proximo_ataque, z._chuva_em, z.peso_em = math.inf, math.inf, math.inf, z.t
        z.avancar(0.2)
        for i in range(n):
            por(z, f"p{i}", si.PESOS[lugares[i]])
        z.avancar(z.t + si.AVISO_DO_PESO + 0.3)
        return z

    def test_muita_gente_segura_o_teto(self):
        z = self.com_peso(18, 40, [i % 3 for i in range(18)])
        self.assertEqual([e["seguraram"] for e in tipos(z, "peso_caiu")], [True])
        self.assertEqual(len(z.no_salao()), 18)

    def test_quatro_pessoas_nao_seguram(self):
        z = self.com_peso(4, 40, [0, 1, 2, 0])
        self.assertEqual([e["seguraram"] for e in tipos(z, "peso_caiu")], [False])
        self.assertEqual(len(z.no_salao()), 0)

    def test_no_ensaio_de_quatro_elas_bastam(self):
        z = self.com_peso(4, 4, [0, 1, 2, 0])
        self.assertEqual([e["seguraram"] for e in tipos(z, "peso_caiu")], [True])

    def test_a_luta_se_mede_por_quem_desce_de_dez_a_quarenta(self):
        z = salao(25, mundo={"fim": "", "ensaio": 0})
        z.avancar(0.1)
        self.assertEqual((z.tamanho, z.maos), (25, 4))
        z._acordar()
        z.avancar(z.t + si.FECHA_EM + 0.2)
        for i in range(20):
            z.jogadores.pop(f"p{i}")                                             # quem cai, ou some, não alivia os outros
        z.avancar(z.t + 0.2)
        self.assertEqual((z.tamanho, z.maos), (25, 4))
        self.assertEqual(salao(2, mundo={"fim": "", "ensaio": 0}).tamanho, si.MENOR)

    def test_o_retrato_conta_as_maos(self):
        z = salao(2, mundo={"fim": "", "ensaio": 40})
        z._acordar()
        z.peso_em = z.t
        z.avancar(0.2)
        por(z, "p0", si.PESOS[1])
        p = z.retrato("p0")["guardiao"]["peso"]
        self.assertEqual((p["precisa"], [x["ha"] for x in p["lugares"]]), (6, [0, 1, 0]))


class TestOOutroFim(unittest.TestCase):
    def calados(self, n, fase=2):
        z = salao(n, fase)
        fins = []
        z.ao_vencer = lambda p, e: fins.append(e) or {}
        for i in range(n):
            por(z, f"p{i}", (i * 1.5 - 2.0, 21.0)).embainhada = True
        z.avancar(si.PAZ_SEGUNDOS + 5)
        return z, fins

    def test_tres_pessoas_caladas_na_segunda_fase(self):
        z, fins = self.calados(3)
        self.assertEqual(fins, [True])
        self.assertEqual(sum(e["tipo"] == "guardiao_fala" and e["oque"] == "cala" for e in z.eventos), 3)
        self.assertGreater(z.vida, 0)

    def test_quem_ja_agiu_nesta_tentativa_nao_cala_ninguem(self):
        z = salao(3, 2)
        fins = []
        z.ao_vencer = lambda p, e: fins.append(e) or {}
        for i in range(3):
            por(z, f"p{i}", (i * 1.5 - 2.0, 21.0)).embainhada = True
        z.agiram.add("p1")                                         # ferir, curar ou puxar uma corrente: qualquer ação conta
        z.avancar(si.PAZ_SEGUNDOS + 5)
        self.assertEqual(fins, [])

    def test_quem_lutou_na_fase_um_pode_calar_na_dois(self):
        z = salao(3, 1)
        fins = []
        z.ao_vencer = lambda p, e: fins.append(e) or {}
        parado = z.ele.estado
        z.agiram.update({"p0", "p1", "p2"})                        # todos agiram na fase um
        z.vida = z.vida_total * 0.6                                # o mundo tirou o primeiro terço
        z.ele.estado = "combate"
        z.avancar(0.5)
        self.assertEqual(z.fase, 2)
        self.assertEqual(z.agiram, set())                          # a fase nova recomeça a conta
        z.ele.estado = parado
        for i in range(3):
            por(z, f"p{i}", (i * 1.5 - 2.0, 21.0)).embainhada = True
        z.avancar(si.TROCA_DE_FASE + si.PAZ_SEGUNDOS + 5)
        self.assertEqual(fins, [True])

    def test_perto_demais_ou_longe_demais_nao_vale(self):
        for z_do_grupo in (30.0, 5.0):                              # ele fica em z = 34
            z = salao(3, 2)
            fins = []
            z.ao_vencer = lambda p, e: fins.append(e) or {}
            for i in range(3):
                por(z, f"p{i}", (i * 1.5 - 2.0, z_do_grupo)).embainhada = True
            z.avancar(si.PAZ_SEGUNDOS + 5)
            self.assertEqual(fins, [], z_do_grupo)

    def test_nao_vale_com_menos_gente_nem_nas_outras_fases(self):
        for n, fase in ((2, 2), (3, 1), (3, 3)):
            self.assertEqual(self.calados(n, fase)[1], [], (n, fase))

    def test_um_barulho_e_recomeca(self):
        z = salao(3, 2)
        for i in range(3):
            por(z, f"p{i}", (i * 1.5 - 2.0, 21.0)).embainhada = True
        z.avancar(50)
        z._calados_desde = z.t - 50
        z.soar(z.jogadores["p0"], 40)
        z.avancar(z.t + 0.1)
        self.assertEqual(z._calados_desde, -1.0)

    def test_nada_que_sai_do_servidor_o_denuncia(self):
        z = salao(3, 2)
        self.assertNotIn("paz", json.dumps(z.retrato("p0"), ensure_ascii=False).replace("em_paz", "") + json.dumps(si.planta_publica()))


class TestPreparacao(unittest.TestCase):
    def diante(self, g):
        t, zid, v = g.novo()
        g.por(v, gd.PEDREIRA)
        return t, zid, v

    def test_do_bloco_parado_ao_bloco_no_alto(self):
        g = Jogo()
        g.s._do_guardiao["ensaio"] = 1                              # um ensaio: a preparação de uma pessoa
        t, zid, v = self.diante(g)
        self.assertEqual(g.s.pedreira(t, zid)["estado"], "parada")
        with self.assertRaisesRegex(ErroDoServico, "tapa a descida"):
            g.s.entrar_na_zona(t, "fundo")
        for i in range(4):
            v.obras.append(obras.completar({**crua(nota=60), "id": i + 1, "autor": v.pid}, "normal"))
        v.obras.append(obras.completar({**crua(nota=20), "id": 9, "autor": v.pid}, "normal"))
        with self.assertRaisesRegex(ErroDoServico, "nota 50"):
            g.s.pedreira(t, zid, "elo", 9)
        for torto in (None, [], True, "1", 77):
            with self.assertRaises(ErroDoServico):
                g.s.pedreira(t, zid, "elo", torto)
        g.s.empunhar(t, 4)
        with self.assertRaisesRegex(ErroDoServico, "na sua mão"):
            g.s.pedreira(t, zid, "elo", 4)
        g.s.empunhar(t, 0)
        for i in range(3):
            r = g.s.pedreira(t, zid, "elo", i + 1)
        self.assertEqual([x["pronto"] for x in r["trabalhos"]], [True, False, False])
        with self.assertRaisesRegex(ErroDoServico, "inteira"):
            g.s.pedreira(t, zid, "elo", 4)
        caravana = g.s.zonas_compartilhadas["campo_aberto"]["caravana"]
        for dia in (1, 2):
            g.s.ciclo.dia += 1
            with g.s.trava:
                caravana.ao_chegar("vila", 1.0, [v.pid])
        self.assertEqual(g.s._do_guardiao["ferro"], 2)
        g.s.ciclo.mundo.saberes.update(a=1, b=1, c=1, d=2)
        n = len(g.s.eventos)
        g.s.contar_pessoas()
        self.assertEqual((g.s._do_guardiao["estado"], g.s.eventos[-1]["texto"], len(g.s.eventos)), ("acordado", historia.NOTICIA_BLOCO_SUBIU, n + 1))
        r = g.s.entrar_na_zona(t, "fundo")
        self.assertEqual((r["zona"], r["planta"]["tipo"]), ("fundo", "fundo"))
        r = g.s.entrar_na_zona(t, "campo_aberto")
        self.assertEqual(tuple(r["retrato"]["jogador"]["pos"]), gd.DIANTE)

    def test_no_oficial_o_bloco_espera_o_andar_de_baixo(self):
        g = {**gd.novo(), "elos": 999, "ferro": 99}
        self.assertFalse(gd.conferir(g, dict.fromkeys("abcdefg", 1), 3, True))
        self.assertEqual(g["estado"], "pronta")
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            b.tornar_oficial()
            s = Servico(semente=3, dias=5, n_jogadores=8, banco=b)
            with self.assertRaises(ErroDoServico):
                s.acordar_guardiao(1)
            b.fechar()

    def test_as_metas_seguem_as_pessoas(self):
        self.assertEqual(gd.metas(1), {"elos": 30, "ferro": 4, "saber": 6})          # nunca menos do que o menor assalto daria
        self.assertEqual(gd.metas(1, 1), {"elos": 3, "ferro": 2, "saber": 4})
        self.assertEqual(gd.metas(10 ** 6), {"elos": 2000, "ferro": 30, "saber": 7})

    def test_ninguem_faz_a_corrente_sozinho(self):
        g = gd.novo()
        limite = gd.elos_por_pessoa(g)
        self.assertEqual(limite, 3)
        peca = lambda i: {"id": i, "trincou": False, "nota": 60, "nome": "", "autor": "a"}
        for i in range(limite):
            gd.por_elo(g, "a", peca(i + 1), 0)
        with self.assertRaisesRegex(gd.ErroDaPedreira, "outras mãos"):
            gd.por_elo(g, "a", peca(99), 0)
        gd.por_elo(g, "b", peca(1), 0)
        self.assertEqual(g["elos"], limite + 1)

    def test_o_mundo_lembra_ate_onde_se_chegou(self):
        g = gd.novo()
        gd.acordar(g, 1)
        self.assertEqual([gd.chegar_a(g, *x) for x in ((0.9, True), (0.6, False), (0.5, True), (0.65, False), (0.2, False), (0.1, True))], [0, 2, 0, 0, 3, 0])
        self.assertEqual((g["resta"], g["tentativas"]), (0.1, 3))
        self.assertEqual(gd.completar({"estado": "parada"})["ensaio"], 0)
        json.dumps(g)

    def test_quem_desce_encontra_os_outros_no_mesmo_salao(self):
        g = Jogo()
        g.s.acordar_guardiao(1)
        onde = []
        for _ in range(3):
            t, _, v = self.diante(g)
            onde.append(g.s.zonas_vivas[g.s.entrar_na_zona(t, "fundo")["zona_viva"]]["zona"])
        self.assertEqual(len(set(onde)), 1)
        z = g.s.zonas_compartilhadas[onde[0]]["viva"]
        self.assertEqual((z.tamanho, z.maos), (10, 2))                           # três desceram: a luta é a de dez
        z._acordar()                                                             # quem chega com a luta começada abre outro salão
        t, _, v = self.diante(g)
        outro = g.s.zonas_vivas[g.s.entrar_na_zona(t, "fundo")["zona_viva"]]["zona"]
        self.assertNotEqual(outro, onde[0])
        self.assertIs(g.s.zonas_compartilhadas[outro]["viva"].mundo, z.mundo)

    def test_cair_muda_o_mundo_uma_vez_e_o_resto_e_eco(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Jogo(banco=b)
            t, zid, v = self.diante(g)
            g.s.acordar_guardiao(3)
            zid = g.s.entrar_na_zona(t, "fundo")["zona_viva"]
            z = g.s.zonas_compartilhadas[g.s.zonas_vivas[zid]["zona"]]["viva"]
            self.assertIs(z.mundo, g.s.ciclo.mundo.guardiao)
            abriu, zabriu, w = self.diante(g)
            gd.ajudar(g.s.ciclo.mundo.guardiao, w.pid)
            por(z, v.pid, (0, 31))
            z._acordar()
            z.exausto_ate = z.t + 5
            n = len(g.s.eventos)
            with g.s.trava:
                z._ferir(z.jogadores[v.pid], z.ele, 1e9, "x")
            mundo = g.s.ciclo.mundo.guardiao
            self.assertEqual((mundo["estado"], mundo["fim"], mundo["resta"], mundo["venceram"]), ("vencido", "luta", 0.0, [v.pid]))
            self.assertEqual([e["texto"] for e in g.s.eventos[n:]], [historia.NOTICIA_GUARDIAO_CAIU])
            zid = g.s.entrar_na_zona(t, "campo_aberto")["zona_viva"]
            g.por(v, gd.PEDREIRA)
            self.assertTrue(g.s.pedreira(t, zid)["receber"])
            r = g.s.pedreira(t, zid, "receber")
            self.assertEqual(v.inventario, [gd.PREMIO])
            self.assertFalse(r["receber"])
            with self.assertRaises(ErroDoServico):
                g.s.pedreira(t, zid, "receber")
            self.assertEqual(r["venceram"], [])
            r = g.s.pedreira(t, zid, "nome")
            self.assertEqual((r["venceram"], r["nomes"]), ([v.apelido], []))
            self.assertEqual(g.s.pedreira(t, zid, "nome")["venceram"], [])
            moedas = w.moedas                                        # quem só abriu o caminho: moedas e o nome, sem a lasca
            g.s.pedreira(abriu, zabriu, "receber")
            self.assertEqual((w.inventario, w.moedas - moedas), ([], gd.MOEDAS_DE_QUEM_AJUDOU))
            self.assertEqual(g.s.pedreira(abriu, zabriu, "nome")["nomes"], [w.apelido])
            g.s.salvar(com_mundo=True)
            s2 = Servico(semente=3, dias=5, n_jogadores=8, banco=b)
            self.assertEqual(s2.ciclo.mundo.guardiao["fim"], "luta")
            zid = g.s.entrar_na_zona(t, "fundo")["zona_viva"]
            eco = g.s.zonas_compartilhadas[g.s.zonas_vivas[zid]["zona"]]["viva"]
            self.assertTrue(eco.eco and eco.vida > 0 and not eco.vencida)
            b.fechar()

    def test_o_fim_de_um_grupo_acaba_a_luta_dos_outros(self):
        mundo = {"fim": ""}
        a, b = salao(mundo=mundo), salao(mundo=mundo)
        feitos = []
        b.ao_vencer = lambda p, e: feitos.append(p) or {}
        b._acordar()
        b.fizeram.add("p0")
        mundo["fim"] = "luta"
        a.avancar(0.1), b.avancar(0.1)
        self.assertTrue(a.vencida and b.vencida)
        self.assertEqual((feitos, tipos(b, "guardiao_vencido")[0]["texto"]), ([], historia.GUARDIAO_DE_OUTROS))

    def test_so_os_do_teste_nao_contam_como_pessoas(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            b.salvar_personagens({"a": {"observa": "teste"}, "b": {"observa": ""}, "c": {"observa": "gente"}})
            self.assertEqual((b.quantos_jogaram(0), b.quantos_jogaram(9e12)), (2, 0))
            b.fechar()


class TestCompanheiros(unittest.TestCase):
    def test_um_grupo_de_companheiros_luta_de_verdade(self):
        from estudos import guardiao as estudo
        for fase in (1, 2, 3):
            segundos, tirado, _ = estudo.tentar(fase, 4, 0.9, 11, limite=60.0, tamanho=4)
            self.assertGreater(segundos, 20.0)
            self.assertGreater(tirado, 150.0)


if __name__ == "__main__":
    unittest.main()
