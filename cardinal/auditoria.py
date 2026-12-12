"""Registro auditável: cada decisão deixa rastro, encadeado por hash."""

from __future__ import annotations

import hashlib
import json
from typing import Any


class Auditoria:
    def __init__(self) -> None:
        self._reg: list[dict[str, Any]] = []

    @staticmethod
    def _hash(anterior: str, corpo: dict) -> str:
        texto = json.dumps(corpo, sort_keys=True, ensure_ascii=False, default=str)
        return hashlib.sha256((anterior + texto).encode()).hexdigest()

    def registrar(self, dia: int, ator: str, acao: str, detalhe: dict[str, Any]) -> dict[str, Any]:
        anterior = self._reg[-1]["hash"] if self._reg else "0" * 64
        corpo = {"n": len(self._reg) + 1, "dia": dia, "ator": ator, "acao": acao, "detalhe": detalhe}
        entrada = {**corpo, "hash": self._hash(anterior, corpo)}
        self._reg.append(entrada)
        return entrada

    def verificar(self) -> bool:
        anterior = "0" * 64
        for e in self._reg:
            corpo = {k: e[k] for k in ("n", "dia", "ator", "acao", "detalhe")}
            if self._hash(anterior, corpo) != e["hash"]:
                return False
            anterior = e["hash"]
        return True

    def registros(self) -> list[dict[str, Any]]:
        return list(self._reg)
