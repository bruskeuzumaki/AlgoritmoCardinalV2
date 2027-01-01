"""A recusa de uma habilidade diz o que falta, não só "não serve"."""
import unittest

from cardinal.combate import Arma
from cardinal.habilidades import HABILIDADES
from cardinal.zona_viva import _porque_nao_serve


class TestMotivosDeRecusa(unittest.TestCase):
    def test_lamina_eterna_pede_arma_epica_e_diz_a_que_tem(self):
        h = HABILIDADES["lamina_eterna"]
        m = _porque_nao_serve(h, Arma("incomum", 60.0), 0.0)
        self.assertIn("épica ou melhor", m)
        self.assertIn("incomum", m)
        self.assertIn(h.nome, m)

    def test_sem_arma_conta_como_a_arma_padrao(self):
        self.assertIn("a sua é normal", _porque_nao_serve(HABILIDADES["lamina_eterna"], None, 0.0))

    def test_obra_propria(self):
        h = HABILIDADES["brasa_na_lamina"]
        self.assertIn("forjada por você", _porque_nao_serve(h, Arma("rara", 70.0, False), 50.0))

    def test_calor(self):
        h = HABILIDADES["golpe_de_forja"]
        m = _porque_nao_serve(h, Arma("rara", 70.0, True), 5.0)
        self.assertIn("calor", m)
        self.assertIn("5 de 40", m)


if __name__ == "__main__":
    unittest.main()
