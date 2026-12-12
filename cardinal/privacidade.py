"""Privacidade do jogador: estatísticas só do dono; compartilhar é escolha dele.

O Cardinal NÃO tem acesso a este módulo: ele só enxerga os Eventos anonimizados
da Telemetria. O que o jogador mostra a outros é assinado pelo servidor, então
ninguém forja status (sem isso a confiança entre jogadores desaparece).
"""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Any


class ServidorDeConfianca:
    def __init__(self, chave: bytes) -> None:
        self._chave = chave

    @staticmethod
    def _corpo(payload: dict) -> bytes:
        return json.dumps(payload, sort_keys=True, ensure_ascii=False).encode()

    def assinar(self, payload: dict) -> str:
        return hmac.new(self._chave, self._corpo(payload), hashlib.sha256).hexdigest()

    def verificar(self, payload: dict, assinatura: str) -> bool:
        return hmac.compare_digest(self.assinar(payload), assinatura)


@dataclass(frozen=True)
class Compartilhamento:
    de: str
    para: str
    campo: str
    valor: Any
    expira_dia: int
    assinatura: str

    def payload(self) -> dict:
        return {"de": self.de, "para": self.para, "campo": self.campo,
                "valor": self.valor, "expira_dia": self.expira_dia}


class PerfilJogador:
    def __init__(self, jogador_id: str, servidor: ServidorDeConfianca) -> None:
        self.jogador_id = jogador_id
        self._servidor = servidor
        self.__estatisticas: dict[str, Any] = {}

    def atualizar(self, campo: str, valor: Any) -> None:
        self.__estatisticas[campo] = valor

    def ler(self, solicitante: str) -> dict[str, Any]:
        if solicitante != self.jogador_id:
            raise PermissionError("estatísticas são privadas: só o próprio jogador lê")
        return dict(self.__estatisticas)

    def compartilhar(self, campo: str, para: str, dia_atual: int, duracao_dias: int = 1) -> Compartilhamento:
        """Compartilhamento granular (um campo, um destinatário) e com prazo."""
        if campo not in self.__estatisticas:
            raise KeyError(campo)
        payload = {"de": self.jogador_id, "para": para, "campo": campo,
                   "valor": self.__estatisticas[campo], "expira_dia": dia_atual + duracao_dias}
        return Compartilhamento(assinatura=self._servidor.assinar(payload), **payload)


def conferir_compartilhamento(servidor: ServidorDeConfianca, comp: Compartilhamento,
                              quem_pergunta: str, dia_atual: int) -> bool:
    """Válido só para o destinatário, dentro do prazo e com assinatura íntegra."""
    return (
        quem_pergunta == comp.para
        and dia_atual <= comp.expira_dia
        and servidor.verificar(comp.payload(), comp.assinatura)
    )
