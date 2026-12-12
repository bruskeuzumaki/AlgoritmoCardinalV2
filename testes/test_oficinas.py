"""Testes das oficinas, da forja em equipe e da ligação da ferraria ao mundo."""

from __future__ import annotations

import copy
import random
import statistics as st
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.ferraria import (APRENDIZ, ETAPAS, MESTRE, NOVATO, RECEITAS, ErroDeForja,
                               SessaoEmEquipe, creditos, escalar, forjar_em_equipe)
from cardinal.modelos import Pedido
from cardinal.mundo import Mundo
from cardinal.oficinas import (ErroDeOficina, RegistroDeOficinas, UNIDADES_DE_FERRO_POR_KG,
                               _repartir, ferro_necessario)


def pedido_de(receita="faca", minimo=50, recompensa=100) -> Pedido:
    return Pedido(id=1, necessidade_id=1, tipo="demanda_equipamento", modelo_id="modelo:x",
                  modelo_versao=1, emissor="x", faccao=None, etapas=[], recompensa=recompensa,
                  rendimento={}, criado_em=0, expira_em=5, texto="",
                  exigencia={"receita": receita, "qualidade_minima": minimo})


class FalsoItem:
    def __init__(self, score, trincou=False):
        self.score, self.trincou = score, trincou


class TestConstituicao(unittest.TestCase):
    def valida(self, de, para):
        return C.validar_proposta("modelo", [{"caminho": ["exigencia", "qualidade_minima"], "de": de, "para": para}])

    def test_qualidade_minima_e_editavel_dentro_dos_limites(self):
        self.assertEqual([], self.valida(58, 52))

    def test_o_piso_protege_contra_equipamento_fraco(self):
        self.assertTrue(self.valida(45, 30))      # abaixo do piso
        self.assertTrue(self.valida(80, 90))      # acima do teto
        self.assertTrue(self.valida(80, 35))      # variação enorme

    def test_risco_cresce_com_a_mudanca(self):
        def risco(de, para):
            return C.classificar_risco("modelo", [{"caminho": ["exigencia", "qualidade_minima"], "de": de, "para": para}])
        self.assertEqual("baixo", risco(60, 56))
        self.assertEqual("medio", risco(60, 50))

    def test_o_cardinal_nao_edita_a_receita_exigida(self):
        v = C.validar_proposta("modelo", [{"caminho": ["exigencia", "receita"], "de": "faca", "para": "ferradura"}])
        self.assertTrue(v)

    def test_estoque_maximo_cresce_com_os_membros(self):
        self.assertLess(C.estoque_maximo(1), C.estoque_maximo(4))


class TestMundo(unittest.TestCase):
    def test_sem_ativar_nada_muda(self):
        m = Mundo()
        m.avancar_economia()
        self.assertNotIn("arsenal", m.recursos)
        self.assertNotIn("arsenal", m.instantaneo())
        self.assertFalse([n for n in m.detectar_necessidades(1) if n.tipo == "demanda_equipamento"])

    def test_arsenal_se_gasta_e_gera_necessidade_uma_vez(self):
        m = Mundo()
        m.ativar_arsenal(inicial=21.0, desgaste=4.0, limiar=20.0)
        m.avancar_economia()
        novas = [n for n in m.detectar_necessidades(1) if n.tipo == "demanda_equipamento"]
        self.assertEqual(1, len(novas))
        m.avancar_economia()
        self.assertFalse([n for n in m.detectar_necessidades(2) if n.tipo == "demanda_equipamento"])

    def test_arsenal_nao_fica_negativo(self):
        m = Mundo()
        m.ativar_arsenal(inicial=1.0, desgaste=4.0)
        for _ in range(5):
            m.avancar_economia()
        self.assertEqual(0.0, m.recursos["arsenal"])

    def test_retirar_so_entrega_o_que_existe(self):
        m = Mundo()
        total = m.recursos["ferro"]
        self.assertEqual(10.0, m.retirar("ferro", 10.0))
        self.assertEqual(total - 10.0, m.recursos["ferro"])
        self.assertEqual(total - 10.0, m.retirar("ferro", 1e9))
        self.assertEqual(0.0, m.recursos["ferro"])
        self.assertEqual(0.0, m.retirar("ferro", 5.0))
        self.assertEqual(0.0, m.retirar("ferro", -3.0))


class TestRegistro(unittest.TestCase):
    def setUp(self):
        self.r = RegistroDeOficinas()
        self.r.creditar("ana", 300)

    def test_a_forja_comunal_sempre_existe_e_nao_aceita_membros(self):
        self.assertTrue(self.r.oficinas[0].comunal)
        with self.assertRaises(ErroDeOficina):
            self.r.entrar("ana", 0, 1)

    def test_criar_custa_moedas_e_tira_do_mundo(self):
        o = self.r.criar("ana", "Forja da Ana", 1)
        self.assertEqual(300 - C.oficina_custo_criacao, self.r.saldo("ana"))
        self.assertEqual("ana", o.dono)
        self.assertIs(o, self.r.oficina_de("ana"))

    def test_criar_exige_saldo_nome_valido_e_unico(self):
        with self.assertRaises(ErroDeOficina):
            self.r.criar("pobre", "Forja Pobre", 1)
        for ruim in ("", "ab", "x" * 31, "   "):
            with self.assertRaises(ErroDeOficina, msg=repr(ruim)):
                self.r.criar("ana", ruim, 1)
        self.assertEqual(300, self.r.saldo("ana"))  # nada foi cobrado
        self.r.criar("ana", "Forja da Ana", 1)
        self.r.creditar("bia", 300)
        with self.assertRaises(ErroDeOficina):
            self.r.criar("bia", "forja da ana", 1)  # nome igual, caixa diferente

    def test_uma_oficina_por_pessoa(self):
        self.r.criar("ana", "Forja da Ana", 1)
        self.r.creditar("ana", 500)
        with self.assertRaises(ErroDeOficina):
            self.r.criar("ana", "Outra Forja", 2)
        self.r.creditar("bia", 300)
        o2 = self.r.criar("bia", "Forja da Bia", 2)
        with self.assertRaises(ErroDeOficina):
            self.r.entrar("ana", o2.id, 3)  # já tem a sua

    def test_entrar_sair_e_limite_de_membros(self):
        o = self.r.criar("ana", "Forja da Ana", 1)
        for i in range(C.max_membros_oficina - 1):
            self.r.entrar(f"m{i}", o.id, 2)
        with self.assertRaises(ErroDeOficina):
            self.r.entrar("extra", o.id, 3)
        self.assertNotIn(o, self.r.abertas_com_vaga())
        self.r.sair("m0")
        self.assertIn(o, self.r.abertas_com_vaga())

    def test_dono_que_sai_passa_o_comando_a_quem_entrou_primeiro(self):
        o = self.r.criar("ana", "Forja da Ana", 1)
        self.r.entrar("tarde", o.id, 9)
        self.r.entrar("cedo", o.id, 2)
        self.r.sair("ana")
        self.assertEqual("cedo", o.dono)

    def test_oficina_vazia_fecha_e_devolve_o_ferro(self):
        m = Mundo()
        o = self.r.criar("ana", "Forja da Ana", 1)
        self.r.abastecer(o, m, 8.0)
        antes = m.recursos["ferro"]
        self.assertIsNone(self.r.sair("ana", m))
        self.assertNotIn(o.id, self.r.oficinas)
        self.assertEqual(antes + 8.0, m.recursos["ferro"])
        self.assertIsNone(self.r.oficina_de("ana"))

    def test_so_o_dono_define_a_taxa_e_ela_tem_teto(self):
        o = self.r.criar("ana", "Forja da Ana", 1)
        self.r.entrar("bia", o.id, 2)
        with self.assertRaises(ErroDeOficina):
            self.r.definir_taxa("bia", 0.1)
        for ruim in (-0.01, C.taxa_max_oficina + 0.01, 0.9):
            with self.assertRaises(ErroDeOficina):
                self.r.definir_taxa("ana", ruim)
        self.assertEqual(C.taxa_max_oficina, self.r.definir_taxa("ana", C.taxa_max_oficina))

    def test_materiais_dependem_da_reputacao(self):
        o = self.r.criar("ana", "Forja da Ana", 1)
        self.assertEqual(("ferro_bruto",), self.r.materiais(o))
        o.reputacao = C.reputacao_para_refinado
        self.assertEqual(("ferro_bruto", "ferro_refinado"), self.r.materiais(o))
        o.reputacao = C.reputacao_para_aco
        self.assertEqual(("ferro_bruto", "ferro_refinado", "aco"), self.r.materiais(o))
        self.assertEqual(("ferro_bruto",), self.r.materiais(self.r.oficinas[0]))

    def test_abastecer_respeita_o_estoque_da_vila_e_o_limite_da_oficina(self):
        m = Mundo()
        o = self.r.criar("ana", "Forja da Ana", 1)
        cap = C.estoque_maximo(1)
        self.assertEqual(cap, self.r.abastecer(o, m, 1000.0))
        self.assertEqual(0.0, self.r.abastecer(o, m, 5.0))  # cheia
        m.recursos["ferro"] = 2.0
        self.r.gastar_ferro(o, 10.0)
        self.assertEqual(2.0, self.r.abastecer(o, m, 10.0))  # a vila só tinha 2
        with self.assertRaises(ErroDeOficina):
            self.r.gastar_ferro(o, 1e6)

    def test_ferro_necessario_vem_da_receita(self):
        r = RECEITAS["espada_curta"]
        self.assertAlmostEqual(1.2 * 1.25 * UNIDADES_DE_FERRO_POR_KG, ferro_necessario(r))


class TestEntrega(unittest.TestCase):
    def setUp(self):
        self.r = RegistroDeOficinas()
        self.r.creditar("ana", 300)
        self.o = self.r.criar("ana", "Forja da Ana", 1)
        self.r.definir_taxa("ana", 0.20)

    def test_recusas_explicam_o_motivo(self):
        p = pedido_de("faca", 50)
        self.assertIsNone(self.r.avaliar_entrega(p, FalsoItem(60), "faca"))
        self.assertIn("pede faca", self.r.avaliar_entrega(p, FalsoItem(90), "espada_curta"))
        self.assertIn("trincou", self.r.avaliar_entrega(p, FalsoItem(0, True), "faca"))
        self.assertIn("abaixo do mínimo", self.r.avaliar_entrega(p, FalsoItem(49.9), "faca"))
        sem = pedido_de()
        sem.exigencia = None
        self.assertTrue(self.r.avaliar_entrega(sem, FalsoItem(99), "faca"))

    def test_pagamento_fecha_a_conta_sem_perder_moedas(self):
        p = pedido_de(recompensa=101)
        antes = sum(self.r.carteiras.values())
        pag = self.r.pagar(self.o, p, FalsoItem(50), {"ana": 0.5, "bia": 0.3, "caio": 0.2})
        self.assertEqual(pag["total"], pag["taxa"] + sum(pag["partes"].values()))
        self.assertEqual(self.o.cofre, pag["taxa"])
        self.assertEqual(antes + sum(pag["partes"].values()), sum(self.r.carteiras.values()))

    def test_repartir_nunca_perde_nem_inventa_moedas(self):
        rng = random.Random(0)
        for _ in range(300):
            total = rng.randint(0, 500)
            cred = {f"j{i}": rng.random() + 0.01 for i in range(rng.randint(1, 6))}
            partes = _repartir(total, cred)
            self.assertEqual(total if cred else 0, sum(partes.values()))
            self.assertTrue(all(v >= 0 for v in partes.values()))
        self.assertEqual({}, _repartir(10, {}))

    def test_quem_trabalhou_mais_recebe_mais(self):
        pag = self.r.pagar(self.o, pedido_de(recompensa=100), FalsoItem(50), {"ana": 0.7, "bia": 0.3})
        self.assertGreater(pag["partes"]["ana"], pag["partes"]["bia"])

    def test_qualidade_acima_do_minimo_paga_bonus_limitado(self):
        base = self.r.pagar(self.o, pedido_de(minimo=50, recompensa=100), FalsoItem(50), {"ana": 1})["total"]
        top = self.r.pagar(self.o, pedido_de(minimo=50, recompensa=100), FalsoItem(100), {"ana": 1})["total"]
        self.assertEqual(100, base)
        self.assertEqual(round(100 * (1 + C.bonus_qualidade_max)), top)

    def test_pagamento_nunca_passa_do_teto_da_constituicao(self):
        total = self.r.pagar(self.o, pedido_de(recompensa=C.recompensa_max), FalsoItem(100), {"ana": 1})["total"]
        self.assertLessEqual(total, C.recompensa_max)

    def test_entrega_sobe_a_reputacao_e_conta_entrega(self):
        self.r.pagar(self.o, pedido_de(), FalsoItem(80), {"ana": 1})
        self.assertEqual(1, self.o.entregas)
        self.assertGreater(self.o.reputacao, 0)
        r0 = self.o.reputacao
        self.r.pagar(self.o, pedido_de(), FalsoItem(95), {"ana": 1})
        self.assertGreater(self.o.reputacao - r0, r0)  # peça melhor rende mais reputação


class TestEquipe(unittest.TestCase):
    EQ = {"a": MESTRE, "b": APRENDIZ, "c": NOVATO}

    def test_ninguem_faz_tudo_numa_equipe(self):
        papeis = escalar({"a": MESTRE, "b": APRENDIZ})
        carga = {m: list(papeis.values()).count(m) for m in ("a", "b")}
        self.assertEqual({"a": 2, "b": 2}, carga)
        self.assertEqual({"a"}, set(escalar({"a": MESTRE}).values()))
        self.assertEqual({"martelo", "tempera", "fornalha", "acabamento"}, set(papeis))

    def test_o_melhor_assume_o_que_mais_decide(self):
        papeis = escalar({"a": MESTRE, "b": APRENDIZ})
        self.assertEqual("a", papeis["martelo"])
        self.assertEqual("a", papeis["tempera"])

    def test_equipe_vazia_e_recusada(self):
        with self.assertRaises(ErroDeForja):
            escalar({})

    def test_creditos_somam_um_e_seguem_o_trabalho(self):
        c = creditos([("aquecer", "a"), ("martelar", "b")] + [("martelar", "a")] * 3)
        self.assertAlmostEqual(1.0, sum(c.values()))
        self.assertGreater(c["a"], c["b"])
        self.assertEqual({}, creditos([]))

    def test_etapa_ausente_nao_perde_credito(self):
        c = creditos([("martelar", "a"), ("acabar", "b")])  # sem têmpera nem revenimento
        self.assertAlmostEqual(1.0, sum(c.values()))

    def test_forja_em_equipe_e_deterministica_e_credita_tudo(self):
        for seed in range(5):
            a = forjar_em_equipe(RECEITAS["faca"], "aco", self.EQ, random.Random(seed))
            b = forjar_em_equipe(RECEITAS["faca"], "aco", self.EQ, random.Random(seed))
            self.assertEqual(a[0], b[0])
            self.assertEqual(a[2], b[2])
            self.assertAlmostEqual(1.0, sum(a[2].values()))
            self.assertTrue(set(a[2]) <= set(self.EQ))

    def test_mestre_ensina_o_aprendiz_peca_melhor_que_sozinho(self):
        def media(grupo):
            return st.mean(forjar_em_equipe(RECEITAS["espada_curta"], "aco", grupo, random.Random(i))[0].score
                           for i in range(25))
        sozinho = media({"b": APRENDIZ})
        junto = media({"a": MESTRE, "b": APRENDIZ})
        self.assertGreater(junto, sozinho + 10)
        self.assertGreater(media({"a": MESTRE}), junto - 1)  # o mestre sozinho ainda não perde para a dupla por muito

    def test_o_aprendiz_na_dupla_tambem_ganha_credito(self):
        cs = [forjar_em_equipe(RECEITAS["faca"], "aco", {"a": MESTRE, "b": APRENDIZ}, random.Random(i))[2]
              for i in range(10)]
        self.assertTrue(all(0.0 < c["b"] < c["a"] for c in cs))


class TestSessaoEmEquipe(unittest.TestCase):
    def setUp(self):
        self.s = SessaoEmEquipe(RECEITAS["faca"], "aco", ["ana", "bia"])

    def test_estranho_nao_forja(self):
        with self.assertRaises(ErroDeForja):
            self.s.gesto("intruso", "aquecer", segundos=5)
        self.assertEqual([], self.s.sessao.log)

    def test_gesto_inventado_e_recusado(self):
        with self.assertRaises(ErroDeForja):
            self.s.gesto("ana", "definir_nota", valor=100)

    def test_gesto_invalido_nao_deixa_rastro_nos_autores(self):
        self.s.gesto("ana", "aquecer", segundos=30, fole=0.6)
        n = len(self.s.autores)
        with self.assertRaises(ErroDeForja):
            self.s.gesto("ana", "martelar", posicao=5, forca=1)
        self.assertEqual(n, len(self.s.autores))
        self.assertEqual(len(self.s.sessao.log), len(self.s.autores))

    def test_passar_a_peca_custa_tempo(self):
        sol = SessaoEmEquipe(RECEITAS["faca"], "aco", ["ana"])
        sol.gesto("ana", "aquecer", segundos=30, fole=0.6)
        self.s.gesto("ana", "aquecer", segundos=30, fole=0.6)
        t_antes = self.s.sessao.tempo
        self.s.gesto("bia", "esperar", segundos=0.1)
        self.assertGreater(self.s.sessao.tempo - t_antes, 3.9)  # os segundos da passagem
        self.assertEqual(len(self.s.sessao.log), len(self.s.autores))

    def test_credito_sai_dos_gestos_de_cada_um(self):
        s = self.s
        s.gesto("ana", "aquecer", segundos=40, fole=0.65)
        for _ in range(6):
            s.gesto("bia", "martelar", posicao=0.5, forca=0.8)
            s.gesto("bia", "aquecer", segundos=3, fole=0.65)
        item, cred = s.finalizar()
        self.assertAlmostEqual(1.0, sum(cred.values()))
        self.assertGreater(cred["bia"], cred["ana"])  # martelar pesa mais que aquecer


class TestCicloComFerraria(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=7, ferraria=True).rodar(120)

    def test_o_mundo_sem_ferraria_continua_igual(self):
        sem = Ciclo(seed=7).rodar(40)
        self.assertNotIn("arsenal", sem.serie[-1])
        self.assertFalse(hasattr(sem, "registro"))
        self.assertFalse([p for p in sem.guilda.pedidos if p.exigencia])

    def test_deterministico(self):
        outro = Ciclo(seed=7, ferraria=True).rodar(120)
        self.assertEqual(self.c.serie, outro.serie)
        self.assertEqual(self.c.cronica, outro.cronica)
        self.assertNotEqual(self.c.serie, Ciclo(seed=8, ferraria=True).rodar(120).serie)

    def test_encomendas_viram_entregas_e_o_arsenal_reage(self):
        entregas = sum(o.entregas for o in self.c.registro.oficinas.values())
        self.assertGreater(entregas, 20)
        cumpridas = [p for p in self.c.guilda.pedidos if p.exigencia and p.estado == "cumprido"]
        self.assertEqual(entregas, len(cumpridas))
        self.assertTrue(all(s["arsenal"] >= 0 for s in self.c.serie))

    def test_so_ferreiros_cumprem_encomendas(self):
        # nenhum jogador comum "concluiu" encomenda: os eventos de telemetria dessas encomendas
        # nascem da forja, e todas as etapas pertencem ao vocabulário da forja
        ids = {p.id for p in self.c.guilda.pedidos if p.exigencia}
        evs = [e for e in self.c.telemetria._eventos if e.pedido_id in ids]
        self.assertTrue(evs)
        self.assertTrue(all(e.etapa in ETAPAS for e in evs if e.etapa is not None))

    def test_telemetria_de_encomenda_nao_tem_atributos_do_jogador(self):
        ev = self.c.telemetria._eventos[-1]
        campos = set(ev.__dataclass_fields__)
        self.assertFalse(campos & {"habilidade", "paciencia", "saldo", "oficina", "taxa"})
        ids_reais = {j.id for j in self.c.jogadores}
        self.assertTrue(all(e.jogador not in ids_reais for e in self.c.telemetria._eventos))

    def test_regras_do_mundo_valem_para_todos(self):
        reg = self.c.registro
        vistos = set()
        for o in reg.oficinas.values():
            self.assertLessEqual(len(o.membros), C.max_membros_oficina)
            self.assertLessEqual(o.taxa, C.taxa_max_oficina)
            self.assertLessEqual(o.estoque_ferro, C.estoque_maximo(max(1, len(o.membros))) + 1e-9)
            self.assertGreaterEqual(o.estoque_ferro, -1e-9)
            for m in o.membros:
                self.assertNotIn(m, vistos)  # ninguém em duas oficinas
                vistos.add(m)
        self.assertTrue(all(v >= 0 for v in reg.carteiras.values()))
        self.assertGreaterEqual(self.c.mundo.recursos["ferro"], 0.0)

    def test_oficinas_de_jogadores_surgem_e_crescem(self):
        criadas = [o for o in self.c.registro.oficinas.values() if not o.comunal]
        self.assertGreaterEqual(len(criadas), 2)
        self.assertTrue(any(len(o.membros) >= 3 for o in criadas))

    def test_reputacao_abre_materiais_melhores(self):
        melhores = [self.c.registro.materiais(o) for o in self.c.registro.oficinas.values()]
        self.assertTrue(any("aco" in m for m in melhores))

    def test_forjar_consome_ferro_da_vila(self):
        ferro_forja = sum(o.entregas for o in self.c.registro.oficinas.values())
        self.assertGreater(ferro_forja, 0)
        self.assertLess(self.c.mundo.consumo_ferro, 10.0)  # o consumo base cedeu lugar à forja explícita

    def test_moedas_so_entram_por_entrega_ou_missao_e_saem_na_criacao(self):
        reg = self.c.registro
        oficinas_de_jogador = [o for o in reg.oficinas.values() if not o.comunal]
        # cada oficina criada custou moedas; nenhuma carteira ficou negativa
        self.assertTrue(all(v >= 0 for v in reg.carteiras.values()))
        self.assertGreater(sum(o.cofre for o in reg.oficinas.values()), 0)
        self.assertGreaterEqual(len(oficinas_de_jogador), 1)


class TestPropostaDeQualidade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        c = Ciclo(seed=7, ferraria=True, n_jogadores=80)
        for k in ("modelo:encomenda_espadas", "modelo:encomenda_facas", "modelo:encomenda_ferraduras"):
            d = copy.deepcopy(c.catalogo.atual(k))
            d["exigencia"]["qualidade_minima"] = 82  # exigente demais para a vila
            c.catalogo.publicar(k, d, autor="teste", motivo="mínimo exigente", dia=0)
        cls.c = c.rodar(90)

    def test_o_cardinal_sugere_baixar_o_minimo_com_evidencia(self):
        props = [p for p in self.c.admin.propostas.values()
                 if p.diffs[0]["caminho"] == ["exigencia", "qualidade_minima"]]
        self.assertTrue(props)
        p = props[0]
        self.assertLess(p.diffs[0]["para"], p.diffs[0]["de"])
        self.assertGreaterEqual(p.diffs[0]["para"], C.qualidade_minima_piso)
        self.assertEqual([], p.violacoes)
        self.assertGreaterEqual(p.evidencia["tentativas"], 15)
        self.assertLessEqual(p.evidencia["ic95_conclusao"][1], 0.35)
        self.assertIn(p.evidencia["etapa_que_mais_falha"], ETAPAS)

    def test_o_aprovado_vira_nova_versao_e_a_antiga_continua_no_catalogo(self):
        p = next(p for p in self.c.admin.propostas.values()
                 if p.diffs[0]["caminho"] == ["exigencia", "qualidade_minima"])
        self.assertEqual(p.diffs[0]["para"],
                         self.c.catalogo.dados_da_versao(p.alvo_chave, p.versao_aplicada)["exigencia"]["qualidade_minima"])
        antiga = self.c.catalogo.dados_da_versao(p.alvo_chave, p.versao_anterior)
        self.assertEqual(82, antiga["exigencia"]["qualidade_minima"])

    def test_o_mundo_sofre_com_equipamento_impossivel(self):
        # com o mínimo impossível, o arsenal chega a ficar perto de vazio (depois a proposta aprovada o recupera)
        self.assertLess(min(s["arsenal"] for s in self.c.serie), 5.0)


if __name__ == "__main__":
    unittest.main()
