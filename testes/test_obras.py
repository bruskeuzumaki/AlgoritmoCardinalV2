"""A lâmina única: raridade, núcleos, o que ela viveu e o que os outros veem."""
import re
import tempfile
import unittest
from pathlib import Path

from cardinal import obras
from cardinal.historia import LAMINA_COISA, LAMINA_DE, LAMINA_PALAVRA, nome_da_lamina
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico


def crua(id=1, receita="espada_curta", material="aco", nota=80.0, trincou=False, nascenca=12345):
    return {"id": id, "entregue": False, "receita": receita, "titulo": "Espada curta", "material": material, "nota": nota,
            "qualidade": "Excelente", "trincou": trincou, "autor": "p", "nascenca": nascenca}


class TestObras(unittest.TestCase):
    def test_raridade_vem_do_metal_e_do_nucleo_ate_o_teto(self):
        self.assertEqual(obras.completar(crua(material="ferro_bruto"), "rara")["raridade"], "normal")
        self.assertEqual(obras.completar(crua(), "rara")["raridade"], "incomum")
        self.assertEqual(obras.completar(crua(), "normal")["raridade"], "normal")
        o = obras.completar(crua(), "rara")
        obras.engastar(o, "nucleo_de_brasa", "epica", "rara")
        self.assertEqual((o["raridade"], o["encanto"]["raridade"]), ("rara", "epica"))
        with self.assertRaises(obras.ErroDaObra):
            obras.engastar(o, "pele_de_lobo", "rara", "rara")
        with self.assertRaises(obras.ErroDaObra):
            obras.engastar(o, "presa_afiada", "normal", "rara")
        with self.assertRaises(obras.ErroDaObra):
            obras.engastar(obras.completar(crua(), "normal"), "presa_afiada", "rara", "normal")
        with self.assertRaises(obras.ErroDaObra):
            obras.engastar(obras.completar(crua(receita="ferradura"), "rara"), "presa_afiada", "rara", "rara")

    def test_completar_nunca_troca_o_que_ja_existe(self):
        o = obras.completar(crua(), "rara")
        obras.viver(o, "levantou")
        self.assertEqual(obras.completar(o, "lendaria"), o)

    def test_palavras_nascem_uma_vez(self):
        o = obras.completar(crua(), "rara")
        vistas = [obras.viver(o, "abates") for _ in range(60)]
        self.assertEqual([p for p in vistas if p], ["VEL"])
        self.assertEqual(obras.viver(o, "levantou"), "ANDRO")
        self.assertTrue(obras.vista(o).endswith("|VEL,ANDRO"))
        self.assertEqual(len(obras.vista(o).split("|")), 7)

    def test_nomes(self):
        nomes = {nome_da_lamina(i) for i in range(400)}
        self.assertEqual(len(nomes), len(LAMINA_COISA) * len(LAMINA_DE))
        for t in (*nomes, LAMINA_PALAVRA):
            self.assertIsNone(re.search(r"\d|sorte|juramentad|trinco|velkar|faísca", t.lower()), t)


class TestNaMao(unittest.TestCase):
    def setUp(self):
        self.agora = 0.0
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: self.agora)
        self.a, self.b = (self.s.novo_visitante("guerreiro")["token"] for _ in range(2))
        self.v = self.s.visitantes[self.a]
        self.v.obras.append(obras.completar(crua(), "rara"))

    def test_empunhar_aparece_para_todos_e_guardar_some(self):
        ea, eb = (self.s.entrar_na_zona(t, "campo_aberto") for t in (self.a, self.b))
        self.assertEqual(ea["retrato"]["jogador"]["arma"], "")
        p = self.s.empunhar(self.a, 1)
        self.assertTrue(p["armas"][0]["na_mao"])
        r = self.s.entradas_da_zona(eb["zona_viva"], self.b, [], 0)
        self.assertEqual(r["outros"][0]["arma"], p["armas"][0]["vista"])
        self.assertIn("espada_curta|aco|80|incomum|12345", r["outros"][0]["arma"])
        self.s.empunhar(self.a, 0)
        self.assertEqual(self.s.entradas_da_zona(eb["zona_viva"], self.b, [], 0)["outros"][0]["arma"], "")
        for ruim in (7, "1", True, None, 1.0):
            with self.assertRaises(ErroDoServico):
                self.s.empunhar(self.a, ruim)

    def test_a_peca_muda_o_golpe_e_nunca_a_pessoa(self):
        cb = self.v.combatente
        antes = cb.poder
        self.assertEqual(cb.fio, 1.0)
        self.s.empunhar(self.a, 1)
        self.assertAlmostEqual(cb.fio, 1.0 + obras.METAL["aco"] + obras.NOTA * 0.8 + obras.RARIDADE)
        self.assertAlmostEqual(cb.tecnica, obras.GANHO_MAXIMO * 40 / 60)
        self.v.inventario.append(("nucleo_de_brasa", "incomum"))
        com = cb.fio
        self.s.engastar(self.a, 1, "nucleo_de_brasa", "incomum")
        self.assertEqual(cb.fio, com)                                   # o núcleo da mesma raridade é só beleza
        self.assertEqual(cb.poder, antes)
        self.v.obras[0]["nota"] = 0.0
        self.s.empunhar(self.a, 1)
        self.assertLess(cb.fio, com)
        self.assertGreater(cb.fio, 1.0)                                 # nota baixa não atrapalha
        self.s.empunhar(self.a, 0)
        self.assertEqual((cb.fio, cb.tecnica, cb.poder), (1.0, 0.0, antes))

    def test_metal_nota_e_desgaste_na_ordem_certa(self):
        def f(metal, nota, dura=1.0):
            return obras.fio({**obras.completar(crua(material=metal, nota=nota), "normal"), "durabilidade": dura})
        self.assertLess(1.0, f("ferro_bruto", 0))
        self.assertLess(f("ferro_bruto", 100), f("ferro_refinado", 0) + 1e-9)      # nenhum capricho faz do ferro bruto um metal melhor
        self.assertLess(f("ferro_refinado", 100), f("aco", 0))
        for de, para in (("ferro_bruto", "ferro_refinado"), ("ferro_refinado", "aco")):
            self.assertLess(obras.fio({**obras.completar(crua(material=de, nota=100), "normal"), "raridade": "lendaria"}), f(para, 0))
        self.assertLess(obras.fio(obras.completar(crua(receita="faca"), "normal")), f("aco", 80))
        self.assertLess(1.0, f("aco", 80, 0.0))
        self.assertLess(f("aco", 80, 0.0), f("aco", 80))

    def test_engastar_gasta_o_nucleo_so_se_der_certo(self):
        self.v.inventario += [("presa_afiada", "normal"), ("presa_afiada", "incomum")]
        with self.assertRaises(ErroDoServico):
            self.s.engastar(self.a, 1, "presa_afiada", "normal")
        with self.assertRaises(ErroDoServico):
            self.s.engastar(self.a, 1, "nucleo_primordial", "lendaria")
        self.assertEqual(len(self.v.inventario), 2)
        p = self.s.engastar(self.a, 1, "presa_afiada", "incomum")
        self.assertEqual(self.v.inventario, [("presa_afiada", "normal")])
        self.assertTrue(p["armas"][0]["encanto"])

    def test_a_guilda_nao_leva_a_lamina_da_mao(self):
        self.v.aceitos["x"] = {"tipo": "encomenda", "receita": "espada_curta", "total": 50, "feitos": 0, "recompensa": 5,
                               "titulo": "x", "zona": "", "monstro": ""}
        self.s.empunhar(self.a, 1)
        with self.assertRaisesRegex(ErroDoServico, "não leva"):
            self.s.entregar_pedido(self.a, "x")
        self.v.obras.append(obras.completar(crua(id=2, nota=60.0), "rara"))
        self.s.entregar_pedido(self.a, "x")
        self.assertEqual([o["entregue"] for o in self.v.obras], [False, True])

    def test_lutar_junto_e_levantar_escrevem_na_lamina(self):
        ea = self.s.entrar_na_zona(self.a, "campo_aberto")
        self.s.entrar_na_zona(self.b, "campo_aberto")
        self.s.mudar_apelido(self.b, "Silica")
        self.s.aceitar_convite(self.b, self.s.convidar(self.a, "Silica")["grupo"]["id"])
        self.s.empunhar(self.a, 1)
        viva = self.s.zonas_compartilhadas["campo_aberto"]["viva"]
        c = viva.criaturas[0]
        for _ in range(10):
            viva.ao_abater(c, [self.v.pid, self.s.visitantes[self.b].pid])
        viva.ao_levantar(self.v.pid)
        self.assertEqual(self.v.obras[0]["palavras"], ["KAR", "ANDRO"])
        ev = [e for e in self.s.entradas_da_zona(ea["zona_viva"], self.a, [], 0)["eventos"] if e["tipo"] == "lamina"]
        self.assertEqual([e["palavra"] for e in ev], ["KAR", "ANDRO"])
        self.assertTrue(viva.jogadores[self.v.pid].arma.endswith("|KAR,ANDRO"))

    def test_volta_do_banco_com_tudo(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(str(Path(d) / "x.db"))
            s = Servico(semente=3, dias=2, n_jogadores=12, banco=b)
            t = s.novo_visitante("guerreiro")["token"]
            s.visitantes[t].obras.append(crua())                 # como era antes de existir raridade
            s.salvar()
            s2 = Servico(semente=3, dias=2, n_jogadores=12, banco=b)
            o = s2.perfil(t)["armas"][0]
            self.assertEqual((o["raridade"], o["nome"]), ("incomum", nome_da_lamina(12345)))
            s2.empunhar(t, 1)
            s2.salvar()
            self.assertTrue(Servico(semente=3, dias=2, n_jogadores=12, banco=b).perfil(t)["armas"][0]["na_mao"])
            b.fechar()


if __name__ == "__main__":
    unittest.main()
