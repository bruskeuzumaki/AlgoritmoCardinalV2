"""O primeiro capítulo: o caminho do ferreiro, de Ória até a porta do Depósito. Duas partes que se aceitam ou se recusam."""
import json
import re
import unittest

from cardinal import andar, chamados, estrada, historia, informante, jornada, masmorra, obras, progressao
from cardinal.bestiario import BESTIARIO
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo
from testes.test_obras import crua

BICHO = {m.id: m for m in BESTIARIO}
CAMPO = {r.id: r for r in jornada.mapa.REGIOES["campo_aberto"]}


class Caminho(Jogo):
    """Um Aprendiz que acabou de ouvir Ória."""

    def __init__(self, passo=len(jornada.TUTORIAL)):
        super().__init__()
        self.t, self.zid, self.v = self.novo("aprendiz")
        self.v.jornada.update(passo=passo, fatos=["fim"])

    def ver(self):
        return self.s.entradas_da_zona(self.zid, self.t, [], 0)["jornada"]

    def qual(self):
        return self.ver()["qual"]

    def cacar(self, campo, n, monstro=None):
        for _ in range(n):
            jornada.abateu(self.v.jornada, campo, monstro or CAMPO[campo].nativo)

    def fins(self):
        self.ver()
        return [e for e in self.s.zonas_compartilhadas["campo_aberto"]["viva"].eventos if e["tipo"] == "jornada"]


class TestTextos(unittest.TestCase):
    def test_regras_da_historia(self):
        for x in [x for o in historia.OFERTAS for x in o] + [historia.DEPOIS_DO_CAPITULO, *historia.FIM_DO_CAPITULO]:
            self.assertIsNone(re.search(r"[\d{}_]", x), x)
            for p in ("sorte", "juramentado", "trinco", "velkar", "faísca", "velandro", "aldric"):
                self.assertNotIn(p, x.lower(), x)
        self.assertEqual(len(historia.OFERTAS), len(jornada.PARTES))
        self.assertEqual(len(historia.PROCURE), len(jornada.PARTES))

    def test_a_tarefa_diz_a_conta_certa(self):
        for campo, (n, _) in jornada.CACA.items():
            x = historia.FAZER[jornada.PASSOS.index(campo)]
            self.assertIn(f" {n} ", x)
            self.assertIn({"coelho_chifrudo": "coelhos", "lobo_cinzento": "lobos", "javali_de_ferro": "javalis"}[CAMPO[campo].nativo], x)

    def test_a_conta_e_as_moedas_sao_as_do_chamado_do_campo(self):
        dele = {c["onde"]: (c["objetivo"]["total"], c["moedas"]) for c in chamados.CHAMADOS if c["objetivo"]["tipo"] == "caca"}
        self.assertEqual(jornada.CACA, {k: dele[k] for k in jornada.CACA})

    def test_as_partes_cobrem_tudo_depois_do_tutorial(self):
        self.assertEqual([jornada.parte_de(n) for n in range(len(jornada.PASSOS) + 1)], [None] * 9 + [0] * 8 + [1] * 8 + [None])


class TestOferta(unittest.TestCase):
    def test_espera_resposta_e_nada_anda_sem_ela(self):
        g = Caminho()
        r = g.ver()
        self.assertEqual((r["qual"], r["quieta"], r["oferta"]["quem"], r["fazer"]), ("oferta", False, "oria", historia.PROCURE[0]))
        g.v.fornalhas.append("pouso")
        self.assertEqual(g.qual(), "oferta")

    def test_recusar_nao_custa_nada_e_da_para_mudar_de_ideia(self):
        g = Caminho()
        g.s.responder_oferta(g.t, "ferreiro", False)
        r = g.ver()
        self.assertTrue(r["quieta"] and r["oferta"]["recusou"])
        g.s.responder_oferta(g.t, "ferreiro", True)
        self.assertEqual((g.qual(), g.ver()["passo"], g.ver()["total"]), ("fogo_pouso", 1, 8))

    def test_largar_no_meio_guarda_o_que_se_fez(self):
        g = Caminho()
        g.s.responder_oferta(g.t, "ferreiro", True)
        g.v.fornalhas.append("pouso")
        self.assertEqual(g.qual(), "campina")
        g.cacar("campina", 2)
        g.s.seguir_jornada(g.t, False)
        self.assertTrue(g.ver()["quieta"])
        g.cacar("campina", 3)                                    # largada, não conta
        self.assertEqual(g.s.seguir_jornada(g.t, True)["seguindo"], True)
        self.assertEqual((g.qual(), g.ver()["feitos"]), ("campina", 2))

    def test_quem_dispensou_o_tutorial_tambem_pode_aceitar(self):
        g = Caminho()
        g.v.jornada["dispensada"] = True
        self.assertTrue(g.ver()["quieta"])
        g.s.responder_oferta(g.t, "ferreiro", True)
        self.assertEqual(g.qual(), "fogo_pouso")

    def test_respostas_tortas(self):
        g = Caminho()
        for torto in (("volta", True), (None, True), ([], True), ("ferreiro", None), ("ferreiro", 1)):
            with self.assertRaises(ErroDoServico):
                g.s.responder_oferta(g.t, *torto)
        g.s.responder_oferta(g.t, "ferreiro", True)
        with self.assertRaises(ErroDoServico):
            g.s.responder_oferta(g.t, "ferreiro", True)          # já aceita: não há oferta


class TestCaminho(unittest.TestCase):
    def test_de_oria_a_porta(self):
        g = Caminho()
        s, v = g.s, g.v
        e = v.estrada
        moedas = v.moedas
        s.responder_oferta(g.t, "ferreiro", True)
        v.fornalhas.append("pouso")
        self.assertEqual(g.qual(), "campina")
        g.cacar("campina", 5)
        g.cacar("campina", 3, "lobo_cinzento")                    # bicho de fora não conta
        g.cacar("bosque", 5)                                     # nem o campo que ainda não chegou
        self.assertEqual((g.ver()["feitos"], g.ver()["total_do_passo"]), (5, 6))
        g.cacar("campina", 1)
        self.assertEqual((g.qual(), v.moedas - moedas), ("cinzal", 12))
        jornada.viver(g.v.jornada, "cinzal")                     # a missão por dentro está em test_cinzal.py
        v.fornalhas.append("lago")
        g.ver()
        r = g.ver()
        self.assertEqual(r["qual"], "prova")
        self.assertEqual((r["fazer"], r["total_do_passo"], r["marca"]), ("Chegue ao nível 6 para provar uma classe", 6, None))
        e["nivel"] = 6
        self.assertEqual(g.ver()["fazer"], historia.FAZER[jornada.PASSOS.index("prova")])
        estrada.provar(e, "mago")
        self.assertEqual(g.qual(), "bosque")
        g.cacar("bosque", 5)
        self.assertEqual(g.qual(), "dentes")
        g.cacar("dentes", 5)
        self.assertEqual((g.qual(), g.ver()["feitos"]), ("pedreira", 0))
        v.fornalhas.append("pedreira")
        self.assertEqual((g.qual(), g.ver()["feitos"]), ("pedreira", 1))
        g.por(v, next(x for x in andar.VEIOS if x.id == "pedreira").pos)
        s.ciclo.mundo.veios["pedreira"] = {**s.ciclo.mundo.veios["pedreira"], **{k: 0 for k in s.ciclo.mundo.veios["pedreira"] if k in ("tem", "resta", "reserva")}}
        try:
            s.extrair_veio(g.t, g.zid)
        except ErroDoServico:
            pass                                                 # seco por causa dos outros: o golpe vale do mesmo jeito
        r = g.ver()
        self.assertEqual((r["qual"], r["oferta"]["quem"]), ("oferta", "mestra"))
        s.responder_oferta(g.t, "volta", True)
        self.assertEqual((g.qual(), g.ver()["passo"], g.ver()["total"]), ("melhor", 1, 8))
        jornada.forjou(v.jornada, 40.0)
        self.assertEqual(g.qual(), "charneca")
        g.cacar("charneca", 6)
        self.assertEqual(g.qual(), "livro")
        g.por(v, jornada.MESTRA)
        s.quadro_da_guilda(g.t)
        self.assertEqual(g.qual(), "lombada")
        g.cacar("lombada", 3)
        self.assertEqual((g.qual(), v.moedas - moedas), ("classe", 130))
        e["degrau"] = "normal"
        self.assertEqual(g.qual(), "porta")
        g.por(v, masmorra.DIANTE_DA_BOCA)
        self.assertEqual((g.qual(), g.ver()["fazer"]), ("fundo", historia.FAZER[-1]))
        v.vestigios.append("martelo")                            # foi lá embaixo, e voltou ao campo
        self.assertEqual((g.qual(), g.ver()["fazer"], g.ver()["marca"]), ("depois", historia.DEPOIS_DO_CAPITULO, None))
        fins = g.fins()
        self.assertEqual([x["fim"] for x in fins], [False] * (len(fins) - 1) + [True])
        self.assertEqual(fins[-1]["letreiro"], historia.FIM_DO_CAPITULO[0])
        self.assertEqual([x["treme"] for x in fins].count(True), 2)
        json.dumps(v.jornada)

    def test_quem_ja_acendeu_o_fogo_ouve_os_dois_lugares(self):
        g = Caminho()
        g.v.fornalhas += ["pouso", "lago"]
        g.s.responder_oferta(g.t, "ferreiro", True)
        g.ver()
        g.cacar("campina", 6)
        g.ver()
        jornada.viver(g.v.jornada, "cinzal")                     # a missão por dentro está em test_cinzal.py
        g.ver()
        e = g.fins()[-1]
        fim = lambda p: historia.JORNADA[jornada.PASSOS.index(p)][2]
        self.assertEqual(e["texto"], fim("cinzal") + " " + fim("fogo_lago"))
        self.assertIn(" · ", e["tarefa"])

    def test_melhor_que_a_primeira(self):
        aceita = {**jornada.nova(), "passo": jornada.PASSOS.index("melhor"), "partes": {"volta": "aceita"}}
        def serve(primeira, nota):
            d = json.loads(json.dumps({**aceita, **({} if primeira is None else {"primeira": primeira})}))
            jornada.forjou(d, nota)
            return "melhor" in d["fatos"]
        self.assertEqual([serve(40.0, 41.0), serve(40.0, 39.0), serve(75.0, 50.0), serve(None, 20.0)], [True, False, True, True])
        d = jornada.nova()
        jornada.forjou(d, 33.0)
        jornada.forjou(d, 80.0)
        self.assertEqual((d["primeira"], d["fatos"]), (33.0, []))      # fora da hora, só a régua fica

    def test_quem_ja_tem_classe_passa_pela_prova_e_pela_escolha(self):
        for subida in ({}, {"degrau": "normal", "nivel": 1, "prova": ""}):
            d = {**jornada.nova(), "passo": jornada.PASSOS.index("prova"), "partes": {"ferreiro": "aceita"}}
            jornada.andar_nela(d, abates=0, moedas=0, obras=[], pid="a", fornalhas=[], ouvido=informante.novo(), subida=subida)
            self.assertEqual(jornada.PASSOS[d["passo"]], "bosque")

    def test_o_chamado_do_mesmo_campo_espera(self):
        g = Caminho(jornada.PASSOS.index("campina"))
        g.v.jornada["partes"]["ferreiro"] = "aceita"
        g.por(g.v, CAMPO["campina"].centro)
        self.assertIsNone(g.s.entradas_da_zona(g.zid, g.t, [], 0)["janela"])
        g.cacar("campina", 6)
        g.r.t += 2.0
        g.ver()
        self.assertIn("chamado:campina"[len(chamados.PREFIXO):], g.s._chamado_de(g.t)["descansa"])

    def test_so_o_que_a_tabela_pede_leva_ao_nivel_da_escolha_com_qualquer_lamina(self):
        """Mais poder dá menos experiência por bicho: quem forja bem não pode parar no meio da história por isso."""
        for primeira, segunda in ((0.0, 1.0), (50.0, 60.0), (80.0, 90.0), (100.0, 100.0)):
            g = Caminho()
            s, v = g.s, g.v
            def empunhar(nota, n):
                o = obras.completar({**crua(nota=nota), "id": n, "autor": v.pid}, "normal")
                v.obras.append(o)
                v.empunhada = n
                s._pesar_a_arma(v)
            def cacar(monstro, n):
                for _ in range(n):
                    s._viver(v, progressao.xp_de_abate(BICHO[monstro].perigo, 1.0, v.combatente.poder, False))
                    s._pesar_a_arma(v)
            cacar("coelho_chifrudo", 3)
            empunhar(primeira, 1)
            cacar("lobo_cinzento", 1)
            s._viver(v, estrada.POR_PASSO * len(jornada.TUTORIAL))
            for p in jornada.PASSOS[len(jornada.TUTORIAL):jornada.PASSOS.index("classe")]:
                if p in jornada.CACA:
                    cacar(CAMPO[p].nativo, jornada.CACA[p][0])
                if p == "cinzal":
                    self.assertGreaterEqual(v.estrada["nivel"], dict(estrada.FERRAMENTAS)["passo_para_o_lado"], (primeira, segunda))     # a loba salta: quem chega já sabe sair do lugar
                    s._decidiu_no_cinzal(v.pid, "poupou")
                if p == "melhor":
                    empunhar(segunda, 2)
                if p == "prova":
                    self.assertGreaterEqual(v.estrada["nivel"], estrada.PROVA, (primeira, segunda))
                s._viver(v, jornada.XP_DA_PARTE)
            self.assertGreaterEqual(v.estrada["nivel"], estrada.ESCOLHE, (primeira, segunda))

    def test_quem_cacou_antes_de_falar_com_a_mestra_ainda_ouve_do_ferreiro(self):
        g = Caminho(0)
        g.v.jornada["fatos"] = []
        g.v.vitorias = 3
        g.por(g.v, jornada.MESTRA)
        g.s.quadro_da_guilda(g.t)
        e = g.fins()[-1]
        self.assertTrue(e["treme"])
        self.assertEqual(e["texto"], historia.JORNADA[0][2] + " " + historia.JORNADA[1][2])


if __name__ == "__main__":
    unittest.main()
