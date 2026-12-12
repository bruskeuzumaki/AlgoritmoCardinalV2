"""Telemetria: eventos anonimizados, gravados só com consentimento.

- O jogador vira um pseudônimo (HMAC com sal do servidor).
- Sem consentimento o evento NUNCA existe (não é gravado e depois filtrado).
- Os agregados só saem com k-anonimato: grupos com menos de k jogadores
  distintos são omitidos.
"""

from __future__ import annotations

import hashlib
import hmac
from collections import defaultdict
from typing import Optional

from .constituicao import CONSTITUICAO, Constituicao
from .modelos import Evento, Pedido


class Telemetria:
    def __init__(self, sal: bytes, constituicao: Constituicao = CONSTITUICAO) -> None:
        self._sal = sal
        self.c = constituicao
        self._eventos: list[Evento] = []
        self._prox_id = 1

    def pseudonimo(self, jogador_id: str) -> str:
        return hmac.new(self._sal, jogador_id.encode(), hashlib.sha256).hexdigest()[:12]

    def registrar(self, dia: int, jogador_id: str, consentiu: bool, pedido: Pedido,
                  tipo: str, etapa: Optional[str] = None, duracao: float = 0.0,
                  dificuldade_percebida: Optional[float] = None,
                  faixa: int = 0) -> Optional[Evento]:
        if not consentiu:
            return None
        ev = Evento(
            id=self._prox_id, dia=dia, jogador=self.pseudonimo(jogador_id),
            pedido_id=pedido.id, modelo_id=pedido.modelo_id,
            modelo_versao=pedido.modelo_versao, etapa=etapa, tipo=tipo,
            duracao=duracao, dificuldade_percebida=dificuldade_percebida, faixa=faixa,
        )
        self._prox_id += 1
        self._eventos.append(ev)
        return ev

    def total_eventos(self) -> int:
        return len(self._eventos)

    def funil(self, modelo_id: str, versao: Optional[int] = None,
              faixa: Optional[int] = None) -> dict[str, dict]:
        """Agregado por etapa (opcionalmente de uma faixa de poder). Grupos com poucos jogadores
        distintos são omitidos, também por faixa."""
        grupos: dict[str, dict] = defaultdict(
            lambda: {"concluiram": 0, "abandonaram": 0, "falharam": 0, "_jogadores": set()}
        )
        for e in self._eventos:
            if e.modelo_id != modelo_id or e.etapa is None:
                continue
            if versao is not None and e.modelo_versao != versao:
                continue
            if faixa is not None and e.faixa != faixa:
                continue
            g = grupos[e.etapa]
            g["_jogadores"].add(e.jogador)
            if e.tipo == "concluiu_etapa":
                g["concluiram"] += 1
            elif e.tipo == "abandonou":
                g["abandonaram"] += 1
            elif e.tipo == "falhou":
                g["falharam"] += 1
        saida: dict[str, dict] = {}
        for etapa, g in grupos.items():
            jogadores = len(g["_jogadores"])
            if jogadores < self.c.k_anonimato:
                continue
            chegaram = g["concluiram"] + g["abandonaram"] + g["falharam"]
            saida[etapa] = {
                "chegaram": chegaram,
                "concluiram": g["concluiram"],
                "abandonaram": g["abandonaram"],
                "falharam": g["falharam"],
                "jogadores": jogadores,
                "taxa_abandono": g["abandonaram"] / chegaram if chegaram else 0.0,
                "taxa_falha": g["falharam"] / chegaram if chegaram else 0.0,
            }
        return saida

    def conclusao_do_modelo(self, modelo_id: str, versao: Optional[int] = None) -> Optional[dict]:
        aceitaram: set[str] = set()
        n_aceitou = n_concluiu = 0
        for e in self._eventos:
            if e.modelo_id != modelo_id or (versao is not None and e.modelo_versao != versao):
                continue
            if e.tipo == "aceitou":
                n_aceitou += 1
                aceitaram.add(e.jogador)
            elif e.tipo == "concluiu":
                n_concluiu += 1
        if len(aceitaram) < self.c.k_anonimato or n_aceitou == 0:
            return None
        return {"tentativas": n_aceitou, "concluidas": n_concluiu,
                "taxa_conclusao": n_concluiu / n_aceitou}
