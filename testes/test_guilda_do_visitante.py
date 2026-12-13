"""A Guilda para o jogador real: contratos, pedidos do mundo (caçada e encomenda), entrega e venda de saque."""

import unittest

from cardinal.servico import CONTRATOS, ErroDoServico, Servico


class _Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


class TestGuilda(unittest.TestCase):
    def setUp(self):
        self.rel = _Relogio()
        self.s = Servico(semente=3, dias=40, relogio=self.rel, n_jogadores=20)
        self.tk = self.s.novo_visitante("guerreiro")["token"]
        self.v = self.s.visitantes[self.tk]

    def test_contratos_sempre_no_quadro(self):
        q = self.s.quadro_da_guilda(self.tk)
        self.assertEqual([c["id"] for c in q["contratos"]], [c["id"] for c in CONTRATOS])
        self.assertEqual(q["moedas"], 0)

    def test_contrato_de_caca_conta_abates_e_paga(self):
        self.s.aceitar_pedido(self.tk, "contrato:coelho_chifrudo")
        with self.assertRaises(ErroDoServico):
            self.s.entregar_pedido(self.tk, "contrato:coelho_chifrudo")
        for _ in range(6):
            prog = self.s._progresso_de_caca(self.v, "campo_aberto", "coelho_chifrudo")
        self.assertEqual(prog[0]["feitos"], 6)
        self.assertEqual(self.s._progresso_de_caca(self.v, "campo_aberto", "lobo_cinzento"), [])
        q = self.s.entregar_pedido(self.tk, "contrato:coelho_chifrudo")
        self.assertEqual(q["moedas"], 12)
        self.assertEqual(q["meus"], [])

    def test_encomenda_do_mundo_reserva_e_cumpre_com_obra(self):
        p = next((p for p in self.s.ciclo.guilda.abertos() if p.exigencia is not None), None)
        if p is None:
            self.skipTest("sem encomenda aberta nesta semente")
        pid = f"pedido:{p.id}"
        self.s.aceitar_pedido(self.tk, pid)
        self.assertEqual(p.estado, "com_visitante")
        self.assertNotIn(p, self.s.ciclo.guilda.abertos())             # os simulados não o veem mais
        with self.assertRaises(ErroDoServico):
            self.s.entregar_pedido(self.tk, pid)                         # sem obra
        receita, minimo = p.exigencia["receita"], p.exigencia["qualidade_minima"]
        self.v.obras.append({"id": 1, "entregue": False, "receita": receita, "titulo": "Obra", "material": "aco",
                             "nota": minimo - 1, "qualidade": "Comum", "trincou": False})
        with self.assertRaises(ErroDoServico):
            self.s.entregar_pedido(self.tk, pid)                         # nota baixa
        self.v.obras.append({"id": 2, "entregue": False, "receita": receita, "titulo": "Obra boa", "material": "aco",
                             "nota": minimo + 10, "qualidade": "Boa", "trincou": False})
        q = self.s.entregar_pedido(self.tk, pid)
        self.assertEqual(p.estado, "cumprido")
        self.assertEqual(q["moedas"], p.recompensa)
        self.assertTrue(self.v.obras[1]["entregue"])
        self.assertFalse(self.v.obras[0]["entregue"])

    def test_abandonar_devolve_ao_quadro(self):
        p = next((p for p in self.s.ciclo.guilda.abertos() if p.exigencia is not None or p.coleta is not None), None)
        if p is None:
            self.skipTest("sem pedido cumprível aberto")
        info = self.s._info_pedido(p, self.v)
        if not info["disponivel"]:
            self.skipTest("pedido indisponível no cliente")
        self.s.aceitar_pedido(self.tk, f"pedido:{p.id}")
        self.s.abandonar_pedido(self.tk, f"pedido:{p.id}")
        self.assertEqual(p.estado, "aberto")

    def test_vender_saque(self):
        self.v.inventario += [("pele_de_lobo", "normal"), ("pele_de_lobo", "incomum")]
        q = self.s.vender_saque(self.tk)
        self.assertGreater(q["moedas"], 0)
        self.assertEqual(q["venda"]["itens"], 2)
        self.assertEqual(self.v.inventario, [])
        with self.assertRaises(ErroDoServico):
            self.s.vender_saque(self.tk)

    def test_limites(self):
        with self.assertRaises(ErroDoServico):
            self.s.aceitar_pedido(self.tk, "pedido:999999")
        self.s.aceitar_pedido(self.tk, "contrato:lobo_cinzento")
        with self.assertRaises(ErroDoServico):
            self.s.aceitar_pedido(self.tk, "contrato:lobo_cinzento")


if __name__ == "__main__":
    unittest.main()
