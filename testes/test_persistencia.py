"""Persistência: personagens e mundo sobrevivem ao servidor reiniciar."""

import os
import pickle
import sqlite3
import tempfile
import unittest
from unittest import mock
from pathlib import Path
from unittest import mock

from cardinal import persistencia
from cardinal.persistencia import Banco, ErroDoMundo
from cardinal.servico import ErroDoServico, Servico


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.caminho = os.path.join(self.pasta, "sub", "cardinal.db")

    def servico(self, banco, dias=5):
        return Servico(semente=3, dias=dias, n_jogadores=12, banco=banco)

    def test_personagem_e_mundo_voltam(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        tk = s.novo_visitante("guerreiro")["token"]
        v = s.visitantes[tk]
        v.moedas, v.xp = 77, 12.5
        v.inventario.append(("pele_de_lobo", "rara"))
        v.obras.append({"id": 1, "entregue": False, "receita": "faca", "titulo": "Faca", "material": "aco",
                        "nota": 70.0, "qualidade": "Boa", "trincou": False})
        s.aceitar_pedido(tk, "contrato:lobo_cinzento")
        s.avancar_dia()
        dia, mundo = s.ciclo.dia, s.mundo_id
        r = s.salvar(com_mundo=True)
        self.assertEqual(r["personagens"], 1)
        self.assertGreater(r["mundo"], 1000)
        self.assertEqual(s.salvar()["personagens"], 0)          # nada mudou: nada a gravar
        b.fechar()

        b2 = Banco(self.caminho)
        s2 = self.servico(b2, dias=40)                            # dias ignorados: o mundo é retomado
        self.assertEqual(s2.ciclo.dia, dia)
        self.assertEqual(s2.mundo_id, mundo)
        self.assertIn("retomado", s2.situacao_do_mundo)
        p = s2.perfil(tk)
        self.assertEqual((p["moedas"], p["xp"]), (77, 12.5))
        self.assertEqual([(i["material"], i["raridade"]) for i in p["inventario"]], [("pele_de_lobo", "rara")])
        self.assertTrue(p["inventario"][0]["nome"] and p["inventario"][0]["texto"])
        self.assertEqual(p["obras"][0]["nota"], 70.0)
        self.assertEqual(p["obras"][0]["autor"], v.pid)           # obra antiga também vira única, e sempre a mesma
        self.assertEqual(p["obras"][0]["nascenca"], s2._do_registro(tk, b2.carregar_personagem(tk)).obras[0]["nascenca"])
        self.assertIn("contrato:lobo_cinzento", s2.visitantes[tk].aceitos)
        s2.avancar_dia()                                          # o mundo retomado continua andando
        self.assertEqual(s2.ciclo.dia, dia + 1)
        b2.fechar()

    def test_o_salvamento_que_segura_o_jogo_demais_avisa_no_terminal(self):
        import io
        from contextlib import redirect_stderr
        from cardinal import servico as modulo
        s = self.servico(Banco(self.caminho))
        with mock.patch.object(modulo, "TRAVA_LENTA", 0.0), redirect_stderr(io.StringIO()) as e:
            s.salvar(com_mundo=True)
        self.assertIn("[salvando] segurou o jogo por", e.getvalue())
        self.assertIn("MB", e.getvalue())
        with redirect_stderr(io.StringIO()) as e:                      # no limite de verdade, um mundo pequeno não avisa
            s.salvar(com_mundo=True)
        self.assertEqual(e.getvalue(), "")

    def test_pesar_diz_o_que_ha_na_foto_sem_tocar_no_banco(self):
        import pesar
        b = Banco(self.caminho)
        self.servico(b)
        b.fechar()
        antes = Path(self.caminho).read_bytes()
        r = "\n".join(pesar.pesar(self.caminho))
        self.assertIn(".pedidos (", r)
        self.assertNotIn(".tele (", r)                          # a telemetria também está no motor, e só conta no lugar dela
        self.assertIn("MB na foto", r)
        self.assertEqual(Path(self.caminho).read_bytes(), antes)

    def test_codigo_mudou_e_o_mundo_continua(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        tk = s.novo_visitante("aprendiz")["token"]
        s.visitantes[tk].aceitos["pedido:1"] = {"tipo": "caca", "zona": "campo_aberto", "monstro": "", "feitos": 0,
                                                "total": 2, "titulo": "x", "recompensa": 9}
        s.avancar_dia()
        s.salvar(com_mundo=True)
        b.fechar()
        with mock.patch.object(persistencia, "impressao_do_codigo", return_value="outro"):
            b2 = Banco(self.caminho)
            s2 = self.servico(b2)
            self.assertIn("código novo", s2.situacao_do_mundo)
            self.assertEqual((s2.mundo_id, s2.ciclo.dia), (s.mundo_id, s.ciclo.dia))
            self.assertIn("pedido:1", s2._do_registro(tk, b2.carregar_personagem(tk)).aceitos)
            s2.salvar(com_mundo=True)
        self.assertEqual([c["motivo"] for c in b2.copias()], ["atualização"])       # a de antes ficou guardada
        b2.fechar()

    def estragar(self):
        con = sqlite3.connect(self.caminho)
        with con:
            con.execute("UPDATE mundo_atual SET foto = ?", (b"estragada",))
        con.close()

    def test_mundo_de_teste_que_nao_abre_e_refeito_e_guardado(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        tk = s.novo_visitante("aprendiz")["token"]
        s.visitantes[tk].moedas = 5
        s.visitantes[tk].aceitos["pedido:1"] = {"tipo": "caca", "zona": "campo_aberto", "monstro": "", "feitos": 0,
                                                "total": 2, "titulo": "x", "recompensa": 9}
        s.salvar(com_mundo=True)
        b.fechar()
        self.estragar()
        b2 = Banco(self.caminho)
        s2 = self.servico(b2)
        self.assertNotEqual(s2.mundo_id, s.mundo_id)
        self.assertIn("simulado de novo", s2.situacao_do_mundo)
        self.assertEqual(s2.perfil(tk)["moedas"], 5)
        self.assertNotIn("pedido:1", s2.visitantes[tk].aceitos)   # pedido do mundo antigo some
        self.assertEqual(b2.copias()[0]["motivo"], "não abriu")
        b2.fechar()

    def test_mundo_oficial_nunca_e_refeito(self):
        b = Banco(self.caminho)
        b.tornar_oficial()
        s = self.servico(b)
        b.fechar()
        b = Banco(self.caminho)
        self.assertTrue(b.oficial)                                # o arquivo lembra, mesmo sem ninguém dizer
        outro = Servico(semente=99, dias=1, n_jogadores=12, banco=b)
        self.assertEqual((outro.semente, outro.mundo_id), (3, s.mundo_id))
        b.fechar()
        self.estragar()
        antes = Path(self.caminho).read_bytes()
        b = Banco(self.caminho)
        with self.assertRaises(ErroDoMundo):
            self.servico(b)
        b.fechar()
        self.assertEqual(Path(self.caminho).read_bytes(), antes)  # nada foi tocado
        con = sqlite3.connect(self.caminho)
        with con:
            con.execute("DELETE FROM mundo_atual")
        con.close()
        b = Banco(self.caminho)
        with self.assertRaises(ErroDoMundo):                      # foto sumida também não vira mundo novo
            self.servico(b)
        b.fechar()

    def test_livro_so_cresce_e_restaurar_volta_no_tempo(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        with s.trava:
            s._registrar_evento("rumor", "antes")
        s.salvar(com_mundo=True)
        dia = s.ciclo.dia
        with mock.patch.object(persistencia, "impressao_do_codigo", return_value="outro"):
            s.avancar_dia()
            with s.trava:
                s._registrar_evento("rumor", "depois")
            s.salvar(com_mundo=True)
            s.salvar(com_mundo=True)
        textos = [e["texto"] for e in b.livro(s.mundo_id)]
        self.assertEqual((textos.count("antes"), textos.count("depois")), (1, 1))
        copia = next(c for c in b.copias() if c["motivo"] == "atualização")
        self.assertEqual(b.restaurar(copia["id"]), dia)
        s2 = self.servico(b)
        self.assertEqual(s2.ciclo.dia, dia)
        s2.avancar_dia()
        with s2.trava:
            s2._registrar_evento("rumor", "outro caminho")
        s2.salvar(com_mundo=True)
        textos = [e["texto"] for e in b.livro(s.mundo_id)]
        self.assertIn("outro caminho", textos)
        self.assertNotIn("depois", textos)
        n = b._con.execute("SELECT COUNT(*) FROM livro WHERE texto = 'depois'").fetchone()[0]
        self.assertEqual(n, 1)                                    # desfeito, mas ainda escrito
        with self.assertRaises(ErroDoMundo):
            b.restaurar(12345)
        b.fechar()

    def test_banco_de_antes_do_formato_proprio(self):
        b = Banco(self.caminho)
        s = self.servico(None)
        conteudo = {"semente": 3, "ciclo": s.ciclo, "eventos": [], "cronica_vista": 0, "rng": s.rng.getstate(), "mundo_id": "antigo"}
        with b._con:
            b._con.execute("CREATE TABLE mundo (id INTEGER PRIMARY KEY, foto BLOB, dia INTEGER, codigo TEXT, salvo_em REAL)")
            b._con.execute("INSERT INTO mundo VALUES (1, ?, ?, 'x', 0)", (pickle.dumps(conteudo), s.ciclo.dia))
        s2 = self.servico(b)
        self.assertEqual((s2.mundo_id, s2.ciclo.dia), ("antigo", s.ciclo.dia))
        b.fechar()

    def test_token_desconhecido_continua_desconhecido(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        with self.assertRaises(ErroDoServico):
            s.perfil("nao-existe")
        b.fechar()

    def test_sem_banco_nao_salva(self):
        s = self.servico(None)
        s.novo_visitante("guerreiro")
        self.assertEqual(s.salvar(com_mundo=True), {"personagens": 0, "mundo": 0})


class TestProcessoAParte(unittest.TestCase):
    def test_a_foto_sai_igual_por_fora_e_por_dentro(self):
        negativo = Banco.fotografar({"dias": [1, 2, 3], "nome": "Veldrava"})
        dentro = Banco.revelar(negativo)
        with mock.patch.object(persistencia, "GRANDE", 1), mock.patch.object(persistencia.foto, "escrever", side_effect=AssertionError("devia ser lá fora")):
            self.assertEqual(Banco.revelar(negativo), dentro)

    def test_sem_processo_a_parte_salva_do_mesmo_jeito(self):
        negativo = Banco.fotografar({"a": 1})
        with mock.patch.object(persistencia, "GRANDE", 1), mock.patch.object(persistencia.subprocess, "run", side_effect=OSError("não deu")):
            self.assertTrue(Banco.revelar(negativo))


class TestMemoria(unittest.TestCase):
    """Quem foi embora sai da memória, e volta do banco igual."""

    def setUp(self):
        import tempfile
        from testes.test_divida import Jogo
        self.d = tempfile.TemporaryDirectory()
        self.b = Banco(self.d.name + "/x.db")
        self.g = Jogo(banco=self.b)

    def tearDown(self):
        self.b.fechar()
        self.d.cleanup()

    def test_sai_so_depois_de_salvo_e_volta_igual(self):
        from cardinal.servico import FORA_DA_MEMORIA
        g = self.g
        t, zid, v = g.novo()
        v.moedas = 77
        g.s.sair_da_zona(zid, t)
        g.r.t += FORA_DA_MEMORIA + 1
        self.assertEqual(g.s.descarregar(), 0)                     # ainda não foi salvo
        g.s.salvar()
        v.moedas = 78
        self.assertEqual(g.s.descarregar(), 0)                     # mudou depois de salvo
        g.s.salvar(com_mundo=True)
        self.assertEqual(g.s.descarregar(), 1)
        self.assertFalse(t in g.s.visitantes or v.pid in g.s.pids)
        volta = g.s.perfil(t)
        self.assertEqual((volta["moedas"], volta["id"], volta["apelido"]), (78, v.pid, v.apelido))
        self.assertEqual(g.s.descarregar(), 0)                     # acabou de falar: fica

    def test_quem_joga_ou_tem_laco_fica(self):
        from cardinal.servico import FORA_DA_MEMORIA
        g = self.g
        ta, za, a = g.novo()
        tb, zb, b = g.novo()
        tc, zc, c = g.novo()
        g.s.convidar(ta, b.apelido)
        g.s.sair_da_zona(za, ta)
        g.s.sair_da_zona(zb, tb)
        g.s.salvar(com_mundo=True)
        for t in (ta, tb, tc):
            g.s._visto[t] = g.r.t - FORA_DA_MEMORIA - 1
        self.assertEqual(g.s.descarregar(), 0)                     # grupo, convite e zona seguram
        self.assertEqual(len(g.s.visitantes), 3)


if __name__ == "__main__":
    unittest.main()
