"""O que passa entre um personagem e o mundo chega ao disco dos dois lados, no salvamento comum (de 5 em 5 segundos)."""
import os
import tempfile
import unittest

from cardinal import foto, historia, obras
from cardinal import guardiao as gd
from cardinal.andar import VEIOS
from cardinal.ciclo import Ciclo
from cardinal.persistencia import Banco
from testes.test_divida import Jogo
from testes.test_guardiao import crua


class TestTrocas(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.b = Banco(os.path.join(pasta.name, "x.db"))
        self.addCleanup(self.b.fechar)
        self.g = Jogo(banco=self.b)
        self.s = self.g.s
        self.t, self.zid, self.v = self.g.novo()
        self.s.salvar(com_mundo=True)
        self.assertFalse(self.s._mundo_pendente)

    def disco(self):
        """(personagem, ciclo), como ficariam se o servidor caísse logo depois do salvamento comum."""
        self.assertGreater(self.s.salvar()["mundo"], 0)
        c = foto.ler(self.b._con.execute("SELECT foto FROM mundo_atual").fetchone()[0], Ciclo(seed=3, n_jogadores=8, ferraria=True))[0]["ciclo"]
        self.assertFalse(self.s._mundo_pendente)
        return self.b.carregar_personagem(self.t), c

    def urgente(self):
        """Pediu para gravar já, sem esperar o compasso."""
        self.assertTrue(self.s._acordar_banco.is_set())
        self.s._acordar_banco.clear()

    def test_o_elo_sai_das_maos_e_entra_na_corrente(self):
        self.s._do_guardiao["ensaio"] = 1
        self.g.por(self.v, gd.PEDREIRA)
        self.v.obras.append(obras.completar({**crua(nota=60), "id": 1, "autor": self.v.pid}, "normal"))
        self.s.pedreira(self.t, self.zid)                              # olhar não grava nada
        self.assertFalse(self.s._mundo_pendente)
        self.s.pedreira(self.t, self.zid, "elo", 1)
        self.urgente()
        r, c = self.disco()
        self.assertEqual(([o for o in r["obras"] if not o["entregue"]], c.mundo.guardiao["elos"]), ([], 1))

    def test_o_ferro_da_caravana_e_a_ajuda_de_quem_a_acompanhou(self):
        antes = self.v.moedas
        with self.s.trava:
            self.s.zonas_compartilhadas["campo_aberto"]["caravana"].ao_chegar("vila", 1.0, [self.v.pid])
        r, c = self.disco()
        self.assertGreater(r["moedas"], antes)
        self.assertEqual((c.mundo.guardiao["ferro"], list(c.mundo.guardiao["ajudaram"])), (1, [self.v.pid]))
        with self.s.trava:                                             # a segunda do mesmo dia só paga a pessoa
            self.s.zonas_compartilhadas["campo_aberto"]["caravana"].ao_chegar("vila", 1.0, [self.v.pid])
        self.assertFalse(self.s._mundo_pendente)

    def test_o_guardiao_vencido_fica_vencido_para_o_mundo_e_para_quem_venceu(self):
        self.g.por(self.v, gd.PEDREIRA)
        self.s.acordar_guardiao(3)
        zid = self.s.entrar_na_zona(self.t, "fundo")["zona_viva"]
        z = self.s.zonas_compartilhadas[self.s.zonas_vivas[zid]["zona"]]["viva"]
        j = z.jogadores[self.v.pid]
        j.pos = j.desejado = (0, 31)
        z._acordar()
        z.exausto_ate = z.t + 5
        self.assertFalse(self.s._mundo_pendente)
        with self.s.trava:
            z._ferir(j, z.ele, 1e9, "x")
        self.urgente()
        r, c = self.disco()
        self.assertEqual((r["conquistas"].get("guardiao"), c.mundo.guardiao["estado"]), (1, gd.VENCIDO))

    def test_o_primeiro_a_desfazer_o_juramento_e_um_so(self):
        with self.s.trava:
            self.s._saldou(self.v.pid, "paz")
        self.urgente()
        r, c = self.disco()
        self.assertEqual((r["obras"][-1]["nome"], list(c.mundo.juramentos_desfeitos)), (historia.ESPADA_DO_CAVALEIRO, ["divida"]))
        with self.s.trava:
            self.s._saldou(self.v.pid, "paz")                          # o eco não muda o mundo
        self.assertFalse(self.s._mundo_pendente)

    def test_o_pedido_do_mundo_aceito_abandonado_cumprido_e_vencido(self):
        p = next(p for p in self.s.ciclo.guilda.abertos() if p.exigencia is not None or p.coleta is not None)
        pid = f"pedido:{p.id}"
        no_disco = lambda c: next(q.estado for q in c.guilda.pedidos if q.id == p.id)

        def aceitar():
            p.estado = "com_visitante"
            self.v.aceitos[pid] = {"tipo": "caca", "zona": "campo_aberto", "monstro": "", "feitos": 1, "total": 1, "titulo": "x", "recompensa": 9}
        self.s._info_pedido = lambda q, v: {"disponivel": True, "motivo": "", "receita": "faca", "total": 1, "requisito": "x"}
        self.s.aceitar_pedido(self.t, pid)
        del self.s._info_pedido
        r, c = self.disco()
        self.assertEqual((pid in r["aceitos"], no_disco(c)), (True, "com_visitante"))
        self.s.abandonar_pedido(self.t, pid)
        r, c = self.disco()
        self.assertEqual((pid in r["aceitos"], no_disco(c)), (False, "aberto"))
        aceitar()
        antes = self.v.moedas
        self.s.entregar_pedido(self.t, pid)
        r, c = self.disco()
        self.assertEqual((r["moedas"], no_disco(c)), (antes + 9, "cumprido"))
        aceitar()
        p.expira_em = self.s.ciclo.dia
        self.s.quadro_da_guilda(self.t)
        r, c = self.disco()
        self.assertEqual((pid in r["aceitos"], no_disco(c)), (False, "venceu_com_visitante"))

    def test_a_noticia_contada_e_paga_fica_no_mundo(self):
        from cardinal import informante
        self.g.por(self.v, informante.POSTO)
        self.v.fornalhas.append("vigia")
        sobre = next(x["id"] for x in self.s.informante(self.t, self.zid)["conte"])
        self.assertFalse(self.s._mundo_pendente)
        antes = self.v.moedas
        self.s.informante(self.t, self.zid, "contar", sobre)
        r, c = self.disco()
        self.assertGreater(r["moedas"], antes)
        self.assertEqual(c.mundo.saberes, {sobre: 1})

    def test_o_que_e_frequente_nao_grava_o_mundo_a_toda_hora(self):
        self.g.por(self.v, VEIOS[0].pos)
        self.s.extrair_veio(self.t, self.zid)
        self.v.inventario.append(("pele_de_lobo", "normal"))
        self.s.vender_saque(self.t)
        self.s.aceitar_pedido(self.t, "contrato:lobo_cinzento")
        self.s.abandonar_pedido(self.t, "contrato:lobo_cinzento")
        self.assertFalse(self.s._mundo_pendente)
        self.assertEqual(self.s.salvar()["mundo"], 0)


if __name__ == "__main__":
    unittest.main()
