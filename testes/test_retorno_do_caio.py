"""O que o visitante de ensaio apontou na primeira noite (02/01/2027), ponto por ponto: cada um vira uma regra que não volta atrás."""
import unittest

from cardinal import alquimia, caravana, casebre, jornada, masmorra, vestigios, zona_viva as zv
from cardinal.historia import BOLSA_QUASE, CONTE_A_MESTRA, DEPOIS_DO_CAPITULO, MESTRA_E_O_MARTELO, SERVE_PARA
from cardinal.servico import ErroDoServico, Servico


class Mundo(unittest.TestCase):
    def setUp(self):
        self.agora = 0.0
        self.s = Servico(semente=3, dias=3, relogio=lambda: self.agora)
        self.t = self.s.novo_visitante("aprendiz")["token"]
        self.v = self.s.visitantes[self.t]
        self.zid = self.s.entrar_na_zona(self.t, "campo_aberto")["zona_viva"]
        self.viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        self.j = self.viva.jogadores[self.v.pid]

    def por(self, onde):
        self.j.pos = self.j.desejado = tuple(onde)

    def mandar(self, *entradas, passa=0.0):
        self.agora += passa
        return self.s.entradas_da_zona(self.zid, self.t, [{"t": self.agora, **e} for e in entradas], 0)


class TestLerEmPaz(Mundo):
    def um_lobo_ao_lado(self):
        c = next(c for c in self.viva.criaturas if c.monstro is not None and c.estado == "ociosa" and zv.raio_de_aggro(c.monstro) > 0)
        self.por((c.pos[0] + 2.0, c.pos[1]))
        return c

    def test_bicho_nao_comeca_briga_com_quem_le_parado(self):
        c = self.um_lobo_ao_lado()
        self.j.lendo, self.j.andou_em = True, -99.0
        self.assertEqual(self.viva._raio_para(c, self.j), 0.0)
        self.j.andou_em = self.viva.t                                   # janela aberta andando não protege
        self.assertGreater(self.viva._raio_para(c, self.j), 0.0)
        self.j.andou_em, self.j.lendo = -99.0, False
        self.assertGreater(self.viva._raio_para(c, self.j), 0.0)

    def test_a_entrada_abre_e_fecha_e_atacar_acaba_com_a_paz(self):
        self.mandar({"tipo": "janela", "aberta": True}, passa=0.2)
        self.assertTrue(self.j.lendo)
        c = self.um_lobo_ao_lado()
        self.mandar({"tipo": "atacar", "alvo": c.id}, passa=0.2)
        self.assertFalse(self.j.lendo)
        self.mandar({"tipo": "janela", "aberta": True}, passa=0.2)
        self.mandar({"tipo": "janela", "aberta": False}, passa=0.2)
        self.assertFalse(self.j.lendo)
        with self.assertRaises(ErroDoServico):
            self.mandar({"tipo": "janela", "aberta": "sim"}, passa=0.2)

    def test_na_masmorra_ninguem_espera_ler(self):
        self.por(masmorra.DIANTE_DA_BOCA)
        z = self.s.entrar_na_zona(self.t, "dungeon")
        viva = self.s.zonas_compartilhadas[self.s.zonas_vivas[z["zona_viva"]]["zona"]]["viva"]
        j = viva.jogadores[self.v.pid]
        j.lendo, j.andou_em = True, -99.0
        self.assertFalse(viva._em_paz(j))


class TestVenderSoUmaParte(Mundo):
    def test_vende_o_escolhido_e_guarda_o_resto(self):
        self.v.inventario[:] = [("fel_de_lobo", "normal")] * 3 + [("ferro_bruto", "normal")] * 2
        antes = self.v.moedas
        q = self.s.vender_saque(self.t, {"material": "fel_de_lobo", "raridade": "normal", "quantos": 2})
        self.assertEqual(q["venda"]["itens"], 2)
        self.assertEqual(self.v.moedas, antes + q["venda"]["moedas"])
        self.assertEqual(sorted(self.v.inventario), [("fel_de_lobo", "normal")] + [("ferro_bruto", "normal")] * 2)

    def test_pedido_torto_nao_vende_nada(self):
        self.v.inventario[:] = [("fel_de_lobo", "normal"), ("couro_da_loba", "normal")]
        for so in ({"material": "fel_de_lobo", "raridade": "normal", "quantos": 2}, {"material": "fel_de_lobo", "raridade": "normal", "quantos": 0}, {"material": "fel_de_lobo", "raridade": "normal", "quantos": True},
                   {"material": ["x"], "raridade": {}, "quantos": 1}, {"material": "couro_da_loba", "raridade": "normal", "quantos": 1}, "fel", []):
            with self.assertRaises(ErroDoServico):
                self.s.vender_saque(self.t, so)
        self.assertEqual(len(self.v.inventario), 2)

    def test_todo_ingrediente_diz_para_que_serve(self):
        for r in alquimia.RECEITAS.values():
            for i in r["itens"]:
                self.assertIn(r["titulo"], SERVE_PARA[i["ingrediente"]])


class TestBolsa(Mundo):
    def test_diz_o_que_saiu(self):
        bolsa, trocados = [("fel_de_lobo", "normal")] * casebre.CONSTITUICAO.bolsa_max, []
        entrou, ficou = casebre.recolher(bolsa, [("presa_afiada", "rara")], trocados=trocados)
        self.assertEqual((entrou, ficou, trocados), ([("presa_afiada", "rara")], 1, [(("fel_de_lobo", "normal"), ("presa_afiada", "rara"))]))

    def test_avisa_uma_vez_antes_de_encher(self):
        cabe, avisos = casebre.CONSTITUICAO.bolsa_max, 0
        bicho = next(c for c in self.viva.criaturas if c.monstro is not None)
        self.v.inventario[:] = [("fel_de_lobo", "lendaria")] * (cabe - 8)
        for _ in range(60):
            n = len(self.viva.eventos)
            self.viva.ao_abater(bicho, [self.v.pid])
            avisos += sum(e["tipo"] == "bolsa_cheia" and e.get("texto") == BOLSA_QUASE for e in list(self.viva.eventos)[n:])
        self.assertEqual(avisos, 1)


class TestCaravana(Mundo):
    def test_partir_de_novo_nao_apaga_o_que_se_andou(self):
        carroca: caravana.Caravana = self.s.zonas_compartilhadas["campo_aberto"]["caravana"]
        self.v.jornada["passo"] = jornada.PASSOS.index("caravana")
        carroca.juntos[self.v.pid] = carroca.andados[self.v.pid] = 17.0
        carroca._partir(self.viva, [])
        self.assertEqual(carroca.juntos, {})
        self.assertEqual(self.mandar(passa=0.1)["jornada"]["feitos"], 17)


class TestVoltaDoFundo(Mundo):
    def test_a_mestra_ouve_uma_vez_e_o_painel_manda_ate_ela(self):
        self.v.jornada["passo"] = len(jornada.PASSOS)
        self.v.vestigios.append(vestigios.MARTELO)
        r = self.mandar(passa=0.1)["jornada"]
        self.assertEqual((r["fazer"], r["marca"] is not None), (CONTE_A_MESTRA, True))
        self.assertNotEqual(self.s.quadro_da_guilda(self.t)["fala"], MESTRA_E_O_MARTELO)      # de longe não conta
        self.por((jornada.MESTRA[0], jornada.MESTRA[1] - 1.5))
        self.assertEqual(self.s.quadro_da_guilda(self.t)["fala"], MESTRA_E_O_MARTELO)
        self.assertEqual(self.s.quadro_da_guilda(self.t)["fala"], MESTRA_E_O_MARTELO)         # ver os contratos e voltar não troca a fala
        r = self.mandar(passa=0.1)["jornada"]
        self.assertEqual((r["fazer"], r["marca"]), (DEPOIS_DO_CAPITULO, None))
        self.agora += 120.0
        self.assertNotEqual(self.s.quadro_da_guilda(self.t)["fala"], MESTRA_E_O_MARTELO)


class TestPalavrasClaras(Mundo):
    def test_a_oficina_diz_onde_fica_a_fundicao(self):
        metais = {m["id"]: m for m in next(r for r in self.s.oficina(self.t)["receitas"] if r["id"] == "espada_curta")["metais"]}
        self.assertIn("com a Mestra da Guilda, em Fundição", metais["ferro_refinado"]["falta"])

    def test_nenhum_pedido_do_quadro_sai_sem_dizer_o_que_pede(self):
        for _ in range(40):
            self.s.avancar_dia()
            for p in self.s.quadro_da_guilda(self.t)["pedidos"]:
                self.assertTrue(p["requisito"], p)


if __name__ == "__main__":
    unittest.main()
