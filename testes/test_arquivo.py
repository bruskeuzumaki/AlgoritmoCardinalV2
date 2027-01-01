"""O arquivo do mundo: o histórico sai da foto, nada se perde e o futuro do mundo não muda."""

import copy
import io
import json
import os
import sqlite3
import tempfile
import unittest
import zlib
from collections import defaultdict
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from cardinal import arquivo, foto, persistencia
from cardinal.ciclo import Ciclo
from cardinal.persistencia import Banco, ErroDoMundo
from cardinal.servico import ErroDoServico, Servico
from cardinal.telemetria import Telemetria



def em_json(itens):
    return foto.escrever({"itens": list(itens)})


def na_memoria(ciclo, registro):
    """Os itens de um registro, na forma em que vão para o arquivo."""
    x = arquivo.na_memoria(ciclo, registro)
    if registro == "vistos":
        return [(k, tuple(sorted(q))) for k, q in x.items()]
    return list(x.values()) if isinstance(x, dict) else list(x)


def em_ordem(registro, itens):
    """O que se encerra sai fora de ordem: compara-se pelo número. O resto tem de estar na ordem em que aconteceu."""
    if registro == "vistos":
        return sorted(itens)
    return sorted(itens, key=lambda x: x.id) if registro in ("pedidos", "necessidades", "ofertas") else itens


def funil_de_antes(t, modelo_id, versao=None, faixa=None):
    """A conta como era até 27/12/2026: lê todos os eventos, um por um. É o gabarito das somas."""
    grupos = defaultdict(lambda: {"concluiram": 0, "abandonaram": 0, "falharam": 0, "_jogadores": set()})
    for e in t._eventos:
        if e.modelo_id != modelo_id or e.etapa is None or versao is not None and e.modelo_versao != versao or faixa is not None and e.faixa != faixa:
            continue
        g = grupos[e.etapa]
        g["_jogadores"].add(e.jogador)
        if e.tipo in ("concluiu_etapa", "abandonou", "falhou"):
            g[{"concluiu_etapa": "concluiram", "abandonou": "abandonaram", "falhou": "falharam"}[e.tipo]] += 1
    saida = {}
    for etapa, g in grupos.items():
        n = len(g["_jogadores"])
        if n < t.c.k_anonimato:
            continue
        chegaram = g["concluiram"] + g["abandonaram"] + g["falharam"]
        saida[etapa] = {"chegaram": chegaram, "concluiram": g["concluiram"], "abandonaram": g["abandonaram"], "falharam": g["falharam"], "jogadores": n,
                        "taxa_abandono": g["abandonaram"] / chegaram if chegaram else 0.0, "taxa_falha": g["falharam"] / chegaram if chegaram else 0.0}
    return saida


def conclusao_de_antes(t, modelo_id, versao=None):
    es = [e for e in t._eventos if e.modelo_id == modelo_id and (versao is None or e.modelo_versao == versao)]
    aceitou, concluiu = [e for e in es if e.tipo == "aceitou"], [e for e in es if e.tipo == "concluiu"]
    if len({e.jogador for e in aceitou}) < t.c.k_anonimato or not aceitou:
        return None
    return {"tentativas": len(aceitou), "concluidas": len(concluiu), "taxa_conclusao": len(concluiu) / len(aceitou)}


def respostas(ciclo, funil=Telemetria.funil, conclusao=Telemetria.conclusao_do_modelo):
    """Tudo o que o Cardinal pode perguntar à telemetria. As etapas vão em lista: a ordem delas também decide (empates)."""
    t, saida = ciclo.telemetria, []
    for m in ciclo.catalogo.chaves("modelo:"):
        for v in (None, *range(ciclo.catalogo.versao(m) + 2)):
            saida += [(m, v, f, list(funil(t, m, v, f).items())) for f in (None, *range(6))]
            saida.append((m, v, conclusao(t, m, v)))
    return saida


class TestSomasDaTelemetria(unittest.TestCase):
    def test_o_cardinal_ouve_o_mesmo_que_ouvia(self):
        for semente in (7, 11):
            c = Ciclo(seed=semente, n_jogadores=60, ferraria=True).rodar(250)
            with self.subTest(semente):
                r = respostas(c)
                self.assertEqual(r, respostas(c, funil_de_antes, conclusao_de_antes))
                self.assertGreater(sum(bool(x[-1]) for x in r), 20)               # e não é tudo silêncio
                self.assertTrue(any(c.catalogo.versao(m) > 1 for m in c.catalogo.chaves("modelo:")))      # houve modelo mudado, com versões a separar
                self.assertEqual(c.telemetria.total_eventos(), len(c.telemetria._eventos))
                total = c.telemetria.total_eventos()
                c.telemetria._eventos.clear()                                     # sem os eventos crus, a resposta é a mesma
                self.assertEqual((respostas(c), c.telemetria.total_eventos()), (r, total))

    def test_mundo_de_antes_das_somas_conta_tudo_uma_vez(self):
        c = Ciclo(seed=7, n_jogadores=60, ferraria=True).rodar(120)
        certo = respostas(c)
        del c.telemetria._somas, c.telemetria._somado_ate                         # como numa foto antiga
        volta, _ = foto.ler(foto.escrever({"ciclo": c}), Ciclo(seed=7, n_jogadores=60, ferraria=True))
        self.assertEqual(respostas(volta["ciclo"]), certo)
        self.assertEqual(respostas(volta["ciclo"]), certo)                        # perguntar de novo não soma de novo
        de_novo, _ = foto.ler(foto.escrever({"ciclo": volta["ciclo"]}), Ciclo(seed=7, n_jogadores=60, ferraria=True))
        self.assertEqual(respostas(de_novo["ciclo"]), certo)


class TestArquivo(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = os.path.join(pasta.name, "x.db")
        for nome, valor in (("MACO", 6), ("MACO_MAXIMO", 25), ("FOLGA", 3)):          # maços pequenos: muitos em poucos dias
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
        return em_ordem(registro, [*(s.banco.ler_arquivo(registro, ponta) if ponta else ()), *na_memoria(s.ciclo, registro)])

    def igual(self, s, livre):
        """`s` (com arquivo) tem tudo o que `livre` (que nunca arquivou) tem, item por item."""
        self.assertEqual(livre.ciclo.arquivados, {})
        self.assertEqual(s.ciclo.dia, livre.ciclo.dia)
        for r in arquivo.REGISTROS:
            with self.subTest(r):
                self.assertEqual(arquivo.quantos(s.ciclo, r), arquivo.quantos(livre.ciclo, r))
                self.assertEqual(em_json(self.tudo(s, r)), em_json(em_ordem(r, na_memoria(livre.ciclo, r))))
        self.assertEqual(respostas(s.ciclo), respostas(livre.ciclo))
        self.assertEqual(respostas(livre.ciclo), respostas(livre.ciclo, funil_de_antes, conclusao_de_antes))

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
        self.assertEqual(set(s.ciclo.arquivados), set(arquivo.REGISTROS))         # todos foram mesmo arquivados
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
            for r in ("expedicoes", "equipamentos", "cronica", "serie", "telemetria"):
                self.assertLess(len(na_memoria(s.ciclo, r)), arquivo.MACO)
            for r in ("pedidos", "vistos", "necessidades", "ofertas"):               # os vivos, os recentes e menos de um maço
                self.assertLess(len(na_memoria(s.ciclo, r)), 40)
        guardado, _ = foto.ler(s.banco._con.execute("SELECT foto FROM mundo_atual").fetchone()[0], Ciclo(seed=3, n_jogadores=12, ferraria=True))
        for r in arquivo.REGISTROS:
            self.assertEqual(len(na_memoria(guardado["ciclo"], r)), len(na_memoria(s.ciclo, r)))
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

    def test_mundo_do_arquivo_de_antes_da_telemetria_passa_o_que_falta(self):
        """O banco como o código de 27/12/2026 deixou: quatro registros arquivados, o resto inteiro na foto, formato 2."""
        quatro = {k: arquivo.REGISTROS[k] for k in ("expedicoes", "equipamentos", "cronica", "serie")}
        with mock.patch.object(arquivo, "REGISTROS", quatro), mock.patch.object(foto, "FORMATO", 2):
            s = self.abrir()
            for _ in range(90):
                s.avancar_dia()
            del s.ciclo.telemetria._somas, s.ciclo.telemetria._somado_ate
            s.salvar(com_mundo=True)
        s.banco.tornar_oficial()
        s.banco.fechar()
        with redirect_stderr(io.StringIO()) as e:
            s = self.abrir()
        self.assertIn("uma vez só", e.getvalue())
        self.assertIn("telemetria", s.ciclo.arquivados)
        self.igual(s, self.sem_banco(90))
        self.assertEqual([c["motivo"] for c in s.banco.copias()], ["arquivo"])
        for _ in range(40):
            s.avancar_dia()
        s.salvar(com_mundo=True)
        self.igual(s, self.sem_banco(130))

    def test_se_a_segunda_passagem_falha_o_oficial_tambem_nao_sobe(self):
        quatro = {k: arquivo.REGISTROS[k] for k in ("expedicoes", "equipamentos", "cronica", "serie")}
        with mock.patch.object(arquivo, "REGISTROS", quatro):
            s = self.abrir()
            for _ in range(90):
                s.avancar_dia()
            s.salvar(com_mundo=True)
        self.assertTrue(s.ciclo.arquivados)                                       # já tinha passado uma vez
        s.banco.tornar_oficial()
        s.banco.fechar()
        with mock.patch.object(Banco, "_encaixa", side_effect=ErroDoMundo("não bateu")), redirect_stderr(io.StringIO()), self.assertRaises(ErroDoMundo):
            self.abrir()

    def test_necessidade_por_atender_fica_mesmo_sem_pedido(self):
        c = self.sem_banco(60).ciclo
        c.guilda.pedidos.clear()
        n = c.mundo.necessidades[0]
        n.estado = "aberta"
        saem = [x for _, x in arquivo._necessidades_velhas(c, 0)]
        self.assertTrue(saem)
        self.assertNotIn(n, saem)

    def test_o_que_ainda_vive_nao_sai(self):
        s = self.abrir()
        g, m = s.ciclo.guilda, s.ciclo.mundo
        p = None
        for _ in range(130):
            s.avancar_dia()
            if p is None and g.abertos():                                         # está com um jogador e ainda no prazo: fica, por mais velho que seja
                p = g.abertos()[0]
                p.estado, p.expira_em = "com_visitante", 10**6
            s.salvar(com_mundo=True)
            for q in g.pedidos:
                self.assertEqual(m.necessidade(q.necessidade_id).id, q.necessidade_id)      # quem está na memória acha a sua necessidade
        self.assertIn(p, g.pedidos)
        self.assertIn(p.id, g._vistos if p.visto_por else [p.id])
        self.assertTrue({"pedidos", "necessidades", "ofertas", "vistos"} <= set(s.ciclo.arquivados))
        for r, vivo in (("pedidos", lambda x: x.estado in ("aberto", "com_visitante") or x.encerrado_em >= s.ciclo.dia - 12),
                        ("ofertas", lambda x: x.estado == "aberta"), ("necessidades", lambda x: x.estado != "atendida")):
            self.assertFalse([x for x in s.banco.ler_arquivo(r, s.ciclo.arquivados[r]) if vivo(x)], r)

    def test_a_janela_que_uma_consequencia_olha_nunca_sai(self):
        c = self.sem_banco(90).ciclo
        velhos = [p for _, p in arquivo._pedidos_velhos(c)]
        self.assertTrue(velhos)
        self.assertLess(max(p.encerrado_em for p in velhos), c.dia - 12 - arquivo.FOLGA)       # 12 dias é a maior janela de hoje
        atual = type(c.catalogo).atual

        def janela_maior(catalogo, chave):
            d = copy.deepcopy(atual(catalogo, chave))
            if "gatilho" in d:
                d["gatilho"]["janela_dias"] = 10_000
            return d
        with mock.patch.object(type(c.catalogo), "atual", janela_maior):          # o Admin aprovou uma janela maior: a folga acompanha
            self.assertEqual(arquivo._pedidos_velhos(c), [])

    def test_quem_volta_com_um_pedido_que_ja_foi_para_o_arquivo(self):
        s = self.abrir()
        t = s.novo_visitante("guerreiro")["token"]
        v = s.visitantes[t]
        v.aceitos = {"pedido:999999": {"tipo": "caca", "zona": "campo_aberto", "monstro": "", "feitos": 1, "total": 1, "titulo": "x", "recompensa": 50}}
        antes = v.moedas
        with self.assertRaises(ErroDoServico):
            s.entregar_pedido(t, "pedido:999999")
        self.assertEqual((v.aceitos, v.moedas), ({}, antes))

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
