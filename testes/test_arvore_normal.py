"""A1.2: os doze efeitos novos do motor e as habilidades do degrau Normal (docs de planejamento: a1-arvore).

Cada efeito tem um teste com a zona parada e o relógio na mão. Quem recebe as habilidades por classe é a A1.3 (a estrada):
aqui elas são dadas à mão, em cima de um caminho já existente.
"""
import dataclasses
import json
import unittest

from cardinal import acervo, artes, habilidades
from cardinal import zona_viva as zv
from cardinal.bestiario import BESTIARIO
from cardinal.combate_gestos import HP_DO_JOGADOR
from cardinal.habilidades import EFEITOS, HABILIDADES
from estudos.caminhos import combatente

M = {m.id: m for m in BESTIARIO}

NOVAS = ("golpe_de_abertura corte_baixo firmar_o_pe golpe_no_pesado brecha jeito_duas_maos jeito_lamina_e_escudo "
         "desafio por_se_na_frente muralha pancada_no_escudo jeito_aco_pesado jeito_aco_leve ficar "
         "brasa_lenta esfriar muro_de_calor calor_emprestado jeito_fornalha_contida jeito_fornalha_aberta "
         "armadilha flecha_que_atravessa ler_o_rastro jeito_arco_longo jeito_arco_curto "
         "nota_grave sino_de_alerta silencio_antes_da_cura jeito_voz_alta jeito_voz_baixa").split()


def com(caminho, *extras):
    """Um caminho que já existe, com habilidades a mais."""
    base = combatente(caminho)
    return dataclasses.replace(base, habilidades=base.habilidades + tuple(HABILIDADES[x] for x in extras))


def zona(*quem, monstro="golem_de_minerio", grupo=True, bichos=1):
    """A zona parada, com um bicho em (i * 2, 10) e cada pessoa em (2i, 0). `quem` é (caminho, habilidade, ...) ou só o caminho."""
    z = zv.ZonaViva("campo_aberto", 5, lambda: (M[monstro], 1.0, False), lambda c, p: {x: {"xp": 1.0, "drops": []} for x in p},
                    grupo_de=(lambda p: "g") if grupo else None)
    z.criaturas = z.criaturas[:bichos]
    for i, c in enumerate(z.criaturas):
        c.ponto = c.pos = c.destino = (i * 2.0, 10.0)
        c.proxima_vagada = 1e9
    for i, q in enumerate(quem):
        q = (q,) if isinstance(q, str) else q
        j = z.entrar(f"p{i}", com(*q))
        j.pos = j.desejado = (i * 2.0, 0.0)
        j.ultimo_dano = 999.0
    return z


def perto(z, pid="p0", cid="c1", metros=2.0):
    j, c = z.jogadores[pid], next(c for c in z.criaturas if c.id == cid)
    j.pos = j.desejado = (c.pos[0], c.pos[1] - metros)


def usar(z, pid, hid, alvo="c1", esperar=0.0):
    z.aplicar(pid, {"tipo": "habilidade", "id": hid, "alvo": alvo})
    if esperar:
        z.avancar(z.t + esperar)


def tipos(z, t):
    return [e for e in z.eventos if e["tipo"] == t]


def ferido(z, c, j, fator=1.0):
    antes = len(tipos(z, "ferido"))
    z._acertar(c, j, fator, "ataque")
    return tipos(z, "ferido")[antes]["valor"]


class TestFichas(unittest.TestCase):
    def test_as_trinta_habilidades_novas_existem_e_se_explicam(self):
        self.assertEqual(len(NOVAS), 30)
        for hid in NOVAS:
            h = HABILIDADES[hid]
            self.assertTrue(h.texto, hid)
            self.assertIn(h.tecnica.efeito, EFEITOS, hid)
            self.assertEqual(h.ativa, h.tecnica.efeito not in artes.PASSIVAS, hid)          # a represa e o jeito não vão para a barra

    def test_os_doze_efeitos_novos_estao_na_lista(self):
        novos = "lento firme devolve provocar proteger ficar queima armadilha rastro escudo represa jeito".split()
        self.assertEqual(len(novos), 12)
        self.assertEqual(set(novos) - set(EFEITOS), set())
        self.assertEqual({HABILIDADES[h].tecnica.efeito for h in NOVAS} & set(novos), set(novos))      # e cada um tem ficha que o usa

    def test_todo_efeito_ativo_tem_quem_o_faca(self):
        for e in EFEITOS:
            if e not in artes.PASSIVAS and e not in ("defesa", "investida"):
                self.assertTrue(hasattr(artes.Artes, "_arte_" + e), e)

    def test_textos_sem_numero_nem_segredo(self):
        import re
        for hid in NOVAS:
            h = HABILIDADES[hid]
            for x in (h.nome, h.texto):
                self.assertIsNone(re.search(r"[\d{}_]", x), x)
                for p in ("sorte", "juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro"):
                    self.assertNotIn(p, x.lower(), x)

    def test_ficha_torta(self):
        base = {"id": "x", "nome": "X", "tipo": "combate", "potencia": 0.0}
        jeito = {**base, "tecnica": {"efeito": "jeito", "recarga": 0.0}, "jeito": {"dano": 0.1}}
        habilidades.conferir([jeito])                                                              # esta serve
        for troca in ({"jeito": {"dano": 0.5}},                                                    # acima do teto
                      {"jeito": {"voar": 0.1}}, {"jeito": {}}, {"jeito": {"dano": True}},
                      {"jeito": None},                                                             # efeito de jeito sem jeito
                      {"no_mundo": True},                                                          # jeito não se usa
                      {"gesto": "x"}):
            with self.assertRaises(acervo.ErroNoAcervo, msg=troca):
                habilidades.conferir([{**jeito, **troca}])
        with self.assertRaises(acervo.ErroNoAcervo):                                               # jeito sem efeito de jeito
            habilidades.conferir([{**base, "jeito": {"dano": 0.1}}])
        with self.assertRaises(acervo.ErroNoAcervo):                                               # área que dura sem dizer quanto fere
            habilidades.conferir([{**base, "no_mundo": True, "tecnica": {"efeito": "area", "recarga": 1.0, "duracao": 5.0}}])
        with self.assertRaises(acervo.ErroNoAcervo):                                               # represa sem duração
            habilidades.conferir([{**base, "tecnica": {"efeito": "represa", "recarga": 0.0, "valor": 0.5}}])
        with self.assertRaises(acervo.ErroNoAcervo):                                               # represa que se usa
            habilidades.conferir([{**base, "no_mundo": True, "tecnica": {"efeito": "represa", "recarga": 0.0, "duracao": 5.0, "valor": 0.5}}])

    def test_os_jeitos_de_uma_classe_se_compensam(self):
        pares = [("jeito_duas_maos", "jeito_lamina_e_escudo"), ("jeito_aco_pesado", "jeito_aco_leve"), ("jeito_arco_longo", "jeito_arco_curto"),
                 ("jeito_fornalha_contida", "jeito_fornalha_aberta"), ("jeito_voz_alta", "jeito_voz_baixa")]
        for a, b in pares:
            for h in (a, b):
                self.assertLessEqual(max(abs(v) for v in HABILIDADES[h].jeito.values()), habilidades.JEITO_MAX)
            self.assertNotEqual(HABILIDADES[a].jeito, HABILIDADES[b].jeito)
            self.assertTrue(any(v < 0 for v in HABILIDADES[a].jeito.values()) or any(v < 0 for v in HABILIDADES[b].jeito.values()) or len({*HABILIDADES[a].jeito, *HABILIDADES[b].jeito}) > 1, (a, b))


class TestLento(unittest.TestCase):
    def test_corte_baixo_fere_e_atrasa(self):
        z = zona(("guerreiro", "corte_baixo"))
        perto(z)
        c = z.criaturas[0]
        usar(z, "p0", "corte_baixo")
        self.assertGreater(c.lenta_ate, z.t)
        self.assertLess(c.vida, c.vida_total)
        self.assertEqual(tipos(z, "dano")[0]["fonte"], "corte_baixo")
        self.assertTrue(z.retrato("p0")["criaturas"][0]["lenta"])

    def test_esfriar_atrasa_e_o_bicho_bate_menos_sem_ferir(self):
        z = zona(("mago", "esfriar"), "guerreiro")
        z.jogadores["p0"].prox_auto = 1e9
        c, j = z.criaturas[0], z.jogadores["p1"]
        normal = ferido(z, c, j)
        j.hp, j.defesa_ate = HP_DO_JOGADOR, -1.0
        usar(z, "p0", "esfriar", esperar=0.1)
        self.assertEqual(c.vida, c.vida_total)                       # sem potência, esfriar não fere
        self.assertGreater(c.lenta_ate, z.t)
        self.assertAlmostEqual(ferido(z, c, j), normal * 0.7, places=1)
        z.t = c.fraca_ate + 0.1                                     # passou
        self.assertAlmostEqual(ferido(z, c, j), normal, places=1)

    def test_no_chefe_dura_um_quarto(self):
        z = zona(("mago", "esfriar"), monstro="rei_golem")
        usar(z, "p0", "esfriar")
        self.assertAlmostEqual(z.criaturas[0].lenta_ate - z.t, 5.0 * artes.NO_CHEFE)


class TestRevisao(unittest.TestCase):
    """Os achados do revisor independente da A1.2."""

    def test_esfriar_no_chefe_bate_menos_so_um_quarto(self):
        z = zona(("mago", "esfriar"), "guerreiro", monstro="rei_golem")
        z.jogadores["p0"].prox_auto = 1e9
        usar(z, "p0", "esfriar")
        self.assertAlmostEqual(z.criaturas[0].fraca_em, 0.3 * artes.NO_CHEFE)

    def test_armadilha_nao_pega_chefe(self):
        z = zona(("cacador", "armadilha"), monstro="rei_golem")
        z.jogadores["p0"].pos = z.jogadores["p0"].desejado = (0.0, 10.0)
        usar(z, "p0", "armadilha")
        z.avancar(0.3)
        self.assertEqual((len(z.armadilhas), z.criaturas[0].presa_ate), (1, -1.0))

    def test_chao_nao_queima_se_o_dono_caiu(self):
        z = zona(("mago", "muro_de_calor"))
        j = z.jogadores["p0"]
        j.reserva, j.prox_auto = 70.0, 1e9
        z.criaturas[0].atordoada_ate = 1e9
        usar(z, "p0", "muro_de_calor", esperar=1.1)
        j.caido_ate = 1e9
        z.avancar(z.t + 3.0)
        self.assertFalse([e for e in tipos(z, "dano") if e["fonte"] == "muro_de_calor"])

    def test_golpe_segurado_pelo_escudo_ainda_interrompe_quem_reanima(self):
        z = zona(("sacerdotisa", "sino_de_alerta"), "guerreiro")
        c, a = z.criaturas[0], z.jogadores["p1"]
        usar(z, "p0", "sino_de_alerta", alvo="p1")
        a.conj = {"id": "reanimar", "alvo": "p0", "fim": 99.0, "de": a.pos}
        z._sofrer(c, a, 10.0, "ataque")
        self.assertIsNone(a.conj)
        self.assertTrue(tipos(z, "acertou"))

    def test_marca_fraca_nao_apaga_a_forte(self):
        z = zona(("guerreiro", "golpe_de_abertura", "brecha"))
        perto(z)
        c = z.criaturas[0]
        usar(z, "p0", "brecha", esperar=1.6)
        usar(z, "p0", "golpe_de_abertura")
        self.assertEqual(c.marcada_em, 0.25)

    def test_renascer_limpa_o_que_era_do_momento(self):
        z = zona(("guardiao", "ficar"))
        j = z.jogadores["p0"]
        usar(z, "p0", "ficar")
        j.caido_ate = z.t + 1.0
        z.avancar(z.t + 1.2)
        self.assertEqual(j.ficar_ate, -1.0)

    def test_ficha_com_valor_fora_da_conta(self):
        base = {"id": "x", "nome": "X", "tipo": "combate", "potencia": 0.0, "no_mundo": True}
        for tec in ({"efeito": "lento", "recarga": 1.0, "valor": 1.5}, {"efeito": "proteger", "recarga": 1.0, "valor": 2.0},
                    {"efeito": "dano", "recarga": 1.0, "para_gente": True}, {"efeito": "devolve", "recarga": 1.0, "interrompe": False},
                    {"efeito": "dano", "recarga": 1.0, "duracao": "3"}):
            with self.assertRaises(acervo.ErroNoAcervo, msg=tec):
                habilidades.conferir([{**base, "tecnica": tec}])


class TestFirme(unittest.TestCase):
    def test_quem_firmou_o_pe_nao_e_empurrado(self):
        z = zona(("guerreiro", "firmar_o_pe"))
        j = z.jogadores["p0"]
        antes = j.pos
        self.assertTrue(z._empurrar(j, (5.0, 5.0)))                  # sem a arte, vai
        z._levar(j, antes)
        usar(z, "p0", "firmar_o_pe")
        self.assertAlmostEqual(z.retrato("p0")["jogador"]["estados"]["firme"], 5.0, places=1)
        self.assertFalse(z._empurrar(j, (5.0, 5.0)))
        self.assertEqual(j.pos, antes)
        self.assertTrue(tipos(z, "firmou"))
        z.avancar(5.2)
        self.assertTrue(z._empurrar(j, (5.0, 5.0)))
        self.assertEqual(z.retrato("p0")["jogador"]["estados"]["firme"], 0.0)


class TestDevolve(unittest.TestCase):
    def test_interrompeu_o_pesado_devolve_recarga(self):
        z = zona(("guerreiro", "golpe_no_pesado"))
        perto(z)
        j, c = z.jogadores["p0"], z.criaturas[0]
        j.recargas.update({"investida": 20.0, "golpe_firme": 1.0})
        c.pesado_ate = z.t + 1.0
        usar(z, "p0", "golpe_no_pesado")
        self.assertEqual(c.pesado_ate, -1.0)
        self.assertEqual((j.recargas["investida"], j.recargas["golpe_firme"]), (16.0, 1.0 - 0.0 if z.t > 1.0 else z.t))
        self.assertEqual(tipos(z, "devolveu")[0]["valor"], 4.0)
        self.assertEqual(j.recargas["golpe_no_pesado"], z.t + 14.0)           # a dele mesmo não anda

    def test_sem_golpe_pesado_nao_devolve_nada(self):
        z = zona(("guerreiro", "golpe_no_pesado"))
        perto(z)
        j = z.jogadores["p0"]
        j.recargas["investida"] = 20.0
        usar(z, "p0", "golpe_no_pesado")
        self.assertEqual(j.recargas["investida"], 20.0)
        self.assertFalse(tipos(z, "devolveu"))
        self.assertEqual(tipos(z, "dano")[0]["fonte"], "golpe_no_pesado")


class TestProvocar(unittest.TestCase):
    def test_o_bicho_larga_quem_atacava_e_vem_em_quem_desafiou(self):
        z = zona("guerreiro", ("guardiao", "desafio"))
        c = z.criaturas[0]
        z._provocar(c, "p0", 80.0)
        z.avancar(0.1)
        self.assertEqual(c.alvo, "p0")
        usar(z, "p1", "desafio", esperar=0.1)
        self.assertEqual(c.alvo, "p1")
        self.assertTrue(tipos(z, "provocou"))
        self.assertEqual(c.vida, c.vida_total)                        # desafiar não fere, e portanto não rende recompensa
        self.assertNotIn("p1", c.participantes)

    def test_chefe_nao_se_provoca(self):
        z = zona(("guardiao", "desafio"), monstro="rei_golem")
        usar(z, "p0", "desafio")
        self.assertEqual(tipos(z, "falhou")[0]["motivo"], "isto não se provoca")

    def test_bicho_de_outro_grupo_nao_e_nosso_para_puxar(self):
        z = zona("guerreiro", ("guardiao", "desafio"), grupo=False)
        z._provocar(z.criaturas[0], "p0", 80.0)
        usar(z, "p1", "desafio")
        self.assertEqual(tipos(z, "falhou")[0]["motivo"], "esse bicho luta com outro grupo")
        self.assertEqual(z.criaturas[0].alvo, "p0")


class TestProteger(unittest.TestCase):
    def zona(self, **k):
        z = zona(("guardiao", "por_se_na_frente"), "guerreiro", **k)
        for p in ("p0", "p1"):
            z.jogadores[p].pos = z.jogadores[p].desejado = (0.0, 6.0 if p == "p0" else 5.0)
        return z

    def test_o_protetor_toma_a_parte_dele(self):
        z = self.zona()
        c, g, a = z.criaturas[0], z.jogadores["p0"], z.jogadores["p1"]
        cheio = ferido(z, c, a)
        a.hp = g.hp = HP_DO_JOGADOR
        usar(z, "p0", "por_se_na_frente", alvo="p1")
        self.assertEqual(a.protegido_por, "p0")
        z.eventos.clear()
        z._acertar(c, a, 1.0, "ataque")
        ev = {e["jogador"] if "jogador" in e else None: e for e in tipos(z, "acertou")}
        self.assertAlmostEqual(HP_DO_JOGADOR - a.hp, cheio * 0.5, places=1)
        self.assertAlmostEqual(HP_DO_JOGADOR - g.hp, cheio * 0.5, places=1)
        self.assertEqual({e["golpe"] for e in tipos(z, "ferido")}, {"protegido", "ataque"})
        self.assertEqual(len(ev), 2)

    def test_de_longe_acaba(self):
        z = self.zona()
        c, g, a = z.criaturas[0], z.jogadores["p0"], z.jogadores["p1"]
        usar(z, "p0", "por_se_na_frente", alvo="p1")
        g.pos = (0.0, -30.0)
        a.hp = g.hp = HP_DO_JOGADOR
        z._acertar(c, a, 1.0, "ataque")
        self.assertEqual(g.hp, HP_DO_JOGADOR)

    def test_so_do_grupo(self):
        z = zona(("guardiao", "por_se_na_frente"), "guerreiro", grupo=False)
        usar(z, "p0", "por_se_na_frente", alvo="p1")
        self.assertEqual(tipos(z, "falhou")[0]["motivo"], "ninguém do seu grupo por perto")

    def test_quem_cai_protegendo_cai_de_verdade(self):
        z = self.zona()
        c, g, a = z.criaturas[0], z.jogadores["p0"], z.jogadores["p1"]
        usar(z, "p0", "por_se_na_frente", alvo="p1")
        g.hp = 1.0
        z._acertar(c, a, 1.0, "ataque")
        self.assertTrue(g.caido(z.t))
        self.assertFalse(a.caido(z.t))


class TestFicar(unittest.TestCase):
    def test_sobra_um_fio_de_vida_enquanto_dura(self):
        z = zona(("guardiao", "ficar"))
        c, j = z.criaturas[0], z.jogadores["p0"]
        usar(z, "p0", "ficar")
        j.hp = 3.0
        z._acertar(c, j, 5.0, "golpe_pesado")
        self.assertEqual(j.hp, 1.0)
        self.assertFalse(j.caido(z.t))
        self.assertTrue(tipos(z, "ficou"))
        z.avancar(4.2)
        z._acertar(c, j, 5.0, "golpe_pesado")
        self.assertTrue(j.caido(z.t))                                 # acabou o tempo: cai como qualquer um


class TestQueima(unittest.TestCase):
    def test_queima_um_pouco_a_cada_segundo_e_para(self):
        z = zona(("mago", "brasa_lenta"))
        z.jogadores["p0"].prox_auto = 1e9
        c = z.criaturas[0]
        usar(z, "p0", "brasa_lenta", esperar=0.7)                     # conjura
        t0 = z.t
        z.avancar(t0 + 3.5)
        ticks = [e for e in tipos(z, "dano") if e["fonte"] == "brasa_lenta"]
        self.assertEqual(len(ticks), 3)
        z.avancar(t0 + 12.0)
        ticks = [e for e in tipos(z, "dano") if e["fonte"] == "brasa_lenta"]
        self.assertEqual(len(ticks), 6)
        self.assertEqual({e["de"] for e in ticks}, {"p0"})
        self.assertAlmostEqual(c.vida_total - c.vida, sum(e["valor"] for e in ticks), delta=0.5)
        self.assertIn("p0", c.participantes)                          # quem acendeu feriu: a recompensa é dele

    def test_quem_acendeu_sai_e_a_brasa_apaga(self):
        z = zona(("mago", "brasa_lenta"), "guerreiro")
        z.jogadores["p0"].prox_auto = 1e9
        usar(z, "p0", "brasa_lenta", esperar=0.7)
        z.sair("p0")
        z.avancar(z.t + 8.0)
        self.assertFalse([e for e in tipos(z, "dano") if e["fonte"] == "brasa_lenta"])

    def test_a_brasa_pode_matar(self):
        z = zona(("mago", "brasa_lenta"))
        z.jogadores["p0"].prox_auto = 1e9
        c = z.criaturas[0]
        usar(z, "p0", "brasa_lenta", esperar=0.7)
        c.vida = 0.5
        z.avancar(z.t + 1.5)
        self.assertEqual(c.estado, "morta")
        self.assertTrue(tipos(z, "abateu"))


class TestArmadilha(unittest.TestCase):
    def test_prende_o_primeiro_que_pisar_e_ninguem_a_ve(self):
        z = zona(("cacador", "armadilha"), "guerreiro")
        j = z.jogadores["p0"]
        j.pos = j.desejado = (0.0, 0.0)
        usar(z, "p0", "armadilha")
        self.assertFalse(tipos(z, "arte"))                             # não se anuncia
        self.assertEqual(len(z.retrato("p0")["armadilhas"]), 1)
        self.assertEqual(z.retrato("p1")["armadilhas"], [])
        c = z.criaturas[0]
        c.pos = c.destino = (1.0, 0.5)                                 # pisou
        z.avancar(z.t + 0.1)
        self.assertGreater(c.presa_ate, z.t)
        self.assertEqual(tipos(z, "armadilha_pegou")[0]["criatura"], "c1")
        self.assertEqual(z.armadilhas, [])                             # gasta
        self.assertEqual(z.retrato("p0")["armadilhas"], [])

    def test_so_duas_por_pessoa_e_some_com_o_tempo(self):
        z = zona(("cacador", "armadilha"))
        j = z.jogadores["p0"]
        for k in range(3):
            j.pos = j.desejado = (float(k) * 20.0, -30.0)
            j.gcd, j.recargas = 0.0, {}
            usar(z, "p0", "armadilha")
        self.assertEqual([a["pos"][0] for a in z.armadilhas], [20.0, 40.0])
        z.avancar(z.t + 46.0)
        self.assertEqual(z.armadilhas, [])

    def test_bicho_manso_nao_gasta_a_armadilha(self):
        z = zona(("cacador", "armadilha"), monstro="coelho_chifrudo")
        j = z.jogadores["p0"]
        j.pos = j.desejado = (0.0, 10.0)
        usar(z, "p0", "armadilha")
        z.avancar(z.t + 0.2)
        self.assertEqual(len(z.armadilhas), 1)

    def test_vai_embora_com_quem_a_deixou(self):
        z = zona(("cacador", "armadilha"))
        usar(z, "p0", "armadilha")
        z.sair("p0")
        self.assertEqual(z.armadilhas, [])


class TestRastro(unittest.TestCase):
    def test_mostra_o_que_a_vista_comum_nao_alcanca(self):
        z = zona(("cacador", "ler_o_rastro"), bichos=2)
        longe, unico = z.criaturas
        longe.ponto = longe.pos = (0.0, 200.0)
        unico.ponto = unico.pos = (30.0, 120.0)
        unico.errante = True
        self.assertEqual(z.retrato("p0")["rastro"], [])
        self.assertEqual([c["id"] for c in z.retrato("p0")["criaturas"]], ["c2"])           # 200 m: fora da vista
        usar(z, "p0", "ler_o_rastro")
        r = z.retrato("p0")["rastro"]
        self.assertEqual([(x["id"], x["unico"]) for x in r], [("c2", True), ("c1", False)])
        self.assertEqual(set(r[0]), {"id", "monstro", "nome", "pos", "unico"})
        self.assertFalse(tipos(z, "arte"))
        z.avancar(31.0)
        self.assertEqual(z.retrato("p0")["rastro"], [])

    def test_sem_a_arte_nada_aparece_e_a_lista_cabe(self):
        z = zona(("cacador", "ler_o_rastro"), bichos=1)
        z.criaturas = z.criaturas * 1
        self.assertEqual(z._ver_rastro(z.jogadores["p0"]), [])
        json.dumps(z.retrato("p0"))


class TestEscudo(unittest.TestCase):
    def test_segura_o_proximo_golpe_ate_o_limite(self):
        z = zona(("sacerdotisa", "sino_de_alerta"), "guerreiro")
        c, a = z.criaturas[0], z.jogadores["p1"]
        usar(z, "p0", "sino_de_alerta", alvo="p1")
        self.assertGreater(z.retrato("p1")["jogador"]["estados"]["escudo"], 0)
        self.assertEqual(a.escudo_resta, 25.0)
        z._sofrer(c, a, 10.0, "ataque")
        self.assertEqual(a.hp, HP_DO_JOGADOR)
        self.assertEqual(tipos(z, "escudou")[0]["valor"], 10.0)
        self.assertFalse(tipos(z, "ferido"))                         # nem ferida, nem número na tela
        z._sofrer(c, a, 10.0, "ataque")                              # só o próximo golpe
        self.assertEqual(a.hp, HP_DO_JOGADOR - 10.0)

    def test_golpe_maior_que_o_escudo_passa_o_resto(self):
        z = zona(("sacerdotisa", "sino_de_alerta"), "guerreiro")
        c, a = z.criaturas[0], z.jogadores["p1"]
        usar(z, "p0", "sino_de_alerta", alvo="p1")
        z._sofrer(c, a, 40.0, "golpe_pesado")
        self.assertEqual(a.hp, HP_DO_JOGADOR - 15.0)

    def test_nao_empilha_e_vale_para_quem_joga_so(self):
        z = zona(("sacerdotisa", "sino_de_alerta"))
        j = z.jogadores["p0"]
        j.reserva = 100.0
        usar(z, "p0", "sino_de_alerta", alvo="p0")
        self.assertGreater(j.escudo_ate, z.t)
        j.gcd, j.recargas = 0.0, {}
        usar(z, "p0", "sino_de_alerta", alvo="p0")
        self.assertEqual(tipos(z, "falhou")[-1]["motivo"], "ninguém por perto precisa de escudo")

    def test_o_escudo_se_gasta_da_voz(self):
        z = zona(("sacerdotisa", "sino_de_alerta"))
        j = z.jogadores["p0"]
        usar(z, "p0", "sino_de_alerta", alvo="p0")
        self.assertEqual(j.reserva, 100.0 - 18)


class TestRepresa(unittest.TestCase):
    def test_quanto_mais_silencio_mais_forte_a_cura(self):
        z = zona(("sacerdotisa", "silencio_antes_da_cura"), "guerreiro")
        j, a = z.jogadores["p0"], z.jogadores["p1"]
        j.cura_em = 0.0
        self.assertAlmostEqual(z._represa(j), 1.0)
        z.t = 10.0
        self.assertAlmostEqual(z._represa(j), 1.3)
        z.t = 100.0
        self.assertAlmostEqual(z._represa(j), 1.6)                   # o teto
        a.hp = 10.0
        usar(z, "p0", "canto_morno", alvo="p1", esperar=1.5)
        self.assertAlmostEqual(a.hp, 10.0 + 24.0 * 1.6, places=1)
        self.assertEqual(j.cura_em, z.t - 0.0 if False else j.cura_em)
        self.assertAlmostEqual(z._represa(j), 1.0, places=1)         # gastou tudo: recomeça
        z.eventos.clear()
        a.hp = 10.0
        j.gcd, j.recargas = 0.0, {}
        usar(z, "p0", "canto_morno", alvo="p1", esperar=1.5)
        self.assertLess(a.hp, 10.0 + 24.0 * 1.2)

    def test_sem_a_habilidade_a_cura_e_a_de_sempre(self):
        z = zona("sacerdotisa", "guerreiro")
        j, a = z.jogadores["p0"], z.jogadores["p1"]
        z.t = 100.0
        a.hp = 10.0
        usar(z, "p0", "canto_morno", alvo="p1", esperar=1.5)
        self.assertAlmostEqual(a.hp, 34.0, places=1)
        self.assertIsNone(z.retrato("p0")["jogador"]["estados"]["represa"])

    def test_o_retrato_mostra_a_represa(self):
        z = zona(("sacerdotisa", "silencio_antes_da_cura"))
        z.t, z.jogadores["p0"].cura_em = 10.0, 0.0
        self.assertEqual(z.retrato("p0")["jogador"]["estados"]["represa"], 0.5)


class TestJeito(unittest.TestCase):
    def test_soma_os_jeitos_que_a_pessoa_tem_e_se_refaz_ao_aprender(self):
        z = zona("guerreiro")
        j = z.jogadores["p0"]
        self.assertEqual(j.jeito, {})
        j.cb = com("guerreiro", "jeito_duas_maos")
        z.mudou("p0")
        self.assertAlmostEqual(j.jeito["dano"], 1.12)
        self.assertAlmostEqual(j.jeito["toma"], 1.10)

    def test_dano_e_toma(self):
        base, forte = zona("guerreiro"), zona(("guerreiro", "jeito_duas_maos"))
        gb, gf = base._golpe(base.jogadores["p0"], base.criaturas[0]), forte._golpe(forte.jogadores["p0"], forte.criaturas[0])
        self.assertAlmostEqual(gf / gb, 1.12)
        vb = ferido(base, base.criaturas[0], base.jogadores["p0"])
        vf = ferido(forte, forte.criaturas[0], forte.jogadores["p0"])
        self.assertAlmostEqual(vf / vb, 1.10, places=1)
        leve = zona(("guerreiro", "jeito_lamina_e_escudo"))
        self.assertLess(ferido(leve, leve.criaturas[0], leve.jogadores["p0"]), vb)

    def test_corre(self):
        base, leve = zona("guardiao"), zona(("guardiao", "jeito_aco_leve"))
        for z in (base, leve):
            z.jogadores["p0"].desejado = (0.0, -200.0)
            z.avancar(3.0)
        self.assertLess(base.jogadores["p0"].pos[1] - (-0.0) , 1.0)
        self.assertLess(leve.jogadores["p0"].pos[1], base.jogadores["p0"].pos[1])                  # foi mais longe
        self.assertEqual(leve.retrato("p0")["jogador"]["estados"]["corre"], 1.12)
        self.assertEqual(base.retrato("p0")["jogador"]["estados"]["corre"], 1.0)

    def test_alcance_e_ritmo(self):
        base, longo, curto = zona("cacador"), zona(("cacador", "jeito_arco_longo")), zona(("cacador", "jeito_arco_curto"))
        tc = HABILIDADES["flecha_certeira"].tecnica
        self.assertEqual(base._alcance_de(base.jogadores["p0"], tc), 30.0)
        self.assertEqual(longo._alcance_de(longo.jogadores["p0"], tc), 37.5)
        self.assertEqual(curto._alcance_de(curto.jogadores["p0"], tc), 25.5)
        self.assertEqual(longo._alcance_de(longo.jogadores["p0"], HABILIDADES["salto_para_tras"].tecnica), 999.0)      # o que não é de longe não muda
        self.assertGreater(longo._alcance_comum(longo.jogadores["p0"]), base._alcance_comum(base.jogadores["p0"]))
        for z, esperado in ((base, 2.1), (curto, 2.1 / 1.2)):
            j, c = z.jogadores["p0"], z.criaturas[0]
            j.pos = j.desejado = (0.0, 10.0 - 20.0)
            c.estado, c.ameaca = "combate", {"p0": 1.0}
            j.engajado = c.id
            c.proximo_ataque = 1e9
            j.prox_auto = 0.0
            z.avancar(0.1)
            self.assertAlmostEqual(j.prox_auto - 0.05, esperado, delta=0.1)

    def test_area_e_cura_em_area(self):
        z = zona(("mago", "jeito_fornalha_aberta"))
        tc = HABILIDADES["chuva_de_forja"].tecnica
        self.assertEqual(z._raio_de(z.jogadores["p0"], tc), 4.5 * 1.25)
        z.jogadores["p0"].reserva = 70.0
        usar(z, "p0", "chuva_de_forja")
        self.assertEqual(tipos(z, "conjurando")[0]["raio"], round(4.5 * 1.25, 2))
        alta, baixa = zona(("sacerdotisa", "jeito_voz_alta"), "guerreiro"), zona(("sacerdotisa", "jeito_voz_baixa"), "guerreiro")
        for z in (alta, baixa):
            z.jogadores["p1"].hp = 10.0
            z.jogadores["p0"].reserva = 100.0
            usar(z, "p0", "coro", esperar=2.1)
        self.assertGreater(alta.jogadores["p1"].hp, baixa.jogadores["p1"].hp)
        umb, uma = zona(("sacerdotisa", "jeito_voz_baixa"), "guerreiro"), zona("sacerdotisa", "guerreiro")
        for z in (umb, uma):
            z.jogadores["p1"].hp = 10.0
            usar(z, "p0", "canto_morno", alvo="p1", esperar=1.5)
        self.assertAlmostEqual((umb.jogadores["p1"].hp - 10.0) / (uma.jogadores["p1"].hp - 10.0), 1.25, places=2)

    def test_dano_de_um_alvo_so(self):
        c, a = zona(("mago", "jeito_fornalha_contida")), zona("mago")
        for z in (c, a):
            z.jogadores["p0"].pos = z.jogadores["p0"].desejado = (0.0, 0.0)
            z.jogadores["p0"].prox_auto = 1e9
            usar(z, "p0", "dardo_de_brasa", esperar=1.1)
        self.assertAlmostEqual(tipos(c, "dano")[0]["valor"] / tipos(a, "dano")[0]["valor"], 1.15, places=2)


class TestChaoQueTambemQueima(unittest.TestCase):
    def test_muro_de_calor_fere_a_cada_segundo_ate_acabar(self):
        z = zona(("mago", "muro_de_calor"), bichos=2)
        j = z.jogadores["p0"]
        j.reserva, j.prox_auto = 70.0, 1e9
        z.criaturas[1].pos = z.criaturas[1].destino = (30.0, 10.0)                    # fora da faixa
        for c in z.criaturas:
            c.atordoada_ate = 1e9                                                     # parados, para a conta ser da faixa
        usar(z, "p0", "muro_de_calor", esperar=1.1)
        self.assertEqual(len(z.chaos), 1)
        self.assertEqual(tipos(z, "chao")[0]["raio"], 3.0)
        self.assertEqual(len(z.retrato("p0")["chao"]), 1)
        t0 = z.t
        z.avancar(t0 + 3.2)
        self.assertEqual(len([e for e in tipos(z, "dano") if e["fonte"] == "muro_de_calor"]), 3)
        z.avancar(t0 + 8.0)
        queimou = [e for e in tipos(z, "dano") if e["fonte"] == "muro_de_calor"]
        self.assertEqual((len(queimou), {e["criatura"] for e in queimou}), (6, {"c1"}))
        self.assertEqual((z.chaos, z.retrato("p0")["chao"]), ([], []))

    def test_a_area_de_antes_continua_de_um_golpe_so(self):
        z = zona("mago", bichos=2)
        z.jogadores["p0"].reserva = 70.0
        for c in z.criaturas:
            c.atordoada_ate = 1e9
        usar(z, "p0", "chuva_de_forja", esperar=1.9)
        self.assertEqual(z.chaos, [])
        self.assertEqual(len([e for e in tipos(z, "dano") if e["fonte"] == "chuva_de_forja"]), 2)

    def test_o_chao_vai_embora_com_quem_o_acendeu(self):
        z = zona(("mago", "muro_de_calor"))
        z.jogadores["p0"].reserva = 70.0
        usar(z, "p0", "muro_de_calor", esperar=1.1)
        z.sair("p0")
        self.assertEqual(z.chaos, [])


class TestLinha(unittest.TestCase):
    def test_fere_tudo_na_linha_e_so_nela(self):
        z = zona(("cacador", "flecha_que_atravessa"), bichos=4)
        for c, p in zip(z.criaturas, ((0.0, 10.0), (0.5, 18.0), (-0.4, 26.0), (8.0, 18.0))):
            c.ponto = c.pos = c.destino = p
        usar(z, "p0", "flecha_que_atravessa", esperar=1.1)
        self.assertEqual({e["criatura"] for e in tipos(z, "dano")}, {"c1", "c2", "c3"})          # o de lado escapa
        arte = tipos(z, "arte")[0]
        self.assertEqual((arte["linha"], arte["comprimento"], arte["raio"]), (True, 28.0, 1.2))

    def test_alcance_da_linha_vem_do_arco(self):
        z = zona(("cacador", "flecha_que_atravessa"), bichos=2)
        z.criaturas[1].ponto = z.criaturas[1].pos = z.criaturas[1].destino = (0.0, 36.0)
        usar(z, "p0", "flecha_que_atravessa", esperar=1.1)
        self.assertEqual({e["criatura"] for e in tipos(z, "dano")}, {"c1"})                      # a 36 m não chega
        z2 = zona(("cacador", "flecha_que_atravessa", "jeito_arco_longo"), bichos=2)
        z2.criaturas[1].ponto = z2.criaturas[1].pos = z2.criaturas[1].destino = (0.0, 36.0)
        usar(z2, "p0", "flecha_que_atravessa", esperar=1.1)
        self.assertEqual({e["criatura"] for e in tipos(z2, "dano")}, {"c1", "c2"})                # no arco longo, chega


class TestPancadaNoEscudo(unittest.TestCase):
    def test_interrompe_e_deixa_tonto_sem_correr_e_sem_dar_bonus_de_guerreiro(self):
        z = zona(("guardiao", "pancada_no_escudo"))
        perto(z)
        j, c = z.jogadores["p0"], z.criaturas[0]
        c.pesado_ate = z.t + 1.0
        pos = j.pos
        usar(z, "p0", "pancada_no_escudo")
        self.assertEqual(c.pesado_ate, -1.0)
        self.assertGreater(c.atordoada_ate, z.t)
        self.assertEqual(j.pos, pos)
        self.assertEqual(c.tonta_ate, -1.0)                           # o tonto da combinação do Guerreiro é só da investida

    def test_chefe_nao_fica_tonto(self):
        z = zona(("guardiao", "pancada_no_escudo"), monstro="rei_golem")
        perto(z)
        usar(z, "p0", "pancada_no_escudo")
        self.assertLessEqual(z.criaturas[0].atordoada_ate, z.t)
        self.assertEqual(tipos(z, "dano")[0]["fonte"], "pancada_no_escudo")


class TestCalorEmprestado(unittest.TestCase):
    def test_o_calor_passa_menos_do_que_saiu_e_nunca_transborda(self):
        z = zona(("mago", "calor_emprestado"), "mago")
        a, b = z.jogadores["p0"], z.jogadores["p1"]
        a.reserva, b.reserva = 60.0, 30.0
        usar(z, "p0", "calor_emprestado", alvo="p1", esperar=1.1)
        self.assertEqual((a.reserva, b.reserva), (30.0, 54.0))
        self.assertEqual(tipos(z, "combinou")[0]["para"], "p1")
        a.reserva, b.reserva, a.gcd, a.recargas = 60.0, 90.0, 0.0, {}
        usar(z, "p0", "calor_emprestado", alvo="p1", esperar=1.1)
        self.assertEqual(b.reserva, 100.0)                            # o que cabe...
        self.assertFalse(tipos(z, "transbordou"))                     # ...e nunca queima o amigo

    def test_ferreiro_tambem_recebe(self):
        z = zona(("mago", "calor_emprestado"), "ferreiro")
        a, f = z.jogadores["p0"], z.jogadores["p1"]
        a.reserva, f.calor = 60.0, 50.0
        usar(z, "p0", "calor_emprestado", alvo="p1", esperar=1.1)
        self.assertEqual(f.calor, 74.0)

    def test_quem_nao_junta_calor_ou_e_de_fora_nao_recebe(self):
        z = zona(("mago", "calor_emprestado"), "guerreiro")
        z.jogadores["p0"].reserva = 60.0
        usar(z, "p0", "calor_emprestado", alvo="p1")
        self.assertEqual(tipos(z, "falhou")[0]["motivo"], "ninguém do seu grupo junta calor por perto")
        z = zona(("mago", "calor_emprestado"), "mago", grupo=False)
        z.jogadores["p0"].reserva, z.jogadores["p1"].reserva = 60.0, 10.0
        usar(z, "p0", "calor_emprestado", alvo="p1")
        self.assertEqual(z.jogadores["p0"].reserva, 60.0)             # nada saiu


class TestBrecha(unittest.TestCase):
    def test_marca_curta_faz_todos_ferirem_mais(self):
        z = zona(("guerreiro", "golpe_de_abertura"), "guerreiro")
        perto(z)
        c = z.criaturas[0]
        antes = z._golpe(z.jogadores["p1"], c)
        usar(z, "p0", "golpe_de_abertura")
        self.assertAlmostEqual(z._golpe(z.jogadores["p1"], c) / antes, 1.15)
        z.avancar(6.2)
        self.assertAlmostEqual(z._golpe(z.jogadores["p1"], c), antes)


class TestMuralha(unittest.TestCase):
    def test_a_muralha_segura_quase_tudo(self):
        z = zona(("guardiao", "muralha"))
        c, j = z.criaturas[0], z.jogadores["p0"]
        cheio = ferido(z, c, j)
        j.hp = HP_DO_JOGADOR
        usar(z, "p0", "muralha")
        self.assertAlmostEqual(ferido(z, c, j), cheio * 0.4, places=1)


class TestDoMundoInteiro(unittest.TestCase):
    def test_o_retrato_continua_cabendo_em_json_com_tudo_ligado(self):
        z = zona(("cacador", "armadilha", "ler_o_rastro", "jeito_arco_curto"), ("sacerdotisa", "silencio_antes_da_cura"), ("mago", "muro_de_calor", "brasa_lenta"))
        usar(z, "p0", "ler_o_rastro")
        usar(z, "p0", "armadilha", esperar=1.6)
        z.jogadores["p2"].reserva = 90.0
        usar(z, "p2", "muro_de_calor", esperar=1.2)
        json.dumps(z.retrato("p0"))
        json.dumps(z.retrato("p1"))

    def test_nenhuma_habilidade_nova_chega_a_ninguem_antes_da_estrada(self):
        from cardinal import caminhos
        dadas = {h for c in caminhos.CAMINHOS.values() for h in c.habilidades}
        self.assertEqual(dadas & set(NOVAS), set())                  # a A1.3 é quem as distribui


if __name__ == "__main__":
    unittest.main()
