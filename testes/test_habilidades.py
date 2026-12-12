"""Testes das linhagens, habilidades, poder de combate e da caça livre."""

from __future__ import annotations

import dataclasses
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import BESTIARIO
from cardinal.cacada_livre import CAPACIDADE, ENCONTROS, MundoAberto, expedicao
from cardinal.ciclo import Ciclo
from cardinal.classes import CLASSES_INICIAIS, ClasseDef, RegistroDeClasses
from cardinal.combate import (ARMA_PADRAO, Arma, p_vitoria, poder_base, poder_do_monstro,
                              poder_do_personagem, resolver)
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.habilidades import HABILIDADES
from cardinal.raridade import indice

REG = RegistroDeClasses(CLASSES_INICIAIS)


def pers(prof="ferreiro_normal", comb="guerreiro_normal", arma=None, calor=0.0, sorte=10.0, jid="x"):
    p = REG.criar_personagem(jid, "guerreiro_normal", sorte=sorte, profissao_inicial="ferreiro_normal")
    p.classes["profissao"], p.classes["combate"] = prof, comb
    p.arma, p.calor = arma, calor
    return p


class TestEstruturaDasClasses(unittest.TestCase):
    def test_validacoes_de_linhagem(self):
        with self.assertRaises(ValueError):  # linhagem sem exigir outras árvores
            RegistroDeClasses([ClasseDef("l", "L", "legado", "rara", "l", condicoes=({"contador": "a", "min": 1},))])
        with self.assertRaises(ValueError):  # só linhagem cruza árvores
            RegistroDeClasses([ClasseDef("x", "X", "profissao", "rara", "x", condicoes=({"contador": "a", "min": 1},),
                                         requer=(("combate", "g", "rara"),))])
        with self.assertRaises(ValueError):  # limite inválido
            RegistroDeClasses([ClasseDef("n", "N", "profissao", "normal", "n", limite_portadores=0)])

    def test_conteudo_de_linhagens_e_habilidades_e_coerente(self):
        for d in CLASSES_INICIAIS:
            for h in d.habilidades:
                self.assertIn(h, HABILIDADES)
            for slot, linha, r in d.requer:
                indice(r)  # raridade válida
                self.assertTrue(any(x.slot == slot and x.linha == linha for x in CLASSES_INICIAIS))
        self.assertEqual({"forjador_de_guerra", "guardiao_do_aco"},
                         {d.linha for d in CLASSES_INICIAIS if d.slot == "legado"})
        for d in CLASSES_INICIAIS:
            if d.slot == "legado":
                self.assertGreaterEqual(indice(d.raridade), indice("rara"))

    def test_linhagem_exige_as_duas_arvores(self):
        p = REG.criar_personagem("j", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        p.classes["profissao"] = "ferreiro_rara"   # só a árvore de ofício avançou
        p.registrar("abates_com_arma_propria", 100)
        p.registrar("habilidades_de_oficio_usadas", 100)
        self.assertEqual([], REG.ofertas_de_hibrido(p))
        p.classes["combate"] = "guerreiro_incomum"
        REG.avaliar(p, 2)
        self.assertNotIn("legado", p.classes)   # o híbrido nunca vem sozinho: é uma escolha
        self.assertEqual(["forjador_de_guerra_rara"], [d.id for d in REG.ofertas_de_hibrido(p)])
        REG.aceitar_hibrido(p, "forjador_de_guerra_rara", 3, confirmou_sem_volta=True)
        self.assertEqual("forjador_de_guerra_rara", p.classes["legado"])

    def test_linhagem_tambem_tem_limitacao_que_perde_para_sempre(self):
        p = REG.criar_personagem("j", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        p.classes["profissao"], p.classes["combate"] = "ferreiro_rara", "guerreiro_incomum"
        p.registrar("mortes", 61)  # estoura a limitação da linhagem
        p.registrar("abates_com_arma_propria", 100)
        p.registrar("habilidades_de_oficio_usadas", 100)
        self.assertEqual([], [d for d in REG.avaliar(p, 1) if d.slot == "legado"])
        self.assertIn("forjador_de_guerra_rara", p.perdidas)

    def test_a_descricao_publica_da_linhagem_nao_vaza_nada(self):
        pub = REG.descricao_publica("forjador_de_guerra_lendaria")
        self.assertEqual({"id", "nome", "raridade", "slot"}, set(pub))
        with self.assertRaises(PermissionError):
            REG.definicao_completa("forjador_de_guerra_lendaria", "jogador")

    def test_habilidades_de_degraus_anteriores_continuam(self):
        p = pers("ferreiro_epica", "guerreiro_rara")
        hs = REG.habilidades_de(p)
        for h in ("olho_de_ferreiro", "brasa_na_lamina", "martelo_de_batalha", "golpe_firme", "investida"):
            self.assertIn(h, hs)
        self.assertNotIn("forja_de_campo", hs)


class TestLimiteDePortadores(unittest.TestCase):
    def mini(self, limite):
        return RegistroDeClasses([
            ClasseDef("a_normal", "A", "profissao", "normal", "a"),
            ClasseDef("a_lend", "A!", "profissao", "lendaria", "a", "a_normal",
                      condicoes=({"contador": "x", "min": 1},), limite_portadores=limite),
        ])

    def test_sem_teto_todos_que_cumprem_recebem(self):
        r = self.mini(None)
        ps = [r.criar_personagem(f"j{i}", "a_normal") for i in range(3)]
        for p in ps:
            p.registrar("x")
            self.assertEqual(1, len(r.avaliar(p, 1)))
        self.assertEqual(3, r.portadores["a_lend"])

    def test_com_teto_o_proximo_espera_sem_perder_a_chance(self):
        r = self.mini(1)
        a, b = r.criar_personagem("a", "a_normal"), r.criar_personagem("b", "a_normal")
        a.registrar("x"); b.registrar("x")
        self.assertEqual(1, len(r.avaliar(a, 1)))
        self.assertEqual([], r.avaliar(b, 1))
        self.assertNotIn("a_lend", b.perdidas)       # esperar não é perder
        self.assertEqual(1, r.portadores["a_lend"])

    def test_contagem_de_portadores_acompanha_a_evolucao(self):
        r = self.mini(None)
        p = r.criar_personagem("a", "a_normal")
        self.assertEqual(1, r.portadores["a_normal"])
        p.registrar("x")
        r.avaliar(p, 1)
        self.assertEqual(0, r.portadores["a_normal"])
        self.assertEqual(1, r.portadores["a_lend"])


class TestHabilidades(unittest.TestCase):
    def test_tipos_e_custos(self):
        for h in HABILIDADES.values():
            self.assertIn(h.tipo, ("combate", "oficio", "hibrida"))
            if h.tipo == "hibrida":
                self.assertTrue(h.exige_obra_propria)
                self.assertGreater(h.custo_calor, 0)
            if h.tipo == "combate":
                self.assertEqual(0.0, h.custo_calor)
                self.assertFalse(h.exige_obra_propria)

    def test_potencia_cresce_com_a_raridade_da_classe_nos_dois_lados(self):
        for ids in (("brasa_na_lamina", "martelo_de_batalha", "forja_de_campo"),
                    ("golpe_firme", "investida", "lamina_ressoante", "juramento_de_aco")):
            pot = [HABILIDADES[i].potencia for i in ids]
            self.assertEqual(pot, sorted(pot))

    def test_habilidade_hibrida_so_vale_com_arma_propria_e_calor(self):
        arma_propria = Arma("rara", 90, True)
        sem_calor = pers("ferreiro_rara", arma=arma_propria, calor=0.0)
        outra_arma = pers("ferreiro_rara", arma=Arma("rara", 90, False), calor=100.0)
        completo = pers("ferreiro_rara", arma=arma_propria, calor=100.0)
        base = poder_base("normal", arma_propria)
        _, u1 = poder_do_personagem(REG, sem_calor)
        _, u2 = poder_do_personagem(REG, outra_arma)
        p3, u3 = poder_do_personagem(REG, completo)
        self.assertNotIn("brasa_na_lamina", u1)
        self.assertEqual([], u2)
        self.assertIn("brasa_na_lamina", u3)
        self.assertGreater(p3, base * 1.3)

    def test_usar_habilidade_gasta_calor_e_conta_para_a_classe(self):
        p = pers("ferreiro_rara", arma=Arma("rara", 80, True), calor=50.0)
        poder_do_personagem(REG, p)
        self.assertAlmostEqual(50.0 - 12.0, p.calor)
        self.assertEqual(2, p.contagem("habilidades_de_oficio_usadas"))  # olho de ferreiro + brasa

    def test_precisao_do_gesto_importa(self):
        a = pers("ferreiro_rara", arma=Arma("rara", 80, True), calor=50.0)
        b = pers("ferreiro_rara", arma=Arma("rara", 80, True), calor=50.0)
        self.assertGreater(poder_do_personagem(REG, a, precisao=1.0)[0], poder_do_personagem(REG, b, precisao=0.0)[0])

    def test_o_teto_da_constituicao_limita_o_multiplicador(self):
        c = dataclasses.replace(C, habilidade_potencia_max=1.2)
        p = pers("ferreiro_epica", "guerreiro_epica", arma=Arma("epica", 100, True), calor=100.0)
        poder, usadas = poder_do_personagem(REG, p, precisao=1.0, c=c)
        self.assertTrue(usadas)
        self.assertLessEqual(poder, poder_base("epica", p.arma) * 1.2 + 1e-9)

    def test_o_ferreiro_lutador_perde_do_especialista_no_combate_puro(self):
        especialista = pers("ferreiro_normal", "guerreiro_epica")
        ferreiro = pers("ferreiro_epica", "guerreiro_normal", arma=Arma("rara", 90, True), calor=100.0)
        sem_obra = pers("ferreiro_epica", "guerreiro_normal")
        self.assertLess(poder_do_personagem(REG, ferreiro)[0], poder_do_personagem(REG, especialista)[0])
        self.assertLess(poder_do_personagem(REG, sem_obra)[0], poder_do_personagem(REG, ferreiro)[0])

    def test_a_linhagem_so_vence_o_especialista_usando_a_propria_obra(self):
        especialista = pers("ferreiro_normal", "guerreiro_epica")
        linhagem = pers("ferreiro_epica", "guerreiro_rara", arma=Arma("rara", 90, True), calor=100.0)
        linhagem.classes["legado"] = "forjador_de_guerra_epica"
        sem_obra = pers("ferreiro_epica", "guerreiro_rara", arma=None, calor=100.0)
        sem_obra.classes["legado"] = "forjador_de_guerra_epica"
        self.assertGreater(poder_do_personagem(REG, linhagem)[0], poder_do_personagem(REG, especialista)[0])
        self.assertLess(poder_do_personagem(REG, sem_obra)[0], poder_do_personagem(REG, especialista)[0])

    def test_sem_usar_habilidades_so_ha_poder_base(self):
        p = pers("ferreiro_epica", arma=Arma("rara", 90, True), calor=100.0)
        poder, usadas = poder_do_personagem(REG, p, usar_habilidades=False)
        self.assertEqual([], usadas)
        self.assertEqual(100.0, p.calor)
        self.assertAlmostEqual(poder_base("normal", p.arma), poder)

    def test_arma_melhor_aumenta_o_poder_base(self):
        self.assertGreater(poder_base("normal", Arma("rara", 90)), poder_base("normal", Arma("normal", 50)))
        self.assertEqual(poder_base("normal", None), poder_base("normal", ARMA_PADRAO))


class TestLuta(unittest.TestCase):
    def test_probabilidade_e_monotona_e_limitada(self):
        for perigo in (0.2, 0.6, 0.95):
            ps = [p_vitoria(x, perigo) for x in (0.5, 1, 2, 4, 8, 50)]
            self.assertEqual(ps, sorted(ps))
            self.assertTrue(all(0.05 <= v <= 0.97 for v in ps))
        self.assertGreater(p_vitoria(3, 0.2), p_vitoria(3, 0.9))
        self.assertGreater(poder_do_monstro(0.9), poder_do_monstro(0.2))

    def test_resolver_segue_a_probabilidade(self):
        rng = random.Random(1)
        n = sum(resolver(2.0, 0.5, rng) for _ in range(4000))
        self.assertAlmostEqual(p_vitoria(2.0, 0.5), n / 4000, delta=0.03)


class TestMundoAberto(unittest.TestCase):
    def test_abater_reduz_e_nao_passa_de_zero(self):
        m = MundoAberto()
        cap = CAPACIDADE["lobo_cinzento"]
        self.assertEqual(cap, m.disponivel("lobo_cinzento"))
        m.abater("lobo_cinzento")
        self.assertEqual(cap - 1, m.disponivel("lobo_cinzento"))
        for _ in range(cap - 1):
            m.abater("lobo_cinzento")
        with self.assertRaises(ValueError):
            m.abater("lobo_cinzento")

    def test_regeneracao_gradual_e_com_teto(self):
        m = MundoAberto()
        for _ in range(30):
            m.abater("javali_de_ferro") if m.disponivel("javali_de_ferro") else None
        vazio = m.disponivel("javali_de_ferro")
        m.avancar()
        self.assertGreater(m.disponivel("javali_de_ferro"), vazio)
        for _ in range(100):
            m.avancar()
        self.assertEqual(CAPACIDADE["javali_de_ferro"], m.disponivel("javali_de_ferro"))

    def test_o_chefe_demora_a_voltar(self):
        m = MundoAberto()
        m.abater("rei_golem")
        for dia in range(1, 8):
            m.avancar()
            if dia < 5:
                self.assertEqual(0, m.disponivel("rei_golem"), dia)
        self.assertEqual(1, m.disponivel("rei_golem"))


class TestExpedicao(unittest.TestCase):
    def forte(self, jid, sorte=10.0):
        p = pers("ferreiro_normal", "guerreiro_lendaria", jid=jid, sorte=sorte)
        p.classes["combate"] = "guerreiro_lendaria"
        return p

    def test_chefe_exige_grupo(self):
        solo = [(self.forte("a"), 0.9)]
        e = expedicao("dungeon", solo, REG, MundoAberto(), random.Random(1))
        self.assertFalse(e.chefe_abatido)
        trio = [(self.forte(x), 0.9) for x in "abc"]
        achou = any(expedicao("dungeon", [(self.forte(x), 0.9) for x in "abc"], REG, MundoAberto(),
                              random.Random(s)).chefe_abatido for s in range(20))
        self.assertTrue(achou)

    def test_derrota_conta_morte_para_todos_e_encerra(self):
        class SempreFalha(random.Random):
            def random(self):
                return 0.999
        grupo = [(pers(jid=x), 0.5) for x in "ab"]
        e = expedicao("campo_aberto", grupo, REG, MundoAberto(), SempreFalha(1))
        self.assertTrue(e.morreu)
        self.assertEqual(1, e.encontros)
        self.assertTrue(all(p.contagem("mortes") == 1 for p, _ in grupo))

    def test_vitorias_alimentam_os_contadores_da_classe(self):
        p = self.forte("a")
        p.arma = Arma("epica", 80, True)
        e = expedicao("campo_aberto", [(p, 0.9)], REG, MundoAberto(), random.Random(2))
        self.assertGreater(e.vitorias, 0)
        self.assertEqual(e.vitorias, p.contagem("monstros_abatidos"))
        self.assertEqual(e.vitorias, p.contagem("abates_com_arma_propria"))
        self.assertEqual(e.vitorias, p.contagem("abates_com_arma_rara"))
        self.assertEqual(e.vitorias, p.contagem("abates_com_arma_epica"))

    def test_dungeon_completa_so_se_ninguem_morre(self):
        grupo = [(self.forte(x), 0.9) for x in "abc"]
        e = expedicao("dungeon", grupo, REG, MundoAberto(), random.Random(4))
        if not e.morreu and e.vitorias >= 3:
            self.assertTrue(all(p.contagem("dungeons_completas") == 1 for p, _ in grupo))
        self.assertLessEqual(e.encontros, ENCONTROS["dungeon"])

    def test_loot_pessoal_cada_um_com_a_propria_sorte(self):
        sem, com = [], []
        for s in range(150):
            a, b = self.forte("a", sorte=0.0), self.forte("b", sorte=100.0)
            e = expedicao("dungeon", [(a, 0.9), (b, 0.9), (self.forte("c", 50.0), 0.9)], REG, MundoAberto(), random.Random(s))
            sem += [indice(r) for _, r in e.drops["a"]]
            com += [indice(r) for _, r in e.drops["b"]]
        self.assertTrue(sem and com)
        self.assertGreater(sum(com) / len(com), sum(sem) / len(sem))

    def test_a_regiao_esvazia_com_caca_excessiva(self):
        mundo = MundoAberto()
        total = []
        for _ in range(40):
            e = expedicao("campo_aberto", [(self.forte("a"), 0.9)], REG, mundo, random.Random(len(total)))
            total.append(e.encontros)
        self.assertEqual(0, total[-1])
        self.assertEqual(0, mundo.populacao_da_zona("campo_aberto"))

    def test_sorte_nao_muda_quantos_monstros_caem_nem_a_luta(self):
        def vitorias(sorte):
            return sum(expedicao("campo_aberto", [(self.forte("a", sorte), 0.9)], REG, MundoAberto(),
                                 random.Random(s)).vitorias for s in range(60))
        # a sorte só entra no sorteio da raridade: vitórias idênticas com as mesmas sementes
        # exceto pelo desvio do fluxo aleatório; comparamos ordem de grandeza
        a, b = vitorias(0), vitorias(100)
        self.assertAlmostEqual(a, b, delta=a * 0.15)


class TestCicloComCacadaLivre(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=3, ferraria=True).rodar(360)

    def test_ha_caca_livre_e_a_regiao_sente(self):
        self.assertGreater(len(self.c.expedicoes), 500)
        self.assertGreater(sum(e.vitorias for e in self.c.expedicoes), 1000)
        self.assertLess(self.c.aberto.populacao_da_zona("campo_aberto"),
                        sum(CAPACIDADE[m.id] for m in BESTIARIO if m.zona == "campo_aberto"))

    def test_a_guilda_respeita_o_orcamento_diario(self):
        self.assertTrue(self.c.gasto_cacada_por_dia)
        self.assertTrue(all(v <= C.orcamento_diario_guilda_cacada for v in self.c.gasto_cacada_por_dia.values()))
        self.assertGreater(self.c.vendas_nao_feitas, 0)  # nem tudo que cai é vendido

    def test_classes_de_combate_evoluem(self):
        comb = self.c.distribuicao_de_classes("combate")
        self.assertGreater(comb["incomum"] + comb["rara"] + comb["epica"], 20)
        self.assertEqual(0, comb["lendaria"])

    def test_linhagem_surge_para_quem_cruzou_as_duas_arvores(self):
        for p in self.c.personagens.values():
            cid = p.classes.get("legado")
            if cid is None:
                continue
            d = REG.definicao_completa(cid, "designer")
            self.assertTrue(REG._requisitos_ok(d, p), cid)

    def test_classe_perdida_nunca_esta_em_uso(self):
        for p in self.c.personagens.values():
            self.assertFalse(set(p.classes.values()) & p.perdidas)

    def test_calor_e_limitado_e_a_forja_esfria(self):
        self.assertTrue(all(0.0 <= p.calor <= C.calor_max + 1e-9 for p in self.c.personagens.values()))

    def test_contagem_de_portadores_fecha(self):
        reg = self.c.classes
        for cid, n in reg.portadores.items():
            self.assertEqual(n, sum(1 for p in self.c.personagens.values() if cid in p.classes.values()), cid)

    def test_o_cardinal_continua_sem_ver_nada_disso(self):
        for orgao in (self.c.motor, self.c.guilda, self.c.consequencias, self.c.telemetria):
            for attr in ("classes", "personagens", "aberto", "expedicoes", "armazem"):
                self.assertFalse(hasattr(orgao, attr), attr)

    def test_deterministico(self):
        outro = Ciclo(seed=3, ferraria=True).rodar(360)
        self.assertEqual(self.c.distribuicao_de_classes("combate"), outro.distribuicao_de_classes("combate"))
        self.assertEqual(len(self.c.expedicoes), len(outro.expedicoes))
        self.assertEqual(self.c.aberto.atual, outro.aberto.atual)


if __name__ == "__main__":
    unittest.main()
