"""O observatório: só conta quem aceitou, nunca diz quem, e separa gente de companheiro de teste."""
import json
import tempfile
import unittest

from cardinal import mapa, observatorio
from cardinal.persistencia import Banco
from testes.test_divida import Jogo


class TestObservatorio(unittest.TestCase):
    def test_sem_aceite_nada_existe(self):
        o = observatorio.Observatorio()
        o.notar("", "ana", "abate", "mata")
        o.notar("qualquer", "ana", "abate", "mata")
        self.assertEqual(o.tirar(), [])

    def test_conta_pessoas_diferentes_sem_guardar_quem(self):
        o = observatorio.Observatorio(hoje=lambda: "2026-12-17")
        for p in ("ana", "beto", "ana"):
            o.notar("gente", p, "abate", "mata")
        linhas = o.tirar()
        self.assertEqual(linhas, [("2026-12-17", "gente", "abate", "mata", 3, 3.0, 2)])
        self.assertNotIn("ana", json.dumps(linhas) + repr(o._quem))
        self.assertEqual(o.tirar(), [])

    def test_luta_sozinha_tem_teto_por_pessoa(self):
        dia = ["2026-12-17"]
        o = observatorio.Observatorio(hoje=lambda: dia[0])
        for _ in range(100):
            o.notar_luta("gente", "ana", "mata", True)
        o.notar_luta("gente", "beto", "mata", False)
        o.notar_luta("", "caio", "mata", True)
        o.notar_luta("gente", "ana", "", True)
        t = observatorio.LUTAS_POR_PESSOA
        self.assertEqual(o.tirar(), [("2026-12-17", "gente", "sozinho", "mata", t + 1, float(t), 2)])
        self.assertNotIn("ana", repr(o._lutas))
        dia[0] = "2026-12-18"
        o.notar_luta("gente", "ana", "mata", False)
        self.assertEqual(o.tirar()[0][4], 1)

    def test_grupo_pequeno_nao_se_descobre_por_subtracao(self):
        l = lambda quem, n: ("d1", "gente", "caminho", f"{quem}:lobo_cinzento", 50, 10.0, n)
        ver = lambda *xs: set(observatorio.por_caminho(list(xs)).get("lobo_cinzento", {}))
        self.assertEqual(ver(l("mago", 9), l("cacador", 7)), {"mago", "cacador"})
        self.assertEqual(ver(l("mago", 9), l("cacador", 7), l("aprendiz", 1)), {"mago"})       # o menor se esconde junto
        self.assertEqual(ver(l("mago", 9), l("aprendiz", 3), l("ferreiro", 3)), {"mago"})      # os dois juntos já passam de cinco
        self.assertEqual(ver(l("mago", 9), l("aprendiz", 1)), set())

    def test_a_luta_conta_no_campo_do_bicho(self):
        g = Jogo()
        t, zid, v = g.novo()
        g.s.observar(t, True)
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = next(c for c in viva.criaturas if c.viva and c.regiao == "bosque")
        g.por(v, (0.0, 0.0))                                            # a briga correu para longe
        viva._ferir(g.j(v), c, 1e6, "teste")
        c = next(c for c in viva.criaturas if c.viva and c.regiao == "cinzal")
        viva._acertar(c, g.j(v), 1e6, "teste")
        linhas = {(x[2], x[3]): x[4:6] for x in g.s.observatorio.tirar()}
        self.assertEqual(linhas[("sozinho", "bosque")], (1, 0.0))
        self.assertEqual(linhas[("sozinho", "cinzal")], (1, 1.0))
        self.assertEqual(sum(n for (tema, oque), (n, _) in linhas.items() if tema == "caminho" and oque.startswith("guerreiro:")), 2)
        self.assertEqual((linhas[("abate", "bosque")][0], linhas[("queda", "cinzal")][0]), (1, 1))

    def test_o_sal_muda_com_o_dia(self):
        dia = ["1"]
        o = observatorio.Observatorio(hoje=lambda: dia[0])
        o.notar("gente", "ana", "abate", "mata")
        antes = set().union(*o._quem.values())
        dia[0] = "2"
        o.notar("gente", "ana", "abate", "mata")
        self.assertFalse(antes & set().union(*o._quem.values()))

    def test_pouca_gente_nao_aparece(self):
        linhas = [("d1", "gente", "queda", "mata", 40, 40.0, 4), ("d1", "gente", "queda", "vila", 9, 9.0, 5), ("d1", "teste", "queda", "mata", 7, 7.0, 1)]
        r, omitidas = observatorio.resumir(linhas)
        self.assertEqual((r, omitidas), ({"queda": {"vila": {"vezes": 9, "soma": 9.0, "pessoas": 5}}}, 1))
        self.assertEqual(observatorio.resumir(linhas, observatorio.TESTE)[0]["queda"]["mata"]["vezes"], 7)

    def test_sinais_so_com_amostra(self):
        m = lambda n: {"vezes": n, "soma": float(n), "pessoas": 9}
        self.assertEqual(observatorio.sinais({"queda": {"mata": m(5)}, "abate": {"mata": m(2)}}), [])
        self.assertTrue(any("mata" in s for s in observatorio.sinais({"queda": {"mata": m(30)}, "abate": {"mata": m(20)}})))

    def test_do_jogo_ao_banco(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Jogo(banco=b)
            t, zid, v = g.novo()
            for _ in range(15):
                g.passo(t, zid, 1.0)
            g.s.salvar()
            self.assertEqual(b.observacoes(), [])                          # ninguém perguntou ainda
            self.assertFalse(g.s.perfil(t)["observa"])
            g.s.observar(t, True)
            g.por(v, mapa.REGIOES["campo_aberto"][0].centro)
            for _ in range(12):
                g.passo(t, zid, 1.0)
            g.s.aceitar_pedido(t, "contrato:lobo_cinzento")
            g.s.salvar()
            temas = {(l[1], l[2], l[3]) for l in b.observacoes()}
            self.assertIn(("gente", "tempo", "baixada"), temas)
            self.assertIn(("gente", "contrato", "aceitou:contrato:lobo_cinzento"), temas)
            self.assertNotIn(v.pid, repr(b.observacoes()))
            g.s.observar(t, False)                                          # mudou de ideia: vale na hora
            antes = b.observacoes()
            for _ in range(25):
                g.passo(t, zid, 1.0)
            g.s.salvar()
            self.assertEqual(b.observacoes(), antes)
            b.fechar()

    def test_todo_ponto_do_mapa_tem_um_nome(self):
        self.assertEqual([mapa.onde(p) for p in ((0, 0), (20, -738), (4, -130), (-400, -500), (-176, -446))], ["vila", "pouso", "estrada", "ermo", "bosque"])


if __name__ == "__main__":
    unittest.main()
