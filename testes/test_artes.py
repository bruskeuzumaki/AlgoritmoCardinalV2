"""Os três caminhos novos: o calor do mago, o silêncio do caçador e a voz da sacerdotisa."""
import json
import math
import re
import unittest

from cardinal import acervo, artes, caminhos, habilidades, silencio
from cardinal import zona_viva as zv
from cardinal.bestiario import BESTIARIO
from cardinal.combate_classico import barra_de_habilidades
from cardinal.servico import ErroDoServico
from estudos.caminhos import combatente, lutar
from testes.test_divida import Jogo

M = {m.id: m for m in BESTIARIO}


def zona(*quem, monstro="golem_de_minerio", grupo=True, bichos=1):
    """A zona parada, com um bicho em (0, 10) e cada pessoa em (2i, 0)."""
    z = zv.ZonaViva("campo_aberto", 5, lambda: (M[monstro], 1.0, False), lambda c, p: {x: {"xp": 1.0, "drops": []} for x in p},
                    grupo_de=(lambda p: "g") if grupo else None)
    z.criaturas = z.criaturas[:bichos]
    for i, c in enumerate(z.criaturas):
        c.ponto = c.pos = c.destino = (i * 2.0, 10.0)
    for i, q in enumerate(quem):
        j = z.entrar(f"p{i}", combatente(q))
        j.pos = j.desejado = (i * 2.0, 0.0)
        j.ultimo_dano = 999.0                                        # sem a cura de quem descansa
    return z


def usar(z, pid, hid, alvo="c1", esperar=0.0):
    z.aplicar(pid, {"tipo": "habilidade", "id": hid, "alvo": alvo})
    if esperar:
        z.avancar(z.t + esperar)


def tipos(z, t):
    return [e for e in z.eventos if e["tipo"] == t]


class TestCouraca(unittest.TestCase):
    def test_quem_esta_perto_ve_a_pessoa_se_fechar(self):
        z = zona("guerreiro", "guerreiro")
        z._efeito(z.jogadores["p0"], habilidades.HABILIDADES["couraca_de_ferro"], None)
        visto = [e for e in z.retrato("p1")["eventos"] if e["tipo"] == "arte"]
        self.assertEqual([("couraca_de_ferro", "p0")], [(e["id"], e["jogador"]) for e in visto])
        self.assertFalse([e for e in z.retrato("p1")["eventos"] if e["tipo"] == "efeito"])            # até quando dura, só ela sabe


class TestFichas(unittest.TestCase):
    def test_textos(self):
        textos = [x for c in caminhos.CAMINHOS.values() for x in (c.nome, c.dom, c.texto)] + [x for h in habilidades.HABILIDADES.values() for x in (h.nome, h.texto)]
        for x in textos:
            self.assertIsNone(re.search(r"[\d{}_]", x), x)
            for p in ("sorte", "juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro"):
                self.assertNotIn(p, x.lower(), x)

    def test_toda_habilidade_de_um_caminho_vai_para_a_barra_e_se_explica(self):
        for c in caminhos.CAMINHOS.values():
            barra = barra_de_habilidades(combatente(c.id))
            self.assertEqual([b["id"] for b in barra], list(c.habilidades))
            self.assertTrue(all(b["texto"] for b in barra), c.id)

    def test_ficha_torta(self):
        h, c = acervo.ler("habilidades")[-1], acervo.ler("caminhos")[-1]
        for troca in ({"tecnica": {"efeito": "voar", "recarga": 1}}, {"tecnica": {"recarga": 1, "cor": 2}}, {"tipo": "x"}, {"tecnica": None}):
            with self.assertRaises(acervo.ErroNoAcervo):
                habilidades.conferir([{**h, **troca}])
        for troca in ({"na_mao": "colher"}, {"habilidades": ["voar"]}, {"folego": {"cor": 1}}, {"no_mundo": False}, {"classe": "divina"}):
            with self.assertRaises(acervo.ErroNoAcervo):
                caminhos.conferir([{**c, **troca}])

    def test_todo_efeito_tem_quem_o_faca(self):
        for h in habilidades.HABILIDADES.values():
            if h.no_mundo:
                self.assertTrue(hasattr(artes.Artes, "_arte_" + h.tecnica.efeito), h.id)

    def test_ninguem_do_mesmo_degrau_destoa(self):
        tempos = {q: sum(lutar(q, "golem_de_minerio", 7 + k)[0] for k in range(4)) / 4 for q in ("guerreiro", "mago", "cacador", "sacerdotisa")}
        self.assertLess(max(tempos.values()), 3.5 * min(tempos.values()), tempos)


class TestMago(unittest.TestCase):
    def test_o_dardo_devolve_calor_e_gasta_tempo(self):
        z = zona("mago")
        j = z.jogadores["p0"]
        usar(z, "p0", "dardo_de_brasa", esperar=0.5)
        self.assertEqual((j.reserva, len(tipos(z, "dano"))), (30.0, 0))
        z.jogadores["p0"].prox_auto = 99.0                             # só o dardo
        z.avancar(1.1)
        self.assertEqual((j.reserva, tipos(z, "dano")[0]["fonte"], tipos(z, "arte")[0]["sobre"]), (44.0, "dardo_de_brasa", "c1"))

    def test_sem_calor_nao_chove(self):
        z = zona("mago")
        usar(z, "p0", "chuva_de_forja")
        self.assertIn("calor", tipos(z, "falhou")[0]["motivo"])

    def test_a_chuva_cai_onde_o_chao_se_marcou(self):
        z = zona("mago", bichos=3)
        z.jogadores["p0"].reserva = 70.0
        usar(z, "p0", "chuva_de_forja")
        self.assertEqual((tipos(z, "conjurando")[0]["pos"], tipos(z, "conjurando")[0]["raio"]), ([0.0, 10.0], 4.5))
        for c in z.criaturas[1:]:
            c.pos = c.destino = (c.pos[0], 24.0)                          # dois saíram a tempo
            c.proxima_vagada = 99.0
        z.criaturas[0].proxima_vagada = 99.0
        z.avancar(1.9)
        self.assertEqual({e["criatura"] for e in tipos(z, "dano")}, {"c1"})

    def test_em_brasa_fere_mais_e_se_queima(self):
        z = zona("mago")
        j, h = z.jogadores["p0"], habilidades.HABILIDADES["dardo_de_brasa"]
        frio = z._multiplicador(j, h)
        j.reserva = 85.0
        self.assertAlmostEqual(z._multiplicador(j, h) / frio, 1.25)
        j.ultimo_golpe = 0.0
        z.avancar(1.0)
        self.assertLess(j.hp, 99.0)

    def test_transbordar_doi_e_nunca_derruba(self):
        z = zona("mago")
        j = z.jogadores["p0"]
        j.reserva, j.hp = 95.0, 5.0
        z._ganhar(j, 20.0)
        self.assertEqual((j.hp, j.reserva, len(tipos(z, "transbordou"))), (1.0, artes.DEPOIS_DE_TRANSBORDAR, 1))

    def test_a_ultima_fornalha_gasta_tudo_e_apaga(self):
        z = zona("mago", bichos=2)
        j = z.jogadores["p0"]
        j.reserva = 78.0
        usar(z, "p0", "ultima_fornalha", esperar=1.3)
        self.assertEqual((j.reserva, {e["criatura"] for e in tipos(z, "dano")}), (0.0, {"c1", "c2"}))
        z._ganhar(j, 30.0)
        self.assertEqual(j.reserva, 0.0)
        self.assertGreater(z.retrato("p0")["jogador"]["reserva"]["apagado"], 0)

    def test_junto_da_fornalha_o_calor_vem_sozinho(self):
        z = zona("mago")
        z.criaturas, z.jogadores["p0"].ultimo_dano = [], -99.0
        z.fogos = ((1.0, 1.0),)
        z.avancar(20.0)
        self.assertAlmostEqual(z.jogadores["p0"].reserva, 75.0, delta=0.6)
        z.fogos = ()
        z.avancar(60.0)
        self.assertAlmostEqual(z.jogadores["p0"].reserva, 30.0)

    def test_o_passo_leva_para_longe_e_atrasa_quem_vinha(self):
        z = zona("mago")
        j, c = z.jogadores["p0"], z.criaturas[0]
        z._provocar(c, "p0", 1.0)
        c.pos = (0.0, 2.0)
        salto = j.salto
        usar(z, "p0", "passo_de_cinza")
        self.assertAlmostEqual(math.dist(j.pos, (0.0, 0.0)), 9.0, 1)
        self.assertLess(j.pos[1], -8.0)
        self.assertEqual((j.salto, z.t < c.lenta_ate), (salto + 1, True))

    def test_tocar_de_longe_pede_que_pare(self):
        z = zona("mago")
        j, c = z.jogadores["p0"], z.criaturas[0]
        z._provocar(c, "p0", 1.0)
        j.engajado, c.presa_ate, j.andou_em = "c1", 99.0, 0.0
        for k in range(20):
            z.aplicar("p0", {"tipo": "posicao", "x": (k % 2) * 0.6, "z": 0.0})
            z.avancar(z.t + 0.1)
        self.assertEqual(tipos(z, "dano"), [])
        z.avancar(z.t + 1.0)
        self.assertEqual(len(tipos(z, "dano")), 1)


class TestCacador(unittest.TestCase):
    def test_a_primeira_flecha_vale_mais(self):
        danos = []
        for viu in (False, True):
            z = zona("cacador")
            if viu:
                z._provocar(z.criaturas[0], "p0", 0.1)
                z.criaturas[0].presa_ate = 99.0
            usar(z, "p0", "flecha_certeira", esperar=1.6)
            danos.append(next(e["valor"] for e in tipos(z, "dano") if e["fonte"] == "flecha_certeira"))
        self.assertAlmostEqual(danos[0] / danos[1], 1.4, 1)

    def test_a_presa_marcada_apanha_mais_de_todos(self):
        z = zona("cacador", "guerreiro")
        j, c = z.jogadores["p1"], z.criaturas[0]
        antes = z._golpe(j, c)
        usar(z, "p0", "marcar_a_presa")
        self.assertAlmostEqual(z._golpe(j, c) / antes, 1.12)
        self.assertTrue(z.retrato("p1")["criaturas"][0]["marcada"])

    def test_o_laco_prende_e_num_chefe_quase_nada(self):
        for monstro, dura in (("golem_de_minerio", 4.0), ("rei_golem", 1.0)):
            z = zona("cacador", monstro=monstro)
            c = z.criaturas[0]
            usar(z, "p0", "laco")
            self.assertAlmostEqual(c.presa_ate - z.t, dura)
            onde = c.pos
            z.avancar(0.9)
            self.assertEqual((c.pos, c.estado), (onde, "combate"))

    def test_depois_do_salto_a_flecha_sai_na_hora(self):
        z = zona("cacador")
        usar(z, "p0", "salto_para_tras", esperar=1.6)
        usar(z, "p0", "flecha_certeira")
        self.assertIsNone(z.jogadores["p0"].conj)
        self.assertEqual(len(tipos(z, "dano")), 1)

    def test_quase_nao_se_ouve(self):
        barulho = {}
        for q in ("cacador", "guerreiro", "mago"):
            s = silencio.Silencio(5, {"fim": ""}, lambda p, v: None, lambda p, e: {}, por_lugar=1e6)
            j = s.entrar("a", combatente(q))
            j.pos = j.desejado = (0.0, 32.0)
            j.reserva = 50.0
            s._tentar(j, habilidades.HABILIDADES[caminhos.CAMINHOS[q].habilidades[0]], silencio.ELE)
            barulho[q] = s.barulho["a"]
        self.assertLess(barulho["cacador"], silencio.OUVE)
        self.assertLess(barulho["guerreiro"], barulho["mago"])


class TestSacerdotisa(unittest.TestCase):
    def test_cura_quem_mais_precisa_do_grupo_primeiro(self):
        z = zona("sacerdotisa", "guerreiro", "guerreiro")
        z.grupo_de = {"p0": "g", "p1": "g"}.get
        z.jogadores["p1"].hp, z.jogadores["p2"].hp = 50.0, 40.0              # o de fora está um pouco pior
        usar(z, "p0", "canto_morno", None, 1.5)
        self.assertAlmostEqual(z.jogadores["p1"].hp, 74.0, 0)
        z.jogadores["p1"].hp, z.jogadores["p2"].hp = 50.0, 20.0              # agora está muito pior
        usar(z, "p0", "canto_morno", None, 1.5)
        self.assertGreater(z.jogadores["p2"].hp, 40.0)

    def test_da_para_escolher_quem(self):
        z = zona("sacerdotisa", "guerreiro", "guerreiro")
        z.jogadores["p1"].hp, z.jogadores["p2"].hp = 20.0, 60.0
        usar(z, "p0", "canto_morno", "p2", 1.5)
        self.assertGreater(z.jogadores["p2"].hp, 80.0)

    def test_sem_ferido_nao_gasta_voz(self):
        z = zona("sacerdotisa")
        usar(z, "p0", "canto_morno", None, 1.5)
        self.assertEqual((z.jogadores["p0"].reserva, tipos(z, "falhou")[0]["motivo"]), (100.0, "ninguém por perto está ferido"))

    def test_o_repique_soa_por_um_tempo_e_o_coro_alcanca_todos(self):
        z = zona("sacerdotisa", "guerreiro", "guerreiro")
        z.criaturas = []
        for j in z.jogadores.values():
            j.hp = 40.0
        usar(z, "p0", "repique", "p1", 7.5)
        self.assertAlmostEqual(z.jogadores["p1"].hp, 68.0, 0)
        usar(z, "p0", "coro", None, 2.1)
        self.assertEqual([round(j.hp) for j in z.jogadores.values()], [60, 88, 60])

    def test_chama_de_volta_quem_caiu_mesmo_de_longe_e_de_fora_do_grupo(self):
        z = zona("sacerdotisa", "guerreiro", grupo=False)
        o = z.jogadores["p1"]
        o.pos = o.desejado = (15.0, 0.0)
        o.hp, o.caido_ate = 0.0, 99.0
        usar(z, "p0", "chamar_de_volta", None, 2.3)
        self.assertEqual((o.caido(z.t), o.hp >= 60.0), (False, True))

    def test_curar_quem_luta_e_lutar(self):
        """O bicho repara em quem cura, e a recompensa vem."""
        z = zona("sacerdotisa", "guerreiro")
        c, o = z.criaturas[0], z.jogadores["p1"]
        z._ferir(o, c, 1.0, "automatico")
        o.hp = 50.0
        usar(z, "p0", "canto_morno", None, 1.5)
        self.assertIn("p0", c.participantes)
        self.assertGreater(c.ameaca["p0"], 0.0)

    def test_a_nota_corta_o_golpe_pesado(self):
        z = zona("sacerdotisa")
        c = z.criaturas[0]
        z._provocar(c, "p0", 1.0)
        c.pesado_ate = z.t + 1.0
        usar(z, "p0", "nota_aguda")
        self.assertEqual((c.pesado_ate, len(tipos(z, "interrompeu"))), (-1.0, 1))


class TestNoServico(unittest.TestCase):
    def test_entra_no_mundo_com_a_barra_e_a_reserva(self):
        for q, nome in (("mago", "Calor"), ("sacerdotisa", "Voz"), ("cacador", None)):
            g = Jogo()
            t = g.s.novo_visitante(q)["token"]
            r = g.s.entrar_na_zona(t, "campo_aberto")
            self.assertEqual([b["id"] for b in r["barra"]], list(caminhos.CAMINHOS[q].habilidades))
            self.assertEqual((r["retrato"]["jogador"]["reserva"] or {}).get("nome"), nome)
            json.dumps(r)
            with self.assertRaisesRegex(ErroDoServico, "mundo aberto"):
                g.s.iniciar_luta(t, "campo_aberto")
            with self.assertRaisesRegex(ErroDoServico, "mundo aberto"):
                g.s.iniciar_treino(t, "golpe")
        self.assertTrue(g.s.zonas_compartilhadas["campo_aberto"]["viva"].fogos)

    def test_o_caminho_sobrevive_ao_banco(self):
        g = Jogo()
        t = g.s.novo_visitante("mago")["token"]
        r = g.s._registro(g.s.visitantes[t], g.s.mundo_id)
        self.assertEqual(g.s._do_registro(t, json.loads(json.dumps(r))).combatente.caminho, "mago")


if __name__ == "__main__":
    unittest.main()
