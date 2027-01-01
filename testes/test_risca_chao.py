"""O Risca-Chão: um bicho só para o mundo inteiro, o risco no chão, a marca, os lugares e a queda única; e os dois complementos novos."""

import math
import random
import re
import unittest
from unittest import mock

from cardinal import casebre, foto, historia as h, jornada, ladrilhos, mapa, obras, risca_chao as rc, rumores
from cardinal import terreno, zona_viva as zv
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo


class Mundo(Jogo):
    def __init__(self, n=1, classe="guerreiro", nivel=8, **k):
        super().__init__(**k)
        self.s.normal_de_teste = (classe, nivel)
        self.gente = [self.novo("aprendiz") for _ in range(n)]
        self.viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.viva.fogem = False
        for c in self.viva.criaturas:
            if c.id != rc.ID:
                c.estado, c.renasce_em, c.monstro = "morta", math.inf, None
        self.todos(0.1)

    @property
    def risca(self):
        return self.viva.unico

    @property
    def c(self):
        return self.risca.bicho(self.viva)

    def todos(self, dt=0.1):
        self.r.t += dt
        out = []
        for t, zid, _ in self.gente:
            r = self.s.entradas_da_zona(zid, t, [], self.desde[t])
            for e in r["eventos"]:
                self.desde[t] = max(self.desde[t], e["n"])
            out.append(r)
        return out

    def correr(self, segundos, cada=None):
        eventos = [[] for _ in self.gente]
        for _ in range(int(round(segundos / 0.1))):
            if cada is not None:
                cada()
            for i, r in enumerate(self.todos()):
                eventos[i] += r["eventos"]
        return eventos

    def ao_lado(self, i=0, d=3.0):
        x, z = self.risca.p.onde
        self.por(self.gente[i][2], (x + d, z + 0.5 * i))

    def em_luta(self, d=3.0):
        for i in range(len(self.gente)):
            self.ao_lado(i, d)
        self.todos()
        assert self.c.estado == "combate"
        self.todos()

    def riscar(self, quem=0, longe=18.0):
        """Põe o risco já no aviso, a `longe` metros da pessoa."""
        j, (x, z) = self.j(self.gente[quem][2]), self.risca.p.onde
        self.c.pos = (x, z)
        self.por(self.gente[quem][2], (x + longe, z))
        self.risca.risco = {"fase": "afasta", "ate": self.viva.t + 1, "quem": j.pid, "para": (x, z), "correu": 0.0, "v": rc.V0, "rumo": None, "resta": None, "pegou": set(), "livres": set()}
        self.todos()
        return j


class TestLugares(unittest.TestCase):
    def test_sao_descampados_longe_de_tudo_e_se_chega_a_pe(self):
        t = terreno.da_zona("campo_aberto")
        for (x, z), dito in rc.LUGARES:
            livres = [t.livre((x + a, z + b)) for a in range(-28, 29, 4) for b in range(-28, 29, 4) if math.hypot(a, b) <= 28]
            self.assertGreater(sum(livres) / len(livres), 0.93, dito)
            self.assertTrue(t.livre((x, z)), dito)
            for r in mapa.REGIOES["campo_aberto"]:
                self.assertGreater(math.dist(r.centro, (x, z)) - r.raio, 25.0, (dito, r.nome))      # a linha da história nunca o encontra
            self.assertEqual(ladrilhos.conferir((x, z), (0, 0), False)[0], ladrilhos.FICA, dito)

    def test_a_marca_e_o_aviso_nao_chegam_aos_campos(self):
        for (x, z), dito in rc.LUGARES:
            for r in mapa.REGIOES["campo_aberto"]:
                self.assertGreater(math.dist(r.centro, (x, z)), rc.REPARA_NA_MARCA, (dito, r.nome))

    def test_riscos_apontam_para_onde_ele_foi(self):
        for x0, z0, x1, z1 in rc.rastro_para(0, 3):
            a, b = math.atan2(z1 - z0, x1 - x0), math.atan2(-568 + 214, -336 - 236)
            self.assertLess(abs(math.remainder(a - b, math.tau)), 0.01)
        self.assertEqual(rc.riscos_de(2), rc.riscos_de(2))


class TestParadeiro(unittest.TestCase):
    def test_muda_de_hora_em_hora_e_antes_se_venceu(self):
        t = [0.0]
        p = rc.Paradeiro(lambda: t[0], random.Random(1))
        self.assertEqual((p.lugar, p.antes), (0, -1))
        t[0] = rc.MUDA_CADA - 1
        p.olhar()
        self.assertEqual(p.lugar, 0)
        t[0] += 2
        p.olhar()
        self.assertNotEqual(p.lugar, 0)
        self.assertEqual(p.antes, 0)
        p.apressar()
        self.assertEqual(p.muda_em, t[0] + rc.MUDA_DEPOIS)
        p.segura, t[0] = True, t[0] + 9999
        aqui = p.lugar
        p.olhar()
        self.assertEqual(p.lugar, aqui)                              # no meio de uma luta, não


class TestEmCena(unittest.TestCase):
    def test_de_longe_nada_de_perto_o_aviso(self):
        g = Mundo()
        self.assertNotIn("unico", g.todos()[0])
        x, z = rc.LUGARES[0][0]
        g.por(g.gente[0][2], (x - 52, z))
        r = g.todos()[0]
        self.assertTrue(r["unico"]["perigo"])
        self.assertEqual(len(r["unico"]["riscos"]), 6)
        momentos = [e["momento"] for e in r["eventos"] if e["tipo"] == "unico"]
        self.assertEqual(momentos, ["perigo"])
        g.por(g.gente[0][2], (x - 40, z))
        r = g.todos()[0]
        self.assertEqual([e["momento"] for e in r["eventos"] if e["tipo"] == "unico"], ["viu"])
        self.assertEqual(g.c.estado, "ociosa")                       # avisa bem antes de atacar

    def test_muda_de_lugar_a_vista_sem_lutar(self):
        g = Mundo()
        x, z = rc.LUGARES[0][0]
        g.por(g.gente[0][2], (x - 60, z))
        g.risca.p.muda_em = g.r.t
        ev = g.correr(0.3)[0]
        self.assertIn("partiu", [e.get("momento") for e in ev])
        g.correr(rc.VAI_EMBORA + 1)
        self.assertNotEqual(g.risca.p.lugar, 0)
        self.assertEqual(g.c.pos[0] // 40, g.risca.p.onde[0] // 40)
        riscos = g.todos()[0]["unico"]["riscos"]                     # e deixa o rastro
        self.assertEqual(riscos, rc.rastro_para(0, g.risca.p.lugar))

    def test_companheiro_nao_guarda_nada(self):
        g = Mundo()
        v = g.gente[0][2]
        v.companheiro = True
        v.unicos.clear()
        g.em_luta()
        self.assertNotIn(rc.MONSTRO, v.unicos)


class TestRisco(unittest.TestCase):
    def test_quem_foge_apanha_e_o_primeiro_e_licao(self):
        g = Mundo()
        g.em_luta()
        j = g.riscar()
        x, z = g.risca.p.onde

        def foge():
            j.hp = max(j.hp, 1.0)
            j.desejado = (j.pos[0] + 5, j.pos[1])
        ev = g.correr(6.0, foge)[0]
        self.assertIn("licao", [e.get("momento") for e in ev])
        self.assertFalse(j.caido(g.viva.t))
        self.assertAlmostEqual(next(e["valor"] for e in ev if e["tipo"] == "ferido" and e["golpe"] == "risco_licao"), j.vida / 2, delta=j.vida * 0.2)
        g = Mundo()
        g.em_luta()
        j = g.riscar()
        g.risca.lidos.add(j.pid)
        ev = g.correr(6.0, lambda: setattr(j, "desejado", (j.pos[0] + 5, j.pos[1])))[0]
        self.assertIn("derrota", [e["tipo"] for e in ev])

    def test_correr_de_lado_nao_adianta(self):
        g = Mundo()
        g.em_luta()
        j = g.riscar()
        g.risca.lidos.add(j.pid)
        ev = g.correr(6.0, lambda: setattr(j, "desejado", (j.pos[0], j.pos[1] + 5)))[0]
        self.assertIn("derrota", [e["tipo"] for e in ev])

    def test_quem_corre_para_ele_escapa_e_ele_fica_preso(self):
        g = Mundo()
        g.em_luta()
        j = g.riscar()
        g.risca.lidos.add(j.pid)
        espera = g.viva.t + 0.9                                       # demora a entender, e ainda dá tempo

        def avanca():
            if g.viva.t > espera and not g.risca.preso_ate > g.viva.t:
                d = math.dist(j.pos, g.c.pos)
                if d > 1.0:
                    j.desejado = (j.pos[0] + (g.c.pos[0] - j.pos[0]) / d * 2, j.pos[1] + (g.c.pos[1] - j.pos[1]) / d * 2)
        ev = g.correr(4.5, avanca)[0]
        self.assertNotIn("derrota", [e["tipo"] for e in ev])
        self.assertIn("cravou", [e["tipo"] for e in ev])
        self.assertIn(h.RISCA_CRAVOU, [e.get("texto") for e in ev])
        self.assertGreater(g.todos()[0]["unico"]["preso"], 0)
        antes = g.viva._golpe(j, g.c)
        g.c.marcada_ate = -1.0
        self.assertAlmostEqual(antes, g.viva._golpe(j, g.c) * (1 + rc.ABERTURA))

    def test_tem_aviso_com_tempo_para_qualquer_classe(self):
        # da distância que ele toma até o trecho sem força, mais um segundo para entender
        corre = zv.VELOCIDADE_DE_CORRIDA
        self.assertGreaterEqual(rc.AVISO, (rc.TOMA_DISTANCIA - rc.SEM_FORCA) / corre + 0.9)
        g = Mundo()
        g.em_luta()
        g.riscar()
        r = g.todos()[0]["unico"]["risco"]
        self.assertEqual((r["fase"], r["em_voce"], r["livre"]), ("risca", True, rc.SEM_FORCA))

    def test_ninguem_o_deixa_tonto(self):
        g = Mundo()
        g.em_luta()
        g.c.atordoada_ate = g.viva.t + 5
        g.todos()
        self.assertLessEqual(g.c.atordoada_ate, g.viva.t)


class TestTentativa(unittest.TestCase):
    def test_tres_quedas_e_fora(self):
        g = Mundo(2)
        g.em_luta()
        v, j = g.gente[0][2], g.j(g.gente[0][2])
        outro = g.j(g.gente[1][2])
        for k in range(3):
            j.caido_ate, j.hp = -1.0, 1.0
            g.viva._sofrer(g.c, j, 999, "ataque")
            outro.hp = outro.vida
            self.assertEqual(g.risca.quedas[v.pid], k + 1)
        self.assertFalse(g.viva._levantavel(j))
        j.caido_ate = -1.0
        vida = g.c.vida
        g.viva._ferir(j, g.c, 50, "golpe_firme")
        self.assertEqual(g.c.vida, vida)                              # já não é luta dela
        g.viva._ferir(outro, g.c, 50, "golpe_firme")
        self.assertLess(g.c.vida, vida)

    def test_sem_ninguem_de_pe_ele_volta_inteiro_e_muda_logo(self):
        g = Mundo()
        g.em_luta()
        j = g.j(g.gente[0][2])
        g.viva._ferir(j, g.c, 500, "golpe_firme")
        g.viva._sofrer(g.c, j, 9999, "ataque")
        g.correr(1.0)
        self.assertEqual(g.risca.comecou, -1.0)
        self.assertLessEqual(g.risca.p.muda_em, g.r.t + rc.MUDA_DEPOIS)
        g.correr(6.0)
        self.assertEqual((g.c.vida, g.c.estado), (g.c.vida_total, "ociosa"))

    def test_o_tempo_acaba(self):
        g = Mundo()
        g.em_luta()
        j = g.j(g.gente[0][2])
        with mock.patch.object(rc, "LIMITE", 0.05):
            g.todos()
        self.assertEqual(g.c.estado, "mancando")
        g.correr(rc.VAI_EMBORA + 0.5)
        self.assertNotEqual(g.risca.p.lugar, 0)

    def test_a_pedra_protege_mas_nao_da_a_abertura(self):
        g = Mundo()
        g.em_luta()
        j = g.riscar()
        x, z = g.risca.p.onde
        livre = g.viva.terreno.livre
        with mock.patch.object(g.viva.terreno, "livre", lambda p: math.dist(p, (x + 10, z)) > 1.5 and livre(p)):
            self.assertIsNotNone(g.risca.risco)
            ev = [e["tipo"] for e in g.correr(5.0)[0]]
        self.assertIsNone(g.risca.risco)
        self.assertNotIn("cravou", ev)
        self.assertNotIn("risco_licao", [e.get("golpe") for e in g.viva.eventos])
        self.assertFalse(j.caido(g.viva.t))

    def test_a_vida_cresce_com_a_gente_sem_perder_a_conta(self):
        self.assertEqual([rc.vida_para(n) for n in (1, 3, 5, 6, 8)], [34000, 34000, 46000, 55000, 73000])
        g = Mundo(6)
        g.em_luta()
        for x in g.gente:
            g.viva._ferir(g.j(x[2]), g.c, 700, "golpe_firme")
        g.todos()
        self.assertEqual(g.c.vida_total, rc.vida_para(6))

    def test_puxado_para_longe_volta_sem_se_curar(self):
        g = Mundo()
        g.em_luta()
        j = g.j(g.gente[0][2])
        g.viva._ferir(j, g.c, 5000, "golpe_firme")
        x, z = g.risca.p.onde
        g.c.pos = (x + rc.ARENA + 5, z)
        g.por(g.gente[0][2], (x + rc.ARENA + 8, z))
        g.risca.proximo = math.inf
        for _ in range(10):
            j.hp = j.vida
            g.todos()
        self.assertEqual(g.c.estado, "combate")
        self.assertLess(g.c.vida, g.c.vida_total - 4000)


class TestMarca(unittest.TestCase):
    def derrota(self, g):
        g.em_luta()
        j = g.j(g.gente[0][2])
        g.viva._sofrer(g.c, j, 9999, "ataque")
        return g.correr(zv.RENASCER_SOZINHO + 0.5)[0]

    def test_a_primeira_derrota_deixa_a_marca_e_ensina_uma_vez(self):
        g = Mundo(nivel=1)
        v = g.gente[0][2]
        xp = v.xp
        ev = self.derrota(g)
        marca = next(e for e in ev if e.get("momento") == "marca")
        self.assertEqual((marca["texto"], marca["nome"]), (h.RISCA_ACORDOU, "Marca do Risco"))
        self.assertGreater(v.xp, xp)
        self.assertEqual(g.s.perfil(g.gente[0][0])["marca"]["da"], h.MARCA_DO_RISCO["da"])
        xp = v.xp
        g.correr(8.0)
        ev = self.derrota(g)
        self.assertNotIn("marca", [e.get("momento") for e in ev])
        self.assertEqual(v.xp, xp)

    def test_levantada_ali_mesmo_nao_acordou_na_vila(self):
        g = Mundo(2)
        g.em_luta()
        a, b = (g.j(x[2]) for x in g.gente)
        g.viva._sofrer(g.c, a, 9999, "ataque")
        g.viva._erguer(b, a, a.vida / 2)
        g.todos()
        self.assertFalse(g.gente[0][2].unicos[rc.MONSTRO]["marca"])

    def test_javali_comum_deixa_em_paz_e_ele_ve_de_longe(self):
        g = Mundo()
        v = g.gente[0][2]
        d = g.s._dele(v)
        javali = next(c for c in g.viva.criaturas if c.regiao == "lombada")
        from cardinal.bestiario import BESTIARIO
        g.viva._vestir_criatura(javali, next(m for m in BESTIARIO if m.id == rc.JAVALI), 1.0, False)
        g.por(v, (javali.pos[0] + 2, javali.pos[1]))
        self.assertGreater(g.viva._raio_para(javali, g.j(v)), 0)
        d["marca"] = True
        g.risca.passar(g.viva)
        self.assertEqual(g.viva._raio_para(javali, g.j(v)), 0)
        x, z = g.risca.p.onde
        g.por(v, (x - 40, z))
        g.correr(0.3)
        self.assertEqual(g.c.estado, "combate")

    def test_com_a_marca_nao_ha_licao(self):
        g = Mundo()
        g.s._dele(g.gente[0][2])["marca"] = True
        g.em_luta()
        j = g.riscar()
        j.hp = j.vida
        ev = g.correr(6.0, lambda: setattr(j, "desejado", (j.pos[0] + 5, j.pos[1])))[0]
        self.assertIn("derrota", [e["tipo"] for e in ev])

    def test_a_tela_so_diz_o_que_fazer_depois_da_licao(self):
        g = Mundo()
        g.ao_lado(d=40)
        self.assertFalse(g.todos()[0]["unico"]["diz"])
        g.s._dele(g.gente[0][2])["licao"] = True
        self.assertTrue(g.todos()[0]["unico"]["diz"])

    def test_nome_de_outra_cor_so_para_quem_esta_muito_acima(self):
        g = Mundo()
        g.ao_lado(d=40)
        forte = {c["id"]: c["forte"] for c in g.todos()[0]["criaturas"]}
        self.assertTrue(forte[rc.ID])
        javali = next(c for c in g.viva.criaturas if c.regiao == "lombada")
        from cardinal.bestiario import BESTIARIO
        g.viva._vestir_criatura(javali, next(m for m in BESTIARIO if m.id == rc.JAVALI), 1.0, False)
        g.por(g.gente[0][2], (javali.pos[0] + 12, javali.pos[1]))
        forte = {c["id"]: c["forte"] for c in g.todos()[0]["criaturas"]}
        self.assertFalse(forte[javali.id])

    def test_a_legenda_diz_o_que_a_criatura_e(self):
        from dataclasses import replace
        from cardinal.bestiario import BESTIARIO
        g = Mundo()
        g.ao_lado(d=40)
        dela = lambda quem: next((c["posto"], c["legenda"]) for c in g.todos()[0]["criaturas"] if c["id"] == quem)
        self.assertEqual(dela(rc.ID), ("rara", "Criatura rara"))
        javali = next(c for c in g.viva.criaturas if c.regiao == "lombada")
        comum = next(m for m in BESTIARIO if m.id == rc.JAVALI)
        g.viva._vestir_criatura(javali, comum, 1.0, False)
        g.por(g.gente[0][2], (javali.pos[0] + 12, javali.pos[1]))
        self.assertEqual(dela(javali.id), ("", ""))
        g.viva._vestir_criatura(javali, comum, 60.0, False)
        self.assertEqual(dela(javali.id), ("forte", "Muito mais forte que você"))          # aviso, e nunca a caveira
        javali.monstro = replace(comum, chefe=True)
        self.assertEqual(dela(javali.id), ("chefe", "Chefe"))

    def test_o_unguento_da_mestra(self):
        g = Mundo()
        t, _, v = g.gente[0]
        g.por(v, (jornada.MESTRA[0] + 1, jornada.MESTRA[1]))
        self.assertEqual(g.s.na_mestra_o_risca(t)["fala"], h.MESTRA_E_O_RISCA)
        with self.assertRaises(ErroDoServico):
            g.s.na_mestra_o_risca(t, True)
        g.s._dele(v)["marca"] = True
        with self.assertRaisesRegex(ErroDoServico, "Gordura de Coelho e Fel de Lobo"):
            g.s.na_mestra_o_risca(t, True)
        v.inventario += [("gordura_de_coelho", "normal"), ("fel_de_lobo", "incomum"), ("pele_de_lobo", "normal")]
        q = g.s.na_mestra_o_risca(t, True)
        self.assertEqual((q["fala"], q["risca"]["marca"], q["jogador"]["marca"]), (h.MESTRA_TIRA_A_MARCA, False, None))
        self.assertEqual(v.inventario, [("pele_de_lobo", "normal")])
        g.por(v, (40.0, 40.0))
        with self.assertRaises(ErroDoServico):
            g.s.na_mestra_o_risca(t)


class TestQueda(unittest.TestCase):
    def test_cai_uma_vez_para_o_mundo_e_da_a_lasca_a_quem_lutou(self):
        g = Mundo(3)
        t = g.gente[0][0]
        g.em_luta()
        for i, quanto in ((2, 10), (1, 500), (0, 50000)):
            g.viva._ferir(g.j(g.gente[i][2]), g.c, quanto, "golpe_firme")
        ev = g.correr(0.3)
        self.assertEqual([("lasca_da_lamina", "rara") in x[2].inventario for x in g.gente], [True, True, False])      # quem passava e deu um tapa, não
        venceu = next(e for e in ev[0] if e.get("momento") == "venceu")
        self.assertEqual((venceu["sabe"], venceu["falta"]), (h.RISCA_SABE, h.RISCA_FALTA))
        caido = g.s.ciclo.mundo.unicos_caidos[rc.MONSTRO]
        self.assertEqual(caido["lugar"], 0)
        self.assertEqual(g.c.estado, "deitada")
        r = g.todos()[0]["unico"]
        self.assertTrue(r["caiu"] and r["velhos"] and r["deitado"])
        g.correr(61.0)
        self.assertIsNone(g.c)
        g.por(g.gente[0][2], rc.LUGARES[3][0])
        g.correr(1.0)
        self.assertIsNone(g.c)                                       # em lugar nenhum, nunca mais
        g.s._dele(g.gente[0][2])["marca"] = True
        self.assertIsNone(g.s.perfil(t)["marca"])                    # e a marca cai com ele

    def test_quem_so_cura_tambem_leva_a_lasca(self):
        g = Mundo(2)
        g.em_luta()
        a, b = (g.j(x[2]) for x in g.gente)
        for _ in range(8):
            a.hp = a.vida - 60
            g.viva._curar(b, a, 60.0, "cura")
        g.viva._ferir(a, g.c, 50000, "golpe_firme")
        g.correr(0.3)
        self.assertIn(("lasca_da_lamina", "rara"), g.gente[1][2].inventario)

    def test_de_longe_demais_nao_se_fere(self):
        g = Mundo(2)
        g.em_luta()
        x, z = g.risca.p.onde
        longe = g.j(g.gente[1][2])
        longe.pos = (x + rc.LARGA_A + 1, z)
        vida = g.c.vida
        g.viva._ferir(longe, g.c, 400, "flecha")
        self.assertEqual((g.c.vida, g.risca.feito.get(longe.pid, 0.0)), (vida, 0.0))
        self.assertIn("chegue mais perto", next(e["motivo"] for e in g.viva.eventos if e["tipo"] == "falhou" and e["para"] == longe.pid))

    def test_um_tapa_de_quem_passa_nao_o_deixa_mais_forte(self):
        g = Mundo(8)
        g.em_luta()
        for x in g.gente:
            g.viva._ferir(g.j(x[2]), g.c, 1, "golpe_firme")
        g.correr(0.3)
        self.assertEqual(g.c.vida_total, rc.vida_para(1))
        for x in g.gente:
            g.viva._ferir(g.j(x[2]), g.c, 700, "golpe_firme")
        g.correr(0.3)
        self.assertEqual(g.c.vida_total, rc.vida_para(8))

    def test_cair_para_outro_bicho_nao_conta(self):
        g = Mundo()
        g.em_luta()
        pid = g.j(g.gente[0][2]).pid
        self.assertFalse(g.risca.caiu_alguem(pid, "lobo_1"))
        self.assertEqual(g.risca.quedas[pid], 0)

    def test_a_terceira_queda_aparece_na_tela_so_por_perto(self):
        g = Mundo()
        g.em_luta()
        v = g.gente[0][2]
        g.risca.quedas[g.j(v).pid] = 3
        self.assertTrue(g.viva.retrato(g.j(v).pid, 0)["jogador"]["fora_da_luta"])
        g.j(v).pos = (0.0, 0.0)
        r = g.viva.retrato(g.j(v).pid, 0)["jogador"]
        self.assertEqual((r["fora_da_luta"], r["levantadas_restam"]), (False, None))

    def test_a_queda_fica_na_foto_do_mundo(self):
        g = Mundo()
        g.s.ciclo.mundo.unicos_caidos[rc.MONSTRO] = {"dia": 4, "lugar": 2, "quem": ["j1"]}
        novo, _ = foto.ler(foto.escrever({"ciclo": g.s.ciclo}), g.s.ciclo)
        self.assertEqual(novo["ciclo"].mundo.unicos_caidos[rc.MONSTRO]["lugar"], 2)

    def test_o_que_a_pessoa_viveu_volta_do_banco(self):
        g = Mundo()
        v = g.gente[0][2]
        g.s._dele(v)["marca"] = True
        g.s._ganhar_uma_vez(v, "lasca_da_lamina")
        r = g.s._registro(v, g.s.mundo_id)
        w = g.s._do_registro("x", r)
        self.assertEqual(w.unicos, v.unicos)
        self.assertFalse(g.s._ganhar_uma_vez(w, "lasca_da_lamina"))
        r.pop("unicos")
        self.assertEqual(g.s._do_registro("y", r).unicos, {})        # personagem de antes

    def test_o_vestigio_envelhece(self):
        g = Mundo()
        t, zid, v = g.gente[0]
        g.por(v, (207.0, -213.0))
        self.assertEqual(g.s.examinar(zid, t, "risco")["sabe"], "Não foi carroça.")
        g.s.ciclo.mundo.unicos_caidos[rc.MONSTRO] = {"dia": 4, "lugar": 2, "quem": []}
        a = g.s.examinar(zid, t, "risco")
        self.assertEqual(a["texto"], h.RISCO_ANTIGO)
        self.assertNotIn("sabe", a)


class TestComplementos(unittest.TestCase):
    def test_a_lasca_so_vale_depois_de_um_passo_na_hora(self):
        g = Mundo()
        g.em_luta()
        j = g.j(g.gente[0][2])
        j.cb.prende = "lasca_da_lamina"
        g.risca.proximo = math.inf
        passo = {"tipo": "habilidade", "id": "passo_para_o_lado"}
        g.viva.aplicar(j.pid, passo)
        self.assertLess(j.lasca_ate, 0)                              # sem golpe a caminho não conta
        j.recargas.clear()
        j.gcd = 0.0
        g.risca.golpe(g.viva, g.c, j)
        g.viva.aplicar(j.pid, passo)
        self.assertGreater(j.lasca_ate, g.viva.t)
        vida = g.c.vida
        g.viva._ferir(j, g.c, 100, "chao", em_tique=True)
        self.assertAlmostEqual(vida - g.c.vida, 100)
        g.viva._ferir(j, g.c, 100, "golpe_firme")
        self.assertAlmostEqual(vida - g.c.vida, 260)
        g.viva._ferir(j, g.c, 100, "golpe_firme")
        self.assertAlmostEqual(vida - g.c.vida, 360)                 # só o primeiro

    def test_a_pedra_segura_um_empurrao_por_luta(self):
        g = Mundo()
        g.em_luta()
        j = g.j(g.gente[0][2])
        g.risca.proximo = math.inf
        j.cb.prende = "pedra_da_conta"
        aqui = j.pos
        self.assertFalse(g.viva._empurrar(j, (aqui[0] + 4, aqui[1])))
        self.assertEqual(j.pos, aqui)
        self.assertTrue(g.viva._empurrar(j, (aqui[0] + 4, aqui[1])))
        j.ultimo_dano = j.ultimo_golpe = -99.0
        g.viva._passar_as_artes(j, 0.05)
        self.assertTrue(j.pedra_gasta)                               # parar um pouco no meio da luta não a devolve
        g.c.ameaca.pop(j.pid)
        g.viva._passar_as_artes(j, 0.05)
        self.assertFalse(j.pedra_gasta)

    def test_a_cabecada_empurra(self):
        g = Mundo()
        g.em_luta(2.0)
        j = g.j(g.gente[0][2])
        g.risca.proximo = math.inf
        g.c.proximo_ataque = math.inf
        x = j.pos
        g.risca.golpe(g.viva, g.c, j)
        g.correr(rc.AVISO_DA_CABECADA + 0.2, lambda: setattr(j, "hp", j.vida))
        self.assertGreater(math.dist(x, j.pos), 3.0)

    def test_sao_de_uma_vez_so(self):
        for m in ("lasca_da_lamina", "pedra_da_conta"):
            self.assertIn(m, casebre.DE_UMA_VEZ)
            self.assertIn(m, obras.COMPLEMENTOS)
            self.assertTrue(h.COMPLEMENTO_NOME[m] and h.COMPLEMENTO_FAZ[m] and h.MATERIAIS[m])


class TestTextos(unittest.TestCase):
    def test_sem_numero_nem_segredo(self):
        textos = [v for k, v in vars(h).items() if ("RISCA" in k or "RISCO" in k) and isinstance(v, str)] + list(h.MARCA_DO_RISCO.values())
        self.assertGreater(len(textos), 18)
        for x in textos:
            self.assertIsNone(re.search(r"\d", x), x)
            for p in ("faísca", "velandro", "velkar", "juramentado", "aldric", "trinco"):
                self.assertNotIn(p, x.lower(), x)
        self.assertEqual(rumores.para_a_tela(h.NOTICIA_RISCA_CAIU), h.NOTICIA_RISCA_CAIU)

    def test_oria_e_os_carregadores_dizem_o_lado(self):
        g = Mundo()
        t, zid, v = g.gente[0]
        from cardinal import informante
        g.por(v, informante.POSTO)
        g.risca.p.mudar(2)
        self.assertIn("a oeste do Bosque das Mães", g.s.informante(t, zid, "risca")["dito"])
        self.assertIn("a oeste do Bosque das Mães", g.s._o_que_dizem_do_risca()[1])


if __name__ == "__main__":
    unittest.main()
