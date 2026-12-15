"""A história no jogo: textos completos, sem números, sem entregar o mistério e sem mexer na simulação."""

from __future__ import annotations

import random
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import MATERIAIS_DE_MONSTRO
from cardinal.cacada_livre import MundoAberto
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.estouro import GestaoDeEstouro
from cardinal.historia import BATIDA, CAMADAS, JURAMENTADA, MATERIAIS, POVO, PROIBIDA, descrever
from cardinal.rumores import Rumores

TODOS = POVO + PROIBIDA + JURAMENTADA + BATIDA + tuple(t for par in MATERIAIS.values() for t in par)


def simular(dias):
    m, g, r, rng = MundoAberto(), GestaoDeEstouro(C), Rumores(C), random.Random(1)
    estouros, batidas = {}, {}
    for d in range(1, dias + 1):
        m.avancar()
        for ev in g.fechar_dia(d, m):
            if ev.tipo == "estouro":
                estouros.setdefault(ev.zona, d)
        antes = set(r._ultimo)
        r.do_dia(d, g, m, rng)
        for _, tipo in set(r._ultimo) - antes:
            if tipo.startswith("batida:"):
                batidas.setdefault(tipo.split(":")[1], d)
    return estouros, batidas, r, rng


class TestHistoria(unittest.TestCase):
    def test_todo_material_tem_nome_e_texto(self):
        self.assertEqual(set(MATERIAIS_DE_MONSTRO), set(MATERIAIS))
        self.assertEqual("Nucleo estranho", descrever("nucleo_estranho")["nome"])

    def test_nada_tem_numero_nem_entrega_o_misterio(self):
        for t in TODOS:
            self.assertIsNone(re.search(r"\d", t), t)
            for p in ("sorte", "juramentado", "trinco", "porta da chama", "velkar", "faísca"):
                self.assertNotIn(p, t.lower(), t)

    def test_portugues_das_masmorras(self):
        _, _, r, _ = simular(600)
        for _, _, t in r.emitidos:
            self.assertIsNone(re.search(r"\b(de|em) (a|as|o|os) (masmorra|Ruínas|Abismo|Coração)", t), t)

    def test_a_batida_vem_antes_de_cada_estouro(self):
        estouros, batidas, _, _ = simular(300)
        self.assertTrue(estouros)
        for zona, dia in estouros.items():
            self.assertIn(zona, batidas)
            self.assertTrue(0 < dia - batidas[zona] <= 30, (zona, dia, batidas[zona]))

    def test_quanto_mais_funda_a_verdade_mais_rara(self):
        _, _, r, _ = simular(4000)
        conta = {nome: sum(1 for _, _, t in r.emitidos if t in frases) for nome, frases, _ in CAMADAS}
        self.assertGreater(conta["povo"], conta["proibida"])
        self.assertGreater(conta["proibida"], conta["juramentada"])
        self.assertGreater(conta["juramentada"], 0)

    def test_contar_historias_nao_gasta_o_sorteio_do_mundo(self):
        r, rng = Rumores(C), random.Random(5)
        estado = rng.getstate()
        for d in range(1, 200):
            r.do_dia(d, GestaoDeEstouro(C), MundoAberto(), rng)
        self.assertEqual(estado, rng.getstate())
        self.assertTrue(r.emitidos)


if __name__ == "__main__":
    unittest.main()
