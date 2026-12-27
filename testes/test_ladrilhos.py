"""A2.3a: quais ladrilhos existem e o que acontece com quem chega na borda."""

import unittest
from unittest import mock

from cardinal import acervo, ladrilhos, mapa
from cardinal.ladrilhos import BARRA, FICA, PASSA


class TestLadrilhos(unittest.TestCase):
    def test_so_o_ladrilho_de_origem_existe_hoje(self):
        self.assertEqual([e.t for e in ladrilhos.LADRILHOS], [(0, 0)])
        self.assertEqual(ladrilhos.zona_do((0, 0)), "campo_aberto")
        self.assertEqual(ladrilhos.ladrilho_da_zona("campo_aberto"), (0, 0))
        self.assertIsNone(ladrilhos.zona_do((1, 0)))
        self.assertIsNone(ladrilhos.ladrilho_da_zona("dungeon"))

    def test_o_retangulo_e_o_andar_de_hoje(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        self.assertEqual((x0, z0), mapa.CANTO)
        self.assertEqual((x1 - x0, z1 - z0), (mapa.LADO, mapa.LADO))
        self.assertEqual(mapa.ladrilho((x0 + 1, z0 + 1)), (0, 0))
        self.assertEqual(ladrilhos.retangulo((1, 0))[0], x1)

    def test_dentro_do_ladrilho_fica(self):
        self.assertEqual(ladrilhos.conferir((0.0, 0.0), (0, 0)), (FICA, (0.0, 0.0)))

    def test_borda_de_ladrilho_vazio_barra_e_poe_de_volta_dentro(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        for pos in ((x1 + 3, 0.0), (x0 - 3, 0.0), (0.0, z1 + 3), (0.0, z0 - 3), (x1 + 9, z1 + 9)):
            como, onde = ladrilhos.conferir(pos, (0, 0))
            self.assertEqual(como, BARRA, pos)
            self.assertEqual(mapa.ladrilho(onde), (0, 0), pos)

    def test_em_luta_nunca_passa(self):
        como, onde = ladrilhos.conferir((0.0, 0.0), (1, 0), em_luta=True)
        self.assertEqual(como, BARRA)
        self.assertEqual(mapa.ladrilho(onde), (1, 0))

    def test_passa_para_vizinho_que_existe(self):
        with mock.patch.dict(ladrilhos._POR_T, {(1, 0): ladrilhos.Existente((1, 0), "campo_aberto:1,0", "Vizinho")}):
            x1 = ladrilhos.retangulo((0, 0))[2]
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (0, 0)), (PASSA, (1, 0)))
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (0, 0), em_luta=True)[0], BARRA)
            self.assertEqual(ladrilhos.conferir((x1 - 2, 0.0), (1, 0))[0], PASSA)           # e volta
            self.assertEqual(ladrilhos.conferir((x1 + 2, 0.0), (1, 0))[0], FICA)
            self.assertEqual(ladrilhos.conferir((x1, 0.0), (0, 0))[0], FICA)                # em cima da linha, não cruza: há uma faixa de 1 m
            self.assertEqual(ladrilhos.conferir((x1 + ladrilhos.FAIXA + 0.1, 0.0), (0, 0))[0], PASSA)
            self.assertEqual(ladrilhos.conferir((x1 - 0.5, 0.0), (1, 0))[0], FICA)           # e na volta também: só passa quem vai mais de 1 m além
            z1 = ladrilhos.retangulo((0, 0))[3]
            self.assertEqual(ladrilhos.conferir((x1 + 2, z1 + 2), (0, 0))[0], BARRA)       # na diagonal só há o (1, 1), que não existe

    def test_borda_fechada_para_na_linha_sem_faixa(self):
        x1 = ladrilhos.retangulo((0, 0))[2]
        como, onde = ladrilhos.conferir((x1 + 0.5, 0.0), (0, 0))
        self.assertEqual(como, BARRA)
        self.assertLess(onde[0], x1)

    def test_bicho_nunca_cruza(self):
        with mock.patch.dict(ladrilhos._POR_T, {(1, 0): ladrilhos.Existente((1, 0), "campo_aberto:1,0", "Vizinho")}):
            x1 = ladrilhos.retangulo((0, 0))[2]
            como, onde = ladrilhos.conferir((x1 + 2, 0.0), (0, 0), bicho=True)
            self.assertEqual(como, BARRA)
            self.assertEqual(mapa.ladrilho(onde), (0, 0))

    def test_posicao_que_nao_e_numero_nao_derruba(self):
        for ruim in ((float("nan"), 0.0), (0.0, float("inf")), (float("-inf"), float("nan"))):
            self.assertEqual(ladrilhos.conferir(ruim, (0, 0)), (BARRA, None))

    def test_dado_torto_diz_o_que_esta_errado(self):
        ok = {"id": "campo_aberto", "t": [0, 0], "nome": "Vale"}
        tortos = [None, {}, {"ladrilhos": {}}, {"ladrilhos": [dict(ok, t=[0, 0, 9])]}, {"ladrilhos": [dict(ok, t=[0.9, 0])]}, {"ladrilhos": [dict(ok, t=[True, 0])]},
                  {"ladrilhos": [dict(ok, t=[1e999, 0])]}, {"ladrilhos": [dict(ok, nome=None)]}, {"ladrilhos": [dict(ok, nome=" ")]}, {"ladrilhos": [dict(ok, extra=1)]},
                  {"ladrilhos": [dict(ok, id="a b;c")]}, {"ladrilhos": [dict(ok, id="Campo")]}, {"ladrilhos": [ok, dict(ok, id="outro")]},
                  {"ladrilhos": [dict(ok, id="campo_aberto:1,0", t=[1, 0])]}, {"ladrilhos": [dict(ok, id="vale")]}, {"ladrilhos": [{"id": "x", "t": [0, 0]}]}]
        for torto in tortos:
            with self.assertRaises(acervo.ErroNoAcervo, msg=torto):
                with acervo.conferindo("andar1/ladrilhos"):
                    ladrilhos._carregar(torto)
        ladrilhos._carregar({"ladrilhos": [ok, {"id": "campo_aberto:1,0", "t": [1, 0], "nome": "Vizinho"}]})

    def test_dois_ids_com_o_mesmo_arquivo_de_mapa_nao_valem(self):
        ok = {"id": "campo_aberto", "t": [0, 0], "nome": "Vale"}
        with self.assertRaises(acervo.ErroNoAcervo):
            ladrilhos._carregar({"ladrilhos": [ok, {"id": "campo_aberto:1,0", "t": [1, 0], "nome": "A"}, {"id": "campo_aberto_1_0", "t": [2, 0], "nome": "B"}]})

    def test_campos_de_zona_que_nao_existe_ou_id_repetido_nao_valem(self):
        reg = mapa.Regiao("mata", "Mata", (0.0, 0.0), 5.0, "lobo_cinzento")
        outra = mapa.Regiao("campina", "Campina", (700.0, -300.0), 5.0, "coelho_chifrudo")
        ladrilhos.conferir_campos({"campo_aberto": (reg,)}, {})
        with self.assertRaises(acervo.ErroNoAcervo):
            ladrilhos.conferir_campos({"campo_aberto:9,9": (outra,)}, {})
        with self.assertRaises(acervo.ErroNoAcervo):
            ladrilhos.conferir_campos({}, {"campo_aberto:9,9": ()})
        viz = (*ladrilhos.LADRILHOS, ladrilhos.Existente((1, 0), "campo_aberto:1,0", "V"))
        ladrilhos.conferir_campos({"campo_aberto": (reg,), "campo_aberto:1,0": (outra,)}, {}, viz)
        with self.assertRaises(acervo.ErroNoAcervo):
            ladrilhos.conferir_campos({"campo_aberto": (reg,), "campo_aberto:1,0": (reg,)}, {}, viz)

    def test_lado_sem_vizinho_vale_4_m_antes_do_fim_do_terreno(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        como, onde = ladrilhos.conferir((x1 - 2.0, 0.0), (0, 0))
        self.assertEqual(como, BARRA)
        self.assertAlmostEqual(onde[0], x1 - ladrilhos.RECUO - ladrilhos.MARGEM)
        self.assertEqual(ladrilhos.conferir((x1 - ladrilhos.RECUO - 0.5, 0.0), (0, 0))[0], FICA)
        for pos in ((x0 + 2.0, 0.0), (0.0, z0 + 2.0), (0.0, z1 - 2.0)):
            self.assertEqual(ladrilhos.conferir(pos, (0, 0))[0], BARRA)

    def test_lado_com_vizinho_nao_ganha_recuo(self):
        x1 = ladrilhos.retangulo((0, 0))[2]
        with mock.patch.dict(ladrilhos._POR_T, {(1, 0): ladrilhos.Existente((1, 0), "campo_aberto:1,0", "V")}):
            self.assertEqual(ladrilhos.conferir((x1 - 2.0, 0.0), (0, 0)), (FICA, (x1 - 2.0, 0.0)))
            self.assertEqual(ladrilhos.conferir((x1 + 2.0, 0.0), (0, 0))[0], PASSA)
            self.assertEqual(ladrilhos.conferir((ladrilhos.retangulo((0, 0))[0] + 2.0, 0.0), (0, 0))[0], BARRA)        # o lado oeste continua fechado

    def test_todo_o_conteudo_do_andar_fica_na_area_firme(self):
        from cardinal import andar, mapa
        x0, z0, x1, z1 = ladrilhos._firme((0, 0))
        pontos = [f.pos for f in andar.FORNALHAS] + [v.pos for v in andar.VEIOS] + [p[2] for p in andar.LUGARES] + [p[2] for ps in mapa.LUGARES.values() for p in ps]
        pontos += [(r.centro[0] + dx * r.raio, r.centro[1] + dz * r.raio) for rs in mapa.REGIOES.values() for r in rs for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        from cardinal import zona_viva
        pontos += [zona_viva.INICIO_DO_JOGADOR, zona_viva.PONTO_DE_RENASCER]
        for p in pontos:
            self.assertTrue(x0 <= p[0] <= x1 and z0 <= p[1] <= z1, p)

    def test_canto_com_um_lado_aberto_e_o_outro_fechado(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        with mock.patch.dict(ladrilhos._POR_T, {(1, 0): ladrilhos.Existente((1, 0), "campo_aberto:1,0", "V")}):
            como, onde = ladrilhos.conferir((x1 - 2.0, z1 - 2.0), (0, 0))              # leste aberto, norte fechado: só o norte barra
            self.assertEqual(como, BARRA)
            self.assertEqual(onde, (x1 - 2.0, z1 - ladrilhos.RECUO - ladrilhos.MARGEM))
            self.assertEqual(ladrilhos.conferir((x1 - 2.0, 0.0), (0, 0))[0], FICA)
            self.assertEqual(ladrilhos.conferir((x1 + 3.0, z1 - 2.0), (0, 0))[0], PASSA)       # já fora, rumo ao vizinho: cruza; o vizinho é que barra o norte dele
            self.assertEqual(ladrilhos.conferir((x1 + 3.0, z1 - 2.0), (1, 0))[0], BARRA)


if __name__ == "__main__":
    unittest.main()
