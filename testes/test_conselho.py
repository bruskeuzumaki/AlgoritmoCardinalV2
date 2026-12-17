"""O conselho: o Cardinal opina sobre os campos de caça, o autor decide, e o mundo fica sabendo."""
import datetime
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from cardinal import conselho as cs
from cardinal import mapa, terreno
from cardinal import zona_viva as zv
from cardinal.bestiario import BESTIARIO
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.persistencia import Banco
from testes.test_divida import Jogo

HOJE = datetime.date.today()
RAIZ = Path(__file__).resolve().parents[1]


def dias(rid, abates, quedas, horas=1.0, pessoas=8, ha=3, origem="gente", quando=HOJE):
    d = (quando - datetime.timedelta(days=ha)).isoformat()
    return [(d, origem, "abate", rid, abates, float(abates), pessoas), (d, origem, "queda", rid, quedas, float(quedas), pessoas),
            (d, origem, "tempo", rid, 10, horas * 3600, pessoas)]


class TestOpiniao(unittest.TestCase):
    def test_alivia_onde_se_cai_demais(self):
        c = cs.Conselho()
        [p] = c.analisar(dias("bosque", 60, 50), HOJE)
        self.assertEqual((p.estado, p.alvo_chave, p.diffs[0]["de"], p.diffs[0]["para"]), ("pendente", "campo:bosque", 1.0, 0.9))
        self.assertEqual(c.campo("bosque")["dificuldade"], 1.0)                 # nada muda sem o autor
        self.assertEqual(c.analisar(dias("bosque", 60, 50), HOJE), [])           # e não repete o pedido

    def test_endurece_so_longe_da_vila_e_com_muita_certeza(self):
        self.assertEqual(cs.Conselho().analisar(dias("cinzal", 100, 0), HOJE), [])
        [p] = cs.Conselho().analisar(dias("cinzal", 900, 3), HOJE)
        self.assertEqual((p.diffs[0]["para"], p.risco), (1.1, "medio"))
        for manso in C.campos_mansos:
            self.assertEqual(cs.Conselho().analisar(dias(manso, 900, 3), HOJE), [])

    def test_pouca_gente_teste_e_dia_velho_nao_contam(self):
        for linhas in (dias("bosque", 60, 50, pessoas=4), dias("bosque", 60, 50, origem="teste"), dias("bosque", 60, 50, ha=40), dias("bosque", 10, 9)):
            self.assertEqual(cs.Conselho().analisar(linhas, HOJE), [])
        self.assertEqual(len(cs.Conselho().opinar(dias("bosque", 60, 50, origem="teste"), HOJE, "teste")), 1)

    def test_pouca_caca_pede_mais_uma_criatura(self):
        linhas = dias("bosque", 300, 30, 3) + dias("dentes", 280, 30, 3) + dias("cinzal", 60, 6, 3)
        [p] = cs.Conselho().analisar(linhas, HOJE)
        self.assertEqual((p.alvo_chave, p.diffs[0]["caminho"], p.diffs[0]["para"]), ("campo:cinzal", ["criaturas"], 4))

    def test_depois_do_sim_a_conta_recomeca(self):
        c = cs.Conselho()
        linhas = dias("bosque", 60, 50)
        [p] = c.analisar(linhas, HOJE)
        c.admin.aprovar(p.id, cs.AUTOR, cs.dia_de(HOJE))
        self.assertEqual(c.campo("bosque")["dificuldade"], 0.9)
        self.assertEqual(c.medir_depois(p, linhas, HOJE)["veredito"], "cedo para dizer")
        depois = HOJE + datetime.timedelta(days=20)
        self.assertEqual(c.analisar(linhas, depois), [])                         # os números velhos são de outra regra
        novas = linhas + dias("bosque", 100, 8, quando=depois)
        self.assertEqual(c.medir_depois(p, novas, depois)["veredito"], "funcionou")
        c.admin.reverter(p.id, cs.AUTOR, cs.dia_de(depois))
        self.assertEqual(c.campo("bosque")["dificuldade"], 1.0)
        self.assertTrue(c.auditoria.verificar())

    def test_a_constituicao_segura(self):
        def ruim(caminho, de, para, rid="bosque"):
            return C.validar_proposta("campo", [{"caminho": caminho, "de": de, "para": para}], f"campo:{rid}")
        self.assertEqual(ruim(["dificuldade"], 1.0, 1.1), [])
        for x in ((["dificuldade"], 1.0, 1.1, "baixada"), (["dificuldade"], 0.75, 0.6), (["dificuldade"], 1.0, 1.3), (["criaturas"], 3, 5), (["criaturas"], 5, 6), (["nativo"], "a", "b")):
            self.assertTrue(ruim(*x), x)

    def test_guarda_e_volta_igual(self):
        import json
        c = cs.Conselho()
        [p] = c.analisar(dias("bosque", 60, 50), HOJE)
        c.admin.aprovar(p.id, cs.AUTOR, cs.dia_de(HOJE))
        volta = cs.Conselho(json.loads(json.dumps(c.para_guardar())))
        self.assertEqual(volta.para_guardar(), json.loads(json.dumps(c.para_guardar())))
        self.assertTrue(volta.auditoria.verificar())


class TestNoMundo(unittest.TestCase):
    def test_quantas_criaturas_vivem_num_campo(self):
        quer = {"bosque": 5, "mata": 2}
        bicho = BESTIARIO[0]
        z = zv.ZonaViva("campo_aberto", 1, lambda r: (bicho, 1.0, False), lambda c, p: {}, terreno=terreno.da_zona("campo_aberto"),
                        regioes=tuple((r.id, r.centro, r.raio) for r in mapa.REGIOES["campo_aberto"]), por_regiao=5, quantas=lambda r: quer.get(r, 3))
        vivas = Counter(c.regiao for c in z.criaturas if c.viva)
        self.assertEqual((vivas["bosque"], vivas["mata"], vivas["baixada"]), (5, 2, 3))
        self.assertTrue(all(c.renasce_em == zv.RENASCIMENTO for c in z.criaturas if not c.viva))     # ponto vazio espera, não tenta a cada passo
        quer["mata"] = 4
        z.avancar(zv.RENASCIMENTO + 1)
        self.assertEqual(sum(c.viva for c in z.criaturas if c.regiao == "mata"), 4)

    def test_o_sim_do_autor_muda_o_mundo_e_vira_boato(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            g = Jogo(banco=b)
            b.anotar_observacoes(dias("bosque", 60, 50))
            rodar = lambda *a: subprocess.run([sys.executable, "conselho.py", *a, "--banco", d + "/x.db"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", env={"PYTHONIOENCODING": "utf-8", "PATH": ""})
            visto = rodar()
            self.assertIn("1 proposta(s) esperando você", visto.stdout, visto.stderr)
            g.s.ouvir_conselho()
            self.assertEqual(g.s.conselho.campo("bosque")["dificuldade"], 1.0)
            n = len(g.s.eventos)
            self.assertIn("aprovada", rodar("aprovar", "1").stdout)
            g.s.ouvir_conselho()
            self.assertEqual(g.s.conselho.campo("bosque")["dificuldade"], 0.9)
            self.assertEqual(len(g.s.eventos), n + 1)
            self.assertIn("Bosque das Mães", g.s.eventos[-1]["texto"])
            self.assertFalse(any(x.isdigit() for x in g.s.eventos[-1]["texto"]))
            g.s.ouvir_conselho()
            self.assertEqual(len(g.s.eventos), n + 1)                            # contado uma vez só
            self.assertEqual(rodar("aprovar", "1").returncode, 1)
            self.assertIn("revertida", rodar("desfazer", "1").stdout)
            g.s.ouvir_conselho()
            self.assertEqual((g.s.conselho.campo("bosque")["dificuldade"], len(g.s.eventos)), (1.0, n + 2))
            b.fechar()
