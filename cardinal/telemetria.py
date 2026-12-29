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
        self._somas: dict[tuple[str, int, int, Optional[str], str], dict] = {}     # (modelo, versão, faixa, etapa, tipo) -> {n, jogadores}
        self._somado_ate = 0                                                      # id do último evento que entrou nas somas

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

    # --- as somas -------------------------------------------------------------
    # O Cardinal só pergunta por somas. Elas ficam prontas aqui, e os eventos crus podem ir para o arquivo do mundo.
    # Os pseudônimos vão junto porque a conta é de jogadores DISTINTOS: sem eles não há k-anonimato.
    def _somar(self) -> None:
        """Põe nas somas o que ainda não entrou. Um mundo de antes das somas chega com tudo por somar."""
        novos = len(self._eventos)
        while novos and self._eventos[novos - 1].id > self._somado_ate:
            novos -= 1
        for e in self._eventos[novos:]:
            # a ordem em que as somas nascem é a dos eventos: dela sai a ordem das etapas no funil
            soma = self._somas.setdefault((e.modelo_id, e.modelo_versao, e.faixa, e.etapa, e.tipo), {"n": 0, "jogadores": set()})
            soma["n"] += 1
            soma["jogadores"].add(e.jogador)
            self._somado_ate = e.id

    def ja_somados(self) -> list[Evento]:
        """Os eventos crus de que ninguém mais precisa aqui: já estão nas somas."""
        self._somar()
        return self._eventos

    def total_eventos(self) -> int:
        """Todos os que já existiram, inclusive os que foram para o arquivo."""
        return self._prox_id - 1

    def funil(self, modelo_id: str, versao: Optional[int] = None,
              faixa: Optional[int] = None) -> dict[str, dict]:
        """Agregado por etapa (opcionalmente de uma faixa de poder). Grupos com poucos jogadores
        distintos são omitidos, também por faixa."""
        self._somar()
        grupos: dict[str, dict] = defaultdict(
            lambda: {"concluiram": 0, "abandonaram": 0, "falharam": 0, "_jogadores": set()}
        )
        for (modelo, v, f, etapa, tipo), soma in self._somas.items():
            if modelo != modelo_id or etapa is None:
                continue
            if versao is not None and v != versao:
                continue
            if faixa is not None and f != faixa:
                continue
            g = grupos[etapa]
            g["_jogadores"] |= soma["jogadores"]
            if tipo == "concluiu_etapa":
                g["concluiram"] += soma["n"]
            elif tipo == "abandonou":
                g["abandonaram"] += soma["n"]
            elif tipo == "falhou":
                g["falharam"] += soma["n"]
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
        self._somar()
        aceitaram: set[str] = set()
        n_aceitou = n_concluiu = 0
        for (modelo, v, _, _, tipo), soma in self._somas.items():
            if modelo != modelo_id or (versao is not None and v != versao):
                continue
            if tipo == "aceitou":
                n_aceitou += soma["n"]
                aceitaram |= soma["jogadores"]
            elif tipo == "concluiu":
                n_concluiu += soma["n"]
        if len(aceitaram) < self.c.k_anonimato or n_aceitou == 0:
            return None
        return {"tentativas": n_aceitou, "concluidas": n_concluiu,
                "taxa_conclusao": n_concluiu / n_aceitou}
