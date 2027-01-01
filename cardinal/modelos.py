"""Objetos de dados do ciclo. Tudo é dado, nada de regra escondida em código."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

# Estados finais de um Pedido que NÃO foi cumprido. A distinção é central:
#   falhou                    -> alguém tentou e não conseguiu (conta como falha real)
#   expirou_visto_e_recusado  -> foi visto por jogadores e ninguém tentou (falha real)
#   venceu_com_visitante      -> um jogador o reservou e deixou vencer: é de uma pessoa só, e uma pessoa não muda o mundo. Não conta
#   expirou_sem_ser_visto     -> ninguém viu: NÃO é culpa dos jogadores, não conta
FALHAS_REAIS = ("falhou", "expirou_visto_e_recusado")
ESTADOS_PEDIDO = (
    "aberto",
    "com_visitante",
    "cumprido",
    "falhou",
    "expirou_visto_e_recusado",
    "venceu_com_visitante",
    "expirou_sem_ser_visto",
)


@dataclass
class Necessidade:
    id: int
    criada_em: int
    tipo: str  # "escassez_recurso" | "ameaca_faccao"
    alvo: dict[str, Any]
    gravidade: float  # 0.0 - 1.0
    origem: str = "simulacao"
    estado: str = "aberta"  # aberta | em_atendimento | atendida
    reemissoes: int = 0


@dataclass
class Pedido:
    id: int
    necessidade_id: int
    tipo: str  # tipo da necessidade que o originou
    modelo_id: str  # chave no catálogo, ex.: "modelo:escoltar_minerio"
    modelo_versao: int
    emissor: str
    faccao: Optional[str]
    etapas: list[str]
    recompensa: int
    rendimento: dict[str, Any]  # o que muda no mundo quando é cumprido
    criado_em: int
    expira_em: int
    texto: str
    visto_por: int = 0
    tentativas: int = 0
    # Encomenda de equipamento: {"receita": id, "qualidade_minima": nota}; None nos demais
    exigencia: Optional[dict[str, Any]] = None
    # Caçada: {"zona": ..., "abates": n, "chefe": bool}. O que a Guilda compra é o drop.
    coleta: Optional[dict[str, Any]] = None
    estado: str = "aberto"
    encerrado_em: Optional[int] = None

    @property
    def eh_encomenda(self) -> bool:
        return self.exigencia is not None and "receita" in self.exigencia


@dataclass(frozen=True)
class Evento:
    """Evento de telemetria. Note: nenhum campo de estatística do jogador."""

    id: int
    dia: int
    jogador: str  # pseudônimo (HMAC), nunca o identificador real
    pedido_id: int
    modelo_id: str
    modelo_versao: int
    etapa: Optional[str]
    tipo: str  # aceitou | concluiu_etapa | abandonou | falhou | concluiu
    duracao: float = 0.0
    dificuldade_percebida: Optional[float] = None
    faixa: int = 0  # faixa de poder GROSSA (0-4), nunca o valor: serve para não confundir fracos com fortes


@dataclass
class Faccao:
    id: str
    nome: str
    influencia: float
    tensao_com: dict[str, float] = field(default_factory=dict)


@dataclass
class Proposta:
    id: int
    criada_em: int
    alvo_tipo: str  # "modelo" | "consequencia" | "campo"
    alvo_chave: str
    versao_base: int
    diffs: list[dict[str, Any]]
    motivo: str
    evidencia: dict[str, Any]
    simulacao: dict[str, Any]
    risco_declarado: str
    risco: str  # risco real, calculado pela Constituição
    violacoes: list[str] = field(default_factory=list)
    # pendente | aprovada | rejeitada | revertida | bloqueada
    estado: str = "pendente"
    aprovacoes: list[dict[str, Any]] = field(default_factory=list)
    decidida_em: Optional[int] = None
    nota: str = ""
    versao_anterior: Optional[int] = None
    versao_aplicada: Optional[int] = None
