"""O que o visitante de ensaio apontou na primeira noite (02/01/2027), ponto por ponto: cada um vira uma regra que não volta atrás."""
import unittest

from cardinal import alquimia, casebre, jornada, masmorra, risca_chao, vestigios, zona_viva as zv
from cardinal.historia import BOLSA_QUASE, CONTE_A_MESTRA, DEPOIS_DO_CAPITULO, MESTRA_E_O_CHAO, MESTRA_E_O_MARTELO, SERVE_PARA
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
    def um_lobo(self):
        c = next(c for c in self.viva.criaturas if c.monstro is not None and c.monstro.id == "lobo_cinzento" and c.estado == "ociosa")
        for o in self.viva.criaturas:                                          # só ele, para a conta ser dele
            if o is not c:
                o.estado, o.monstro, o.renasce_em = "morta", None, 1e9
        return c

    def esperar(self, c, longe, passos):
        """Ele fica a `longe` metros da pessoa, que não sai do lugar."""
        for _ in range(passos):
            c.pos = c.destino = (self.j.pos[0] + longe, self.j.pos[1])
            self.mandar(passa=0.2)

    def test_quem_parou_longe_le_em_sossego_ate_fechar(self):
        c = self.um_lobo()
        self.por((c.pos[0] - 30.0, c.pos[1]))
        self.mandar({"tipo": "janela", "aberta": True}, passa=0.1)
        self.esperar(c, 30.0, 10)
        self.assertIsNotNone(self.j.paz)
        self.esperar(c, 3.0, 10)                                               # ele passou por ali, e seguiu na dele
        self.assertEqual(c.estado, "ociosa")
        self.mandar({"tipo": "janela", "aberta": False}, passa=0.1)
        self.esperar(c, 3.0, 3)
        self.assertEqual(c.estado, "combate")

    def test_abrir_a_janela_ao_lado_do_bicho_nao_protege(self):
        c = self.um_lobo()
        self.por((c.pos[0] + 3.0, c.pos[1]))
        self.mandar({"tipo": "janela", "aberta": True}, passa=0.1)
        self.esperar(c, 3.0, 10)
        self.assertEqual(c.estado, "combate")

    def test_ninguem_atravessa_o_campo_com_a_janela_aberta(self):
        for dx, anda, para in ((0.6, 1, 0), (0.6, 5, 20), (0.03, 1, 0)):       # correndo, aos arrancos, e devagar demais para parecer que anda
            self.setUp()
            c = self.um_lobo()
            x, z = c.pos[0] - 16.0, c.pos[1]
            self.por((x, z))
            self.mandar({"tipo": "janela", "aberta": True}, passa=0.1)
            for n in range(1200):
                c.pos = c.destino = c.ponto
                if c.estado == "combate":
                    break
                if n % (anda + para) < anda:
                    x += dx
                self.mandar({"tipo": "posicao", "x": x, "z": z}, passa=0.1)
            self.assertEqual(c.estado, "combate", (dx, anda, para))

    def test_a_janela_nao_e_escudo_de_quem_luta(self):
        c = self.um_lobo()
        self.por((c.pos[0] - 30.0, c.pos[1]))
        self.mandar({"tipo": "janela", "aberta": True}, passa=0.1)
        self.esperar(c, 30.0, 10)
        self.viva._provocar(c, self.j.pid, 1.0)
        self.mandar(passa=0.1)
        self.assertFalse(self.viva._em_paz(self.j))

    def test_entrada_torta_se_recusa_e_atrasada_nao(self):
        with self.assertRaises(ErroDoServico):
            self.mandar({"tipo": "janela", "aberta": "sim"}, passa=0.2)
        self.mandar(passa=3.0)
        self.s.entradas_da_zona(self.zid, self.t, [{"tipo": "janela", "aberta": True, "t": 0.5}], 0)
        self.assertTrue(self.j.lendo)

    def test_na_masmorra_ninguem_espera_ler(self):
        self.por(masmorra.DIANTE_DA_BOCA)
        z = self.s.entrar_na_zona(self.t, "dungeon")
        viva = self.s.zonas_compartilhadas[self.s.zonas_vivas[z["zona_viva"]]["zona"]]["viva"]
        j = viva.jogadores[self.v.pid]
        j.lendo, j.andou_em = True, -99.0
        viva._conferir_a_paz(j)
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

    def test_a_troca_sai_com_nome_e_sem_outro_aviso_por_cima(self):
        bicho = next(c for c in self.viva.criaturas if c.monstro is not None and c.monstro.id == "lobo_cinzento")
        for _ in range(300):
            self.v.inventario[:] = [("fel_de_lobo", "normal")] * casebre.CONSTITUICAO.bolsa_max
            n = self.viva.eventos[-1]["n"] if self.viva.eventos else 0
            self.viva.ao_abater(bicho, [self.v.pid])
            ditos = [e for e in self.viva.eventos if e["n"] > n and e["tipo"] == "bolsa_cheia"]
            self.assertLessEqual(len(ditos), 1)
            if ditos and ditos[0].get("trocou"):
                self.assertIn("Fel de Lobo ficou no chão para dar lugar a", ditos[0]["texto"])
                return
        self.fail("nenhuma troca em trezentos abates")

    def test_avisa_uma_vez_antes_de_encher(self):
        cabe, avisos = casebre.CONSTITUICAO.bolsa_max, 0
        bicho = next(c for c in self.viva.criaturas if c.monstro is not None)
        self.v.inventario[:] = [("fel_de_lobo", "lendaria")] * (cabe - 8)
        for _ in range(60):
            n = self.viva.eventos[-1]["n"] if self.viva.eventos else 0
            self.viva.ao_abater(bicho, [self.v.pid])
            avisos += sum(e["tipo"] == "bolsa_cheia" and e.get("texto") == BOLSA_QUASE for e in self.viva.eventos if e["n"] > n)
        self.assertEqual(avisos, 1)


class TestCaravana(Mundo):
    def test_os_metros_somam_entre_viagens_e_ficam_com_a_pessoa(self):
        carroca = self.s.zonas_compartilhadas["campo_aberto"]["caravana"]
        self.v.jornada["passo"] = jornada.PASSOS.index("caravana")
        self.mandar(passa=0.1)
        carroca.juntos[self.v.pid] = carroca.andados[self.v.pid] = 17.0
        self.assertEqual(self.mandar(passa=0.1)["jornada"]["feitos"], 17)
        carroca._partir(self.viva, [])
        self.assertEqual(carroca.juntos, {})
        self.assertEqual(self.mandar(passa=0.1)["jornada"]["feitos"], 17)
        self.s.sair_da_zona(self.zid, self.t)                                 # a zona fecha, e a carroça com ela
        self.zid = self.s.entrar_na_zona(self.t, "campo_aberto")["zona_viva"]
        self.assertEqual(self.mandar(passa=0.1)["jornada"]["feitos"], 17)


class TestVoltaDoFundo(Mundo):
    def setUp(self):
        super().setUp()
        self.v.jornada["passo"] = len(jornada.PASSOS)
        self.v.vestigios.append(vestigios.MARTELO)
        self.v.inventario[:] = [("fel_de_lobo", "normal")]

    def ouve(self, **k):
        return self.s.quadro_da_guilda(self.t, **k)["fala"].startswith(MESTRA_E_O_MARTELO)

    def test_a_mestra_ouve_uma_vez_e_o_painel_manda_ate_ela(self):
        r = self.mandar(passa=0.1)["jornada"]
        self.assertEqual((r["fazer"], r["marca"] is not None), (CONTE_A_MESTRA, True))
        self.assertFalse(self.ouve(conversa=True))                             # de longe não conta
        self.por((jornada.MESTRA[0], jornada.MESTRA[1] - 1.5))
        self.s.vender_saque(self.t, {"material": "fel_de_lobo", "raridade": "normal", "quantos": 1})
        self.assertEqual(self.mandar(passa=0.1)["jornada"]["fazer"], CONTE_A_MESTRA)          # vender não gasta a conversa
        self.assertTrue(self.ouve(conversa=True))
        self.assertTrue(self.ouve())                                           # ver os contratos e voltar não troca a fala
        r = self.mandar(passa=0.1)["jornada"]
        self.assertEqual((r["fazer"], r["marca"]), (DEPOIS_DO_CAPITULO, None))
        self.agora += 120.0
        self.assertFalse(self.ouve(conversa=True))

    def test_ela_nao_avisa_de_quem_ja_caiu(self):
        self.por((jornada.MESTRA[0], jornada.MESTRA[1] - 1.5))
        self.assertIn(MESTRA_E_O_CHAO, self.s.quadro_da_guilda(self.t, True)["fala"])
        self.s.ciclo.mundo.unicos_caidos[risca_chao.MONSTRO] = {"lugar": 0}
        self.assertEqual(self.s.quadro_da_guilda(self.t, True)["fala"], MESTRA_E_O_MARTELO)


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
