"""Testes de raridade, classes secretas, equipamento e o teto de raridade na forja."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo
from cardinal.classes import CLASSES_INICIAIS, ClasseDef, ClasseDesconhecida, RegistroDeClasses
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.equipamento import RARIDADE_DO_METAL, classificar, raridade_possivel
from cardinal.ferraria.avaliacao import ItemForjado
from cardinal.oficinas import RegistroDeOficinas
from cardinal.raridade import (MULTIPLICADOR_DE_VALOR, PESOS_DE_DROP_BASE, RARIDADES, indice,
                               maxima, minima, pode_atender)
from testes.test_oficinas import pedido_de


def item(score=80.0, trincou=False, valor=100) -> ItemForjado:
    tier = "Mestre" if score >= 85 else "Ótima" if score >= 72 else "Boa" if score >= 55 else "Simples"
    return ItemForjado("espada_curta", "aco", score, tier, 1, 1, 1, 1, 1, 0, trincou, valor, 1.5, 10, 100)


def mini_registro() -> RegistroDeClasses:
    return RegistroDeClasses([
        ClasseDef("a_normal", "A", "profissao", "normal", "a"),
        ClasseDef("a_incomum", "A+", "profissao", "incomum", "a", "a_normal",
                  condicoes=({"contador": "feitos", "min": 3},),
                  limitacoes=({"contador": "erros", "max": 1},)),
        ClasseDef("a_rara", "A++", "profissao", "rara", "a", "a_incomum",
                  condicoes=({"contador": "feitos", "min": 6},)),
    ], designers=("dani",))


class TestRaridade(unittest.TestCase):
    def test_ordem_e_auxiliares(self):
        self.assertEqual(("normal", "incomum", "rara", "epica", "lendaria"), RARIDADES)
        self.assertEqual("incomum", minima("rara", "incomum"))
        self.assertEqual("rara", maxima("rara", "incomum"))
        with self.assertRaises(ValueError):
            indice("mitica")

    def test_teto(self):
        self.assertTrue(pode_atender("epica", "normal"))
        self.assertTrue(pode_atender("epica", "epica"))
        self.assertFalse(pode_atender("epica", "lendaria"))
        self.assertTrue(pode_atender("lendaria", "lendaria"))

    def test_valor_e_drop_crescem_com_a_raridade(self):
        v = [MULTIPLICADOR_DE_VALOR[r] for r in RARIDADES]
        self.assertEqual(v, sorted(v))
        w = [PESOS_DE_DROP_BASE[r] for r in RARIDADES]
        self.assertEqual(w, sorted(w, reverse=True))
        self.assertAlmostEqual(100.0, sum(w))


class TestClasses(unittest.TestCase):
    def setUp(self):
        self.r = mini_registro()
        self.p = self.r.criar_personagem("j1", "a_normal") if False else None

    def novo(self):
        return self.r.criar_personagem("j1", "a_normal", profissao_inicial=None) if False else \
            self._criar()

    def _criar(self):
        p = self.r.criar_personagem("j1", "a_normal")
        return p

    def test_personagem_so_nasce_com_classe_normal(self):
        with self.assertRaises(ValueError):
            self.r.criar_personagem("j", "a_incomum")
        with self.assertRaises(ClasseDesconhecida):
            self.r.criar_personagem("j", "nao_existe")

    def test_definicoes_invalidas_sao_recusadas(self):
        with self.assertRaises(ValueError):  # acima de normal sem condição
            RegistroDeClasses([ClasseDef("x", "X", "profissao", "rara", "x")])
        with self.assertRaises(ValueError):  # normal com condição
            RegistroDeClasses([ClasseDef("x", "X", "profissao", "normal", "x", condicoes=({"contador": "a", "min": 1},))])
        with self.assertRaises(ValueError):  # slot inválido
            RegistroDeClasses([ClasseDef("x", "X", "magia", "normal", "x")])
        with self.assertRaises(ValueError):  # evolui de classe que não existe
            RegistroDeClasses([ClasseDef("x", "X", "profissao", "incomum", "x", "y", condicoes=({"contador": "a", "min": 1},))])

    def test_jogador_ve_nome_e_raridade_mas_nunca_as_condicoes(self):
        pub = self.r.descricao_publica("a_incomum")
        self.assertEqual({"id", "nome", "raridade", "slot"}, set(pub))
        texto = str(pub)
        self.assertNotIn("feitos", texto)
        self.assertNotIn("erros", texto)

    def test_so_designers_leem_as_condicoes(self):
        with self.assertRaises(PermissionError):
            self.r.definicao_completa("a_incomum", "jogador")
        with self.assertRaises(PermissionError):
            self.r.definicao_completa("a_incomum", "admin_1")
        self.assertEqual(({"contador": "feitos", "min": 3},),
                         self.r.definicao_completa("a_incomum", "dani").condicoes)

    def test_evolui_quando_as_condicoes_valem_e_sem_aviso_antes(self):
        p = self._criar()
        p.registrar("feitos", 2)
        self.assertEqual([], self.r.avaliar(p, 5))
        self.assertEqual("a_normal", p.classes["profissao"])
        p.registrar("feitos", 1)
        novas = self.r.avaliar(p, 6)
        self.assertEqual(["a_incomum"], [d.id for d in novas])
        self.assertEqual("a_incomum", p.classes["profissao"])
        self.assertEqual((6, "a_incomum"), p.historico[-1])

    def test_nao_pula_degrau_mas_encadeia_se_ja_cumpriu_tudo(self):
        p = self._criar()
        p.registrar("feitos", 10)
        novas = self.r.avaliar(p, 1)
        self.assertEqual(["a_incomum", "a_rara"], [d.id for d in novas])
        # quem não cumpriu o degrau anterior não alcança a rara
        q = self.r.criar_personagem("j2", "a_normal")
        q.registrar("feitos", 2)
        self.assertEqual([], self.r.avaliar(q, 1))

    def test_limitacao_violada_perde_a_classe_para_sempre(self):
        p = self._criar()
        p.registrar("erros", 2)          # estourou a limitação da incomum
        p.registrar("feitos", 3)         # e depois cumpriu a condição
        self.assertEqual([], self.r.avaliar(p, 1))
        self.assertIn("a_incomum", p.perdidas)
        p.registrar("feitos", 100)
        self.assertEqual([], self.r.avaliar(p, 2))
        self.assertEqual("a_normal", p.classes["profissao"])

    def test_perder_uma_classe_nao_afeta_outro_personagem(self):
        a, b = self._criar(), self.r.criar_personagem("j2", "a_normal")
        a.registrar("erros", 5)
        self.r.avaliar(a, 1)
        b.registrar("feitos", 3)
        self.assertEqual(["a_incomum"], [d.id for d in self.r.avaliar(b, 1)])

    def test_contadores_so_crescem(self):
        p = self._criar()
        with self.assertRaises(ValueError):
            p.registrar("feitos", -1)

    def test_teto_de_forja_segue_a_classe_de_profissao(self):
        p = self._criar()
        self.assertEqual("normal", self.r.teto_de_forja(p))
        p.registrar("feitos", 3)
        self.r.avaliar(p, 1)
        self.assertEqual("incomum", self.r.teto_de_forja(p))
        sem_prof = self.r.criar_personagem("j3", "a_normal")
        sem_prof.classes.clear()
        self.assertEqual("normal", self.r.teto_de_forja(sem_prof))

    def test_conteudo_inicial_e_coerente(self):
        reg = RegistroDeClasses(CLASSES_INICIAIS)
        for slot in ("profissao", "combate"):
            self.assertEqual(1, len(reg.classes_iniciais(slot)))
        raridades = [d.raridade for d in CLASSES_INICIAIS if d.linha == "ferreiro"]
        self.assertEqual(list(RARIDADES), raridades)
        lendaria = reg.definicao_completa("ferreiro_lendaria", "designer")
        epica = reg.definicao_completa("ferreiro_epica", "designer")
        self.assertLess(lendaria.limitacoes[0]["max"], epica.limitacoes[0]["max"])  # o lendário tolera menos erro

    def test_ferreiro_lendario_exige_o_caminho_inteiro(self):
        reg = RegistroDeClasses(CLASSES_INICIAIS)
        p = reg.criar_personagem("j", "guerreiro_normal", profissao_inicial="ferreiro_normal")
        # contadores da lendária sozinhos não bastam: falta cada degrau anterior
        p.registrar("forjou_r_epica", 50)
        p.registrar("forjou_q_mestre", 200)
        reg.avaliar(p, 1)
        self.assertNotEqual("ferreiro_lendaria", p.classes["profissao"])


class TestEquipamento(unittest.TestCase):
    def test_raridade_e_o_menor_entre_classe_e_material(self):
        self.assertEqual("normal", raridade_possivel("ferro_bruto", "lendaria"))
        self.assertEqual("incomum", raridade_possivel("aco", "lendaria"))
        self.assertEqual("normal", raridade_possivel("aco", "normal"))

    def test_nucleo_eleva_o_material_mas_nao_passa_da_classe(self):
        self.assertEqual("rara", raridade_possivel("aco", "epica", nucleo="rara"))
        self.assertEqual("epica", raridade_possivel("aco", "epica", nucleo="lendaria"))
        self.assertEqual("incomum", raridade_possivel("aco", "incomum", nucleo="lendaria"))

    def test_lendario_so_sai_de_classe_lendaria(self):
        for teto in RARIDADES[:-1]:
            self.assertNotEqual("lendaria", raridade_possivel("aco", teto, nucleo="lendaria"))
        self.assertEqual("lendaria", raridade_possivel("aco", "lendaria", nucleo="lendaria"))

    def test_epico_so_sai_de_classe_epica_ou_acima(self):
        for teto in ("normal", "incomum", "rara"):
            self.assertNotEqual("epica", raridade_possivel("aco", teto, nucleo="lendaria"))
        self.assertEqual("epica", raridade_possivel("aco", "lendaria", nucleo="epica"))

    def test_valor_multiplica_pela_raridade_e_qualidade_aparece_separada(self):
        base = classificar(item(80.0, valor=100), "ferro_bruto", "lendaria")
        raro = classificar(item(80.0, valor=100), "aco", "lendaria", nucleo="rara")
        self.assertEqual("normal", base.raridade)
        self.assertEqual("rara", raro.raridade)
        self.assertEqual(100 * 4, raro.valor)
        self.assertEqual("Ótima", raro.qualidade)  # qualidade (técnica) != raridade
        self.assertIn("rara", raro.nome_completo)

    def test_mesma_raridade_valor_depende_da_tecnica(self):
        bom = classificar(item(90.0, valor=140), "aco", "incomum")
        ruim = classificar(item(40.0, valor=40), "aco", "incomum")
        self.assertEqual(bom.raridade, ruim.raridade)
        self.assertGreater(bom.valor, ruim.valor)

    def test_peca_trincada_nao_tem_raridade(self):
        eq = classificar(item(0.0, trincou=True, valor=5), "aco", "lendaria", nucleo="lendaria")
        self.assertEqual("normal", eq.raridade)

    def test_metais_tem_raridade_base(self):
        self.assertEqual({"ferro_bruto", "ferro_refinado", "aco"}, set(RARIDADE_DO_METAL))


class TestEncomendaDeRaridade(unittest.TestCase):
    def test_encomenda_de_elite_recusa_peca_normal(self):
        r = RegistroDeOficinas()
        p = pedido_de("espada_curta", 50)
        p.exigencia["raridade_minima"] = "incomum"
        self.assertIn("raridade incomum", r.avaliar_entrega(p, item(90.0), "espada_curta", "normal"))
        self.assertIsNone(r.avaliar_entrega(p, item(90.0), "espada_curta", "incomum"))
        self.assertIsNone(r.avaliar_entrega(p, item(90.0), "espada_curta", "rara"))

    def test_encomenda_sem_raridade_minima_aceita_normal(self):
        r = RegistroDeOficinas()
        self.assertIsNone(r.avaliar_entrega(pedido_de("faca", 50), item(80.0), "faca", "normal"))


class TestSegredoDasClasses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=7, ferraria=True).rodar(150)

    def test_o_cardinal_nao_enxerga_nem_edita_classes(self):
        self.assertFalse([k for k in self.c.catalogo.somente_leitura().chaves("") if "classe" in k])
        self.assertTrue(C.validar_proposta("classe", [{"caminho": ["condicoes"], "de": 1, "para": 0}]))
        for orgao in (self.c.motor, self.c.guilda, self.c.consequencias, self.c.telemetria):
            self.assertFalse(hasattr(orgao, "classes"))
            self.assertFalse(hasattr(orgao, "personagens"))

    def test_a_raridade_minima_da_encomenda_nao_e_editavel_pelo_cardinal(self):
        v = C.validar_proposta("modelo", [{"caminho": ["exigencia", "raridade_minima"], "de": "incomum", "para": "normal"}])
        self.assertTrue(v)

    def test_nenhum_pedido_da_guilda_da_dica_de_classe(self):
        nomes = {d.nome.casefold() for d in CLASSES_INICIAIS}
        for p in self.c.guilda.pedidos:
            texto = p.texto.casefold()
            self.assertNotIn("classe", texto)
            self.assertFalse([n for n in nomes if n in texto and n not in ("ferreiro",)], texto)

    def test_telemetria_nao_carrega_contadores_nem_classes(self):
        campos = set(self.c.telemetria._eventos[0].__dataclass_fields__)
        self.assertFalse(campos & {"classe", "contadores", "sorte", "raridade"})

    def test_todos_comecam_normais_e_a_distribuicao_fecha(self):
        prof = self.c.distribuicao_de_classes("profissao")
        self.assertEqual(len(self.c.artesaos), sum(prof.values()))
        self.assertEqual(len(self.c.personagens), sum(self.c.distribuicao_de_classes("combate").values()))
        for p in self.c.personagens.values():
            self.assertEqual(p.historico[0][1], p.historico[0][1])
            self.assertEqual(0, p.historico[0][0])
            self.assertTrue(p.historico[0][1].endswith("_normal"))

    def test_raridade_alta_e_dificil_e_lenta(self):
        prof = self.c.distribuicao_de_classes("profissao")
        self.assertEqual(0, prof["epica"] + prof["lendaria"])  # em 150 dias ninguém chega lá
        self.assertGreater(prof["normal"], prof["rara"])

    def test_equipamento_respeita_o_teto_do_material_sem_nucleo(self):
        self.assertTrue(self.c.equipamentos)
        acima = 0
        for eq in self.c.equipamentos:
            base = indice(RARIDADE_DO_METAL[eq.material])
            self.assertLessEqual(indice(eq.raridade), base + 1)  # só o núcleo passa do metal, e em um grau
            acima += indice(eq.raridade) > base
        self.assertLessEqual(acima, len(self.c.nucleos_usados))  # cada exceção tem um núcleo gasto

    def test_a_guilda_nao_pede_o_que_ninguem_consegue_fazer(self):
        """Pedido impossível seria dica de progressão escondida."""
        elite = [p for p in self.c.guilda.pedidos if p.exigencia and p.exigencia.get("raridade_minima", "normal") != "normal"]
        for p in elite:
            self.assertGreaterEqual(indice(self.c.capacidade_por_dia[p.criado_em]),
                                    indice(p.exigencia["raridade_minima"]))

    def test_com_o_tempo_a_vila_atende_encomendas_de_elite(self):
        longo = Ciclo(seed=7, ferraria=True).rodar(360)
        elite = [p for p in longo.guilda.pedidos if p.exigencia and p.exigencia.get("raridade_minima") == "incomum"]
        self.assertTrue(elite)
        self.assertTrue(any(p.estado == "cumprido" for p in elite))
        self.assertTrue(any(e.raridade != "normal" for e in longo.equipamentos))

    def test_classes_sao_deterministicas(self):
        outro = Ciclo(seed=7, ferraria=True).rodar(150)
        self.assertEqual(self.c.distribuicao_de_classes(), outro.distribuicao_de_classes())
        self.assertEqual({k: v.classes for k, v in self.c.personagens.items()},
                         {k: v.classes for k, v in outro.personagens.items()})


if __name__ == "__main__":
    unittest.main()
