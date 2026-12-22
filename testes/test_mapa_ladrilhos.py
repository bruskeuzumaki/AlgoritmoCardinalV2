"""A2.2: o mapa descoberto é uma grade de ladrilhos. Quem tinha mapa de antes não perde nada, e ver além da borda marca o ladrilho vizinho."""

import unittest

from cardinal import mapa


def _lados(visto, t=mapa.ORIGEM):
    return sum(l.count("1") for l in mapa.linhas(visto, t))


class TestLadrilhos(unittest.TestCase):
    def test_o_ladrilho_de_origem_e_o_andar_de_hoje(self):
        self.assertEqual(mapa.ladrilho((0.0, 0.0)), (0, 0))
        self.assertEqual(mapa.ladrilho((mapa.CANTO[0] + mapa.LADO + 1, mapa.CANTO[1] + 1)), (1, 0))
        self.assertEqual(mapa.ladrilho((mapa.CANTO[0] - 1, mapa.CANTO[1] - 1)), (-1, -1))
        self.assertEqual(mapa.celula((mapa.CANTO[0] + 0.1, mapa.CANTO[1] + 0.1)), (0, 0))
        self.assertEqual(mapa.celula((mapa.CANTO[0] - 0.1, mapa.CANTO[1] - 0.1)), (mapa.CELULAS - 1, mapa.CELULAS - 1))

    def test_mapa_a1_gravado_de_antes_continua_igual(self):
        a1 = f"a1:{(1 << (60 * mapa.CELULAS + 70)) | (1 << (5 * mapa.CELULAS + 5)):x}"
        self.assertTrue(mapa.viu(a1, (mapa.CANTO[0] + 70.5 * mapa.CELULA, mapa.CANTO[1] + 60.5 * mapa.CELULA)))
        self.assertEqual(_lados(a1), 2)
        novo = mapa.olhar(a1, (0.0, 0.0))
        self.assertTrue(novo.startswith("a2:"))
        self.assertTrue(mapa.viu(novo, (mapa.CANTO[0] + 70.5 * mapa.CELULA, mapa.CANTO[1] + 60.5 * mapa.CELULA)))
        self.assertTrue(mapa.viu(novo, (mapa.CANTO[0] + 5.5 * mapa.CELULA, mapa.CANTO[1] + 5.5 * mapa.CELULA)))

    def test_a1_e_a2_dao_as_mesmas_linhas(self):
        a1 = f"a1:{(1 << 4000) | 1:x}"
        self.assertEqual(mapa.linhas(a1), mapa.linhas(mapa._texto(mapa._bits(a1))))

    def test_mapa_vazio_e_a1_vazio_nao_viram_ladrilhos(self):
        self.assertEqual(mapa._bits(""), {})
        self.assertEqual(mapa._bits("a1:0"), {})
        self.assertEqual(mapa._bits("a2:"), {})

    def test_ver_perto_da_borda_marca_os_dois_ladrilhos(self):
        borda = (mapa.CANTO[0] + mapa.LADO, 0.0)               # a divisa entre o ladrilho (0, 0) e o (1, 0)
        v = mapa.olhar("", borda)
        self.assertGreater(_lados(v, (0, 0)), 0)
        self.assertGreater(_lados(v, (1, 0)), 0)
        self.assertTrue(mapa.viu(v, (borda[0] - 1, 0.0)))
        self.assertTrue(mapa.viu(v, (borda[0] + 1, 0.0)))
        self.assertFalse(mapa.viu(v, (borda[0] + 400, 0.0)))

    def test_ladrilho_com_indice_negativo_e_guardado_e_lido(self):
        pos = (mapa.CANTO[0] - 300.0, mapa.CANTO[1] - 300.0)
        v = mapa.olhar("", pos)
        self.assertTrue(mapa.viu(v, pos))
        self.assertGreater(_lados(v, (-1, -1)), 0)
        self.assertEqual(_lados(v), 0)
        self.assertIn("-1,-1=", v)

    def test_so_se_guarda_ladrilho_com_algo_visto(self):
        v = mapa.olhar("", (0.0, 0.0))
        self.assertEqual(v.count("="), 1)
        self.assertEqual(mapa.olhar(v, (0.0, 0.0)), v)           # ver o mesmo lugar de novo não muda nada

    def test_ver_o_mundo_todo_tem_um_teto_de_tamanho(self):
        v = ""
        for i in range(0, 8):
            for j in range(0, 8):
                v = mapa.olhar(v, (mapa.CANTO[0] + (i + 0.5) * mapa.LADO, mapa.CANTO[1] + (j + 0.5) * mapa.LADO))
        self.assertEqual(v.count("="), 64)
        # o tamanho depende do bit mais alto de cada ladrilho, não de quantas células foram vistas: no pior caso 4096 letras por ladrilho
        self.assertLessEqual(len(v), 64 * (mapa.CELULAS * mapa.CELULAS // 4 + 16))

    def test_desenhar_o_ladrilho_pedido(self):
        v = mapa.olhar("", (mapa.CANTO[0] - 300.0, 0.0))
        self.assertEqual(sum(l.count("1") for l in mapa.desenhar("campo_aberto", v, [])["visto"]), 0)
        self.assertGreater(sum(l.count("1") for l in mapa.desenhar("campo_aberto", v, [], t=(-1, 0))["visto"]), 0)

    def test_texto_torto_nunca_da_celula_nem_derruba(self):
        for torto in ("a2:zz", "a2:1,2", "a2:1=ff", "a2:a,b=1", "a1:zz", "xyz", "a1:", "a2:0,0=-1", "a2:0,0=" + "f" * 5000, "a1:-1", None, 7):
            self.assertEqual(_lados(torto), 0, torto)
            self.assertFalse(mapa.viu(torto, (0.0, 0.0)), torto)
            self.assertTrue(mapa.olhar(torto, (0.0, 0.0)).startswith("a2:"))

    def test_parte_boa_se_aproveita_ao_lado_da_torta(self):
        v = "a2:x,y=1;0,0=3"
        self.assertEqual(_lados(v), 2)


if __name__ == "__main__":
    unittest.main()
