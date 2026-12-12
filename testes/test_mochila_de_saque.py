import unittest

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C


class TestMochilaDeSaque(unittest.TestCase):
    def setUp(self):
        self.c = Ciclo(seed=3, ferraria=True)
        self.jid = self.c.jogadores[0].id

    def test_saque_que_nao_coube_no_orcamento_fica_na_mochila_e_nao_se_perde(self):
        self.c._guardar_na_mochila(self.jid, ("ferro", "rara"))
        self.assertEqual(1, self.c.vendas_nao_feitas)
        self.assertEqual(0, self.c.vendas_perdidas)
        self.assertEqual(1, len(self.c.saque_pendente[self.jid]))

    def test_sobra_de_orcamento_compra_a_mochila_e_o_jogador_recebe(self):
        self.c._guardar_na_mochila(self.jid, ("ferro", "rara"))
        antes = self.c.registro.saldo(self.jid)
        preco = self.c.armazem.preco_de_compra("rara")
        resto = self.c._vender_mochilas(1000)
        self.assertEqual(1000 - preco, resto)
        self.assertEqual(antes + preco, self.c.registro.saldo(self.jid))
        self.assertNotIn(self.jid, self.c.saque_pendente)

    def test_sem_orcamento_a_mochila_espera(self):
        self.c._guardar_na_mochila(self.jid, ("ferro", "rara"))
        self.assertEqual(0, self.c._vender_mochilas(0))
        self.assertEqual(1, len(self.c.saque_pendente[self.jid]))

    def test_mochila_cheia_descarta_o_de_menor_valor(self):
        for _ in range(C.mochila_de_saque_max):
            self.c._guardar_na_mochila(self.jid, ("ferro", "rara"))
        self.c._guardar_na_mochila(self.jid, ("ferro", "normal"))
        self.assertEqual(1, self.c.vendas_perdidas)
        self.assertEqual(C.mochila_de_saque_max, len(self.c.saque_pendente[self.jid]))
        self.assertNotIn(("ferro", "normal"), self.c.saque_pendente[self.jid])


if __name__ == "__main__":
    unittest.main()
