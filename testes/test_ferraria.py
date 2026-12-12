"""Testes do simulador de ferraria. Rodar:  python3 -m unittest discover -s testes -v"""

from __future__ import annotations

import copy
import json
import math
import random
import statistics as st
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ferraria import (APRENDIZ, ETAPAS, MATERIAIS, MESTRE, NOVATO, RECEITAS, Artesao,
                               ErroDeForja, SessaoDeForja, forjar, reproduzir)
from cardinal.ferraria import fisica as F
from cardinal.ferraria.avaliacao import avaliar

FACA, ESPADA, FERRADURA = RECEITAS["faca"], RECEITAS["espada_curta"], RECEITAS["ferradura"]


def quente(receita=FACA, material="aco", T=900.0) -> SessaoDeForja:
    s = SessaoDeForja(receita, material)
    s.T = T
    return s


def media(receita, material, artesao, n=20) -> float:
    return st.mean(forjar(receita, material, artesao, random.Random(i))[0].score for i in range(n))


class TestFisica(unittest.TestCase):
    def test_trabalhabilidade_tem_forma_de_janela(self):
        self.assertEqual(0.0, F.trabalhabilidade(25))
        self.assertEqual(0.0, F.trabalhabilidade(600))
        sobe = [F.trabalhabilidade(t) for t in range(600, 1151, 50)]
        self.assertEqual(sobe, sorted(sobe))
        self.assertAlmostEqual(1.0, F.trabalhabilidade(1150))
        desce = [F.trabalhabilidade(t) for t in range(1150, 1501, 50)]
        self.assertEqual(desce, sorted(desce, reverse=True))
        self.assertTrue(all(0.0 <= F.trabalhabilidade(t) <= 1.0 for t in range(0, 2000, 25)))

    def test_cor_cresce_com_a_temperatura(self):
        indices = [F.indice_da_cor(F.cor_aparente(t)) for t in range(0, 1600, 10)]
        self.assertEqual(indices, sorted(indices))
        self.assertEqual("fria", F.cor_aparente(25))
        self.assertEqual("laranja", F.cor_aparente(1000))
        self.assertEqual("branco", F.cor_aparente(1500))

    def test_temperatura_critica(self):
        self.assertAlmostEqual(821, F.temperatura_critica(0.2), delta=1)
        self.assertGreater(F.temperatura_critica(0.2), F.temperatura_critica(0.5))
        self.assertEqual(727.0, F.temperatura_critica(0.9))  # piso

    def test_dureza_e_tenacidade_vs_carbono(self):
        durezas = [F.dureza_maxima(c / 10) for c in range(0, 9)]
        self.assertEqual(durezas, sorted(durezas))
        self.assertEqual(F.dureza_maxima(0.8), F.dureza_maxima(1.5))  # satura
        self.assertGreater(F.tenacidade_base(0.2), F.tenacidade_base(0.7))
        self.assertGreater(F.fragilidade_da_tempera(0.7), F.fragilidade_da_tempera(0.2))
        self.assertGreater(F.severidade_necessaria(0.2), F.severidade_necessaria(0.7))

    def test_aquecer_e_esfriar_sao_limitados(self):
        T = 25.0
        for _ in range(500):
            T = F.aquecer_rumo(T, 1000.0, 1.0, 0.1)
        self.assertLessEqual(T, 1000.0)
        self.assertAlmostEqual(1000.0, T, delta=0.1)
        T = 900.0
        for _ in range(2000):
            T = F.esfriar(T, 1.0, 0.015)
        self.assertGreaterEqual(T, F.T_AMBIENTE)
        self.assertAlmostEqual(F.T_AMBIENTE, T, delta=0.1)


class TestSessao(unittest.TestCase):
    def test_o_fole_limita_a_temperatura_do_fogo(self):
        s = SessaoDeForja(FACA, "ferro_bruto")
        s.aquecer(300, fole=0.5)
        self.assertLessEqual(s.T, 1000.01)
        self.assertGreater(s.T, 990)
        self.assertEqual(0.0, s.queima)

    def test_fogo_forte_demais_queima_o_ferro(self):
        s = SessaoDeForja(FACA, "ferro_bruto")
        s.aquecer(120, fole=1.0)
        self.assertGreater(s.queima, 0.15)
        self.assertLess(s.carbono, s.material.carbono)  # descarbonetou

    def test_resfriamento_ao_ar(self):
        s = quente(T=1100)
        antes = s.T
        s.esperar(30)
        self.assertLess(s.T, antes)
        s.esperar(600)
        self.assertAlmostEqual(F.T_AMBIENTE, s.T, delta=1.0)

    def test_peca_maior_esquenta_e_esfria_mais_devagar(self):
        faca, espada = SessaoDeForja(FACA, "aco"), SessaoDeForja(ESPADA, "aco")
        faca.aquecer(10, 0.7)
        espada.aquecer(10, 0.7)
        self.assertGreater(faca.T, espada.T)
        faca.T = espada.T = 1000.0
        faca.esperar(20)
        espada.esperar(20)
        self.assertLess(faca.T, espada.T)

    def test_golpe_quente_afeta_a_zona_do_golpe_mais_que_as_distantes(self):
        s = quente(T=1100)
        s.martelar(0.5 / 8 + 3 / 8, 1.0)  # centro da zona 3
        e = s.espessura
        self.assertLess(e[3], 1.0)
        self.assertLess(e[3], e[2])
        self.assertLess(e[3], e[4])
        self.assertAlmostEqual(1.0, e[7], places=6)
        self.assertAlmostEqual(1.0, e[0], places=6)

    def test_golpe_entre_duas_zonas_divide_o_efeito(self):
        s = quente(T=1100)
        s.martelar(0.5, 1.0)  # fronteira entre as zonas 3 e 4
        self.assertAlmostEqual(s.espessura[3], s.espessura[4])
        centro = quente(T=1100)
        centro.martelar(3.5 / 8, 1.0)
        self.assertLess(centro.espessura[3], s.espessura[3])

    def test_mais_forca_deforma_mais(self):
        leve, forte = quente(T=1100), quente(T=1100)
        leve.martelar(0.4, 0.2)
        forte.martelar(0.4, 1.0)
        self.assertLess(forte.espessura[3], leve.espessura[3])

    def test_espessura_tem_piso(self):
        s = quente(T=1150)
        for _ in range(400):
            s.T = 1150.0
            s.martelar(0.5, 1.0)
        self.assertGreaterEqual(min(s.espessura), 0.05)

    def test_golpe_frio_nao_deforma_e_so_machuca(self):
        s = quente(T=450)
        s.martelar(0.5, 1.0)
        self.assertEqual([1.0] * 8, s.espessura)
        self.assertEqual(1, s.golpes_frios)
        self.assertGreater(s.tensao, 0.0)
        self.assertGreater(s.fissuras, 0.0)

    def test_golpe_fraco_frio_nao_trinca(self):
        s = quente(T=450)
        s.martelar(0.5, 0.2)
        self.assertEqual(0.0, s.fissuras)

    def test_gestos_invalidos_sao_recusados(self):
        s = quente()
        for args in ((-0.1, 0.5), (1.1, 0.5), (0.5, 0.0), (0.5, 1.5), (float("nan"), 0.5),
                     (0.5, float("inf")), (True, 0.5), ("0.5", 0.5), (None, 0.5)):
            with self.assertRaises(ErroDeForja, msg=str(args)):
                s.martelar(*args)
        with self.assertRaises(ErroDeForja):
            s.aquecer(0)
        with self.assertRaises(ErroDeForja):
            s.aquecer(10_000)
        with self.assertRaises(ErroDeForja):
            s.aquecer(5, fole=2.0)
        with self.assertRaises(ErroDeForja):
            s.temperar("lava")
        self.assertEqual(0, s.golpes)  # gesto recusado não deixa rastro
        self.assertEqual([], s.log)

    def test_gestos_fora_de_hora_sao_recusados(self):
        s = quente(T=900)
        with self.assertRaises(ErroDeForja):
            s.revenir("marrom")  # antes de temperar
        with self.assertRaises(ErroDeForja):
            s.acabar(10, 0.5)  # ainda na forja
        s.temperar("oleo")
        for gesto in (lambda: s.martelar(0.5, 0.5), lambda: s.aquecer(5), lambda: s.temperar("agua"),
                      lambda: s.normalizar()):
            with self.assertRaises(ErroDeForja):
                gesto()
        s.revenir("marrom")
        with self.assertRaises(ErroDeForja):
            s.revenir("azul")  # só uma vez
        s.acabar(10, 0.5)
        with self.assertRaises(ErroDeForja):
            s.acabar(10, 0.5)

    def test_reproduzir_o_log_da_o_mesmo_item(self):
        for art in (MESTRE, NOVATO):
            item, s = forjar(ESPADA, "aco", art, random.Random(5))
            ida_e_volta = json.loads(json.dumps(s.log))  # o log é serializável
            r = reproduzir(ESPADA, "aco", ida_e_volta)
            self.assertEqual(item, r.finalizar())

    def test_reproduzir_recusa_gestos_desconhecidos(self):
        for ruim in ({"acao": "finalizar"}, {"acao": "__init__"}, {"acao": "T", "valor": 9}, {}):
            with self.assertRaises(ErroDeForja):
                reproduzir(FACA, "aco", [ruim])

    def test_reproduzir_valida_cada_gesto(self):
        with self.assertRaises(ErroDeForja):
            reproduzir(FACA, "aco", [{"acao": "martelar", "posicao": 5, "forca": 1}])

    def test_log_adulterado_nao_vira_item_melhor(self):
        item, s = forjar(FACA, "aco", NOVATO, random.Random(3))
        log = copy.deepcopy(s.log)
        for g in log:
            if g["acao"] == "acabar":
                g["precisao"] = 1.0
                g["segundos"] = 600.0
        adulterado = reproduzir(FACA, "aco", log).finalizar()
        # o servidor RECALCULA: a nota vem da física, não do que o cliente afirma
        self.assertEqual(item.golpes, adulterado.golpes)
        self.assertEqual(item.forma, adulterado.forma)


class TestTempera(unittest.TestCase):
    def test_abaixo_da_temperatura_critica_nao_endurece(self):
        s = quente(T=700)
        r = s.temperar("agua")
        self.assertEqual(0.0, r["endurecimento"])
        self.assertFalse(s.austenitizou)
        self.assertAlmostEqual(F.dureza_recozida(s.carbono), s.dureza)
        self.assertIn("tempera_fria", avaliar(s).codigos)

    def test_meio_mais_severo_endurece_mais(self):
        durezas = {}
        for meio in ("ar", "oleo", "agua"):
            s = quente(T=850)
            s.temperar(meio)
            durezas[meio] = s.dureza
        self.assertLess(durezas["ar"], durezas["oleo"])
        self.assertLessEqual(durezas["oleo"], durezas["agua"])
        self.assertLessEqual(durezas["agua"], F.dureza_maxima(0.7) + 1e-9)

    def test_aco_em_agua_trinca_se_a_peca_e_desigual_e_em_oleo_nao(self):
        perfil_desigual = [1.0, 1.0, 0.9, 0.6, 0.4, 0.25, 0.2, 0.15]
        agua, oleo = quente(T=870), quente(T=870)
        agua.espessura, oleo.espessura = list(perfil_desigual), list(perfil_desigual)
        self.assertTrue(agua.temperar("agua")["trincou"])
        self.assertFalse(oleo.temperar("oleo")["trincou"])

    def test_peca_uniforme_aguenta_mais(self):
        s = quente(T=870)
        s.espessura = [0.5] * 8
        self.assertFalse(s.temperar("agua")["trincou"])

    def test_tensao_de_martelagem_fria_aumenta_o_risco(self):
        limpa, tensa = quente(T=850, material="ferro_bruto"), quente(T=850, material="ferro_bruto")
        tensa.tensao = 0.6
        limpa.temperar("agua")
        tensa.temperar("agua")
        self.assertGreater(tensa.risco_de_tempera, limpa.risco_de_tempera)

    def test_quente_demais_cresce_o_grao_e_fragiliza(self):
        certo, quente_demais = quente(T=860), quente(T=1100)
        certo.espessura = quente_demais.espessura = [0.5] * 8
        certo.temperar("oleo")
        quente_demais.temperar("oleo")
        self.assertEqual(0.0, certo.grao)
        self.assertGreater(quente_demais.grao, 0.3)
        self.assertLess(quente_demais.tenacidade, certo.tenacidade)
        self.assertIn("grao_grosso", avaliar(quente_demais).codigos)

    def test_revenir_troca_dureza_por_tenacidade(self):
        s = quente(T=870)
        s.espessura = [0.5] * 8
        s.temperar("oleo")
        dur0, ten0, tensao0 = s.dureza, s.tenacidade, s.tensao
        s.revenir("marrom")
        self.assertLess(s.dureza, dur0)
        self.assertGreater(s.tenacidade, ten0)
        self.assertLessEqual(s.tensao, tensao0)

    def test_cor_mais_quente_reveni_mais(self):
        resultados = []
        for cor in F.CORES_DE_REVENIMENTO:
            s = quente(T=870)
            s.espessura = [0.5] * 8
            s.temperar("oleo")
            s.revenir(cor)
            resultados.append((s.dureza, s.tenacidade))
        durezas = [d for d, _ in resultados]
        tenacidades = [t for _, t in resultados]
        self.assertEqual(durezas, sorted(durezas, reverse=True))
        self.assertEqual(tenacidades, sorted(tenacidades))

    def test_revenimento_curto_faz_menos(self):
        a, b = quente(T=870), quente(T=870)
        a.espessura = b.espessura = [0.5] * 8
        a.temperar("oleo")
        b.temperar("oleo")
        a.revenir("azul", 10)
        b.revenir("azul", 60)
        self.assertGreater(a.dureza, b.dureza)

    def test_peca_trincada_vira_refugo_e_o_diagnostico_aponta_a_tempera(self):
        s = quente(T=870)
        s.espessura = [1.0, 1.0, 0.9, 0.6, 0.4, 0.25, 0.2, 0.15]
        s.temperar("agua")
        item = s.finalizar()
        self.assertTrue(item.trincou)
        self.assertEqual((0.0, "Refugo"), (item.score, item.tier))
        self.assertIn("trincou_na_tempera", item.codigos)
        self.assertEqual("temperar", item.etapa_critica())
        self.assertLess(item.valor, FACA["valor_base"] * 0.1)

    def test_normalizar_deixa_a_peca_macia_e_sem_tensao(self):
        s = quente(T=1000)
        s.tensao = 0.5
        s.normalizar()
        self.assertAlmostEqual(F.dureza_recozida(s.carbono), s.dureza)
        self.assertLess(s.tensao, 0.5)
        self.assertEqual("fria", s.fase)


class TestAvaliacao(unittest.TestCase):
    def peca_boa(self, receita=ESPADA, material="aco"):
        s = SessaoDeForja(receita, material)
        s.espessura = list(receita["perfil_alvo"])
        s.T = 880.0
        s.temperar("oleo")
        s.revenir("azul")  # espadas: revenimento azul, de mola
        s.acabar(receita["tempo_acabamento"], 1.0)
        return s

    def test_peca_perfeita_tem_nota_alta(self):
        item = self.peca_boa().finalizar()
        self.assertGreater(item.score, 80)
        self.assertEqual([], [d for d in item.defeitos if d["gravidade"] > 0])
        self.assertIsNone(item.etapa_critica())

    def test_peca_sem_forjar_tem_forma_ruim(self):
        s = SessaoDeForja(ESPADA, "aco")
        s.T = 880.0
        s.temperar("oleo")
        item = s.finalizar()
        self.assertLess(item.forma, 0.2)
        self.assertIn("forma_irregular", item.codigos)

    def test_material_escala_a_nota_sem_apagar_a_habilidade(self):
        notas = {m: self.peca_boa(ESPADA, m).finalizar().score for m in MATERIAIS}
        self.assertLess(notas["ferro_bruto"], notas["ferro_refinado"])
        self.assertLess(notas["ferro_refinado"], notas["aco"])
        # e o mestre com ferro ainda bate o novato com ferro
        self.assertGreater(media(ESPADA, "ferro_bruto", MESTRE, 8), media(ESPADA, "ferro_bruto", NOVATO, 8))

    def test_falta_de_metal_pesa_mais_que_excesso(self):
        alvo = ESPADA["perfil_alvo"]
        fino, grosso = self.peca_boa(), self.peca_boa()
        fino.espessura = [a - 0.1 for a in alvo]
        grosso.espessura = [a + 0.1 for a in alvo]
        self.assertLess(fino.finalizar().forma, grosso.finalizar().forma)
        self.assertIn("perfil_fino_demais", avaliar(fino).codigos)

    def test_valor_cresce_com_a_nota(self):
        bom = self.peca_boa().finalizar()
        mediano = self.peca_boa(material="ferro_bruto").finalizar()
        self.assertGreater(bom.valor, mediano.valor)

    def test_ferro_consumido_vem_da_receita(self):
        item = self.peca_boa().finalizar()
        self.assertAlmostEqual(ESPADA["massa_kg"] * 1.25, item.ferro_consumido)

    def test_diagnostico_martelagem_fria_e_queima(self):
        s = quente(T=450)
        for _ in range(10):
            s.T = 450.0
            s.martelar(0.5, 0.8)
        s.normalizar()
        item = s.finalizar()
        self.assertIn("martelagem_fria", item.codigos)
        q = SessaoDeForja(FACA, "ferro_bruto")
        q.aquecer(120, 1.0)
        q.normalizar()
        self.assertIn("queimado", q.finalizar().codigos)
        self.assertIn("aquecer", [d["etapa"] for d in q.finalizar().defeitos])

    def test_receita_que_pede_tempera_penaliza_quem_so_normalizou(self):
        s = SessaoDeForja(FACA, "aco")
        s.espessura = list(FACA["perfil_alvo"])
        s.normalizar()
        s.acabar(45, 1.0)
        self.assertIn("sem_tempera", s.finalizar().codigos)

    def test_etapas_dos_defeitos_sao_do_vocabulario_do_funil(self):
        for art in (NOVATO, APRENDIZ):
            for i in range(15):
                item, _ = forjar(FACA, "aco", art, random.Random(i))
                for d in item.defeitos:
                    self.assertIn(d["etapa"], ETAPAS)
                self.assertIn(item.etapa_critica(), ETAPAS + (None,))

    def test_nota_fica_entre_0_e_100(self):
        for art in (MESTRE, APRENDIZ, NOVATO):
            for i in range(10):
                self.assertTrue(0.0 <= forjar(ESPADA, "aco", art, random.Random(i))[0].score <= 100.0)


class TestArtesaos(unittest.TestCase):
    def test_habilidade_importa_em_todas_as_receitas_e_materiais(self):
        for receita in (FERRADURA, FACA, ESPADA):
            for material in ("ferro_bruto", "ferro_refinado", "aco"):
                m, a, n = (media(receita, material, art) for art in (MESTRE, APRENDIZ, NOVATO))
                self.assertGreater(m, a, (receita["id"], material))
                self.assertGreater(a, n, (receita["id"], material))

    def test_material_melhor_eleva_o_resultado_do_mestre(self):
        for receita in (FACA, ESPADA):
            ferro, refinado, aco = (media(receita, m, MESTRE) for m in ("ferro_bruto", "ferro_refinado", "aco"))
            self.assertLess(ferro, refinado)
            self.assertLess(refinado, aco)

    def test_aco_e_alto_risco_e_alto_retorno(self):
        """Quem não domina a têmpera trinca o aço; o mestre, não."""
        trincas = {}
        for art in (MESTRE, NOVATO):
            trincas[art.nome] = sum(forjar(ESPADA, "aco", art, random.Random(i))[0].trincou for i in range(40))
        self.assertEqual(0, trincas["mestre"])
        self.assertGreaterEqual(trincas["novato"], 5)
        # e no ferro (pouco carbono) o novato quase não trinca
        ferro = sum(forjar(ESPADA, "ferro_bruto", NOVATO, random.Random(i))[0].trincou for i in range(40))
        self.assertLess(ferro, trincas["novato"])

    def test_receita_facil_perdoa_mais_que_a_dificil(self):
        self.assertGreater(media(FERRADURA, "ferro_refinado", NOVATO), media(ESPADA, "ferro_refinado", NOVATO))

    def test_determinismo(self):
        a, sa = forjar(ESPADA, "aco", APRENDIZ, random.Random(11))
        b, sb = forjar(ESPADA, "aco", APRENDIZ, random.Random(11))
        self.assertEqual(a, b)
        self.assertEqual(sa.log, sb.log)
        c, _ = forjar(ESPADA, "aco", APRENDIZ, random.Random(12))
        self.assertNotEqual(a, c)

    def test_o_artesao_para_antes_do_limite_de_golpes(self):
        for art in (MESTRE, NOVATO):
            item, s = forjar(ESPADA, "aco", art, random.Random(2), max_golpes=300)
            self.assertLessEqual(s.golpes, 300)

    def test_o_limite_de_golpes_e_respeitado(self):
        _, s = forjar(ESPADA, "aco", MESTRE, random.Random(1), max_golpes=10)
        self.assertLessEqual(s.golpes, 10)

    def test_sortear_gera_atributos_validos(self):
        rng = random.Random(1)
        for _ in range(50):
            a = Artesao.sortear("x", rng)
            for v in (a.leitura_de_cor, a.precisao, a.controle_de_forca, a.paciencia, a.conhecimento, a.dedicacao):
                self.assertTrue(0.05 <= v <= 0.99)

    def test_mestre_le_a_cor_e_o_novato_erra(self):
        """O novato erra a cor com frequência; o mestre quase nunca (mesma peça, mesma temperatura)."""
        from cardinal.ferraria.artesaos import _perceber
        s = quente(T=1000)
        rng = random.Random(0)
        acertos = {a.nome: sum(_perceber(s, a, rng) == "laranja" for _ in range(500)) for a in (MESTRE, NOVATO)}
        self.assertGreater(acertos["mestre"], acertos["novato"] + 100)


if __name__ == "__main__":
    unittest.main()
