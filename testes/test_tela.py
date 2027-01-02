"""O que chega à tela de quem joga: a tarefa em letra grande, o próximo prêmio e só as notícias que servem."""
import os
import random
import re
import shutil
import tempfile
import unittest

from cardinal import estrada, historia, jornada, rumores
from cardinal.persistencia import Banco
from cardinal.servico import Servico, UMA_NOTICIA_A_CADA
from testes.test_divida import Jogo

DE_LONGE = ("Ruínas Antigas", "Abismo da Forja", "Coração da Forja", "Titã", "Colosso")


class TestTarefa(unittest.TestCase):
    def test_cada_passo_diz_o_que_fazer_em_uma_linha(self):
        self.assertEqual(len(historia.FAZER), len(jornada.PASSOS))
        for x in historia.FAZER:
            self.assertLessEqual(len(x), 56, x)
            self.assertIsNone(re.search(r"[{}_]", x), x)
        self.assertIn(str(jornada.ABATES), historia.FAZER[jornada.PASSOS.index("caca")])

    def test_a_conta_do_passo_anda_com_o_que_se_faz(self):
        dela = {**jornada.nova(), "passo": jornada.PASSOS.index("caca")}
        conta = lambda **x: tuple(jornada.para_ver(dela, **x)[k] for k in ("feitos", "total_do_passo"))
        self.assertEqual([conta(abates=n) for n in (0, 1, 3, 40)], [(0, 3), (1, 3), (3, 3), (3, 3)])
        dela["passo"] = jornada.PASSOS.index("caravana")
        self.assertEqual([conta(metros=m) for m in (0.0, 12.9, 500.0)], [(0, 40), (12, 40), (40, 40)])
        dela["passo"] = 0
        self.assertEqual(conta(abates=9), (0, 1))

    def test_quem_ja_tinha_feito_ouve_tudo_o_que_contou(self):
        dela = {**jornada.nova(), "passo": 2}
        self.assertEqual(jornada.tarefa_cumprida(dela, 1), historia.FAZER[1])
        self.assertEqual(jornada.tarefa_cumprida(dela, 2), f"{historia.FAZER[0]} · {historia.FAZER[1]}")
        self.assertEqual(jornada.tarefa_cumprida({**dela, "passo": 5}, 5).count(" · "), 2)

    def test_no_retrato(self):
        g = Jogo()
        t, zid, v = g.novo("aprendiz")
        r = g.s.entradas_da_zona(zid, t, [], 0)
        self.assertEqual((r["jornada"]["fazer"], r["jornada"]["feitos"], r["jornada"]["total_do_passo"], r["jornada"]["qual"]), (historia.FAZER[0], 0, 1, "mestra"))
        self.assertEqual(r["estrada"]["proximo"], {"nivel": 2, "nome": "Guarda"})

    def test_so_o_ultimo_passo_diz_que_acabou_mesmo_com_o_campo_aberto_ha_tempo(self):
        g = Jogo()
        g.novo()
        g.r.t += 5.0
        t, zid, v = g.novo()                                      # quem chega depois tem o relógio deslocado
        jornada.viver(v.jornada, "mestra")
        g.s.entradas_da_zona(zid, t, [], 0)                       # aqui o passo se cumpre; o aviso vai no retrato seguinte
        e = [e for e in g.s.entradas_da_zona(zid, t, [], 0)["eventos"] if e["tipo"] == "jornada"]
        self.assertEqual([(x["fim"], x["tarefa"]) for x in e], [(False, historia.FAZER[0])])


class TestProximoPremio(unittest.TestCase):
    def proximo(self, caminho="aprendiz", **x):
        p = estrada.proximo({**estrada.nova(), **x}, caminho)
        return p and (p["nivel"], p["nome"])

    def test_aprendiz(self):
        self.assertEqual([self.proximo(nivel=n) for n in range(1, 9)],
                         [(2, "Guarda"), (3, "Fôlego"), (5, "Passo para o Lado"), (5, "Passo para o Lado"), (6, "Provar uma classe"), (6, "Provar uma classe"),
                          (8, "Escolher a sua classe"), (8, "Escolher a sua classe")])
        self.assertEqual(self.proximo(nivel=6, prova="mago"), (8, "Escolher a sua classe"))

    def test_normal(self):
        self.assertEqual(self.proximo("guerreiro", degrau="normal", nivel=1), (2, "Golpe de Abertura"))
        self.assertEqual(self.proximo("guerreiro", degrau="normal", nivel=6), (7, "Escolher o seu jeito de lutar"))
        self.assertEqual(self.proximo("guerreiro", degrau="normal", nivel=8), (7, "Escolher o seu jeito de lutar"))
        jeito = estrada.ESTRADAS["guerreiro"]["jeitos"][0]
        self.assertEqual(self.proximo("guerreiro", degrau="normal", nivel=7, jeito=jeito)[0], 8)
        self.assertIsNone(self.proximo("guerreiro", degrau="normal", nivel=8, jeito=jeito))

    def test_nenhum_degrau_quebra(self):
        for c in estrada.ESTRADAS:
            for d in estrada.DEGRAUS:
                for n in range(1, estrada.NIVEIS[d] + 1):
                    estrada.resumo({**estrada.nova(), "degrau": d, "nivel": n}, c)
        for h, x in estrada.HIBRIDOS.items():
            for n in range(1, estrada.NIVEIS["rara"] + 1):
                p = estrada.resumo({**estrada.nova(), "degrau": "rara", "hibrido": {"id": h, "nivel": n, "xp": 0.0}}, h)["proximo"]
                self.assertTrue(p is None or p["nivel"] > n)


class TestNoticias(unittest.TestCase):
    def test_a_noticia_fala_de_onde_se_pode_ir_e_com_nome_de_gente(self):
        s = Servico(semente=3, dias=60, banco=None)
        for _ in range(300):
            s.avancar_dia()
        lidas = [x for e in s.eventos if (x := rumores.para_a_tela(e["texto"]))]
        self.assertGreater(len(lidas), 20)
        self.assertLess(len(lidas), len(s.eventos))
        for x in lidas:
            self.assertIsNone(re.search(r"[\d_']|falhas reais|RUMOR|jogador-|poder alto|bestias|agora é Rei|^Rei|\b(de|em) (a|o|as|os) masmorra", x), x)
            self.assertFalse(any(z in x for z in DE_LONGE), x)

    def test_o_que_alguem_fez_nunca_e_calado(self):
        for nome in dir(historia):
            if nome.startswith("NOTICIA_"):
                xs = getattr(historia, nome)
                for x in [xs] if isinstance(xs, str) else xs:
                    self.assertEqual(rumores.para_a_tela(x), x)

    def servico(self):
        self.agora = 1000.0
        s = Servico(semente=3, dias=0, banco=None, relogio=lambda: self.agora)
        s.vitrine, s._vitrine_espera = [], None
        return s

    def contar(self, s, tipo, texto):
        s.eventos.append({"id": len(s.eventos), "dia": 1, "tipo": tipo, "texto": texto})
        s._expor(s.eventos[-1])

    def lidas(self, s):
        return [e["texto"] for e in s.mundo_publico()["eventos"]]

    def test_uma_por_minuto_e_fica_a_que_pesa_mais(self):
        s = self.servico()
        self.contar(s, "rumor", "um")
        self.contar(s, "estouro", "dois")
        self.contar(s, "rumor", "três")                            # pesa menos do que a que já espera
        self.assertEqual(self.lidas(s), ["um"])
        self.agora += UMA_NOTICIA_A_CADA - 1.0
        self.assertEqual(self.lidas(s), ["um"])
        self.agora += 1.0
        self.assertEqual(self.lidas(s), ["um", "dois"])
        self.assertEqual(len([e for e in s.eventos if e["texto"] in ("um", "dois", "três")]), 3)      # a crônica guarda todas
        self.agora += 600.0
        self.assertEqual(self.lidas(s), ["um", "dois"])

    def test_o_que_alguem_fez_sai_na_hora_e_o_id_sempre_cresce(self):
        s = self.servico()
        self.contar(s, "rumor", "um")
        self.contar(s, "rumor", "dois")
        with s.trava:
            s._registrar_evento("conquista", historia.NOTICIA_VENCIDA)
        self.assertEqual(self.lidas(s), ["um", historia.NOTICIA_VENCIDA])
        self.agora += UMA_NOTICIA_A_CADA
        self.assertEqual(self.lidas(s)[-1], "dois")
        ids = [e["id"] for e in s.mundo_publico()["eventos"]]
        self.assertEqual(ids, sorted(set(ids)))

    def test_a_batida_de_longe_treme_sem_noticia(self):
        s = self.servico()
        r = rumores.Rumores()
        self.contar(s, "rumor", r._dizer(1, "x", "y", historia.BATIDA, random.Random(1), 0, rumores.NOMES["abismo_da_forja"]))
        m = s.mundo_publico()
        self.assertEqual((m["eventos"], m["tremores"]), ([], 1))
        self.contar(s, "rumor", r._dizer(1, "x", "y", historia.BATIDA, random.Random(1), 0, rumores.NOMES["dungeon"]))
        e = s.mundo_publico()["eventos"][-1]
        self.assertTrue(e["batida"] and "masmorra velha" in e["texto"])
        self.assertEqual(s.mundo_publico()["tremores"], 1)

    def test_a_mare_so_de_onde_se_vai_e_o_fim_so_depois_do_comeco(self):
        s = self.servico()
        vem, vai = "Uma maré de monstros toma a região: a Guilda chama os aventureiros.", "A maré de monstros recua."
        s._mare_contada = False
        s.ciclo.aberto.mare = {"ruinas_antigas"}
        self.contar(s, "mare", vem)
        self.contar(s, "mare", vai)
        self.assertEqual(self.lidas(s), [])
        s.ciclo.aberto.mare = {"campo_aberto"}
        self.contar(s, "mare", vem)
        self.contar(s, "mare", vai)
        self.assertEqual(self.lidas(s), [vem])
        self.agora += UMA_NOTICIA_A_CADA
        self.assertEqual(self.lidas(s), [vem, vai])
        self.contar(s, "mare", vem)                               # começa e acaba antes de chegar a vez: ninguém precisa saber
        self.contar(s, "mare", vai)
        self.agora += UMA_NOTICIA_A_CADA
        self.assertEqual(self.lidas(s), [vem, vai])

    def test_quem_chega_encontra_o_que_ja_aconteceu(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, ignore_errors=True)
        s = Servico(semente=3, dias=60, banco=Banco(os.path.join(d, "m.db")))
        for _ in range(60):
            s.avancar_dia()
        s.salvar(com_mundo=True)
        s = Servico(semente=3, dias=60, banco=Banco(os.path.join(d, "m.db")))
        v = s.mundo_publico()["eventos"]
        self.assertTrue(0 < len(v) <= 12)
        self.assertFalse(any(e["batida"] for e in v))              # o que já tremeu não treme de novo


if __name__ == "__main__":
    unittest.main()
