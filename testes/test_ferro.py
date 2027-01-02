"""O ferro que se carrega: veios do mundo, drop de bicho, e o lote de armas que gasta ferro da mochila."""
import math
import random
import unittest

from cardinal import andar, bestiario, minerio, raridade, serie, vestigios
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import Jogo
from testes.test_forja_ao_vivo import _ferreiro, _Relogio


class TestVeiosPuros(unittest.TestCase):
    def test_todos_nascem_cheios_e_a_reserva_so_volta_com_os_dias(self):
        e = minerio.novo()
        rng = random.Random(1)
        for _ in range(60):
            try:
                minerio.tirar(e, "pedreira", 0, rng)
            except minerio.ErroDoVeio:
                break
        self.assertLess(minerio.reserva(e, "pedreira", 0), 1.0)
        with self.assertRaises(minerio.ErroDoVeio):
            minerio.tirar(e, "pedreira", 0, rng)                      # seco: nada sai, nada se gasta
        self.assertEqual(minerio.nivel(e, "pedreira", 0), "seco")
        self.assertGreater(minerio.reserva(e, "pedreira", 1), 8.0)    # volta com os dias
        self.assertEqual(minerio.reserva(e, "pedreira", 1000), 36.0)  # e nunca passa do cheio

    def test_o_relogio_que_volta_atras_nao_cria_ferro(self):
        e = minerio.novo()
        minerio.tirar(e, "vigia", 10, random.Random(2))
        antes = minerio.reserva(e, "vigia", 10)
        self.assertEqual(minerio.reserva(e, "vigia", 3), antes)

    def test_a_pessoa_so_ve_uma_palavra(self):
        e = minerio.novo()
        self.assertEqual(minerio.nivel(e, "vigia", 0), "cheio")
        e["vigia"]["reserva"] = 12.0
        self.assertEqual(minerio.nivel(e, "vigia", 0), "pela metade")

    def test_mochila_cheia_nao_gasta_o_veio(self):
        e = minerio.novo()
        with self.assertRaises(minerio.ErroDoVeio):
            minerio.tirar(e, "vigia", 0, random.Random(3), espaco=0)
        self.assertEqual(minerio.reserva(e, "vigia", 0), 24.0)
        self.assertEqual(len(minerio.tirar(e, "vigia", 0, random.Random(3), espaco=1)), 1)

    def test_estado_torto_vira_veio_cheio(self):
        for torto in (None, [], {"vigia": "x"}, {"vigia": {"reserva": float("nan"), "dia": 0}}, {"vigia": {"reserva": 9999, "dia": 0}},
                      {"vigia": {"reserva": 3, "dia": -1}}):
            self.assertEqual(minerio.conferir(torto)["vigia"], {"reserva": 24.0, "dia": 0}, torto)
        self.assertEqual(minerio.conferir({"vigia": {"reserva": 5, "dia": 2}})["vigia"], {"reserva": 5.0, "dia": 2})

    def test_o_melhor_pedaco_fica_e_o_mais_simples_sai_primeiro(self):
        bolsa = [("ferro_bruto", "incomum"), ("ferro_bruto", "normal"), ("pele_de_lobo", "normal"), ("ferro_bruto", "normal")]
        gastos = minerio.juntar(bolsa, "faca", 1, lambda r: ("normal", "incomum").index(r))
        self.assertEqual(gastos, [[("ferro_bruto", "normal"), ("ferro_bruto", "normal")]])
        self.assertIn(("ferro_bruto", "incomum"), bolsa)
        with self.assertRaises(minerio.ErroDoVeio):
            minerio.juntar(list(bolsa), "espada_curta", 1, lambda r: ("normal", "incomum").index(r))

    def test_os_veios_estao_no_chao_e_longe_das_fornalhas_e_dos_vestigios(self):
        for x in andar.VEIOS:
            for f in andar.FORNALHAS:
                self.assertGreater(math.dist(x.pos, f.pos), 2 * andar.ALCANCE, (x.id, f.id))
            for v in vestigios.VESTIGIOS:
                if v.zona == "campo_aberto":
                    self.assertGreater(math.dist(x.pos, v.pos), andar.ALCANCE + vestigios.ALCANCE, (x.id, v.id))
        self.assertEqual(len({x.id for x in andar.VEIOS}), len(andar.VEIOS))

    def test_todo_custo_tem_receita_na_forja(self):
        from cardinal.ferraria import RECEITAS
        self.assertEqual(set(minerio.CUSTO_DA_PECA), set(minerio.FAMILIA))
        self.assertTrue(set(minerio.CUSTO_DA_PECA) <= set(RECEITAS))


class TestDropDoFerro(unittest.TestCase):
    def test_javali_e_golem_soltam_ferro_bruto(self):
        solta = {m.id: dict(m.materiais) for m in bestiario.BESTIARIO}
        self.assertIn("ferro_bruto", solta["javali_de_ferro"])
        self.assertIn("ferro_bruto", solta["golem_de_minerio"])
        self.assertIn("ferro_bruto", bestiario.MATERIAIS_DE_MONSTRO)


class TestVeioNoServico(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.t, self.zid, self.v = self.g.novo()
        self.s = self.g.s

    def ir(self, vid="pedreira"):
        self.g.por(self.v, next(x.pos for x in andar.VEIOS if x.id == vid))

    def test_so_se_bate_de_perto(self):
        self.g.por(self.v, (0.0, 20.0))
        with self.assertRaises(ErroDoServico):
            self.s.extrair_veio(self.t, self.zid)
        self.assertEqual(self.v.inventario, [])

    def test_o_golpe_traz_ferro_para_a_mochila_e_o_mundo_perde_o_que_saiu(self):
        self.ir()
        antes = minerio.reserva(self.s.ciclo.mundo.veios, "pedreira", self.s.ciclo.dia)
        r = self.s.extrair_veio(self.t, self.zid)
        ferro = [x for x in self.v.inventario if x[0] == "ferro_bruto"]
        self.assertEqual(len(ferro), len(r["pedacos"]))
        self.assertTrue(1 <= len(ferro) <= 2)
        self.assertAlmostEqual(minerio.reserva(self.s.ciclo.mundo.veios, "pedreira", self.s.ciclo.dia), antes - len(ferro))
        self.assertTrue(r["texto"])
        self.assertIn(r["nivel"], minerio.NIVEIS)
        self.assertNotIn("reserva", str(r["veios"]))              # o número nunca sai

    def test_uma_mao_so_espera_entre_os_golpes(self):
        self.ir()
        self.s.extrair_veio(self.t, self.zid)
        with self.assertRaises(ErroDoServico):
            self.s.extrair_veio(self.t, self.zid)
        self.g.r.t += minerio.ESPERA_ENTRE_GOLPES + 0.1
        self.s.extrair_veio(self.t, self.zid)

    def test_o_veio_e_do_mundo_e_nao_de_quem_bate(self):
        self.ir()
        outro, zid2, v2 = self.g.novo()
        self.g.por(v2, self.g.j(self.v).pos)
        e = self.s.ciclo.mundo.veios
        e["pedreira"] = {"reserva": 1.0, "dia": self.s.ciclo.dia}
        self.s.extrair_veio(self.t, self.zid)                      # leva o último pedaço
        with self.assertRaises(ErroDoServico) as erro:
            self.s.extrair_veio(outro, zid2)
        self.assertIn("seco", str(erro.exception))
        self.assertEqual(v2.inventario, [])

    def test_mochila_cheia_recusa_e_nao_gasta(self):
        from cardinal.constituicao import CONSTITUICAO
        self.ir()
        self.v.inventario += [("pele_de_lobo", "normal")] * (CONSTITUICAO.bolsa_max - len(self.v.inventario))
        with self.assertRaises(ErroDoServico):
            self.s.extrair_veio(self.t, self.zid)
        self.assertEqual(minerio.reserva(self.s.ciclo.mundo.veios, "pedreira", self.s.ciclo.dia), 36.0)

    def test_a_zona_mostra_os_veios_por_palavra(self):
        z = self.s.entrar_na_zona(self.s.novo_visitante("guerreiro")["token"], "campo_aberto")
        veios = z["regras"]["veios"]
        self.assertEqual({x["id"] for x in veios}, {x.id for x in andar.VEIOS})
        self.assertTrue(all("reserva" not in x and x["nivel"] in minerio.NIVEIS for x in veios))


class TestLoteDeArmas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.relogio = _Relogio()
        cls.s = Servico(semente=3, dias=3, relogio=cls.relogio, n_jogadores=12)

    def ferreiro_com_prova(self, receita="faca", material="aco"):
        t = self.s.novo_visitante("ferreiro")["token"]
        _ferreiro(self.s, self.relogio, t, receita=receita, material=material)
        return t, self.s.visitantes[t]

    def test_a_forja_ao_vivo_abre_a_prova_e_a_maestria(self):
        t, v = self.ferreiro_com_prova()
        self.assertGreaterEqual(serie.prova(v.serie, "faca"), 0)
        self.assertGreater(v.serie["maestria"]["faca"], 0)

    def test_sem_ferro_nao_ha_lote_e_a_mochila_nao_muda(self):
        t, v = self.ferreiro_com_prova()
        antes = list(v.inventario)
        with self.assertRaises(ErroDoServico) as e:
            self.s.iniciar_lote(t, "faca", 3)
        self.assertIn("ferro", str(e.exception))
        self.assertEqual(v.inventario, antes)
        self.assertEqual(v.serie["fila"], [])

    def test_o_lote_gasta_ferro_anda_com_os_dias_e_entrega_obras(self):
        t, v = self.ferreiro_com_prova()
        v.inventario += [("ferro_bruto", "normal")] * 7
        obras_antes = len(v.obras)
        q = self.s.iniciar_lote(t, "faca", 3)                          # 2 por faca: sobra 1
        self.assertEqual([x for x in v.inventario if x[0] == "ferro_bruto"], [("ferro_bruto", "normal")])
        self.assertEqual((q["fila"][0]["pecas"], q["fila"][0]["prontas"]), (3, 0))
        self.assertEqual(q["fila"][0]["oficio"], "forja")                          # cada oficina só mostra os lotes dela
        with self.assertRaises(ErroDoServico):
            self.s.retirar_lote(t, 0)
        self.s.ciclo.dia += 5
        r = self.s.retirar_lote(t, 0)
        self.assertEqual(r["retirados"], 3)
        novas = v.obras[obras_antes:]
        self.assertEqual(len(novas), 3)
        for o in novas:
            self.assertEqual((o["receita"], o["autor"], o["trincou"], o["em_serie"]), ("faca", v.pid, False, True))
            self.assertIn(o["raridade"], ("normal", "incomum", "rara"))
        self.assertEqual(len({o["nascenca"] for o in novas}), 3)       # cada uma é única
        self.assertEqual(v.serie["fila"], [])

    def test_cancelar_devolve_o_ferro_do_que_nao_comecou(self):
        t, v = self.ferreiro_com_prova("espada_curta")
        v.inventario += [("ferro_bruto", "incomum")] * 4 + [("ferro_bruto", "normal")] * 5
        self.s.iniciar_lote(t, "espada_curta", 2)                      # 4 por espada: gasta os 5 normais e 3 dos incomuns
        self.assertEqual([x for x in v.inventario if x[0] == "ferro_bruto"], [("ferro_bruto", "incomum")])
        self.s.cancelar_lote(t, 0)
        self.assertEqual(len([x for x in v.inventario if x[0] == "ferro_bruto"]), 9)

    def test_a_peca_do_lote_nunca_passa_do_teto_da_classe(self):
        t, v = self.ferreiro_com_prova()
        v.inventario += [("ferro_bruto", "epica")] * 60
        self.s.iniciar_lote(t, "faca", 30)
        self.s.ciclo.dia += 40
        self.s.retirar_lote(t, 0)
        teto = serie.RARIDADE_MAXIMA_DE_EQUIPAMENTO
        for o in v.obras[-30:]:
            from cardinal.raridade import indice
            self.assertLessEqual(indice(o["raridade"]), teto)

    def test_receita_sem_prova_ao_vivo_nao_entra_em_lote(self):
        t, v = self.ferreiro_com_prova("faca")
        v.inventario += [("ferro_bruto", "normal")] * 4
        with self.assertRaises(ErroDoServico) as e:
            self.s.iniciar_lote(t, "ferradura", 1)
        self.assertIn("próprias mãos", str(e.exception))
        self.assertEqual(len(v.inventario), 4 + len([x for x in v.inventario if x[0] != "ferro_bruto"]))

    def test_o_lote_da_forja_sobrevive_a_salvar_e_voltar(self):
        import json
        t, v = self.ferreiro_com_prova("espada_curta")
        v.inventario += [("ferro_bruto", "normal")] * 12
        self.s.iniciar_lote(t, "espada_curta", 3)
        registro = json.loads(json.dumps(self.s._registro(v, self.s.mundo_id)))
        volta = self.s._do_registro(t, registro)
        self.assertEqual([(j["receita"], j["pecas"]) for j in volta.serie["fila"]], [("espada_curta", 3)])
        self.assertEqual([x for x in volta.inventario if x[0] == "ferro_bruto"], [])          # o ferro continua no lote, não volta duas vezes
        self.assertEqual(volta.serie["fila"][0]["itens"], v.serie["fila"][0]["itens"])

    def test_cancelar_com_a_mochila_cheia_recusa_e_o_lote_continua(self):
        from cardinal.constituicao import CONSTITUICAO
        t, v = self.ferreiro_com_prova()
        v.inventario += [("ferro_bruto", "normal")] * 10
        self.s.iniciar_lote(t, "faca", 5)
        v.inventario += [("pele_de_lobo", "normal")] * (CONSTITUICAO.bolsa_max - len(v.inventario) - 3)
        with self.assertRaises(ErroDoServico):
            self.s.cancelar_lote(t, 0)
        self.assertEqual(len(v.serie["fila"]), 1)
        self.assertEqual(v.serie["fila"][0]["pecas"], 5)
        del v.inventario[:20]
        self.s.cancelar_lote(t, 0)
        self.assertEqual(len([x for x in v.inventario if x[0] == "ferro_bruto"]), 10)

    def test_a_lista_de_obras_cheia_adia_a_retirada_sem_perder_nada(self):
        from cardinal.servico import OBRAS_DE_LOTE_MAX
        t, v = self.ferreiro_com_prova()
        v.inventario += [("ferro_bruto", "normal")] * 4
        self.s.iniciar_lote(t, "faca", 2)
        self.s.ciclo.dia += 5
        sobra = OBRAS_DE_LOTE_MAX - sum(not o.get("entregue") for o in v.obras)
        v.obras += [{**v.obras[-1], "id": 1000 + k} for k in range(sobra)]
        with self.assertRaises(ErroDoServico) as e:
            self.s.retirar_lote(t, 0)
        self.assertIn("obras", str(e.exception))
        self.assertEqual(v.serie["fila"][0]["entregues"], 0)
        v.obras[-1]["entregue"] = True                                  # abre uma vaga: sai uma peça só
        self.assertEqual(self.s.retirar_lote(t, 0)["retirados"], 1)
        self.assertEqual(len({o["id"] for o in v.obras}), len(v.obras))   # ids nunca repetem

    def test_a_fila_lista_as_receitas_da_forja_com_o_custo_em_ferro(self):
        t, v = self.ferreiro_com_prova()
        rec = {x["id"]: x for x in self.s.fila_de_producao(t)["receitas"]}
        self.assertEqual(rec["espada_curta"]["ingredientes"], ["ferro_bruto"] * 4)
        self.assertEqual((rec["faca"]["oficio"], rec["oleo_de_lamina"]["oficio"]), ("forja", "alquimia"))
        self.assertTrue(rec["faca"]["aberta"] and not rec["ferradura"]["aberta"])

    def _lote_pronto(self, receita="faca", pecas=2):
        t, v = self.ferreiro_com_prova(receita)
        v.inventario += [("ferro_bruto", "normal")] * (minerio.custo(receita) * pecas)
        antes = len(v.obras)
        self.s.iniciar_lote(t, receita, pecas)
        self.s.ciclo.dia += 40
        self.s.retirar_lote(t, 0)
        return t, v, v.obras[antes:]

    def test_a_guilda_compra_a_peca_de_lote_por_no_maximo_o_custo_do_ferro(self):
        t, v, novas = self._lote_pronto()
        o = novas[0]
        teto = self.s.ciclo.armazem.preco_de_compra(min(o["raridade"], "incomum", key=raridade.indice)) * minerio.custo("faca")
        antes = v.moedas
        r = self.s.vender_obra_de_lote(t, o["id"])
        self.assertEqual(v.moedas - antes, r["moedas"])
        self.assertTrue(1 <= r["moedas"] <= teto)                       # nunca mais que o ferro solto custaria
        self.assertTrue(o["entregue"])
        with self.assertRaises(ErroDoServico):                         # a mesma peça não se vende duas vezes
            self.s.vender_obra_de_lote(t, o["id"])

    def test_venda_libera_lugar_na_lista_e_so_vale_para_lote(self):
        t, v, novas = self._lote_pronto()
        feita = next(o for o in v.obras if not o.get("em_serie"))
        with self.assertRaises(ErroDoServico):
            self.s.vender_obra_de_lote(t, feita["id"])               # peça de assinatura não vai à Guilda por aqui
        for bobo in (None, True, 99999, "1", -1, 1.0):
            with self.assertRaises(ErroDoServico) as e:
                self.s.vender_obra_de_lote(t, bobo)
            self.assertIn("lista", str(e.exception))
        livres = sum(not o.get("entregue") for o in v.obras)
        self.s.vender_obra_de_lote(t, novas[0]["id"])
        self.assertEqual(sum(not o.get("entregue") for o in v.obras), livres - 1)

    def test_nao_vende_lamina_com_nucleo_ou_palavras_nem_engasta_peca_vendida(self):
        t, v, novas = self._lote_pronto()
        novas[0]["palavras"] = ["KAR"]
        with self.assertRaises(ErroDoServico):
            self.s.vender_obra_de_lote(t, novas[0]["id"])
        self.assertFalse(novas[0].get("entregue"))
        self.s.vender_obra_de_lote(t, novas[1]["id"])
        v.inventario.append(("nucleo_de_ferro_selvagem", "incomum"))
        with self.assertRaises(ErroDoServico):
            self.s.engastar(t, novas[1]["id"], "nucleo_de_ferro_selvagem", "incomum")
        self.assertIn(("nucleo_de_ferro_selvagem", "incomum"), v.inventario)

    def test_o_retrato_mostra_as_oito_mais_novas_que_ainda_se_tem(self):
        t, v, novas = self._lote_pronto("faca", 2)
        for o in novas:
            self.s.vender_obra_de_lote(t, o["id"])
        vistas = self.s.perfil(t)["obras"]
        self.assertTrue(all(not o.get("entregue") for o in vistas))

    def test_nao_vende_a_lamina_que_esta_na_mao(self):
        t, v, novas = self._lote_pronto()
        v.empunhada = novas[0]["id"]
        with self.assertRaises(ErroDoServico):
            self.s.vender_obra_de_lote(t, novas[0]["id"])
        self.assertFalse(novas[0].get("entregue"))

    def test_preco_puro_cresce_com_a_nota_e_cai_com_o_desgaste_sem_passar_do_custo(self):
        self.assertEqual(minerio.preco_da_peca(20, 100.0), 20)
        self.assertLess(minerio.preco_da_peca(20, 0.0), minerio.preco_da_peca(20, 100.0))
        self.assertLess(minerio.preco_da_peca(20, 100.0, 0.0), minerio.preco_da_peca(20, 100.0, 1.0))
        for nota, dur in ((float("nan"), 1.0), (500.0, 9.0), (-3.0, -1.0), (50.0, float("inf"))):
            self.assertTrue(1 <= minerio.preco_da_peca(20, nota, dur) <= 20)


if __name__ == "__main__":
    unittest.main()
