"""A estrada: todos acordam como Aprendiz, sobem vivendo, provam, escolhem, e a raridade vem sem aviso."""
import json
import tempfile
import unittest

from cardinal import estrada, mapa
from cardinal.caminhos import CAMINHOS
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import Jogo
from testes.test_zona_viva import _Relogio


def em(degrau, nivel=1, **k):
    return {**estrada.nova(), "degrau": degrau, "nivel": nivel, **k}


class TestRegras(unittest.TestCase):
    def test_subir_nunca_tira_forca(self):
        for c in estrada.ESTRADAS:
            antes = 0.0
            for d in estrada.DEGRAUS:
                for n in range(1, estrada.NIVEIS[d] + 1):
                    p = estrada.poder(em(d, n), c)
                    self.assertGreater(p, antes, (c, d, n))
                    antes = p

    def test_a_rara_chega_onde_os_caminhos_prontos_estavam(self):
        for c in ("guerreiro", "mago", "cacador", "sacerdotisa"):
            f = CAMINHOS[c]
            sabe = {h.id for h in estrada.habilidades(em("rara", f.nivel), c)}
            self.assertLessEqual(set(f.habilidades), sabe | ({"golpe_firme"} if c != "guerreiro" else set()))
            self.assertAlmostEqual(estrada.poder(em("rara", 3), c), 3.23, places=1)

    def test_as_ferramentas_vem_uma_de_cada_vez_e_ficam(self):
        ids = lambda e, c="aprendiz": [h.id for h in estrada.habilidades(e, c)]
        self.assertEqual(ids(em("aprendiz", 1)), ["golpe_firme"])
        self.assertEqual(ids(em("aprendiz", 5)), ["golpe_firme", "guarda", "folego", "passo_para_o_lado"])
        self.assertIn("guarda", ids(em("rara"), "mago"))
        self.assertNotIn("golpe_firme", ids(em("normal"), "mago"))
        for c in estrada.ESTRADAS:
            self.assertLessEqual(len(ids(em("rara", 6), c)), 10)              # cabem nas teclas

    def test_prova_no_seis_e_escolhe_no_oito(self):
        for n, faz in ((5, estrada.provar), (7, estrada.escolher)):
            with self.assertRaises(estrada.ErroDaEstrada):
                faz(em("aprendiz", n), "mago")
        with self.assertRaises(estrada.ErroDaEstrada):
            estrada.escolher(em("aprendiz", 8), "ferreiro")                   # é ofício: não se escolhe aqui
        e = em("aprendiz", 8)
        estrada.provar(e, "mago")
        estrada.escolher(e, "cacador")
        self.assertEqual((e["degrau"], e["nivel"], e["prova"]), ("normal", 1, ""))      # a primeira classe é comum
        with self.assertRaises(estrada.ErroDaEstrada):
            estrada.escolher(e, "mago")

    def test_a_raridade_vem_de_viver_e_ninguem_avisa(self):
        e = em("normal", 8)
        self.assertEqual(estrada.ganhar(e, "guerreiro", 500.0), [])            # experiência sozinha não muda a raridade
        e["contas"] = dict(estrada.ESTRADAS["guerreiro"]["pede"]["incomum"])
        [m] = estrada.ganhar(e, "guerreiro", 0.1)
        self.assertEqual((e["degrau"], e["nivel"], m["aprendeu"]), ("incomum", 1, ["Lâmina Ressoante"]))
        for c in estrada.ESTRADAS:
            visto = json.dumps(estrada.para_ver(em("normal", 3, contas={"abates": 59}), c), ensure_ascii=False)
            for segredo in ("abates", "59", "incomum", "rara", "contas", "pede"):
                self.assertNotIn(segredo, visto)

    def test_as_duas_arvores(self):
        e = em("aprendiz", 4)
        self.assertEqual(estrada.para_ver(e, "aprendiz")["oficio"], [])
        self.assertEqual(estrada.forjou(e, 90.0, True), [])                    # peça trincada não abre nada
        self.assertIn("ofício", estrada.forjou(e, 30.0, False)[0]["titulo"])
        self.assertEqual(estrada.teto_do_oficio(e), "normal")
        for _ in range(12):
            estrada.forjou(e, 70.0, False)
        self.assertEqual(estrada.teto_do_oficio(e), "incomum")
        self.assertEqual(e["degrau"], "aprendiz")                             # uma árvore não empurra a outra
        self.assertEqual([n["situacao"] for n in estrada.para_ver(e, "aprendiz")["oficio"]], ["feito", "agora", "veu"])


class TestNoMundo(unittest.TestCase):
    def ate(self, g, v, nivel):
        while v.estrada["nivel"] < nivel:
            g.s._viver(v, 5.0)

    def test_do_primeiro_coelho_a_primeira_classe(self):
        g = Jogo()
        t, zid, v = g.novo("aprendiz")
        g.por(v, mapa.REGIOES["campo_aberto"][3].centro)
        viva = g.s.zonas_compartilhadas["campo_aberto"]["viva"]
        for _ in range(12):
            c = next(c for c in viva.criaturas if c.viva and c.monstro.id == "lobo_cinzento")
            viva._ferir(g.j(v), c, 1e6, "teste")
            c.renasce_em = 0.0
            viva.avancar(viva.t + 0.1)
        self.assertGreater(v.estrada["nivel"], 1)
        r = g.passo(t, zid)
        subiu = [e for e in r["eventos"] if e["tipo"] == "estrada"]
        self.assertIn("guarda", [h["id"] for h in subiu[-1]["barra"]])
        with self.assertRaises(ErroDoServico):
            g.s.na_estrada(t, "escolher", "mago")
        self.ate(g, v, 6)
        for c in viva.criaturas:
            c.ameaca, c.alvo, c.estado = {}, None, "ociosa" if c.viva else c.estado
        p = g.s.na_estrada(t, "provar", "cacador")
        self.assertEqual((p["preset"], p["estrada"]["degrau"], p["estrada"]["prova"]), ("cacador", "aprendiz", "cacador"))
        self.assertEqual(g.j(v).cb.caminho, "cacador")
        g.s.na_estrada(t, "provar", "aprendiz")
        self.ate(g, v, 8)
        p = g.s.na_estrada(t, "escolher", "mago")
        self.assertEqual(p["estrada"]["degrau"], "comum")
        self.assertGreater(g.j(v).reserva, 0.0)                               # o calor dele começa agora
        g.passo(t, zid, .1, {"tipo": "habilidade", "id": "guarda"})
        self.assertGreater(g.j(v).defesa_ate, viva.t)
        antes = g.j(v).hp
        c = next(c for c in viva.criaturas if c.viva)
        viva._acertar(c, g.j(v), 1.0, "teste")
        self.assertEqual(v.estrada["contas"]["segurou"], 1)
        self.assertLess(antes - g.j(v).hp, 10)
        for a, c in (("provar", "cacador"), ("escolher", "cacador"), ("subir", "mago"), ("provar", ["x"])):
            with self.assertRaises(ErroDoServico):
                g.s.na_estrada(t, a, c)

    def test_folego_so_para_quem_esta_ferido(self):
        g = Jogo()
        t, zid, v = g.novo("aprendiz")
        self.ate(g, v, 3)
        usar = {"tipo": "habilidade", "id": "folego"}
        self.assertTrue(any(e["tipo"] == "falhou" for e in g.passo(t, zid, .1, usar)["eventos"]))
        g.j(v).hp = 40.0
        g.j(v).ultimo_dano = g.j(v).gcd + 99
        g.passo(t, zid, .1, usar)
        self.assertGreater(g.j(v).hp, 69.0)

    def test_guarda_no_banco_e_quem_ja_existia_continua(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            s = Servico(semente=3, dias=5, relogio=_Relogio(), n_jogadores=8, banco=b)
            novo, pronto = s.novo_visitante("aprendiz")["token"], s.novo_visitante("mago")["token"]
            s._viver(s.visitantes[novo], 30.0)
            nivel = s.visitantes[novo].estrada["nivel"]
            s.salvar()
            antigo = b.carregar_personagem(novo)
            del antigo["estrada"]
            antigo["xp"] = 60.0
            b.salvar_personagens({"de_antes": antigo})
            s.visitantes.clear()
            self.assertEqual(s.perfil(novo)["estrada"]["nivel"], nivel)
            p = s.perfil(pronto)
            self.assertTrue(p["estrada"]["pronto"])
            self.assertEqual(round(p["poder"], 1), 3.2)
            self.assertGreater(s.perfil("de_antes")["estrada"]["nivel"], 3)    # o que o aprendiz de antes viveu conta
            b.fechar()

    def test_no_mundo_oficial_todos_comecam_do_comeco(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            b.tornar_oficial()
            s = Servico(semente=3, dias=2, relogio=_Relogio(), n_jogadores=8, banco=b)
            with self.assertRaises(ErroDoServico):
                s.novo_visitante("mago")
            s.nivel_de_teste = 8                                              # nem por engano
            self.assertEqual(s.perfil(s.novo_visitante("aprendiz")["token"])["estrada"]["nivel"], 1)
            self.assertIn("token", s.novo_visitante("aprendiz"))
            b.fechar()


if __name__ == "__main__":
    unittest.main()
