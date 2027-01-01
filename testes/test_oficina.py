"""O que a tela da oficina aconselha tem de ser o melhor caminho na conta da forja: conselho errado custa metal de verdade."""
import unittest

from cardinal import minerio, obras, previsao
from cardinal.ferraria import RECEITAS
from cardinal.ferraria import fisica as F
from cardinal.ferraria.sessao import SessaoDeForja
from cardinal.historia import OFICINA_COR, OFICINA_VEREDITO
from cardinal.servico import Servico
from testes.test_obras import crua

NOME_DA_COR = {"palha": "palha", "púrpura": "purpura", "azul-claro": "azul_claro", "azul": "azul"}


def nota(receita, metal, meio, cor):
    s = SessaoDeForja(RECEITAS[receita], metal)
    s.espessura, s.T = list(RECEITAS[receita]["perfil_alvo"]), 880.0
    s.temperar(meio) if meio else s.normalizar()
    if s.trincou:
        return 0.0
    if cor:
        s.revenir(cor, 60.0)
    s.acabar(200.0, 0.9)
    return s.finalizar().score


class TestConselho(unittest.TestCase):
    def test_o_conselho_e_o_melhor_caminho(self):
        for r in minerio.CUSTO_DA_PECA:
            for m in minerio.METAIS:
                banho, depois = Servico._conselho(r, m)
                meio = "agua" if "na água (C)" in banho else "oleo" if "no óleo (X)" in banho else None
                cor = NOME_DA_COR[OFICINA_COR[r]] if "Segure R" in depois else None
                melhor = max(nota(r, m, a, c) for a in ("oleo", "agua", None) for c in ((None, *F.CORES_DE_REVENIMENTO) if a else (None,)))
                self.assertGreaterEqual(nota(r, m, meio, cor), melhor - 5.0, (r, m, banho, depois))


class TestComparacao(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: 0.0)
        self.t = self.s.novo_visitante("guerreiro")["token"]
        self.v = self.s.visitantes[self.t]

    def _metais(self, receita="espada_curta"):
        return next(x for x in self.s.oficina(self.t)["receitas"] if x["id"] == receita)["metais"]

    def test_compara_com_a_arma_equipada(self):
        a = self.s.oficina(self.t)["atual"]
        self.assertEqual((a["nome"], a["complemento"]), ("Espada comum", ""))
        self.assertEqual([m["compara"] for m in self._metais()], ["sim"] * 3)
        self.v.obras.append(obras.completar(crua(material="ferro_refinado", nota=60), "normal"))
        self.s.empunhar(self.t, 1)
        a = self.s.oficina(self.t)["atual"]
        self.assertEqual((a["nome"], a["dano"]), (self.v.obras[0]["nome"], previsao.na_tela(previsao.dano(self.v.combatente, self.v.combatente.fio))))
        self.assertIn("ferro refinado, nota 60", a["detalhe"])
        metais = self._metais()
        self.assertEqual([m["compara"] for m in metais], ["nao", "talvez", "sim"])
        for m in metais:
            self.assertEqual(m["veredito"], OFICINA_VEREDITO[m["compara"]])
            self.assertLess(m["dano_de"], m["dano_ate"])
        self.s.empunhar(self.t, 0)
        self.assertLess(self.s.oficina(self.t)["atual"]["dano"], a["dano"])

    def test_a_bancada_recebe_o_conselho(self):
        self.v.inventario += [("aco", "normal")] * 2
        c = self.s.iniciar_forja(self.t, "espada_curta", "aco")["conselho"]
        self.assertIn("óleo", c["banho"])
        self.assertIn("púrpura", c["depois"])


if __name__ == "__main__":
    unittest.main()
