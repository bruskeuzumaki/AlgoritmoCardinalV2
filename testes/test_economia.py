import unittest

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C


class TestSumidourosDaEconomia(unittest.TestCase):
    def test_a_guilda_paga_pouco_pela_sucata_de_ofertas_vencidas(self):
        self.assertLessEqual(C.mercado_sucata, 0.15)   # senão o excesso de produção vira moeda nova

    def test_manutencao_da_oficina_tira_moedas_do_cofre_e_do_mundo(self):
        c = Ciclo(seed=3, ferraria=True)
        dono = c.jogadores[0].id
        c.registro.creditar(dono, 1000)
        of = c.registro.criar(dono, "Martelo Fiel", 1)
        of.cofre = 100000
        c._manutencao_das_oficinas()
        esperado = int(100000 * C.oficina_manutencao_diaria)
        self.assertEqual(100000 - esperado, of.cofre)
        self.assertEqual(esperado, c.moedas_de_manutencao)

    def test_cofre_pequeno_nao_paga_manutencao(self):
        c = Ciclo(seed=3, ferraria=True)
        dono = c.jogadores[0].id
        c.registro.creditar(dono, 1000)
        of = c.registro.criar(dono, "Martelo Fiel", 1)
        of.cofre = 100
        c._manutencao_das_oficinas()
        self.assertEqual(100, of.cofre)


if __name__ == "__main__":
    unittest.main()
