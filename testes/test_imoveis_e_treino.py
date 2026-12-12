import unittest

from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.imoveis import RegistroDeImoveis


class TestImoveis(unittest.TestCase):
    def test_compra_melhora_em_ordem_e_a_moeda_sai_do_mundo(self):
        r = RegistroDeImoveis(C)
        self.assertEqual(0, r.comprar("a", 299))        # saldo curto: não compra
        self.assertEqual(300, r.comprar("a", 5000))
        self.assertEqual(1500, r.comprar("a", 5000))
        self.assertEqual(6000, r.comprar("a", 9000))
        self.assertEqual(0, r.comprar("a", 99999))      # já é mansão: não há o que melhorar
        self.assertEqual(3, r.nivel["a"])
        self.assertEqual(7800, r.moedas_de_compra)

    def test_deposito_cresce_com_o_nivel_e_nao_da_poder(self):
        r = RegistroDeImoveis(C)
        self.assertEqual(0, r.deposito_extra("a"))
        r.comprar("a", 400)
        self.assertEqual(20, r.deposito_extra("a"))
        r.comprar("a", 5000)
        self.assertEqual(50, r.deposito_extra("a"))
        self.assertFalse(any(hasattr(r, n) for n in ("personagens", "classes", "atributos", "poder")))

    def test_manutencao_atrasada_suspende_o_conforto_mas_nunca_toma_o_imovel(self):
        r = RegistroDeImoveis(C)
        r.comprar("a", 400)
        for _ in range(10):
            r.manutencao_do_dia("a", 0)                  # sem moedas
        self.assertEqual(0, r.deposito_extra("a"))       # conforto suspenso
        self.assertEqual(1, r.nivel["a"])                # mas o imóvel continua dele
        for _ in range(10):
            r.manutencao_do_dia("a", 1000)               # voltou a pagar
        self.assertEqual(20, r.deposito_extra("a"))

    def test_manutencao_fracionaria_se_acumula_sem_cobrar_antes_da_hora(self):
        r = RegistroDeImoveis(C)
        r.comprar("a", 400)
        cobrado = sum(r.manutencao_do_dia("a", 1000) for _ in range(100))
        self.assertEqual(int(100 * C.imoveis[0][2]), cobrado)

    def test_a_mochila_do_jogador_com_imovel_guarda_mais(self):
        c = Ciclo(seed=3, ferraria=True)
        a, b = c.jogadores[0].id, c.jogadores[1].id
        c.imoveis.comprar(a, 400)
        for _ in range(C.mochila_de_saque_max + 10):
            c._guardar_na_mochila(a, ("ferro", "rara"))
            c._guardar_na_mochila(b, ("ferro", "rara"))
        self.assertEqual(C.mochila_de_saque_max + 10, len(c.saque_pendente[a]))   # tudo coube
        self.assertEqual(C.mochila_de_saque_max, len(c.saque_pendente[b]))


class TestTaxaDeTreino(unittest.TestCase):
    class _Classe:
        def __init__(self, raridade):
            self.raridade = raridade

    def _ciclo(self, saldo, novas):
        c = Ciclo(seed=3, ferraria=True)
        jid = c.jogadores[0].id
        c.registro.carteiras[jid] = saldo
        c.classes.avaliar = lambda p, dia: novas
        return c, c.personagens[jid], jid

    def test_cobra_a_taxa_da_raridade(self):
        c, p, jid = self._ciclo(5000, [self._Classe("epica")])
        c._avaliar_classes(p, 1)
        self.assertEqual(5000 - 500, c.registro.saldo(jid))
        self.assertEqual(500, c.moedas_de_treino)

    def test_nunca_cobra_mais_que_metade_do_saldo_e_nunca_impede_a_classe(self):
        c, p, jid = self._ciclo(100, [self._Classe("lendaria")])
        novas = c._avaliar_classes(p, 1)
        self.assertEqual(1, len(novas))                  # a classe vem do mesmo jeito
        self.assertEqual(50, c.registro.saldo(jid))
        self.assertEqual(50, c.moedas_de_treino)

    def test_classe_normal_nao_custa_e_sem_moedas_nao_cobra(self):
        c, p, jid = self._ciclo(1000, [self._Classe("normal")])
        c._avaliar_classes(p, 1)
        self.assertEqual(1000, c.registro.saldo(jid))
        c, p, jid = self._ciclo(0, [self._Classe("rara")])
        c._avaliar_classes(p, 1)
        self.assertEqual(0, c.registro.saldo(jid))


if __name__ == "__main__":
    unittest.main()
