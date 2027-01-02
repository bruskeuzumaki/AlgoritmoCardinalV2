"""As qualidades na tela: o que a pessoa conhece, e nunca quantas existem. A ficha de receita que todo ofício usa, com as chances verdadeiras do lote."""
import json
import random
import unittest

from cardinal import masmorra, minerio, oficio, serie
from cardinal.raridade import NA_TELA, RARIDADES
from cardinal.servico import Servico

from testes.test_alquimia_servico import ING, com_ingredientes, novo
from testes.test_serie_servico import pronto_para_lote

OLEO = "oleo_de_lamina"


def ficha(s, t, receita=OLEO):
    return next(x for x in s.fila_de_producao(t)["receitas"] if x["id"] == receita)


class TestChances(unittest.TestCase):
    def _sorteado(self, categoria, m, prova, materiais, classe, vezes=40000):
        rng, conta = random.Random(7), [0] * len(RARIDADES)
        for i in range(vezes):
            conta[serie.sortear(rng, categoria, m, prova, materiais[i % len(materiais)], classe)] += 1
        return [100.0 * c / vezes for c in conta]

    def test_a_conta_da_tela_e_a_do_sorteio(self):
        for categoria in serie.CATEGORIAS:
            for m, prova, materiais, classe in ((2.0, 1, [1], 1), (4.0, 1, [4], 4), (6.0, 2, [2], 2), (9.0, 2, [0, 2], 2), (40.0, 3, [3], 4), (0.0, 0, [0], 0)):
                s = serie.nova()
                s["provas"]["x"], s["maestria"]["x"] = prova, m
                partes = serie.chances(s, "x", categoria, materiais, classe)
                self.assertEqual(sum(partes), 100)
                saiu = self._sorteado(categoria, m, prova, materiais, classe)
                for k, p in enumerate(saiu):
                    self.assertAlmostEqual(partes[k] if k < len(partes) else 0, p, delta=2.0, msg=f"{categoria} {m} {RARIDADES[k]}")

    def test_nada_acima_do_que_pode_sair(self):
        s = serie.nova()
        self.assertEqual(serie.chances(s, "x", "consumivel", [0], 4), [])                 # nunca fez: nada a prometer
        s["provas"]["x"], s["maestria"]["x"] = 2, 5.0
        self.assertEqual(serie.chances(s, "x", "consumivel", [0], 4), [100])              # material comum
        self.assertEqual(len(serie.chances(s, "x", "consumivel", [4], 1)), 2)            # a classe segura no incomum
        self.assertEqual(len(serie.chances(s, "x", "consumivel", [4], 4)), 3)            # a prova segura no raro


class TestFichaDaReceita(unittest.TestCase):
    def test_quem_nunca_fez_ve_o_que_falta_e_nenhuma_chance(self):
        s, r, t = novo()
        com_ingredientes(s, t, 1)
        s.visitantes[t].inventario.pop()
        x = ficha(s, t)
        self.assertEqual((x["maestria"]["raridade"], x["maestria"]["dito"]), ("", ""))
        self.assertTrue(x["lote"]["fechado"])
        self.assertEqual(x["lote"]["chances"], [])
        self.assertEqual(sorted(m["tem"] for m in x["materiais"]), [0, 1, 1])
        self.assertTrue(all(m["onde"] for m in x["materiais"]))

    def test_so_as_qualidades_que_a_pessoa_conhece_aparecem(self):
        s, r, t, v = pronto_para_lote()
        x = ficha(s, t)
        self.assertEqual(x["maestria"]["dito"], "Comum")
        self.assertEqual([p["dito"] for p in x["lote"]["chances"][0]["partes"]], ["Comum"])
        dito = json.dumps(s.fila_de_producao(t), ensure_ascii=False)
        for acima in RARIDADES[1:]:
            self.assertNotIn(f'"{acima}"', dito)
            self.assertNotIn(NA_TELA[acima], dito)

    def test_as_chances_mudam_quando_o_material_simples_acaba(self):
        s, r, t, v = pronto_para_lote()
        v.serie["provas"][OLEO], v.serie["maestria"][OLEO] = 1, 4.0
        s._teto = lambda _: "incomum"
        v.inventario = [(i, "normal") for i in ING] + [(i, "incomum") for i in ING]
        c = ficha(s, t)["lote"]["chances"]
        self.assertEqual([(f["ate"], len(f["partes"])) for f in c], [(1, 1), (2, 2)])
        self.assertEqual([sum(p["em_cem"] for p in f["partes"]) for f in c], [100, 100])

    def test_a_forja_usa_a_mesma_ficha(self):
        s, r, t, v = pronto_para_lote()
        v.inventario = [(minerio.MATERIAL, "normal")] * minerio.custo("faca")
        x = ficha(s, t, "faca")
        self.assertEqual(set(x) & {"maestria", "materiais", "lote"}, {"maestria", "materiais", "lote"})
        self.assertEqual(x["materiais"], [{"id": "ferro_bruto", "nome": x["materiais"][0]["nome"], "pede": minerio.custo("faca"), "tem": minerio.custo("faca"), "onde": "do veio e dos javalis"}])
        self.assertTrue(all("maestria" in q for q in s.oficina(t)["receitas"]))


class TestNinguemContaQuantasExistem(unittest.TestCase):
    def test_as_listas_so_tem_o_que_a_pessoa_conhece_e_vender_nao_faz_esquecer(self):
        s, r, t = novo()
        v = s.visitantes[t]
        self.assertEqual(s.encomenda_ver(t)["raridades"], ["normal"])
        v.inventario.append(("presa_afiada", "rara"))
        s.perfil(t)
        v.inventario.clear()
        self.assertEqual(s.encomenda_ver(t)["raridades"], ["normal", "incomum", "rara"])

    def test_o_que_esta_a_venda_pode_ser_filtrado(self):
        s, r, t = novo()
        v = s.visitantes[t]
        self.assertEqual(s._raridades_conhecidas(v, {"epica"}), ["normal", "epica"])         # a que se vê, e não as que há no meio

    def test_quem_ja_existia_pronto_conhece_a_da_propria_classe_e_a_do_bau(self):
        s, r, t = novo()
        v = s.visitantes[t]
        v.casa["bau"].append(["presa_afiada", "incomum"])
        self.assertEqual(s._conhece(v), 1)
        v.estrada, v.preset = {}, "guerreiro"
        self.assertEqual(s._conhece(v), RARIDADES.index("rara"))

    def test_o_que_se_conhece_sobrevive_ao_salvamento(self):
        s, r, t = novo()
        v = s.visitantes[t]
        v.qualidade = 3
        registro = json.loads(json.dumps(s._registro(v, s.mundo_id)))
        self.assertEqual(s._do_registro(t, registro).qualidade, 3)
        del registro["qualidade"]                                                # quem foi salvo antes disto existir
        self.assertEqual(s._do_registro(t, registro).qualidade, 0)

    def test_o_capricho_da_mao_nao_usa_as_palavras_da_raridade(self):
        palavras = {nome.casefold() for _, nome in oficio.TIERS}
        self.assertFalse(palavras & {x.casefold() for x in NA_TELA.values()})
        self.assertEqual((oficio.dita("Comum"), oficio.dita("Rara")), ("Simples", "Ótima"))        # as peças salvas com as palavras de antes

    def test_a_tela_diz_comum(self):
        self.assertEqual(NA_TELA["normal"], "Comum")
        self.assertEqual(set(NA_TELA), set(RARIDADES))


class TestPostosDaMasmorra(unittest.TestCase):
    def test_a_caveira_e_de_elite_e_de_chefe(self):
        self.assertLess(set(masmorra.ELITES), set(masmorra.POSTOS))
        self.assertNotIn(masmorra.REI, masmorra.ELITES)


if __name__ == "__main__":
    unittest.main()
