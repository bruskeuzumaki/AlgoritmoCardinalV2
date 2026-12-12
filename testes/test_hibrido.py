"""A entrada no híbrido é uma escolha explícita e sem volta."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, ErroDeHibrido, RegistroDeClasses
from cardinal.missoes_secretas import MISSOES_INICIAIS, RegistroDeMissoes
from cardinal.progressao import ESPALHAMENTO, FUSAO_LENDARIA, NIVEL_MAX, fatia_do_hibrido, orcamento, previa_do_hibrido


def reg():
    return RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)


def merecedor(c):
    p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
    p.classes.update({"combate": "guerreiro_incomum", "profissao": "ferreiro_rara"})
    p.registrar("abates_com_arma_propria", 40)
    p.registrar("habilidades_de_oficio_usadas", 20)
    return p


class TestEscolha(unittest.TestCase):
    def setUp(self):
        self.c = reg()
        self.p = merecedor(self.c)

    def test_o_hibrido_nunca_vem_sozinho(self):
        for dia in range(1, 5):
            self.c.avaliar(self.p, dia)
        self.assertNotIn("legado", self.p.classes)
        self.assertEqual(["forjador_de_guerra_rara"], [d.id for d in self.c.ofertas_de_hibrido(self.p)])

    def test_sem_confirmar_que_nao_ha_volta_nao_entra(self):
        with self.assertRaises(ErroDeHibrido):
            self.c.aceitar_hibrido(self.p, "forjador_de_guerra_rara", 1)
        with self.assertRaises(ErroDeHibrido):
            self.c.aceitar_hibrido(self.p, "forjador_de_guerra_rara", 1, confirmou_sem_volta=False)
        self.assertNotIn("legado", self.p.classes)

    def test_so_aceita_a_classe_que_foi_oferecida(self):
        with self.assertRaises(ErroDeHibrido):
            self.c.aceitar_hibrido(self.p, "guardiao_do_aco_rara", 1, confirmou_sem_volta=True)
        with self.assertRaises(ErroDeHibrido):
            self.c.aceitar_hibrido(self.p, "forjador_de_guerra_epica", 1, confirmou_sem_volta=True)

    def test_a_oferta_espera_sem_prazo_e_some_se_a_limitacao_estoura(self):
        self.assertTrue(self.c.ofertas_de_hibrido(self.p))
        for dia in range(2, 400):
            self.c.avaliar(self.p, dia)
        self.assertTrue(self.c.ofertas_de_hibrido(self.p))
        self.p.registrar("mortes", 100)
        self.assertEqual([], self.c.ofertas_de_hibrido(self.p))
        self.assertIn("forjador_de_guerra_rara", self.p.perdidas)

    def test_depois_de_entrar_nao_ha_volta_nem_outro_hibrido(self):
        self.c.aceitar_hibrido(self.p, "forjador_de_guerra_rara", 3, confirmou_sem_volta=True)
        self.assertEqual("forjador_de_guerra_rara", self.p.classes["legado"])
        self.assertEqual([], self.c.ofertas_de_hibrido(self.p))
        with self.assertRaises(ErroDeHibrido):
            self.c.aceitar_hibrido(self.p, "forjador_de_guerra_rara", 4, confirmou_sem_volta=True)
        for nome in ("desfazer_hibrido", "sair_do_hibrido", "trocar_hibrido", "desfazer", "reverter"):
            self.assertFalse(hasattr(self.c, nome), nome)
        self.c.avaliar(self.p, 9)
        self.assertEqual("forjador_de_guerra_rara", self.p.classes["legado"])
        self.assertEqual(1, self.c.portadores["forjador_de_guerra_rara"])

    def test_a_previa_mostra_o_antes_e_o_depois_e_avisa_mas_nao_vaza_condicoes(self):
        pv = previa_do_hibrido(self.c, self.p, "forjador_de_guerra_rara")
        self.assertIn("Sem volta", pv["aviso"])
        self.assertTrue(pv["agora"] and pv["depois"])
        self.assertLess(pv["depois"]["precisao"], pv["agora"]["precisao"])   # a perda é dita com franqueza
        texto = str(pv)
        for segredo in ("abates_com_arma_propria", "habilidades_de_oficio_usadas", "40", "mortes"):
            self.assertNotIn(segredo, texto)
        self.assertEqual({"id", "nome", "raridade", "slot"}, set(pv["classe"]))
        self.assertNotIn("legado", self.p.classes)   # a prévia não muda nada

    def test_a_previa_nao_altera_o_personagem(self):
        antes = (dict(self.p.classes), dict(self.p.niveis))
        previa_do_hibrido(self.c, self.p, "forjador_de_guerra_rara")
        self.assertEqual(antes, (dict(self.p.classes), dict(self.p.niveis)))


PORTAS = (  # (porta, pai de combate, pai de ofício) da linhagem do forjador de guerra
    ("forjador_de_guerra_rara", "guerreiro_incomum", "ferreiro_rara"),
    ("forjador_de_guerra_epica", "guerreiro_rara", "ferreiro_epica"),
    ("forjador_de_guerra_lendaria", "guerreiro_epica", "ferreiro_lendaria"),
)


class TestPortasPorPatamar(unittest.TestCase):
    def test_o_total_do_hibrido_na_porta_fica_perto_do_total_dos_pais(self):
        for porta, comb, prof in PORTAS:
            pais = orcamento(comb.split("_")[-1], 1) + orcamento(prof.split("_")[-1], 1)
            r = porta.split("_")[-1]
            hib = 2 * fatia_do_hibrido(r) * orcamento(r, 1)
            if r == "lendaria":
                self.assertGreater(hib / pais, 1.2, porta)   # a fusão completa é o prêmio da porta mais difícil
            else:
                self.assertGreaterEqual(hib / pais, 0.93, porta)    # o preço do compromisso é pequeno
                self.assertLessEqual(hib / pais, 1.07, porta)

    def test_o_no_lendario_do_hibrido_se_equipara_as_duas_lendarias_em_paralelo(self):
        topo = orcamento("lendaria", NIVEL_MAX["lendaria"])
        hibrido = 2 * fatia_do_hibrido("lendaria") * topo
        self.assertAlmostEqual(1.0, hibrido / (2 * topo), places=6)
        self.assertEqual(1.0, FUSAO_LENDARIA)
        self.assertLess(fatia_do_hibrido("epica"), 1.0)

    def test_quem_tem_pais_altos_recebe_a_porta_alta_e_so_ela(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        p.classes.update({"combate": "guerreiro_rara", "profissao": "ferreiro_epica"})
        p.registrar("abates_com_arma_propria", 150)
        p.registrar("habilidades_de_oficio_usadas", 20)
        p.registrar("chefes_abatidos", 8)
        self.assertEqual(["forjador_de_guerra_epica"], [d.id for d in c.ofertas_de_hibrido(p)])
        c.aceitar_hibrido(p, "forjador_de_guerra_epica", 1, confirmou_sem_volta=True)
        self.assertEqual("forjador_de_guerra_epica", p.classes["legado"])
        self.assertEqual(1, p.niveis["legado"])

    def test_porta_alta_nao_rebaixa_quem_tem_pais_altos(self):
        c = reg()
        p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        p.classes.update({"combate": "guerreiro_rara", "profissao": "ferreiro_epica"})
        for k, v in (("abates_com_arma_propria", 150), ("chefes_abatidos", 8), ("habilidades_de_oficio_usadas", 20)):
            p.registrar(k, v)
        pv = previa_do_hibrido(c, p, "forjador_de_guerra_epica")
        self.assertGreaterEqual(sum(pv["depois"].values()) / sum(pv["agora"].values()), 0.9)

    def test_pais_insuficientes_nao_abrem_a_porta_alta(self):
        c = reg()
        p = merecedor(c)
        p.registrar("abates_com_arma_propria", 500)
        p.registrar("chefes_abatidos", 30)
        self.assertEqual(["forjador_de_guerra_rara"], [d.id for d in c.ofertas_de_hibrido(p)])


class TestMissoesDosRamosCongelados(unittest.TestCase):
    def test_missao_de_ramo_pai_para_depois_do_hibrido(self):
        c = reg()
        rm = RegistroDeMissoes(MISSOES_INICIAIS, c)
        p = c.criar_personagem("ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        p.registrar("forjou_q_boa", 30)
        p.registrar("entregas_guilda", 10)
        (inst,) = rm.convites(p, 1)
        rm.aceitar(inst, 1)
        p.classes.update({"combate": "guerreiro_incomum", "profissao": "ferreiro_rara"})
        p.registrar("abates_com_arma_propria", 40)
        p.registrar("habilidades_de_oficio_usadas", 20)
        c.aceitar_hibrido(p, "forjador_de_guerra_rara", 2, confirmou_sem_volta=True)
        self.assertEqual(1, rm.encerrar_dos_ramos_congelados("ana"))
        self.assertEqual("encerrada", inst.estado)
        self.assertEqual([], rm.convites(p, 3))
        with self.assertRaises(ValueError):
            c.conceder_por_missao(p, "forjador_de_reliquias", 3)


class TestNoCiclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=7, ferraria=True).rodar(60)

    def test_o_ciclo_so_entra_em_hibrido_pela_escolha(self):
        self.assertEqual(self.c.hibridos_aceitos,
                         sum(1 for p in self.c.personagens.values() if "legado" in p.classes))

    def test_forca_uma_oferta_no_ciclo_e_a_decisao_acontece(self):
        c = Ciclo(seed=7, ferraria=True)
        p = next(iter(c.personagens.values()))
        p.classes.update({"combate": "guerreiro_incomum", "profissao": "ferreiro_rara"})
        p.registrar("abates_com_arma_propria", 40)
        p.registrar("habilidades_de_oficio_usadas", 20)
        c.rodar(120)
        self.assertGreaterEqual(c.hibridos_aceitos + c.hibridos_recusados_hoje, 1)
        if "legado" in p.classes:
            self.assertEqual(1, c.hibridos_aceitos)
            self.assertTrue(any("Sem volta" in e["texto"] for e in c.cronica))


if __name__ == "__main__":
    unittest.main()
