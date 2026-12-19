"""A casa de leilões: preço de referência, lance, compre já, liquidação, caixa de quem está fora e a Guilda revendendo o lote."""
import copy
import unittest

from cardinal import leilao, minerio
from cardinal.servico import ErroDoServico, Servico
from testes.test_forja_ao_vivo import _ferreiro, _Relogio


def _obra(**kw):
    o = {"id": 1, "receita": "faca", "titulo": "Faca", "nota": 80.0, "qualidade": "Rara", "trincou": False, "raridade": "normal",
         "durabilidade": 1.0, "autor": "a", "nascenca": 7, "entregue": False}
    return {**o, **kw}


class TestLeilaoPuro(unittest.TestCase):
    def test_o_valor_sobe_com_nota_e_raridade_e_cai_com_o_desgaste(self):
        base = leilao.valor_de_referencia(_obra())
        self.assertGreater(leilao.valor_de_referencia(_obra(nota=95.0)), base)
        self.assertGreater(leilao.valor_de_referencia(_obra(raridade="rara")), base)
        self.assertLess(leilao.valor_de_referencia(_obra(durabilidade=0.2)), base)
        for nota, dur in ((float("nan"), 1.0), (900.0, 5.0), (-4.0, float("inf"))):
            self.assertGreaterEqual(leilao.valor_de_referencia(_obra(nota=nota, durabilidade=dur)), 1)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.valor_de_referencia(_obra(receita="inexistente"))

    def test_o_preco_fixo_e_o_valor_mais_um_agio_que_cresce_com_a_raridade(self):
        v = leilao.valor_de_referencia(_obra())
        self.assertGreater(leilao.preco_fixo(_obra()), v)
        self.assertLessEqual(leilao.preco_fixo(_obra()), v * 1.2)
        ags = [leilao.agio(r) for r in ("normal", "incomum", "rara", "epica", "lendaria")]
        self.assertEqual(ags, sorted(ags))
        self.assertTrue(all(0 < a <= 0.4 for a in ags))
        self.assertGreater(leilao.preco_fixo(_obra(nota=0.0, receita="ferradura")), leilao.valor_de_referencia(_obra(nota=0.0, receita="ferradura")))

    def test_quem_vende_nao_escolhe_o_preco_e_so_ha_tres_duracoes(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 10, 6, True)
        self.assertEqual((l["minimo"], l["compre_ja"], l["fim"]), (leilao.valor_de_referencia(_obra()), leilao.preco_fixo(_obra()), 16))
        for ruim in (0, 5, True, "6", None, 6.0):
            with self.assertRaises(leilao.ErroDoLeilao):
                leilao.anunciar(e, "a", _obra(), 10, ruim, False)
        self.assertIsNone(leilao.anunciar(e, "a", _obra(), 10, 2, False)["compre_ja"])
        self.assertIsNone(leilao.anunciar(e, "a", _obra(), 10, 2, "sim")["compre_ja"])       # só um verdadeiro de verdade liga o compre já

    def test_peca_trincada_nao_vai_a_leilao_e_ha_limite_de_lotes_por_pessoa(self):
        e = leilao.novo()
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.anunciar(e, "a", _obra(trincou=True), 0, 2, False)
        for _ in range(leilao.ABERTOS_POR_PESSOA):
            leilao.anunciar(e, "a", _obra(), 0, 2, False)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.anunciar(e, "a", _obra(), 0, 2, False)

    def test_lances_sobem_cobrem_e_nunca_passam_do_preco_fixo(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, True)
        minimo = l["minimo"]
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, l["id"], "b", minimo - 1, 10 ** 6, 0)
        m = leilao.dar_lance(e, l["id"], "b", minimo, 10 ** 6, 0)
        self.assertEqual((m["tirar"], m["devolver"]), (minimo, None))
        with self.assertRaises(leilao.ErroDoLeilao):                      # cobrir exige subir
            leilao.dar_lance(e, l["id"], "c", minimo, 10 ** 6, 0)
        with self.assertRaises(leilao.ErroDoLeilao):                      # quem lidera não cobre a si mesmo
            leilao.dar_lance(e, l["id"], "b", minimo * 2, 10 ** 6, 0)
        m = leilao.dar_lance(e, l["id"], "c", leilao.proximo_lance_minimo(l), 10 ** 6, 0)
        self.assertEqual(m["devolver"], ("b", minimo))
        with self.assertRaises(leilao.ErroDoLeilao):                      # 600 milhões não existe: no preço fixo, compra-se
            leilao.dar_lance(e, l["id"], "d", 600_000_000, 10 ** 9, 0)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, l["id"], "a", 10 ** 6, 10 ** 6, 0)       # nem o vendedor
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, l["id"], "d", leilao.proximo_lance_minimo(l), 1, 0)     # sem moedas
        for ruim in (1.5, True, "20", None):
            with self.assertRaises(leilao.ErroDoLeilao):
                leilao.dar_lance(e, l["id"], "d", ruim, 10 ** 6, 0)

    def test_o_teto_vale_mesmo_sem_compre_ja(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, False)
        self.assertIsNone(l["compre_ja"])
        for absurdo in (600_000_000, l["teto"], 10 ** 9):
            with self.assertRaises(leilao.ErroDoLeilao):
                leilao.dar_lance(e, l["id"], "b", absurdo, 10 ** 10, 0)
        self.assertEqual(leilao.dar_lance(e, l["id"], "b", l["teto"] - 1, 10 ** 10, 0)["tirar"], l["teto"] - 1)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.comprar_ja(e, l["id"], "c", 10 ** 10, 0)               # sem compre já, só o lance

    def test_imposto_nunca_e_zero_para_quem_vende(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(receita="ferradura", nota=0.0), 0, 2, True)
        self.assertGreaterEqual(leilao.comprar_ja(e, l["id"], "b", 10 ** 6, 0)["venda"]["imposto"], 1)

    def test_lote_torto_manda_a_peca_e_o_lance_de_volta_em_vez_de_sumir(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, True)
        leilao.dar_lance(e, l["id"], "b", l["minimo"], 10 ** 6, 0)
        torto = copy.deepcopy(e)
        torto["lotes"][0]["teto"] = "x"
        r = leilao.conferir(torto)
        self.assertEqual(r["lotes"], [])
        self.assertEqual(r["caixa"]["a"]["obras"][0]["_volta"], l["id"])
        self.assertEqual(r["caixa"]["b"]["moedas"], l["minimo"])

    def test_compre_ja_fecha_devolve_o_coberto_e_cobra_imposto_do_vendedor(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, True)
        leilao.dar_lance(e, l["id"], "b", l["minimo"], 10 ** 6, 0)
        m = leilao.comprar_ja(e, l["id"], "c", 10 ** 6, 0)
        self.assertEqual((m["tirar"], m["devolver"]), (l["compre_ja"], ("b", l["minimo"])))
        v = m["venda"]
        self.assertEqual((v["vendedor"], v["comprador"], v["preco"]), ("a", "c", l["compre_ja"]))
        self.assertEqual(v["preco"] - v["imposto"], v["liquido"])
        self.assertGreater(v["imposto"], 0)
        self.assertEqual(e["imposto"], v["imposto"])
        self.assertEqual(e["lotes"], [])
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.comprar_ja(e, l["id"], "c", 10 ** 6, 0)                # já foi

    def test_quem_lidera_e_compra_ja_usa_o_proprio_lance_como_parte_do_preco(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, True)
        leilao.dar_lance(e, l["id"], "b", l["minimo"], 10 ** 6, 0)
        self.assertEqual(leilao.comprar_ja(e, l["id"], "b", l["compre_ja"] - l["minimo"], 0)["devolver"], ("b", l["minimo"]))

    def test_liquidar_vende_ao_lider_ou_devolve_a_peca(self):
        e = leilao.novo()
        com = leilao.anunciar(e, "a", _obra(id=1), 0, 2, False)
        sem = leilao.anunciar(e, "a", _obra(id=2), 0, 2, False)
        leilao.dar_lance(e, com["id"], "b", com["minimo"], 10 ** 6, 0)
        self.assertEqual(leilao.liquidar(e, 1), [])
        r = {x["lote"]: x for x in leilao.liquidar(e, 2)}
        self.assertEqual(r[com["id"]]["comprador"], "b")
        self.assertTrue(r[sem["id"]]["sem_venda"])
        self.assertEqual(e["lotes"], [])
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, com["id"], "c", 10 ** 6, 10 ** 7, 3)

    def test_leilao_acabado_nao_aceita_lance_nem_compra_mesmo_antes_de_liquidar(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 2, True)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, l["id"], "b", l["minimo"], 10 ** 6, 2)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.comprar_ja(e, l["id"], "b", 10 ** 6, 2)

    def test_cancelar_so_do_dono_e_so_sem_lance(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, False)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.cancelar(e, l["id"], "b")
        leilao.dar_lance(e, l["id"], "b", l["minimo"], 10 ** 6, 0)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.cancelar(e, l["id"], "a")
        e2 = leilao.novo()
        l2 = leilao.anunciar(e2, "a", _obra(), 0, 6, False)
        self.assertEqual(leilao.cancelar(e2, l2["id"], "a")["id"], l2["id"])

    def test_a_guilda_vende_so_no_preco_fixo_sem_imposto_e_com_estoque_limitado(self):
        e = leilao.novo()
        l = leilao.guilda_poe(e, _obra(), 18, 0)
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.dar_lance(e, l["id"], "b", 99, 10 ** 6, 0)
        m = leilao.comprar_ja(e, l["id"], "b", 18, 10 ** 6)               # sem prazo: não vence
        self.assertEqual((m["venda"]["imposto"], m["tirar"]), (0, 18))
        for _ in range(leilao.ESTOQUE_DA_GUILDA_MAX):
            leilao.guilda_poe(e, _obra(), 18, 0)
        mais_velho = min(x["id"] for x in e["lotes"])
        leilao.guilda_poe(e, _obra(), 18, 0)                              # estoque cheio: a mais velha sai, a saída do lote nunca trava
        self.assertEqual(len(e["lotes"]), leilao.ESTOQUE_DA_GUILDA_MAX)
        self.assertNotIn(mais_velho, [x["id"] for x in e["lotes"]])
        with self.assertRaises(leilao.ErroDoLeilao):
            leilao.guilda_poe(e, _obra(trincou=True), 18, 0)
        self.assertEqual(leilao.liquidar(e, 10 ** 6), [])                 # estoque da Guilda não vence

    def test_conferir_descarta_o_torto_e_guarda_o_bom(self):
        e = leilao.novo()
        l = leilao.anunciar(e, "a", _obra(), 0, 6, True)
        leilao.guardar(e, "b", 5, _obra())
        bom = leilao.conferir(copy.deepcopy(e))
        self.assertEqual((bom["lotes"], bom["caixa"]["b"]["moedas"]), (e["lotes"], 5))
        for torto in (None, 3, [], {"lotes": "x"}, {"lotes": [None, {"id": "1"}, {"id": 1}], "caixa": {"b": 4, "c": {"moedas": -1, "obras": []}}}):
            r = leilao.conferir(torto)
            self.assertEqual((r["lotes"], r["caixa"]), ([], {}))
        dois = copy.deepcopy(e)
        dois["lotes"].append(copy.deepcopy(dois["lotes"][0]))               # id repetido
        self.assertEqual(len(leilao.conferir(dois)["lotes"]), 1)
        sem_receita = copy.deepcopy(e)
        sem_receita["lotes"][0]["obra"]["receita"] = "lixo"
        self.assertEqual(leilao.conferir(sem_receita)["lotes"], [])
        self.assertEqual(leilao.conferir(e)["prox"], l["id"] + 1)


class TestLeilaoNoServico(unittest.TestCase):
    def setUp(self):
        self.relogio = _Relogio()
        self.s = Servico(semente=3, dias=3, relogio=self.relogio, n_jogadores=12)

    def _gente(self, n=2):
        out = []
        for i in range(n):
            t = self.s.novo_visitante("ferreiro")["token"]
            out.append((t, self.s.visitantes[t]))
        return out

    def _peca(self, t, receita="faca"):
        _ferreiro(self.s, self.relogio, t, receita=receita, material="aco")
        v = self.s.visitantes[t]
        return v, v.obras[-1]

    def test_do_anuncio_ao_lance_e_a_liquidacao_as_moedas_e_a_peca_andam_certo(self):
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        r = self.s.leilao_anunciar(ta, o["id"], 6)
        self.assertTrue(o["entregue"])                                # a peça sai da lista de quem vende
        lote = self.s.leilao_ver(tb)["lotes"][0]
        self.assertEqual((lote["vendedor"], lote["meu"]), ("um aventureiro", False))
        self.assertNotIn("autor", lote["obra"])                       # quem é o vendedor não aparece
        vb.moedas = 10_000
        self.s.leilao_lance(tb, r["lote"], lote["proximo_lance"])
        self.assertEqual(vb.moedas, 10_000 - lote["proximo_lance"])
        antes_a = va.moedas
        self.s.ciclo.dia += 7
        self.s.avancar_dia()
        self.assertEqual(len(self.s.leilao_ver(tb)["lotes"]), 0)
        imposto = self.s.ciclo.mundo.leilao["imposto"]
        self.assertEqual(va.moedas - antes_a, lote["proximo_lance"] - imposto)
        comprada = vb.obras[-1]
        self.assertEqual((comprada["nascenca"], comprada["entregue"]), (o["nascenca"], False))
        self.assertEqual(len({x["id"] for x in vb.obras}), len(vb.obras))

    def test_sem_lance_a_peca_volta_inteira_ao_dono(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        self.s.leilao_anunciar(ta, o["id"], 2)
        self.s.ciclo.dia += 3
        self.s.leilao_ver(ta)
        self.assertFalse(o["entregue"])
        self.assertNotIn("no_leilao", o)

    def test_cancelar_devolve_a_peca_e_cobrir_devolve_as_moedas_na_hora(self):
        (ta, va), (tb, vb), (tc, vc) = self._gente(3)
        _, o = self._peca(ta)
        l = self.s.leilao_anunciar(ta, o["id"], 6)["lote"]
        vb.moedas = vc.moedas = 10_000
        p = self.s.leilao_ver(tb)["lotes"][0]["proximo_lance"]
        self.s.leilao_lance(tb, l, p)
        self.s.leilao_lance(tc, l, self.s.leilao_ver(tc)["lotes"][0]["proximo_lance"])
        self.assertEqual(vb.moedas, 10_000)                           # coberto: recebeu tudo de volta
        with self.assertRaises(ErroDoServico):
            self.s.leilao_cancelar(ta, l)                             # há lance
        l2 = self.s.leilao_anunciar(ta, self._peca(ta)[1]["id"], 2)["lote"]
        self.s.leilao_cancelar(ta, l2)
        self.assertEqual(sum(1 for x in va.obras if x.get("no_leilao")), 1)

    def test_so_o_autor_leiloa_a_de_assinatura_e_lamina_com_historia_segue_o_dono(self):
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        vb.obras.append({**o, "id": 99, "entregue": False})           # uma peça que veio de outra mão
        with self.assertRaises(ErroDoServico):
            self.s.leilao_anunciar(tb, 99, 6)
        vb.obras[-1]["palavras"] = ["KAR"]
        self.s.leilao_anunciar(tb, 99, 6)                             # com história, o dono decide

    def test_nao_leiloa_a_lamina_da_mao_nem_obra_entregue_nem_id_bobo(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        va.empunhada = o["id"]
        with self.assertRaises(ErroDoServico):
            self.s.leilao_anunciar(ta, o["id"], 6)
        va.empunhada = 0
        for bobo in (None, True, 12345, "1", -1, 1.0):
            with self.assertRaises(ErroDoServico):
                self.s.leilao_anunciar(ta, bobo, 6)
        self.s.leilao_anunciar(ta, o["id"], 6)
        with self.assertRaises(ErroDoServico):
            self.s.leilao_anunciar(ta, o["id"], 6)                    # já está lá

    def test_compre_ja_entrega_na_hora_e_ninguem_compra_a_propria(self):
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        l = self.s.leilao_anunciar(ta, o["id"], 6, True)["lote"]
        with self.assertRaises(ErroDoServico):
            self.s.leilao_comprar(ta, l)
        vb.moedas = 10_000
        r = self.s.leilao_comprar(tb, l)
        self.assertEqual(vb.moedas, 10_000 - r["pago"])
        self.assertTrue(any(x["nascenca"] == o["nascenca"] and not x["entregue"] for x in vb.obras))
        self.assertEqual(self.s.leilao_ver(tb)["lotes"], [])

    def test_quem_esta_fora_recebe_na_caixa_ao_voltar(self):
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        l = self.s.leilao_anunciar(ta, o["id"], 6, True)["lote"]
        vb.moedas = 10_000
        self.s.leilao_comprar(tb, l)
        self.s.pids.pop(va.pid)                                       # quem vendeu saiu do mundo
        antes = va.moedas
        self.s._entregar_a(va.pid, 77)
        self.assertEqual(va.moedas, antes)
        self.assertEqual(self.s.ciclo.mundo.leilao["caixa"][va.pid]["moedas"], 77)
        self.s.pids[va.pid] = ta
        self.s._visitante(ta)
        self.assertEqual(va.moedas, antes + 77)
        self.assertNotIn(va.pid, self.s.ciclo.mundo.leilao["caixa"])

    def test_a_peca_que_volta_entregar_a_estava_fora_e_a_mesma_obra(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        l = self.s.leilao_anunciar(ta, o["id"], 2)["lote"]
        self.s.pids.pop(va.pid)
        self.s.ciclo.dia += 3
        self.s.avancar_dia()
        self.assertTrue(o["entregue"])                                # ainda na caixa
        self.s.pids[va.pid] = ta
        n = len(va.obras)
        self.s._visitante(ta)
        self.assertEqual((len(va.obras), o["entregue"]), (n, False))

    def test_a_resposta_nao_revela_quem_vende_nem_a_nascenca(self):
        import json
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        self.s.leilao_anunciar(ta, o["id"], 6)
        texto = json.dumps(self.s.leilao_ver(tb)["lotes"], ensure_ascii=False)
        for segredo in (va.pid, ta, str(o["nascenca"]), str(o.get("autor"))):
            self.assertNotIn(segredo, texto)

    def test_moedas_nao_nascem_nem_somem(self):
        (ta, va), (tb, vb), (tc, vc) = self._gente(3)
        vb.moedas = vc.moedas = 5000
        total = lambda: va.moedas + vb.moedas + vc.moedas + sum(c["moedas"] for c in self.s.ciclo.mundo.leilao["caixa"].values()) \
            + sum(l["lance"] for l in self.s.ciclo.mundo.leilao["lotes"]) + self.s.ciclo.mundo.leilao["imposto"]
        antes = total()
        _, o = self._peca(ta)
        antes = total()
        l = self.s.leilao_anunciar(ta, o["id"], 6)["lote"]
        self.s.leilao_lance(tb, l, self.s.leilao_ver(tb)["lotes"][0]["proximo_lance"])
        self.s.leilao_lance(tc, l, self.s.leilao_ver(tc)["lotes"][0]["proximo_lance"])
        self.assertEqual(total(), antes)
        self.s.pids.pop(vc.pid)                                       # quem lidera sai do mundo
        self.s.ciclo.dia += 7
        self.s.avancar_dia()
        self.assertEqual(total(), antes)

    def test_peca_de_lote_e_a_lembranca_do_cavaleiro_nao_se_leiloam(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        o["em_serie"] = True
        with self.assertRaises(ErroDoServico):
            self.s.leilao_anunciar(ta, o["id"], 6)
        o["em_serie"] = False
        o["autor"] = "cavaleiro"
        with self.assertRaises(ErroDoServico):
            self.s.leilao_anunciar(ta, o["id"], 6)

    def test_peca_em_leilao_nao_aceita_oleo(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        self.s.leilao_anunciar(ta, o["id"], 6)
        va.frascos.append({"id": 1, "produto": "oleo", "nota": 80.0, "queimou": False, "raridade": "normal", "receita": "oleo_de_lamina"})
        with self.assertRaises(ErroDoServico):
            self.s.usar_frasco(ta, 1, o["id"])

    def test_mundo_refeito_ou_foto_velha_devolve_a_peca_a_quem_a_pos(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        self.s.leilao_anunciar(ta, o["id"], 6)
        self.s.ciclo.mundo.leilao = leilao.novo()                     # a foto do mundo não tem esse lote
        self.s._restaurar_do_leilao(va, False)
        self.assertEqual((o["entregue"], "no_leilao" in o), (False, False))
        self.s.leilao_anunciar(ta, o["id"], 6)
        self.s._restaurar_do_leilao(va, True)                         # mundo refeito
        self.assertFalse(o["entregue"])

    def test_peca_vendida_nao_volta_pela_restauracao(self):
        (ta, va), (tb, vb) = self._gente()
        _, o = self._peca(ta)
        l = self.s.leilao_anunciar(ta, o["id"], 6, True)["lote"]
        vb.moedas = 10_000
        self.s.leilao_comprar(tb, l)
        self.assertTrue(o["entregue"] and o.get("vendida") and "no_leilao" not in o)
        self.s._restaurar_do_leilao(va, False)
        self.assertTrue(o["entregue"])

    def test_o_leilao_sobrevive_a_salvar_e_recarregar_o_mundo(self):
        (ta, va), = self._gente(1)
        _, o = self._peca(ta)
        self.s.leilao_anunciar(ta, o["id"], 6, True)
        refeito = leilao.conferir(copy.deepcopy(self.s.ciclo.mundo.leilao))
        self.assertEqual(refeito["lotes"], self.s.ciclo.mundo.leilao["lotes"])


class TestGuildaRevendeOLote(unittest.TestCase):
    def test_a_peca_de_lote_vendida_a_guilda_aparece_no_leilao_por_um_preco_acima_do_que_ela_pagou(self):
        relogio = _Relogio()
        s = Servico(semente=3, dias=3, relogio=relogio, n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        _ferreiro(s, relogio, t, receita="faca", material="aco")
        v = s.visitantes[t]
        v.inventario += [("ferro_bruto", "normal")] * 4
        s.iniciar_lote(t, "faca", 2)
        s.ciclo.dia += 40
        s.retirar_lote(t, 0)
        o = next(x for x in v.obras if x.get("em_serie"))
        pago = s.vender_obra_de_lote(t, o["id"])["moedas"]
        lote = next(l for l in s.leilao_ver(t)["lotes"] if l["vendedor"] == "Guilda")
        self.assertGreater(lote["compre_ja"], pago)
        self.assertIsNone(lote["proximo_lance"])
        self.assertEqual(lote["dias_restantes"], None)
        c = s.novo_visitante("ferreiro")["token"]
        s.visitantes[c].moedas = 1000
        s.leilao_comprar(c, lote["id"])
        self.assertEqual(s.visitantes[c].obras[-1]["receita"], "faca")
        self.assertEqual(s.visitantes[c].moedas, 1000 - lote["compre_ja"])


if __name__ == "__main__":
    unittest.main()
