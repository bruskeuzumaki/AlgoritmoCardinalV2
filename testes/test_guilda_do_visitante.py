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


class TestPedidoVencido(unittest.TestCase):
    """Um pedido que vence na mão de alguém não pode calar aquela necessidade do mundo."""

    def setUp(self):
        self.s = Servico(semente=3, dias=5, n_jogadores=60)
        self.tk = self.s.novo_visitante("guerreiro")["token"]
        self.v = self.s.visitantes[self.tk]
        self.c = self.s.ciclo
        while not (ps := [p for p in self.c.guilda.abertos() if p.exigencia]):
            self.s.avancar_dia()
        self.p = ps[0]
        self.pid = f"pedido:{self.p.id}"
        self.s.aceitar_pedido(self.tk, self.pid)
        self.n = self.c.mundo.necessidade(self.p.necessidade_id)

    def dias(self, n):
        for _ in range(n):
            self.s.avancar_dia()

    def outros(self):
        """Os pedidos que nasceram depois, da mesma necessidade."""
        return [q for q in self.c.guilda.pedidos if q.necessidade_id == self.n.id and q.id != self.p.id]

    def test_quem_aceita_e_some_nao_prende_o_pedido(self):
        self.dias(self.p.expira_em - self.c.dia - 1)
        self.assertEqual((self.p.estado, self.n.estado, self.outros()), ("com_visitante", "em_atendimento", []))      # até o prazo é dele
        self.dias(1)
        self.assertEqual((self.p.estado, self.p.encerrado_em, self.n.estado, self.n.reemissoes), ("venceu_com_visitante", self.p.expira_em, "aberta", 1))
        self.dias(1)
        self.assertEqual(len(self.outros()), 1)                                    # volta ao quadro no dia seguinte
        venceu = self.p.encerrado_em
        self.dias(3)
        self.assertEqual(self.s.quadro_da_guilda(self.tk)["expirados"], [self.pid])      # e ele fica sabendo quando volta
        self.assertEqual((self.v.aceitos, self.p.encerrado_em), ({}, venceu))
        self.assertEqual(self.s.quadro_da_guilda(self.tk)["expirados"], [])

    def test_a_demanda_continua_viva_por_muito_tempo(self):
        d = self.c.dia
        self.dias(300)
        self.assertGreater(sum(q.tipo == self.p.tipo and q.criado_em > d for q in self.c.guilda.pedidos), 10)

    def test_mundo_que_ja_ficou_preso_se_solta(self):
        """Como o código de antes deixava: o pedido vencido e a necessidade à espera de ninguém."""
        self.p.estado, self.p.encerrado_em = "falhou", self.c.dia
        del self.v.aceitos[self.pid]
        self.dias(1)
        self.assertEqual((len(self.outros()), self.n.reemissoes), (1, 1))

    def test_mundo_preso_por_quem_sumiu_ha_muito_tempo(self):
        self.p.expira_em = self.c.dia - 50
        self.dias(2)
        self.assertEqual((self.p.estado, len(self.outros())), ("venceu_com_visitante", 1))

    def test_entregar_depois_do_prazo_nao_paga(self):
        self.dias(self.p.expira_em - self.c.dia)
        antes = self.v.moedas
        with self.assertRaises(ErroDoServico):
            self.s.entregar_pedido(self.tk, self.pid)
        self.assertEqual((self.v.moedas, self.v.aceitos, self.p.estado), (antes, {}, "venceu_com_visitante"))

    def test_abandonar_continua_devolvendo_o_mesmo_pedido(self):
        self.s.abandonar_pedido(self.tk, self.pid)
        self.assertEqual((self.p.estado, self.n.estado), ("aberto", "em_atendimento"))
        self.dias(1)
        vivos = [q for q in self.c.guilda.pedidos if q.necessidade_id == self.n.id and q.estado in ("aberto", "com_visitante")]
        self.assertLessEqual(len(vivos), 1)
        self.assertEqual(self.outros(), [])

    def test_uma_pessoa_so_nao_muda_o_mundo(self):
        """Ela reserva toda encomenda que aparece e deixa vencer. Regra 3 do mundo: só falha coletiva vira consequência."""
        for _ in range(200):
            for q in self.s.quadro_da_guilda(self.tk)["pedidos"]:
                if q["disponivel"] and q["tipo"] == "demanda_equipamento":
                    self.s.aceitar_pedido(self.tk, q["id"])
            self.s.avancar_dia()
        dela = sum(p.estado == "venceu_com_visitante" for p in self.c.guilda.pedidos)
        self.assertGreater(dela, 10)
        self.assertEqual([e for e in self.c.cronica if e["tipo"] == "consequencia" and "arsenal" in e["texto"]], [])

    def test_quem_volta_com_um_pedido_que_outro_ja_cumpriu(self):
        """Acontece ao restaurar uma cópia do mundo: o personagem não volta com ela."""
        self.p.estado, self.p.encerrado_em = "cumprido", self.c.dia
        antes = self.v.moedas
        with self.assertRaises(ErroDoServico):
            self.s.entregar_pedido(self.tk, self.pid)
        self.assertEqual((self.v.aceitos, self.v.moedas, self.p.estado), ({}, antes, "cumprido"))


if __name__ == "__main__":
    unittest.main()
