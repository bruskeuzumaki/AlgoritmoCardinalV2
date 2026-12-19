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


class TestSussurroEGrito(unittest.TestCase):
    def veterano(self, p, *quem):
        for k in quem:
            p.s.visitantes[p.v[k]["token"]].vitorias = 10

    def sussurra(self, p, de, para, texto):
        p.r.t += 6.0
        return p.s.dizer(p.v[de]["token"], "sussurro", texto, para)

    def test_so_os_dois_ouvem_de_qualquer_distancia(self):
        p = Praca()
        self.veterano(p, 0)
        p.por(1, (0.0, -80.0))
        r = self.sussurra(p, 0, p.id[1], "Vem cá")
        self.assertEqual(r["para"]["id"], p.id[1])
        self.assertEqual([p.ouve(k) for k in range(3)], [["Vem cá"], ["Vem cá"], []])
        self.sussurra(p, 0, p.s.visitantes[p.v[1]["token"]].apelido.upper(), "Pelo nome também")
        self.assertEqual(p.ouve(1)[-1], "Pelo nome também")

    def test_filtro_silencio_e_denuncia_valem_no_sussurro(self):
        p = Praca(2)
        self.veterano(p, 0)
        with self.assertRaisesRegex(ErroDoServico, "Telefone"):
            self.sussurra(p, 0, p.id[1], "me liga 11 98765-4321")
        self.sussurra(p, 0, p.id[1], "coisa feia")
        p.s.denunciar(p.v[1]["token"], p.id[0], "assedio")
        self.assertEqual(self.sussurra(p, 0, p.id[1], "está aí?")["perto"], 1)        # parece que chegou
        self.assertNotIn("está aí?", p.ouve(1))
        with self.assertRaisesRegex(ErroDoServico, "não ouvir"):
            self.sussurra(p, 1, p.id[0], "oi")

    def test_quem_mal_chegou_so_responde(self):
        p = Praca(2)
        self.veterano(p, 0)
        with self.assertRaisesRegex(ErroDoServico, "viva um pouco mais"):
            self.sussurra(p, 1, p.id[0], "oi")
        self.sussurra(p, 0, p.id[1], "precisa de ajuda?")
        self.sussurra(p, 1, p.id[0], "preciso!")
        self.assertEqual(p.ouve(0)[-1], "preciso!")

    def test_cada_um_escolhe_de_quem_aceita(self):
        p = Praca(3)
        self.veterano(p, 0, 1, 2)
        self.assertEqual("todos", p.s.silenciar(p.v[0]["token"])["sussurros"])
        with self.assertRaises(ErroDoServico):
            p.s.aceitar_sussurros(p.v[0]["token"], "quase todos")
        p.s.aceitar_sussurros(p.v[0]["token"], "grupo")
        with self.assertRaisesRegex(ErroDoServico, "só ouve sussurro"):
            self.sussurra(p, 1, p.id[0], "oi")
        p.s.convidar(p.v[0]["token"], p.s.visitantes[p.v[1]["token"]].apelido)
        p.s.aceitar_convite(p.v[1]["token"], next(iter(p.s.grupos)))
        self.sussurra(p, 1, p.id[0], "agora vai")
        p.s.aceitar_sussurros(p.v[0]["token"], "ninguem")
        with self.assertRaisesRegex(ErroDoServico, "não está ouvindo"):
            self.sussurra(p, 2, p.id[0], "oi")
        self.sussurra(p, 0, p.id[2], "sou eu")
        self.sussurra(p, 2, p.id[0], "respondo")                                      # quem puxou assunto ouve a resposta
        r = p.s._registro(p.s.visitantes[p.v[0]["token"]], p.s.mundo_id)
        self.assertEqual("ninguem", p.s._do_registro("x", r).sussurros)
        self.assertEqual("todos", p.s._do_registro("x", {k: v for k, v in r.items() if k != "sussurros"}).sussurros)

    def test_anuncio_de_porta_em_porta_para(self):
        c = cv.Conversa()
        for k in range(cv.DESCONHECIDOS):
            c.pode_sussurrar("a", f"p{k}", False, False, 0.0)
            c.sussurrou("a", f"p{k}", 0.0)
        c.pode_sussurrar("a", "p0", False, False, 1.0)
        c.pode_sussurrar("a", "amigo", True, False, 1.0)
        with self.assertRaises(cv.Recusada):
            c.pode_sussurrar("a", "outro", False, False, 1.0)
        c.encerrar_sussurros("a", 1.0)                                                # mexer na opção não zera a conta
        with self.assertRaises(cv.Recusada):
            c.pode_sussurrar("a", "outro", False, False, 2.0)
        c.pode_sussurrar("a", "outro", False, False, cv.EM_QUANTO + 1.0)

    def test_pedidos_tortos(self):
        p = Praca(2)
        self.veterano(p, 0)
        for para in (None, 3, [], "ninguém com esse nome", p.id[0]):
            with self.assertRaises(ErroDoServico):
                self.sussurra(p, 0, para, "oi")

    def test_grito_vai_mais_longe_cansa_e_chama_bicho(self):
        p = Praca()
        p.por(0, (0.0, 0.0)); p.por(1, (0.0, -80.0)); p.por(2, (0.0, -140.0))
        viva = p.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = next(c for c in viva.criaturas if c.monstro is not None and c.monstro.id == "lobo_cinzento")        # ponto vazio existe: depende do sorteio do mundo
        c.ponto = c.pos = c.destino = (0.0, 15.0); c.estado = "ociosa"
        p.diz(0, "Aqui!", "grito")
        self.assertEqual([p.ouve(k) for k in range(3)], [["Aqui!"], ["Aqui!"], []])
        self.assertEqual(p.id[0], c.alvo)
        with self.assertRaisesRegex(ErroDoServico, "garganta"):
            p.diz(0, "De novo!", "grito")
        p.r.t += cv.GRITO_CADA
        with self.assertRaises(ErroDoServico):
            p.diz(0, "seu viado", "grito")
        p.diz(0, "Pronto", "grito")                                                   # a recusada não gastou a voz

    def test_porta_fechada_abafa_o_grito(self):
        from cardinal import masmorra
        p = Praca(1)
        p.por(0, masmorra.BOCA)
        p.s.entrar_na_zona(p.v[0]["token"], "dungeon")
        viva = next(x["viva"] for x in p.s.zonas_compartilhadas.values() if isinstance(x["viva"], masmorra.Masmorra))
        j = viva.jogadores[p.id[0]]
        c = next(c for c in viva.criaturas if viva._raio(c) > 0)
        porta = sorted(masmorra.PORTAS.values())[0]
        viva.portas = {k: False for k in viva.portas}
        j.pos = j.desejado = (0.0, porta - 2.0)
        c.pos = c.ponto = c.destino = (0.0, porta + 2.0); c.estado = "ociosa"
        viva.gritar(j.pid)
        self.assertEqual("ociosa", c.estado)
        viva.portas = {k: True for k in viva.portas}
        viva.gritar(j.pid)
        self.assertEqual("combate", c.estado)

    def test_denuncia_nao_leva_sussurro_de_terceiros(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(os.path.join(d, "m.db"))
            p = Praca(3, b)
            self.veterano(p, 0, 1, 2)
            self.sussurra(p, 2, p.id[1], "conto so para voce")
            self.sussurra(p, 1, p.id[2], "guardo comigo")
            self.sussurra(p, 0, p.id[1], "coisa feia")
            p.s.denunciar(p.v[1]["token"], p.id[0], "ofensa")
            x, = b.denuncias()
            self.assertEqual(["coisa feia"], [f["texto"] for f in x["conversa"]])
            b.fechar()

    def test_fechar_os_sussurros_vale_na_hora(self):
        p = Praca(2)
        self.veterano(p, 0, 1)
        self.sussurra(p, 0, p.id[1], "oi")
        self.sussurra(p, 1, p.id[0], "pare")
        p.s.aceitar_sussurros(p.v[1]["token"], "ninguem")
        with self.assertRaisesRegex(ErroDoServico, "não está ouvindo"):
            self.sussurra(p, 0, p.id[1], "oi de novo")

    def test_o_cardinal_nao_le_a_conversa(self):
        p = Praca(2)
        for k in (0, 1):
            p.s.visitantes[p.v[k]["token"]].observa = "gente"
        self.veterano(p, 0)
        p.diz(0, "segredodaminhavida")
        self.sussurra(p, 0, p.id[1], "outrosegredo")
        visto = str(vars(p.s.observatorio))
        self.assertNotIn("segredo", visto)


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
