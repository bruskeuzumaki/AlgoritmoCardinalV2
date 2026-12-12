"""Registro de feitos: o primeiro a derrotar uma forma evoluída."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.feitos import Feito, RegistroDeFeitos


class TestFeitos(unittest.TestCase):
    def test_so_o_primeiro_conta(self):
        r = RegistroDeFeitos()
        self.assertIsNotNone(r.registrar(5, "dungeon", 1, [("ana", True)]))
        self.assertIsNone(r.registrar(9, "dungeon", 1, [("bia", True)]))
        self.assertEqual(["ana"], list(r.todos()[0].herois))

    def test_cada_nivel_e_cada_masmorra_tem_o_seu(self):
        r = RegistroDeFeitos()
        for z, n in (("dungeon", 1), ("dungeon", 2), ("ruinas_antigas", 1)):
            self.assertIsNotNone(r.registrar(1, z, n, [("ana", True)]))
        self.assertEqual(3, len(r.todos()))

    def test_forma_normal_nao_gera_feito(self):
        self.assertIsNone(RegistroDeFeitos().registrar(1, "dungeon", 0, [("ana", True)]))

    def test_quem_nao_consentiu_aparece_como_anonimo(self):
        r = RegistroDeFeitos()
        f = r.registrar(1, "dungeon", 1, [("ana", True), ("bia", False)])
        self.assertEqual(("ana", "um aventureiro anônimo"), f.herois)
        self.assertNotIn("bia", f.texto())

    def test_o_texto_traz_o_nome_da_forma_evoluida(self):
        f = RegistroDeFeitos().registrar(1, "dungeon", 2, [("ana", True)])
        self.assertIn("Rei Golem Ancestral", f.texto())

    def test_o_feito_nao_guarda_estatisticas(self):
        self.assertEqual({"dia", "zona", "nivel", "chefe", "herois"}, set(Feito.__dataclass_fields__))

    def test_ninguem_lutou_nao_registra(self):
        self.assertIsNone(RegistroDeFeitos().registrar(1, "dungeon", 1, []))


class TestNoCiclo(unittest.TestCase):
    def test_o_cardinal_nao_ve_o_registro(self):
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=3)
        for parte in (c.motor, c.guilda, c.mundo, c.telemetria):
            self.assertFalse(hasattr(parte, "feitos"))

    def test_expedicao_marca_o_nivel_do_chefe_mutante(self):
        from cardinal.cacada_livre import Expedicao
        self.assertEqual(0, Expedicao("dungeon", ["a"]).chefe_mutante)


if __name__ == "__main__":
    unittest.main()
