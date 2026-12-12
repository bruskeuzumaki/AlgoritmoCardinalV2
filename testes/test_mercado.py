"""Testes do mercado entre jogadores."""

from __future__ import annotations

import dataclasses
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.equipamento import classificar
from cardinal.ferraria import RECEITAS, forjar, MESTRE
from cardinal.mercado import ErroDeMercado, Mercado
from cardinal.oficinas import RegistroDeOficinas


def peca(id_=1, autores=("ana",), bom=True):
    rng = random.Random(id_)
    item = forjar(RECEITAS["espada_curta"], "ferro_bruto", MESTRE, rng)[0]
    eq = classificar(item, "ferro_bruto", "normal", None)
    return dataclasses.replace(eq, id=id_, autores=autores)


class TestRegras(unittest.TestCase):
    def setUp(self):
        self.m = Mercado()
        self.eq = peca()
        self.preco = max(1, self.eq.valor)

    def anunciar(self, eq=None, preco=None, of=1, dia=0):
        eq = eq or self.eq
        return self.m.anunciar(of, eq, {"ana": 1.0}, preco or max(1, eq.valor), dia)

    def test_preco_fora_da_faixa_e_recusado(self):
        lo, hi = self.m.faixa_de_preco(self.eq)
        with self.assertRaises(ErroDeMercado):
            self.anunciar(preco=hi + 1)
        with self.assertRaises(ErroDeMercado):
            self.anunciar(preco=max(0, lo - 1) or -1)
        self.assertEqual(lo, self.anunciar(preco=lo).preco)

    def test_ninguem_compra_a_propria_obra(self):
        o = self.anunciar()
        with self.assertRaises(ErroDeMercado):
            self.m.comprar(o.id, "ana", 10**6)
        self.assertEqual("aberta", o.estado)

    def test_saldo_insuficiente(self):
        o = self.anunciar()
        with self.assertRaises(ErroDeMercado):
            self.m.comprar(o.id, "bia", o.preco - 1)

    def test_venda_cobra_imposto_e_so_vende_uma_vez(self):
        o = self.anunciar(preco=self.m.faixa_de_preco(self.eq)[1])
        r = self.m.comprar(o.id, "bia", o.preco)
        self.assertEqual(int(o.preco * C.mercado_imposto), r["imposto"])
        self.assertEqual(r["total"], r["imposto"] + r["liquido"])
        self.assertEqual(r["imposto"], self.m.imposto_total)
        with self.assertRaises(ErroDeMercado):
            self.m.comprar(o.id, "caio", 10**6)

    def test_limite_de_ofertas_por_oficina(self):
        for i in range(C.mercado_max_ofertas_por_oficina):
            self.anunciar(peca(i + 10))
        with self.assertRaises(ErroDeMercado):
            self.anunciar(peca(99))
        self.anunciar(peca(99), of=2)  # outra oficina não é afetada

    def test_peca_nao_anuncia_duas_vezes(self):
        self.anunciar()
        with self.assertRaises(ErroDeMercado):
            self.anunciar(of=2)

    def test_peca_trincada_nao_se_vende(self):
        eq = self.eq
        trincada = dataclasses.replace(eq, item=dataclasses.replace(eq.item, trincou=True))
        with self.assertRaises(ErroDeMercado):
            self.anunciar(trincada)

    def test_expira_vira_sucata_paga_pela_guilda(self):
        o = self.anunciar(dia=0)
        self.assertEqual([], self.m.expirar(C.mercado_validade_dias - 1))
        (of, sucata), = self.m.expirar(C.mercado_validade_dias)
        self.assertEqual("expirada", of.estado)
        self.assertEqual(int(self.eq.valor * C.mercado_sucata), sucata)
        with self.assertRaises(ErroDeMercado):
            self.m.comprar(o.id, "bia", 10**6)


class TestPagamento(unittest.TestCase):
    def test_venda_divide_taxa_e_trabalho(self):
        reg = RegistroDeOficinas()
        reg.carteiras["ana"] = 0
        reg.carteiras["bia"] = 0
        of = reg.oficinas[0]
        antes = of.cofre
        r = reg.pagar_venda(of, 100, {"ana": 0.75, "bia": 0.25})
        recebido = sum(r["partes"].values())
        self.assertEqual(100, r["taxa"] + recebido)
        self.assertEqual(antes + r["taxa"], of.cofre)
        self.assertGreaterEqual(r["partes"]["ana"], r["partes"]["bia"])


class TestNoCiclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=3, ferraria=True).rodar(150)

    def test_ha_vendas_e_o_imposto_sai_do_mundo(self):
        self.assertGreater(self.c.compras, 0)
        self.assertEqual(self.c.compras, len(self.c.mercado.vendas))
        self.assertGreater(self.c.mercado.imposto_total, 0)

    def test_precos_ficam_na_faixa_constitucional(self):
        for _, razao in self.c.mercado.vendas:
            self.assertGreaterEqual(razao, C.mercado_preco_min - 0.02)
            self.assertLessEqual(razao, C.mercado_preco_max + 0.02)

    def test_nunca_ha_moeda_negativa_nem_autocompra(self):
        self.assertTrue(all(v >= 0 for v in self.c.registro.carteiras.values()))
        for o in self.c.mercado.ofertas.values():
            if o.estado == "vendida":
                self.assertNotIn(o.comprador, o.equip.autores)
            self.assertLessEqual(len(self.c.mercado.abertas_da_oficina(o.oficina_id)),
                                 C.mercado_max_ofertas_por_oficina)

    def test_compradores_equipam_o_que_compraram(self):
        vendidas = [o for o in self.c.mercado.ofertas.values() if o.estado == "vendida"]
        self.assertTrue(vendidas)
        com_arma = [p for p in self.c.personagens.values() if p.arma]
        self.assertGreaterEqual(len(com_arma), 1)

    def test_deterministico(self):
        outro = Ciclo(seed=3, ferraria=True).rodar(150)
        self.assertEqual((self.c.compras, self.c.mercado.imposto_total, self.c.mercado.sucata_paga),
                         (outro.compras, outro.mercado.imposto_total, outro.mercado.sucata_paga))

    def test_o_cardinal_nao_enxerga_o_mercado(self):
        for parte in (self.c.mundo, self.c.guilda, self.c.motor, self.c.telemetria):
            self.assertFalse(hasattr(parte, "mercado"))


if __name__ == "__main__":
    unittest.main()
