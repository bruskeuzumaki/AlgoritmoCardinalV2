"""XP que cai contra fracos, participação, patamar de monstros e zonas de elite."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import BESTIARIO, ZONAS_DE_MASMORRA
from cardinal.cacada_livre import PODER_MINIMO_DA_ZONA
from cardinal.combate import poder_do_monstro
from cardinal.missoes_secretas import MISSOES_INICIAIS
from cardinal.progressao import xp_de_abate, participou


class TestXpDeAbate(unittest.TestCase):
    def test_cai_contra_monstro_fraco(self):
        forte = xp_de_abate(0.5, 1.0, 2.0)
        fraco = xp_de_abate(0.5, 1.0, 8.0)
        self.assertLess(fraco, forte * 0.3)

    def test_nunca_chega_a_zero(self):
        self.assertGreater(xp_de_abate(0.1, 1.0, 1000.0), 0)

    def test_teto_contra_monstro_muito_acima(self):
        a = xp_de_abate(0.9, 1.6, 1.0)
        b = xp_de_abate(0.9, 1.6, 0.1)
        self.assertEqual(a, b)

    def test_chefe_vale_o_dobro(self):
        self.assertAlmostEqual(xp_de_abate(0.5, 1.0, 3.0, True), 2 * xp_de_abate(0.5, 1.0, 3.0))


class TestParticipacao(unittest.TestCase):
    def test_solo_sempre_participa(self):
        self.assertTrue(participou(0, 100, 1))

    def test_carregado_nao_participa(self):
        self.assertFalse(participou(1, 100, 4))
        self.assertTrue(participou(20, 100, 4))


class TestPatamar(unittest.TestCase):
    def test_patamar_escala_o_poder(self):
        self.assertAlmostEqual(poder_do_monstro(0.5, 1.5), 1.5 * poder_do_monstro(0.5))

    def test_zonas_de_elite_existem_e_exigem_poder(self):
        zonas = {m.zona for m in BESTIARIO.values()} if isinstance(BESTIARIO, dict) else {m.zona for m in BESTIARIO}
        for z in ("ruinas_antigas", "abismo_da_forja"):
            self.assertIn(z, zonas)
        self.assertLess(PODER_MINIMO_DA_ZONA["dungeon"], PODER_MINIMO_DA_ZONA["ruinas_antigas"])
        self.assertLess(PODER_MINIMO_DA_ZONA["ruinas_antigas"], PODER_MINIMO_DA_ZONA["abismo_da_forja"])

    def test_zonas_de_masmorra_tem_chefe(self):
        itens = BESTIARIO.values() if isinstance(BESTIARIO, dict) else BESTIARIO
        for z in ZONAS_DE_MASMORRA:
            self.assertTrue(any(m.chefe and m.zona == z for m in itens), z)

    def test_patamar_das_missoes_nao_decresce(self):
        ordem = {"rara": 0, "epica": 1, "lendaria": 2}
        ms = sorted(MISSOES_INICIAIS, key=lambda m: ordem[m.raridade])
        pats = [m.patamar for m in ms]
        self.assertEqual(pats, sorted(pats))


class TestSaqueExigeParticipacao(unittest.TestCase):
    def test_o_codigo_nao_rola_saque_para_quem_nao_participou(self):
        import inspect
        from cardinal import cacada_livre
        src = inspect.getsource(cacada_livre.expedicao)
        trecho = src.split("if not presente:")[1].split("continue")[0]
        self.assertNotIn("rolar_drops", trecho)


class TestTelemetriaPorFaixa(unittest.TestCase):
    def test_evento_guarda_so_a_faixa_grossa(self):
        from cardinal.modelos import Evento
        self.assertIn("faixa", Evento.__dataclass_fields__)
        self.assertEqual(Evento.__dataclass_fields__["faixa"].type in (int, "int"), True)

    def test_funil_separa_por_faixa_com_k_anonimato(self):
        from types import SimpleNamespace
        from cardinal.telemetria import Telemetria
        tele = Telemetria(b"sal")
        ped = SimpleNamespace(id=1, modelo_id="m", modelo_versao=1)
        for i in range(6):   # faixa 0: 6 jogadores falham
            tele.registrar(1, f"a{i}", True, ped, "falhou", etapa="x", faixa=0)
        for i in range(2):   # faixa 3: só 2 jogadores (abaixo de k)
            tele.registrar(1, f"b{i}", True, ped, "concluiu_etapa", etapa="x", faixa=3)
        self.assertEqual(tele.funil("m", 1, 0)["x"]["falharam"], 6)
        self.assertEqual(tele.funil("m", 1, 3), {})
        self.assertEqual(tele.funil("m", 1)["x"]["chegaram"], 8)

    def test_motor_nao_facilita_para_todos_se_so_uma_faixa_falha(self):
        from cardinal.propostas import MotorDePropostas
        m = MotorDePropostas.__new__(MotorDePropostas)
        m.limiar_falha = 0.4
        m.ignoradas_por_faixa = []
        self.assertTrue(m._so_algumas_faixas_falham("m", "x", {0: 0.7, 3: 0.05}, 5))
        self.assertEqual(len(m.ignoradas_por_faixa), 1)
        self.assertFalse(m._so_algumas_faixas_falham("m", "x", {0: 0.7, 3: 0.6}, 5))
        self.assertFalse(m._so_algumas_faixas_falham("m", "x", {0: 0.7}, 5))


if __name__ == "__main__":
    unittest.main()
