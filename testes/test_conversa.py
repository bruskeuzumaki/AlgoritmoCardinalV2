"""A conversa: o que passa, o que é coberto, o que é recusado, quem ouve, silêncio e denúncia."""
import os
import tempfile
import unittest

from cardinal import conversa as cv
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_zona_viva import _Relogio


def recusa(s):
    try:
        cv.filtrar(cv.limpar(s))
    except cv.Recusada as e:
        return e.motivo
    return None


class TestFiltro(unittest.TestCase):
    def test_conversa_comum_passa_inteira(self):
        for s in ("Oi! Vamos caçar lobo na mata?", "Preciso de 2 barras de ferro e 10 carvões", "A espada ficou com nota 92,5", "Cuidado com o machucado", "Documento antigo na capela",
                  "Que pica-pau bonito", "espera. me ajuda aqui", "rua sem saída, volta", "kkkkkkkkk", "às 21h30 eu volto", "um dois três e já", "O acusado fugiu", "Computador lento hoje", "é o cúmulo"):
            self.assertEqual(cv.filtrar(cv.limpar(s)), s.replace("kkkkkkkkk", "kkk"), s)

    def test_palavrao_e_coberto_mesmo_disfarcado(self):
        for s in ("que merda", "que M3rd4!", "que meeerdaaa", "que m e r d a", "que m.e.r.d.a", "que mérda"):
            x = cv.filtrar(cv.limpar(s))
            self.assertTrue(x.startswith("que "), s)
            self.assertIn("***", x, s)
            self.assertNotIn("erd", x.lower(), s)
        self.assertNotIn("puta", cv.filtrar("seu filho da puta mesmo"))

    def test_ofensa_a_quem_a_pessoa_e_nao_sai(self):
        for s in ("seu viado", "v1ad0", "v i a d o", "se mata", "SE MATA!!!", "vai se matar"):
            self.assertEqual(recusa(s), "nunca", s)

    def test_dado_pessoal_nao_sai(self):
        for s in ("me liga 11 98765-4321", "(11)987654321", "fulano@gmail.com", "moro na Rua das Flores, 123", "meu cpf é 123.456.789-00",
                  "nove oito sete seis cinco quatro três dois um", "onde você mora?", "Quantos anos você tem?"):
            self.assertEqual(recusa(s), "dado", s)
        for s in ("entra em www.ouro.com", "http://x.y", "discord.gg/abc", "ouro barato ponto com"):
            self.assertEqual(recusa(s), "endereco", s)

    def test_texto_torto(self):
        for s in ("", "   ", "\u200b\u200b", None, 3, "a" * 5000):
            with self.assertRaises(cv.Recusada):
                cv.limpar(s)
        self.assertEqual(cv.limpar("oi\n\u202etudo\u200b bem"), "oi tudo bem")
        self.assertLessEqual(len(cv.limpar("ab " * 200)), cv.TAMANHO)

    def test_telefone_partido_em_pedacos(self):
        c = cv.Conversa()
        c.dizer("a", "9876", 0.0, False)
        with self.assertRaises(cv.Recusada):
            c.dizer("a", "5432", 3.0, False)

    def test_ritmo(self):
        c = cv.Conversa()
        for k in range(cv.RITMO[0]):
            c.dizer("a", f"frase {'abcdefgh'[k]}", 0.1 * k, False)
        with self.assertRaisesRegex(cv.Recusada, "Devagar"):
            c.dizer("a", "mais uma", 1.0, False)
        c.dizer("a", "agora sim", 12.0, False)
        with self.assertRaisesRegex(cv.Recusada, "acabou de dizer"):
            c.dizer("a", "Agora sim!", 14.0, False)
        for k in range(cv.RITMO_DE_NOVATO[0]):
            c.dizer("b", "oi" if k else "olá", 0.0, True)
        with self.assertRaises(cv.Recusada):
            c.dizer("b", "outra", 1.0, True)


class Praca:
    def __init__(self, n=3, banco=None):
        self.r = _Relogio()
        self.s = Servico(semente=5, dias=20, relogio=self.r, banco=banco)
        self.v = [self.s.novo_visitante("guerreiro") for _ in range(n)]
        self.z = [self.s.entrar_na_zona(v["token"], "campo_aberto") for v in self.v]
        self.id = [z["id"] for z in self.z]

    def ouve(self, k):
        r = self.s.entradas_da_zona(self.z[k]["zona_viva"], self.v[k]["token"], [], 0)
        return [e["texto"] for e in r["eventos"] if e["tipo"] == "fala"]

    def diz(self, k, texto, canal="perto"):
        self.r.t += 6.0
        return self.s.dizer(self.v[k]["token"], canal, texto)

    def por(self, k, pos):
        j = self.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[self.id[k]]
        j.pos = j.desejado = pos


class TestQuemOuve(unittest.TestCase):
    def test_perto_ouve_longe_nao(self):
        p = Praca()
        p.por(2, (0.0, -80.0))
        self.assertEqual(p.diz(0, "Alguém aí?")["perto"], 1)
        self.assertEqual([p.ouve(k) for k in range(3)], [["Alguém aí?"], ["Alguém aí?"], []])

    def test_grupo_ouve_de_longe_e_so_ele(self):
        p = Praca()
        with self.assertRaises(ErroDoServico):
            p.diz(0, "oi", "grupo")
        p.s.convidar(p.v[0]["token"], p.s.visitantes[p.v[2]["token"]].apelido)
        p.s.aceitar_convite(p.v[2]["token"], next(iter(p.s.grupos)))
        p.por(2, (0.0, -80.0))
        p.diz(0, "Venham", "grupo")
        self.assertEqual([p.ouve(k) for k in range(3)], [["Venham"], [], ["Venham"]])

    def test_silenciado_some_e_nao_convida(self):
        p = Praca(2)
        r = p.s.silenciar(p.v[1]["token"], p.id[0])
        self.assertEqual([x["id"] for x in r["silenciados"]], [p.id[0]])
        self.assertEqual(p.diz(0, "oi")["perto"], 1)                       # não dá para descobrir que foi silenciado
        self.assertEqual(p.ouve(1), [])
        with self.assertRaisesRegex(ErroDoServico, "não está aceitando"):
            p.s.convidar(p.v[0]["token"], p.s.visitantes[p.v[1]["token"]].apelido)
        self.assertEqual(p.s.silenciar(p.v[1]["token"], p.id[0], False)["silenciados"], [])
        p.diz(0, "agora")
        self.assertEqual(p.ouve(1), ["agora"])

    def test_a_chave_de_quem_fala_nao_sai(self):
        p = Praca(2)
        p.diz(0, "oi")
        r = p.s.entradas_da_zona(p.z[1]["zona_viva"], p.v[1]["token"], [], 0)
        self.assertNotIn(p.v[0]["token"], str(r))
        fala = next(e for e in r["eventos"] if e["tipo"] == "fala")
        self.assertNotIn("fora", fala)

    def test_pedidos_tortos(self):
        p = Praca(2)
        for canal, texto in (("mundo", "oi"), ([], "oi"), ("perto", None), ("perto", {"a": 1})):
            with self.assertRaises(ErroDoServico):
                p.diz(0, texto, canal)
        for pid in (p.id[0], "jffffffff", 3, []):
            with self.assertRaises(ErroDoServico):
                p.s.silenciar(p.v[0]["token"], pid)


class TestDenuncia(unittest.TestCase):
    def test_leva_a_conversa_silencia_e_o_autor_julga(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "m.db"))
            p = Praca(2, b)
            with self.assertRaisesRegex(ErroDoServico, "não disse nada"):
                p.s.denunciar(p.v[1]["token"], p.id[0], "ofensa")
            p.diz(0, "compre ouro comigo")
            with self.assertRaises(ErroDoServico):
                p.s.denunciar(p.v[1]["token"], p.id[0], "não gostei")
            p.s.denunciar(p.v[1]["token"], p.id[0], "anuncio")
            x, = b.denuncias()
            self.assertEqual((x["contra"], x["motivo"], x["conversa"][0]["texto"]), (p.id[0], "anuncio", "compre ouro comigo"))
            self.assertNotIn(p.v[0]["token"], str(x))
            p.diz(0, "ninguém?")
            self.assertNotIn("ninguém?", p.ouve(1))
            self.assertTrue(b.julgar(x["id"], "calado", 1.0))
            with self.assertRaisesRegex(ErroDoServico, "descansando"):
                p.diz(0, "ainda aqui")
            self.assertEqual(b.denuncias(), [])
            p.s.salvar()
            self.assertIn(p.id[0], b.carregar_personagem(p.v[1]["token"])["silenciados"])
            b.fechar()

    def test_tres_pessoas_sem_laco_calam_e_um_grupo_vale_por_uma(self):
        c = cv.Conversa()
        for k in range(5):
            self.assertFalse(c.denunciado("x", f"p{k}", "g1", 10.0))
        self.assertFalse(c.denunciado("x", "q", None, 20.0))
        self.assertTrue(c.denunciado("x", "r", None, 30.0))
        with self.assertRaises(cv.Recusada):
            c.dizer("x", "oi", 40.0, False)
        c.dizer("x", "voltei", 40.0 + cv.DESCANSO, False)


if __name__ == "__main__":
    unittest.main()
