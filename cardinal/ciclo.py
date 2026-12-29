"""Orquestrador do ciclo completo, um dia por vez.

  necessidade -> pedido -> jogadores -> telemetria -> consequência no mundo
                                                  \\-> proposta -> Admin -> catálogo

Dois laços: o NARRATIVO (o mundo reage às falhas) e o EVOLUTIVO (o sistema
sugere melhorias). O Admin só participa do segundo.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import replace
import random
from typing import Any, Callable, Optional

from .admin import Admin
from .auditoria import Auditoria
from .catalogo import Catalogo
from .conteudo import carregar_conteudo_secreto, carregar_conteudo_ferraria, carregar_conteudo_inicial
from .constituicao import CONSTITUICAO, Constituicao
from .consequencias import MotorDeConsequencias
from .guilda import VIVOS, Guilda
from .jogadores import JogadorSimulado
from .bestiario import ZONAS_DE_MASMORRA, Armazem, monstros_da_zona, rolar_drops
import zlib
from .desavencas import PlanejadorDeCaminhos, RegistroDeDesavencas
from .missoes_secretas import MISSOES_INICIAIS, RegistroDeMissoes
from .combate_gestos import lutar
from .cacada_livre import PODER_MINIMO_DA_ZONA, MundoAberto, expedicao
from .estouro import GestaoDeEstouro
from .imoveis import RegistroDeImoveis
from .mare import FAIXA_DA_ZONA_COMUM, GestaoDeMare
from .mutacao import GestaoDeMutacao
from .rumores import Rumores
from .adaptacao import GestaoDeAdaptacao
from .feitos import RegistroDeFeitos
from .combate import Arma
from .classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, RegistroDeClasses
from .equipamento import RARIDADE_DO_METAL, classificar, raridade_possivel
from . import arquivo, leilao, obras
from .ferraria import ETAPAS, RECEITAS, Artesao, escalar, forjar, forjar_em_equipe
from .raridade import RARIDADES, indice
from .modelos import Pedido, Proposta
from .mercado import ErroDeMercado, Mercado
from .combate import custo_do_reparo, desgastar, poder_base
from .progressao import ganhar_xp, perfil_de_combate, perfil_de_oficio, previa_do_hibrido
from .oficinas import ErroDeOficina, RegistroDeOficinas, ferro_necessario
from .mundo import Mundo
from .privacidade import ServidorDeConfianca
from .propostas import MotorDePropostas, avaliar_aplicacao
from .telemetria import Telemetria

PoliticaAdmin = Callable[[Proposta], tuple[str, str]]


def politica_demo(p: Proposta) -> tuple[str, str]:
    """Admin roteirizado da demo: aprova tudo que passou pela Constituição."""
    return "aprovar", "revisado: dentro do esperado"


class Ciclo:
    def __init__(self, seed: int = 7, n_jogadores: int = 60,
                 politica_admin: Optional[PoliticaAdmin] = politica_demo,
                 admins: tuple[str, ...] = ("admin_1", "admin_2"),
                 constituicao: Constituicao = CONSTITUICAO,
                 intervalo_analise: int = 7,
                 choques_de_atividade: tuple[tuple[int, int, float], ...] = ((20, 40, 0.15),),
                 ferraria: bool = False, taxa_ferreiros: float = 0.25,
                 combate_por_gestos: bool = True, leiloeiros: int = 0) -> None:
        self.combate_por_gestos = combate_por_gestos
        self.n_leiloeiros = max(0, int(leiloeiros))             # quantos simulados vendem e compram na casa de leilões (0: só o mercado antigo)
        self.leiloeiros: list[str] = []
        self.vendas_no_leilao = self.compras_no_leilao = self.imposto_do_leilao_simulado = 0
        self.c = constituicao
        self.rng = random.Random(seed)
        self.catalogo = Catalogo()  # escrita: só o Admin
        carregar_conteudo_inicial(self.catalogo)
        self.ferraria = ferraria
        if ferraria:
            carregar_conteudo_ferraria(self.catalogo)
            carregar_conteudo_secreto(self.catalogo)
        leitor = self.catalogo.somente_leitura()  # o Cardinal só recebe isto
        self.auditoria = Auditoria()
        self.admin = Admin(self.catalogo, self.auditoria, constituicao)
        self.mundo = Mundo(constituicao)
        self.guilda = Guilda(leitor, self.rng, constituicao)
        self.servidor = ServidorDeConfianca(f"chave-{seed}".encode())
        self.telemetria = Telemetria(f"sal-{seed}".encode(), constituicao)
        self.consequencias = MotorDeConsequencias(leitor, constituicao)
        self.motor = MotorDePropostas(leitor, self.telemetria, self.guilda, constituicao)
        self.jogadores = [JogadorSimulado.sortear(i, self.rng) for i in range(n_jogadores)]
        self.politica_admin = politica_admin
        self.admins = admins
        self.intervalo_analise = intervalo_analise
        # (dia_inicial, dia_final, multiplicador): ex.: feriado, manutenção.
        # É o mundo real; o Cardinal não sabe disso, só vê os pedidos falharem.
        self.choques = choques_de_atividade
        self.dia = 0
        self.cronica: list[dict[str, Any]] = []
        self.serie: list[dict[str, Any]] = []
        self.arquivados: dict[str, tuple[int, str]] = {}      # o que já saiu da memória para o arquivo (arquivo.py): registro -> (quantos, último maço)
        self._ja_tentou: set[tuple[int, str]] = set()
        self._aprovadas_avaliadas: set[int] = set()
        if ferraria:
            self._iniciar_ferraria(seed, taxa_ferreiros)

    def _iniciar_ferraria(self, seed: int, taxa_ferreiros: float) -> None:
        # fluxo aleatório próprio: ligar a ferraria não muda o que o resto do mundo sorteia
        self.rf = random.Random(seed * 7919 + 13)
        self.mundo.ativar_arsenal()
        self.mundo.consumo_ferro = 6.0  # o resto do consumo agora é a forja explícita
        self.registro = RegistroDeOficinas(self.c)
        self.artesaos: dict[str, Artesao] = {}
        for jog in self.jogadores:
            self.registro.creditar(jog.id, self.rf.randint(40, 260))
            if self.rf.random() < taxa_ferreiros:
                self.artesaos[jog.id] = Artesao.sortear(jog.id, self.rf, centro=jog.habilidade)
        self._encomendas_tentadas: set[tuple[int, str]] = set()
        # classes: o catálogo secreto fica só aqui; o Cardinal (leitor do catálogo) não o recebe
        self.classes = RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)
        self.personagens = {}
        for jog in self.jogadores:
            self.personagens[jog.id] = self.classes.criar_personagem(
                jog.id, "guerreiro_normal", sorte=round(self.rf.uniform(5, 40), 1),
                profissao_inicial="ferreiro_normal" if jog.id in self.artesaos else None)
        self.armazem = Armazem(self.c)
        self.aberto = MundoAberto()
        self.estouro = GestaoDeEstouro(self.c)
        self.mutacao = GestaoDeMutacao(self.c)
        self.rumores = Rumores(self.c)
        self.adaptacao = GestaoDeAdaptacao(self.c)
        self.mare = GestaoDeMare(self.c)
        self.pago_na_mare = 0
        self.imoveis = RegistroDeImoveis(self.c)
        self.mecenato: dict[str, dict] = {}   # zona -> {patrono, valor, expira_em}
        self.moedas_de_mecenato_taxa = 0      # sumidouro: fatia da Guilda
        self.recompensas_de_mecenato = 0      # pago aos jogadores que conquistaram
        self.moedas_de_treino = 0         # sumidouro: taxa de treino das classes novas
        self.moedas_de_manutencao = 0     # sumidouro: manutenção das oficinas
        self.moedas_de_pedidos = 0        # recompensas dos pedidos da Guilda
        self.moedas_de_missoes = 0        # recompensas das missões secretas
        self.moedas_de_coleta = 0         # compras de saque das coletas dos pedidos
        self.reanimacoes = 0
        self.alertas_ao_admin: list[dict] = []
        self.feitos = RegistroDeFeitos()
        self.pago_no_chamado = 0
        self.moedas_de_reparo = 0     # sumidouro de moedas: o conserto sai do mundo
        self.desgastes = 0
        self.reparos_em_oficinas = 0
        self.moedas_de_reparo_em_oficinas = 0   # fica no mundo: vai para jogadores e cofres de oficinas
        self.reparos_no_mundo = 0
        self.niveis_subidos = 0
        self.hibridos_aceitos = 0
        self.hibridos_recusados_hoje = 0
        self.missoes = RegistroDeMissoes(MISSOES_INICIAIS, self.classes, c=self.c)
        # o Cardinal (Planejador) só lê o catálogo e só recebe CASOS ANÔNIMOS
        self.desavencas = RegistroDeDesavencas(
            PlanejadorDeCaminhos(self.catalogo.somente_leitura(), random.Random(seed * 31 + 5), self.c), self.c)
        self.moedas_de_multas = 0
        self.mercado = Mercado(self.c)
        self.compras = 0
        self.expedicoes: list = []
        self.vendas_nao_feitas = 0      # saque que não coube no orçamento do dia e ficou na mochila
        self.vendas_perdidas = 0        # saque descartado porque a mochila encheu
        self.saque_pendente: dict[str, list] = {}
        self.gasto_cacada_por_dia: dict[int, int] = {}
        self.mundo.ativar_nucleos(self.armazem, self.c.limiar_nucleos)
        self.nucleos_usados: list[str] = []
        self.capacidade_por_dia: dict[int, str] = {}
        self.equipamentos = []  # tudo que foi forjado (para estatística agregada)
        self.sem_ferro_dias = 0
        if self.n_leiloeiros:
            ferreiros = sorted(self.artesaos)
            outros = sorted(j.id for j in self.jogadores if j.id not in self.artesaos)
            self.leiloeiros = (ferreiros[: self.n_leiloeiros // 2] + outros)[: self.n_leiloeiros]

    def _log(self, tipo: str, texto: str, **extra: Any) -> None:
        self.cronica.append({"dia": self.dia, "tipo": tipo, "texto": texto, **extra})

    # ------------------------------------------------------------------
    def passo(self) -> None:
        self.dia += 1
        dia = self.dia
        self.mundo.dia = dia

        # 1. a simulação avança e o mundo gera necessidades
        self.mundo.avancar_economia()
        for r in self.consequencias.aplicar_contrapeso(self.mundo):
            self._log("contrapeso", f"Resistência local enfraquece {r['faccao']}: {r['de']:.0f} -> {r['para']:.0f}")
        for n in self.mundo.detectar_necessidades(dia):
            self._log("necessidade", f"O mundo precisa de atenção: {n.tipo} (gravidade {n.gravidade})",
                      relevante=n.tipo == "ameaca_faccao")

        # 2. a Guilda transforma necessidades abertas em pedidos
        if self.ferraria:
            self.capacidade_por_dia[dia] = self._capacidade_da_vila()
        atendidas_por = {p.necessidade_id for p in self.guilda.pedidos if p.estado in VIVOS}
        for n in self.mundo.necessidades:
            if n.estado == "em_atendimento" and n.id not in atendidas_por:      # o pedido dela venceu com um jogador entre um dia e outro
                n.estado = "aberta"
                n.reemissoes += 1
            if n.estado == "aberta":
                p = self.guilda.emitir(n, dia, self._capacidade_da_vila())
                self._log("pedido", f"Guilda: pedido #{p.id} '{p.modelo_id}' v{p.modelo_versao} "
                                    f"({p.emissor}, recompensa {p.recompensa}, expira dia {p.expira_em})",
                          relevante=p.tipo == "ameaca_faccao")

        # 3. jogadores agem; a telemetria grava só quem consentiu
        self._jogadores_agem(dia)
        if self.ferraria:
            self._ferreiros_agem(dia)
            self._cacada_livre(dia)
            self._compras(dia)
            self._manutencao_das_oficinas()
            self._imoveis_do_dia()
            self._expirar_mecenato(dia)
            self._missoes_secretas(dia)
            self._alerta_de_lendarios(dia)
            self._ofertas_de_hibrido(dia)

        # 4. pedidos vencidos são classificados; a necessidade volta a abrir
        for p in self.guilda.expirar(dia):
            self.mundo.necessidade(p.necessidade_id).estado = "aberta"
            self.mundo.necessidade(p.necessidade_id).reemissoes += 1
            self._log("expirou", f"Pedido #{p.id} encerrou como '{p.estado}' (visto por {p.visto_por}, tentativas {p.tentativas})")

        # 5. falhas reais e coletivas viram consequência no mundo
        antes = self._influencias()
        for r in self.consequencias.avaliar(dia, self.mundo, self.guilda.pedidos):
            if r["tipo"] == "aviso":
                self._log("rumor", f"RUMOR ({r['falhas']} falhas reais): {r['rumor']}")
            else:
                self._log("consequencia",
                          f"CONSEQUÊNCIA '{r['regra']}' após {r['falhas']} falhas reais: "
                          f"{self._mudanca(antes, self._influencias())}")
        self.mundo.decair_tensao()
        self.mundo.contar_teto()

        # 6. automelhoria: o Cardinal propõe, o Admin decide
        if dia % self.intervalo_analise == 0:
            for prop in self.motor.analisar(dia, self.mundo):
                prop = self.admin.submeter(prop)
                self._log("proposta", f"Proposta #{prop.id} [{prop.risco}/{prop.estado}] {prop.motivo}", proposta=prop.id)
        if self.politica_admin is not None:
            self._admin_decide(dia)
        self._avaliar_aprovadas(dia)

        extra = {}
        if self.ferraria:
            extra = {"nucleos": self.armazem.nucleos(), "ofertas": len(self.mercado.abertas()),
                     "vendas": len(self.mercado.vendas), "oficinas": len(self.registro.oficinas) - 1,
                     "entregas": sum(o.entregas for o in self.registro.oficinas.values())}
        self.serie.append({**self.mundo.instantaneo(), **extra,
                           "pedidos_abertos": len(self.guilda.abertos()),
                           "eventos": self.telemetria.total_eventos()})

    def _influencias(self) -> dict[str, float]:
        return {fid: f.influencia for fid, f in self.mundo.faccoes.items()}

    @staticmethod
    def _mudanca(antes: dict[str, float], depois: dict[str, float]) -> str:
        nomes = {"ordem_do_martelo": "Ordem", "seita_das_cinzas": "Seita"}
        partes = [f"{nomes.get(k, k)} {antes[k]:.0f}->{depois[k]:.0f}"
                  for k in antes if antes[k] != depois[k]]
        return ", ".join(partes) or "sem mudança de influência"

    def _multiplicador_de_atividade(self, dia: int) -> float:
        mult = 1.0
        for ini, fim, m in self.choques:
            if ini <= dia <= fim:
                mult *= m
        return mult

    def _jogadores_agem(self, dia: int) -> None:
        mult = self._multiplicador_de_atividade(dia)
        for jog in self.rng.sample(self.jogadores, len(self.jogadores)):
            if not jog.ativo_hoje(self.rng, mult):
                continue
            pseud = self.telemetria.pseudonimo(jog.id)
            for pedido in list(self.guilda.abertos()):
                if pedido.exigencia is not None:
                    continue  # encomenda de equipamento: é com os ferreiros (_ferreiros_agem)
                self.guilda.registrar_visualizacao(pedido, pseud)
                modelo = self.catalogo.dados_da_versao(pedido.modelo_id, pedido.modelo_versao)
                etapas = self._etapas_da_faixa(modelo["etapas"], self._faixa_de(jog.id))
                if (pedido.id, jog.id) in self._ja_tentou:
                    continue
                if self.rng.random() >= jog.prob_aceitar(pedido.recompensa, etapas):
                    continue
                self._ja_tentou.add((pedido.id, jog.id))
                self.guilda.registrar_aceite(pedido)
                self.telemetria.registrar(dia, jog.id, jog.consente, pedido, "aceitou", faixa=self._faixa_de(jog.id))
                for res in jog.tentar(etapas, self.rng):
                    if self.ferraria and pedido.coleta and res["tipo"] == "falhou":
                        self.personagens[jog.id].registrar("mortes")
                    self.telemetria.registrar(dia, jog.id, jog.consente, pedido, res["tipo"],
                                              etapa=res["etapa"], duracao=res["duracao"],
                                              dificuldade_percebida=res["percebida"],
                                              faixa=self._faixa_de(jog.id))
                    if res["tipo"] == "concluiu":
                        self.guilda.cumprir(pedido, dia)
                        if self.ferraria:
                            self.registro.creditar(jog.id, pedido.recompensa)
                            self.moedas_de_pedidos += pedido.recompensa
                            if pedido.coleta:
                                self._colher(dia, jog, pedido)
                        antes = self._influencias()
                        self.mundo.aplicar_rendimento(pedido.rendimento)
                        self.mundo.necessidade(pedido.necessidade_id).estado = "atendida"
                        muda = ""
                        if "efeitos" in pedido.rendimento:
                            muda = f" - {self._mudanca(antes, self._influencias())}"
                        self._log("cumprido", f"Pedido #{pedido.id} cumprido: o mundo muda "
                                              f"({pedido.rendimento}){muda}",
                                  relevante="efeitos" in pedido.rendimento)
                        break
                if pedido.estado != "aberto":
                    break

    # ------------------------------------------------------------------
    # Ferraria: oficinas, equipes e encomendas de equipamento
    # ------------------------------------------------------------------
    def _organizar_oficina(self, jog, dia: int) -> None:
        reg = self.registro
        if reg.oficina_de(jog.id) is not None:
            return
        if (reg.saldo(jog.id) >= self.c.oficina_custo_criacao and jog.habilidade > 0.5
                and self.rf.random() < 0.15):
            nome = f"Forja {jog.id[-3:]}"
            o = reg.criar(jog.id, nome, dia)
            reg.definir_taxa(jog.id, round(self.rf.uniform(0.08, 0.25), 2))
            self._log("oficina", f"{nome} abre as portas (taxa {o.taxa:.0%}).", relevante=True)
        elif reg.abertas_com_vaga() and self.rf.random() < 0.25:
            alvo = max(reg.abertas_com_vaga(), key=lambda o: (o.reputacao, -o.id))
            reg.entrar(jog.id, alvo.id, dia)
            self._log("oficina", f"Um ferreiro entra na {alvo.nome} ({len(alvo.membros)} membros).")

    def _capacidade_da_vila(self) -> str:
        """Maior raridade que alguma oficina já consegue forjar hoje (classe + material)."""
        if not self.ferraria:
            return "lendaria"
        melhor = "normal"
        for o in self.registro.oficinas.values():
            if o.comunal or not o.membros:
                continue
            teto = max((self.classes.teto_de_forja(self.personagens[m]) for m in o.membros), key=indice)
            nucleo = self.armazem.melhor_nucleo(teto, orcamento=o.cofre)
            r = raridade_possivel(self.registro.materiais(o)[-1], teto, nucleo[1] if nucleo else None)
            if indice(r) > indice(melhor):
                melhor = r
        return melhor

    def _teto_da_equipe(self, equipe: dict[str, Artesao]) -> str:
        """Quem decide a peça (martelo e têmpera) dá o teto de raridade da equipe."""
        papeis = escalar(equipe)
        lideres = {papeis["martelo"], papeis["tempera"]}
        tetos = [self.classes.teto_de_forja(self.personagens[m]) for m in lideres]
        return max(tetos, key=indice)

    def _escolher_encomenda(self, abertas: list[Pedido], equipe: dict[str, Artesao],
                            rar_possivel: str = "lendaria") -> Optional[Pedido]:
        """O time olha o quadro e decide se topa. Não sabe a nota que vai tirar, só tem noção."""
        habilidade = sum((a.precisao + a.conhecimento + a.leitura_de_cor) / 3 for a in equipe.values()) / len(equipe)
        melhor, melhor_valor = None, 0.0
        for p in abertas:
            if indice(p.exigencia.get("raridade_minima", "normal")) > indice(rar_possivel):
                continue  # a equipe não pode fazer essa raridade: nem tenta
            minimo = p.exigencia["qualidade_minima"] / 100.0
            p_topa = max(0.1, min(0.9, 0.55 + (habilidade - minimo) * 1.2))
            if self.rf.random() >= p_topa:
                continue
            valor = p.recompensa / (1.0 + RECEITAS[p.exigencia["receita"]]["massa_kg"])
            if valor > melhor_valor:
                melhor, melhor_valor = p, valor
        return melhor

    def _ferreiros_agem(self, dia: int) -> None:
        mult = self._multiplicador_de_atividade(dia)
        ativos = [j for j in self.jogadores if j.id in self.artesaos and j.ativo_hoje(self.rf, mult)]
        for jog in ativos:
            self._organizar_oficina(jog, dia)
        # unidades de trabalho: cada oficina trabalha em equipe; quem usa a comunal, sozinho
        unidades: list[tuple[int, list]] = []
        por_oficina: dict[int, list] = {}
        for jog in ativos:
            o = self.registro.oficina_de(jog.id)
            if o is None:
                unidades.append((0, [jog]))
            else:
                por_oficina.setdefault(o.id, []).append(jog)
        unidades += list(por_oficina.items())
        self.rf.shuffle(unidades)
        for oid, equipe_j in unidades:
            abertas = [p for p in self.guilda.abertos() if p.eh_encomenda]
            oficina = self.registro.oficinas[oid]
            for j in equipe_j:
                pseud = self.telemetria.pseudonimo(j.id)
                for p in abertas:
                    self.guilda.registrar_visualizacao(p, pseud)
            equipe = {j.id: self.artesaos[j.id] for j in equipe_j[: self.c.max_membros_oficina]}
            teto = self._teto_da_equipe(equipe)
            material = self.registro.materiais(oficina)[-1]
            base_sem_nucleo = raridade_possivel(material, teto)
            disponivel = None if oficina.comunal else self.armazem.melhor_nucleo(teto, orcamento=oficina.cofre)
            pedido = self._escolher_encomenda(
                abertas, equipe, raridade_possivel(material, teto, disponivel[1] if disponivel else None)) \
                if abertas else None
            if pedido is None:
                self._produzir_para_o_mercado(dia, oficina, equipe_j, equipe, teto, material, disponivel)
                continue
            receita = RECEITAS[pedido.exigencia["receita"]]
            need = ferro_necessario(receita)
            if oficina.estoque_ferro < need:
                self.registro.abastecer(oficina, self.mundo, need - oficina.estoque_ferro)
            if oficina.estoque_ferro < need:
                self.sem_ferro_dias += 1  # a vila não tem ferro: o trabalho não começa
                continue
            self.guilda.registrar_aceite(pedido)
            exigida = pedido.exigencia.get("raridade_minima", "normal")
            nucleo = None
            if indice(exigida) > indice(base_sem_nucleo):
                # a raridade pedida passa do que o metal sustenta: a oficina compra um núcleo da Guilda
                alvo = self.armazem.melhor_nucleo(teto, alvo=exigida, orcamento=oficina.cofre)
                if alvo is None:
                    continue
                oficina.cofre -= self.armazem.vender(alvo[0], alvo[1], oficina.cofre)
                nucleo = alvo[1]
                self.nucleos_usados.append(nucleo)
            item, _, creditos = forjar_em_equipe(receita, material, equipe, self.rf)
            equip = self._registrar_equip(classificar(item, material, teto, nucleo), creditos)
            self.registro.gastar_ferro(oficina, need)
            motivo = self.registro.avaliar_entrega(pedido, item, receita["id"], equip.raridade)
            self._telemetria_da_forja(dia, pedido, equipe_j, item, motivo is None)
            self._progresso_de_classes(dia, equipe, creditos, equip, motivo is None, oficina.nome)
            if motivo is not None:
                self._log("forja", f"{oficina.nome}: {receita['titulo']} recusada no pedido #{pedido.id} ({motivo}).")
                continue
            self.guilda.cumprir(pedido, dia)
            pag = self.registro.pagar(oficina, pedido, item, creditos)
            fator = max(0.6, min(1.3, item.score / 70.0))
            rend = dict(pedido.rendimento)
            rend["quantidade"] = round(rend["quantidade"] * fator, 1)
            antes = self.mundo.recursos["arsenal"]
            self.mundo.aplicar_rendimento(rend)
            self.mundo.necessidade(pedido.necessidade_id).estado = "atendida"
            self._log("cumprido", f"Pedido #{pedido.id} cumprido por {oficina.nome} com {receita['titulo']} "
                                  f"{item.tier} (nota {item.score:.0f}): arsenal {antes:.0f}->"
                                  f"{self.mundo.recursos['arsenal']:.0f}; pago {pag['total']} (taxa {pag['taxa']}).")

    def _ofertas_de_hibrido(self, dia: int) -> None:
        """Quem merece um híbrido recebe a oferta (com a prévia e o aviso de que não há volta).
        O jogador sintético pesa o que ganha e o que perde; quem não aceita hoje pode aceitar depois."""
        mult = self._multiplicador_de_atividade(dia)
        for j in self.jogadores:
            if not j.ativo_hoje(self.rf, mult):
                continue
            p = self.personagens[j.id]
            ofertas = self.classes.ofertas_de_hibrido(p)
            if not ofertas:
                continue
            d = max(ofertas, key=lambda x: indice(x.raridade))
            previa = previa_do_hibrido(self.classes, p, d.id)
            agora, depois = sum(previa["agora"].values()), sum(previa["depois"].values())
            ousadia = (zlib.crc32((j.id + "ousadia").encode()) % 1000) / 1000.0
            prob = (0.5 if depois >= agora else 0.1) * (0.4 + ousadia)
            if self.rf.random() >= prob:
                self.hibridos_recusados_hoje += 1
                continue
            self.classes.aceitar_hibrido(p, d.id, dia, confirmou_sem_volta=True)
            self.missoes.encerrar_dos_ramos_congelados(j.id)
            self.hibridos_aceitos += 1
            self._log("classe", f"Um aventureiro escolhe um caminho híbrido: {d.nome} ({d.raridade}). Sem volta.",
                      relevante=True)

    def _escrupulo(self, jogador: str) -> float:
        """Traço fixo do jogador sintético (0 = ganancioso, 1 = íntegro), sem mexer nos sorteios."""
        return (zlib.crc32(jogador.encode()) % 1000) / 1000.0

    def _executar_etapa(self, jogador, pers, etapa, inst) -> bool:
        if etapa.tipo == "combate":
            res = lutar([(pers, jogador.habilidade)], self.classes, etapa.perigo,
                        self.rf.randrange(1, 2 ** 31), self.rf, self.c, etapa.patamar)
            return res.venceu             # derrota em missão secreta não conta como morte
        if etapa.tipo == "oficio":
            art = self.artesaos.get(jogador.id)
            if art is None:
                return False
            item, _ = forjar(RECEITAS[etapa.receita], "aco", art, self.rf)
            return (not item.trincou) and item.score >= etapa.qualidade_minima
        return True

    def _missoes_secretas(self, dia: int) -> None:
        mult = self._multiplicador_de_atividade(dia)
        por_id = {j.id: j for j in self.jogadores}
        recusa = self.desavencas.parte_recusa
        for j in self.jogadores:
            if not j.ativo_hoje(self.rf, mult):
                continue
            pers = self.personagens[j.id]
            for inst in self.missoes.convites(pers, dia, recusa):
                if self.rf.random() < 0.35 + 0.5 * j.paciencia:
                    self.missoes.aceitar(inst, dia)
            for inst in self.missoes.do_jogador(j.id):
                if inst.estado != "ativa":
                    continue
                r = self.missoes.passo(inst, lambda e, i, j=j, pers=pers: self._executar_etapa(j, pers, e, i), dia)
                if r in ("avancou", "decidir"):   # cada etapa vencida rende xp ao nó ativo
                    self.niveis_subidos += len(ganhar_xp(self.classes, pers, "combate" if pers.classes.get("combate") else "profissao", 8.0))
                if r == "decidir":
                    self._decidir_missao(j, pers, inst, dia)
            self._reparar(j, pers, dia)
        for inst in self.missoes.dormentes_ha(dia):          # o mundo oferece outro caminho
            d = self.missoes.def_(inst)
            desvio = self.desavencas.planejador.desvio_de_missao(inst.solicitante, d.raridade)
            novo = self.missoes.criar_desvio(inst, desvio, dia)
            self._log("missao", "Um novo contato oferece um trabalho a um aventureiro.", relevante=False)
        for d in self.desavencas.esfriar(dia):
            self._log("desavenca", "Uma antiga desavença esfria com o tempo.", relevante=False)

    def _decidir_missao(self, j, pers, inst, dia: int) -> None:
        esc = self._escrupulo(j.id)
        escolha = "desistir" if esc > 0.97 else ("roubar" if esc < 0.3 else "entregar")
        desfecho = self.missoes.decidir(inst, escolha, pers, dia)
        if desfecho is None:
            return
        d = self.missoes.def_(inst)
        self.registro.creditar(j.id, desfecho.moedas)
        self.moedas_de_missoes += desfecho.moedas
        if desfecho.desavenca_gravidade:
            caso = self.desavencas.abrir(j.id, inst.solicitante, "obra_tomada", desfecho.desavenca_gravidade, dia)
            self.mundo.aplicar_tensao(self.desavencas.efeito_coletivo(caso.caso))
        self._avaliar_classes(pers, dia)
        self._log("classe", f"Um aventureiro alcança uma classe de raridade {d.raridade} por um caminho secreto.",
                  relevante=indice(d.raridade) >= 2)
        if desfecho.antecipacao:
            self._log("alerta", "ALERTA AOS DESIGNERS: uma classe secreta foi alcançada antes do previsto.",
                      relevante=True)

    def _reparar(self, j, pers, dia: int) -> None:
        for d in self.desavencas.do_jogador(j.id):
            saldo = self.registro.saldo(j.id)
            if d.caminho is None:
                if self.rf.random() < 0.3 + 0.4 * self._escrupulo(j.id):   # quem quer reparar, repara
                    self.desavencas.propor(d, saldo, dia)
                elif self.rf.random() < 0.15:
                    multa = self.desavencas.retaliacao(d, saldo, self.rf)   # social: não é morte
                    self.registro.carteiras[j.id] -= multa
                    self.moedas_de_multas += multa
                continue
            if dia > d.prazo_ate:
                self.desavencas.falhou(d, "prazo_vencido", saldo, dia)
                continue
            etapa = d.caminho.etapas[d.etapa]
            if etapa["tipo"] == "pagar":
                if d.caminho.custo_moedas > saldo:
                    self.desavencas.falhou(d, "sem_moedas", saldo, dia)
                    continue
                self.registro.carteiras[j.id] -= d.caminho.custo_moedas      # sumidouro
                ok = True
            else:
                res = lutar([(pers, j.habilidade)], self.classes, etapa["perigo"], self.rf.randrange(1, 2 ** 31), self.rf, self.c)
                ok = res.venceu
            if ok:
                d.etapa += 1
                if d.etapa >= len(d.caminho.etapas):
                    self.desavencas.resolver(d, dia)
                    pers.registrar("desavencas_reparadas")

    def _registrar_equip(self, equip, creditos: dict[str, float]):
        equip = dataclasses.replace(equip, id=arquivo.quantos(self, "equipamentos") + 1, autores=tuple(creditos))
        self.equipamentos.append(equip)
        return equip

    def _produzir_para_o_mercado(self, dia: int, oficina, equipe_j: list, equipe: dict[str, Artesao],
                                 teto: str, material: str, disponivel) -> None:
        """Sem encomenda para atender, a oficina forja para vender: espadas e facas."""
        if len(self.mercado.abertas_da_oficina(oficina.id)) >= self.c.mercado_max_ofertas_por_oficina:
            return
        dono = next((j.id for j in equipe_j if j.id in self.leiloeiros), None)
        if dono is not None and leilao._abertos_de(self._estado_do_leilao(), leilao.SIMULADO + dono) >= leilao.ABERTOS_POR_PESSOA:
            return                                              # a vitrine dele está cheia: não gasta ferro numa peça que não teria onde pôr
        if self.rf.random() >= 0.25:
            return
        receita = RECEITAS["espada_curta" if self.rf.random() < 0.6 else "faca"]
        need = ferro_necessario(receita)
        if oficina.estoque_ferro < need:
            self.registro.abastecer(oficina, self.mundo, need - oficina.estoque_ferro)
        if oficina.estoque_ferro < need:
            self.sem_ferro_dias += 1
            return
        nucleo = None
        if (disponivel is not None and not oficina.comunal and self.rf.random() < 0.25
                and oficina.cofre >= 3 * self.armazem.preco_de_venda(disponivel[1])):
            oficina.cofre -= self.armazem.vender(disponivel[0], disponivel[1], oficina.cofre)
            nucleo = disponivel[1]
            self.nucleos_usados.append(nucleo)
        item, _, creditos = forjar_em_equipe(receita, material, equipe, self.rf)
        equip = self._registrar_equip(classificar(item, material, teto, nucleo), creditos)
        self.registro.gastar_ferro(oficina, need)
        self._progresso_de_classes(dia, equipe, creditos, equip, False, oficina.nome)
        if item.trincou:
            return
        if dono is not None:
            self._por_no_leilao(dia, oficina, equip, creditos, dono, teto)
            return
        preco = int(round(equip.valor * self.rf.uniform(0.8, 1.3)))
        lo, hi = self.mercado.faixa_de_preco(equip)
        self.mercado.anunciar(oficina.id, equip, creditos, max(lo, min(hi, preco)), dia)

    # --- a casa de leilões, para os simulados que a usam (leiloeiros) --------------------------------
    def _estado_do_leilao(self) -> dict:
        if "lotes" not in self.mundo.leilao:
            self.mundo.leilao.update(leilao.novo())
        return self.mundo.leilao

    def _por_no_leilao(self, dia: int, oficina, equip, creditos: dict[str, float], dono: str, teto: str) -> None:
        """A oficina põe a peça na casa de leilões, com as regras de todos: lance mínimo é o valor, o preço fixo é o teto."""
        obra = obras.completar({"id": equip.id, "receita": equip.receita, "titulo": RECEITAS[equip.receita]["titulo"], "nota": float(equip.item.score),
                                "trincou": False, "autor": dono, "nascenca": equip.id, "entregue": False, "qualidade": equip.qualidade,
                                "material": equip.material, "raridade": equip.raridade}, teto)
        try:
            l = leilao.anunciar(self._estado_do_leilao(), leilao.SIMULADO + dono, obra, dia, 14, True)
        except leilao.ErroDoLeilao:
            return
        l["sim"] = {"oficina": oficina.id, "creditos": dict(creditos), "autores": list(creditos)}

    def pagar_lote_simulado(self, r: dict) -> None:
        """Um lote de simulado fechou (vendido, ou vencido sem lance): a oficina recebe o líquido, ou a Guilda paga a sucata."""
        sim = r.get("sim") or {}
        oficina = self.registro.oficinas.get(sim.get("oficina")) or self.registro.oficinas[0]
        creditos = {k: float(v) for k, v in (sim.get("creditos") or {}).items() if k in self.personagens}
        if not creditos:
            creditos = {m: 1.0 / len(oficina.membros) for m in oficina.membros} if oficina.membros else {}
        if r.get("sem_venda"):
            sucata = int(leilao.valor_de_referencia(r["obra"]) * self.c.mercado_sucata)
            self.mercado.sucata_paga += sucata
            self.registro.pagar_venda(oficina, sucata, creditos)
            return
        self.registro.pagar_venda(oficina, r["liquido"], creditos)
        self.vendas_no_leilao += 1
        self.imposto_do_leilao_simulado += r["imposto"]

    def _entregar_do_leilao(self, pid: str, moedas: int, obra: Optional[dict] = None) -> None:
        if pid in self.registro.carteiras:                               # simulado
            self.registro.carteiras[pid] += moedas
        else:
            leilao.guardar(self._estado_do_leilao(), pid, moedas, obra)      # gente de verdade: o servidor entrega na próxima vez que a pessoa aparecer

    def _vencer_lotes_simulados(self, dia: int) -> None:
        estado = self._estado_do_leilao()
        for l in [l for l in estado["lotes"] if str(l["vendedor"]).startswith(leilao.SIMULADO) and l["fim"] is not None and dia >= l["fim"] and l["lance_de"] is None]:
            estado["lotes"].remove(l)
            self.pagar_lote_simulado({"sem_venda": True, "obra": l["obra"], "sim": l.get("sim")})

    def _comprar_no_leilao(self, j, p, dia: int) -> None:
        """O leiloeiro olha os lotes: compra pelo preço fixo o de melhor ganho de poder por moeda, como no mercado antigo."""
        estado = self._estado_do_leilao()
        classe, nivel, fator = perfil_de_combate(self.classes, p)
        atual = poder_base(classe, p.arma, nivel, fator)
        teto_gasto = 0.7 * self.registro.saldo(j.id)
        melhor, melhor_nota = None, 0.0
        for l in estado["lotes"]:
            preco = l["compre_ja"]
            if preco is None or preco > teto_gasto or l["vendedor"] == leilao.SIMULADO + j.id or l["obra"].get("autor") == j.id or j.id in (l.get("sim") or {}).get("autores", ()) or l["obra"].get("trincou"):
                continue
            ganho = poder_base(classe, Arma(l["obra"]["raridade"], l["obra"]["nota"]), nivel, fator) - atual
            if ganho < 0.3:
                continue
            if ganho / preco > melhor_nota:
                melhor, melhor_nota = l, ganho / preco
        if melhor is None:
            return
        try:
            m = leilao.comprar_ja(estado, melhor["id"], j.id, self.registro.saldo(j.id), dia)
        except leilao.ErroDoLeilao:
            return
        self.registro.carteiras[j.id] -= m["tirar"]
        if m["devolver"]:
            self._entregar_do_leilao(m["devolver"][0], m["devolver"][1])
        v = m["venda"]
        if str(v["vendedor"]).startswith(leilao.SIMULADO):
            self.pagar_lote_simulado(v)
        elif v["vendedor"] != leilao.GUILDA:
            self._entregar_do_leilao(v["vendedor"], v["liquido"], {"_vendida": v["lote"]})
        p.arma = Arma(v["obra"]["raridade"], v["obra"]["nota"], False)
        self.compras += 1
        self.compras_no_leilao += 1
        for nova in self._avaliar_classes(p, dia):
            self._log("classe", f"Um aventureiro alcança uma nova classe: {nova.nome} ({nova.raridade}).", relevante=indice(nova.raridade) >= 2)

    def _compras(self, dia: int) -> None:
        """Quem precisa de arma melhor olha a vitrine: compra o melhor ganho de poder por moeda."""
        if self.leiloeiros:
            self._vencer_lotes_simulados(dia)
        for venc, sucata in self.mercado.expirar(dia):
            self.registro.pagar_venda(self.registro.oficinas.get(venc.oficina_id) or self.registro.oficinas[0],
                                      sucata, venc.creditos)
        mult = self._multiplicador_de_atividade(dia)
        for j in self.jogadores:
            if not j.ativo_hoje(self.rf, mult) or self.rf.random() >= 0.3:
                continue
            p = self.personagens[j.id]
            if j.id in self.leiloeiros:
                self._comprar_no_leilao(j, p, dia)
                continue
            classe, nivel, fator = perfil_de_combate(self.classes, p)
            atual = poder_base(classe, p.arma, nivel, fator)
            teto_gasto = 0.7 * self.registro.saldo(j.id)
            melhor, melhor_nota = None, 0.0
            for o in self.mercado.abertas():
                if j.id in o.equip.autores or o.preco > teto_gasto:
                    continue
                ganho = poder_base(classe, Arma(o.equip.raridade, o.equip.item.score), nivel, fator) - atual
                if ganho < 0.3:
                    continue
                nota = ganho / o.preco
                if nota > melhor_nota:
                    melhor, melhor_nota = o, nota
            if melhor is None:
                continue
            try:
                rec = self.mercado.comprar(melhor.id, j.id, self.registro.saldo(j.id))
            except ErroDeMercado:
                continue
            self.registro.carteiras[j.id] -= rec["total"]
            of = self.registro.oficinas.get(melhor.oficina_id) or self.registro.oficinas[0]
            self.registro.pagar_venda(of, rec["liquido"], melhor.creditos)
            p.arma = Arma(melhor.equip.raridade, melhor.equip.item.score, False)
            self.compras += 1
            for nova in self._avaliar_classes(p, dia):
                self._log("classe", f"Um aventureiro alcança uma nova classe: {nova.nome} ({nova.raridade}).",
                          relevante=indice(nova.raridade) >= 2)

    def _progresso_de_classes(self, dia: int, equipe: dict[str, Artesao], creditos: dict[str, float],
                              equip, entregou: bool, nome_oficina: str) -> None:
        """Alimenta os contadores secretos e vê se alguma classe nova veio. Sem aviso prévio."""
        item = equip.item
        tempera = escalar(equipe)["tempera"]
        for jid in creditos:
            p = self.personagens[jid]
            p.registrar("pecas_forjadas")
            if not item.trincou:
                p.calor = min(self.c.calor_max, p.calor + 6.0 + 0.1 * item.score)  # a forja esquenta
                if equip.receita in ("faca", "espada_curta") and creditos[jid] >= 0.5 and self.rf.random() < 0.10:
                    nova = Arma(equip.raridade, item.score, True)
                    a = p.arma
                    if a is None or (indice(nova.raridade), nova.qualidade) > (indice(a.raridade), a.qualidade):
                        p.arma = nova  # o ferreiro fica com uma de suas melhores lâminas
            if item.trincou:
                if jid == tempera:
                    p.registrar("pecas_trincadas")
                continue
            for nome, minimo in (("q_boa", 55), ("q_rara", 72), ("q_mestre", 85)):
                if item.score >= minimo:
                    p.registrar(f"forjou_{nome}")
            for r in RARIDADES[1:]:
                if indice(equip.raridade) >= indice(r):
                    p.registrar(f"forjou_r_{r}")
            if entregou:
                p.registrar("entregas_guilda")
            self.niveis_subidos += len(ganhar_xp(  # xp de ofício, pelo trabalho de cada um
                self.classes, p, "profissao", (2.0 + item.score / 25.0) * min(1.0, creditos[jid] * 2)))
        for jid in equipe:
            for nova in self._avaliar_classes(self.personagens[jid], dia):
                self._log("classe", f"Um ferreiro da {nome_oficina} alcança uma nova classe: {nova.nome} ({nova.raridade}).",
                          relevante=indice(nova.raridade) >= 2)

    def _colher(self, dia: int, jog, pedido: Pedido) -> None:
        """Volta da caçada: os drops (raridade só pela sorte) são vendidos à Guilda."""
        z = pedido.coleta
        pers = self.personagens[jog.id]
        drops: list[tuple[str, str]] = []
        for _ in range(z["abates"]):
            m = self.rf.choice(monstros_da_zona(z["zona"]))
            drops += rolar_drops(m, pers.sorte, self.rf, self.c)
            pers.registrar("monstros_abatidos")
        if z.get("chefe"):
            chefe = monstros_da_zona(z["zona"], chefe=True)[0]
            drops += rolar_drops(chefe, pers.sorte, self.rf, self.c)
            pers.registrar("chefes_abatidos")
            pers.registrar("monstros_abatidos")
        if z["zona"] == "dungeon":
            pers.registrar("dungeons_completas")
        pago = self.armazem.comprar(drops)
        self.moedas_de_coleta += pago
        self.registro.creditar(jog.id, pago)
        melhor = max((r for _, r in drops), key=indice, default=None)
        if melhor is not None and indice(melhor) >= 2:
            self._log("drop", f"Um aventureiro volta à Guilda com um material de raridade {melhor}.", relevante=True)
        for nova in self._avaliar_classes(pers, dia):
            self._log("classe", f"Um aventureiro alcança uma nova classe: {nova.nome} ({nova.raridade}).",
                      relevante=indice(nova.raridade) >= 2)

    @staticmethod
    def _etapas_da_faixa(etapas: dict, faixa: int) -> dict:
        """Dificuldade efetiva da etapa para a faixa de poder do jogador (ajuste do catálogo, só facilita)."""
        saida = {}
        for nome, e in etapas.items():
            f = e.get("ajuste_por_faixa", {}).get(str(faixa), 1.0)
            saida[nome] = e if f == 1.0 else {**e, "dificuldade": e["dificuldade"] * f}
        return saida

    def _faixa_de(self, jogador: str) -> int:
        """Faixa grossa de poder (0-4) pelos mesmos degraus das zonas. É só isso que a telemetria vê."""
        if not hasattr(self, "personagens") or jogador not in self.personagens:
            return 0
        p = self._poder_de(jogador)
        return sum(1 for z in ("dungeon", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja") if p >= PODER_MINIMO_DA_ZONA[z])

    def _poder_de(self, jogador: str) -> float:
        p = self.personagens[jogador]
        r, n, f = perfil_de_combate(self.classes, p)
        return poder_base(r, p.arma, n, f)

    def _zona_para(self, poder: float, em_grupo: bool) -> str:
        """O jogador sintético vai à zona mais difícil que o seu poder aguenta (grupo: masmorra),
        e às vezes volta a uma mais fácil."""
        candidatas = [z for z in (("dungeon", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja") if em_grupo else
                                  ("campo_aberto", "ruinas_antigas", "abismo_da_forja", "coracao_da_forja"))
                      if poder >= PODER_MINIMO_DA_ZONA[z]]
        if not candidatas:
            return "dungeon" if em_grupo else "campo_aberto"
        if len(candidatas) > 1 and self.rf.random() < 0.25:
            return self.rf.choice(candidatas[:-1])
        return candidatas[-1]

    def fracao_lendaria(self) -> float:
        """Fração de personagens com alguma classe lendária (só agregado; nunca quem)."""
        n = len(self.personagens)
        com = sum(1 for p in self.personagens.values()
                  if any(self.classes.raridade_da_classe(p, s) == "lendaria" for s in ("combate", "profissao", "legado")))
        return com / n if n else 0.0

    def _alerta_de_lendarios(self, dia: int) -> None:
        """Avisa o Admin (sem nomes) quando os lendários passam do limite; não muda nenhuma regra sozinho."""
        f = self.fracao_lendaria()
        if f >= self.c.alerta_lendarios_fracao and not getattr(self, "_alerta_lend_ativo", False):
            self._alerta_lend_ativo = True
            self.alertas_ao_admin.append({"dia": dia, "tipo": "lendarios_demais", "fracao": round(f, 3)})
            self._log("alerta", f"ALERTA AO ADMIN: {f:.0%} dos aventureiros têm classe lendária; o conteúdo de topo "
                      "pode estar se esgotando.", relevante=True)
        elif f < self.c.alerta_lendarios_histerese:
            self._alerta_lend_ativo = False

    def _avaliar_classes(self, p, dia: int) -> list:
        """Avalia as classes e cobra a taxa de treino das novas: no máximo metade do saldo, então nunca
        impede a classe nem deixa o jogador sem moedas."""
        novas = self.classes.avaliar(p, dia)
        taxas = dict(self.c.taxa_de_treino)
        for d in novas:
            taxa = min(taxas[d.raridade], int(self.registro.saldo(p.id) * self.c.treino_fracao_max_do_saldo))
            if taxa > 0:
                self.registro.carteiras[p.id] -= taxa
                self.moedas_de_treino += taxa
        return novas

    def _imoveis_do_dia(self) -> None:
        """Manutenção diária de quem tem imóvel; quem junta moedas de sobra compra ou melhora o seu."""
        for j in self.jogadores:
            custo = self.imoveis.manutencao_do_dia(j.id, self.registro.saldo(j.id))
            if custo:
                self.registro.carteiras[j.id] -= custo
            if self.imoveis.nivel.get(j.id, 0) >= len(self.c.imoveis):   # solar: cada título exposto custa um pouco
                trofeus = len(self.feitos.salao_de_trofeus(j.id))
                custo = int(trofeus * self.c.imovel_custo_por_trofeu)
                if custo and self.registro.saldo(j.id) >= custo:
                    self.registro.carteiras[j.id] -= custo
                    self.imoveis.moedas_de_manutencao += custo
                hospedes = len(self.imoveis.hospedes.get(j.id, []))
                custo = int(hospedes * self.c.imovel_custo_por_convidado)
                if custo and self.registro.saldo(j.id) >= custo:
                    self.registro.carteiras[j.id] -= custo
                    self.imoveis.moedas_de_manutencao += custo
                if self.imoveis.eh_solar(j.id):
                    self._mecenato(j)
            prox = self.imoveis.proximo(j.id)
            folga = self.c.imovel_folga_solar if prox and prox[0] == "solar" else self.c.imovel_folga
            if (prox and self.registro.saldo(j.id) >= prox[1] * folga
                    and self.rf.random() < self.c.imovel_chance_diaria):
                self.registro.carteiras[j.id] -= self.imoveis.comprar(j.id, self.registro.saldo(j.id))

    def _mecenato(self, j) -> None:
        """O dono de um solar financia, com as próprias moedas, a recompensa pela cabeça do chefe de uma masmorra."""
        if self.rf.random() >= self.c.mecenato_chance_diaria or self.registro.saldo(j.id) < self.c.mecenato_valor * 3:
            return
        livres = [z for z in ZONAS_DE_MASMORRA if z not in self.mecenato]
        if not livres:
            return
        zona = self.rf.choice(livres)
        taxa = int(self.c.mecenato_valor * self.c.mecenato_taxa)
        self.registro.carteiras[j.id] -= self.c.mecenato_valor
        self.moedas_de_mecenato_taxa += taxa
        self.mecenato[zona] = {"patrono": j.id, "valor": self.c.mecenato_valor - taxa,
                               "expira_em": self.dia + self.c.mecenato_validade_dias}

    def _pagar_mecenato(self, zona: str, participantes: list) -> None:
        r = self.mecenato.pop(zona, None)
        if r and participantes:
            parte = r["valor"] // len(participantes)
            for jid in participantes:
                self.registro.creditar(jid, parte)
                self.recompensas_de_mecenato += parte

    def _expirar_mecenato(self, dia: int) -> None:
        for zona, r in list(self.mecenato.items()):
            if dia >= r["expira_em"]:
                self.registro.creditar(r["patrono"], r["valor"])   # sem conquista, o saldo volta ao patrono
                del self.mecenato[zona]

    def _manutencao_das_oficinas(self) -> None:
        """Forja parada gasta: carvão, aluguel do espaço, ferramentas. Uma fração pequena do cofre sai do mundo todo dia,
        então o cofre não vira reserva infinita (sumidouro de moedas)."""
        for o in self.registro.oficinas.values():
            custo = int(o.cofre * self.c.oficina_manutencao_diaria)
            if custo > 0:
                o.cofre -= custo
                self.moedas_de_manutencao += custo

    def _guardar_na_mochila(self, jid: str, drop: tuple) -> None:
        """Saque que a Guilda não pôde comprar hoje fica com o jogador; se a mochila enche, descarta o de menor valor."""
        self.vendas_nao_feitas += 1
        mochila = self.saque_pendente.setdefault(jid, [])
        mochila.append(drop)
        if len(mochila) > self.c.mochila_de_saque_max + self.imoveis.deposito_extra(jid):
            mochila.remove(min(mochila, key=lambda x: indice(x[1])))
            self.vendas_perdidas += 1

    def _vender_mochilas(self, orcamento: int) -> int:
        """Com o orçamento que sobrou no dia, a Guilda compra o saque guardado: o de maior valor primeiro, e quem
        espera há mais tempo (ordem de chegada) antes, sem favorecer ninguém."""
        for jid in list(self.saque_pendente):
            mochila = self.saque_pendente[jid]
            for d in sorted(mochila, key=lambda x: -indice(x[1])):
                preco = self.armazem.preco_de_compra(d[1])
                if preco <= orcamento:
                    orcamento -= self.armazem.comprar([d])
                    self.registro.creditar(jid, preco)
                    mochila.remove(d)
            if not mochila:
                del self.saque_pendente[jid]
        return orcamento

    def _grau_da_oficina(self, oficina, presentes: set, cliente: str) -> int:
        """Raridade (0..4) do melhor ofício entre os membros presentes que podem atender o cliente."""
        graus = [indice(perfil_de_oficio(self.classes, self.personagens[m])[0]) for m in oficina.membros
                 if m in presentes and m != cliente and m in self.personagens]
        return max(graus, default=0)

    def _reparar_armas(self, ativos: list) -> None:
        """Quem tem moedas conserta a arma gasta antes de sair. O serviço vai para uma oficina de jogadores com
        alguém presente (que não seja o próprio cliente): a taxa fica no cofre dela e o resto é dividido entre
        quem trabalhou. Sem oficina disponível, o ferreiro do mundo cobra mais caro e o dinheiro sai do mundo."""
        presentes = {j.id for j in ativos}
        usados: dict[int, int] = {}
        for j in ativos:
            p = self.personagens[j.id]
            if p.arma is None or p.arma.durabilidade >= self.c.reparo_a_partir_de:
                continue
            custo = custo_do_reparo(p.arma, self.c)
            candidatas = [o for o in self.registro.oficinas.values()
                          if not o.comunal and o.aberta and usados.get(o.id, 0) < self.c.reparo_capacidade_por_oficina_dia
                          and any(m in presentes and m != j.id for m in o.membros)]
            oficina = max(candidatas, key=lambda o: (self._grau_da_oficina(o, presentes, j.id), o.reputacao,
                                                     -usados.get(o.id, 0), -o.id)) if candidatas else None
            grau = self._grau_da_oficina(oficina, presentes, j.id) if oficina else -1
            if oficina:   # o melhor ofício presente melhora o preço e o resultado, nunca bloqueia
                preco = int(math.ceil(custo * (1.0 + self.c.reparo_premio_por_nivel_de_oficio * grau)))
                restaura = dict(self.c.reparo_restaura_por_oficio)[RARIDADES[grau]]
            else:
                preco = int(math.ceil(custo * dict(self.c.reparo_npc_fator_por_raridade)[p.arma.raridade]))
                restaura = self.c.reparo_restaura_npc
            if self.registro.saldo(j.id) < preco:
                continue
            self.registro.carteiras[j.id] -= preco
            if oficina:
                trabalhadores = {m: 1.0 for m in oficina.membros if m in presentes and m != j.id}
                self.registro.pagar_venda(oficina, preco, trabalhadores)
                usados[oficina.id] = usados.get(oficina.id, 0) + 1
                self.reparos_em_oficinas += 1
                self.moedas_de_reparo_em_oficinas += preco
            else:
                self.moedas_de_reparo += preco    # sumidouro: o ferreiro do mundo
                self.reparos_no_mundo += 1
            p.arma = replace(p.arma, durabilidade=max(p.arma.durabilidade, restaura))

    def _cacada_livre(self, dia: int) -> None:
        """Quem sai para caçar por conta própria: campo aberto sozinho, dungeon em grupo."""
        self.aberto.avancar()
        for p in self.personagens.values():
            p.calor *= (1.0 - self.c.calor_perda_diaria)
        mult = self._multiplicador_de_atividade(dia)
        ativos = [j for j in self.jogadores if j.ativo_hoje(self.rf, mult)]
        self._reparar_armas(ativos)
        saindo = [j for j in ativos if self.rf.random() < (0.3 if j.id in self.artesaos else 0.5)]
        self.rf.shuffle(saindo)
        grupos: list[tuple[str, list]] = []
        n_emergenciais = 0
        for zona in self.estouro.convocadas():   # chamado da Guilda: só poder alto, em grupo
            req = PODER_MINIMO_DA_ZONA[zona] + 0.5
            fortes = [j for j in ativos if j.habilidade >= 0.4 and self._poder_de(j.id) >= req
                      and self.rf.random() < 0.8]   # convite igual para todos: o título é só cosmético e reconhecimento de NPC
            self.rf.shuffle(fortes)
            while len(fortes) >= 2:
                time = [fortes.pop() for _ in range(min(3, len(fortes)))]
                grupos.append((zona, time))
                n_emergenciais += 1
        ordens_da_mare: set[int] = set()
        for zona in self.mare.em_andamento():   # a Guilda chama veteranos para ajudar os novatos da zona
            faixa_z = FAIXA_DA_ZONA_COMUM[zona]
            livres = [j for j in ativos if not any(j in g for _, g in grupos)]
            novatos = [j for j in livres if self._faixa_de(j.id) == faixa_z and self.rf.random() < self.c.mare_adesao_novatos]
            veteranos = [j for j in livres if self._faixa_de(j.id) > faixa_z and self.rf.random() < self.c.mare_adesao_veteranos]
            self.rf.shuffle(novatos)
            self.rf.shuffle(veteranos)
            while novatos and veteranos:
                time = [veteranos.pop()] + [novatos.pop() for _ in range(min(2, len(novatos)))]
                ordens_da_mare.add(len(grupos))
                grupos.append((zona, time))
            while len(novatos) >= 2:
                time = [novatos.pop() for _ in range(min(3, len(novatos)))]
                grupos.append((zona, time))
        ocupados = {j.id for _, g in grupos for j in g}
        saindo = [j for j in saindo if j.id not in ocupados]
        aptos = sorted((j for j in saindo if j.habilidade >= 0.4), key=lambda j: self._poder_de(j.id))
        while len(aptos) >= 3 and self.rf.random() < 0.5:   # grupos de poder parecido: os três mais fortes que sobram
            trio = [aptos.pop(), aptos.pop(), aptos.pop()]
            grupos.append((self._zona_para(min(self._poder_de(j.id) for j in trio), True), trio))
        em_grupo = {j.id for _, g in grupos for j in g}
        grupos += [(self._zona_para(self._poder_de(j.id), False), [j]) for j in saindo if j.id not in em_grupo]
        orcamento = self.c.orcamento_diario_guilda_cacada
        chamado = self.c.estouro_orcamento_diario
        bonus_mare = self.c.mare_orcamento_diario
        for ordem, (zona, membros) in enumerate(grupos):
            grupo = [(self.personagens[j.id], max(0.0, min(1.0, j.habilidade + self.rf.uniform(-0.1, 0.1))))
                     for j in membros]
            exp = expedicao(zona, grupo, self.classes, self.aberto, self.rf, self.c,
                             gestos=self.combate_por_gestos)
            self.expedicoes.append(exp)
            self.mutacao.registrar(exp)
            self.mare.registrar(zona, exp.morreu)
            for dono in membros:   # sede do grupo: o dono de um solar hospeda quem caça com ele
                if self.imoveis.eh_solar(dono.id):
                    for outro in membros:
                        self.imoveis.hospedar(dono.id, outro.id)
            self.reanimacoes += exp.reanimados
            self.adaptacao.registrar(zona, [self._faixa_de(j.id) for j in membros])
            if exp.morreu:   # a derrota custa durabilidade da arma de quem estava na saída
                for p, _ in grupo:
                    p.arma = desgastar(p.arma, self.c)
                    self.desgastes += 1
            if exp.chefe_abatido and zona in self.mecenato:
                self._pagar_mecenato(zona, [j.id for j in membros if exp.xp.get(j.id, 0) > 0])
            if exp.chefe_abatido and exp.chefe_mutante:
                lutaram = [(j.id, j.consente) for j in membros if exp.xp.get(j.id, 0) > 0]
                feito = self.feitos.registrar(dia, zona, exp.chefe_mutante, lutaram)
                if feito:
                    self._log("feito", self.feitos.texto(feito), relevante=True)
            if ordem in ordens_da_mare:   # veterano que lutou ao lado de um novato que também lutou
                faixa_z = FAIXA_DA_ZONA_COMUM[zona]
                lutou = [p for p, _ in grupo if exp.xp.get(p.id)]
                if any(self._faixa_de(p.id) <= faixa_z for p in lutou):
                    for p in lutou:
                        if self._faixa_de(p.id) > faixa_z:
                            bonus = min(bonus_mare, len(exp.abates) * self.c.mare_bonus_por_abate)
                            if bonus:
                                bonus_mare -= bonus
                                self.pago_na_mare += bonus
                                self.registro.creditar(p.id, bonus)
            if ordem < n_emergenciais:   # pago pela Guilda, só a quem lutou, dentro do teto diário
                for p, _ in grupo:
                    bonus = min(chamado, len(exp.abates) * self.c.estouro_bonus_por_abate) if exp.xp.get(p.id) else 0
                    if bonus:
                        chamado -= bonus
                        self.pago_no_chamado += bonus
                        self.registro.creditar(p.id, bonus)
            for p, _ in grupo:    # xp de combate: já vem escalado pelo monstro e pela participação
                self.niveis_subidos += len(ganhar_xp(self.classes, p, "combate", exp.xp.get(p.id, 0.0)))
            for jid, drops in exp.drops.items():
                for d in sorted(drops, key=lambda x: -indice(x[1])):
                    preco = self.armazem.preco_de_compra(d[1])
                    if preco <= orcamento:  # a Guilda tem orçamento diário; o resto não vende
                        orcamento -= self.armazem.comprar([d])
                        self.registro.creditar(jid, preco)
                    else:
                        self._guardar_na_mochila(jid, d)
            for p, _ in grupo:
                for nova in self._avaliar_classes(p, dia):
                    self._log("classe", f"Um aventureiro alcança uma nova classe: {nova.nome} ({nova.raridade}).",
                              relevante=indice(nova.raridade) >= 2)
        orcamento = self._vender_mochilas(orcamento)   # o que sobrou do orçamento compra o saque guardado
        self.gasto_cacada_por_dia[dia] = self.c.orcamento_diario_guilda_cacada - orcamento
        for ev in self.adaptacao.fechar_dia(dia, self.aberto):
            self._log("adaptacao", ev.texto)
        for ev in self.mutacao.fechar_dia(dia, self.aberto, self.rf):
            self._log("mutacao", ev.texto, relevante=True)
        for ev in self.mare.fechar_dia(dia):
            self._log("mare", ev.texto, relevante=ev.tipo == "mare")
        self.aberto.mare = set(self.mare.em_andamento())
        for ev in self.estouro.fechar_dia(dia, self.aberto):
            self._log("estouro", ev.texto, relevante=ev.tipo in ("estouro", "dissipado", "contido"))
        for texto in self.rumores.do_dia(dia, self.estouro, self.aberto, self.rf):
            self._log("rumor", texto)
        if self.estouro.em_estouro():   # o estouro pesa sobre o mundo todo
            self.mundo.aplicar_tensao(self.c.estouro_tensao_diaria * len(self.estouro.em_estouro()))

    def distribuicao_de_classes(self, slot: str = "profissao") -> dict[str, int]:
        """Contagem agregada por raridade (visão do Admin; nunca por jogador)."""
        cont = {r: 0 for r in RARIDADES}
        for p in self.personagens.values():
            r = self.classes.raridade_da_classe(p, slot)
            if r:
                cont[r] += 1
        return cont

    def _telemetria_da_forja(self, dia: int, pedido: Pedido, equipe_j: list, item, ok: bool) -> None:
        """Cada etapa da forja é um passo do funil; a falha aponta a etapa crítica."""
        critica = None if ok else (item.etapa_critica() or "acabar")
        for j in equipe_j:
            self.telemetria.registrar(dia, j.id, j.consente, pedido, "aceitou", faixa=self._faixa_de(j.id))
            for etapa in ETAPAS:
                if etapa == critica:
                    self.telemetria.registrar(dia, j.id, j.consente, pedido, "falhou", etapa=etapa,
                                              duracao=item.tempo_total / len(ETAPAS), faixa=self._faixa_de(j.id))
                    break
                self.telemetria.registrar(dia, j.id, j.consente, pedido, "concluiu_etapa", etapa=etapa,
                                          duracao=item.tempo_total / len(ETAPAS), faixa=self._faixa_de(j.id))
            else:
                self.telemetria.registrar(dia, j.id, j.consente, pedido, "concluiu", duracao=item.tempo_total,
                                          faixa=self._faixa_de(j.id))

    def _admin_decide(self, dia: int) -> None:
        for prop in list(self.admin.pendentes()):
            decisao, nota = self.politica_admin(prop)  # type: ignore[misc]
            if decisao == "aprovar":
                for adm in self.admins[: self.c.aprovacoes_necessarias(prop.risco)]:
                    if prop.estado == "pendente":
                        self.admin.aprovar(prop.id, adm, dia, nota)
                self._log("admin", f"Admin aprova proposta #{prop.id} -> {prop.alvo_chave} v{prop.versao_aplicada}")
            else:
                self.admin.rejeitar(prop.id, self.admins[0], dia, nota)
                self._log("admin", f"Admin rejeita proposta #{prop.id}: {nota}")

    def _avaliar_aprovadas(self, dia: int) -> None:
        for pid, prop in self.admin.propostas.items():
            if prop.estado != "aprovada" or pid in self._aprovadas_avaliadas:
                continue
            if dia - (prop.decidida_em or dia) < self.intervalo_analise * 2:
                continue
            res = avaliar_aplicacao(self.telemetria, prop)
            if res and res.get("veredito") != "dados insuficientes":
                self._aprovadas_avaliadas.add(pid)
                self._log("avaliacao", f"Avaliação da proposta #{pid}: {res}")

    def rodar(self, dias: int) -> "Ciclo":
        for _ in range(dias):
            self.passo()
        return self
