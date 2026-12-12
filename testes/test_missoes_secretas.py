"""Missões secretas e desavenças: convite silencioso, solo, decisão livre e nunca sem saída."""

from __future__ import annotations

import random
import sys
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.catalogo import Catalogo
from cardinal.ciclo import Ciclo
from cardinal.classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, ClasseDef, RegistroDeClasses
from cardinal.combate import Arma, poder_base
from cardinal.combate_gestos import Combatente, jogar, reproduzir
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.conteudo import carregar_conteudo_secreto
from cardinal.desavencas import CasoAnonimo, PlanejadorDeCaminhos, RegistroDeDesavencas
from cardinal.missoes_secretas import MISSOES_INICIAIS, EtapaSecreta, RegistroDeMissoes


def mundo():
    cat = Catalogo()
    carregar_conteudo_secreto(cat)
    classes = RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)
    reg = RegistroDeMissoes(MISSOES_INICIAIS, classes)
    plan = PlanejadorDeCaminhos(cat.somente_leitura(), random.Random(1))
    return classes, reg, RegistroDeDesavencas(plan), plan


def ferreiro_qualificado(classes):
    p = classes.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
    for k, v in (("forjou_q_boa", 30), ("entregas_guilda", 10)):
        p.registrar(k, v)
    return p


def vence(p, perigo):
    cb = [Combatente("a", p)]
    return reproduzir(cb, perigo, 1, jogar(cb, [0.7], perigo, 1, random.Random(1))).venceu


class TestClassesDeMissao(unittest.TestCase):
    def test_a_classe_de_missao_nao_vem_por_contador(self):
        classes, *_ = mundo()
        p = classes.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        for k in ("forjou_q_mestre", "forjou_r_rara", "forjou_q_boa", "entregas_guilda", "monstros_abatidos",
                  "chefes_abatidos", "forjou_q_rara"):
            p.registrar(k, 10_000)
        classes.avaliar(p, 1)
        self.assertNotIn("sucessor_do_tomo", p.classes.values())
        self.assertNotIn("cacador_de_lendas", p.classes.values())

    def test_conceder_salta_degraus_e_troca_a_classe_do_slot(self):
        classes, *_ = mundo()
        p = classes.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        classes.conceder_por_missao(p, "sucessor_do_tomo", 5)
        self.assertEqual("sucessor_do_tomo", p.classes["profissao"])
        self.assertEqual("lendaria", classes.teto_de_forja(p))
        self.assertEqual(0, classes.portadores["ferreiro_normal"])
        self.assertEqual("guerreiro_normal", p.classes["combate"])  # o outro slot não muda
        self.assertIn("forja_de_campo", classes.habilidades_de(p))

    def test_classe_de_missao_exige_apontar_de_volta(self):
        with self.assertRaises(ValueError):
            RegistroDeClasses([ClasseDef("x", "X", "combate", "rara", "guerreiro",
                                         condicoes=({"contador": "a", "min": 1},), via_missao="m")])


class TestRegrasDaMissao(unittest.TestCase):
    def test_todas_as_missoes_sao_solo_e_dentro_do_perigo(self):
        for m in MISSOES_INICIAIS:
            self.assertTrue(all(e.tipo in ("combate", "oficio", "decisao") for e in m.etapas))
            self.assertTrue(all(e.perigo <= C.missao_perigo_max for e in m.etapas))

    def test_missao_com_grupo_ou_perigo_impossivel_e_recusada(self):
        classes, *_ = mundo()
        base = MISSOES_INICIAIS[0]
        for etapas in ((EtapaSecreta("grupo", "x"), base.etapas[-1]),
                       (EtapaSecreta("combate", "x", perigo=0.99), base.etapas[-1]),
                       base.etapas[:-1]):
            with self.assertRaises(ValueError):
                RegistroDeMissoes([replace(base, etapas=etapas)], classes)

    def test_o_patamar_dos_inimigos_cresce_com_a_raridade(self):
        pat = {m.raridade: m.patamar for m in MISSOES_INICIAIS}
        self.assertLessEqual(pat["rara"], pat["epica"])
        self.assertLess(pat["epica"], pat["lendaria"])

    def test_dificuldade_cresce_com_a_raridade(self):
        por = {m.raridade: max(e.perigo for e in m.etapas) for m in MISSOES_INICIAIS}
        self.assertLess(por["rara"], por["epica"])
        self.assertLess(por["epica"], por["lendaria"])

    def test_viavel_para_um_jogador_so_da_classe_anterior(self):
        """Quem tem a classe um degrau abaixo, arma comum boa e gesto razoável vence as etapas."""
        abaixo = {"rara": "incomum", "epica": "rara", "lendaria": "epica"}
        for m in MISSOES_INICIAIS:
            poder = poder_base(abaixo[m.raridade], Arma("incomum", 70, True))
            pior = max(e.perigo for e in m.etapas)
            ganhou = sum(reproduzir([Combatente("a", poder)], pior, k,
                                    jogar([Combatente("a", poder)], [0.7], pior, k, random.Random(k)),
                                    patamar=m.patamar).venceu for k in range(30)) / 30
            self.assertGreater(ganhou, 0.4, m.id)

    def test_o_jogador_nao_le_o_gatilho(self):
        classes, reg, *_ = mundo()
        p = ferreiro_qualificado(classes)
        (inst,) = reg.convites(p, 1)
        pub = reg.definicao_publica(inst)
        self.assertNotIn("gatilho", pub)
        self.assertNotIn("forjou_q_boa", str(pub))
        with self.assertRaises(PermissionError):
            reg.definicao_completa("o_martelo_esquecido", "jogador")
        self.assertTrue(reg.definicao_completa("o_martelo_esquecido", "designer").gatilho)


class TestConvite(unittest.TestCase):
    def test_sem_a_condicao_nao_ha_convite_e_com_ela_chega_uma_vez(self):
        classes, reg, *_ = mundo()
        p = classes.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        self.assertEqual([], reg.convites(p, 1))
        p2 = ferreiro_qualificado(classes)
        self.assertEqual(1, len(reg.convites(p2, 1)))
        self.assertEqual([], reg.convites(p2, 2))

    def test_limitacao_violada_no_gatilho_impede_o_convite(self):
        classes, reg, *_ = mundo()
        p = ferreiro_qualificado(classes)
        p.registrar("pecas_trincadas", 50)
        self.assertEqual([], reg.convites(p, 1))

    def test_parte_em_desavenca_nao_convida(self):
        classes, reg, des, _ = mundo()
        p = ferreiro_qualificado(classes)
        des.abrir("ana", "mestre_orsk", "obra_tomada", 0.5, 1)
        self.assertEqual([], reg.convites(p, 2, des.parte_recusa))


class TestExecucaoEDecisao(unittest.TestCase):
    def pronto(self, ganhar=True):
        classes, reg, des, plan = mundo()
        p = ferreiro_qualificado(classes)
        (inst,) = reg.convites(p, 1)
        reg.aceitar(inst, 1)
        while inst.estado == "ativa":
            reg.passo(inst, lambda e, i: ganhar, 2)
        return classes, reg, des, plan, p, inst

    def test_chega_a_decisao(self):
        *_, inst = self.pronto()
        self.assertEqual("decidindo", inst.estado)

    def test_derrota_na_etapa_nao_e_morte_nem_mata_a_missao(self):
        classes, reg, des, plan = mundo()
        p = ferreiro_qualificado(classes)
        (inst,) = reg.convites(p, 1)
        reg.aceitar(inst, 1)
        for _ in range(5):
            self.assertEqual("refazer", reg.passo(inst, lambda e, i: False, 2))
        self.assertEqual(5, inst.tentativas)
        self.assertEqual(0, inst.etapa)
        self.assertEqual(0, p.contagem("mortes"))
        self.assertEqual("ativa", inst.estado)

    def test_entregar_da_classe_moedas_e_nenhuma_desavenca(self):
        classes, reg, des, plan, p, inst = self.pronto()
        d = reg.decidir(inst, "entregar", p, 3)
        self.assertEqual("forjador_de_reliquias", p.classes["profissao"])
        self.assertGreater(d.moedas, 0)
        self.assertEqual(0.0, d.desavenca_gravidade)
        self.assertEqual(1, p.contagem("missoes_concluidas_honestamente"))

    def test_roubar_da_a_classe_mas_gera_desavenca_sem_moedas(self):
        classes, reg, des, plan, p, inst = self.pronto()
        d = reg.decidir(inst, "roubar", p, 3)
        self.assertEqual("forjador_de_reliquias", p.classes["profissao"])
        self.assertEqual(0, d.moedas)
        self.assertGreater(d.desavenca_gravidade, 0)
        self.assertEqual(1, p.contagem("obras_tomadas_do_solicitante"))

    def test_desistir_so_adormece(self):
        classes, reg, des, plan, p, inst = self.pronto()
        self.assertIsNone(reg.decidir(inst, "desistir", p, 3))
        self.assertEqual("dormente", inst.estado)
        self.assertEqual("ferreiro_normal", p.classes["profissao"])

    def test_alerta_so_quando_antecipa_o_previsto(self):
        classes, reg, des, plan, p, inst = self.pronto()
        reg.decidir(inst, "entregar", p, 10)
        self.assertEqual(1, len(reg.alertas))
        self.assertGreater(reg.alertas[0]["antecipacao_dias"], 0)
        self.assertNotIn("jogador", reg.alertas[0])
        classes2, reg2, *_ = mundo()
        p2 = ferreiro_qualificado(classes2)
        (i2,) = reg2.convites(p2, 1)
        reg2.aceitar(i2, 1)
        while i2.estado == "ativa":
            reg2.passo(i2, lambda e, i: True, 2)
        reg2.decidir(i2, "entregar", p2, 9999)
        self.assertEqual([], reg2.alertas)

    def test_prazo_vencido_adormece_sem_punicao_e_o_mundo_oferece_desvio(self):
        classes, reg, des, plan = mundo()
        p = ferreiro_qualificado(classes)
        (inst,) = reg.convites(p, 1)
        reg.aceitar(inst, 1)
        self.assertEqual("dormente", reg.passo(inst, lambda e, i: True, 1 + C.missao_prazo_dias + 1))
        self.assertEqual([], reg.dormentes_ha(inst.dormente_desde + C.missao_dormente_dias - 1))
        (a,) = reg.dormentes_ha(inst.dormente_desde + C.missao_dormente_dias)
        novo = reg.criar_desvio(a, plan.desvio_de_missao(a.solicitante, "rara"), 40)
        self.assertEqual("desviada", inst.estado)
        self.assertEqual("ativa", novo.estado)
        self.assertNotEqual(a.solicitante, novo.solicitante)
        self.assertGreater(novo.ajuste_perigo, 0)
        self.assertEqual(inst.id, novo.desvio_de)
        # o desvio leva à MESMA classe
        while novo.estado == "ativa":
            reg.passo(novo, lambda e, i: True, 41)
        reg.decidir(novo, "entregar", p, 42)
        self.assertEqual("forjador_de_reliquias", p.classes["profissao"])


class TestNuncaSemSaida(unittest.TestCase):
    def test_o_cardinal_so_ve_caso_anonimo(self):
        classes, reg, des, plan = mundo()
        d = des.abrir("ana", "barao_aldrik", "obra_tomada", 0.9, 1)
        campos = set(vars(d.caso))
        self.assertTrue(campos.isdisjoint({"jogador", "classe", "personagem", "contadores"}))
        self.assertFalse(any(hasattr(plan, a) for a in ("personagens", "classes", "missoes", "jogador")))
        self.assertNotIn("ana", repr(d.caso))

    def test_qualquer_combinacao_de_obstaculos_ainda_tem_caminho(self):
        classes, reg, des, plan = mundo()
        for obs in ([], ["bem_perdido"], ["sem_moedas"], ["bem_perdido", "sem_moedas", "prazo_vencido"]):
            for g in (0.1, 0.5, 1.0):
                caso = CasoAnonimo(1, "barao_aldrik", "obra_tomada", g, 0, list(obs))
                c = plan.planejar(caso)
                self.assertTrue(c.etapas)
                self.assertLessEqual(c.custo_moedas, C.desavenca_indenizacao_max)
                self.assertTrue(all(e.get("perigo", 0) <= C.missao_perigo_max for e in c.etapas))

    def test_sem_moedas_o_plano_nunca_cobra_o_que_o_jogador_nao_tem(self):
        classes, reg, des, plan = mundo()
        for k in range(40):
            d = des.abrir("ana", "barao_aldrik", "obra_tomada", 0.9, 1)
            c = des.propor(d, saldo=0, dia=1)
            self.assertEqual(0, c.custo_moedas)

    def test_replanejar_alivia_e_da_mais_prazo(self):
        classes, reg, des, plan = mundo()
        caso = CasoAnonimo(1, "p", "m", 0.9, 0, ["bem_perdido"])
        c0 = plan.planejar(caso)
        caso2 = CasoAnonimo(2, "p", "m", 0.9, 0, ["bem_perdido"], replanejamentos=3)
        c3 = plan.planejar(caso2)
        pr = lambda c: max((e.get("perigo", 0) for e in c.etapas), default=0)
        if c0.tipo == c3.tipo and pr(c0):
            self.assertLess(pr(c3), pr(c0))
        self.assertGreater(c3.prazo_dias / plan.catalogo.atual(f"caminho:{c3.tipo}")["prazo_dias"], 1.4)

    def test_catalogo_sem_saida_garantida_e_recusado(self):
        cat = Catalogo()
        cat.publicar("caminho:indenizar", {"prazo_dias": 1, "exclui": ["sem_moedas"], "etapas": []}, "t", "t", 0)
        with self.assertRaises(ValueError):
            PlanejadorDeCaminhos(cat.somente_leitura(), random.Random(1))

    def test_desavenca_nao_toca_contadores_nem_classes(self):
        classes, reg, des, plan = mundo()
        p = ferreiro_qualificado(classes)
        antes = (dict(p.contadores), set(p.perdidas), dict(p.classes))
        d = des.abrir("ana", "mestre_orsk", "obra_tomada", 1.0, 1)
        multa = des.retaliacao(d, 1000, random.Random(1))
        self.assertEqual(antes, (dict(p.contadores), set(p.perdidas), dict(p.classes)))
        self.assertLessEqual(multa, 1000 * C.desavenca_multa_fracao_max)
        self.assertEqual(0, des.retaliacao(d, 0, random.Random(1)))

    def test_o_tempo_esfria_e_a_parte_volta_a_atender(self):
        classes, reg, des, plan = mundo()
        d = des.abrir("ana", "mestre_orsk", "obra_tomada", 0.9, 1)
        self.assertTrue(des.parte_recusa("ana", "mestre_orsk"))
        self.assertEqual([], des.esfriar(1 + C.desavenca_esquecimento_dias - 1))
        self.assertEqual([d], des.esfriar(1 + C.desavenca_esquecimento_dias))
        self.assertEqual("coexistencia", d.caso.estado)
        self.assertFalse(des.parte_recusa("ana", "mestre_orsk"))

    def test_reparar_resolve_e_zera_a_gravidade(self):
        classes, reg, des, plan = mundo()
        d = des.abrir("ana", "mestre_orsk", "obra_tomada", 0.9, 1)
        des.propor(d, 500, 1)
        des.resolver(d, 5)
        self.assertEqual("resolvida", d.caso.estado)
        self.assertEqual(0.0, d.caso.gravidade)
        self.assertFalse(des.parte_recusa("ana", "mestre_orsk"))

    def test_efeito_coletivo_e_limitado(self):
        classes, reg, des, plan = mundo()
        d = des.abrir("ana", "x", "m", 1.0, 1)
        self.assertLessEqual(des.efeito_coletivo(d.caso), C.desavenca_tensao_max)


class TestNoCiclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=11, ferraria=True).rodar(300)   # a trajetória muda com o mundo; a semente só precisa exibir as duas vias

    def test_ha_convites_conclusoes_e_as_duas_vias(self):
        est = self.c.missoes.estatisticas()
        self.assertGreater(est["por_estado"].get("concluida", 0), 0)
        self.assertGreater(est["vias"]["entregar"], 0)
        self.assertGreater(est["vias"]["roubar"], 0)

    def test_roubo_gera_desavenca_e_entrega_nao(self):
        self.assertEqual(self.c.missoes.concluidas_por_via["roubar"], len(self.c.desavencas.todas))

    def test_nenhuma_desavenca_aberta_ficou_sem_destino(self):
        for d in self.c.desavencas.todas:
            if d.caso.estado in ("aberta", "reparando"):
                self.assertLess(self.c.dia - d.caso.aberto_em, C.desavenca_esquecimento_dias)
            self.assertIn(d.caso.estado, ("aberta", "reparando", "resolvida", "coexistencia"))

    def test_quem_roubou_continua_com_a_classe_e_as_outras_portas(self):
        ladroes = {d.jogador for d in self.c.desavencas.todas}
        self.assertTrue(ladroes)
        for jid in ladroes:
            p = self.c.personagens[jid]
            self.assertTrue(any(i.via == "roubar" and i.estado == "concluida" for i in self.c.missoes.do_jogador(jid)))
            self.assertIn(p.classes.get("profissao") or p.classes.get("combate"), self.c.classes._defs)
            self.assertGreaterEqual(self.c.registro.saldo(jid), 0)

    def test_moedas_nunca_negativas(self):
        self.assertTrue(all(v >= 0 for v in self.c.registro.carteiras.values()))

    def test_o_cardinal_nao_enxerga_missoes_nem_desavencas_pessoais(self):
        for parte in (self.c.mundo, self.c.guilda, self.c.motor, self.c.telemetria, self.c.consequencias):
            self.assertFalse(hasattr(parte, "missoes"))
            self.assertFalse(hasattr(parte, "desavencas"))

    def test_deterministico(self):
        o = Ciclo(seed=11, ferraria=True).rodar(300)
        self.assertEqual(self.c.missoes.estatisticas(), o.missoes.estatisticas())
        self.assertEqual(Counter(d.caso.estado for d in self.c.desavencas.todas),
                         Counter(d.caso.estado for d in o.desavencas.todas))

    def test_alerta_aos_designers_sem_identidade(self):
        for a in self.c.missoes.alertas:
            self.assertEqual({"dia", "missao", "raridade", "antecipacao_dias"}, set(a))


if __name__ == "__main__":
    unittest.main()
