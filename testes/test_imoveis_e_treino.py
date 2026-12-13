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
        self.assertEqual(25000, r.comprar("a", 99999))  # o solar, quarto nível
        self.assertEqual(0, r.comprar("a", 99999))      # já é solar: não há o que melhorar
        self.assertEqual(4, r.nivel["a"])
        self.assertEqual(32800, r.moedas_de_compra)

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


class TestSolar(unittest.TestCase):
    def _solar(self):
        r = RegistroDeImoveis(C)
        for _ in range(4):
            r.comprar("a", 10 ** 6)
        return r

    def test_o_solar_da_deposito_enorme_e_so_aparece_no_mapa_em_dia_e_com_o_nome_do_dono(self):
        r = self._solar()
        self.assertEqual(200, r.deposito_extra("a"))
        self.assertEqual(["Solar nº 1"], r.marcos_no_mapa())    # nunca o id do jogador
        r.nomear("a", "Solar do Corvo")
        self.assertEqual(["Solar do Corvo"], r.marcos_no_mapa())
        r.manutencao_do_dia("a", 0)                              # manutenção atrasada
        self.assertEqual([], r.marcos_no_mapa())
        self.assertEqual(4, r.nivel["a"])                        # mas o solar continua dele

    def test_so_o_solar_vira_marco(self):
        r = RegistroDeImoveis(C)
        r.comprar("b", 400)
        with self.assertRaises(ValueError):
            r.nomear("b", "Casebre")

    def test_salao_de_trofeus_so_mostra_titulos_de_quem_tem_nome_publico(self):
        from cardinal.feitos import RegistroDeFeitos
        f = RegistroDeFeitos()
        f.registrar(1, "dungeon", 1, [("a", True), ("b", False)])
        self.assertTrue(f.salao_de_trofeus("a"))
        self.assertEqual([], f.salao_de_trofeus("b"))            # nunca consentiu
        f.ocultar_nome("a")
        self.assertEqual([], f.salao_de_trofeus("a"))            # ocultou depois


class TestMecenato(unittest.TestCase):
    def _ciclo(self):
        c = Ciclo(seed=3, ferraria=True)
        c.dia = 10
        return c, [j.id for j in c.jogadores]

    def test_a_guilda_retem_a_taxa_e_o_resto_vai_para_quem_conquista(self):
        c, ids = self._ciclo()
        c.mecenato["dungeon"] = {"patrono": ids[0], "valor": 900, "expira_em": 40}
        antes = [c.registro.saldo(i) for i in ids[1:3]]
        c._pagar_mecenato("dungeon", ids[1:3])
        self.assertEqual(450, c.registro.saldo(ids[1]) - antes[0])
        self.assertEqual(450, c.registro.saldo(ids[2]) - antes[1])
        self.assertNotIn("dungeon", c.mecenato)
        self.assertEqual(900, c.recompensas_de_mecenato)

    def test_sem_conquista_o_saldo_volta_ao_patrono(self):
        c, ids = self._ciclo()
        antes = c.registro.saldo(ids[0])
        c.mecenato["dungeon"] = {"patrono": ids[0], "valor": 900, "expira_em": 12}
        c._expirar_mecenato(11)
        self.assertIn("dungeon", c.mecenato)
        c._expirar_mecenato(12)
        self.assertNotIn("dungeon", c.mecenato)
        self.assertEqual(antes + 900, c.registro.saldo(ids[0]))

    def test_so_o_dono_de_solar_com_moedas_financia_e_a_taxa_sai_do_mundo(self):
        c, ids = self._ciclo()
        j = c.jogadores[0]
        c.registro.carteiras[j.id] = 10 ** 6
        for _ in range(4):
            c.imoveis.comprar(j.id, 10 ** 6)
        c.rf.random = lambda: 0.0                                 # sorteio sempre favorável
        c._mecenato(j)
        self.assertEqual(1, len(c.mecenato))
        r = next(iter(c.mecenato.values()))
        self.assertEqual(900, r["valor"])
        self.assertEqual(100, c.moedas_de_mecenato_taxa)
        self.assertEqual(10 ** 6 - 1000, c.registro.saldo(j.id))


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



class TestSedeDoGrupo(unittest.TestCase):
    def _solar(self):
        r = RegistroDeImoveis(C)
        for _ in range(4):
            r.comprar("dono", 10 ** 6)
        return r

    def test_o_dono_do_solar_hospeda_companheiros_ate_o_limite(self):
        r = self._solar()
        for i in range(C.imovel_sede_max):
            self.assertTrue(r.hospedar("dono", f"c{i}"))
        self.assertFalse(r.hospedar("dono", "extra"))            # sede cheia
        self.assertFalse(r.hospedar("dono", "c0"))               # já hospedado
        self.assertFalse(r.hospedar("dono", "dono"))             # não hospeda a si mesmo

    def test_so_solar_em_dia_tem_sede(self):
        r = RegistroDeImoveis(C)
        r.comprar("casa", 10 ** 6); r.comprar("casa", 10 ** 6)
        self.assertFalse(r.hospedar("casa", "x"))
        r = self._solar()
        r.manutencao_do_dia("dono", 0)                           # atrasou
        self.assertFalse(r.hospedar("dono", "x"))

    def test_o_hospede_ganha_deposito_enquanto_a_sede_esta_em_dia_e_nao_perde_nada_se_ela_cai(self):
        r = self._solar()
        r.hospedar("dono", "g")
        self.assertEqual(C.imovel_deposito_do_convidado, r.deposito_extra("g"))
        r.manutencao_do_dia("dono", 0)                           # o solar atrasa
        self.assertEqual(0, r.deposito_extra("g"))               # o conforto some, o hóspede não perde nada seu
        r.sair_da_sede("dono", "g")
        self.assertEqual(0, r.deposito_extra("g"))

    def test_hospedagem_no_ciclo_cobra_do_dono_e_nao_da_poder(self):
        c = Ciclo(seed=3, ferraria=True)
        dono, g1, g2 = (j.id for j in c.jogadores[:3])
        c.registro.carteiras[dono] = 10 ** 6
        for _ in range(4):
            c.imoveis.comprar(dono, 10 ** 6)
        c.imoveis.hospedar(dono, g1); c.imoveis.hospedar(dono, g2)
        antes = c.registro.saldo(dono)
        c.rf.random = lambda: 0.99    # não compra nem financia nada hoje
        c._imoveis_do_dia()
        custo_base = int(C.imoveis[3][2])
        esperado = int(2 * C.imovel_custo_por_convidado)
        self.assertEqual(esperado, antes - c.registro.saldo(dono) - custo_base)


if __name__ == "__main__":
    unittest.main()
