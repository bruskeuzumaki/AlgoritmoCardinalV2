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
