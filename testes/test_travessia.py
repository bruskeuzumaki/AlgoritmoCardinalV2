"""A2.3b: quem chega à borda de um ladrilho passa para a zona vizinha (se ela existe e a pessoa não luta), ou é posto de volta dentro.

No jogo de verdade só existe o ladrilho (0, 0); aqui um vizinho (1, 0) é inventado só para o teste.
"""

import unittest
from unittest import mock

from cardinal import andar, ladrilhos, mapa
from cardinal import zona_viva as zv
from testes.test_divida import Jogo

VIZINHO = ladrilhos.Existente((1, 0), "campo_aberto:1,0", "Vizinho de teste")
LESTE = ladrilhos.retangulo((0, 0))[2]


def com_vizinho():
    return mock.patch.multiple(ladrilhos, _POR_T={**ladrilhos._POR_T, (1, 0): VIZINHO}, _POR_ZONA={**ladrilhos._POR_ZONA, VIZINHO.zona: VIZINHO})


class TestBorda(unittest.TestCase):
    def setUp(self):
        self.g = Jogo()
        self.t, self.zid, self.v = self.g.novo()

    def viva(self, chave="campo_aberto"):
        return self.g.s.zonas_compartilhadas[chave]["viva"]

    def por(self, x, z=0.0):
        j = self.viva(self.g.s.zonas_vivas[self.zid]["zona"]).jogadores[self.v.pid]
        j.pos = j.desejado = (x, z)

    def onde(self):
        ses = self.g.s.zonas_vivas[self.zid]
        return ses["zona"], self.viva(ses["zona"]).jogadores[self.v.pid].pos

    def test_borda_sem_vizinho_poe_de_volta_dentro_e_nao_muda_de_zona(self):
        self.por(LESTE + 30.0)
        self.g.passo(self.t, self.zid)
        zona, pos = self.onde()
        self.assertEqual(zona, "campo_aberto")
        self.assertLess(pos[0], LESTE)
        self.assertEqual(mapa.ladrilho(pos), (0, 0))

    def avisos(self, r):
        return [e for e in r["eventos"] if e["tipo"] == "borda"]

    def test_borda_fechada_avisa_a_pessoa_uma_vez_e_so_ela(self):
        self.por(LESTE + 30.0)
        avisos = self.avisos(self.g.passo(self.t, self.zid))
        self.assertEqual(len(avisos), 1)
        self.assertIn("estrada acaba", avisos[0]["texto"])
        self.assertEqual(avisos[0]["jogador"], self.v.pid)
        self.assertEqual(avisos[0]["curto"], "O caminho acaba aqui")
        self.por(LESTE + 30.0)
        self.assertEqual(self.avisos(self.g.passo(self.t, self.zid, 1.0)), [])                       # logo depois, calado
        self.por(LESTE + 30.0)
        self.assertEqual(len(self.avisos(self.g.passo(self.t, self.zid, 9.0))), 1)                    # passada a espera, avisa de novo

    def test_o_aviso_sai_ja_nos_ultimos_4_m_e_a_pessoa_para_antes_da_beira(self):
        self.por(LESTE - 2.0)
        r = self.g.passo(self.t, self.zid)
        self.assertEqual(len(self.avisos(r)), 1)
        self.assertLess(self.onde()[1][0], LESTE - ladrilhos.RECUO)                  # parada com folga antes do fim do terreno

    def test_quem_luta_na_faixa_final_de_um_lado_sem_vizinho_recebe_o_texto_da_borda_e_nao_o_da_luta(self):
        with mock.patch.object(zv.ZonaViva, "em_combate", return_value=True):
            self.por(LESTE - 2.0)                                                       # ainda dentro do ladrilho, na faixa de recuo; o ladrilho dela existe, o do outro lado não
            texto = self.avisos(self.g.passo(self.t, self.zid))[0]["texto"]
        self.assertIn("estrada acaba", texto)

    def test_a_espera_do_aviso_nao_depende_da_zona_em_que_a_pessoa_esta(self):
        self.por(LESTE + 30.0)
        self.assertEqual(len(self.avisos(self.g.passo(self.t, self.zid))), 1)
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)                                                          # atravessou: zona nova, com o relógio dela
            self.assertEqual(self.onde()[0], "campo_aberto:1,0")
            self.por(LESTE + 2000.0)                                                                # além do vizinho não há nada: borda fechada
            self.assertEqual(len(self.avisos(self.g.passo(self.t, self.zid, 9.0))), 1)              # passados 9 s, volta a avisar, seja qual for o relógio da zona

    def test_em_luta_com_vizinho_o_aviso_e_o_da_luta_e_sem_vizinho_e_o_da_borda_fechada(self):
        with com_vizinho(), mock.patch.object(zv.ZonaViva, "em_combate", return_value=True):
            self.por(LESTE + 3.0)
            self.assertIn("não dá para cruzar", self.avisos(self.g.passo(self.t, self.zid))[0]["texto"])
        self.setUp()
        with mock.patch.object(zv.ZonaViva, "em_combate", return_value=True):
            self.por(LESTE + 3.0)
            self.assertIn("estrada acaba", self.avisos(self.g.passo(self.t, self.zid))[0]["texto"])

    def test_quem_atravessa_ou_anda_dentro_nao_recebe_aviso(self):
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.assertEqual(self.avisos(self.g.passo(self.t, self.zid)), [])
        self.setUp()
        self.por(0.0)
        self.assertEqual(self.avisos(self.g.passo(self.t, self.zid)), [])

    def test_com_vizinho_a_pessoa_passa_no_mesmo_ponto_e_na_mesma_sessao(self):
        with com_vizinho():
            self.por(LESTE + 3.0, 10.0)
            r = self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto:1,0")
            self.assertEqual(pos, (LESTE + 3.0, 10.0))
            self.assertEqual(self.g.s.zonas_vivas[self.zid]["zona"], "campo_aberto:1,0")
            self.assertEqual(r["jogador"]["id"], self.v.pid)
            self.assertNotIn("campo_aberto", self.g.s.zonas_compartilhadas)          # ninguém mais lá: a zona dorme
            self.assertNotIn("caravana", self.g.s.zonas_compartilhadas["campo_aberto:1,0"])      # a caravana é uma só

    def test_ao_cruzar_o_cliente_recebe_o_que_o_ladrilho_novo_tem_e_ao_voltar_o_do_vale(self):
        """O cliente só sabe os campos, fornalhas e veios do ladrilho em que entrou no jogo: ao cruzar ele recebe o evento `ladrilho`, só quem cruzou."""
        with com_vizinho():
            self.por(LESTE + 3.0, 10.0)
            ida = [e for e in self.g.passo(self.t, self.zid)["eventos"] if e["tipo"] == "ladrilho"]
            self.assertEqual(len(ida), 1)
            self.assertEqual((ida[0]["jogador"], ida[0]["zona"], ida[0]["nome"]), (self.v.pid, "campo_aberto:1,0", "Vizinho de teste"))
            self.assertEqual((ida[0]["regioes"], ida[0]["fornalhas"], ida[0]["veios"]), ([], [], []))             # o vizinho de teste não tem nada
            self.por(LESTE - 3.0, 10.0)
            volta = [e for e in self.g.passo(self.t, self.zid, 1.0)["eventos"] if e["tipo"] == "ladrilho"]
            self.assertEqual(len(volta), 1)
            self.assertEqual((volta[0]["zona"], volta[0]["nome"]), ("campo_aberto", ladrilhos.nome_do((0, 0))))
            self.assertEqual([r["id"] for r in volta[0]["regioes"]], [r.id for r in mapa.REGIOES["campo_aberto"]])
            self.assertEqual([f["id"] for f in volta[0]["fornalhas"]], [f.id for f in andar.FORNALHAS])
            self.assertEqual([x["id"] for x in volta[0]["veios"]], [x.id for x in andar.VEIOS])

    def test_quem_nao_cruzou_nao_recebe_o_evento_do_ladrilho(self):
        with com_vizinho():
            self.por(0.0)
            self.assertEqual([e for e in self.g.passo(self.t, self.zid)["eventos"] if e["tipo"] == "ladrilho"], [])

    def test_o_relogio_do_cliente_nao_pula_ao_atravessar(self):
        with com_vizinho():
            antes = self.g.passo(self.t, self.zid, 1.0)["t"]
            self.por(LESTE + 3.0)
            depois = self.g.passo(self.t, self.zid, 1.0)["t"]
            seguinte = self.g.passo(self.t, self.zid, 1.0)["t"]
            self.assertAlmostEqual(depois - antes, 1.0, delta=0.05)
            self.assertAlmostEqual(seguinte - depois, 1.0, delta=0.05)

    def test_os_eventos_continuam_numerados_para_o_cliente(self):
        with com_vizinho():
            ultimo = 0
            for _ in range(3):
                r = self.g.passo(self.t, self.zid, 0.5)
                ultimo = max([ultimo] + [e["n"] for e in r["eventos"]])
            self.por(LESTE + 3.0)
            self.g.desde[self.t] = ultimo
            self.g.passo(self.t, self.zid, 0.5)
            ses = self.g.s.zonas_vivas[self.zid]
            self.viva(ses["zona"])._ev("teste", para=self.v.pid)
            r = self.g.passo(self.t, self.zid, 0.5)
            novos = [e["n"] for e in r["eventos"] if e["tipo"] == "teste"]
            self.assertEqual(len(novos), 1)
            self.assertGreater(novos[0], ultimo)

    def test_em_luta_nao_cruza(self):
        with com_vizinho(), mock.patch.object(zv.ZonaViva, "em_combate", return_value=True):
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertLess(pos[0], LESTE)

    def test_zona_cheia_do_outro_lado_deixa_a_pessoa_onde_estava(self):
        original, de_origem = zv.ZonaViva.receber, self.viva()

        def receber(viva, *a, **k):
            if viva is not de_origem:
                raise ValueError("cheia")
            return original(viva, *a, **k)

        with com_vizinho(), mock.patch.object(zv.ZonaViva, "receber", receber):
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertLess(pos[0], LESTE)
            self.assertNotIn("campo_aberto:1,0", self.g.s.zonas_compartilhadas)

    def test_volta_para_a_zona_de_origem(self):
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            self.por(LESTE - 3.0)
            self.g.passo(self.t, self.zid)
            zona, pos = self.onde()
            self.assertEqual(zona, "campo_aberto")
            self.assertEqual(pos[0], LESTE - 3.0)
            self.assertIn("caravana", self.g.s.zonas_compartilhadas["campo_aberto"])

    def test_sair_da_zona_depois_de_atravessar_fecha_a_zona_nova(self):
        with com_vizinho():
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid)
            self.g.s.sair_da_zona(self.zid, self.t)
            self.assertNotIn("campo_aberto:1,0", self.g.s.zonas_compartilhadas)
            self.assertNotIn(self.zid, self.g.s.zonas_vivas)

    def test_a_mesma_pessoa_atravessa_com_a_vida_as_recargas_e_o_tempo_certo(self):
        with com_vizinho():
            self.g.passo(self.t, self.zid, 1.0)
            j = self.viva().jogadores[self.v.pid]
            j.hp, j.recargas, j.gcd, j.reserva, j.embainhada = 37.0, {"golpe": self.viva().t + 5.0}, self.viva().t + 1.0, 12.0, True
            antes = self.viva().t
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid, 0.1)
            nova = self.viva("campo_aberto:1,0")
            k = nova.jogadores[self.v.pid]
            self.assertIs(k, j)
            self.assertAlmostEqual(k.hp, 37.0, delta=3.0)                          # a vida que tinha, não a cheia
            self.assertEqual((k.reserva, k.embainhada), (12.0, True))
            self.assertAlmostEqual(k.recargas["golpe"] - nova.t, 5.0, delta=0.5)   # falta quase o mesmo tempo
            self.assertLess(k.gcd - nova.t, 1.0)

    def test_todo_campo_de_tempo_do_jogador_anda_com_ele(self):
        import dataclasses
        tempos = {f.name for f in dataclasses.fields(zv.Jogador) if f.name.endswith(("_ate", "_em")) or f.name in ("gcd", "prox_auto", "ultimo_dano", "ultimo_golpe", "repique_mostra")}
        self.assertEqual(tempos - set(zv.ZonaViva._TEMPOS) - {"cura_em"}, set())
        self.assertIn("cura_em", zv.ZonaViva._TEMPOS)

    def test_quem_esta_caido_ou_conjurando_nao_cruza(self):
        with com_vizinho():
            ses = self.g.s.zonas_vivas[self.zid]
            j = self.viva().jogadores[self.v.pid]
            for estado in ("caido", "conjurando"):
                j.caido_ate, j.conj = (self.viva().t + 30.0, None) if estado == "caido" else (-1.0, {"id": "x", "alvo": None, "inicio": 0.0, "fim": 99.0})
                self.por(LESTE + 3.0)
                self.assertIsNone(self.g.s._conferir_a_borda(ses, self.viva(), j, 0), estado)
                self.assertEqual(ses["zona"], "campo_aberto", estado)
                self.assertLess(j.pos[0], LESTE, estado)

    def test_a_borda_fechada_e_um_salto_que_o_cliente_aceita(self):
        j = self.viva().jogadores[self.v.pid]
        antes = j.salto
        self.por(LESTE + 30.0)
        self.g.passo(self.t, self.zid)
        self.assertGreater(j.salto, antes)

    def test_em_cima_da_linha_nao_fica_cruzando(self):
        with com_vizinho():
            for dx in (0.2, -0.2, 0.9, -0.9, 0.5):
                self.por(LESTE + dx)
                self.g.passo(self.t, self.zid, 0.1)
                self.assertEqual(self.onde()[0], "campo_aberto", dx)

    def test_o_cavaleiro_recomeca_o_relogio_na_zona_nova(self):
        with com_vizinho():
            self.g.passo(self.t, self.zid, 2.0)
            enc = self.g.s.zonas_vivas[self.zid]["encontro"]
            enc.antes, enc.proxima_visita = 999.0, 999.0
            self.por(LESTE + 3.0)
            self.g.passo(self.t, self.zid, 0.1)
            self.assertLess(enc.proxima_visita, 100.0)
            self.assertLess(enc.antes, 100.0)

    def test_ida_e_volta_com_eventos_e_cursor_atrasado_nao_repetem_numero(self):
        with com_vizinho():
            vistos = set()
            for _ in range(2):
                r = self.g.passo(self.t, self.zid, 0.5)
                vistos |= {e["n"] for e in r["eventos"]}
            for x in (LESTE + 3.0, LESTE - 3.0, LESTE + 3.0):
                self.por(x)
                self.g.desde[self.t] = 0                         # um cliente que manda o cursor atrasado
                r = self.g.passo(self.t, self.zid, 0.5)
                self.viva(self.g.s.zonas_vivas[self.zid]["zona"])._ev("teste", para=self.v.pid)
                r = self.g.passo(self.t, self.zid, 0.5)
                for e in r["eventos"]:
                    if e["tipo"] == "teste":
                        self.assertNotIn(e["n"], vistos)
                        vistos.add(e["n"])
            self.assertEqual(sum(1 for _ in vistos), len(vistos))

    def test_erro_ao_avancar_a_zona_nova_nao_deixa_zona_vazia(self):
        with com_vizinho(), mock.patch.object(zv.ZonaViva, "avancar", side_effect=[None, RuntimeError("quebrou")] + [None] * 50):
            self.por(LESTE + 3.0)
            with self.assertRaises(RuntimeError):
                self.g.s.entradas_da_zona(self.zid, self.t, [], 0)
            self.assertNotIn("campo_aberto:1,0", self.g.s.zonas_compartilhadas)
            self.assertIn("campo_aberto", self.g.s.zonas_compartilhadas)


if __name__ == "__main__":
    unittest.main()
