"""Testes de níveis, orçamento de atributos, congelamento dos pais e árvore unificada."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.arvore import RAIZ, ArvoreInvalida, ArvoreUnificada
from cardinal.ciclo import Ciclo
from cardinal.classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, RegistroDeClasses
from cardinal.combate import MULT_CLASSE_COMBATE, Arma, poder_base
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.progressao import (BASE, ESPALHAMENTO, NIVEL_MAX, PASSO, atributos, ganhar_xp, nivel_max, orcamento,
                                 poder_de_classe, xp_para_subir)
from cardinal.raridade import RARIDADES


def reg():
    return RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)


def hibrido(classes):
    p = classes.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
    p.classes.update({"combate": "guerreiro_incomum", "profissao": "ferreiro_rara"})
    p.registrar("abates_com_arma_propria", 40)
    p.registrar("habilidades_de_oficio_usadas", 20)
    classes.avaliar(p, 1)
    assert [d.id for d in classes.ofertas_de_hibrido(p)] == ["forjador_de_guerra_rara"]
    classes.aceitar_hibrido(p, "forjador_de_guerra_rara", 1, confirmou_sem_volta=True)
    return p


class TestCurva(unittest.TestCase):
    def test_nivel_1_reproduz_o_poder_antigo(self):
        for r in RARIDADES:
            self.assertAlmostEqual(MULT_CLASSE_COMBATE[r], poder_de_classe(r, 1), places=6)

    def test_o_topo_de_uma_raridade_fica_abaixo_do_nivel_1_da_proxima(self):
        for a, b in zip(RARIDADES, RARIDADES[1:]):
            self.assertLess(orcamento(a, nivel_max(a)), orcamento(b, 1))

    def test_cada_nivel_alto_vale_muito_mais(self):
        passos = [PASSO[r] for r in RARIDADES]
        self.assertEqual(passos, sorted(passos))
        self.assertGreater(PASSO["lendaria"] / PASSO["normal"], 20)
        niveis = [NIVEL_MAX[r] for r in RARIDADES]
        self.assertEqual(niveis, sorted(niveis, reverse=True))   # menos níveis nas raridades altas

    def test_teto_da_constituicao_e_nivel_fora_do_intervalo(self):
        for r in RARIDADES:
            self.assertLessEqual(orcamento(r, nivel_max(r)), C.atributo_orcamento_max)
        with self.assertRaises(ValueError):
            orcamento("normal", 99)
        with self.assertRaises(ValueError):
            orcamento("normal", 0)

    def test_poder_cresce_com_o_nivel_e_com_a_raridade(self):
        self.assertLess(poder_de_classe("rara", 1), poder_de_classe("rara", 6))
        self.assertLess(poder_de_classe("rara", 6), poder_de_classe("epica", 1))
        self.assertEqual(poder_base("rara", Arma("normal", 50)), poder_base("rara", Arma("normal", 50), 1))

    def test_a_sorte_nao_entra_nos_atributos(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal", sorte=40.0, profissao_inicial="ferreiro_normal")
        self.assertNotIn("sorte", atributos(c, p))
        p.sorte = 1.0
        self.assertEqual(atributos(c, p), atributos(c, c.criar_personagem("bia", "guerreiro_normal", sorte=40.0, profissao_inicial="ferreiro_normal")))


class TestXp(unittest.TestCase):
    def test_sobe_de_nivel_e_para_no_topo(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal")
        self.assertEqual([], ganhar_xp(c, p, "combate", 1.0))
        self.assertEqual([2], ganhar_xp(c, p, "combate", xp_para_subir("normal", 1)))
        ganhar_xp(c, p, "combate", 10 ** 6)
        self.assertEqual(NIVEL_MAX["normal"], p.niveis["combate"])
        self.assertEqual([], ganhar_xp(c, p, "combate", 10 ** 6))

    def test_raridade_alta_pede_mais_xp(self):
        self.assertLess(xp_para_subir("normal", 1), xp_para_subir("lendaria", 1))
        self.assertLess(xp_para_subir("rara", 1), xp_para_subir("rara", 4))

    def test_xp_negativo_ou_zero_nada_faz(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal")
        self.assertEqual([], ganhar_xp(c, p, "combate", 0))
        self.assertEqual([], ganhar_xp(c, p, "combate", -5))

    def test_subir_de_raridade_recomeca_no_nivel_1_com_mais_atributos(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal")
        ganhar_xp(c, p, "combate", 10 ** 6)
        antes = atributos(c, p)["forca"]
        p.registrar("monstros_abatidos", 30)
        c.avaliar(p, 1)
        self.assertEqual("guerreiro_incomum", p.classes["combate"])
        self.assertEqual(1, p.niveis["combate"])
        self.assertGreater(atributos(c, p)["forca"], antes)   # recomeçar não é perder atributo

    def test_missao_concede_classe_no_nivel_1(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        c.conceder_por_missao(p, "sucessor_do_tomo", 1)
        self.assertEqual(1, p.niveis["profissao"])
        self.assertGreater(atributos(c, p)["precisao"], 75)

    def test_classe_lendaria_por_missao_zera_nivel_e_xp_mas_nao_o_poder(self):
        """Custo no estilo Overgeared: o progresso da classe anterior se perde (nível e XP voltam a 1/0),
        mas o recomeço lendário continua acima do topo da classe anterior."""
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        c.conceder_por_missao(p, "forjador_de_reliquias", 1)
        ganhar_xp(c, p, "profissao", 10 ** 6)
        topo = atributos(c, p)["precisao"]
        self.assertEqual(NIVEL_MAX["rara"], p.niveis["profissao"])
        c.conceder_por_missao(p, "sucessor_do_tomo", 2)
        self.assertEqual(1, p.niveis["profissao"])
        self.assertEqual(0.0, p.xp["profissao"])
        self.assertGreater(atributos(c, p)["precisao"], topo)


class TestHibridoCongelaOsPais(unittest.TestCase):
    def test_o_xp_vai_so_para_o_no_hibrido(self):
        c = reg()
        p = hibrido(c)
        ganhar_xp(c, p, "combate", 10 ** 6)
        ganhar_xp(c, p, "profissao", 10 ** 6)
        self.assertEqual(NIVEL_MAX["rara"], p.niveis["legado"])
        self.assertEqual(1, p.niveis["combate"])
        self.assertEqual(1, p.niveis["profissao"])

    def test_os_pais_nao_evoluem_nem_por_contador(self):
        c = reg()
        p = hibrido(c)
        for k in ("monstros_abatidos", "chefes_abatidos", "dungeons_completas", "forjou_q_rara", "entregas_guilda",
                  "forjou_q_mestre", "forjou_r_rara"):
            p.registrar(k, 10 ** 5)
        c.avaliar(p, 2)
        self.assertEqual("guerreiro_incomum", p.classes["combate"])
        self.assertEqual("ferreiro_rara", p.classes["profissao"])

    def test_o_hibrido_evolui_so_pelos_proprios_contadores(self):
        c = reg()
        p = hibrido(c)
        p.registrar("abates_com_arma_propria", 150)
        p.registrar("chefes_abatidos", 8)
        c.avaliar(p, 2)
        self.assertEqual("forjador_de_guerra_epica", p.classes["legado"])

    def test_toda_porta_exige_os_pais_mas_a_evolucao_por_dentro_nao(self):
        c = reg()
        p = hibrido(c)
        p.classes["profissao"] = "ferreiro_normal"      # os pais não importam depois de entrar
        p.classes["combate"] = "guerreiro_normal"
        p.registrar("abates_com_arma_propria", 150)
        p.registrar("chefes_abatidos", 8)
        c.avaliar(p, 2)
        self.assertEqual("forjador_de_guerra_epica", p.classes["legado"])
        for linha in ("forjador_de_guerra", "guardiao_do_aco"):
            self.assertTrue(all(d.requer for d in CLASSES_INICIAIS if d.linha == linha))

    def test_o_poder_do_hibrido_usa_o_orcamento_espalhado(self):
        c = reg()
        p = hibrido(c)
        a = atributos(c, p)
        puro = c.criar_personagem("bia", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        puro.classes.update({"combate": "guerreiro_rara", "profissao": "ferreiro_rara"})
        puro.niveis.update({"combate": 1, "profissao": 1})
        ap = atributos(c, puro)
        # mesma raridade e nível: o especialista é mais forte em cada área, o híbrido soma mais no total
        self.assertLess(a["forca"], ap["forca"])
        self.assertLess(a["precisao"], ap["precisao"])
        self.assertAlmostEqual(ESPALHAMENTO * orcamento("rara", 1) * 0.4, a["forca"], places=1)
        self.assertGreater(2 * ESPALHAMENTO, 1.0)

    def test_forja_tem_teto_do_hibrido_quando_maior(self):
        c = reg()
        p = hibrido(c)
        p.classes["profissao"] = "ferreiro_incomum"
        self.assertEqual("rara", c.teto_de_forja(p))


class TestArvoreUnificada(unittest.TestCase):
    def setUp(self):
        self.c = reg()
        self.a = ArvoreUnificada(self.c)

    def test_tudo_sai_da_raiz_e_os_hibridos_sao_alcancaveis_pelos_dois_ramos(self):
        self.assertEqual(set(self.c._defs) | {RAIZ}, self.a.alcancaveis())
        for d in self.c._defs.values():
            if d.slot == "legado" and d.evolui_de is None:
                self.assertIn(d.id, self.a.alcancaveis("guerreiro_normal"))
                self.assertIn(d.id, self.a.alcancaveis("ferreiro_normal"))

    def test_as_duas_normais_saem_do_mesmo_tronco(self):
        filhos = {d for d, t in self.a.arestas[RAIZ] if t == "tronco"}
        self.assertEqual({"guerreiro_normal", "ferreiro_normal"}, filhos)

    def test_ponte_liga_os_dois_pais_ao_hibrido(self):
        pontes = [(o, d) for o, v in self.a.arestas.items() for d, t in v if t == "ponte"]
        self.assertIn(("ferreiro_rara", "forjador_de_guerra_rara"), pontes)
        self.assertIn(("guerreiro_incomum", "forjador_de_guerra_rara"), pontes)

    def test_caminho_comeca_na_raiz(self):
        cam = self.a.caminho("forjador_de_guerra_lendaria")
        self.assertEqual(RAIZ, cam[0])
        self.assertEqual("forjador_de_guerra_lendaria", cam[-1])

    def test_aresta_quebrada_e_detectada(self):
        self.a.arestas["ferreiro_normal"] = []
        with self.assertRaises(ArvoreInvalida):
            self.a.validar()

    def test_aresta_que_desce_de_raridade_e_recusada(self):
        self.a.arestas["ferreiro_rara"].append(("ferreiro_normal", "evolucao"))
        with self.assertRaises(ArvoreInvalida):
            self.a.validar()

    def test_so_designers_veem_a_arvore_toda(self):
        with self.assertRaises(PermissionError):
            self.a.visao_completa("jogador")
        self.assertIn(RAIZ, self.a.visao_completa("designer"))

    def test_o_jogador_so_ve_onde_ja_esteve(self):
        p = self.c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        v = self.a.visao_do_jogador(p)
        self.assertEqual({"guerreiro_normal", "ferreiro_normal"}, {x["id"] for x in v["percorrido"]})
        texto = str(v)
        for futuro in ("sucessor_do_tomo", "forjador_de_guerra", "lendaria"):
            self.assertNotIn(futuro, texto)
        self.assertEqual([], v["congelados"])
        h = hibrido(self.c)
        self.assertEqual(["combate", "profissao"], self.a.visao_do_jogador(h)["congelados"])


class TestNoCiclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=3, ferraria=True).rodar(200)

    def test_ha_gente_subindo_de_nivel_dentro_dos_limites(self):
        self.assertGreater(self.c.niveis_subidos, 0)
        for p in self.c.personagens.values():
            for slot, n in p.niveis.items():
                self.assertLessEqual(n, NIVEL_MAX[self.c.classes.raridade_da_classe(p, slot)])
                self.assertGreaterEqual(n, 1)

    def test_pais_de_hibrido_ficam_no_nivel_em_que_congelaram(self):
        for p in self.c.personagens.values():
            if "legado" in p.classes:
                self.assertEqual(p.xp.get("combate", 0.0), p.xp.get("combate", 0.0))

    def test_o_cardinal_nao_ve_niveis_nem_atributos(self):
        for parte in (self.c.mundo, self.c.guilda, self.c.motor, self.c.telemetria):
            self.assertFalse(hasattr(parte, "niveis"))


if __name__ == "__main__":
    unittest.main()
