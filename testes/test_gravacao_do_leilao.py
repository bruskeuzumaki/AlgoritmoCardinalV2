"""O leilão responde na hora e grava em seguida: moedas, peças e mundo entram no disco juntos, ou não entram."""
import os
import sqlite3
import tempfile
import threading
import time
import unittest
from unittest import mock

from cardinal import foto
from cardinal.ciclo import Ciclo
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_forja_ao_vivo import _ferreiro, _Relogio


class TestGravacaoDoLeilao(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.b = Banco(os.path.join(pasta.name, "x.db"))
        self.addCleanup(self.b.fechar)
        self.relogio = _Relogio()
        self.s = Servico(semente=3, dias=3, relogio=self.relogio, n_jogadores=12, banco=self.b)
        self.ta, self.tb = (self.s.novo_visitante("ferreiro")["token"] for _ in range(2))
        self.va, self.vb = self.s.visitantes[self.ta], self.s.visitantes[self.tb]
        self.vb.moedas = 10_000
        _ferreiro(self.s, self.relogio, self.ta, receita="faca", material="aco")
        self.lote = self.s.leilao_anunciar(self.ta, self.va.obras[-1]["id"], 6, True)["lote"]

    def ligar(self, segundos=60.0, mundo_a_cada=12):
        self.s.iniciar_salvamento(segundos, mundo_a_cada)

        def desligar():
            self.s.parar()
            self.s._fio_do_banco.join(10)
            self.assertFalse(self.s._fio_do_banco.is_alive())
        self.addCleanup(desligar)

    def no_disco(self):
        """(moedas de quem compra, quantas obras tem, lotes abertos no mundo), como está no banco."""
        r = self.b.carregar_personagem(self.tb)
        with self.b._trava:
            dados = self.b._con.execute("SELECT foto FROM mundo_atual").fetchone()[0]
        c, _ = foto.ler(dados, Ciclo(seed=3, n_jogadores=12, ferraria=True))
        return r["moedas"], len(r["obras"]), len(c["ciclo"].mundo.leilao["lotes"])

    def esperar(self, ate):
        fim = time.monotonic() + 10
        while time.monotonic() < fim:
            if ate():
                return
            time.sleep(0.01)
        self.fail("não gravou a tempo")

    def disco_parado(self):
        """O disco só anda quando `solta` é ligado; `chegou` avisa que há uma gravação esperando."""
        solta, chegou, revelar = threading.Event(), threading.Event(), Banco.revelar

        def devagar(negativo):
            chegou.set()
            solta.wait(10)
            return revelar(negativo)
        p = mock.patch.object(Banco, "revelar", staticmethod(devagar))
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(solta.set)
        return solta, chegou

    def test_a_compra_responde_sem_esperar_o_disco_e_e_gravada_em_seguida(self):
        self.assertEqual(self.no_disco(), (10_000, 0, 1))
        solta, chegou = self.disco_parado()
        self.ligar()
        inicio = time.monotonic()
        self.s.leilao_comprar(self.tb, self.lote)
        self.assertLess(time.monotonic() - inicio, 1.0)
        self.assertEqual(len(self.vb.obras), 1)
        self.assertTrue(chegou.wait(5))                              # sem esperar os 60 s do compasso
        self.assertEqual(self.no_disco(), (10_000, 0, 1))            # antes do fim, o disco tem o de antes, inteiro
        solta.set()
        self.esperar(lambda: self.no_disco() == (self.vb.moedas, 1, 0))
        self.assertLess(self.vb.moedas, 10_000)

    def test_quem_compra_durante_a_gravacao_nao_fica_pela_metade(self):
        solta, chegou = self.disco_parado()
        fio = threading.Thread(target=self.s.salvar, kwargs={"com_mundo": True})
        self.vb.moedas = 9_000
        fio.start()
        self.assertTrue(chegou.wait(5))
        with mock.patch.object(self.s, "_gravar_logo"):
            self.s.leilao_comprar(self.tb, self.lote)
        solta.set()
        fio.join(10)
        self.assertEqual(self.no_disco(), (9_000, 0, 1))             # o instante da foto, dos dois lados
        self.s.salvar()                                              # um salvamento comum leva o mundo junto, porque ficou pendente
        self.assertEqual(self.no_disco(), (self.vb.moedas, 1, 0))
        self.assertEqual(self.s.salvar(), {"personagens": 0, "mundo": 0})

    def test_se_o_disco_falha_nada_entra_pela_metade_e_o_proximo_leva_tudo(self):
        antes = self.no_disco()
        with mock.patch.object(self.s, "_gravar_logo"):
            self.s.leilao_comprar(self.tb, self.lote)
        with mock.patch.object(foto, "escrever", side_effect=OSError("disco")), mock.patch("cardinal.persistencia.GRANDE", 10**12):
            with self.assertRaises(OSError):
                self.s.salvar()
        self.assertEqual(self.no_disco(), antes)
        real = self.b._con

        class Cai:
            def __enter__(self): return real.__enter__()
            def __exit__(self, *e): return real.__exit__(*e)
            def __getattr__(self, n): return getattr(real, n)
            def execute(self, sql, *a):
                if sql.startswith("INSERT INTO mundo_atual"):
                    raise sqlite3.OperationalError("disco cheio")
                return real.execute(sql, *a)
        self.b._con = Cai()
        with self.assertRaises(sqlite3.OperationalError):
            self.s.salvar()
        self.b._con = real
        self.assertEqual(self.no_disco(), antes)                     # o personagem já tinha entrado na transação, e voltou com ela
        self.s.salvar()
        self.assertEqual(self.no_disco(), (self.vb.moedas, 1, 0))

    def test_a_falha_de_um_salvamento_comum_nao_esquece_quem_mudou(self):
        self.vb.moedas = 77
        self.s.perfil(self.tb)
        with mock.patch.object(self.b, "salvar_personagens", side_effect=sqlite3.OperationalError("ocupado")), self.assertRaises(sqlite3.OperationalError):
            self.s.salvar()
        self.s.salvar()
        self.assertEqual(self.b.carregar_personagem(self.tb)["moedas"], 77)

    def test_foto_que_falha_sem_troca_nenhuma_nao_impede_salvar_as_pessoas(self):
        self.vb.moedas = 4242
        with mock.patch.object(foto, "escrever", side_effect=OSError("disco")), mock.patch("cardinal.persistencia.GRANDE", 10**12):
            with self.assertRaises(OSError):
                self.s.salvar(com_mundo=True)
            self.s.salvar()
        self.assertEqual(self.b.carregar_personagem(self.tb)["moedas"], 4242)

    def test_o_lote_que_vence_sozinho_tambem_leva_o_mundo_junto(self):
        lance = self.s.leilao_ver(self.tb)["lotes"][0]["proximo_lance"]
        self.s.leilao_lance(self.tb, self.lote, lance)
        self.s.ciclo.dia += 7
        self.s.avancar_dia()                                         # ninguém pediu nada: o dia liquidou
        self.assertEqual(len(self.vb.obras), 1)
        self.s.perfil(self.tb)
        self.s.salvar()                                              # o salvamento comum, de 5 em 5 segundos
        self.assertEqual(self.no_disco(), (10_000 - lance, 1, 0))

    def test_a_caixa_de_quem_estava_fora_e_a_encomenda_devolvida_tambem(self):
        from cardinal import encomenda, leilao
        for guardar, onde in ((leilao.guardar, self.s._leilao), (encomenda.guardar, self.s._encomendas)):
            self.s.salvar(com_mundo=True)
            guardar(onde(), self.vb.pid, 5)
            self.s.perfil(self.tb)
            self.assertTrue(self.s._mundo_pendente)
        self.s.salvar()
        self.s._devolver_encomenda({"de": self.vb.pid, "ouro": 3, "reagentes": 0})
        self.assertTrue(self.s._mundo_pendente)

    def test_muitos_lances_enquanto_o_disco_trabalha_viram_uma_gravacao_so(self):
        solta, chegou = self.disco_parado()
        self.ligar()
        fotos = []
        fotografar = Banco.fotografar
        with mock.patch.object(Banco, "fotografar", staticmethod(lambda c: fotos.append(1) or fotografar(c))):
            for _ in range(30):
                with self.assertRaises(ErroDoServico):
                    self.s.leilao_lance(self.tb, self.lote, 1)
                chegou.wait(5)
            solta.set()
            self.esperar(lambda: not self.s._mundo_pendente and not self.s._salvando.locked())
            time.sleep(0.2)
        self.assertLessEqual(len(fotos), 2)

    def test_o_compasso_continua_mesmo_com_o_leilao_sempre_agitado(self):
        contou, salvar = threading.Event(), self.s.salvar

        def salvar_e_mais_um_lance(**k):
            r = salvar(**k)
            self.s._acordar_banco.set()                              # toda vez que o disco termina, já há outro pedido
            return r
        with mock.patch.object(self.s, "contar_pessoas", side_effect=contou.set), mock.patch.object(self.s, "salvar", side_effect=salvar_e_mais_um_lance):
            self.ligar(segundos=0.3, mundo_a_cada=2)
            self.s._gravar_logo()
            self.assertTrue(contou.wait(10))

    def test_um_pedido_grava_uma_vez_e_o_fio_volta_a_dormir(self):
        with mock.patch.object(self.s, "salvar", wraps=self.s.salvar) as salvar:
            self.ligar()
            self.s._gravar_logo()
            self.esperar(lambda: salvar.call_count)
            time.sleep(0.3)
            self.assertEqual(salvar.call_count, 1)


class TestDonoForaDaMemoria(unittest.TestCase):
    """O servidor reinicia com a peça em leilão, e o lote fecha antes de o dono voltar: há sempre uma peça só."""

    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = os.path.join(pasta.name, "x.db")
        self.relogio = _Relogio()
        self.s = self.abrir()
        self.t = self.s.novo_visitante("ferreiro")["token"]
        _ferreiro(self.s, self.relogio, self.t, receita="faca", material="aco")
        self.obra = dict(self.s.visitantes[self.t].obras[-1])
        self.lote = self.s.leilao_anunciar(self.t, self.obra["id"], 6, True)["lote"]
        self.moedas = self.s.visitantes[self.t].moedas
        self.reabrir()

    def abrir(self):
        b = Banco(self.caminho)
        self.addCleanup(b.fechar)
        return Servico(semente=3, dias=3, relogio=self.relogio, n_jogadores=12, banco=b)

    def reabrir(self):
        self.s.salvar(com_mundo=True)
        self.s.banco.fechar()
        self.s = self.abrir()

    def nas_maos(self, token):
        self.s.perfil(token)
        return [o for o in self.s.visitantes[token].obras if not o["entregue"] and o["nascenca"] == self.obra["nascenca"]]

    def test_vendida_enquanto_o_dono_estava_fora(self):
        tb = self.s.novo_visitante("ferreiro")["token"]
        self.s.visitantes[tb].moedas = 10_000
        self.s.leilao_comprar(tb, self.lote)
        for _ in range(2):                                           # ao voltar, e depois de mais um reinício
            self.assertEqual(self.nas_maos(self.t), [])
            self.assertGreater(self.s.visitantes[self.t].moedas, self.moedas)
            self.assertEqual(len(self.nas_maos(tb)), 1)
            self.reabrir()

    def test_venceu_sem_lance_enquanto_o_dono_estava_fora(self):
        self.s.ciclo.dia += 7
        self.s.avancar_dia()
        self.reabrir()
        for _ in range(2):
            self.assertEqual(len(self.nas_maos(self.t)), 1)
            self.assertEqual(self.s.visitantes[self.t].moedas, self.moedas)
            self.reabrir()

    def test_mundo_refeito_devolve_a_peca(self):
        self.s.mundo_id = "outro"
        self.s.ciclo.mundo.leilao = {}
        self.assertEqual(len(self.nas_maos(self.t)), 1)


if __name__ == "__main__":
    unittest.main()
