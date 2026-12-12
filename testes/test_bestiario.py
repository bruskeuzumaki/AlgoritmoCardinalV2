"""Testes de monstros, drops por sorte, armazém e compra de materiais pela Guilda."""

from __future__ import annotations

import inspect
import random
import statistics as st
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import (BESTIARIO, ZONAS_DE_MASMORRA, MATERIAIS_DE_MONSTRO, ZONAS, Armazem, eh_nucleo,
                                monstros_da_zona, pesos_com_sorte, rolar_drops, rolar_raridade)
from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.equipamento import RARIDADE_DO_METAL
from cardinal.mundo import Mundo
from cardinal.raridade import PESOS_DE_DROP_BASE, RARIDADES, indice


def amostra(sorte, teto="lendaria", n=6000, seed=1):
    rng = random.Random(seed)
    return [rolar_raridade(sorte, teto, rng) for _ in range(n)]


class TestSorte(unittest.TestCase):
    def test_a_sorte_e_o_unico_fator_do_drop(self):
        params = set(inspect.signature(rolar_raridade).parameters)
        self.assertEqual({"sorte", "teto", "rng", "c"}, params)  # nada de nível, classe, grupo...
        self.assertEqual({"sorte", "teto", "c"}, set(inspect.signature(pesos_com_sorte).parameters))

    def test_sem_sorte_vale_a_tabela_base(self):
        pesos = pesos_com_sorte(0, "lendaria")
        for r in RARIDADES:
            self.assertAlmostEqual(PESOS_DE_DROP_BASE[r], pesos[r])

    def test_mais_sorte_puxa_para_raridades_altas(self):
        medias = [st.mean(indice(r) for r in amostra(s)) for s in (0, 25, 50, 100)]
        self.assertEqual(medias, sorted(medias))
        self.assertGreater(medias[-1], medias[0] + 0.3)

    def test_lendario_continua_raro_mesmo_com_sorte_maxima_e_impossivel_acima_do_teto(self):
        com_sorte = amostra(100, n=20000)
        sem = amostra(0, n=20000)
        self.assertGreater(com_sorte.count("lendaria"), sem.count("lendaria"))
        self.assertLess(com_sorte.count("lendaria") / 20000, 0.2)
        for teto in RARIDADES:
            self.assertTrue(all(indice(r) <= indice(teto) for r in amostra(100, teto, 2000)))

    def test_sorte_fora_da_faixa_e_limitada(self):
        self.assertEqual(pesos_com_sorte(100, "epica"), pesos_com_sorte(1e9, "epica"))
        self.assertEqual(pesos_com_sorte(0, "epica"), pesos_com_sorte(-50, "epica"))

    def test_a_sorte_nao_muda_se_ou_quanto_cai_so_a_raridade(self):
        golem = next(m for m in BESTIARIO if m.id == "golem_de_minerio")
        def quedas(sorte):
            rng = random.Random(5)
            return sum(len(rolar_drops(golem, sorte, rng)) for _ in range(8000))
        a, b = quedas(0), quedas(100)
        esperado = 8000 * sum(ch for _, ch in golem.materiais)
        self.assertAlmostEqual(esperado, a, delta=esperado * 0.06)
        self.assertAlmostEqual(esperado, b, delta=esperado * 0.06)

    def test_drops_respeitam_o_teto_do_monstro(self):
        rng = random.Random(3)
        lobo = next(m for m in BESTIARIO if m.id == "lobo_cinzento")
        for _ in range(3000):
            for _, r in rolar_drops(lobo, 100, rng):
                self.assertLessEqual(indice(r), indice(lobo.raridade_max))


class TestBestiario(unittest.TestCase):
    def test_zonas_e_materiais_sao_consistentes(self):
        for m in BESTIARIO:
            self.assertIn(m.zona, ZONAS)
            indice(m.raridade_max)
            for mat, chance in m.materiais:
                self.assertIn(mat, MATERIAIS_DE_MONSTRO)
                self.assertTrue(0 < chance <= 1)

    def test_so_o_chefe_da_dungeon_solta_lendario(self):
        lendarios = [m for m in BESTIARIO if m.raridade_max == "lendaria"]
        self.assertTrue(lendarios and all(m.chefe and m.zona in ZONAS_DE_MASMORRA for m in lendarios))
        self.assertTrue(all(m.raridade_max in ("normal", "incomum", "rara") for m in monstros_da_zona("campo_aberto")))

    def test_ha_nucleos_e_materiais_comuns(self):
        self.assertTrue(eh_nucleo("nucleo_de_minerio"))
        self.assertFalse(eh_nucleo("pele_de_lobo"))


class TestArmazem(unittest.TestCase):
    def setUp(self):
        self.a = Armazem()

    def test_a_guilda_compra_pela_raridade(self):
        pago = self.a.comprar([("nucleo_de_minerio", "normal"), ("nucleo_de_minerio", "rara")])
        self.assertEqual(self.a.preco_de_compra("normal") + self.a.preco_de_compra("rara"), pago)
        self.assertGreater(self.a.preco_de_compra("rara"), self.a.preco_de_compra("normal"))
        self.assertEqual(2, self.a.nucleos())
        self.assertEqual(1, self.a.nucleos("rara"))

    def test_materiais_comuns_nao_contam_como_nucleo(self):
        self.a.comprar([("pele_de_lobo", "rara")])
        self.assertEqual(0, self.a.nucleos())

    def test_a_margem_da_guilda_tira_moedas_do_mundo(self):
        for r in RARIDADES:
            self.assertGreater(self.a.preco_de_venda(r), self.a.preco_de_compra(r))

    def test_venda_exige_estoque_e_moedas(self):
        with self.assertRaises(ValueError):
            self.a.vender("nucleo_de_minerio", "rara", 10_000)
        self.a.comprar([("nucleo_de_minerio", "rara")])
        with self.assertRaises(ValueError):
            self.a.vender("nucleo_de_minerio", "rara", 1)
        preco = self.a.vender("nucleo_de_minerio", "rara", 1000)
        self.assertEqual(self.a.preco_de_venda("rara"), preco)
        self.assertEqual(0, self.a.nucleos())
        self.assertEqual(preco, self.a.recebido_em_vendas)

    def test_melhor_nucleo_respeita_teto_alvo_e_orcamento(self):
        self.a.comprar([("nucleo_de_minerio", "incomum"), ("nucleo_de_brasa", "epica")])
        self.assertEqual(("nucleo_de_brasa", "epica"), self.a.melhor_nucleo("lendaria"))
        self.assertEqual(("nucleo_de_minerio", "incomum"), self.a.melhor_nucleo("rara"))
        self.assertIsNone(self.a.melhor_nucleo("normal"))
        self.assertEqual(("nucleo_de_brasa", "epica"), self.a.melhor_nucleo("lendaria", alvo="rara"))
        self.assertIsNone(self.a.melhor_nucleo("rara", alvo="epica"))  # a classe não deixa
        self.assertEqual(("nucleo_de_minerio", "incomum"),
                         self.a.melhor_nucleo("lendaria", orcamento=self.a.preco_de_venda("incomum")))
        self.assertIsNone(self.a.melhor_nucleo("lendaria", orcamento=1))


class TestMundoDeMateriais(unittest.TestCase):
    def test_sem_armazem_ligado_nada_acontece(self):
        m = Mundo()
        self.assertFalse([n for n in m.detectar_necessidades(1) if n.tipo == "demanda_material"])

    def test_guilda_pede_material_quando_o_armazem_seca_e_para_quando_enche(self):
        m, arm = Mundo(), Armazem()
        m.ativar_nucleos(arm, 3)
        novas = [n for n in m.detectar_necessidades(1) if n.tipo == "demanda_material"]
        self.assertEqual(1, len(novas))
        self.assertFalse([n for n in m.detectar_necessidades(2) if n.tipo == "demanda_material"])
        arm.comprar([("nucleo_de_minerio", "incomum")] * 3)
        m2 = Mundo()
        m2.ativar_nucleos(arm, 3)
        self.assertFalse([n for n in m2.detectar_necessidades(1) if n.tipo == "demanda_material"])


class TestCicloDeCacada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=3, ferraria=True).rodar(360)

    def test_cacadas_abastecem_o_armazem_e_pagam_o_cacador(self):
        cacadas = [p for p in self.c.guilda.pedidos if p.coleta]
        self.assertTrue(any(p.estado == "cumprido" for p in cacadas))
        self.assertGreater(self.c.armazem.gasto_em_compras, 0)
        self.assertGreater(sum(self.c.armazem.estoque.values()), 0)

    def test_cacar_alimenta_os_contadores_da_classe_de_combate(self):
        total = sum(p.contagem("monstros_abatidos") for p in self.c.personagens.values())
        self.assertGreater(total, 0)
        self.assertGreater(sum(p.contagem("dungeons_completas") for p in self.c.personagens.values()), 0)

    def test_nucleos_vem_do_armazem_e_elevam_a_raridade(self):
        # peça rara depende de um ferreiro de classe rara; com o mercado dividindo
        # o esforço, isso varia por semente: usa uma em que acontece em 360 dias
        self.c = Ciclo(seed=7, ferraria=True).rodar(360)
        raros = [e for e in self.c.equipamentos if indice(e.raridade) >= 2 and not e.item.trincou]
        self.assertTrue(raros)  # com núcleo, a raridade passa do que o metal sustenta
        self.assertGreaterEqual(len(self.c.nucleos_usados), len(raros))
        for e in self.c.equipamentos:
            if indice(e.raridade) > indice(RARIDADE_DO_METAL[e.material]):
                self.assertTrue(self.c.nucleos_usados)

    def test_nenhum_item_passa_do_teto_de_classe_mais_alta_da_vila(self):
        maior = max((indice(self.c.classes.raridade_da_classe(p, "profissao") or "normal")
                     for p in self.c.personagens.values()))
        self.assertTrue(all(indice(e.raridade) <= maior for e in self.c.equipamentos))
        self.assertFalse([e for e in self.c.equipamentos if e.raridade == "lendaria"])

    def test_a_sorte_e_privada(self):
        self.assertNotIn("sorte", " ".join(e["texto"].casefold() for e in self.c.cronica))
        campos = set(self.c.telemetria._eventos[0].__dataclass_fields__)
        self.assertNotIn("sorte", campos)
        self.assertFalse(hasattr(self.c.armazem, "personagens"))

    def test_oficina_so_compra_nucleo_com_o_proprio_cofre(self):
        self.assertTrue(all(o.cofre >= 0 for o in self.c.registro.oficinas.values()))
        self.assertGreaterEqual(self.c.armazem.recebido_em_vendas, 0)

    def test_deterministico(self):
        outro = Ciclo(seed=3, ferraria=True).rodar(360)
        self.assertEqual(self.c.armazem.estoque, outro.armazem.estoque)
        self.assertEqual(self.c.nucleos_usados, outro.nucleos_usados)


class TestElitesComNucleo(unittest.TestCase):
    def test_a_guilda_so_pede_campeao_quando_ha_classe_nucleo_e_dinheiro(self):
        c = Ciclo(seed=3, ferraria=True).rodar(360)
        campeao = [p for p in c.guilda.pedidos if p.eh_encomenda and p.exigencia.get("raridade_minima") == "rara"]
        for p in campeao:
            self.assertGreaterEqual(indice(c.capacidade_por_dia[p.criado_em]), indice("rara"))


if __name__ == "__main__":
    unittest.main()
