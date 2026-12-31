"""O Cinzal: os três rastros, a loba e a escolha. Só para quem está na missão, e sem castigo para quem cai."""
import json
import math
import random
import re
import unittest

from cardinal import casebre, cinzal, historia, jornada, zona_viva as zv
from testes.test_capitulo import CAMPO, Caminho

NO_PASSO = jornada.PASSOS.index("cinzal")
PERTO = (-124.0, -724.0)


class Cena(Caminho):
    def __init__(self, passo=NO_PASSO, sozinho=True, **dele):
        super().__init__(passo)
        self.v.jornada["partes"].update(ferreiro="aceita", volta="aceita")
        if dele:
            self.v.jornada["cinzal"] = {**cinzal.nova(), **dele}
        self.viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.cena = self.s.zonas_vivas[self.zid]["cinzal"]
        self.cena.rng = random.Random(4)
        self.vistos = []
        if sozinho:
            for c in self.viva.criaturas:
                c.estado, c.renasce_em = "morta", 1e9

    def anda(self, segundos=0.1, *entradas):
        for _ in range(max(1, round(segundos / 0.1))):
            r = self.passo(self.t, self.zid, 0.1, *entradas)
            entradas = ()
            self.vistos += r["eventos"]
        return r

    def usa(self, oque):
        return self.anda(0.1, {"tipo": "usar", "id": oque})

    def momentos(self):
        return [e["momento"] for e in self.vistos if e["tipo"] == "cinzal"]

    def loba(self):
        return self.viva.criatura("loba", self.v.pid)

    def rastros(self):
        for k, p in cinzal.RASTROS.items():
            self.por(self.v, p)
            self.usa(k)

    def lutar(self):
        self.por(self.v, PERTO)
        self.anda(0.3)
        self.por(self.v, (cinzal.CENTRO[0] + 2, cinzal.CENTRO[1]))
        self.anda(0.3)


def pronta(**k):
    return Cena(rastros=list(cinzal.RASTROS), **k)


class TestTextos(unittest.TestCase):
    def test_sem_numero_nem_segredo(self):
        textos = [v for k, v in vars(historia).items() if k.startswith("LOBA_") or k == "MESTRA_E_O_NO"]
        textos += [x for par in historia.CINZAL_RASTROS.values() for x in par] + list(historia.FAZER_NO_CINZAL) + list(historia.CINZAL_FALTAM) + [x for par in historia.CINZAL_SABE.values() for x in par] + list(historia.MATERIAIS["couro_da_loba"])
        self.assertGreater(len(textos), 14)
        for x in textos:
            self.assertIsNone(re.search(r"[\d{}_]", x), x)
            for p in ("sorte", "juramentado", "trinco", "velkar", "faísca", "velandro", "aldric", "ferreiro"):
                self.assertNotIn(p, x.lower(), x)

    def test_tudo_no_chao_livre_e_longe_do_meio(self):
        ter = Cena().viva.terreno
        for p in (*cinzal.RASTROS.values(), cinzal.CENTRO, cinzal.BEIRA, cinzal.SAIDA, cinzal.LONGE):
            self.assertTrue(ter.livre(p), p)
        for p in cinzal.RASTROS.values():
            self.assertGreater(math.dist(p, cinzal.CENTRO), cinzal.REPARA_A + 6)
            self.assertLess(math.dist(p, cinzal.CENTRO), cinzal.ERGUE_A)
        self.assertGreater(math.dist(cinzal.BEIRA, cinzal.CENTRO), CAMPO["cinzal"].raio)


class TestRastros(unittest.TestCase):
    def test_em_qualquer_ordem_e_a_loba_so_no_terceiro(self):
        g = Cena()
        self.assertEqual((g.ver()["feitos"], g.ver()["total_do_passo"], g.ver()["fazer"]), (0, 3, "Examine os rastros dos lobos no Cinzal"))
        g.por(g.v, (cinzal.CENTRO[0] + CAMPO["cinzal"].raio, cinzal.CENTRO[1]))
        self.assertEqual(len(g.anda()["cinzal"]["rastros"]), 3)      # de qualquer beira do campo já se sabe onde estão
        for n, k in enumerate(("tira", "pegadas", "coelho"), 1):
            g.por(g.v, cinzal.RASTROS[k])
            self.assertEqual(g.anda()["cinzal"]["pode"], k)
            self.assertIsNone(g.loba())
            g.usa(k)
        g.anda()
        self.assertEqual(g.momentos(), ["rastro"] * 3 + ["ergueu"])
        self.assertEqual([e["agora"] for e in g.vistos if e.get("momento") == "rastro"], list(historia.CINZAL_FALTAM[::-1]))
        self.assertEqual(g.loba().estado, "ociosa")
        self.assertEqual(g.ver()["fazer"], historia.FAZER_NO_CINZAL[0])
        g.anda(5)                                               # quem ainda lê não é atacado
        self.assertEqual((g.loba().estado, g.cena.fase), ("ociosa", "espera"))

    def test_de_longe_nao_se_examina(self):
        g = Cena()
        g.por(g.v, (cinzal.RASTROS["tira"][0] + 6, cinzal.RASTROS["tira"][1]))
        g.usa("tira")
        self.assertEqual(g.v.jornada["cinzal"]["rastros"], [])
        self.assertIn("falhou", [e["tipo"] for e in g.vistos])

    def test_so_existe_para_quem_esta_nela(self):
        for prepara in (lambda g: g.v.jornada.update(passo=NO_PASSO - 1), lambda g: g.v.jornada["partes"].update(ferreiro="recusada"), lambda g: g.v.jornada.update(dispensada=True)):
            g = Cena()
            prepara(g)
            g.por(g.v, cinzal.RASTROS["tira"])
            self.assertNotIn("cinzal", g.usa("tira"))
            self.assertIsNone(g.loba())

    def test_ninguem_mais_ve_a_loba(self):
        g = pronta()
        g.por(g.v, PERTO)
        g.anda(0.3)
        t, zid, v = g.novo()
        g.por(v, PERTO)
        r = g.passo(t, zid, 0.1, {"tipo": "atacar", "alvo": "loba"})
        self.assertNotIn("loba", [c["id"] for c in r["criaturas"]])
        self.assertNotIn("cinzal", r)
        self.assertFalse([e for e in r["eventos"] if e["tipo"] == "cinzal"])
        self.assertIn("loba", [c["id"] for c in g.anda()["criaturas"]])


class TestDuasPessoas(unittest.TestCase):
    def test_cada_uma_com_a_sua(self):
        g = pronta()
        a, za, va = g.t, g.zid, g.v
        g.lutar()
        b, zb, vb = g.novo("aprendiz")
        vb.jornada.update(passo=NO_PASSO, fatos=["fim"], partes={"ferreiro": "aceita"}, cinzal={**cinzal.nova(), "rastros": list(cinzal.RASTROS)})
        for p in (PERTO, (cinzal.CENTRO[0] - 2, cinzal.CENTRO[1])):
            g.por(vb, p)
            g.passo(b, zb, 0.1)
            g.passo(b, zb, 0.2)
        minha, dela = g.viva.criatura("loba", va.pid), g.viva.criatura("loba", vb.pid)
        self.assertIsNot(minha, dela)
        g.vistos.clear()
        cena = g.s.zonas_vivas[zb]["cinzal"]
        self.assertTrue(cena.golpe(g.viva, dela, g.j(vb)))
        dele = []
        for _ in range(14):
            dele += [e["tipo"] for e in g.passo(b, zb, 0.1)["eventos"]]
        self.assertIn("monstro_conjurando", dele)
        g.cena.saltou_em = g.viva.t
        g.anda(0.1)
        self.assertNotIn("monstro_conjurando", [e["tipo"] for e in g.vistos if e.get("nome") == "Salto"])
        g.viva._ferir(g.j(vb), dela, 9999.0, "teste")
        g.passo(b, zb, 0.2)
        self.assertEqual((dela.estado, minha.estado), ("mancando", "combate"))


class TestBando(unittest.TestCase):
    def lobo(self, g):
        c = next(c for c in g.viva.criaturas if c.regiao == "cinzal" and c.monstro is not None and c.monstro.id == "lobo_cinzento")
        for x in g.viva.criaturas:
            if x is not c:
                x.estado, x.renasce_em = "morta", 1e9
        return c

    def test_deitam_se_enquanto_ela_esta_de_pe(self):
        g = pronta(sozinho=False)
        c = self.lobo(g)
        c.pos = c.ponto = c.destino = (-120.0, -724.0)
        g.viva._provocar(c, g.v.pid, 5.0)
        g.por(g.v, PERTO)
        g.anda(6)
        self.assertEqual(c.estado, "ociosa")
        r = next(x for x in g.anda()["criaturas"] if x["id"] == c.id)
        self.assertTrue(r["deitada"])
        self.assertEqual(g.j(g.v).hp, 100.0)

    def test_quem_caiu_e_volta_nao_briga_com_o_bando(self):
        g = pronta(sozinho=False)
        g.anda(0.2)
        c = self.lobo(g)
        c.pos = c.ponto = c.destino = cinzal.BEIRA
        g.por(g.v, cinzal.BEIRA)
        g.anda(3)
        self.assertEqual((g.cena.fase, c.estado), ("", "ociosa"))

    def reparou(self, distancia, **k):
        g = Cena(NO_PASSO + 1, sozinho=False, **k)
        c = self.lobo(g)
        c.pos = c.ponto = c.destino = (-120.0, -724.0)
        c.proxima_vagada = 1e9
        g.anda()
        g.por(g.v, (-120.0 + distancia, -724.0))
        g.anda(1)
        return c.estado == "combate"

    def test_quem_poupou_passa_em_paz_e_quem_terminou_e_visto_de_longe(self):
        raio = zv.raio_de_aggro(next(m for m in zv_bestiario() if m.id == "lobo_cinzento"))
        self.assertTrue(self.reparou(raio * 0.6))
        self.assertFalse(self.reparou(raio * 1.3))
        self.assertFalse(self.reparou(raio * 0.3, fim="poupou"))
        self.assertTrue(self.reparou(raio * 1.3, fim="terminou"))


def zv_bestiario():
    from cardinal.bestiario import BESTIARIO
    return BESTIARIO


class TestLuta(unittest.TestCase):
    def ate_o_aviso(self):
        g = pronta()
        g.lutar()
        self.assertEqual(g.cena.fase, "luta")
        c, j = g.loba(), g.j(g.v)
        self.assertTrue(g.cena.golpe(g.viva, c, j))
        self.assertTrue(next(x for x in g.anda()["criaturas"] if x["id"] == "loba")["oculta"])
        while g.cena.salto["fase"] != "aviso":
            g.anda()
        j.hp = 100.0
        g.vistos.clear()
        return g, c, j

    def saltou(self, g):
        while g.cena.salto is not None:
            g.anda()
        return any(e["tipo"] == "ferido" and e["golpe"] == "salto" for e in g.vistos)

    def test_parado_o_salto_pega(self):
        g, c, j = self.ate_o_aviso()
        self.assertTrue(self.saltou(g))
        self.assertLess(j.hp, 90)

    def test_o_passo_para_o_lado_escapa_a_qualquer_hora_do_aviso(self):
        for espera in (0.0, 0.7, 1.2):
            g, c, j = self.ate_o_aviso()
            if espera:
                g.anda(espera)
            g.v.combatente.habilidades = (*g.v.combatente.habilidades, *([] if any(h.id == "passo_para_o_lado" for h in g.v.combatente.habilidades) else [zv.HABILIDADES["passo_para_o_lado"]]))
            j.gcd = 0.0
            g.anda(0.1, {"tipo": "habilidade", "id": "passo_para_o_lado"})
            self.assertFalse(self.saltou(g), espera)
            self.assertIn("errou", g.momentos())
            self.assertGreater(c.atordoada_ate, g.viva.t)

    def test_quem_esta_correndo_de_lado_tambem_escapa(self):
        g, c, j = self.ate_o_aviso()
        a = math.atan2(j.pos[1] - c.pos[1], j.pos[0] - c.pos[0]) + math.pi / 2
        de, k = j.pos, 0
        while g.cena.salto is not None:
            k += 1
            g.anda(0.1, {"tipo": "posicao", "x": de[0] + 0.7 * k * math.cos(a), "z": de[1] + 0.7 * k * math.sin(a)})
        self.assertFalse(self.saltou(g))

    def test_salta_so_quando_a_defesa_ja_voltou(self):
        g, c, j = self.ate_o_aviso()
        self.saltou(g)
        self.assertFalse(g.cena.golpe(g.viva, c, j))
        recarga = zv.tecnica(zv.HABILIDADES["passo_para_o_lado"]).recarga
        self.assertGreaterEqual(cinzal.SALTA_CADA + cinzal.SOME + cinzal.AVISO, recarga)

    def test_sumida_ninguem_a_fere_e_ela_nunca_morre_lutando(self):
        g = pronta()
        g.lutar()
        c, j = g.loba(), g.j(g.v)
        g.cena.golpe(g.viva, c, j)
        vida = c.vida
        g.viva._ferir(j, c, 50.0, "teste")
        self.assertEqual(c.vida, vida)
        c.oculta_ate, g.cena.salto = -1.0, None
        g.viva._ferir(j, c, 9999.0, "teste")
        self.assertTrue(c.viva)
        self.assertEqual(c.vida, c.piso)

    def test_quem_cai_acorda_na_beira_sem_perder_nada_e_ela_volta_inteira(self):
        g = pronta()
        g.lutar()
        antes = (g.v.moedas, list(g.v.inventario), g.v.derrotas, [o["durabilidade"] for o in g.v.obras])
        g.viva._ferir(g.j(g.v), g.loba(), 5.0, "teste")
        g.viva._sofrer(g.loba(), g.j(g.v), 999.0, "ataque")
        g.anda(0.3)
        self.assertIsNone(g.loba())
        g.anda(zv.RENASCER_SOZINHO + 0.5)
        self.assertLess(math.dist(g.j(g.v).pos, cinzal.BEIRA), 1.0)
        self.assertEqual((g.v.moedas, list(g.v.inventario), g.v.derrotas, [o["durabilidade"] for o in g.v.obras]), antes)
        self.assertEqual(g.ver()["fazer"], historia.FAZER_NO_CINZAL[0])
        g.anda(cinzal.RESPIRO_DE_QUEM_CAIU)
        g.por(g.v, PERTO)
        g.anda(0.3)
        self.assertEqual(g.loba().vida, g.loba().vida_total)
        g.viva._sofrer(g.loba(), g.j(g.v), 999.0, "ataque")          # e só desta vez: cair noutro lugar leva ao de sempre
        self.assertIsNone(g.j(g.v).acorda_onde)

    def test_quem_e_levantado_ali_mesmo_tem_tempo_de_sair(self):
        g = pronta()
        g.lutar()
        j = g.j(g.v)
        g.viva._sofrer(g.loba(), j, 999.0, "ataque")
        g.anda(0.3)
        g.viva._erguer(j, j, 40.0)
        g.anda(cinzal.RESPIRO_DE_QUEM_CAIU - 1)
        self.assertIsNone(g.loba())
        self.assertIsNone(j.acorda_onde)
        g.anda(2)
        self.assertIsNotNone(g.loba())

    def test_quem_cura_de_fora_nao_entra_na_luta_e_o_grupo_sabe_da_queda(self):
        g = pronta()
        g.lutar()
        t, zid, v = g.novo("sacerdotisa")
        g.por(v, PERTO)
        j = g.j(g.v)
        j.hp = 50.0
        g.viva._curar(g.j(v), j, 30.0, "teste")
        self.assertEqual(set(g.loba().ameaca), {g.v.pid})
        g.passo(t, zid, 0.1)
        g.viva._sofrer(g.loba(), j, 999.0, "ataque")
        r = g.passo(t, zid, 0.1)
        self.assertEqual([e["jogador"] for e in r["eventos"] if e["tipo"] == "jogador_caiu"], [g.v.pid])

    def test_tonta_ou_presa_nao_salta(self):
        for campo in ("atordoada_ate", "presa_ate"):
            g, c, j = self.ate_o_aviso()
            setattr(c, campo, g.viva.t + 5.0)
            g.anda(0.1)
            self.assertIsNone(g.cena.salto)
            self.assertLessEqual(c.pesado_ate, 0.0)

    def test_habilidade_nao_se_gasta_na_loba_sumida(self):
        g = pronta()
        g.lutar()
        c, j = g.loba(), g.j(g.v)
        g.cena.golpe(g.viva, c, j)
        g.viva._tentar(j, zv.HABILIDADES["golpe_firme"], "loba")
        self.assertNotIn("golpe_firme", j.recargas)

    def test_quem_vai_embora_recomeca(self):
        g = pronta()
        g.lutar()
        g.por(g.v, (cinzal.CENTRO[0] + 80, cinzal.CENTRO[1]))
        g.anda(0.2)
        self.assertIsNone(g.loba())
        self.assertFalse(g.viva.em_combate(g.v.pid))


class TestEscolha(unittest.TestCase):
    def test_o_bando_vai_atras_dela(self):
        g = pronta(sozinho=False)
        g.lutar()
        g.viva._ferir(g.j(g.v), g.loba(), 9999.0, "teste")
        g.anda(4)
        bando = [c for c in g.cena._bando(g.viva) if c.estado == "ociosa"]
        self.assertTrue(bando)
        antes = [c.pos for c in bando]
        g.usa("poupar")
        g.anda(5)
        self.assertGreater(max(math.dist(a, c.pos) for a, c in zip(antes, bando)), 4.0)

    def ate_deitar(self, **k):
        g = pronta(**k)
        g.lutar()
        g.loba().pos = (cinzal.CENTRO[0] + 6, cinzal.CENTRO[1])
        g.viva._ferir(g.j(g.v), g.loba(), 9999.0, "teste")
        g.anda(0.2)
        self.assertEqual(g.loba().estado, "mancando")
        g.anda(6)
        self.assertEqual((g.loba().estado, g.cena.fase), ("deitada", "rendida"))
        self.assertEqual(g.momentos()[-2:], ["cedeu", "parou"])
        g.por(g.v, (cinzal.CENTRO[0] + 2, cinzal.CENTRO[1]))
        self.assertEqual(g.anda()["cinzal"]["pode"], "decidir")
        return g

    def escolher(self, oque):
        g = self.ate_deitar()
        xp = g.v.xp
        g.usa(oque)
        return g, g.v.xp - xp

    def test_deitada_nao_leva_golpe(self):
        g = self.ate_deitar()
        vida = g.loba().vida
        g.anda(3, {"tipo": "atacar", "alvo": "loba"})
        self.assertEqual((g.loba().vida, g.j(g.v).hp > 0), (vida, True))

    def test_as_duas_valem_o_mesmo_e_so_uma_deixa_o_couro(self):
        a, xa = self.escolher("poupar")
        b, xb = self.escolher("terminar")
        self.assertAlmostEqual(xa, xb, places=6)
        self.assertGreater(xa, 0)
        self.assertNotIn(cinzal.MATERIAL, a.v.inventario)
        self.assertIn(cinzal.MATERIAL, b.v.inventario)
        self.assertTrue(a.j(a.v).embainhada)
        self.assertEqual((a.v.jornada["cinzal"]["fim"], b.v.jornada["cinzal"]["fim"]), ("poupou", "terminou"))

    def test_a_missao_so_se_cumpre_no_avental(self):
        for oque in ("poupar", "terminar"):
            g, _ = self.escolher(oque)
            g.usa(oque)                                          # apertar duas vezes não paga duas vezes
            self.assertEqual(g.v.inventario.count(cinzal.MATERIAL), int(oque == "terminar"))
            self.assertEqual((g.qual(), g.ver()["fazer"]), ("cinzal", historia.FAZER_NO_CINZAL[2]))
            g.anda(cinzal.SAI_EM + 0.5)
            self.assertIsNone(g.loba())
            g.por(g.v, cinzal.CENTRO)
            moedas = g.v.moedas
            self.assertEqual(g.anda()["cinzal"]["pode"], "avental")
            g.usa("avental")
            self.assertEqual((g.qual(), g.v.moedas - moedas), ("fogo_lago", 28))
            self.assertEqual(g.fins()[-1]["texto"], historia.JORNADA[NO_PASSO][2])
            self.assertIsNone(g.loba())

    def test_quem_sai_antes_de_decidir_a_encontra_deitada(self):
        g = self.ate_deitar()
        g.s.sair_da_zona(g.zid, g.t)
        g.v.jornada = json.loads(json.dumps(g.v.jornada))        # e do que ficou salvo
        g.zid = g.s.entrar_na_zona(g.t, "campo_aberto")["zona_viva"]
        g.desde[g.t] = 0
        g.viva, g.cena = g.s.zonas_compartilhadas["campo_aberto"]["viva"], g.s.zonas_vivas[g.zid]["cinzal"]
        g.por(g.v, PERTO)
        self.assertEqual(g.anda(0.2)["cinzal"]["pode"], "")
        g.por(g.v, (cinzal.CENTRO[0] + 2, cinzal.CENTRO[1]))
        self.assertEqual(g.anda(0.2)["cinzal"]["pode"], "decidir")

    def test_o_couro_nao_se_vende_nem_sai_da_bolsa_cheia(self):
        g, _ = self.escolher("terminar")
        g.v.inventario.append(("pele_de_lobo", "normal"))
        self.assertEqual(g.s.quadro_da_guilda(g.t)["saque"]["itens"], 1)
        g.s.vender_saque(g.t)
        self.assertEqual(g.v.inventario, [cinzal.MATERIAL])
        with self.assertRaises(Exception):
            g.s.vender_saque(g.t)
        bolsa = [cinzal.MATERIAL] * 3
        cheia = type("C", (), {"bolsa_max": 3})()
        self.assertEqual(casebre.recolher(bolsa, [("pele_de_lobo", "lendaria")], cheia), ([], 1))


class TestAtalho(unittest.TestCase):
    def test_quem_e_criado_ja_acorda_no_passo(self):
        g = Caminho()
        g.s.passo_de_teste, g.s.nivel_de_teste = "cinzal", 5
        g.t, g.zid, g.v = g.novo("aprendiz")
        self.assertEqual((g.qual(), g.v.estrada["nivel"]), ("cinzal", 5))
        self.assertIn("passo_para_o_lado", [h.id for h in g.v.combatente.habilidades])
        self.assertIn("pouso", g.v.fornalhas)


class TestPergunta(unittest.TestCase):
    def test_a_pergunta_anda_com_o_que_se_descobre_e_leva_ao_lago(self):
        g = Cena()
        S = historia.CINZAL_SABE
        self.assertNotIn("pergunta", g.ver())
        for k in ("coelho", "tira", "pegadas"):
            g.por(g.v, cinzal.RASTROS[k])
            g.usa(k)
            ultimo = [e for e in g.vistos if e.get("momento") == "rastro"][-1]
            self.assertEqual((ultimo["sabe"], ultimo["falta"]), S[k])
            self.assertEqual(g.ver()["pergunta"], S[k][1])
        g.v.jornada["cinzal"]["rendeu"] = True
        self.assertEqual(g.ver()["pergunta"], S["escolha"][1])
        g.v.jornada["cinzal"]["fim"] = "poupou"
        g.cena._tirar(g.viva)
        g.por(g.v, cinzal.CENTRO)
        g.usa("avental")
        self.assertEqual((g.fins()[-1]["sabe"], g.fins()[-1]["falta"]), S["avental"])
        self.assertEqual((g.qual(), g.ver()["pergunta"]), ("fogo_lago", S["avental"][1]))
        g.v.jornada["passo"] += 1
        self.assertNotIn("pergunta", g.ver())

    def test_quem_passou_por_la_antes_desta_missao_nao_recebe_pergunta(self):
        self.assertNotIn("pergunta", Cena(jornada.PASSOS.index("fogo_lago")).ver())


class TestDepois(unittest.TestCase):
    def test_na_lombada_so_quem_a_deixou_ir_a_ve_e_uma_vez(self):
        for fim, ve in (("poupou", True), ("terminou", False), ("", False)):
            g = Cena(jornada.PASSOS.index("lombada"), fim=fim)
            g.por(g.v, CAMPO["lombada"].centro)
            r = g.anda(0.3)
            self.assertEqual(bool(r.get("cinzal")), ve)
            self.assertEqual(g.momentos(), ["longe"] if ve else [])
            if ve:
                g.por(g.v, (cinzal.LONGE[0] - 5, cinzal.LONGE[1]))
                self.assertNotIn("cinzal", g.anda(0.2))
                g.por(g.v, CAMPO["lombada"].centro)
                self.assertNotIn("cinzal", g.anda(0.3))

    def test_a_mestra_reconhece_o_no_so_de_quem_o_trouxe(self):
        for fim in ("poupou", "terminou"):
            g = Cena(jornada.PASSOS.index("livro"), fim=fim)
            g.por(g.v, jornada.MESTRA)
            g.s.quadro_da_guilda(g.t)
            self.assertEqual(historia.MESTRA_E_O_NO in g.fins()[-1]["texto"], fim == "terminou")


if __name__ == "__main__":
    unittest.main()
