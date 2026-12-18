"""O acervo (conteúdo em arquivos) e os chamados: a missão que se abre onde a pessoa está."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from cardinal import acervo, bestiario, chamados as ch, mapa
from cardinal.servico import CONTRATOS, ErroDoServico
from testes.test_divida import Jogo

CENTRO = {r.id: r.centro for r in mapa.REGIOES["campo_aberto"]}


class TestAcervo(unittest.TestCase):
    def test_outro_mundo_e_outra_pasta(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "lua").mkdir()
            (Path(d) / "lua" / "criaturas.json").write_text('{"a": 1}', encoding="utf-8")
            self.assertEqual(acervo.ler("criaturas", "lua", Path(d)), {"a": 1})
            with self.assertRaisesRegex(acervo.ErroNoAcervo, "falta o arquivo"):
                acervo.ler("contratos", "lua", Path(d))
            (Path(d) / "lua" / "contratos.json").write_text('[\n{"id": }]', encoding="utf-8")
            with self.assertRaisesRegex(acervo.ErroNoAcervo, "linha 2"):
                acervo.ler("contratos", "lua", Path(d))
            (Path(d) / "lua" / "x.json").write_text('{"a": 1, "a": 2}', encoding="utf-8")
            with self.assertRaisesRegex(acervo.ErroNoAcervo, "duas vezes"):
                acervo.ler("x", "lua", Path(d))

    def test_ficha_torta_diz_o_que_ha_de_errado(self):
        boa = {"id": "a", "n": 1}
        for xs, erro in (({}, "lista"), ([1], "precisa de um id"), ([boa, boa], "se repete"), ([{"id": "a"}], "falta n"),
                         ([{**boa, "m": 2}], "desconhecido: m"), ([{"id": "a", "n": True}], "não pode ser")):
            with self.assertRaisesRegex(acervo.ErroNoAcervo, erro):
                acervo.fichas(xs, "coisa", {"n": int})

    def test_criatura_torta(self):
        boa = acervo.ler("criaturas")["criaturas"][0]
        for troca in ({"zona": "lua"}, {"perigo": 3}, {"solta": {"ouro": 0.5}}, {"raridade_max": "divina"}):
            with self.assertRaises(acervo.ErroNoAcervo):
                bestiario.conferir([{**boa, **troca}], bestiario.MATERIAIS_DE_MONSTRO)

    def test_chamado_torto(self):
        boa = acervo.ler("chamados")[0]
        for troca in ({"onde": "lua"}, {"objetivo": {"tipo": "voar"}}, {"objetivo": {"tipo": "caca", "monstro": "rei_golem", "total": 1}},
                      {"objetivo": {"tipo": "chegar", "regiao": boa["onde"]}}, {"moedas": -1}):
            with self.assertRaises(acervo.ErroNoAcervo):
                ch.conferir([{**boa, **troca}])


class TestTextos(unittest.TestCase):
    def test_textos(self):
        for x in [x for c in ch.CHAMADOS for x in (c["titulo"], c["texto"], c["fim"])] + [x for c in CONTRATOS for x in (c["titulo"], c["texto"])]:
            self.assertIsNone(re.search(r"[\d{}_]", x), x)
            for p in ("sorte", "juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro"):
                self.assertNotIn(p, x.lower(), x)

    def test_todo_campo_tem_um_chamado(self):
        self.assertEqual({c["onde"] for c in ch.CHAMADOS if c["objetivo"]["tipo"] == "caca"}, set(CENTRO))


class TestChamados(unittest.TestCase):
    def jogo(self, onde="mata", passo=ch.PRIMEIRO_PASSO):
        g = Jogo()
        t, zid, v = g.novo()
        v.jornada["passo"] = passo
        g.por(v, CENTRO[onde])
        return g, t, zid, v

    def ver(self, g, t, zid):
        return g.s.entradas_da_zona(zid, t, [], 0)

    def test_abre_onde_se_esta_aceita_cumpre_e_recebe_ali_mesmo(self):
        g, t, zid, v = self.jogo()
        j = self.ver(g, t, zid)["janela"]
        self.assertEqual((j["id"], j["objetivo"]), ("chamado:uivo_perto", "Abater 4 Lobos Cinzentos"))
        r = g.s.responder_chamado(t, j["id"], True)
        self.assertEqual((r["chamados"][0]["feitos"], r["chamados"][0]["regioes"][0]), (0, "mata"))
        self.assertIsNone(self.ver(g, t, zid)["janela"])
        self.assertEqual(g.s.quadro_da_guilda(t)["meus"], [])           # não é da Mestra
        with self.assertRaises(ErroDoServico):
            g.s.entregar_pedido(t, j["id"])
        antes = v.moedas
        for _ in range(4):
            g.s._progresso_de_caca(v, "campo_aberto", "lobo_cinzento")
        self.ver(g, t, zid)
        r = self.ver(g, t, zid)
        fim = [e for e in r["eventos"] if e["tipo"] == "chamado_cumprido"]
        self.assertEqual((len(fim), fim[0]["moedas"], v.moedas - antes, v.aceitos, r["chamados"]), (1, 16, 16, {}, []))
        json.dumps(v.aceitos)

    def test_quem_acabou_de_acordar_ve_uma_coisa_de_cada_vez(self):
        g, t, zid, v = self.jogo(passo=0)
        self.assertIsNone(self.ver(g, t, zid)["janela"])
        g.s.seguir_jornada(t, False)
        self.assertIsNotNone(self.ver(g, t, zid)["janela"])

    def test_sem_caca_no_campo_nao_ha_chamado(self):
        g, t, zid, v = self.jogo()
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        viva.criaturas = [c for c in viva.criaturas if c.monstro is None or c.monstro.id != "lobo_cinzento"]
        self.assertIsNone(self.ver(g, t, zid)["janela"])

    def test_respostas_tortas(self):
        g, t, zid, v = self.jogo()
        cid = self.ver(g, t, zid)["janela"]["id"]
        for torto in (("chamado:dentes", True), (None, True), ([], True), (cid, None), (cid, 1)):
            with self.assertRaises(ErroDoServico):
                g.s.responder_chamado(t, *torto)
        g.s.responder_chamado(t, cid, False)
        with self.assertRaisesRegex(ErroDoServico, "já passou"):
            g.s.responder_chamado(t, cid, True)

    def test_abandonar_nao_mancha_a_palavra(self):
        g, t, zid, v = self.jogo()
        cid = self.ver(g, t, zid)["janela"]["id"]
        g.s.responder_chamado(t, cid, True)
        divida = json.dumps(v.divida)
        g.s.abandonar_pedido(t, cid)
        self.assertEqual((v.aceitos, json.dumps(v.divida)), ({}, divida))


class TestORitmo(unittest.TestCase):
    def olhar(self, m, t, pode=True, pos=CENTRO["mata"], aceitos=(), caravana=None, bichos=3):
        c = ch.olhar(m, t, pode, pos, dict.fromkeys(aceitos, {}), lambda monstro, r: bichos, caravana)
        return c and c["id"]

    def test_nunca_na_luta_nunca_duas_seguidas_e_recusada_demora(self):
        m = ch.novo()
        self.assertIsNone(self.olhar(m, 0, pode=False))
        self.assertEqual(self.olhar(m, 1), "uivo_perto")
        ch.fechar(m, 2, "recusou")
        self.assertIsNone(self.olhar(m, 3, caravana=CENTRO["mata"]))
        self.assertEqual(self.olhar(m, 2 + ch.ENTRE, caravana=CENTRO["mata"]), "roda_que_range")
        ch.fechar(m, 100, "recusou")
        self.assertIsNone(self.olhar(m, 500))
        self.assertEqual(self.olhar(m, 2 + ch.DESCANSA["recusou"]), "uivo_perto")

    def test_a_luta_fecha_a_janela_e_o_tempo_tambem(self):
        for t, pode in ((5, False), (1 + ch.FICA, True)):
            m = ch.novo()
            self.olhar(m, 1)
            self.assertIsNone(self.olhar(m, t, pode))
            self.assertIsNone(m["aberta"])

    def test_chegar(self):
        a = ch.aceito(ch.qual("ver_os_dentes"))
        self.assertFalse(ch.andamento(a, CENTRO["barranco"], 0.0))
        self.assertTrue(ch.andamento(a, CENTRO["dentes"], 0.0))
        self.assertEqual(mapa.regioes_da_missao(a), ["dentes"])

    def test_ao_lado_da_caravana_so_conta_o_que_se_anda_depois(self):
        a = ch.aceito(ch.qual("roda_que_range"), 50.0)
        self.assertFalse(ch.andamento(a, (0, 0), 50.0))
        self.assertEqual(a["feitos"], 0)
        ch.andamento(a, (0, 0), 90.0)
        self.assertFalse(ch.andamento(a, (0, 0), 10.0))                  # outra viagem: a conta dela recomeçou
        self.assertEqual(a["feitos"], 50)
        self.assertTrue(ch.andamento(a, (0, 0), 80.0))


if __name__ == "__main__":
    unittest.main()
