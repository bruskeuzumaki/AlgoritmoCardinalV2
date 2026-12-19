"""Os aventureiros simulados que usam a casa de leilões: vendem, compram e pagam pelas mesmas regras de quem joga."""
import unittest

from cardinal import leilao, obras
from cardinal.ciclo import Ciclo
from cardinal.servico import Servico
from testes.test_forja_ao_vivo import _Relogio


def _ciclo(n=10, dias=120, semente=3):
    return Ciclo(seed=semente, n_jogadores=40, ferraria=True, leiloeiros=n).rodar(dias)


class TestSimuladosNoLeilao(unittest.TestCase):
    def test_sem_leiloeiros_o_mundo_e_o_de_antes(self):
        c = _ciclo(0, 60)
        self.assertEqual(c.leiloeiros, [])
        self.assertEqual(c.mundo.leilao, {})
        self.assertEqual((c.vendas_no_leilao, c.compras_no_leilao), (0, 0))

    def test_eles_vendem_e_compram_e_o_imposto_sai_do_mundo(self):
        c = _ciclo(10, 150)
        self.assertEqual(len(c.leiloeiros), 10)
        self.assertGreater(c.compras_no_leilao, 0)
        self.assertEqual(c.compras_no_leilao, c.vendas_no_leilao)                 # toda venda de simulado teve comprador, e o inverso
        self.assertEqual(c.mundo.leilao["imposto"], c.imposto_do_leilao_simulado)
        self.assertGreater(c.imposto_do_leilao_simulado, 0)

    def test_so_os_leiloeiros_usam_a_casa_e_pelas_regras_dela(self):
        c = _ciclo(6, 100)
        for l in c.mundo.leilao["lotes"]:
            self.assertTrue(l["vendedor"].startswith(leilao.SIMULADO))
            self.assertIn(l["vendedor"][len(leilao.SIMULADO):], c.leiloeiros)
            self.assertEqual(l["minimo"], leilao.valor_de_referencia(l["obra"]))      # quem vende não escolhe preço
            self.assertEqual(l["compre_ja"], leilao.preco_fixo(l["obra"]))
            self.assertEqual(l["fim"] - l["inicio"], 14)

    def test_sem_a_casa_do_leilao_o_estado_continua_consistente_ao_reler(self):
        c = _ciclo(10, 100)
        estado = leilao.conferir(c.mundo.leilao)
        self.assertEqual(len(estado["lotes"]), len(c.mundo.leilao["lotes"]))           # nenhum lote deles é "torto"
        self.assertEqual(estado["caixa"], {})


class TestSimuladoEGenteDeVerdade(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=100, relogio=_Relogio(), n_jogadores=40, leiloeiros=10)
        self.t = self.s.novo_visitante("ferreiro")["token"]
        self.v = self.s.visitantes[self.t]

    def test_jogador_compra_lote_de_simulado_e_a_oficina_dele_recebe(self):
        lotes = [l for l in self.s._leilao()["lotes"] if l["vendedor"].startswith(leilao.SIMULADO) and l["compre_ja"]]
        if not lotes:
            self.skipTest("nenhum lote de simulado nesta semente")
        l = lotes[0]
        self.v.moedas = l["compre_ja"] + 10
        ofi = self.s.ciclo.registro.oficinas[l["sim"]["oficina"]]
        antes = sum(self.s.ciclo.registro.saldo(j) for j in l["sim"]["creditos"]) + ofi.cofre
        self.s.leilao_comprar(self.t, l["id"])
        depois = sum(self.s.ciclo.registro.saldo(j) for j in l["sim"]["creditos"]) + ofi.cofre
        self.assertGreater(depois, antes)                                          # o líquido foi para a oficina e a quem forjou
        self.assertTrue(any(o["receita"] == l["obra"]["receita"] for o in self.v.obras))
        self.assertNotIn(l["vendedor"], self.s._leilao()["caixa"])                 # o simulado não tem caixa

    def test_simulado_compra_peca_de_jogador_e_as_moedas_esperam_na_caixa_dele(self):
        pid = self.v.pid
        obra = obras.completar({"id": 1, "receita": "espada_curta", "titulo": "Espada curta", "nota": 90.0, "trincou": False, "autor": pid, "nascenca": 5,
                                "entregue": True, "qualidade": "Rara", "material": "ferro_refinado", "raridade": "rara"}, "rara")
        l = leilao.anunciar(self.s._leilao(), pid, obra, self.s.ciclo.dia, 14, True)
        self.s._leilao()["lotes"] = [x for x in self.s._leilao()["lotes"] if x["id"] == l["id"]]      # só a dele na vitrine
        comprador = next(j for j in self.s.ciclo.jogadores if j.id in self.s.ciclo.leiloeiros)
        self.s.ciclo.registro.carteiras[comprador.id] = 100000
        p = self.s.ciclo.personagens[comprador.id]
        p.arma = None
        self.s.ciclo._comprar_no_leilao(comprador, p, self.s.ciclo.dia)
        self.assertEqual(self.s._leilao()["lotes"], [])                           # comprou
        caixa = self.s._leilao()["caixa"][pid]
        self.assertGreater(caixa["moedas"], 0)
        antes = self.v.moedas
        self.s.perfil(self.t)                                                     # a pessoa aparece: a caixa chega
        self.assertEqual(self.v.moedas, antes + caixa["moedas"])
        self.assertNotIn(pid, self.s._leilao()["caixa"])
        self.assertEqual(self.s._leilao()["imposto"] > 0, True)


class TestRevisao(unittest.TestCase):
    def test_lote_de_simulado_vencido_leva_o_sim_para_a_sucata_e_o_torto_nao_vai_para_caixa(self):
        c = _ciclo(10, 60)
        dono = c.leiloeiros[0]
        obra = obras.completar({"id": 1, "receita": "faca", "titulo": "Faca", "nota": 50.0, "trincou": False, "autor": dono, "nascenca": 1, "entregue": False,
                                "qualidade": "Boa", "material": "ferro_bruto", "raridade": "normal"}, "normal")
        estado = leilao.novo()
        l = leilao.anunciar(estado, leilao.SIMULADO + dono, obra, 0, 2, True)
        l["sim"] = {"oficina": 0, "creditos": {dono: 1.0}, "autores": [dono]}
        r = leilao.liquidar(estado, 5)
        self.assertEqual(r[0]["sim"]["oficina"], 0)
        torto = {**l, "id": 7, "lance": "x"}
        base = leilao.conferir({"prox": 8, "lotes": [torto], "caixa": {}, "imposto": 0})
        self.assertEqual(base["caixa"], {})                                       # simulado não tem caixa

    def test_vitrine_cheia_nao_gasta_ferro(self):
        c = _ciclo(10, 30)
        ofic = next(o for o in c.registro.oficinas.values() if any(m in c.leiloeiros for m in o.membros))
        dono = next(m for m in ofic.membros if m in c.leiloeiros)
        estado = c._estado_do_leilao()
        molde = obras.completar({"id": 1, "receita": "faca", "titulo": "Faca", "nota": 50.0, "trincou": False, "autor": dono, "nascenca": 1, "entregue": False,
                                 "qualidade": "Boa", "material": "ferro_bruto", "raridade": "normal"}, "normal")
        for k, quem in enumerate(m for m in ofic.membros if m in c.leiloeiros):
            for i in range(leilao.ABERTOS_POR_PESSOA - leilao._abertos_de(estado, leilao.SIMULADO + quem)):
                leilao.anunciar(estado, leilao.SIMULADO + quem, {**molde, "id": 100 + 10 * k + i}, c.dia, 14, True)
        ferro = ofic.estoque_ferro
        equipe_j = [j for j in c.jogadores if j.id in ofic.membros]
        for _ in range(40):
            c._produzir_para_o_mercado(c.dia, ofic, equipe_j, {}, "normal", "ferro_bruto", None)
        self.assertEqual(ofic.estoque_ferro, ferro)
