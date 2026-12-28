"""O arquivo do mundo: o histórico sai da foto, nada se perde e o futuro do mundo não muda."""

import copy
import io
import json
import os
import sqlite3
import tempfile
import unittest
import zlib
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from cardinal import arquivo, foto, persistencia
from cardinal.ciclo import Ciclo
from cardinal.persistencia import Banco, ErroDoMundo
from cardinal.servico import Servico



def em_json(itens):
    return foto.escrever({"itens": list(itens)})


class TestArquivo(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = os.path.join(pasta.name, "x.db")
        for nome, valor in (("MACO", 20), ("MACO_MAXIMO", 50)):          # maços pequenos: muitos em poucos dias
            p = mock.patch.object(arquivo, nome, valor)
            p.start()
            self.addCleanup(p.stop)

    def abrir(self, dias=5, **k):
        b = Banco(self.caminho)
        self.addCleanup(b.fechar)
        return Servico(semente=3, dias=dias, n_jogadores=12, banco=b, **k)

    def sem_banco(self, dias):
        s = Servico(semente=3, dias=5, n_jogadores=12, banco=None)
        for _ in range(dias):
            s.avancar_dia()
        return s

    def tudo(self, s, registro):
        ponta = s.ciclo.arquivados.get(registro)
        return [*(s.banco.ler_arquivo(registro, ponta) if ponta else ()), *getattr(s.ciclo, registro)]

    def igual(self, s, livre):
        """`s` (com arquivo) tem tudo o que `livre` (que nunca arquivou) tem, item por item."""
        self.assertEqual(livre.ciclo.arquivados, {})
        self.assertEqual(s.ciclo.dia, livre.ciclo.dia)
        for r in arquivo.REGISTROS:
            with self.subTest(r):
                self.assertEqual(arquivo.quantos(s.ciclo, r), len(getattr(livre.ciclo, r)))
                self.assertEqual(em_json(self.tudo(s, r)), em_json(getattr(livre.ciclo, r)))

    def test_nada_se_perde_e_o_futuro_e_o_mesmo_mesmo_fechando_e_abrindo(self):
        s = self.abrir()
        for d in range(120):
            s.avancar_dia()
            if d % 7 == 0:
                s.salvar(com_mundo=True)
            if d in (40, 90):
                s.salvar(com_mundo=True)
                s.banco.fechar()
                s = self.abrir()
        livre = self.sem_banco(120)
        self.assertEqual(set(s.ciclo.arquivados), set(arquivo.REGISTROS))         # os quatro foram mesmo arquivados
        self.igual(s, livre)
        self.assertEqual(s.rng.getstate(), livre.rng.getstate())
        self.assertEqual(s.eventos, livre.eventos)                                # nenhum acontecimento público faltou nem se repetiu
        ids = [e.id for e in self.tudo(s, "equipamentos")]
        self.assertEqual(ids, list(range(1, len(ids) + 1)))                       # a numeração das peças nunca recomeça

    def test_a_memoria_e_a_foto_param_de_crescer_com_o_historico(self):
        s = self.abrir()
        for d in range(100):
            s.avancar_dia()
            s.salvar(com_mundo=True)
            for r in arquivo.REGISTROS:
                self.assertLess(len(getattr(s.ciclo, r)), arquivo.MACO)
        guardado, _ = foto.ler(s.banco._con.execute("SELECT foto FROM mundo_atual").fetchone()[0], Ciclo(seed=3, n_jogadores=12, ferraria=True))
        for r in arquivo.REGISTROS:
            self.assertLess(len(getattr(guardado["ciclo"], r)), arquivo.MACO)
        self.assertEqual(guardado["ciclo"].arquivados, s.ciclo.arquivados)

    def test_falha_em_qualquer_ponto_nao_perde_nem_repete(self):
        s = self.abrir()
        for _ in range(30):
            s.avancar_dia()
        antes = {r: em_json(self.tudo(s, r)) for r in arquivo.REGISTROS}
        real = s.banco._con

        class Falha:
            """O banco que cai no comando de número `n` da gravação do mundo."""
            def __init__(self, n):
                self.n = n
            def __enter__(self):
                return real.__enter__()
            def __exit__(self, *e):
                return real.__exit__(*e)
            def __getattr__(self, nome):
                return getattr(real, nome)
            def execute(self, sql, *a):
                if sql.startswith("INSERT"):
                    self.n -= 1
                    if self.n < 0:
                        raise sqlite3.OperationalError("disco cheio")
                return real.execute(sql, *a)

        vista, arquivados = s._cronica_vista, dict(s.ciclo.arquivados)
        linhas = real.execute("SELECT COUNT(*) FROM arquivo").fetchone()[0]
        n, falhas = 0, 0
        while True:
            s.banco._con = Falha(n)
            try:
                s.salvar(com_mundo=True)
                break
            except sqlite3.OperationalError:
                falhas += 1
                s.banco._con = real
                self.assertEqual((s._cronica_vista, s.ciclo.arquivados), (vista, arquivados))
                self.assertEqual(real.execute("SELECT COUNT(*) FROM arquivo").fetchone()[0], linhas)     # a transação voltou inteira
                self.assertEqual({r: em_json(self.tudo(s, r)) for r in arquivo.REGISTROS}, antes)
            n += 1
        s.banco._con = real
        self.assertGreater(falhas, 5)
        self.assertEqual({r: em_json(self.tudo(s, r)) for r in arquivo.REGISTROS}, antes)
        self.igual(s, self.sem_banco(30))

    def test_caiu_depois_do_banco_e_antes_da_memoria(self):
        s = self.abrir()
        for _ in range(30):
            s.avancar_dia()
        with mock.patch.object(arquivo, "soltar", side_effect=RuntimeError("caiu")), self.assertRaises(RuntimeError):
            s.salvar(com_mundo=True)
        s.banco.fechar()
        s = self.abrir()
        self.igual(s, self.sem_banco(30))
        self.assertEqual(s._cronica_vista, len(s.ciclo.cronica))                  # senão os acontecimentos do primeiro dia não sairiam
        for _ in range(20):                                                       # a foto aberta é a mesma que acabou de arquivar a crônica
            s.avancar_dia()
        livre = self.sem_banco(50)
        self.igual(s, livre)
        self.assertEqual(s.eventos, livre.eventos)

    def test_o_que_o_servico_ainda_nao_leu_da_cronica_nao_sai(self):
        s = self.abrir()
        for _ in range(30):
            s.avancar_dia()
        s.ciclo._log("rumor", "ninguém leu isto ainda")
        s.salvar(com_mundo=True)
        self.assertIn("cronica", s.ciclo.arquivados)
        s.avancar_dia()
        self.assertEqual([e["texto"] for e in s.eventos].count("ninguém leu isto ainda"), 1)

    def test_o_que_acontece_enquanto_o_banco_grava_fica_na_memoria(self):
        s = self.abrir()
        for _ in range(30):
            s.avancar_dia()
        revelar = Banco.revelar

        def devagar(negativo):
            for _ in range(5):
                s.avancar_dia()                                                   # a trava está livre: o mundo anda
            return revelar(negativo)
        with mock.patch.object(Banco, "revelar", staticmethod(devagar)):
            s.salvar(com_mundo=True)
        self.igual(s, self.sem_banco(35))
        for _ in range(5):
            s.avancar_dia()
        livre = self.sem_banco(40)
        self.igual(s, livre)
        self.assertEqual(s.eventos, livre.eventos)

    def test_restaurar_e_desfazer_a_restauracao_encontram_cada_um_o_seu_historico(self):
        s = self.abrir()
        for _ in range(30):
            s.avancar_dia()
        s.salvar(com_mundo=True)
        with mock.patch.object(persistencia, "impressao_do_codigo", return_value="outro"):
            for _ in range(30):
                s.avancar_dia()
            s.salvar(com_mundo=True)
        copia = next(c for c in s.banco.copias() if c["motivo"] == "atualização")
        s.banco.restaurar(copia["id"])
        s.banco.fechar()
        s = self.abrir()
        self.igual(s, self.sem_banco(30))
        for _ in range(45):                                                       # outro caminho, com maços próprios
            s.avancar_dia()
        s.salvar(com_mundo=True)
        self.igual(s, self.sem_banco(75))
        volta = next(c for c in s.banco.copias() if c["motivo"] == "restauração")
        s.banco.restaurar(volta["id"])
        s.banco.fechar()
        self.igual(self.abrir(), self.sem_banco(60))

    def antigo(self, oficial=False):
        """Um banco como o de antes do arquivo: o histórico inteiro na foto, sem o campo novo e sem a tabela."""
        with mock.patch.object(arquivo, "MACO", 10**9):
            s = self.abrir()
            for _ in range(60):
                s.avancar_dia()
            del s.ciclo.arquivados
            dados = foto.escrever({"semente": 3, "ciclo": s.ciclo, "eventos": s.eventos, "cronica_vista": s._cronica_vista,
                                   "rng": s.rng.getstate(), "mundo_id": s.mundo_id})
        with s.banco._con as con:
            con.execute("UPDATE mundo_atual SET foto = ?, dia = ?, codigo = 'antigo'", (dados, s.ciclo.dia))
            con.execute("DROP TABLE arquivo")
        if oficial:
            s.banco.tornar_oficial()
        s.banco.fechar()
        return dados

    def test_mundo_de_antes_do_arquivo_passa_inteiro_e_guarda_a_foto_de_antes(self):
        dados = self.antigo(oficial=True)
        with redirect_stderr(io.StringIO()) as e:
            s = self.abrir()
        self.assertIn("uma vez só", e.getvalue())
        self.igual(s, self.sem_banco(60))
        self.assertEqual([c["motivo"] for c in s.banco.copias()], ["arquivo"])
        self.assertEqual(s.banco._con.execute("SELECT foto FROM copias").fetchone()[0], dados)
        s.banco.fechar()
        with redirect_stderr(io.StringIO()) as e:
            s = self.abrir()
        self.assertEqual(e.getvalue(), "")                                        # na segunda vez não há o que passar
        self.igual(s, self.sem_banco(60))

    def test_se_a_passagem_falha_o_oficial_nao_sobe_e_o_de_teste_segue_como_antes(self):
        dados = self.antigo(oficial=True)
        with mock.patch.object(Banco, "_encaixa", side_effect=ErroDoMundo("não bateu")), redirect_stderr(io.StringIO()):
            with self.assertRaises(ErroDoMundo):
                self.abrir()
        con = sqlite3.connect(self.caminho)
        self.assertEqual(con.execute("SELECT foto FROM mundo_atual").fetchone()[0], dados)         # nada foi trocado
        self.assertEqual(con.execute("SELECT COUNT(*) FROM arquivo").fetchone()[0], 0)
        with con:
            con.execute("DELETE FROM meta WHERE chave = 'oficial'")
        con.close()
        with mock.patch.object(Banco, "_encaixa", side_effect=ErroDoMundo("não bateu")), redirect_stderr(io.StringIO()) as e:
            s = self.abrir()
        self.assertIn("continua na foto", e.getvalue())
        self.igual_sem_arquivo(s)

    def igual_sem_arquivo(self, s):
        self.assertEqual(s.ciclo.arquivados, {})
        self.igual(s, self.sem_banco(60))

    def test_maco_que_some_segura_o_oficial_e_so_avisa_no_de_teste(self):
        s = self.abrir()
        for _ in range(60):
            s.avancar_dia()
        s.salvar(com_mundo=True)
        with s.banco._con as con:
            con.execute("DELETE FROM arquivo WHERE id = ?", (s.ciclo.arquivados["cronica"][1],))
        s.banco.fechar()
        s = self.abrir()
        self.assertIn("incompleto", s.situacao_do_mundo)
        quantas = arquivo.quantos(s.ciclo, "cronica")
        for _ in range(60):
            s.avancar_dia()
        s.salvar(com_mundo=True)                                                  # continua salvando, numa corrente nova
        self.assertGreater(s.ciclo.arquivados["cronica"][0], quantas)
        self.assertEqual(arquivo.quantos(s.ciclo, "cronica"), len(self.sem_banco(120).ciclo.cronica))
        s.banco.tornar_oficial()
        s.banco.fechar()
        with self.assertRaisesRegex(ErroDoMundo, "incompleto"):
            self.abrir()

    def test_maco_que_nao_continua_o_anterior_e_recusado(self):
        s = self.abrir()
        for _ in range(60):
            s.avancar_dia()
        m = arquivo.separar(s.ciclo, s._cronica_vista)[0]
        s.banco.tornar_oficial()                                                  # o de teste aceita recomeçar uma corrente quebrada
        import dataclasses
        for errado in (dataclasses.replace(m, comeca=m.comeca + 1), dataclasses.replace(m, anterior="nada")):
            with self.assertRaises(ErroDoMundo):
                s.banco.salvar_mundo(b"x", 1, "m", [errado])
        self.assertNotEqual(s.banco._con.execute("SELECT foto FROM mundo_atual").fetchone()[0], b"x")

    def test_maco_que_nao_volta_igual_nao_e_gravado(self):
        s = self.abrir()
        for _ in range(60):
            s.avancar_dia()
        antes = dict(s.ciclo.arquivados)
        with mock.patch.object(foto, "ler_itens", return_value=[]), self.assertRaisesRegex(ErroDoMundo, "não volta igual"):
            s.salvar(com_mundo=True)
        self.assertEqual(s.ciclo.arquivados, antes)
        s.salvar(com_mundo=True)
        self.igual(s, self.sem_banco(60))

    def test_falha_depois_de_passar_nao_diz_que_nao_passou(self):
        self.antigo(oficial=True)
        with mock.patch.object(Banco, "anotar_no_livro", side_effect=sqlite3.OperationalError("caiu")), redirect_stderr(io.StringIO()) as e:
            s = self.abrir()
        self.assertNotIn("continua na foto", e.getvalue())
        self.igual(s, self.sem_banco(60))

    def test_codigo_de_antes_recusa_a_foto_nova(self):
        s = self.abrir()
        dados = s.banco._con.execute("SELECT foto FROM mundo_atual").fetchone()[0]
        self.assertGreater(json.loads(zlib.decompress(dados))["formato"], 1)     # ele leria a lista sem o começo e repetiria o número das peças

    def test_macos_antigos_abrem_para_sempre(self):
        """Como as fotos: se quebrar, NÃO troque o maço. Dê valor padrão ao campo novo ou use RENOMEADAS."""
        achados = {f.name.split("-")[-1].split(".")[0]: f for f in (Path(__file__).parent / "fotos").glob("*.maco")}
        self.assertEqual(set(achados), set(arquivo.REGISTROS))
        for registro, f in achados.items():
            with self.subTest(registro):
                self.assertEqual(len(foto.ler_itens(f.read_bytes())), 20)

    def test_maco_guardado_sobrevive_a_campo_novo_no_codigo(self):
        c = Ciclo(seed=11, n_jogadores=14, ferraria=True).rodar(10)
        x = copy.copy(c.expedicoes[0])
        x.__dict__.pop("reanimados")
        x.__dict__["campo_velho"] = 1
        (volta,) = foto.ler_itens(foto.escrever({"itens": [x]}))
        self.assertEqual((volta.reanimados, hasattr(volta, "campo_velho")), (0, False))
        with self.assertRaises(foto.ErroDaFoto):
            foto.ler_itens(b"estragado")


if __name__ == "__main__":
    unittest.main()
