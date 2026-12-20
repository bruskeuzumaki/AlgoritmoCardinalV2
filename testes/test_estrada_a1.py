"""A1.3: a árvore do degrau Normal na estrada: uma habilidade por nível, o jeito do nível 7, o teto do Andar e a maestria."""
import unittest

from cardinal import estrada
from cardinal.habilidades import HABILIDADES


def em(degrau, nivel=1, **k):
    return {**estrada.nova(), "degrau": degrau, "nivel": nivel, **k}


def ids(e, c):
    return [h.id for h in estrada.habilidades(e, c)]


class TestTabela(unittest.TestCase):
    def test_cada_classe_recebe_o_que_a_tabela_diz_no_nivel_certo(self):
        quando = {"guerreiro": {2: "golpe_de_abertura", 3: "corte_baixo", 4: "lamina_ressoante", 5: "firmar_o_pe", 6: "golpe_no_pesado", 8: "brecha"},
                  "guardiao": {2: "couraca_de_ferro", 3: "desafio", 4: "por_se_na_frente", 5: "muralha", 6: "pancada_no_escudo", 8: "ficar"},
                  "mago": {1: "passo_de_cinza", 3: "brasa_lenta", 4: "chuva_de_forja", 5: "esfriar", 6: "muro_de_calor", 8: "calor_emprestado"},
                  "cacador": {2: "marcar_a_presa", 3: "salto_para_tras", 4: "laco", 5: "armadilha", 6: "flecha_que_atravessa", 8: "ler_o_rastro"},
                  "sacerdotisa": {2: "repique", 3: "coro", 4: "nota_grave", 5: "sino_de_alerta", 6: "chamar_de_volta", 8: "silencio_antes_da_cura"}}
        for c, tab in quando.items():
            for n in range(1, 9):
                sabe = ids(em("normal", n), c)
                for m, h in tab.items():
                    self.assertEqual(h in sabe, m <= n, (c, n, h))

    def test_quem_sobe_de_degrau_nao_perde_nada_do_normal(self):
        for c in estrada.ESTRADAS:
            no_normal = set(ids(em("normal", 8), c))
            for d in ("incomum", "rara"):
                self.assertLessEqual(no_normal, set(ids(em(d, 1), c)), (c, d))

    def test_toda_habilidade_nova_tem_dono_na_estrada(self):
        dadas = {h for f in estrada.ESTRADAS.values() for _, _, h in f["aprende"]} | {j for f in estrada.ESTRADAS.values() for j in f["jeitos"]}
        for h in ("golpe_de_abertura", "corte_baixo", "firmar_o_pe", "golpe_no_pesado", "brecha", "desafio", "por_se_na_frente", "muralha", "pancada_no_escudo", "ficar",
                  "brasa_lenta", "esfriar", "muro_de_calor", "calor_emprestado", "armadilha", "flecha_que_atravessa", "ler_o_rastro", "nota_grave", "sino_de_alerta", "silencio_antes_da_cura"):
            self.assertIn(h, dadas)

    def test_a_ultima_fornalha_continua_na_rara(self):
        self.assertNotIn("ultima_fornalha", ids(em("normal", 8), "mago"))
        self.assertIn("ultima_fornalha", ids(em("rara", 1), "mago"))


class TestJeito(unittest.TestCase):
    def test_so_se_escolhe_no_nivel_sete(self):
        with self.assertRaises(estrada.ErroDaEstrada):
            estrada.escolher_jeito(em("normal", 6), "guerreiro", "jeito_duas_maos")
        e = em("normal", 7)
        r = estrada.escolher_jeito(e, "guerreiro", "jeito_duas_maos")
        self.assertEqual(r["titulo"], HABILIDADES["jeito_duas_maos"].nome)
        self.assertIn("jeito_duas_maos", ids(e, "guerreiro"))

    def test_o_jeito_de_outra_classe_nao_serve_e_um_so_vale_por_vez(self):
        e = em("normal", 8)
        with self.assertRaises(estrada.ErroDaEstrada):
            estrada.escolher_jeito(e, "guerreiro", "jeito_voz_alta")
        estrada.escolher_jeito(e, "guerreiro", "jeito_duas_maos")
        estrada.escolher_jeito(e, "guerreiro", "jeito_lamina_e_escudo")
        sabe = ids(e, "guerreiro")
        self.assertIn("jeito_lamina_e_escudo", sabe)
        self.assertNotIn("jeito_duas_maos", sabe)

    def test_o_aprendiz_nao_escolhe_jeito(self):
        with self.assertRaises(estrada.ErroDaEstrada):
            estrada.escolher_jeito(em("aprendiz", 8), "guerreiro", "jeito_duas_maos")

    def test_jeito_escolhido_sobe_de_degrau_junto(self):
        e = em("incomum", 1, jeito="jeito_arco_curto")
        self.assertIn("jeito_arco_curto", ids(e, "cacador"))

    def test_o_jeito_nao_aparece_na_barra_e_todo_caminho_oferece_dois(self):
        for c, f in estrada.ESTRADAS.items():
            self.assertEqual(len(f["jeitos"]), 2)
            for j in f["jeitos"]:
                self.assertFalse(HABILIDADES[j].ativa, j)

    def test_a_tela_mostra_as_duas_escolhas_so_a_quem_chegou_la(self):
        self.assertEqual(estrada.para_ver(em("normal", 6), "mago")["jeitos"], [])
        v = estrada.para_ver(em("normal", 7), "mago")
        self.assertEqual([j["id"] for j in v["jeitos"]], ["jeito_fornalha_contida", "jeito_fornalha_aberta"])


class TestTetoDoAndar(unittest.TestCase):
    def pronto(self):
        e = em("normal", 8)
        e["contas"] = dict(estrada.ESTRADAS["guerreiro"]["pede"]["incomum"])
        return e

    def test_a_condicao_cumprida_espera_o_andar_abrir(self):
        e = self.pronto()
        self.assertEqual(estrada.ganhar(e, "guerreiro", 0.0, andar=1), [])
        self.assertEqual(e["degrau"], "normal")
        mudou = estrada.ganhar(e, "guerreiro", 0.0, andar=2)
        self.assertEqual((e["degrau"], e["nivel"]), ("incomum", 1))
        self.assertTrue(mudou)

    def test_sem_andar_nada_espera(self):
        e = self.pronto()
        estrada.ganhar(e, "guerreiro", 0.0)
        self.assertEqual(e["degrau"], "incomum")

    def test_a_rara_espera_o_terceiro_andar(self):
        e = em("incomum", 8)
        e["contas"] = dict(estrada.ESTRADAS["guerreiro"]["pede"]["rara"])
        estrada.ganhar(e, "guerreiro", 0.0, andar=2)
        self.assertEqual(e["degrau"], "incomum")
        estrada.ganhar(e, "guerreiro", 0.0, andar=3)
        self.assertEqual(e["degrau"], "rara")


class TestMaestria(unittest.TestCase):
    def test_no_topo_a_experiencia_vira_maestria_e_titulo_nunca_poder(self):
        e = em("normal", 8)
        p0 = estrada.poder(e, "mago")
        mudou = estrada.ganhar(e, "mago", 50.0)
        self.assertEqual(e["maestria"], 50.0)
        self.assertEqual([m["titulo"] for m in mudou], ["Mão calejada"])
        estrada.ganhar(e, "mago", 500.0)
        self.assertEqual(estrada.para_ver(e, "mago")["titulo"], "Mão de mestre")
        self.assertEqual(estrada.poder(e, "mago"), p0)
        self.assertEqual(e["nivel"], 8)

    def test_antes_do_topo_nao_ha_maestria(self):
        e = em("normal", 3)
        estrada.ganhar(e, "mago", 1.0)
        self.assertEqual(e["maestria"], 0.0)

    def test_quem_ja_existia_ganha_os_campos_novos_ao_ler(self):
        e = {**estrada.nova(), **{"degrau": "normal", "nivel": 4, "xp": 3.0, "prova": "", "contas": {}}}
        self.assertEqual((e["jeito"], e["maestria"]), ("", 0.0))


class TestPelaRota(unittest.TestCase):
    def sobe(self, g, v, classe):
        v.estrada["degrau"], v.estrada["nivel"], v.preset = "normal", 7, classe
        g.s._pesar_a_arma(v)

    def test_a_escolha_do_jeito_pelo_servico_muda_a_luta_e_o_perfil(self):
        from testes.test_divida import Jogo
        g = Jogo()
        t, zid, v = g.novo("aprendiz")
        self.sobe(g, v, "guerreiro")
        self.assertEqual(g.s._perfil(v)["estrada"]["jeito"], "")
        self.assertEqual(len(g.s._perfil(v)["estrada"]["jeitos"]), 2)
        g.s.na_estrada(t, "jeito", "jeito_duas_maos")
        self.assertEqual((v.preset, v.estrada["jeito"]), ("guerreiro", "jeito_duas_maos"))
        self.assertIn("dano", g.j(v).jeito)
        g.s.na_estrada(t, "jeito", "jeito_lamina_e_escudo")
        self.assertNotIn("jeito_duas_maos", [h.id for h in g.j(v).cb.habilidades])

    def test_entrada_torta_na_rota_do_jeito_volta_erro_do_servico(self):
        from testes.test_divida import Jogo
        from cardinal.servico import ErroDoServico
        g = Jogo()
        t, zid, v = g.novo("aprendiz")
        self.sobe(g, v, "guerreiro")
        for acao, caminho in (("jeito", ["x"]), ("jeito", {"a": 1}), ("jeito", "jeito_voz_alta"), ("jeito", "mago"), (["jeito"], "jeito_duas_maos")):
            with self.assertRaises(ErroDoServico, msg=(acao, caminho)):
                g.s.na_estrada(t, acao, caminho)

    def test_o_andar_so_pesa_no_mundo_oficial(self):
        from testes.test_divida import Jogo
        g = Jogo()
        self.assertIsNone(g.s._andar_aberto())


if __name__ == "__main__":
    unittest.main()


class TestNormalDeTeste(unittest.TestCase):
    """`servidor.py --normal guerreiro:7`: quem nasce já é Normal, com as habilidades do nível (só para testar)."""

    def _servico(self):
        from cardinal.servico import Servico
        from testes.test_zona_viva import _Relogio
        return Servico(semente=3, dias=5, relogio=_Relogio(), n_jogadores=8)

    def test_nasce_no_degrau_normal_com_as_habilidades_do_nivel(self):
        for classe in estrada.ESTRADAS:
            s = self._servico()
            s.normal_de_teste = (classe, 7)
            t = s.novo_visitante("aprendiz")["token"]
            e = s.perfil(t)["estrada"]
            self.assertEqual((e["degrau"], e["nivel"]), ("comum", 7), classe)
            self.assertEqual(len(e["jeitos"]), 2, classe)
            sabe = {h.id for h in s.visitantes[t].combatente.habilidades}
            esperado = {h for d, n, h in estrada.ESTRADAS[classe]["aprende"] if d == "normal" and n <= 7}
            self.assertLessEqual(esperado, sabe, classe)

    def test_sem_o_pedido_tudo_continua_como_era(self):
        s = self._servico()
        e = s.perfil(s.novo_visitante("aprendiz")["token"])["estrada"]
        self.assertEqual((e["degrau"], e["nivel"]), ("aprendiz", 1))
