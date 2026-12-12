"""Dificuldade por faixa de poder: o Cardinal facilita só a faixa que falha."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.guilda import Guilda
from cardinal.mundo import Mundo
from cardinal.propostas import MotorDePropostas
from cardinal.telemetria import Telemetria
from testes.test_cardinal import ESCOLTA, catalogo_inicial, pedido


def popular_faixa(tele, faixa, concluiram, falharam, prefixo):
    ped = pedido(modelo=ESCOLTA, versao=1)
    n = 0
    for tipo, qtd in (("concluiu_etapa", concluiram), ("falhou", falharam)):
        for _ in range(qtd):
            tele.registrar(1, f"{prefixo}{n}", True, ped, tipo, etapa="estrada", faixa=faixa)
            n += 1


class TestAjustePorFaixa(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_inicial()
        self.tele = Telemetria(b"sal")
        self.motor = MotorDePropostas(self.cat.somente_leitura(), self.tele,
                                      Guilda(self.cat.somente_leitura(), random.Random(1)))

    def test_todo_modelo_nasce_com_ajuste_neutro(self):
        e = self.cat.atual(ESCOLTA)["etapas"]["estrada"]
        self.assertEqual({"0": 1.0, "1": 1.0, "2": 1.0, "3": 1.0, "4": 1.0}, e["ajuste_por_faixa"])

    def test_so_a_faixa_que_falha_e_facilitada(self):
        popular_faixa(self.tele, 0, 4, 16, "a")    # faixa fraca: 80% falham
        popular_faixa(self.tele, 3, 18, 2, "b")    # faixa forte: 10% falham
        props = self.motor.analisar(10, Mundo())
        faixas = [p for p in props if p.diffs[0]["caminho"][2:3] == ["ajuste_por_faixa"]]
        self.assertEqual(1, len(faixas))
        self.assertEqual(["etapas", "estrada", "ajuste_por_faixa", "0"], faixas[0].diffs[0]["caminho"])
        self.assertLess(faixas[0].diffs[0]["para"], 1.0)
        self.assertEqual([], [p for p in props if p.diffs[0]["caminho"][-1] == "dificuldade"])
        self.assertEqual([], C.validar_proposta("modelo", faixas[0].diffs))

    def test_se_todas_as_faixas_falham_a_proposta_e_geral(self):
        popular_faixa(self.tele, 0, 4, 16, "a")
        popular_faixa(self.tele, 3, 4, 16, "b")
        props = self.motor.analisar(10, Mundo())
        self.assertTrue(any(p.diffs[0]["caminho"][-1] == "dificuldade" for p in props))
        self.assertFalse(any(p.diffs[0]["caminho"][2:3] == ["ajuste_por_faixa"] for p in props))

    def test_constituicao_so_deixa_facilitar_ate_o_piso(self):
        caminho = ["etapas", "estrada", "ajuste_por_faixa", "0"]
        self.assertTrue(C.validar_proposta("modelo", [{"caminho": caminho, "de": 1.0, "para": 1.2}]))
        self.assertTrue(C.validar_proposta("modelo", [{"caminho": caminho, "de": 0.7, "para": 0.5}]))
        self.assertEqual([], C.validar_proposta("modelo", [{"caminho": caminho, "de": 1.0, "para": 0.85}]))

    def test_o_ajuste_vale_so_para_a_faixa(self):
        etapas = {"estrada": {"distancia": 0.5, "dificuldade": 0.8, "ajuste_por_faixa": {"0": 0.5, "1": 1.0}}}
        self.assertAlmostEqual(0.4, Ciclo._etapas_da_faixa(etapas, 0)["estrada"]["dificuldade"])
        self.assertEqual(0.8, Ciclo._etapas_da_faixa(etapas, 1)["estrada"]["dificuldade"])
        self.assertEqual(0.8, Ciclo._etapas_da_faixa(etapas, 3)["estrada"]["dificuldade"])


if __name__ == "__main__":
    unittest.main()
