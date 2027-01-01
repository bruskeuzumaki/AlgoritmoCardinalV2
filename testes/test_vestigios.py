"""Vestígios, diário, falas da Mestra e o eco da forja: textos no tom da história e regras conferidas no servidor."""

import math
import re
import unittest

from cardinal import historia as h
from cardinal import mapa
from cardinal import vestigios as ve
from cardinal.rumores import NOMES
from cardinal.masmorra import CHEGADA, terreno_da_planta
from cardinal.servico import ErroDoServico, Servico
from cardinal.terreno import da_zona
from cardinal.zona_viva import INICIO_DO_JOGADOR
from testes.test_zona_viva import _Relogio

ORDEM = ["lampiao", "viga", "argola", "coluna", "martelada", "soleira"]


class TestTextos(unittest.TestCase):
    def test_sem_numeros_e_sem_entregar_o_misterio(self):
        textos = [h.MESTRA_PRIMEIRA, h.MESTRA_CHEIA, *h.MESTRA_PRONTO, *h.MESTRA_DIAS, *h.FORJA_TRINCOU, *h.FORJA_SIMPLES, *h.FORJA_BOA,
                  ve.REVELACAO, ve.SEM_PALPITE] + [t for v in ve.VESTIGIOS for t in (v.nome, v.texto, v.palpite)]
        for t in textos:
            self.assertIsNone(re.search(r"\d", t), t)
            for p in ("juramentado", "trinco", "porta", "velkar", "faísca", "velandro"):
                self.assertNotIn(p, t.lower(), t)

    def test_fala_muda_com_a_situacao_e_nao_ao_reabrir(self):
        self.assertEqual(h.fala_da_mestra(9, True, False, 0), h.MESTRA_PRIMEIRA)
        self.assertIn(h.fala_da_mestra(9, False, True, 30), h.MESTRA_PRONTO)
        self.assertEqual(h.fala_da_mestra(9, False, False, 30), h.MESTRA_CHEIA)
        self.assertEqual(h.fala_da_mestra(9, False, False, 1), h.fala_da_mestra(9, False, False, 2))
        self.assertEqual(len({h.fala_da_mestra(d, False, False, 0) for d in range(30)}), len(h.MESTRA_DIAS))

    def test_eco_da_forja(self):
        self.assertIn(h.eco_da_forja(0, True, 3)[0], h.FORJA_TRINCOU)
        self.assertFalse(any(h.eco_da_forja(40, False, i)[1] for i in range(6)))
        self.assertTrue(any(h.eco_da_forja(90, False, i)[1] for i in range(6)))

    def test_reconhece_a_batida(self):
        for b in h.BATIDA:
            self.assertTrue(h.e_batida(b.replace("{lugar}", NOMES.get("dungeon", "dungeon"))))
        self.assertFalse(any(h.e_batida(t) for t in h.POVO + h.PROIBIDA))


class TestLugares(unittest.TestCase):
    def test_da_para_chegar_a_pe_em_todos(self):
        for v in ve.VESTIGIOS:
            t, inicio = (terreno_da_planta(), CHEGADA) if v.zona == "dungeon" else (da_zona(v.zona), INICIO_DO_JOGADOR)
            if v.zona != "dungeon" and math.dist(inicio, v.pos) > 120:          # longe da vila: do campo de caça mais perto, a que a estrada leva
                inicio = t.livre_perto(min((r.centro for r in mapa.REGIOES[v.zona]), key=lambda c: math.dist(c, v.pos)), 6.0)
            p = t.livre_perto(v.pos, ve.ALCANCE - 0.5)
            self.assertIsNotNone(p, v.id)
            self.assertIsNotNone(t.caminho(inicio, p), v.id)

    def test_so_a_soleira_fecha_a_frase_e_so_com_todas(self):
        vistos = []
        r = ve.examinar("soleira", "campo_aberto", (6, 76), vistos)
        self.assertEqual((r["batidas"], vistos), (0, ["soleira"]))
        self.assertNotIn("revelacao", r)
        for vid in ORDEM[:5]:
            self.assertEqual(ve.examinar(vid, "campo_aberto", ve._de(vid).pos, vistos)["batidas"], 0)
        self.assertTrue(ve.diario(vistos)["completo"])
        self.assertEqual(ve.examinar("soleira", "campo_aberto", (6, 76), vistos)["batidas"], 3)

    def test_diario_so_tem_o_que_foi_visto(self):
        d = ve.diario(["argola"])
        self.assertEqual([p["palavra"] for p in d["palavras"]], ["ANDRO"])
        self.assertEqual(len(d["vestigios"]), 1)
        self.assertFalse(d["completo"])


class TestNoServidor(unittest.TestCase):
    def setUp(self):
        self.rel = _Relogio()
        self.s = Servico(semente=3, dias=2, relogio=self.rel, n_jogadores=8)
        self.tk = self.s.novo_visitante("guerreiro")["token"]
        self.z = self.s.entrar_na_zona(self.tk, "campo_aberto")
        self.j = self.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[self.z["id"]]

    def test_so_de_perto_e_fica_no_diario(self):
        zid = self.z["zona_viva"]
        with self.assertRaises(ErroDoServico):
            self.s.examinar(zid, self.tk, "argola")                       # longe
        with self.assertRaises(ErroDoServico):
            self.s.examinar(zid, self.tk, None)
        self.assertEqual(self.z["retrato"]["vestigios"], [])                # nem conta que existe
        self.j.pos = self.j.desejado = (-1.2, 70.0)
        r = self.s.entradas_da_zona(zid, self.tk, [])
        self.assertTrue(next(v for v in r["vestigios"] if v["id"] == "argola")["ao_alcance"])
        a = self.s.examinar(zid, self.tk, "argola")
        self.assertTrue(a["novo"])
        self.assertFalse(self.s.examinar(zid, self.tk, "argola")["novo"])
        self.assertEqual(len(self.s.perfil(self.tk)["diario"]["vestigios"]), 1)

    def test_o_diario_e_salvo_com_o_personagem(self):
        v = self.s.visitantes[self.tk]
        v.vestigios.append("viga")
        self.assertEqual(self.s._do_registro("x", self.s._registro(v, "m")).vestigios, ["viga"])
        antigo = self.s._registro(v, "m")
        del antigo["vestigios"]                                             # personagem de antes desta versão
        self.assertEqual(self.s._do_registro("y", antigo).vestigios, [])


if __name__ == "__main__":
    unittest.main()
