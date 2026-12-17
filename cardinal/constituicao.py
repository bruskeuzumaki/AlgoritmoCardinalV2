"""Constituição do Mundo: a camada que o Cardinal NUNCA edita.

Tudo aqui é imutável (dataclass congelada). O Cardinal recebe apenas leitura:
ele valida e classifica propostas contra estas regras, mas não consegue
alterá-las. Só um humano muda este arquivo.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Sequence

NIVEIS_RISCO = ("baixo", "medio", "alto")

# Caminhos que o Cardinal pode propor alterar. "*" casa qualquer nome/índice.
CAMINHOS_MODELO = (
    ("recompensa_base",),
    ("expira_dias",),
    ("etapas", "*", "distancia"),
    ("etapas", "*", "dificuldade"),
    ("etapas", "*", "ajuste_por_faixa", "*"),
    ("exigencia", "qualidade_minima"),
)
CAMINHOS_CONSEQUENCIA = (
    ("aviso_em",),
    ("cooldown_dias",),
    ("delta_tensao",),
    ("reversivel",),
    ("gatilho", "falhas_reais_na_janela"),
    ("gatilho", "janela_dias"),
    ("efeitos", "*", "delta_influencia"),
    ("contrapeso", "delta_por_dia"),
    ("contrapeso", "limiar_influencia"),
)


# O que o conselho (conselho.py) pode propor sobre um campo de caça. Nada além disto.
CAMINHOS_CAMPO = (("dificuldade",), ("criaturas",))


def _casa(caminho: Sequence[Any], padrao: Sequence[Any]) -> bool:
    return len(caminho) == len(padrao) and all(
        p == "*" or p == c for c, p in zip(caminho, padrao)
    )


def variacao_relativa(de: float, para: float) -> float:
    return abs(para - de) / max(abs(de), 1e-9)


def pior_risco(*niveis: str) -> str:
    return max(niveis, key=NIVEIS_RISCO.index)


@dataclass(frozen=True)
class Constituicao:
    # Facções
    influencia_min: int = 10
    influencia_max: int = 90
    tensao_min: int = 0
    tensao_max: int = 100
    max_delta_influencia_por_efeito: int = 15
    max_delta_tensao_por_efeito: int = 20
    janela_min_dias: int = 3
    falhas_min_para_gatilho: int = 2

    # Economia / conteúdo
    recompensa_min: int = 10
    recompensa_max: int = 500
    max_variacao_por_proposta: float = 0.5
    limite_risco_baixo_recompensa: float = 0.20
    limite_risco_baixo_distancia: float = 0.30

    # Oficinas e equipamento: ninguém (nem o Cardinal) fica acima destas regras
    oficina_custo_criacao: int = 120
    oficina_manutencao_diaria: float = 0.0005   # fração do cofre que sai do mundo por dia
    max_oficinas_por_jogador: int = 1  # dono OU membro: uma por vez
    max_membros_oficina: int = 6
    taxa_max_oficina: float = 0.30     # fatia máxima da oficina sobre a recompensa
    reputacao_para_refinado: float = 20.0
    reputacao_para_aco: float = 50.0
    qualidade_minima_piso: int = 40    # arma fraca mata: o Cardinal nunca baixa disto
    qualidade_minima_teto: int = 85
    bonus_qualidade_max: float = 0.25  # acréscimo máximo à recompensa por qualidade
    estoque_base_oficina: float = 12.0  # kg de ferro que a oficina pode guardar
    estoque_por_membro: float = 6.0

    # Sorte e materiais: a sorte só mexe na raridade do drop; preços têm margem da Guilda
    sorte_max: float = 100.0
    sorte_forca_maxima: float = 0.9
    preco_compra_base: int = 6
    margem_da_guilda: float = 0.5
    limiar_nucleos: int = 4

    # Combate e habilidades: ninguém passa destes limites (as habilidades são dados dos designers)
    habilidade_potencia_max: float = 5.0   # teto do multiplicador total de poder
    calor_max: float = 100.0               # recurso que a forja dá ao ferreiro
    calor_perda_diaria: float = 0.15       # a forja esfria: não dá para estocar calor
    # proteção do iniciante no campo: só aparecem monstros que o jogador vence entre estes limites
    protecao_vitoria_min: float = 0.75
    protecao_vitoria_max: float = 0.95
    iniciante_poder_max: float = 1.3          # abaixo deste poder, as saídas ao campo são mais curtas
    iniciante_encontros: int = 2
    # Maré de Monstros (evento das zonas comuns de nivelamento)
    mare_janela_dias: int = 14                 # janela agregada por zona para medir a mortalidade
    mare_saidas_min: int = 15                  # saídas mínimas na janela para o sinal valer
    mare_mortalidade_min: float = 0.30
    mare_duracao: int = 7
    mare_intervalo: int = 21                   # dias mínimos entre duas marés na mesma zona
    mare_regeneracao: float = 2.0              # monstros comuns voltam o dobro da velocidade durante a maré
    mare_reanimacao_por_aliado: float = 0.35   # chance de levantar o caído, por aliado de pé
    mare_reanimacao_max: float = 0.9
    mare_xp_fator: float = 0.6                 # o XP cai para todos: nada de power-leveling
    mare_bonus_por_abate: int = 10             # só veteranos em grupo com novato; pago pela Guilda
    mare_orcamento_diario: int = 250
    mare_adesao_novatos: float = 0.7
    mare_adesao_veteranos: float = 0.4         # igual para todos os veteranos
    # Taxa de treino ao receber uma classe nova (sumidouro; nunca impede a classe: cobra no máximo metade do saldo)
    taxa_de_treino: tuple = (("normal", 0), ("incomum", 40), ("rara", 150), ("epica", 500), ("lendaria", 1500))
    treino_fracao_max_do_saldo: float = 0.5
    # Imóveis: (nome, preço de compra, manutenção por dia, depósito extra na mochila de saque)
    imoveis: tuple = (("casebre", 300, 0.3, 20), ("casa", 1500, 1.2, 50), ("mansao", 6000, 4.5, 100),
                     ("solar", 25000, 25, 200))
    imovel_folga_solar: float = 1.4            # o solar é prestígio de quem acumulou: basta uma folga menor
    imovel_sede_max: int = 5                   # companheiros que o dono do solar hospeda na sede do grupo
    imovel_custo_por_convidado: float = 3.0    # manutenção diária de cada hóspede
    imovel_deposito_do_convidado: int = 50     # depósito extra do hóspede (conforto, sem poder)
    imovel_custo_por_trofeu: float = 1.0       # manutenção diária de cada título exposto no salão do solar
    mecenato_taxa: float = 0.10                # fatia da recompensa que a Guilda retém (sai do mundo)
    mecenato_valor: int = 1000
    mecenato_validade_dias: int = 30           # sem conquista, o saldo da recompensa volta ao mecenas
    mecenato_chance_diaria: float = 0.05
    imovel_chance_diaria: float = 0.03         # jogador sintético: chance de olhar a próxima compra
    imovel_folga: float = 2.5                  # só compra se o saldo for pelo menos isto vezes o preço
    entrada_margem_de_poder: float = 0.6       # até este poder acima do mínimo da zona, a saída é de entrada
    entrada_encontros: int = 2
    # A informante do Pouso: quanto cobra por notícia sem e com confirmação, e quanto paga por notícia nova e repetida
    informante_boato: int = 4
    informante_certo: int = 12
    informante_novidade: int = 15
    informante_repetida: int = 3
    bolsa_max: int = 40                        # materiais que cabem na bolsa de quem joga; o casebre guarda o resto
    mochila_de_saque_max: int = 30             # saque guardado por jogador quando a Guilda já gastou o orçamento do dia
    orcamento_diario_guilda_cacada: int = 150  # moedas que a Guilda gasta por dia com caça livre
    # Missões secretas e desavenças: nunca inabilitam o jogador
    missao_perigo_max: float = 0.9          # perigo máximo de qualquer etapa (sempre solo)
    missao_prazo_dias: int = 30
    missao_dormente_dias: int = 20          # parada há tanto tempo, o mundo oferece outro caminho
    desavenca_esquecimento_dias: int = 60   # sem reparar, o mundo esfria e vira coexistência
    desavenca_indenizacao_max: int = 400
    desavenca_multa_fracao_max: float = 0.10  # retaliação nunca toma mais que isso do saldo
    desavenca_tensao_max: float = 3.0       # efeito coletivo máximo de um caso
    ajuste_por_faixa_min: float = 0.6       # o Cardinal só pode FACILITAR uma faixa, e só até aqui
    atributo_orcamento_max: float = 450.0   # teto de atributos de qualquer classe, em qualquer nível

    # Estouro da Dungeon (stampede)
    estouro_lotacao: float = 0.85            # dungeon cheia: população >= esta fração da capacidade
    estouro_dias_alerta: int = 45            # dias cheia e sem conquista até a Guilda convocar
    estouro_dias_estouro: int = 90           # dias cheia e sem conquista até transbordar
    estouro_escala_da_zona: tuple = (("dungeon", 1.0), ("ruinas_antigas", 1.5), ("abismo_da_forja", 2.0), ("coracao_da_forja", 2.5))  # zonas de elite demoram mais
    estouro_duracao_max: int = 12            # o estouro se dissipa sozinho depois disso
    estouro_devastacao_diaria: float = 0.15  # fração dos monstros do campo destruída por dia de estouro
    estouro_transbordo: float = 0.35         # chance de um encontro no campo ser um monstro transbordado
    estouro_enfurecimento: float = 1.15      # patamar extra dos monstros em fúria
    estouro_contencao: float = 0.5           # população abaixo desta fração = estouro contido
    estouro_bonus_por_abate: int = 12        # moedas por abate emergencial, por participante
    estouro_orcamento_diario: int = 300      # teto diário gasto pela Guilda com o chamado
    estouro_tensao_diaria: float = 0.3       # efeito coletivo no mundo, por dia de estouro

    # Mutação evolutiva dos chefes de masmorra (condições secretas: nada daqui é mostrado ao jogador)
    mutacao_nivel_max: int = 2               # teto duro: o chefe nunca evolui além disso
    mutacao_mortes_limiar: int = 6           # aventureiros caídos na masmorra (janela com decaimento)
    mutacao_dias_sem_conquista: int = 60
    mutacao_dias_lotada: int = 40
    mutacao_condicoes_min: int = 2           # quantas das três precisam estar atendidas
    mutacao_conquistas_faceis: int = 8          # conquistas seguidas, sem baixas, que fazem o chefe aprender e evoluir
    mutacao_janela_facil: int = 60              # dentro de quantos dias
    mutacao_chance_diaria: float = 0.10
    mutacao_intervalo_min: int = 45          # dias entre duas mutações da mesma masmorra
    mutacao_fator_chefe: float = 0.20        # patamar do chefe por nível de mutação
    mutacao_fator_comuns: float = 0.08       # patamar dos monstros comuns por nível
    mutacao_drops_extra_por_nivel: int = 1   # rolagens extras de saque ao abater o chefe mutante

    # Durabilidade do equipamento: a derrota desgasta a arma; ela nunca quebra de vez
    durabilidade_piso: float = 0.4           # com a durabilidade em zero, a arma ainda dá 40% do seu bônus
    desgaste_por_derrota: float = 0.15
    reparo_a_partir_de: float = 0.6          # o jogador sintético conserta abaixo disto, se tiver moedas
    reparo_capacidade_por_oficina_dia: int = 5   # consertos que uma oficina de jogadores faz por dia
    # Ferreiro do mundo (NPC, sumidouro): sempre disponível, nunca bloqueia, mas fica mais caro quanto mais
    # valiosa a arma; assim as oficinas de jogadores atraem justamente quem tem equipamento valioso.
    reparo_npc_fator_por_raridade: tuple = (("normal", 1.25), ("incomum", 1.25), ("rara", 1.5),
                                            ("epica", 1.75), ("lendaria", 2.0))
    # Qualidade do conserto: quanto da durabilidade volta. O nível de ofício de quem conserta só MELHORA o
    # resultado e o preço; nunca impede ninguém de consertar nenhuma arma.
    reparo_restaura_npc: float = 0.85
    reparo_restaura_por_oficio: tuple = (("normal", 0.90), ("incomum", 0.93), ("rara", 0.96),
                                         ("epica", 0.98), ("lendaria", 1.0))
    reparo_premio_por_nivel_de_oficio: float = 0.05   # +5% por degrau de raridade do ofício (sempre abaixo do NPC)
    reparo_custo_base: int = 40              # por unidade de desgaste, vezes o multiplicador de valor da raridade

    # Adaptação da masmorra: caçadores muito acima da faixa da zona fazem os monstros se adaptarem
    adaptacao_margem_de_faixas: int = 2      # quantas faixas acima da zona conta como "muito acima"
    adaptacao_passo: int = 25                # incursões acima da faixa (com decaimento) por nível de adaptação
    adaptacao_nivel_max: int = 3
    adaptacao_fator: float = 0.10            # patamar dos monstros da zona por nível
    adaptacao_decaimento_diario: float = 0.97

    # Alerta ao Admin: lendários demais esgotam o conteúdo (estudo de 12/12/2026)
    alerta_lendarios_fracao: float = 0.05
    alerta_lendarios_histerese: float = 0.04   # só rearma o alerta quando a fração cai abaixo disto

    # Mercado entre jogadores
    mercado_imposto: float = 0.05          # sai do mundo
    mercado_preco_min: float = 0.5         # faixa do preço em relação ao valor de referência
    mercado_preco_max: float = 4.0
    mercado_max_ofertas_por_oficina: int = 5
    mercado_validade_dias: int = 14
    mercado_sucata: float = 0.1            # fração do valor paga pela Guilda por oferta vencida

    # Campos de caça: até onde o Cardinal pode propor. Os da vila são de quem está começando, e nunca endurecem
    campo_dificuldade_min: float = 0.7
    campo_dificuldade_max: float = 1.3
    campo_variacao_max: float = 0.15
    campo_criaturas_min: int = 2
    campo_criaturas_max: int = 5
    campos_mansos: tuple = ("baixada", "mata", "lombada")

    # Privacidade
    k_anonimato: int = 5

    # Governança: aprovações do Admin exigidas por nível de risco
    aprovacoes_baixo: int = 1
    aprovacoes_medio: int = 1
    aprovacoes_alto: int = 2

    # O Cardinal nunca cria efeitos permanentes por conta própria
    cardinal_pode_criar_efeito_irreversivel: bool = False

    def aprovacoes_necessarias(self, risco: str) -> int:
        return {
            "baixo": self.aprovacoes_baixo,
            "medio": self.aprovacoes_medio,
            "alto": self.aprovacoes_alto,
        }[risco]

    def estoque_maximo(self, membros: int) -> float:
        return self.estoque_base_oficina + self.estoque_por_membro * membros

    def limitar_influencia(self, valor: float) -> float:
        return max(self.influencia_min, min(self.influencia_max, valor))

    def limitar_tensao(self, valor: float) -> float:
        return max(self.tensao_min, min(self.tensao_max, valor))

    # ------------------------------------------------------------------
    # Validação e classificação de propostas
    # ------------------------------------------------------------------
    def teto_do_campo(self, rid: str) -> float:
        return 1.0 if rid in self.campos_mansos else self.campo_dificuldade_max

    def _validar_campo(self, diffs: Iterable[dict], chave: str) -> list[str]:
        violacoes = []
        for d in diffs:
            caminho, de, para = tuple(d["caminho"]), d["de"], d["para"]
            if caminho not in CAMINHOS_CAMPO:
                violacoes.append(f"caminho não editável pelo Cardinal: {caminho}")
            elif caminho == ("dificuldade",):
                if not self.campo_dificuldade_min <= para <= self.teto_do_campo(chave.partition(":")[2]):
                    violacoes.append("dificuldade do campo fora dos limites da Constituição")
                if abs(para - de) > self.campo_variacao_max + 1e-9:
                    violacoes.append("variação de dificuldade do campo acima do permitido")
            elif not isinstance(para, int) or not self.campo_criaturas_min <= para <= self.campo_criaturas_max or abs(para - de) > 1:
                violacoes.append("criaturas do campo: uma por vez, dentro dos limites da Constituição")
        return violacoes

    def validar_proposta(self, alvo_tipo: str, diffs: Iterable[dict], chave: str = "") -> list[str]:
        """Devolve a lista de violações (vazia = proposta admissível)."""
        if alvo_tipo == "campo":
            return self._validar_campo(diffs, chave)
        if alvo_tipo == "modelo":
            permitidos = CAMINHOS_MODELO
        elif alvo_tipo == "consequencia":
            permitidos = CAMINHOS_CONSEQUENCIA
        else:
            return [f"alvo '{alvo_tipo}' não é editável pelo Cardinal"]

        violacoes: list[str] = []
        for d in diffs:
            caminho = tuple(d["caminho"])
            de, para = d["de"], d["para"]
            if not any(_casa(caminho, p) for p in permitidos):
                violacoes.append(f"caminho não editável pelo Cardinal: {caminho}")
                continue
            campo = caminho[-1]
            if len(caminho) >= 2 and caminho[-2] == "ajuste_por_faixa":
                if not self.ajuste_por_faixa_min <= para <= 1.0:
                    violacoes.append("ajuste por faixa fora dos limites da Constituição")
                elif variacao_relativa(de, para) > self.max_variacao_por_proposta:
                    violacoes.append("variação de ajuste por faixa acima do permitido")
                continue
            if campo == "recompensa_base":
                if not self.recompensa_min <= para <= self.recompensa_max:
                    violacoes.append("recompensa fora dos limites da Constituição")
                if variacao_relativa(de, para) > self.max_variacao_por_proposta:
                    violacoes.append("variação de recompensa acima do permitido")
            elif campo in ("distancia", "dificuldade"):
                if not 0.0 <= para <= 1.0:
                    violacoes.append(f"{campo} deve ficar entre 0 e 1")
                if variacao_relativa(de, para) > self.max_variacao_por_proposta:
                    violacoes.append(f"variação de {campo} acima do permitido")
            elif campo == "qualidade_minima":
                if not self.qualidade_minima_piso <= para <= self.qualidade_minima_teto:
                    violacoes.append("qualidade mínima fora dos limites da Constituição")
                if variacao_relativa(de, para) > self.max_variacao_por_proposta:
                    violacoes.append("variação de qualidade mínima acima do permitido")
            elif campo == "expira_dias":
                if not 1 <= para <= 14:
                    violacoes.append("expira_dias deve ficar entre 1 e 14")
            elif campo == "delta_influencia":
                if abs(para) > self.max_delta_influencia_por_efeito:
                    violacoes.append("delta de influência acima do limite")
            elif campo == "delta_tensao":
                if abs(para) > self.max_delta_tensao_por_efeito:
                    violacoes.append("delta de tensão acima do limite")
            elif campo == "janela_dias":
                if para < self.janela_min_dias:
                    violacoes.append("janela menor que o mínimo da Constituição")
            elif campo == "falhas_reais_na_janela":
                if para < self.falhas_min_para_gatilho:
                    violacoes.append("gatilho com poucas falhas: punição individual")
            elif campo == "reversivel":
                if para is False and not self.cardinal_pode_criar_efeito_irreversivel:
                    violacoes.append("o Cardinal não pode criar efeitos irreversíveis")
        return violacoes

    def classificar_risco(self, alvo_tipo: str, diffs: Iterable[dict]) -> str:
        """O risco REAL é calculado aqui, nunca pelo próprio Cardinal."""
        diffs = list(diffs)
        if alvo_tipo == "consequencia":
            for d in diffs:
                raiz = d["caminho"][0]
                if raiz in ("efeitos", "reversivel", "gatilho", "delta_tensao"):
                    return "alto"
            return "medio"
        if alvo_tipo == "campo":           # endurecer um lugar pesa mais do que aliviar
            return "medio" if any(d["caminho"][-1] == "dificuldade" and d["para"] > d["de"] for d in diffs) else "baixo"
        risco = "baixo"
        for d in diffs:
            campo = d["caminho"][-1]
            var = variacao_relativa(d["de"], d["para"])
            if len(d["caminho"]) >= 2 and d["caminho"][-2] == "ajuste_por_faixa":
                risco = pior_risco(risco, "medio" if var > 0.15 else "baixo")
            elif campo == "recompensa_base" and var > self.limite_risco_baixo_recompensa:
                risco = pior_risco(risco, "medio")
            elif campo in ("distancia", "dificuldade") and var > self.limite_risco_baixo_distancia:
                risco = pior_risco(risco, "medio")
            elif campo == "qualidade_minima":
                risco = pior_risco(risco, "medio" if var > 0.10 else "baixo")
            elif campo == "expira_dias" and var > 0.5:
                risco = pior_risco(risco, "medio")
        return risco


CONSTITUICAO = Constituicao()
