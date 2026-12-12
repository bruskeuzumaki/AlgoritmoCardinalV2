"""Registro de feitos: o primeiro a derrotar uma forma evoluída."""

from __future__ import annotations

import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.feitos import ANONIMO, Feito, RegistroDeFeitos


class TestFeitos(unittest.TestCase):
    def test_so_o_primeiro_conta(self):
        r = RegistroDeFeitos()
        self.assertIsNotNone(r.registrar(5, "dungeon", 1, [("ana", True)]))
        self.assertIsNone(r.registrar(9, "dungeon", 1, [("bia", True)]))
        self.assertEqual(("ana",), r.todos()[0].herois)

    def test_cada_nivel_e_cada_masmorra_tem_o_seu(self):
        r = RegistroDeFeitos()
        for z, n in (("dungeon", 1), ("dungeon", 2), ("ruinas_antigas", 1)):
            self.assertIsNotNone(r.registrar(1, z, n, [("ana", True)]))
        self.assertEqual(3, len(r.todos()))

    def test_forma_normal_e_sem_ninguem_nao_geram_feito(self):
        self.assertIsNone(RegistroDeFeitos().registrar(1, "dungeon", 0, [("ana", True)]))
        self.assertIsNone(RegistroDeFeitos().registrar(1, "dungeon", 1, []))

    def test_quem_nao_consentiu_aparece_como_anonimo(self):
        r = RegistroDeFeitos()
        f = r.registrar(1, "dungeon", 1, [("ana", True), ("bia", False)])
        self.assertEqual(("ana", ANONIMO), r.nomes_publicos(f))
        self.assertNotIn("bia", r.texto(f))

    def test_o_jogador_pode_ocultar_o_nome_depois_e_mostrar_de_novo(self):
        r = RegistroDeFeitos()
        f = r.registrar(1, "dungeon", 1, [("ana", True)])
        r.ocultar_nome("ana")
        self.assertEqual((ANONIMO,), r.nomes_publicos(f))
        self.assertIsNone(r.titulo_publico("ana"))
        self.assertTrue(r.mostrar_nome("ana"))
        self.assertEqual(("ana",), r.nomes_publicos(f))

    def test_quem_nunca_consentiu_nao_consegue_se_mostrar(self):
        r = RegistroDeFeitos()
        f = r.registrar(1, "dungeon", 1, [("bia", False)])
        self.assertFalse(r.mostrar_nome("bia"))
        self.assertEqual((ANONIMO,), r.nomes_publicos(f))

    def test_o_texto_traz_o_nome_da_forma_evoluida(self):
        r = RegistroDeFeitos()
        self.assertIn("Rei Golem Ancestral", r.texto(r.registrar(1, "dungeon", 2, [("ana", True)])))

    def test_o_feito_nao_guarda_estatisticas(self):
        self.assertEqual({"dia", "zona", "nivel", "chefe", "herois"}, set(Feito.__dataclass_fields__))


class TestTitulos(unittest.TestCase):
    def _reg(self):
        r = RegistroDeFeitos()
        r.registrar(1, "dungeon", 1, [("ana", True), ("bia", False)])
        return r

    def test_o_primeiro_grupo_ganha_o_titulo_e_ele_aparece_ao_lado_do_nome(self):
        r = self._reg()
        self.assertEqual("Matador de Rei Golem Devorador", r.titulo_publico("ana"))
        self.assertIn("Salve", r.saudacao_do_npc("ana"))

    def test_quem_nao_e_publico_tem_o_titulo_mas_ninguem_ve(self):
        r = self._reg()
        self.assertEqual(["Matador de Rei Golem Devorador"], r.titulos_de("bia"))
        self.assertIsNone(r.titulo_publico("bia"))
        self.assertIsNone(r.saudacao_do_npc("bia"))
        self.assertTrue(r.reconhecido("bia"))

    def test_so_equipa_titulo_que_tem(self):
        r = self._reg()
        with self.assertRaises(ValueError):
            r.equipar("ana", "Matador de Dragões")

    def test_titulo_nao_da_atributo(self):
        """Nada na classe de títulos toca em poder: os atributos saem só de classe, nível e arma."""
        import inspect
        from cardinal import feitos
        fonte = inspect.getsource(feitos)
        for palavra in ("atributos", "poder_base", "orcamento", "bonus"):
            self.assertNotIn(palavra, fonte.replace("nenhum bônus", ""))

    def test_reconhecimento_nao_inventa_titulo(self):
        self.assertFalse(RegistroDeFeitos().reconhecido("carla"))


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
