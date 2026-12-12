"""Durabilidade da arma: a derrota desgasta, o reparo custa moedas, e nunca se fica sem caminho."""

from __future__ import annotations

import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.combate import Arma, bonus_da_arma, custo_do_reparo, desgastar, poder_base
from cardinal.constituicao import CONSTITUICAO as C


class TestDurabilidade(unittest.TestCase):
    def test_arma_nova_nao_muda_o_poder_de_antes(self):
        a = Arma("rara", 80.0)
        self.assertEqual(1.0, a.durabilidade)
        self.assertAlmostEqual(1.0 + 0.25 * 2 + 0.30 * 0.8, bonus_da_arma(a))

    def test_desgaste_reduz_o_bonus_ate_o_piso_e_nunca_abaixo(self):
        a = Arma("epica", 90.0)
        cheio = bonus_da_arma(a) - 1.0
        zero = bonus_da_arma(replace(a, durabilidade=0.0)) - 1.0
        self.assertAlmostEqual(C.durabilidade_piso * cheio, zero)
        self.assertGreater(zero, 0.0)   # nunca fica sem caminho: a arma sempre dá algo

    def test_derrota_desgasta_e_a_durabilidade_nao_fica_negativa(self):
        a = Arma("rara", 70.0)
        for _ in range(20):
            a = desgastar(a, C)
        self.assertEqual(0.0, a.durabilidade)
        self.assertAlmostEqual(0.85, desgastar(Arma("rara", 70.0), C).durabilidade)

    def test_sem_arma_a_derrota_desgasta_a_arma_padrao(self):
        self.assertLess(desgastar(None, C).durabilidade, 1.0)

    def test_poder_cai_com_o_desgaste(self):
        a = Arma("rara", 70.0)
        self.assertGreater(poder_base("rara", a), poder_base("rara", replace(a, durabilidade=0.2)))

    def test_o_reparo_custa_mais_para_raridade_alta_e_mais_desgaste(self):
        base = replace(Arma("normal", 50.0), durabilidade=0.5)
        self.assertEqual(0, custo_do_reparo(Arma("normal", 50.0)))
        self.assertGreater(custo_do_reparo(replace(base, raridade="rara")), custo_do_reparo(base))
        self.assertGreater(custo_do_reparo(replace(base, durabilidade=0.1)), custo_do_reparo(base))


class TestNoCiclo(unittest.TestCase):
    def test_derrotas_geram_desgaste_e_reparo_tira_moedas_do_mundo(self):
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=7, ferraria=True).rodar(60)
        self.assertGreater(c.desgastes, 0)
        self.assertGreater(c.moedas_de_reparo, 0)
        for p in c.personagens.values():
            if p.arma is not None:
                self.assertTrue(0.0 <= p.arma.durabilidade <= 1.0)


if __name__ == "__main__":
    unittest.main()
