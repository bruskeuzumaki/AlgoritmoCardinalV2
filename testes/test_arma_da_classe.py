"""Cada caminho empunha a sua arma: lâmina para quem luta com espada, cajado para o Mago, arco para o Caçador, sino para a Sacerdotisa."""
import random
import unittest
from types import SimpleNamespace

from cardinal import guardiao, jornada, minerio, obras
from cardinal.caminhos import CAMINHOS
from cardinal.combate_gestos import Combatente
from cardinal.ferraria import MESTRE, RECEITAS, forjar
from cardinal.servico import ErroDoServico, Servico
from cardinal.silencio import Silencio
from cardinal.zona_viva import ZonaViva
from testes.test_obras import crua


class TestArmaDaClasse(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: 0.0)

    def _com_lamina(self, preset):
        t = self.s.novo_visitante(preset)["token"]
        self.s.visitantes[t].obras.append(obras.completar(crua(), "rara"))
        return t, self.s.visitantes[t]

    def test_quem_luta_com_espada_empunha(self):
        for preset in ("guerreiro", "guardiao"):
            t, v = self._com_lamina(preset)
            p = self.s.empunhar(t, 1)
            self.assertTrue(p["armas"][0]["na_mao"], preset)
            self.assertEqual(p["armas"][0]["porque_nao"], "")
            self.assertGreater(p["armas"][0]["ganho"], 0.0)

    def test_quem_luta_com_outra_arma_recebe_o_motivo(self):
        for preset, arma in (("mago", "o cajado"), ("cacador", "o arco"), ("sacerdotisa", "o sino")):
            t, v = self._com_lamina(preset)
            with self.assertRaisesRegex(ErroDoServico, arma):
                self.s.empunhar(t, 1)
            self.assertEqual(v.empunhada, 0)

    def test_a_lista_diz_que_nao_serve_e_nao_da_poder(self):
        t, v = self._com_lamina("mago")
        arma = self.s.perfil(t)["armas"][0]
        self.assertIn("cajado", arma["porque_nao"])
        self.assertEqual(arma["ganho"], 0.0)
        self.assertFalse(arma["na_mao"])

    def test_lamina_ja_na_mao_de_um_mago_antigo_nao_conta(self):
        t, v = self._com_lamina("mago")
        antes = v.combatente.poder
        v.empunhada = 1                                              # salvo de antes da regra
        self.s._mostrar_arma(v)
        self.assertEqual((v.combatente.poder, v.combatente.fio), (antes, 1.0))
        self.assertIsNone(self.s._na_mao(v))
        self.assertFalse(self.s.perfil(t)["armas"][0]["na_mao"])

    def test_cada_caminho_empunha_a_sua_e_so_ela(self):
        for preset, receita in (("mago", "cajado"), ("cacador", "arco"), ("sacerdotisa", "sino")):
            t = self.s.novo_visitante(preset)["token"]
            v = self.s.visitantes[t]
            v.obras.append(obras.completar({**crua(receita=receita), "titulo": RECEITAS[receita]["titulo"]}, "rara"))
            p = self.s.empunhar(t, 1)
            self.assertTrue(p["armas"][0]["na_mao"], preset)
            self.assertTrue(p["armas"][0]["nome"].startswith(RECEITAS[receita]["titulo"] + " d"), p["armas"][0]["nome"])
            self.assertGreater(v.combatente.fio, 2.0)
            self.assertEqual(v.combatente.tecnica, 0.0)                    # nas lutas da regra velha, nada mudou para eles
            g = self.s.novo_visitante("guerreiro")["token"]
            self.s.visitantes[g].obras.append(dict(v.obras[0]))
            with self.assertRaisesRegex(ErroDoServico, "luta com a espada"):
                self.s.empunhar(g, 1)

    def test_so_a_lamina_aparece_na_mao_por_ora(self):
        t = self.s.novo_visitante("mago")["token"]
        v = self.s.visitantes[t]
        v.obras.append(obras.completar({**crua(receita="cajado"), "titulo": "Cajado"}, "rara"))
        e = self.s.entrar_na_zona(t, "campo_aberto")
        self.s.empunhar(t, 1)
        self.assertEqual(self.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[v.pid].arma, "")
        self.assertTrue(e["zona_viva"])

    def test_a_forja_faz_as_tres_e_cobra_ferro(self):
        for r in ("cajado", "arco", "sino"):
            self.assertIn(r, minerio.CUSTO_DA_PECA)
            self.assertIn(r, jornada.LAMINAS)
            self.assertGreaterEqual(forjar(RECEITAS[r], "aco", MESTRE, random.Random(1))[0].score, 85.0)
        self.assertEqual({CAMINHOS[c].na_mao for c in CAMINHOS} - set(obras.ARMA_DE.values()), set())       # caminho novo pede a sua receita

    def test_guardar_continua_valendo_para_todos(self):
        t, v = self._com_lamina("mago")
        self.assertIsNotNone(self.s.empunhar(t, 0))


class TestComplemento(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: 0.0)
        self.t = self.s.novo_visitante("guerreiro")["token"]
        self.v = self.s.visitantes[self.t]
        self.o = obras.completar(crua(), "normal")
        self.v.obras.append(self.o)

    def test_prende_gasta_metade_e_sai_inteiro(self):
        with self.assertRaises(ErroDoServico):
            self.s.prender(self.t, 1, "couro_da_loba")                        # não está na mochila
        self.v.inventario.append(("couro_da_loba", "incomum"))
        self.assertTrue(self.s.prender(self.t, 1, "couro_da_loba")["armas"][0]["complemento"])
        self.assertEqual(self.v.inventario, [])
        obras.desgastar(self.o)
        com = 1.0 - self.o["durabilidade"]
        self.s.prender(self.t, 1, "")
        self.assertEqual(self.v.inventario, [("couro_da_loba", "incomum")])
        self.o["durabilidade"] = 1.0
        obras.desgastar(self.o)
        self.assertAlmostEqual(com, (1.0 - self.o["durabilidade"]) / 2, places=3)
        with self.assertRaises(ErroDoServico):
            self.s.prender(self.t, 1, "")

    def test_entrada_torta_nao_mexe_em_nada(self):
        self.v.inventario += [("pele_de_lobo", "normal"), ("couro_da_loba", "incomum")]
        antes = list(self.v.inventario)
        for obra, material in ((1, "pele_de_lobo"), (9, "couro_da_loba"), (True, "couro_da_loba"), ("1", "couro_da_loba"), (1, None), (1, ["x"]), (1, 3)):
            with self.assertRaises(ErroDoServico):
                self.s.prender(self.t, obra, material)
        self.o["trincou"] = True
        with self.assertRaises(ErroDoServico):
            self.s.prender(self.t, 1, "couro_da_loba")
        self.assertEqual((self.v.inventario, self.o["complemento"]), (antes, None))

    def test_prender_de_novo_devolve_o_que_estava(self):
        self.v.inventario += [("couro_da_loba", "incomum")] * 2
        self.s.prender(self.t, 1, "couro_da_loba")
        self.s.prender(self.t, 1, "couro_da_loba")
        self.assertEqual(self.v.inventario, [("couro_da_loba", "incomum")])

    def test_nao_se_leiloa_nem_vira_elo_com_o_complemento_preso(self):
        self.v.inventario.append(("couro_da_loba", "incomum"))
        self.o["autor"] = self.v.pid
        self.s.prender(self.t, 1, "couro_da_loba")
        with self.assertRaisesRegex(ErroDoServico, "remova antes"):
            self.s.leilao_anunciar(self.t, 1, 1)
        with self.assertRaisesRegex(guardiao.ErroDaPedreira, "remova antes"):
            self.assertEqual(guardiao.servem_de_elo([self.o], 0), [])
            guardiao.por_elo(guardiao.novo(), self.v.pid, self.o, 0)

    def test_obra_antiga_sem_o_campo_continua_valendo(self):
        velha = obras.completar(crua(id=2), "normal")
        velha.pop("complemento")
        self.assertEqual(obras.parte_do_desgaste(velha), 1.0)
        self.assertIsNone(obras.completar(velha, "normal")["complemento"])


class TestOficina(unittest.TestCase):
    """A tela da forja antes do fogo (31/12/2026)."""
    def setUp(self):
        self.agora = 0.0
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: self.agora)

    def _de(self, preset, ferro=4):
        t = self.s.novo_visitante(preset)["token"]
        v = self.s.visitantes[t]
        v.inventario += [("ferro_bruto", "normal")] * ferro
        return t, v

    def test_a_arma_da_pessoa_vem_primeiro_e_so_ela_tem_conta_de_luta(self):
        for preset, suas in (("guerreiro", ["faca", "espada_curta"]), ("mago", ["cajado"]), ("cacador", ["arco"]), ("sacerdotisa", ["sino"])):
            t, _ = self._de(preset)
            r = self.s.oficina(t)["receitas"]
            self.assertEqual([x["id"] for x in r if x["grupo"] == "sua"], suas)
            self.assertEqual([x["id"] for x in r[:len(suas)]], suas)
            self.assertEqual({x["id"] for x in r}, set(minerio.CUSTO_DA_PECA))
            for x in r:
                self.assertEqual(["dano_de" in m for m in x["metais"]], [x["grupo"] == "sua"] * 3, x["id"])
                self.assertEqual(bool(x["fora"]), x["grupo"] != "sua")
                self.assertTrue(x["texto"] and x["cuidado"])

    def test_o_que_falta_diz_onde_buscar(self):
        t, v = self._de("guerreiro", 3)
        espada = next(x for x in self.s.oficina(t)["receitas"] if x["id"] == "espada_curta")
        bruto, refinado, _ = espada["metais"]
        self.assertFalse(espada["da"])
        self.assertEqual((bruto["pede"], bruto["tem"]), (4, 3))
        self.assertIn("veio", bruto["falta"])
        self.assertIn("depois de 3 peças forjadas", refinado["falta"])
        v.obras += [obras.completar(crua(id=i), "normal") | {"autor": v.pid} for i in range(1, 4)]
        espada = next(x for x in self.s.oficina(t)["receitas"] if x["id"] == "espada_curta")
        self.assertIn("Fundição", espada["metais"][1]["falta"])
        v.inventario.append(("ferro_bruto", "normal"))
        self.assertTrue(next(x for x in self.s.oficina(t)["receitas"] if x["id"] == "espada_curta")["da"])

    def test_metal_melhor_da_mais_dano_e_a_equipada_entra_na_conta(self):
        t, v = self._de("aprendiz")
        def metais():
            return next(x for x in self.s.oficina(t)["receitas"] if x["id"] == "espada_curta")["metais"]
        nua = metais()
        self.assertEqual(sorted(m["dano_de"] for m in nua), [m["dano_de"] for m in nua])
        self.assertTrue(all(0 < m["mais_de"] <= m["mais_ate"] for m in nua))
        v.obras.append(obras.completar(crua(nota=90), "normal"))
        self.s.empunhar(t, 1)
        r, armada = self.s.oficina(t), metais()
        self.assertEqual([m["dano_de"] for m in armada], [m["dano_de"] for m in nua])      # a peça nova é a mesma; o que muda é a comparação
        self.assertLess(armada[0]["mais_ate"], 0)
        self.assertEqual(armada[0]["dano_de"] - r["atual"]["dano"], armada[0]["mais_de"])
        self.assertEqual(self.s.perfil(t)["armas"][0]["dano"], r["atual"]["dano"])

    def test_a_tela_nao_diz_quantos_golpes_o_bicho_aguenta(self):
        t, _ = self._de("guerreiro")
        self.assertNotRegex(str(self.s.oficina(t)).lower(), r"lobo|javali|golem|golpes")

    def test_a_mochila_de_teste_traz_os_tres_metais(self):
        self.s.mochila_de_teste = True
        t, v = self._de("aprendiz", 0)
        self.assertTrue(all(not m["falta"] for x in self.s.oficina(t)["receitas"] for m in x["metais"]))
        self.assertTrue(self.s.oficina(t)["complementos"])

    def test_o_couro_escolhido_na_forja_sai_preso_na_peca(self):
        t, v = self._de("guerreiro")
        for ruim in ("pele_de_lobo", 3, ["couro_da_loba"], "couro_da_loba"):              # o último: não está na mochila
            with self.assertRaises(ErroDoServico):
                self.s.iniciar_forja(t, "faca", "ferro_bruto", complemento=ruim)
        v.inventario.append(("couro_da_loba", "incomum"))
        self.assertEqual([c["id"] for c in self.s.oficina(t)["complementos"]], ["couro_da_loba"])
        with self.assertRaises(ErroDoServico):
            self.s.iniciar_forja(t, "ferradura", "ferro_bruto", complemento="couro_da_loba")
        f = self.s.iniciar_forja(t, "faca", "ferro_bruto", complemento="couro_da_loba")
        self.assertIn(("couro_da_loba", "incomum"), v.inventario)                          # só começar não gasta
        self.agora += 5.0
        fim = self.s.concluir_forja(f["forja"], t)
        o = v.obras[-1]
        self.assertEqual(o["complemento"], None if o["trincou"] else "couro_da_loba")
        self.assertEqual(("couro_da_loba", "incomum") in v.inventario, o["trincou"])
        self.assertEqual(bool(fim["complemento"]), not o["trincou"])
        if not o["trincou"]:
            self.assertTrue(obras.vista(o).endswith("|couro_da_loba"))


class TestLutasDaRegraVelha(unittest.TestCase):
    def test_guardiao_e_cavaleiro_nao_sentem_o_fio(self):
        j = SimpleNamespace(cb=Combatente("x", 2.0, fio=2.3, tecnica=0.05))
        bicho, cavaleiro = SimpleNamespace(cobra=False), SimpleNamespace(cobra=True)
        z, s = ZonaViva.__new__(ZonaViva), Silencio.__new__(Silencio)
        self.assertEqual((z._poder(j, False), z._fio(j, bicho)), (2.0, 2.3))
        for viva, c in ((z, cavaleiro), (s, bicho)):
            self.assertAlmostEqual(viva._poder(j, c.cobra), 2.1)
            self.assertEqual(viva._fio(j, c), 1.0)


if __name__ == "__main__":
    unittest.main()
