"""As encomendas entre jogadores: faixa de ouro, depósito, pedido direcionado, entrega e devolução."""
import unittest

from cardinal import encomenda, minerio, obras
from cardinal.servico import ErroDoServico, Servico
from testes.test_forja_ao_vivo import _ferreiro, _Relogio

PR = 5


def _pub(e, de="a", receita="espada_curta", reag=4, ouro=None, para=None, dia=0, nota=60, rar="normal", reabrir=False):
    if ouro is None:
        ouro = encomenda.faixa_de_ouro(receita, nota, rar, reag, PR)[0]
    return encomenda.publicar(e, de, receita, nota, rar, reag, ouro, dia, PR, para, reabrir)


def _obra(**kw):
    o = {"durabilidade": 1.0, "id": 1, "receita": "espada_curta", "nota": 70.0, "raridade": "normal", "autor": "b", "trincou": False, "entregue": False}
    return {**o, **kw}


class TestEncomendaPura(unittest.TestCase):
    def test_a_faixa_cai_com_os_reagentes_dados_e_sobe_com_a_qualidade(self):
        todos = encomenda.faixa_de_ouro("espada_curta", 60, "normal", 4, PR)
        nenhum = encomenda.faixa_de_ouro("espada_curta", 60, "normal", 0, PR)
        meio = encomenda.faixa_de_ouro("espada_curta", 60, "normal", 2, PR)
        self.assertLess(todos[0], meio[0])
        self.assertLess(meio[0], nenhum[0])
        self.assertEqual(todos[1], nenhum[1])                                   # o teto não depende dos reagentes
        self.assertGreater(encomenda.faixa_de_ouro("espada_curta", 90, "normal", 4, PR)[0], todos[0])
        self.assertGreater(encomenda.faixa_de_ouro("espada_curta", 60, "rara", 4, PR)[0], todos[0])
        self.assertGreater(encomenda.faixa_de_ouro("espada_curta", 60, "rara", 0, PR)[0], nenhum[0])

    def test_entradas_tortas_sao_recusadas(self):
        for args in (("inexistente", 60, "normal", 0), ("faca", -1, "normal", 0), ("faca", float("nan"), "normal", 0), ("faca", True, "normal", 0),
                     ("faca", 60, "mitica", 0), ("faca", 60, "normal", 3), ("faca", 60, "normal", -1), ("faca", 60, "normal", True)):
            with self.assertRaises(encomenda.ErroDaEncomenda):
                encomenda.faixa_de_ouro(*args, PR)

    def test_ouro_fora_da_faixa_e_recusado(self):
        e = encomenda.novo()
        lo, hi = encomenda.faixa_de_ouro("espada_curta", 60, "normal", 4, PR)
        for ouro in (lo - 1, hi + 1, 5.0, True, None, "9"):
            with self.assertRaises(encomenda.ErroDaEncomenda):
                encomenda.publicar(e, "a", "espada_curta", 60, "normal", 4, ouro, 0, PR)
        self.assertEqual(e["lista"], [])
        _pub(e, ouro=hi)

    def test_limites_por_pessoa(self):
        e = encomenda.novo()
        for _ in range(encomenda.ABERTAS_POR_PESSOA):
            _pub(e)
        with self.assertRaises(encomenda.ErroDaEncomenda):
            _pub(e)

    def test_o_direcionado_so_o_escolhido_aceita_e_ninguem_aceita_a_propria(self):
        e = encomenda.novo()
        x = _pub(e, para="b")
        for quem in ("a", "c"):
            with self.assertRaises(encomenda.ErroDaEncomenda):
                encomenda.aceitar(e, x["id"], quem, 0, "rara")
        encomenda.aceitar(e, x["id"], "b", 1, "rara")
        self.assertEqual((x["estado"], x["ate"]), ("aceita", 1 + encomenda.DIAS_PARA_ENTREGAR))
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.aceitar(e, x["id"], "b", 1, "rara")                       # já aceita
        with self.assertRaises(encomenda.ErroDaEncomenda):
            _ = encomenda.publicar(e, "a", "faca", 60, "normal", 0, 10 ** 6, 0, PR, "a")

    def test_o_dirigido_vence_em_dois_dias_e_o_ouro_volta_ou_vai_ao_quadro(self):
        e = encomenda.novo()
        f = _pub(e, para="b")
        g = _pub(e, para="b", reabrir=True)
        self.assertEqual(encomenda.liquidar(e, 1), [])
        feitas = encomenda.liquidar(e, 2)
        self.assertEqual([x["id"] for x in feitas], [f["id"]])                  # sem reabrir: desfeita, ouro volta
        self.assertIsNone(g["para"])                                            # com reabrir: vai ao quadro aberto
        self.assertEqual(g["ate"], 2 + encomenda.DIAS_ABERTA)
        encomenda.aceitar(e, g["id"], "c", 3, "rara")

    def test_raridade_alem_da_mao_do_ferreiro_nao_se_aceita(self):
        e = encomenda.novo()
        x = _pub(e, rar="rara")
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.aceitar(e, x["id"], "b", 0, "normal")
        encomenda.aceitar(e, x["id"], "b", 0, "rara")

    def test_recusar_e_cancelar(self):
        e = encomenda.novo()
        x = _pub(e, para="b")
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.recusar(e, x["id"], "c", 0)
        encomenda.recusar(e, x["id"], "b", 0)
        self.assertEqual(e["lista"], [])
        y = _pub(e)
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.cancelar(e, y["id"], "b")
        encomenda.aceitar(e, y["id"], "b", 0, "rara")
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.cancelar(e, y["id"], "a")                                 # já há quem faça
        z = _pub(e)
        self.assertEqual(encomenda.cancelar(e, z["id"], "a")["id"], z["id"])

    def test_entrega_confere_a_peca_e_cobra_imposto(self):
        e = encomenda.novo()
        x = _pub(e, nota=60)
        encomenda.aceitar(e, x["id"], "b", 0, "rara")
        for ruim in (_obra(durabilidade=0.3), _obra(receita="faca"), _obra(nota=10.0), _obra(autor="c"), _obra(trincou=True), _obra(entregue=True), _obra(em_serie=True),
                     _obra(encanto="x"), _obra(palavras=["a"]), _obra(nota=None)):
            with self.assertRaises(encomenda.ErroDaEncomenda):
                encomenda.entregar(e, x["id"], "b", ruim, 1)
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.entregar(e, x["id"], "c", _obra(autor="c"), 1)            # não é dele
        with self.assertRaises(encomenda.ErroDaEncomenda):
            encomenda.entregar(e, x["id"], "b", _obra(), 99)                    # prazo
        r = encomenda.entregar(e, x["id"], "b", _obra(), 1)
        self.assertEqual(r["liquido"] + r["imposto"], x["ouro"])
        self.assertGreaterEqual(r["imposto"], 1)
        self.assertEqual((e["lista"], e["imposto"]), ([], r["imposto"]))

    def test_conferir_devolve_o_que_esta_torto_e_guarda_o_sao(self):
        e = encomenda.novo()
        _pub(e)
        e["lista"].append({"id": 9, "de": "z", "ouro": 50, "reagentes": 2, "receita": "lixo"})
        e["lista"].append("torto")
        e["caixa"]["q"] = {"moedas": 3, "itens": [["ferro_bruto", "normal"], 5], "obras": [{"id": 1}, 7]}
        c = encomenda.conferir(e)
        self.assertEqual([x["id"] for x in c["lista"]], [1])
        self.assertEqual(c["caixa"]["z"]["moedas"], 50)                         # o torto devolve a quem pôs
        self.assertEqual(len(c["caixa"]["z"]["itens"]), 2)
        self.assertEqual((c["caixa"]["q"]["itens"], c["caixa"]["q"]["obras"]), ([["ferro_bruto", "normal"]], [{"id": 1}]))
        for lixo in (None, [], "x", {"lista": 4, "caixa": 4, "prox": -3}):
            self.assertEqual(encomenda.conferir(lixo)["lista"], [])


class TestEncomendaNoServico(unittest.TestCase):
    def setUp(self):
        self.relogio = _Relogio()
        self.s = Servico(semente=3, dias=3, relogio=self.relogio, n_jogadores=12)
        self.ta, self.tb = (self.s.novo_visitante("ferreiro")["token"] for _ in range(2))
        self.va, self.vb = self.s.visitantes[self.ta], self.s.visitantes[self.tb]
        self.vb.apelido = "Bruno"

    def _pedir(self, reag=4, **kw):
        self.va.moedas = 10_000
        self.va.inventario = [(minerio.MATERIAL, "normal")] * reag
        lo, _ = encomenda.faixa_de_ouro("faca", 10, "normal", min(reag, 2), self.s._preco_do_reagente())
        return self.s.encomenda_publicar(self.ta, "faca", 10, "normal", min(reag, 2), kw.pop("ouro", lo), **kw)

    def test_publicar_poe_ouro_e_reagentes_em_deposito_e_cancelar_devolve(self):
        r = self._pedir(reag=3)
        e = self.s.ciclo.mundo.encomendas["lista"][0]
        self.assertEqual(self.va.moedas, 10_000 - e["ouro"])
        self.assertEqual(len(self.va.inventario), 1)                            # 3 - 2 dados
        self.s.encomenda_cancelar(self.ta, r["encomenda"])
        self.assertEqual((self.va.moedas, len(self.va.inventario)), (10_000, 3))

    def test_sem_ouro_ou_sem_ferro_nada_se_perde(self):
        self.va.moedas, self.va.inventario = 5, []
        with self.assertRaises(ErroDoServico):
            self.s.encomenda_publicar(self.ta, "faca", 10, "normal", 0, 400)
        self.va.moedas = 10_000
        with self.assertRaises(ErroDoServico):
            self.s.encomenda_publicar(self.ta, "faca", 10, "normal", 2, 400)
        for ruim in ("2", 2.0, True, -1):
            with self.assertRaises(ErroDoServico):
                self.s.encomenda_publicar(self.ta, "faca", 10, "normal", ruim, 400)
        self.assertEqual((self.va.moedas, self.s.ciclo.mundo.encomendas["lista"]), (10_000, []))

    def test_do_pedido_a_entrega(self):
        self._pedir(reag=2, para="Bruno")
        e = self.s.ciclo.mundo.encomendas["lista"][0]
        ver = self.s.encomenda_ver(self.tb)["encomendas"][0]
        self.assertEqual((ver["dirigida_a_mim"], ver["de"]), (True, self.va.apelido))
        with self.assertRaises(ErroDoServico):
            self.s.encomenda_aceitar(self.tb, e["id"])                          # quem nunca forjou não aceita
        _ferreiro(self.s, self.relogio, self.tb, receita="faca", material="aco")
        self.s.encomenda_aceitar(self.tb, e["id"])
        _ferreiro(self.s, self.relogio, self.tb, receita="faca", material="aco")
        o = self.vb.obras[-1]
        antes = self.vb.moedas
        n_a = len(self.va.obras)
        r = self.s.encomenda_entregar(self.tb, e["id"], o["id"])
        self.assertEqual(self.vb.moedas - antes, r["moedas"])
        self.assertTrue(o["entregue"])
        self.assertEqual(len(self.va.obras), n_a + 1)
        self.assertFalse(self.va.obras[-1]["entregue"])
        self.assertEqual(sum(1 for i in self.vb.inventario if i[0] == minerio.MATERIAL), 2)       # os reagentes foram ao ferreiro
        self.assertEqual(self.s.ciclo.mundo.encomendas["lista"], [])

    def test_quem_esta_fora_recebe_o_ouro_de_volta_na_caixa(self):
        self._pedir(reag=2, para="Bruno")
        ouro = self.s.ciclo.mundo.encomendas["lista"][0]["ouro"]
        pid = self.va.pid
        self.s.pids.pop(pid, None)                                              # quem pediu saiu do mundo
        self.s.ciclo.dia += 3
        self.s.avancar_dia()
        self.assertEqual(self.s.ciclo.mundo.encomendas["caixa"][pid]["moedas"], ouro)
        self.s.pids[pid] = self.ta
        antes = self.va.moedas
        self.s._visitante(self.ta)
        self.assertEqual(self.va.moedas - antes, ouro)
        self.assertEqual(sum(1 for i in self.va.inventario if i[0] == minerio.MATERIAL), 2)

    def test_bolsa_cheia_de_quem_recebe_os_reagentes_vira_moedas(self):
        self._pedir(reag=2)
        e = self.s.ciclo.mundo.encomendas["lista"][0]
        _ferreiro(self.s, self.relogio, self.tb, receita="faca", material="aco")
        self.s.encomenda_aceitar(self.tb, e["id"])
        _ferreiro(self.s, self.relogio, self.tb, receita="faca", material="aco")
        from cardinal.constituicao import CONSTITUICAO
        self.vb.inventario = [("x", "normal")] * CONSTITUICAO.bolsa_max
        antes = self.vb.moedas
        r = self.s.encomenda_entregar(self.tb, e["id"], self.vb.obras[-1]["id"])
        self.assertEqual(len(self.vb.inventario), CONSTITUICAO.bolsa_max)
        self.assertEqual(self.vb.moedas - antes, r["moedas"] + 2 * self.s._preco_do_reagente())


if __name__ == "__main__":
    unittest.main()


class TestLimpeza(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)

    def test_entregues_antigas_saem_mas_o_numero_nunca_repete_e_o_leilao_vivo_fica(self):
        from cardinal import servico as sv
        t = self.s.novo_visitante("ferreiro")["token"]
        v = self.s.visitantes[t]
        base = {"receita": "faca", "titulo": "f", "nota": 50.0, "trincou": False, "raridade": "normal", "durabilidade": 1.0, "autor": v.pid, "nascenca": 1}
        v.obras[:] = [{**base, "id": i, "entregue": True} for i in range(1, 31)]
        v.obras.append({**base, "id": 31, "entregue": True, "no_leilao": 5})        # em leilão vivo: fica
        v.obras.append({**base, "id": 32, "entregue": False})
        v.obras.append({**base, "id": 33, "entregue": True})                         # a de maior número: fica
        sv._podar_entregues(v)
        ids = [o["id"] for o in v.obras]
        self.assertIn(31, ids)
        self.assertIn(32, ids)
        self.assertIn(33, ids)
        self.assertEqual(sum(1 for o in v.obras if o["entregue"] and o.get("no_leilao") is None), sv.ENTREGUES_GUARDADAS)
        self.assertEqual(sv._id_da_obra(v), 34)

    def test_o_leilao_pagina(self):
        from cardinal import leilao
        t = self.s.novo_visitante("ferreiro")["token"]
        for i in range(45):
            leilao.guilda_poe(self.s._leilao(), obras.completar({"id": 1, "receita": "faca", "titulo": "Faca", "nota": 50.0, "trincou": False, "autor": "x",
                                                                 "nascenca": i, "entregue": False, "qualidade": "Rara", "material": "aco"}, "rara"), 50, 0)
        r0, r1, r9 = (self.s.leilao_ver(t, p) for p in (0, 1, 9))
        self.assertEqual((len(r0["lotes"]), len(r1["lotes"]), r0["paginas"], r0["total"]), (40, 5, 2, 45))
        self.assertEqual(r9["pagina"], 0)                                           # página que não existe volta à primeira


class TestRecusaDevolve(unittest.TestCase):
    def test_o_ferreiro_recusa_e_o_deposito_volta_inteiro(self):
        relogio = _Relogio()
        s = Servico(semente=3, dias=3, relogio=relogio, n_jogadores=12)
        ta, tb = (s.novo_visitante("ferreiro")["token"] for _ in range(2))
        va, vb = s.visitantes[ta], s.visitantes[tb]
        vb.apelido = "Bruno"
        va.moedas, va.inventario = 10_000, [(minerio.MATERIAL, "normal")] * 2
        lo = encomenda.faixa_de_ouro("faca", 10, "normal", 2, s._preco_do_reagente())[0]
        r = s.encomenda_publicar(ta, "faca", 10, "normal", 2, lo, "Bruno")
        self.assertEqual((va.moedas, va.inventario), (10_000 - lo, []))
        s.encomenda_recusar(tb, r["encomenda"])
        self.assertEqual((va.moedas, len(va.inventario)), (10_000, 2))
        va.inventario = [(minerio.MATERIAL, "rara")] * 2
        with self.assertRaises(ErroDoServico):
            s.encomenda_publicar(ta, "faca", 10, "normal", 2, lo)               # ferro raro não vai em depósito


class TestAvisoDaCaixa(unittest.TestCase):
    def test_o_que_a_caixa_trouxe_chega_a_tela_uma_vez_so(self):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        v = s.visitantes[t]
        s._avisar_da_caixa(v, 340, 2)
        s._avisar_da_caixa(v, 0, 1)
        self.assertEqual(v.chegou, ["2 peças e 340 moedas esperavam por você.", "1 peça esperava por você."])
        self.assertEqual(s.perfil(t).get("chegou"), None)                        # as outras respostas não levam nem gastam o aviso
        self.assertEqual(s.perfil_da_tela(t)["chegou"], "2 peças e 340 moedas esperavam por você. 1 peça esperava por você.")
        self.assertEqual(s.perfil_da_tela(t)["chegou"], "")
        s._avisar_da_caixa(v, 5, 0, 2)
        self.assertEqual(v.chegou, ["2 de ferro e 5 moedas esperavam por você."])
        s._avisar_da_caixa(v, 0, 0, 0)
        self.assertEqual(len(v.chegou), 1)

    def test_a_lamina_diz_se_e_de_lote_e_se_e_minha(self):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        for a in s.perfil(t)["armas"]:
            self.assertEqual({"em_serie", "minha", "com_historia"} - set(a), set())


class TestFundicaoVer(unittest.TestCase):
    def test_a_tela_recebe_as_receitas_da_fornalha(self):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        r = s.fundicao_ver(t)
        self.assertEqual({x["produto"] for x in r["fundicao"]}, {"ferro_refinado", "aco"})
        self.assertGreaterEqual(r["mais"], 1)


class TestFiltroEFerreiros(unittest.TestCase):
    def test_leilao_filtra_e_encomenda_lista_ferreiros(self):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        r = s.leilao_ver(t, 0, "espada_curta", "lendaria")
        self.assertEqual(r["lotes"], [])
        self.assertIn("faca", r["receitas"])
        self.assertEqual(r["raridades"][0], "normal")
        self.assertIsInstance(s.encomenda_ver(t)["ferreiros"], list)
        self.assertEqual(s.leilao_ver(t, 0, 5, [])["pagina"], 0)                  # filtro torto é ignorado, não derruba
