"""O Depósito do Rei Golem: a planta, as portas, as placas, o capataz e o outro jeito."""
import math
import unittest

from cardinal import masmorra as mm
from cardinal.historia import MASMORRA_EM_PAZ, MASMORRA_VENCIDA, NOTICIA_EM_PAZ, NOTICIA_VENCIDA
from cardinal.masmorra import COLUNAS, GONGO, PLACAS, PORTAS, POSTOS, REI, Masmorra
from cardinal.servico import ErroDoServico, Servico
from cardinal.terreno import da_zona
from cardinal.vestigios import VESTIGIOS
from testes.test_combate_classico import cb_de


def nova(n=1, **k):
    z = Masmorra(7, lambda c, pids: {p: {"xp": 1.0, "drops": []} for p in pids}, grupo_de=lambda p: "g", **k)
    for i in range(n):
        z.entrar(f"p{i}", cb_de("guerreiro"))
    return z


def por(z, pid, onde):
    j = z.jogadores[pid]
    j.pos = j.desejado = tuple(onde)
    return j


def tipos(z):
    return [e["tipo"] for e in z.eventos]


class TestPlanta(unittest.TestCase):
    def test_tudo_que_importa_se_alcanca_a_pe(self):
        t = mm.terreno_da_planta()
        for onde in [mm.CHEGADA, mm.SAIDA, mm.FUNDO, *(p for _, p in POSTOS.values()), *(v.pos for v in VESTIGIOS if v.zona == "dungeon")]:
            perto = t.livre_perto(onde, 1.5)
            self.assertIsNotNone(perto, onde)
            self.assertIsNotNone(t.caminho(mm.CHEGADA, perto) if perto != mm.CHEGADA else perto, onde)
        for onde in (*PLACAS.values(), GONGO, *COLUNAS):
            self.assertFalse(t.livre(onde))
            self.assertIsNotNone(t.livre_perto(onde, mm.ALCANCE_DE_USAR - 0.5), onde)

    def test_a_boca_fica_em_chao_livre_do_campo(self):
        t = da_zona("campo_aberto")
        for onde in (mm.BOCA, mm.DIANTE_DA_BOCA):
            self.assertTrue(t.livre(onde))
        self.assertIsNotNone(t.caminho((0.0, 0.0), mm.BOCA))


class TestMasmorra(unittest.TestCase):
    def test_porta_segura_ate_os_tres_cairem(self):
        z = nova()
        por(z, "p0", (0.0, 37.0))
        for c in mm.DA_SALA_DO_MINERIO:
            z.criatura(c).atordoada_ate = 1e9
            z.criatura(c).pos = z.criatura(c).destino = (-11.0, 17.0)
        z.aplicar("p0", {"tipo": "posicao", "x": 0.0, "z": 45.0})
        z.avancar(3.0)
        self.assertLess(z.jogadores["p0"].pos[1], PORTAS["minerio"])
        for c in mm.DA_SALA_DO_MINERIO:
            z._ferir(z.jogadores["p0"], z.criatura(c), 1e6, "x")
        self.assertTrue(z.portas["minerio"])
        z.aplicar("p0", {"tipo": "posicao", "x": 0.0, "z": 43.0})
        z.avancar(5.0)
        self.assertGreater(z.jogadores["p0"].pos[1], PORTAS["minerio"])

    def test_placas_na_ordem_e_o_erro_chama_companhia(self):
        z = nova()
        z.avancar(0.1)
        z._ferir(z.jogadores["p0"], z.criatura("brasa"), 1e6, "x")
        certa, errada = z.ordem[0], z.ordem[2]
        z.usar(por(z, "p0", (0.0, 45.0)), certa)
        self.assertEqual(tipos(z)[-1], "falhou")                    # de longe não vale
        for palavra, acesas in ((certa, 1), (errada, 0)):
            x, y = PLACAS[palavra]
            z.usar(por(z, "p0", (x, y - 2.0)), palavra)
            self.assertEqual(len(z.acesas), acesas)
        self.assertTrue(z.criatura("brasa").viva)
        for palavra in z.ordem:
            x, y = PLACAS[palavra]
            z.usar(por(z, "p0", (x, y - 2.0)), palavra)
        self.assertTrue(z.portas["medidas"])
        self.assertEqual(sorted(z.ordem), sorted(PLACAS))

    def rei(self, n=1, **k):
        z = nova(n, **k)
        z.portas = {p: True for p in PORTAS}
        z.avancar(0.1)
        return z, z.criatura(REI)

    def test_a_coluna_racha_a_couraca(self):
        z, rei = self.rei()
        j = por(z, "p0", (5.8, 75.0))
        z._provocar(rei, "p0", 1.0)
        v = rei.vida
        z._ferir(j, rei, 10.0, "x")
        self.assertAlmostEqual(v - rei.vida, 10.0 * mm.COURACA)
        z._golpe_especial(rei, j)
        self.assertEqual(len(z.retrato("p0")["masmorra"]["pancadas"]), 1)
        por(z, "p0", (0.0, 70.0))
        hp = j.hp
        z.avancar(z.t + mm.AVISO_DA_PANCADA + 0.1)
        self.assertEqual(j.hp, hp)                                   # quem sai do círculo não apanha
        self.assertEqual(z.colunas.count(False), 1)
        v = rei.vida
        z._ferir(j, rei, 10.0, "x")
        self.assertAlmostEqual(v - rei.vida, 10.0 * mm.RACHADA)

    def test_vida_acompanha_o_tamanho_do_grupo(self):
        vidas = []
        for n in (1, 3):
            z, rei = self.rei(n)
            z._provocar(rei, "p0", 1.0)
            vidas.append(rei.vida_total)
        self.assertAlmostEqual(vidas[1] / vidas[0], 1.0 + 2 * mm.MAIS_VIDA_POR_PESSOA)

    def test_acordar_de_longe_nao_rouba_a_vida_do_grupo(self):
        """O autor, 01/01/2027: a segunda habilidade do mago parecia quase matar. O bicho crescia para três e ficava com a vida de um."""
        for onde in (REI, "t1", "brasa"):
            z = nova(3)
            c, j = z.criatura(onde), z.jogadores["p0"]
            z._ferir(j, c, 20.0, "colher_o_calor")
            self.assertEqual(c.estado, "combate")
            tirou = 20.0 * (mm.COURACA if onde == REI else 1.0)
            self.assertAlmostEqual(c.vida, c.vida_total - tirou, msg=onde)
            self.assertAlmostEqual(c.vida_total, z._vida_de(c) * (1.0 + 2 * mm.MAIS_VIDA_POR_PESSOA))

    def test_quem_chega_no_meio_da_luta_conta(self):
        z = nova(1)
        c = z.criatura("t1")
        z._ferir(z.jogadores["p0"], c, c.vida_total / 2, "x")
        z.entrar("p1", cb_de("guerreiro"))
        z._ferir(z.jogadores["p1"], c, 30.0, "x")
        self.assertAlmostEqual(c.vida_total, z._vida_de(c) * (1.0 + mm.MAIS_VIDA_POR_PESSOA))
        self.assertAlmostEqual(c.vida, 0.5 * c.vida_total - 30.0)            # o golpe de quem chega já vale na vida crescida
        z.sair("p1")
        z._ferir(z.jogadores["p0"], c, 0.0, "x")
        self.assertAlmostEqual(c.vida_total, z._vida_de(c) * (1.0 + mm.MAIS_VIDA_POR_PESSOA))      # sair não o encolhe

    def test_ninguem_de_pe_e_ele_arruma_a_casa(self):
        z, rei = self.rei()
        j = por(z, "p0", (0.0, 80.0))
        z._provocar(rei, "p0", 1.0)
        z.colunas[0], z.chamados = False, 1
        j.hp = 0.1
        z._acertar(rei, j, 1.0, "ataque")
        z.avancar(z.t + 1.0)
        self.assertEqual((z.colunas, z.chamados), ([True] * 4, 0))
        z.avancar(z.t + 10.0)
        self.assertEqual(rei.vida, rei.vida_total)
        self.assertEqual(j.pos, mm.CHEGADA)

    def test_a_coluna_que_caiu_nao_esconde_mais_ninguem(self):
        """O autor, 01/01/2027: atrás da coluna quebrada, quem batia de longe ouvia que havia algo no caminho."""
        z, rei = self.rei()
        for i, (x, y) in enumerate(mm.COLUNAS):
            a, b = (x - 3.0, y), (x + 3.0, y)
            self.assertFalse(z._longe_ve(a, b))
            z._cair_a_pancada({"pos": (x, y), "ate": z.t})
            self.assertFalse(z.colunas[i])
            self.assertTrue(z._longe_ve(a, b))
            self.assertTrue(z.terreno.livre((x, y)))
            for onde, inteira in zip(mm.COLUNAS, z.colunas):                 # as outras continuam a esconder
                self.assertEqual(z.terreno.livre(onde), not inteira)
        mm.por_colunas(z.terreno, [True] * 4)                                # ele as ergue de volta
        self.assertEqual(z.terreno.linhas, mm.terreno_da_planta().linhas)

    def test_o_martelo_da_tela_e_o_que_se_examina(self):
        self.assertEqual(next(v.pos for v in VESTIGIOS if v.id == "martelo"), mm.MARTELO)

    def test_cada_deposito_tem_as_suas_colunas(self):
        um, outro = self.rei()[0], self.rei()[0]
        um._cair_a_pancada({"pos": mm.COLUNAS[0], "ate": um.t})
        self.assertTrue(um.terreno.livre(mm.COLUNAS[0]))
        self.assertFalse(outro.terreno.livre(mm.COLUNAS[0]))

    def test_o_outro_jeito(self):
        vencidas = []
        z, rei = self.rei(ao_vencer=lambda pids, paz: vencidas.append((pids, paz)) or {})
        por(z, "p0", (0.0, 94.0))
        for espera in (0.3, 4.0, 1.5):                               # depressa, devagar demais: ele não reconhece
            z.usar(z.jogadores["p0"], "gongo")
            z.avancar(z.t + espera)
        self.assertEqual(vencidas, [])
        z.avancar(z.t + 5.0)
        z.jogadores["p0"].hp = 100.0
        for _ in range(3):
            z.usar(z.jogadores["p0"], "gongo")
            z.avancar(z.t + 1.5)
        self.assertEqual(vencidas, [(["p0"], True)])
        self.assertFalse(rei.viva)

    def test_o_gongo_nao_serve_para_prender_o_rei(self):
        z, rei = self.rei()
        por(z, "p0", (0.0, 94.0))
        z._provocar(rei, "p0", 1.0)
        z._tocar()
        z.avancar(z.t + 3.0)
        z._tocar()
        self.assertLess(rei.atordoada_ate, z.t)

    def test_textos(self):
        for t in (*MASMORRA_VENCIDA, MASMORRA_EM_PAZ, NOTICIA_VENCIDA, NOTICIA_EM_PAZ, *(v.texto for v in VESTIGIOS if v.zona == "dungeon")):
            self.assertNotRegex(t.lower(), r"\d|sorte|juramentad|\btrincos?\b|velkar|faísca|três batidas|três toques")


class TestContaFechada(unittest.TestCase):
    """O golpe que derruba de vida cheia: aviso, resposta que qualquer um dá, e a primeira vez é lição."""

    def em_luta(self, n=2, vida=.6):
        z = nova(n)
        for p in z.portas:
            z.portas[p] = True
        rei = z.criatura(REI)
        for i in range(n):
            por(z, f"p{i}", (0.0, 80.0))
        z._provocar(rei, "p0", 1.0)
        rei.vida = rei.vida_total * vida
        rei.proximo_ataque = z.t + 99.0
        return z, rei

    def fechar(self, z):
        """Até o teto cair."""
        limite = z.t + 30.0
        while z.conta_ate < 0:
            self.assertLess(z.t, limite, "ele não fechou a conta")
            z.avancar(z.t + .05)
        while z.conta_ate > 0:
            z.avancar(z.t + .05)

    def test_so_vem_ferido_e_com_coluna_de_pe(self):
        z, _ = self.em_luta(vida=.9)
        z.avancar(z.t + 2.0)
        self.assertNotIn("conta", tipos(z))
        z, rei = self.em_luta()
        z.colunas = [False] * 4
        z.avancar(z.t + 2.0)
        self.assertNotIn("conta", tipos(z))
        z.colunas[0] = True
        z.avancar(z.t + .2)
        self.assertIn("conta", tipos(z))
        self.assertGreaterEqual(z.conta_total, mm.AVISO_DA_CONTA)
        self.assertGreaterEqual(rei.atordoada_ate, z.conta_ate)         # de braços erguidos, não anda nem bate

    def test_a_primeira_tira_metade_e_a_segunda_derruba(self):
        z, rei = self.em_luta()
        j = z.jogadores["p0"]
        z.jogadores["p1"].hp = 5.0
        self.fechar(z)
        self.assertAlmostEqual(j.hp, j.vida / 2, delta=j.vida * .05)
        self.assertGreaterEqual(z.jogadores["p1"].hp, 1.0)               # quem já estava ferido também fica de pé
        self.assertLess(z.rachada_ate, z.t)                              # ninguém se abrigou: nada se abre
        z.conta_em = z.t
        rei.proximo_ataque = z.t + 99.0
        por(z, "p1", mm.abrigos(rei.pos, z.colunas)[0])
        j.hp, j.escudo_ate, j.escudo_resta, j.defesa_ate, j.defesa_vale = j.vida, z.t + 99, 500.0, z.t + 99, .8
        self.fechar(z)
        self.assertNotIn("segurou", tipos(z))
        self.assertTrue(j.caido(z.t))                                    # nem escudo nem guarda seguram um teto
        self.assertFalse(z.jogadores["p1"].caido(z.t))

    def test_quem_se_abriga_abre_a_couraca_sem_gastar_a_coluna(self):
        z, rei = self.em_luta()
        for i in (0, 1):
            por(z, f"p{i}", mm.abrigos(rei.pos, z.colunas)[2])           # cabem os dois atrás da mesma
        vida = [j.hp for j in z.jogadores.values()]
        self.fechar(z)
        self.assertEqual([j.hp >= v for j, v in zip(z.jogadores.values(), vida)], [True, True])
        self.assertGreater(z.rachada_ate, z.t + mm.TEMPO_RACHADA - .2)
        self.assertEqual(z.colunas, [True] * 4)
        self.assertGreater(z.conta_em, z.t + mm.ENTRE_CONTAS - .2)
        self.assertIsNone(z.retrato("p0")["masmorra"]["conta"])

    def test_o_circulo_que_a_tela_mostra_e_seguro_inteiro(self):
        for dele in ((0.0, 84.0), (-5.0, 77.0), (9.0, 80.0), (3.0, 94.0), (-12.0, 88.0), (8.0, 86.5)):
            lugares = mm.abrigos(dele, [True] * 4)
            self.assertEqual(len(lugares), 4)
            for a in lugares:
                self.assertTrue(mm.terreno_da_planta().livre(a), (dele, a))
                for k in range(16):
                    p = (a[0] + mm.ABRIGO[1] * math.cos(k / 16 * math.tau), a[1] + mm.ABRIGO[1] * math.sin(k / 16 * math.tau))
                    self.assertTrue(mm.abrigado(dele, p, [True] * 4), (dele, a, p))
        self.assertFalse(mm.abrigado((0.0, 84.0), (-4.0, 79.5), [True] * 4))       # na frente da coluna não é atrás
        self.assertFalse(mm.abrigado((0.0, 84.0), (-10.0, 72.8), [False, True, True, True]))

    def test_da_tempo_de_chegar_a_coluna_que_resta(self):
        z, rei = self.em_luta()
        z.colunas = [True, False, False, False]
        por(z, "p0", (14.0, 97.0))
        z.avancar(z.t + .1)
        a = mm.abrigos(rei.pos, z.colunas)[0]
        self.assertGreater(z.conta_total, math.dist((14.0, 97.0), a) / 6.0 + .5)

    def test_a_luta_que_recomeca_esquece_a_conta_mas_nao_a_licao(self):
        z, rei = self.em_luta()
        self.fechar(z)
        self.assertEqual(z.viram, {"p0", "p1"})
        z.conta_em = z.t
        for j in z.jogadores.values():
            j.hp = .1
            z._acertar(rei, j, 1.0, "ataque")
        z.avancar(z.t + 1.0)
        self.assertEqual((z.conta_ate, z.conta_em, z.bracada_ate), (-1.0, -1.0, -1.0))
        self.assertEqual(z.viram, {"p0", "p1"})

    def test_quem_espera_fora_do_salao_nao_apanha(self):
        z, _ = self.em_luta()
        j = por(z, "p1", (0.0, 60.0))
        z.viram = {"p0", "p1"}
        z.avancar(z.t + .1)
        self.assertTrue(z.retrato("p1")["masmorra"]["conta"]["seguro"])
        por(z, "p1", (0.0, 70.0))                                        # entrou no meio do aviso: não teria tempo
        self.fechar(z)
        self.assertEqual(j.hp, j.vida)

    def test_sair_pela_passagem_nao_e_abrigo(self):
        z, rei = self.em_luta()
        z.viram = {"p0", "p1"}
        z.avancar(z.t + .1)
        por(z, "p0", (0.0, 65.0))
        por(z, "p1", mm.abrigos(rei.pos, z.colunas)[0])
        self.assertFalse(z.retrato("p0")["masmorra"]["conta"]["seguro"])
        self.fechar(z)
        self.assertTrue(z.jogadores["p0"].caido(z.t))

    def test_quem_foi_levantado_no_meio_nao_cai_de_novo(self):
        z, rei = self.em_luta()
        z.viram = {"p0", "p1"}
        z.avancar(z.t + .1)
        por(z, "p1", mm.abrigos(rei.pos, z.colunas)[0])
        z._ferir(z.jogadores["p1"], rei, 5.0, "x")                       # ele continua na luta por causa dela
        j = z.jogadores["p0"]
        j.caido_ate = z.t + 30.0
        z.avancar(z.t + .2)
        j.caido_ate, j.hp = -1.0, 30.0
        self.fechar(z)
        self.assertEqual((j.caido(z.t), j.hp >= 30.0), (False, True))

    def test_investida_nao_solta_o_rei_no_meio_da_conta(self):
        """O abrigo se mede de onde ele ergueu os braços, e ele não sai dali."""
        z, rei = self.em_luta()
        z.viram = {"p0", "p1"}
        z.avancar(z.t + .1)
        de = rei.pos
        for i in (0, 1):
            por(z, f"p{i}", mm.abrigos(de, z.colunas)[0])
        rei.atordoada_ate = z.t + .5                                     # como se um golpe o tivesse deixado tonto por menos tempo
        self.fechar(z)
        self.assertEqual(z.conta_de, de)
        self.assertLess(math.dist(de, rei.pos), .3)                     # no máximo o passo em que o teto cai
        self.assertEqual([j.caido(z.t) for j in z.jogadores.values()], [False, False])


class TestBracada(unittest.TestCase):
    def dar(self, onde, firme=False, dele=(0.0, 84.0)):
        z, rei = TestContaFechada().em_luta(1, .9)
        rei.pos = dele
        j = por(z, "p0", onde)
        rei.ataques = 4
        self.assertTrue(z._golpe_armado(rei, j))
        self.assertIsNotNone(z.retrato("p0")["masmorra"]["bracada"])
        j.firme_ate = z.t + 5.0 if firme else -1.0
        z._cair_a_bracada()
        return z, j

    def test_joga_para_tras_e_firmar_o_pe_segura(self):
        z, j = self.dar((0.0, 82.0))
        self.assertAlmostEqual(j.pos[1], 82.0 - mm.EMPURRA)
        self.assertEqual(len(j.trajeto), 2)
        self.assertIn("empurrou", tipos(z))
        self.assertLess(j.hp, j.vida)
        z, j = self.dar((0.0, 82.0), firme=True)
        self.assertEqual(j.pos, (0.0, 82.0))
        self.assertIn("firmou", tipos(z))
        self.assertNotIn("empurrou", tipos(z))

    def test_longe_nao_pega_e_parede_segura(self):
        z, j = self.dar((0.0, 79.0))
        self.assertEqual((j.pos, j.hp), ((0.0, 79.0), j.vida))
        for dele, onde in (((-12.5, 84.0), (-15.0, 84.0)), ((-8.0, 78.5), (-8.0, 76.9)), ((0.0, 70.0), (0.0, 67.5))):
            z, j = self.dar(onde, dele=dele)
            self.assertTrue(z.terreno.livre(j.pos), (dele, j.pos))
            self.assertGreaterEqual(j.pos[1], mm.PORTAS["medidas"])

    def test_um_em_cada_quatro_comuns(self):
        z, rei = TestContaFechada().em_luta(1, .9)
        armou = []
        for n in range(1, 25):
            rei.ataques = n
            if n % 3 and z._golpe_armado(rei, z.jogadores["p0"]):
                armou.append(n)
        self.assertEqual(armou, [4, 10, 16, 22])


class TestDepositoFacil(unittest.TestCase):
    def test_so_em_mundo_de_teste_e_so_a_vida(self):
        from types import SimpleNamespace
        from cardinal.servico import Servico
        vidas = {}
        for nome, facil, oficial in (("sempre", False, False), ("facil", True, False), ("oficial", True, True)):
            s = Servico(semente=3, dias=3, n_jogadores=8)
            s.deposito_de_teste = facil
            t = s.novo_visitante("mago")["token"]
            s.entrar_na_zona(t, "campo_aberto")
            j = s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[s.visitantes[t].pid]
            j.pos = j.desejado = mm.BOCA
            if oficial:
                s.banco = SimpleNamespace(oficial=True, guardar=lambda *a, **k: None)
            z = s.entrar_na_zona(t, "dungeon")
            viva = s.zonas_compartilhadas[s.zonas_vivas[z["zona_viva"]]["zona"]]["viva"]
            viva._crescer(viva.criatura(REI))
            vidas[nome] = viva.criatura(REI).vida
        self.assertAlmostEqual(vidas["facil"], vidas["sempre"] / 10, places=3)
        self.assertEqual(vidas["oficial"], vidas["sempre"])


class TestNoServico(unittest.TestCase):
    def setUp(self):
        self.agora = 0.0
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: self.agora)
        self.a, self.b = (self.s.novo_visitante("guerreiro")["token"] for _ in range(2))

    def ate_a_boca(self, t):
        self.s.entrar_na_zona(t, "campo_aberto")
        por(self.s.zonas_compartilhadas["campo_aberto"]["viva"], self.s.visitantes[t].pid, mm.BOCA)

    def test_so_se_entra_pela_boca_e_se_volta_para_ela(self):
        with self.assertRaisesRegex(ErroDoServico, "leste"):
            self.s.entrar_na_zona(self.a, "dungeon")
        self.ate_a_boca(self.a)
        r = self.s.entrar_na_zona(self.a, "dungeon")["retrato"]
        self.assertIn("masmorra", r)
        self.assertEqual(tuple(r["jogador"]["pos"]), mm.CHEGADA)
        r = self.s.entrar_na_zona(self.a, "campo_aberto")["retrato"]
        self.assertEqual(tuple(r["jogador"]["pos"]), mm.DIANTE_DA_BOCA)
        self.assertNotIn("masmorra", r)
        self.assertEqual(list(self.s.zonas_compartilhadas), ["campo_aberto"])     # a vazia some

    def test_cada_grupo_tem_a_sua(self):
        for t in (self.a, self.b):
            self.ate_a_boca(t)
            self.assertEqual(self.s.entrar_na_zona(t, "dungeon")["retrato"]["outros"], [])
            self.s.entrar_na_zona(t, "campo_aberto")
        self.s.mudar_apelido(self.b, "Silica")
        self.s.aceitar_convite(self.b, self.s.convidar(self.a, "Silica")["grupo"]["id"])
        self.ate_a_boca(self.a)
        self.s.entrar_na_zona(self.a, "dungeon")
        self.assertEqual(len(self.s.entrar_na_zona(self.b, "dungeon")["retrato"]["outros"]), 1)     # o grupo já espera lá

    def test_vencer_vira_noticia_e_conquista(self):
        self.ate_a_boca(self.a)
        e = self.s.entrar_na_zona(self.a, "dungeon")
        v = self.s.visitantes[self.a]
        viva = next(zc["viva"] for k, zc in self.s.zonas_compartilhadas.items() if k.startswith("dungeon"))
        with self.s.trava:
            viva._ferir(viva.jogadores[v.pid], viva.criatura(REI), 1e6, "x")
        ev = self.s.entradas_da_zona(e["zona_viva"], self.a, [], 0)["eventos"]
        fim = next(x for x in ev if x["tipo"] == "masmorra_vencida")
        self.assertFalse(fim["em_paz"])
        self.assertIn(fim["texto"], MASMORRA_VENCIDA)
        self.assertEqual(self.s.perfil(self.a)["conquistas"], {"dungeon": 1})
        self.assertEqual(self.s.eventos[-1]["tipo"], "conquista")
        self.assertTrue(any(m == "nucleo_de_minerio" for m, _ in v.inventario))


if __name__ == "__main__":
    unittest.main()
