"""Testes do Algoritmo Cardinal. Rodar:  python3 -m unittest discover -s testes -v"""

from __future__ import annotations

import inspect
import random
import sys
import unittest
from dataclasses import FrozenInstanceError, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal import consequencias, guilda as guilda_mod, propostas as propostas_mod, telemetria as tele_mod
from cardinal.admin import Admin, ErroDeGovernanca
from cardinal.auditoria import Auditoria
from cardinal.catalogo import Catalogo, ConflitoDeVersao, LeitorCatalogo, aplicar_diffs
from cardinal.ciclo import Ciclo
from cardinal.conteudo import carregar_conteudo_inicial
from cardinal.constituicao import CONSTITUICAO
from cardinal.consequencias import MotorDeConsequencias
from cardinal.guilda import Guilda
from cardinal.modelos import Evento, Necessidade, Pedido, Proposta, ESTADOS_PEDIDO
from cardinal.mundo import ORDEM, SEITA, Mundo
from cardinal.privacidade import PerfilJogador, ServidorDeConfianca, conferir_compartilhamento
from cardinal.propostas import MotorDePropostas, avaliar_aplicacao, intervalo_wilson
from cardinal.telemetria import Telemetria

ESCOLTA = "modelo:escoltar_minerio"
REGRA_ESCASSEZ = "consequencia:escassez_enfraquece_ordem"


def catalogo_inicial() -> Catalogo:
    c = Catalogo()
    carregar_conteudo_inicial(c)
    return c


def pedido(id=1, tipo="escassez_recurso", estado="aberto", encerrado_em=None,
           visto=0, tentativas=0, modelo=ESCOLTA, versao=1) -> Pedido:
    return Pedido(id=id, necessidade_id=1, tipo=tipo, modelo_id=modelo, modelo_versao=versao,
                  emissor="x", faccao=ORDEM, etapas=["a"], recompensa=50, rendimento={},
                  criado_em=0, expira_em=3, texto="", visto_por=visto, tentativas=tentativas,
                  estado=estado, encerrado_em=encerrado_em)


def popular(tele: Telemetria, modelo: str, versao: int, etapa: str,
            concluiram: int, abandonaram: int, falharam: int, prefixo: str = "j") -> None:
    """Gera eventos sintéticos, cada um de um jogador diferente."""
    ped = pedido(modelo=modelo, versao=versao)
    n = 0
    for tipo, qtd in (("concluiu_etapa", concluiram), ("abandonou", abandonaram), ("falhou", falharam)):
        for _ in range(qtd):
            tele.registrar(1, f"{prefixo}{versao}-{n}", True, ped, tipo, etapa=etapa)
            n += 1


class TestConstituicao(unittest.TestCase):
    def test_e_imutavel(self):
        with self.assertRaises(FrozenInstanceError):
            CONSTITUICAO.influencia_max = 100  # type: ignore[misc]

    def test_bloqueia_alvo_e_caminho_fora_da_lista(self):
        self.assertTrue(CONSTITUICAO.validar_proposta("constituicao", [{"caminho": ["x"], "de": 1, "para": 2}]))
        v = CONSTITUICAO.validar_proposta("modelo", [{"caminho": ["emissores"], "de": 1, "para": 2}])
        self.assertTrue(any("não editável" in x for x in v))

    def test_bloqueia_recompensa_fora_dos_limites_e_variacao_grande(self):
        fora = CONSTITUICAO.validar_proposta("modelo", [{"caminho": ["recompensa_base"], "de": 60, "para": 1000}])
        self.assertTrue(fora)
        salto = CONSTITUICAO.validar_proposta("modelo", [{"caminho": ["recompensa_base"], "de": 60, "para": 100}])
        self.assertTrue(any("variação" in x for x in salto))

    def test_bloqueia_efeito_irreversivel_e_gatilho_individual(self):
        self.assertTrue(CONSTITUICAO.validar_proposta(
            "consequencia", [{"caminho": ["reversivel"], "de": True, "para": False}]))
        self.assertTrue(CONSTITUICAO.validar_proposta(
            "consequencia", [{"caminho": ["gatilho", "falhas_reais_na_janela"], "de": 3, "para": 1}]))
        self.assertTrue(CONSTITUICAO.validar_proposta(
            "consequencia", [{"caminho": ["gatilho", "janela_dias"], "de": 12, "para": 1}]))

    def test_proposta_valida_passa(self):
        self.assertEqual([], CONSTITUICAO.validar_proposta(
            "modelo", [{"caminho": ["etapas", "estrada", "distancia"], "de": 0.9, "para": 0.63}]))

    def test_classifica_risco(self):
        c = CONSTITUICAO
        self.assertEqual("baixo", c.classificar_risco("modelo", [{"caminho": ["recompensa_base"], "de": 60, "para": 66}]))
        self.assertEqual("medio", c.classificar_risco("modelo", [{"caminho": ["recompensa_base"], "de": 60, "para": 75}]))
        self.assertEqual("medio", c.classificar_risco("consequencia", [{"caminho": ["aviso_em"], "de": 2, "para": 1}]))
        self.assertEqual("alto", c.classificar_risco(
            "consequencia", [{"caminho": ["efeitos", 0, "delta_influencia"], "de": 10, "para": 12}]))

    def test_limites_de_influencia_e_tensao(self):
        self.assertEqual(90, CONSTITUICAO.limitar_influencia(120))
        self.assertEqual(10, CONSTITUICAO.limitar_influencia(-5))
        self.assertEqual(0, CONSTITUICAO.limitar_tensao(-3))


class TestCatalogo(unittest.TestCase):
    def test_publicar_e_reverter_preservam_historia(self):
        c = catalogo_inicial()
        base = c.atual(ESCOLTA)
        novo = dict(base, recompensa_base=70)
        self.assertEqual(2, c.publicar(ESCOLTA, novo, "admin_1", "teste"))
        self.assertEqual(3, c.reverter(ESCOLTA, 1, "admin_1"))
        self.assertEqual(base["recompensa_base"], c.atual(ESCOLTA)["recompensa_base"])
        self.assertEqual(3, len(c.historico(ESCOLTA)))

    def test_leitor_nao_escreve(self):
        leitor = catalogo_inicial().somente_leitura()
        self.assertIsInstance(leitor, LeitorCatalogo)
        self.assertFalse(hasattr(leitor, "publicar"))
        self.assertFalse(hasattr(leitor, "reverter"))

    def test_leitura_devolve_copia(self):
        c = catalogo_inicial()
        c.atual(ESCOLTA)["recompensa_base"] = 9999
        self.assertEqual(60, c.atual(ESCOLTA)["recompensa_base"])

    def test_diff_com_valor_desatualizado_gera_conflito(self):
        dados = catalogo_inicial().atual(ESCOLTA)
        with self.assertRaises(ConflitoDeVersao):
            aplicar_diffs(dados, [{"caminho": ["recompensa_base"], "de": 1, "para": 2}])


class TestTelemetria(unittest.TestCase):
    def setUp(self):
        self.t = Telemetria(b"sal")

    def test_sem_consentimento_nada_e_gravado(self):
        self.assertIsNone(self.t.registrar(1, "j1", False, pedido(), "aceitou"))
        self.assertEqual(0, self.t.total_eventos())

    def test_pseudonimo_e_estavel_e_nao_revela_o_id(self):
        a = self.t.pseudonimo("jogador-001")
        self.assertEqual(a, self.t.pseudonimo("jogador-001"))
        self.assertNotIn("jogador-001", a)
        self.assertNotEqual(a, Telemetria(b"outro-sal").pseudonimo("jogador-001"))

    def test_evento_nao_carrega_estatisticas_do_jogador(self):
        campos = set(Evento.__dataclass_fields__)
        permitidos = {"id", "dia", "jogador", "pedido_id", "modelo_id", "modelo_versao", "etapa",
                      "tipo", "duracao", "dificuldade_percebida", "faixa"}
        self.assertEqual(permitidos, campos)

    def test_k_anonimato_omite_grupos_pequenos(self):
        popular(self.t, ESCOLTA, 1, "estrada", 2, 1, 1)  # 4 jogadores < k=5
        self.assertEqual({}, self.t.funil(ESCOLTA, 1))
        popular(self.t, ESCOLTA, 1, "estrada", 3, 0, 0, prefixo="k")  # agora 7
        self.assertIn("estrada", self.t.funil(ESCOLTA, 1))

    def test_funil_conta_certo(self):
        popular(self.t, ESCOLTA, 1, "estrada", 10, 6, 4)
        f = self.t.funil(ESCOLTA, 1)["estrada"]
        self.assertEqual((20, 10, 6, 4), (f["chegaram"], f["concluiram"], f["abandonaram"], f["falharam"]))
        self.assertAlmostEqual(0.3, f["taxa_abandono"])

    def test_funil_separa_versoes(self):
        popular(self.t, ESCOLTA, 1, "estrada", 5, 5, 0)
        popular(self.t, ESCOLTA, 2, "estrada", 9, 1, 0)
        self.assertAlmostEqual(0.5, self.t.funil(ESCOLTA, 1)["estrada"]["taxa_abandono"])
        self.assertAlmostEqual(0.1, self.t.funil(ESCOLTA, 2)["estrada"]["taxa_abandono"])


class TestPrivacidade(unittest.TestCase):
    def setUp(self):
        self.srv = ServidorDeConfianca(b"chave")
        self.perfil = PerfilJogador("ana", self.srv)
        self.perfil.atualizar("nivel", 42)
        self.perfil.atualizar("espada", "Rara")

    def test_so_o_dono_le(self):
        self.assertEqual(42, self.perfil.ler("ana")["nivel"])
        with self.assertRaises(PermissionError):
            self.perfil.ler("bia")

    def test_compartilhamento_granular_valido(self):
        comp = self.perfil.compartilhar("espada", "bia", dia_atual=10, duracao_dias=1)
        self.assertTrue(conferir_compartilhamento(self.srv, comp, "bia", 10))
        self.assertTrue(conferir_compartilhamento(self.srv, comp, "bia", 11))

    def test_forjado_terceiro_e_expirado_sao_invalidos(self):
        comp = self.perfil.compartilhar("espada", "bia", dia_atual=10, duracao_dias=1)
        self.assertFalse(conferir_compartilhamento(self.srv, replace(comp, valor="Lendária"), "bia", 10))
        self.assertFalse(conferir_compartilhamento(self.srv, comp, "carla", 10))
        self.assertFalse(conferir_compartilhamento(self.srv, comp, "bia", 12))

    def test_assinatura_de_outro_servidor_nao_vale(self):
        comp = self.perfil.compartilhar("espada", "bia", 10, 1)
        outro = ServidorDeConfianca(b"outra-chave")
        self.assertFalse(conferir_compartilhamento(outro, comp, "bia", 10))

    def test_campo_inexistente(self):
        with self.assertRaises(KeyError):
            self.perfil.compartilhar("anel", "bia", 1)


class TestGuilda(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_inicial()
        self.g = Guilda(self.cat.somente_leitura(), random.Random(1))

    def test_pedido_nasce_da_necessidade(self):
        n = Necessidade(1, 5, "escassez_recurso", {"recurso": "ferro"}, 1.0)
        p = self.g.emitir(n, 5)
        self.assertEqual("escassez_recurso", self.cat.atual(p.modelo_id)["atende"])
        self.assertEqual("em_atendimento", n.estado)
        self.assertEqual(n.id, p.necessidade_id)
        self.assertEqual(5 + self.cat.atual(p.modelo_id)["expira_dias"], p.expira_em)

    def test_recompensa_cresce_com_a_gravidade_e_respeita_a_constituicao(self):
        leve = self.g.emitir(Necessidade(1, 1, "ameaca_faccao", {}, 0.0), 1)
        grave = self.g.emitir(Necessidade(2, 1, "ameaca_faccao", {}, 1.0), 1)
        self.assertLess(leve.recompensa, grave.recompensa)
        self.assertTrue(CONSTITUICAO.recompensa_min <= grave.recompensa <= CONSTITUICAO.recompensa_max)

    def test_pedido_guarda_a_versao_do_modelo_usada(self):
        self.cat.publicar(ESCOLTA, dict(self.cat.atual(ESCOLTA), recompensa_base=66), "admin", dia=2)
        self.g.rng = random.Random(0)
        antes = [self.g.emitir(Necessidade(i, 1, "escassez_recurso", {}, 0.0), 1) for i in range(1, 8)]
        self.assertIn(2, {p.modelo_versao for p in antes if p.modelo_id == ESCOLTA})

    def test_expiracao_distingue_os_tres_motivos(self):
        falhou = pedido(1, visto=5, tentativas=2)
        recusado = pedido(2, visto=5, tentativas=0)
        ignorado = pedido(3, visto=0, tentativas=0)
        cumprido = pedido(4, estado="cumprido")
        self.g.pedidos.extend([falhou, recusado, ignorado, cumprido])
        encerrados = self.g.expirar(3)
        self.assertEqual({1, 2, 3}, {p.id for p in encerrados})
        self.assertEqual("falhou", falhou.estado)
        self.assertEqual("expirou_visto_e_recusado", recusado.estado)
        self.assertEqual("expirou_sem_ser_visto", ignorado.estado)
        self.assertEqual("cumprido", cumprido.estado)

    def test_nao_expira_antes_do_prazo(self):
        p = pedido(1)
        self.g.pedidos.append(p)
        self.assertEqual([], self.g.expirar(2))
        self.assertEqual("aberto", p.estado)

    def test_visualizacao_conta_jogador_unico(self):
        p = pedido(1)
        self.g.pedidos.append(p)
        self.g.registrar_visualizacao(p, "a")
        self.g.registrar_visualizacao(p, "a")
        self.g.registrar_visualizacao(p, "b")
        self.assertEqual(2, p.visto_por)


class TestConsequencias(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_inicial()
        self.m = MotorDeConsequencias(self.cat.somente_leitura())
        self.mundo = Mundo()

    def falhas(self, quantas, dia_final, estado="falhou", tipo="escassez_recurso"):
        return [pedido(i, tipo=tipo, estado=estado, encerrado_em=dia_final - i, visto=3 if estado != "expirou_sem_ser_visto" else 0)
                for i in range(quantas)]

    def test_ignorado_nao_e_falhado(self):
        regs = self.m.avaliar(20, self.mundo, self.falhas(5, 20, estado="expirou_sem_ser_visto"))
        self.assertEqual([], regs)
        self.assertEqual(40, self.mundo.faccoes[SEITA].influencia)

    def test_aviso_vem_antes_do_efeito(self):
        regs = self.m.avaliar(20, self.mundo, self.falhas(2, 20))
        self.assertEqual(["aviso"], [r["tipo"] for r in regs])
        self.assertIn("rumor", regs[0])
        self.assertEqual(40, self.mundo.faccoes[SEITA].influencia)  # ainda sem efeito
        self.assertGreater(self.mundo.tensao(), 20)  # mas a tensão subiu

    def test_aviso_nao_se_repete_para_o_mesmo_numero_de_falhas(self):
        pedidos = self.falhas(2, 20)
        self.m.avaliar(20, self.mundo, pedidos)
        t = self.mundo.tensao()
        self.assertEqual([], self.m.avaliar(21, self.mundo, pedidos))
        self.assertEqual(t, self.mundo.tensao())

    def test_efeito_dispara_com_falhas_reais_suficientes(self):
        regs = self.m.avaliar(20, self.mundo, self.falhas(3, 20))
        self.assertEqual(["efeito"], [r["tipo"] for r in regs])
        self.assertEqual(50, self.mundo.faccoes[SEITA].influencia)
        self.assertEqual(54, self.mundo.faccoes[ORDEM].influencia)

    def test_recusa_visivel_tambem_conta(self):
        regs = self.m.avaliar(20, self.mundo, self.falhas(3, 20, estado="expirou_visto_e_recusado"))
        self.assertEqual(["efeito"], [r["tipo"] for r in regs])

    def test_falhas_fora_da_janela_nao_contam(self):
        velhas = [pedido(i, estado="falhou", encerrado_em=1, visto=2) for i in range(5)]
        self.assertEqual([], self.m.avaliar(30, self.mundo, velhas))

    def test_tipo_de_pedido_errado_nao_dispara(self):
        self.assertEqual([], self.m.avaliar(20, self.mundo, self.falhas(5, 20, tipo="outro_tipo")))

    def test_cooldown_e_falhas_ja_consumidas(self):
        pedidos = self.falhas(3, 20)
        self.m.avaliar(20, self.mundo, pedidos)
        # as mesmas 3 falhas não podem disparar de novo, nem durante nem depois do cooldown
        self.assertEqual([], self.m.avaliar(21, self.mundo, pedidos))
        self.assertEqual([], self.m.avaliar(27, self.mundo, pedidos))
        self.assertEqual(50, self.mundo.faccoes[SEITA].influencia)
        # falhas NOVAS depois do cooldown disparam
        novas = [pedido(100 + i, estado="falhou", encerrado_em=28, visto=2) for i in range(3)]
        self.assertEqual(["efeito"], [r["tipo"] for r in self.m.avaliar(28, self.mundo, pedidos + novas)])

    def test_efeito_respeita_o_teto_da_constituicao(self):
        self.mundo.faccoes[SEITA].influencia = 88
        self.m.avaliar(20, self.mundo, self.falhas(3, 20))
        self.assertEqual(90, self.mundo.faccoes[SEITA].influencia)

    def test_efeito_nunca_passa_do_limite_por_efeito_mesmo_se_o_catalogo_mandar(self):
        regra = self.cat.atual(REGRA_ESCASSEZ)
        regra["efeitos"][0]["delta_influencia"] = 80  # catálogo adulterado
        self.cat.publicar(REGRA_ESCASSEZ, regra, "teste")
        self.m.avaliar(20, self.mundo, self.falhas(3, 20))
        self.assertEqual(40 + CONSTITUICAO.max_delta_influencia_por_efeito, self.mundo.faccoes[SEITA].influencia)

    def test_contrapeso_reduz_acima_do_limiar_e_para_nele(self):
        self.mundo.faccoes[SEITA].influencia = 80
        self.m.aplicar_contrapeso(self.mundo)
        self.assertEqual(78, self.mundo.faccoes[SEITA].influencia)
        self.mundo.faccoes[SEITA].influencia = 66
        for _ in range(5):
            self.m.aplicar_contrapeso(self.mundo)
        self.assertEqual(65, self.mundo.faccoes[SEITA].influencia)

    def test_contrapeso_nao_empilha_regras_e_vale_a_mais_forte(self):
        # duas regras descrevem resistência à mesma facção: aplica-se UMA, a mais forte
        regra = self.cat.atual(REGRA_ESCASSEZ)
        regra["contrapeso"]["delta_por_dia"] = -5
        self.cat.publicar(REGRA_ESCASSEZ, regra, "teste")
        self.mundo.faccoes[SEITA].influencia = 80
        regs = self.m.aplicar_contrapeso(self.mundo)
        self.assertEqual(1, len(regs))
        self.assertEqual(75, self.mundo.faccoes[SEITA].influencia)

    def test_contrapeso_nao_mexe_abaixo_do_limiar(self):
        self.mundo.faccoes[SEITA].influencia = 50
        self.assertEqual([], self.m.aplicar_contrapeso(self.mundo))
        self.assertEqual(50, self.mundo.faccoes[SEITA].influencia)


class TestMundo(unittest.TestCase):
    def test_escassez_gera_necessidade_uma_vez(self):
        m = Mundo()
        m.recursos["ferro"] = 10
        self.assertEqual(1, len(m.detectar_necessidades(1)))
        self.assertEqual(0, len(m.detectar_necessidades(2)))  # já há uma ativa

    def test_ameaca_nasce_da_influencia_da_seita(self):
        m = Mundo()
        self.assertEqual([], [n for n in m.detectar_necessidades(1) if n.tipo == "ameaca_faccao"])
        m.faccoes[SEITA].influencia = 60
        self.assertEqual(["ameaca_faccao"], [n.tipo for n in m.detectar_necessidades(2)])

    def test_missao_cumprida_muda_o_mundo(self):
        m = Mundo()
        m.aplicar_rendimento({"recurso": "ferro", "quantidade": 50})
        self.assertEqual(95, m.recursos["ferro"])
        m.faccoes[SEITA].influencia = 60
        m.aplicar_rendimento({"efeitos": [{"faccao": SEITA, "delta_influencia": -9}], "delta_tensao": -6})
        self.assertEqual(51, m.faccoes[SEITA].influencia)
        self.assertEqual(14, m.tensao())

    def test_seita_forte_reduz_a_producao(self):
        m = Mundo()
        base = m.producao_ferro()
        m.faccoes[SEITA].influencia = 80
        self.assertLess(m.producao_ferro(), base)

    def test_ferro_nunca_fica_negativo(self):
        m = Mundo()
        for _ in range(50):
            m.avancar_economia()
        self.assertGreaterEqual(m.recursos["ferro"], 0)


class TestAdmin(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_inicial()
        self.aud = Auditoria()
        self.adm = Admin(self.cat, self.aud)

    def prop(self, pid=1, alvo_tipo="modelo", chave=ESCOLTA, diffs=None, declarado="baixo"):
        diffs = diffs or [{"caminho": ["recompensa_base"], "de": 60, "para": 66}]
        return Proposta(id=pid, criada_em=5, alvo_tipo=alvo_tipo, alvo_chave=chave,
                        versao_base=self.cat.versao(chave), diffs=diffs, motivo="teste",
                        evidencia={}, simulacao={}, risco_declarado=declarado, risco=declarado)

    def test_baixo_risco_uma_aprovacao_aplica_e_versiona(self):
        p = self.adm.submeter(self.prop())
        self.assertEqual("pendente", p.estado)
        self.assertEqual(60, self.cat.atual(ESCOLTA)["recompensa_base"])  # propor não muda nada
        self.adm.aprovar(1, "admin_1", 6)
        self.assertEqual("aprovada", p.estado)
        self.assertEqual(66, self.cat.atual(ESCOLTA)["recompensa_base"])
        self.assertEqual((1, 2), (p.versao_anterior, p.versao_aplicada))

    def test_risco_alto_exige_duas_aprovacoes_de_admins_diferentes(self):
        diffs = [{"caminho": ["efeitos", 0, "delta_influencia"], "de": 10, "para": 12}]
        p = self.adm.submeter(self.prop(2, "consequencia", REGRA_ESCASSEZ, diffs, declarado="baixo"))
        self.assertEqual("alto", p.risco)  # a Constituição calcula, não o Cardinal
        self.adm.aprovar(2, "admin_1", 6)
        self.assertEqual("pendente", p.estado)
        with self.assertRaises(ErroDeGovernanca):
            self.adm.aprovar(2, "admin_1", 6)  # o mesmo admin não vale duas vezes
        self.adm.aprovar(2, "admin_2", 6)
        self.assertEqual("aprovada", p.estado)
        self.assertEqual(12, self.cat.atual(REGRA_ESCASSEZ)["efeitos"][0]["delta_influencia"])

    def test_proposta_que_viola_a_constituicao_fica_bloqueada(self):
        diffs = [{"caminho": ["reversivel"], "de": True, "para": False}]
        p = self.adm.submeter(self.prop(3, "consequencia", REGRA_ESCASSEZ, diffs))
        self.assertEqual("bloqueada", p.estado)
        with self.assertRaises(ErroDeGovernanca):
            self.adm.aprovar(3, "admin_1", 6)
        self.assertTrue(self.cat.atual(REGRA_ESCASSEZ)["reversivel"])

    def test_rejeitar_nao_muda_o_catalogo(self):
        self.adm.submeter(self.prop())
        self.adm.rejeitar(1, "admin_1", 6, "não")
        self.assertEqual(60, self.cat.atual(ESCOLTA)["recompensa_base"])
        self.assertEqual("rejeitada", self.adm.proposta(1).estado)

    def test_rollback_restaura_a_versao_anterior(self):
        self.adm.submeter(self.prop())
        self.adm.aprovar(1, "admin_1", 6)
        self.adm.reverter(1, "admin_1", 7, "piorou")
        self.assertEqual(60, self.cat.atual(ESCOLTA)["recompensa_base"])
        self.assertEqual("revertida", self.adm.proposta(1).estado)
        self.assertEqual(3, self.cat.versao(ESCOLTA))  # a história não é apagada

    def test_so_aprovada_pode_ser_revertida(self):
        self.adm.submeter(self.prop())
        with self.assertRaises(ErroDeGovernanca):
            self.adm.reverter(1, "admin_1", 6)

    def test_proposta_obsoleta_e_rejeitada_sem_aplicar(self):
        self.adm.submeter(self.prop(1))
        self.adm.submeter(self.prop(2, diffs=[{"caminho": ["recompensa_base"], "de": 60, "para": 70}]))
        self.adm.aprovar(1, "admin_1", 6)
        self.adm.aprovar(2, "admin_1", 6)  # o alvo já mudou desde que a #2 foi feita
        self.assertEqual("rejeitada", self.adm.proposta(2).estado)
        self.assertIn("obsoleta", self.adm.proposta(2).nota)
        self.assertEqual(66, self.cat.atual(ESCOLTA)["recompensa_base"])

    def test_auto_aprovacao_so_existe_se_ligada_e_so_para_baixo_risco(self):
        self.adm.submeter(self.prop(1))
        self.assertEqual("pendente", self.adm.proposta(1).estado)  # padrão: desligada
        auto = Admin(self.cat, Auditoria(), auto_aprovar_baixo_risco=True)
        p = auto.submeter(self.prop(5, diffs=[{"caminho": ["recompensa_base"], "de": 60, "para": 75}]))
        self.assertEqual("pendente", p.estado)  # risco médio: não é automática
        alta = [{"caminho": ["efeitos", 0, "delta_influencia"], "de": 10, "para": 12}]
        self.assertEqual("pendente", auto.submeter(self.prop(6, "consequencia", REGRA_ESCASSEZ, alta)).estado)

    def test_auditoria_encadeada_detecta_adulteracao(self):
        self.adm.submeter(self.prop())
        self.adm.aprovar(1, "admin_1", 6)
        self.assertTrue(self.aud.verificar())
        self.aud._reg[0]["detalhe"]["risco"] = "baixo-forjado"
        self.assertFalse(self.aud.verificar())


class TestPropostas(unittest.TestCase):
    def setUp(self):
        self.cat = catalogo_inicial()
        self.leitor = self.cat.somente_leitura()
        self.tele = Telemetria(b"sal")
        self.guilda = Guilda(self.leitor, random.Random(1))
        self.mundo = Mundo()
        self.motor = MotorDePropostas(self.leitor, self.tele, self.guilda)

    def test_wilson(self):
        self.assertEqual((0.0, 1.0), intervalo_wilson(0, 0))
        lo, hi = intervalo_wilson(50, 100)
        self.assertTrue(lo < 0.5 < hi)
        lo2, hi2 = intervalo_wilson(500, 1000)
        self.assertLess(hi2 - lo2, hi - lo)

    def test_propoe_encurtar_distancia_com_evidencia_suficiente(self):
        popular(self.tele, ESCOLTA, 1, "estrada", 16, 18, 4)
        props = self.motor.analisar(10, self.mundo)
        self.assertEqual(1, len(props))
        p = props[0]
        self.assertEqual(["etapas", "estrada", "distancia"], p.diffs[0]["caminho"])
        self.assertEqual(0.63, p.diffs[0]["para"])
        self.assertEqual(ESCOLTA, p.alvo_chave)
        self.assertIn("hipótese", p.simulacao["metodo"])
        self.assertIn("ic95_abandono", p.evidencia)
        self.assertLess(p.simulacao["abandono_previsto"], p.simulacao["abandono_atual"])

    def test_nao_propoe_com_amostra_pequena(self):
        popular(self.tele, ESCOLTA, 1, "estrada", 3, 6, 0)
        self.assertEqual([], self.motor.analisar(10, self.mundo))

    def test_nao_propoe_quando_o_intervalo_de_confianca_nao_sustenta(self):
        popular(self.tele, ESCOLTA, 1, "estrada", 11, 3, 0)  # 21% de 14: ruído provável
        self.assertEqual([], self.motor.analisar(10, self.mundo))

    def test_carencia_impede_repetir_a_mesma_proposta(self):
        popular(self.tele, ESCOLTA, 1, "estrada", 16, 18, 4)
        self.assertEqual(1, len(self.motor.analisar(10, self.mundo)))
        self.assertEqual([], self.motor.analisar(11, self.mundo))
        self.assertEqual(1, len(self.motor.analisar(25, self.mundo)))

    def test_propoe_mais_recompensa_quando_quase_ninguem_aceita(self):
        self.guilda.vistos_por_versao[(ESCOLTA, 1)] = 60
        self.guilda.aceitos_por_versao[(ESCOLTA, 1)] = 2
        props = self.motor.analisar(10, self.mundo)
        self.assertEqual(1, len(props))
        self.assertEqual((60, 69), (props[0].diffs[0]["de"], props[0].diffs[0]["para"]))

    def test_propoe_reforcar_contrapeso_quando_faccao_fica_no_teto(self):
        self.mundo.dias_no_teto[SEITA] = 6
        props = self.motor.analisar(10, self.mundo)
        alvo = [p for p in props if p.alvo_tipo == "consequencia"]
        self.assertTrue(alvo)
        self.assertEqual((-2, -3), (alvo[0].diffs[0]["de"], alvo[0].diffs[0]["para"]))
        self.assertEqual("medio", alvo[0].risco_declarado)

    def test_o_motor_so_recebe_leitura_do_catalogo(self):
        self.assertIsInstance(self.motor.catalogo, LeitorCatalogo)
        self.assertFalse(hasattr(self.motor.catalogo, "publicar"))

    def test_avaliacao_pos_aprovacao_compara_versoes(self):
        popular(self.tele, ESCOLTA, 1, "estrada", 10, 10, 0)
        popular(self.tele, ESCOLTA, 2, "estrada", 16, 4, 0)
        p = Proposta(id=1, criada_em=1, alvo_tipo="modelo", alvo_chave=ESCOLTA, versao_base=1,
                     diffs=[{"caminho": ["etapas", "estrada", "distancia"], "de": 0.9, "para": 0.63}],
                     motivo="", evidencia={}, simulacao={"abandono_previsto": 0.3},
                     risco_declarado="baixo", risco="baixo", estado="aprovada",
                     versao_anterior=1, versao_aplicada=2)
        r = avaliar_aplicacao(self.tele, p)
        self.assertEqual("melhorou", r["veredito"])
        self.assertEqual((0.5, 0.2), (r["abandono_antes"], r["abandono_depois"]))

    def test_avaliacao_sem_dados_nao_inventa_veredito(self):
        p = Proposta(id=1, criada_em=1, alvo_tipo="modelo", alvo_chave=ESCOLTA, versao_base=1,
                     diffs=[{"caminho": ["etapas", "estrada", "distancia"], "de": 0.9, "para": 0.63}],
                     motivo="", evidencia={}, simulacao={}, risco_declarado="baixo", risco="baixo",
                     estado="aprovada", versao_anterior=1, versao_aplicada=2)
        self.assertEqual("dados insuficientes", avaliar_aplicacao(self.tele, p)["veredito"])


class TestIsolamento(unittest.TestCase):
    def test_o_cardinal_nao_importa_o_modulo_de_privacidade(self):
        for mod in (consequencias, guilda_mod, propostas_mod, tele_mod):
            self.assertNotIn("privacidade", inspect.getsource(mod), mod.__name__)

    def test_so_o_admin_recebe_o_catalogo_com_escrita(self):
        c = Ciclo(seed=1, n_jogadores=5)
        for parte in (c.guilda.catalogo, c.consequencias.catalogo, c.motor.catalogo):
            self.assertIsInstance(parte, LeitorCatalogo)
        self.assertIsInstance(c.admin._catalogo, Catalogo)


class TestCicloIntegrado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c = Ciclo(seed=7).rodar(120)

    def tipos(self):
        return {e["tipo"] for e in self.c.cronica}

    def test_determinismo(self):
        outro = Ciclo(seed=7).rodar(120)
        self.assertEqual(self.c.serie, outro.serie)
        self.assertEqual(self.c.cronica, outro.cronica)

    def test_seeds_diferentes_dao_historias_diferentes(self):
        self.assertNotEqual(self.c.serie, Ciclo(seed=8).rodar(120).serie)

    def test_laco_narrativo_fecha(self):
        """falhas reais -> rumor -> consequência -> nova necessidade -> missão cumprida muda a facção"""
        self.assertTrue({"rumor", "consequencia"} <= self.tipos())
        ameacas = [p for p in self.c.guilda.pedidos if p.tipo == "ameaca_faccao"]
        self.assertTrue(ameacas, "a consequência deveria gerar uma ameaça de facção")
        self.assertTrue(any(p.estado == "cumprido" for p in ameacas))
        seita = [s["seita"] for s in self.c.serie]
        self.assertGreaterEqual(max(seita), 50)
        self.assertLess(seita[-1], max(seita))  # a seita voltou a baixar

    def test_laco_evolutivo_fecha(self):
        """telemetria -> proposta -> Admin -> nova versão -> avaliação"""
        aprovadas = [p for p in self.c.admin.propostas.values() if p.estado == "aprovada"]
        self.assertTrue(aprovadas)
        p = aprovadas[0]
        self.assertGreater(self.c.catalogo.versao(p.alvo_chave), 1)
        self.assertIn("avaliacao", self.tipos())
        usadas = {x.modelo_versao for x in self.c.guilda.pedidos if x.modelo_id == p.alvo_chave}
        self.assertIn(p.versao_aplicada, usadas, "pedidos novos deveriam usar a versão aprovada")

    def test_cardinal_nunca_escreveu_no_catalogo(self):
        for chave in self.c.catalogo.chaves():
            for h in self.c.catalogo.historico(chave)[1:]:
                self.assertTrue(h["autor"].startswith("admin"), (chave, h))

    def test_telemetria_so_de_quem_consentiu(self):
        nao = {self.c.telemetria.pseudonimo(j.id) for j in self.c.jogadores if not j.consente}
        self.assertTrue(nao)
        self.assertEqual(set(), {e.jogador for e in self.c.telemetria._eventos} & nao)

    def test_auditoria_integra(self):
        self.assertTrue(self.c.auditoria.verificar())

    def test_toda_decisao_de_proposta_aprovada_foi_auditada(self):
        acoes = [r["acao"] for r in self.c.auditoria.registros()]
        self.assertIn("proposta_criada", acoes)
        self.assertIn("proposta_aplicada", acoes)


class TestInvariantes(unittest.TestCase):
    def test_invariantes_em_varias_seeds(self):
        for seed in (1, 2, 3, 5, 9):
            c = Ciclo(seed=seed, n_jogadores=40).rodar(80)
            for s in c.serie:
                self.assertTrue(10 <= s["ordem"] <= 90 and 10 <= s["seita"] <= 90, (seed, s))
                self.assertTrue(0 <= s["tensao"] <= 100 and s["ferro"] >= 0, (seed, s))
            for p in c.guilda.pedidos:
                self.assertIn(p.estado, ESTADOS_PEDIDO)
                if p.estado == "falhou":
                    self.assertGreater(p.tentativas, 0)
                elif p.estado == "expirou_visto_e_recusado":
                    self.assertTrue(p.visto_por > 0 and p.tentativas == 0)
                elif p.estado == "expirou_sem_ser_visto":
                    self.assertTrue(p.visto_por == 0 and p.tentativas == 0)
                elif p.estado == "cumprido":
                    self.assertGreaterEqual(p.tentativas, 1)
            for n in c.mundo.necessidades:
                self.assertIn(n.estado, ("aberta", "em_atendimento", "atendida"))
            self.assertTrue(c.auditoria.verificar())


if __name__ == "__main__":
    unittest.main()
