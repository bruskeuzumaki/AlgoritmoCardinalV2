"""Rumores: avisos vagos, sem números e sem expor condições secretas."""

from __future__ import annotations

import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.cacada_livre import MundoAberto
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.estouro import GestaoDeEstouro
from cardinal.rumores import ENCHENDO, LOTADA, MUDOU, TRANSBORDOU, Rumores


def simular(dias, mutacao=None):
    m, g, r = MundoAberto(), GestaoDeEstouro(C), Rumores(C)
    rng = random.Random(1)
    saida = []
    for d in range(1, dias + 1):
        m.avancar()
        if mutacao and d == mutacao[0]:
            m.mutacao["dungeon"] = mutacao[1]
        g.fechar_dia(d, m)
        saida += [(d, t) for t in r.do_dia(d, g, m, rng)]
    return saida


class TestRumores(unittest.TestCase):
    def test_nenhum_rumor_tem_numero(self):
        for frase in ENCHENDO + LOTADA + TRANSBORDOU + MUDOU:
            self.assertIsNone(re.search(r"\d", frase), frase)

    def test_comeca_antes_do_chamado_da_guilda(self):
        saida = simular(C.estouro_dias_alerta + 5)
        primeiro = min(d for d, _ in saida)
        self.assertLess(primeiro, C.estouro_dias_alerta)

    def test_ha_rumor_de_transbordamento(self):
        saida = simular(C.estouro_dias_estouro + 2)
        self.assertTrue(any("fúria" in t for _, t in saida))

    def test_mutacao_gera_um_rumor_so_depois_de_acontecer(self):
        saida = simular(30, mutacao=(10, 1))
        mudou = [d for d, t in saida if "já não é o mesmo" in t]
        self.assertEqual([10], mudou)

    def test_rumores_nao_citam_condicoes(self):
        proibidas = ("mortos", "morreram", "sem conquista", "lotad", "dias")
        for frase in MUDOU:
            for p in proibidas:
                self.assertNotIn(p, frase)

    def test_nao_repete_a_toda_hora(self):
        m, g, r = MundoAberto(), GestaoDeEstouro(C), Rumores(C)
        rng = random.Random(1)
        for d in range(1, 120):
            m.avancar()
            g.fechar_dia(d, m)
            r.do_dia(d, g, m, rng)
        por_zona = {}
        for d, z, _ in r.emitidos:
            por_zona.setdefault(z, []).append(d)
        for dias in por_zona.values():
            for a, b in zip(dias, dias[1:]):
                self.assertGreaterEqual(b - a, 5)   # por tipo a espera é maior; fases diferentes podem se suceder


if __name__ == "__main__":
    unittest.main()
