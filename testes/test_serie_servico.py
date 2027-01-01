"""A fila de produção no servidor: prova ao vivo, material que sai e volta, relógio do mundo, saída que espera."""
import json
import unittest

from cardinal import serie
from cardinal.alquimia import quanto_repara
from cardinal.servico import FRASCOS_MAX, ErroDoServico, Servico

from testes.test_alquimia_servico import ING, com_ingredientes, novo, preparar_ao_vivo


def pronto_para_lote(rara=False):
    """Um jogador que já fez um óleo ao vivo (a prova) e tem ingredientes para o lote."""
    s, r, t = novo()
    com_ingredientes(s, t)
    s.concluir_alquimia(preparar_ao_vivo(s, r, t), t)
    v = s.visitantes[t]
    v.frascos.clear()
    return s, r, t, v


class TestAntesDaProva(unittest.TestCase):
    def test_sem_peca_ao_vivo_nao_ha_lote(self):
        s, r, t = novo()
        com_ingredientes(s, t, 3)
        with self.assertRaises(ErroDoServico) as e:
            s.iniciar_lote(t, "oleo_de_lamina", 3)
        self.assertIn("próprias mãos", str(e.exception))
        self.assertEqual(len(s.visitantes[t].inventario), 9)

    def test_a_peca_ao_vivo_abre_a_porta_e_ensina(self):
        s, r, t, v = pronto_para_lote()
        self.assertEqual(serie.prova(v.serie, "oleo_de_lamina"), 0)
        self.assertGreater(v.serie["maestria"]["oleo_de_lamina"], 0)
        self.assertEqual(s.fila_de_producao(t)["receitas"][0]["provada"], "normal")


class TestLote(unittest.TestCase):
    def test_o_material_sai_ao_comecar_e_nao_ha_peca_antes_do_tempo(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 4)
        q = s.iniciar_lote(t, "oleo_de_lamina", 4)
        self.assertEqual(v.inventario, [])
        self.assertEqual((q["fila"][0]["pecas"], q["fila"][0]["prontas"]), (4, 0))
        with self.assertRaises(ErroDoServico):
            s.retirar_lote(t, 0)

    def test_falta_de_material_nao_abre_nem_gasta(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 2)
        with self.assertRaises(ErroDoServico):
            s.iniciar_lote(t, "oleo_de_lamina", 3)
        self.assertEqual(len(v.inventario), 6)
        self.assertEqual(v.serie["fila"], [])

    def test_a_fila_anda_com_o_relogio_do_mundo_e_sem_ninguem(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 5)
        s.iniciar_lote(t, "oleo_de_lamina", 5)
        s.ciclo.dia += 3
        self.assertEqual(s.fila_de_producao(t)["fila"][0]["prontas"], 3)
        s.ciclo.dia += 10
        q = s.retirar_lote(t, 0)
        self.assertEqual(q["retirados"], 5)
        self.assertEqual((len(v.frascos), v.serie["fila"]), (5, []))
        for f in v.frascos:
            self.assertTrue(f["em_serie"] and not f["queimou"])
            self.assertIn(f["raridade"], ("normal",))                        # só foi provado o normal e o material é normal
        self.assertGreater(v.serie["maestria"]["oleo_de_lamina"], 1.0)

    def test_o_lote_chega_com_a_nota_media_das_pecas_ao_vivo(self):
        s, r, t, v = pronto_para_lote()
        nota = v.serie["notas"]["oleo_de_lamina"][0]
        com_ingredientes(s, t, 2)
        s.iniciar_lote(t, "oleo_de_lamina", 2)
        s.ciclo.dia += 5
        s.retirar_lote(t, 0)
        self.assertEqual({f["nota"] for f in v.frascos}, {round(nota, 1)})

    def test_so_uma_vaga_no_comeco(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 4)
        s.iniciar_lote(t, "oleo_de_lamina", 2)
        with self.assertRaises(ErroDoServico):
            s.iniciar_lote(t, "oleo_de_lamina", 2)
        self.assertEqual(len(v.inventario), 6)

    def test_tamanho_torto_e_recusado(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 2)
        for ruim in (0, -1, 31, True, "3", None, 2.5):
            with self.assertRaises(ErroDoServico):
                s.iniciar_lote(t, "oleo_de_lamina", ruim)
        for ruim in ("x", None, 3):
            with self.assertRaises(ErroDoServico):
                s.iniciar_lote(t, ruim, 2)
        self.assertEqual(len(v.inventario), 6)


class TestCancelarERetirar(unittest.TestCase):
    def test_cancelar_devolve_o_que_nao_comecou_e_o_pronto_espera(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 5)
        s.iniciar_lote(t, "oleo_de_lamina", 5)
        s.ciclo.dia += 2
        q = s.cancelar_lote(t, 0)
        self.assertEqual(q["devolvidos"], 9)
        self.assertEqual(len(v.inventario), 9)
        self.assertEqual(s.retirar_lote(t, 0)["retirados"], 2)
        self.assertEqual(v.serie["fila"], [])

    def test_cancelar_logo_devolve_tudo(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 3)
        s.iniciar_lote(t, "oleo_de_lamina", 3)
        self.assertEqual(s.cancelar_lote(t, 0)["devolvidos"], 9)
        self.assertEqual((len(v.inventario), v.serie["fila"]), (9, []))

    def test_mochila_de_frascos_cheia_faz_o_pronto_esperar_sem_perder(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 4)
        s.iniciar_lote(t, "oleo_de_lamina", 4)
        s.ciclo.dia += 10
        v.frascos = [{"id": 100 + i, "produto": "oleo", "nota": 50.0, "queimou": False, "receita": "oleo_de_lamina"} for i in range(FRASCOS_MAX - 1)]
        self.assertEqual(s.retirar_lote(t, 0)["retirados"], 1)
        with self.assertRaises(ErroDoServico):
            s.retirar_lote(t, 0)
        self.assertEqual(s.fila_de_producao(t)["fila"][0]["prontas"], 3)
        v.frascos.clear()
        self.assertEqual(s.retirar_lote(t, 0)["retirados"], 3)

    def test_lote_que_nao_existe_e_recusado(self):
        s, r, t, v = pronto_para_lote()
        for ruim in (0, 1, -1, True, "0", None):
            with self.assertRaises(ErroDoServico):
                s.retirar_lote(t, ruim)
            with self.assertRaises(ErroDoServico):
                s.cancelar_lote(t, ruim)


class TestRaridadeNoJogo(unittest.TestCase):
    def test_o_frasco_ao_vivo_leva_a_raridade_do_que_gastou_ate_o_teto_da_classe(self):
        for preset, esperado in (("guerreiro", "incomum"), ("aprendiz", "normal")):          # classe rara alcança a incomum; a normal não
            s, r, t = novo()
            t = s.novo_visitante(preset)
            t = t["token"] if isinstance(t, dict) else t
            s.visitantes[t].inventario += [(i, "incomum") for i in ING]
            fim = s.concluir_alquimia(preparar_ao_vivo(s, r, t), t)
            self.assertEqual(fim["raridade"], esperado, preset)

    def test_com_prova_e_maestria_o_lote_traz_raridade_maior(self):
        s, r, t = novo()
        t = s.novo_visitante("guerreiro")
        t = t["token"] if isinstance(t, dict) else t
        v = s.visitantes[t]                                           # classe rara: o teto é a rara
        v.serie["provas"]["oleo_de_lamina"] = 2
        v.serie["maestria"]["oleo_de_lamina"] = serie.DOMINIO[2] + 1
        v.serie["notas"]["oleo_de_lamina"] = [90.0]
        v.inventario += [(i, "rara") for i in ING] * 6
        s.iniciar_lote(t, "oleo_de_lamina", 6)
        s.ciclo.dia += 10
        s.retirar_lote(t, 0)
        self.assertEqual({f["raridade"] for f in v.frascos}, {"rara"})        # dominada, com material raro e classe rara: garantida

    def test_classe_normal_limita_o_lote_mesmo_com_tudo_dominado(self):
        s, r, t = novo()
        v = s.visitantes[t]                                           # aprendiz: teto normal
        v.serie["provas"]["oleo_de_lamina"] = 4
        v.serie["maestria"]["oleo_de_lamina"] = 1000.0
        v.serie["notas"]["oleo_de_lamina"] = [90.0]
        v.inventario += [(i, "lendaria") for i in ING] * 4
        s.iniciar_lote(t, "oleo_de_lamina", 4)
        s.ciclo.dia += 10
        s.retirar_lote(t, 0)
        self.assertEqual({f["raridade"] for f in v.frascos}, {"normal"})

    def test_o_oleo_de_raridade_maior_devolve_um_pouco_mais(self):
        self.assertGreater(quanto_repara(80.0, False, 3), quanto_repara(80.0, False, 0))

    def test_frasco_de_antes_ganha_raridade_normal(self):
        s, r, t = novo()
        registro = s._registro(s.visitantes[t], s.mundo_id)
        registro["frascos"] = [{"id": 1, "produto": "oleo", "nota": 70.0, "queimou": False}, {"id": 2, "produto": "oleo", "nota": 70.0, "queimou": False, "raridade": "x"}]
        self.assertEqual([f["raridade"] for f in s._do_registro(t, registro).frascos], ["normal", "normal"])


class TestPersistencia(unittest.TestCase):
    def test_a_fila_sobrevive_a_salvar_e_voltar_e_a_peca_e_a_mesma(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 4)
        s.iniciar_lote(t, "oleo_de_lamina", 4)
        antes = [p["raridade"] for p in serie.prontas(v.serie["fila"][0], s.ciclo.dia + 9)]
        import json
        registro = json.loads(json.dumps(s._registro(v, s.mundo_id)))
        volta = s._do_registro(t, registro)
        self.assertEqual(volta.serie, v.serie)
        self.assertEqual([p["raridade"] for p in serie.prontas(volta.serie["fila"][0], s.ciclo.dia + 9)], antes)

    def test_registro_de_antes_sem_serie_nao_quebra(self):
        s, r, t = novo()
        registro = s._registro(s.visitantes[t], s.mundo_id)
        registro.pop("serie")
        self.assertEqual(s._do_registro(t, registro).serie, serie.nova())
        registro["serie"] = "lixo"
        self.assertEqual(s._do_registro(t, registro).serie, serie.nova())

    def test_lote_torto_no_registro_devolve_o_material_e_nao_derruba(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 3)
        s.iniciar_lote(t, "oleo_de_lamina", 3)
        registro = json.loads(json.dumps(s._registro(v, s.mundo_id)))
        registro["serie"]["fila"][0]["nota"] = float("nan")
        registro["inventario"] = []
        volta = s._do_registro(t, registro)
        self.assertEqual((volta.serie["fila"], len(volta.inventario)), ([], 9))

    def test_mundo_refeito_nao_deixa_o_lote_parado_nem_duplica_material(self):
        s, r, t, v = pronto_para_lote()
        com_ingredientes(s, t, 10)
        s.iniciar_lote(t, "oleo_de_lamina", 10)
        s.ciclo.dia += 5
        s.retirar_lote(t, 0)
        antes = len(v.inventario) + 3 * len(v.frascos)
        s.ciclo.dia = 0                                               # o mundo foi refeito
        q = s.fila_de_producao(t)
        self.assertLessEqual(q["fila"][0]["falta_dias"], 5)
        s.cancelar_lote(t, 0)
        self.assertEqual(len(v.inventario), 30 - 3 * 5)               # voltaram só as 5 peças que não saíram


if __name__ == "__main__":
    unittest.main()
