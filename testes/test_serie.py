"""Produção em série: a prova, a maestria, a chance escalonada, o teto do material e da classe, e a fila."""
import json
import random
import unittest

from cardinal import serie
from cardinal.raridade import RARIDADES

R = "oleo_de_lamina"


def com_prova(raridade="normal", vezes=1, nota=90.0):
    s = serie.nova()
    for _ in range(vezes):
        serie.registrar_ao_vivo(s, R, nota, raridade, False)
    return s


def itens(n, raridade="normal"):
    return [[("a", raridade), ("b", raridade), ("c", raridade)] for _ in range(n)]


class TestProva(unittest.TestCase):
    def test_sem_peca_ao_vivo_nao_ha_lote(self):
        with self.assertRaises(serie.ErroDeSerie):
            serie.iniciar(serie.nova(), R, "consumivel", itens(3), 0, 1, 4)

    def test_lote_queimado_nao_prova_nada(self):
        s = serie.nova()
        serie.registrar_ao_vivo(s, R, 20.0, "lendaria", True)
        self.assertEqual((serie.prova(s, R), s["maestria"]), (-1, {}))

    def test_a_prova_guarda_a_maior_raridade_e_a_nota_e_a_media_das_ultimas(self):
        s = serie.nova()
        for nota, rar in ((50, "rara"), (60, "normal"), (70, "normal"), (80, "normal"), (90, "normal"), (100, "normal")):
            serie.registrar_ao_vivo(s, R, nota, rar, False)
        self.assertEqual(serie.prova(s, R), 2)
        self.assertEqual(serie.nota_do_lote(s, R), 80.0)          # só as cinco últimas

    def test_a_raridade_nunca_passa_do_que_foi_provado(self):
        s = com_prova("incomum")
        rng = random.Random(1)
        vistos = {serie.sortear(rng, "consumivel", 1000.0, serie.prova(s, R), 4, 4) for _ in range(500)}
        self.assertLessEqual(max(vistos), 1)

    def test_nunca_passa_do_material_nem_da_classe(self):
        rng = random.Random(2)
        for _ in range(500):
            self.assertLessEqual(serie.sortear(rng, "consumivel", 1000.0, 4, 1, 4), 1)        # material incomum
            self.assertLessEqual(serie.sortear(rng, "consumivel", 1000.0, 4, 4, 2), 2)        # classe rara


class TestChance(unittest.TestCase):
    def test_sobe_com_a_maestria_e_nunca_passa_do_teto(self):
        for k in (1, 2, 3, 4):
            ps = [serie.chance(k, m, k) for m in (0, 1, 5, 20, 100, 1e6)]
            self.assertEqual(ps[0], 0.0)
            self.assertEqual(ps, sorted(ps))
            self.assertLessEqual(ps[-1], serie.TETO_DA_CHANCE[k] + 1e-9)

    def test_retorno_decrescente(self):
        a = serie.chance(2, 6, 2) - serie.chance(2, 0, 2)
        b = serie.chance(2, 12, 2) - serie.chance(2, 6, 2)
        self.assertGreater(a, b)

    def test_a_lendaria_nao_fica_em_um_por_cento_para_sempre(self):
        poucas, muitas = serie.chance(4, 2, 4), serie.chance(4, 60, 4)
        self.assertLess(poucas, 0.02)
        self.assertGreater(muitas, 0.05)

    def test_material_mais_rico_ajuda_dentro_do_teto(self):
        self.assertGreater(serie.chance(2, 6, 4), serie.chance(2, 6, 2))

    def test_na_pratica_um_lote_mostra_a_diferenca(self):
        def lendarias(m):
            rng = random.Random(7)
            return sum(serie.sortear(rng, "consumivel", m, 4, 4, 4) == 4 for _ in range(2000))
        self.assertLess(lendarias(2.0), lendarias(30.0))


class TestDominada(unittest.TestCase):
    def test_dominada_sai_garantida_em_consumivel(self):
        rng = random.Random(3)
        m = serie.DOMINIO[4] + 1
        self.assertEqual({serie.sortear(rng, "consumivel", m, 4, 4, 4) for _ in range(300)}, {4})

    def test_sem_o_material_nao_ha_garantia(self):
        rng = random.Random(3)
        m = serie.DOMINIO[4] + 1
        self.assertEqual({serie.sortear(rng, "consumivel", m, 4, 2, 4) for _ in range(300)}, {2})     # o material só chega à rara

    def test_arma_e_armadura_em_lote_vao_ate_a_rara(self):
        rng = random.Random(4)
        m = 10000.0
        self.assertLessEqual(max(serie.sortear(rng, "equipamento", m, 4, 4, 4) for _ in range(500)), 2)
        self.assertEqual(serie.piso("equipamento", m, 4), 0)

    def test_so_se_domina_o_que_se_provou(self):
        self.assertEqual(serie.piso("consumivel", 1000.0, 2), 2)


class TestMaestria(unittest.TestCase):
    def test_ao_vivo_ensina_mais_que_lote(self):
        s = com_prova(vezes=1)
        ao_vivo = s["maestria"][R]
        j = serie.iniciar(s, R, "consumivel", itens(20), 0, 5, 0)
        serie.retirar(s, j, 100, 99)
        self.assertLess(s["maestria"][R] - ao_vivo, ao_vivo)

    def test_a_irma_ajuda_um_quarto(self):
        s = serie.nova()
        serie.registrar_ao_vivo(s, "outra", 100.0, "normal", False)
        self.assertAlmostEqual(serie.maestria(s, R, ("outra",)), 0.25 * s["maestria"]["outra"])
        self.assertEqual(serie.maestria(s, "outra", ("outra",)), s["maestria"]["outra"])
        self.assertEqual(serie.prova(s, R), -1)                    # a prova não se herda: cada receita abre as suas


class TestFila(unittest.TestCase):
    def novo_lote(self, n=10, **kw):
        s = com_prova(**kw)
        return s, serie.iniciar(s, R, "consumivel", itens(n), 10, 99, 4)

    def test_anda_com_o_relogio_do_mundo(self):
        s, j = self.novo_lote()
        self.assertEqual([serie.feitas(j, d) for d in (9, 10, 11, 15, 20, 99)], [0, 0, 1, 5, 10, 10])
        self.assertEqual(len(serie.prontas(j, 13)), 3)

    def test_olhar_duas_vezes_ou_reabrir_da_a_mesma_peca(self):
        s, j = self.novo_lote(raridade="lendaria", vezes=30)
        a = [p["raridade"] for p in serie.prontas(j, 40)]
        b = [p["raridade"] for p in serie.prontas(json.loads(json.dumps(j)), 40)]
        self.assertEqual(a, b)

    def test_so_uma_vaga_no_comeco(self):
        s, j = self.novo_lote()
        with self.assertRaises(serie.ErroDeSerie):
            serie.iniciar(s, R, "consumivel", itens(2), 10, 1, 4)
        s["vagas"] = 2
        serie.iniciar(s, R, "consumivel", itens(2), 10, 1, 4)

    def test_tamanho_do_lote(self):
        s = com_prova()
        for n in (0, serie.LOTE_MAXIMO + 1):
            with self.assertRaises(serie.ErroDeSerie):
                serie.iniciar(s, R, "consumivel", itens(n), 0, 1, 4)

    def test_retirar_respeita_o_espaco_e_o_resto_espera(self):
        s, j = self.novo_lote()
        primeiras = serie.retirar(s, j, 100, 4)
        self.assertEqual((len(primeiras), j["entregues"], len(s["fila"])), (4, 4, 1))
        serie.retirar(s, j, 100, 0)
        self.assertEqual(j["entregues"], 4)
        resto = serie.retirar(s, j, 100, 99)
        self.assertEqual((len(resto), s["fila"]), (6, []))

    def test_cancelar_devolve_o_que_nao_comecou_e_mantem_o_que_ficou_pronto(self):
        s, j = self.novo_lote()
        volta = serie.cancelar(s, j, 14)                       # 4 prontas, 6 por fazer
        self.assertEqual(len(volta), 6 * 3)
        self.assertEqual(len(s["fila"]), 1)
        self.assertEqual(len(serie.retirar(s, j, 99, 99)), 4)
        self.assertEqual(s["fila"], [])

    def test_cancelar_antes_de_qualquer_peca_devolve_tudo_e_fecha(self):
        s, j = self.novo_lote()
        self.assertEqual(len(serie.cancelar(s, j, 10)), 30)
        self.assertEqual(s["fila"], [])

    def test_o_teto_de_cada_peca_vem_do_que_ela_gastou(self):
        s = com_prova("lendaria", vezes=80)
        g = itens(5, "normal") + itens(5, "lendaria")
        j = serie.iniciar(s, R, "consumivel", g, 0, 3, 4)
        rar = [p["raridade"] for p in serie.prontas(j, 99)]
        self.assertEqual(set(rar[:5]), {"normal"})
        self.assertEqual(set(rar[5:]), {"lendaria"})            # dominada e com material lendário


class TestEstadoTorto(unittest.TestCase):
    def test_estado_ruim_vira_estado_so(self):
        for ruim in (None, "x", 3, [], {"maestria": 5, "provas": "x", "fila": 7, "vagas": -4},
                     {"maestria": {"a": float("nan"), "b": -1, "c": True, "d": float("inf"), "e": 10 ** 400}, "provas": {"a": 99, "b": True, "c": 1.5},
                      "notas": {"a": [float("nan"), 10 ** 400, True, 500, -1]}, "fila": [{}, "x", {"receita": "a"}]}):
            s, devolver = serie.conferir(ruim)
            self.assertEqual((s["maestria"], s["provas"], s["fila"], s["vagas"], devolver), ({}, {}, [], 1, []))

    def lote(self, **mudar):
        s = com_prova("rara", vezes=3)
        j = serie.iniciar(s, R, "consumivel", itens(3), 5, 8, 4)
        j.update(mudar)
        return json.loads(json.dumps(s))

    def test_lote_torto_nao_passa_e_o_material_legivel_volta(self):
        tortos = [dict(pecas=2.0), dict(entregues=0.5), dict(entregues=True), dict(prova=1.5), dict(nota=float("nan")), dict(nota=-5), dict(nota=500),
                  dict(m=float("inf")), dict(m=-1), dict(itens=[[], [], []]), dict(inicio=1.5), dict(semente="x"), dict(categoria="outra"),
                  dict(classe=9), dict(pecas=10 ** 400)]
        for t in tortos:
            s, devolver = serie.conferir(self.lote(**t))
            self.assertEqual(s["fila"], [], t)
        s, devolver = serie.conferir(self.lote(nota=-5))
        self.assertEqual(len(devolver), 9)                          # nada se perde em silêncio
        s, devolver = serie.conferir(self.lote(nota=-5, entregues=1))
        self.assertEqual(len(devolver), 6)                          # o que já foi retirado não volta

    def test_receita_desconhecida_devolve_o_material(self):
        s, devolver = serie.conferir(self.lote(), receitas={"outra": 1})
        self.assertEqual((s["fila"], len(devolver)), ([], 9))

    def test_estado_bom_passa_inteiro(self):
        bruto = self.lote()
        s, devolver = serie.conferir(bruto)
        self.assertEqual((s, devolver), (bruto, []))


class TestRelogioQueVolta(unittest.TestCase):
    def test_nunca_menos_que_o_retirado_e_cancelar_nao_devolve_o_que_ja_saiu(self):
        s = com_prova()
        j = serie.iniciar(s, R, "consumivel", itens(10), 10, 3, 4)
        serie.retirar(s, j, 15, 99)                                  # 5 retiradas
        self.assertEqual(serie.feitas(j, 0), 5)                      # o dia voltou a 0
        self.assertEqual(len(serie.cancelar(s, j, 0)), 15)           # só as 5 que não começaram, 3 itens cada

    def test_lote_no_futuro_e_reancorado_sem_perder_o_retirado(self):
        s = com_prova()
        j = serie.iniciar(s, R, "consumivel", itens(10), 100, 3, 4)
        serie.retirar(s, j, 103, 99)
        serie.reancorar(s, 5)
        self.assertEqual(serie.feitas(j, 5), 3)
        self.assertEqual(serie.feitas(j, 8), 6)

    def test_conservacao_do_material(self):
        s = com_prova()
        j = serie.iniciar(s, R, "consumivel", itens(10), 10, 3, 4)
        retiradas = len(serie.retirar(s, j, 14, 99))
        volta = len(serie.cancelar(s, j, 0))
        self.assertEqual(retiradas * 3 + volta, 30)


if __name__ == "__main__":
    unittest.main()
