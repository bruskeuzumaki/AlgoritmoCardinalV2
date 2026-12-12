"""Catálogo versionado: regras e conteúdo como dados, com rollback.

O Cardinal só recebe o LeitorCatalogo (sem publicar). Quem escreve é o Admin.
"""

from __future__ import annotations

import copy
from typing import Any, Iterable, Sequence


class ConflitoDeVersao(Exception):
    """A proposta foi feita sobre uma versão que já não é a atual."""


def ler_caminho(dados: dict, caminho: Sequence[Any]) -> Any:
    no: Any = dados
    for p in caminho:
        no = no[p]
    return no


def aplicar_diffs(dados: dict, diffs: Iterable[dict]) -> dict:
    """Aplica diffs em uma cópia, conferindo o valor 'de' (concorrência otimista)."""
    novo = copy.deepcopy(dados)
    for d in diffs:
        caminho = list(d["caminho"])
        atual = ler_caminho(novo, caminho)
        if atual != d["de"]:
            raise ConflitoDeVersao(
                f"{caminho}: esperado {d['de']!r}, encontrado {atual!r}"
            )
        pai = ler_caminho(novo, caminho[:-1])
        pai[caminho[-1]] = d["para"]
    return novo


class LeitorCatalogo:
    """Visão somente leitura. Não tem publicar nem reverter."""

    def __init__(self, catalogo: "Catalogo") -> None:
        self._c = catalogo

    def atual(self, chave: str) -> dict:
        return self._c.atual(chave)

    def versao(self, chave: str) -> int:
        return self._c.versao(chave)

    def chaves(self, prefixo: str = "") -> list[str]:
        return self._c.chaves(prefixo)

    def historico(self, chave: str) -> list[dict]:
        return self._c.historico(chave)


FAIXAS = ("0", "1", "2", "3", "4")


def com_ajustes_por_faixa(dados: dict) -> dict:
    """Toda etapa de modelo ganha o ajuste de dificuldade por faixa de poder (1.0 = sem ajuste)."""
    etapas = dados.get("etapas")
    for e in (etapas.values() if isinstance(etapas, dict) else ()):
        if isinstance(e, dict) and "dificuldade" in e:
            e.setdefault("ajuste_por_faixa", {f: 1.0 for f in FAIXAS})
    return dados


class Catalogo:
    def __init__(self) -> None:
        self._v: dict[str, list[dict]] = {}

    def publicar(self, chave: str, dados: dict, autor: str, motivo: str = "", dia: int = 0) -> int:
        lista = self._v.setdefault(chave, [])
        versao = len(lista) + 1
        lista.append(
            {
                "versao": versao,
                "dados": com_ajustes_por_faixa(copy.deepcopy(dados)),
                "autor": autor,
                "motivo": motivo,
                "dia": dia,
            }
        )
        return versao

    def atual(self, chave: str) -> dict:
        return copy.deepcopy(self._v[chave][-1]["dados"])

    def versao(self, chave: str) -> int:
        return self._v[chave][-1]["versao"]

    def dados_da_versao(self, chave: str, versao: int) -> dict:
        return copy.deepcopy(self._v[chave][versao - 1]["dados"])

    def reverter(self, chave: str, para_versao: int, autor: str, dia: int = 0) -> int:
        """Rollback não apaga história: publica uma nova versão igual à antiga."""
        dados = self.dados_da_versao(chave, para_versao)
        return self.publicar(
            chave, dados, autor, motivo=f"rollback para v{para_versao}", dia=dia
        )

    def chaves(self, prefixo: str = "") -> list[str]:
        return sorted(k for k in self._v if k.startswith(prefixo))

    def historico(self, chave: str) -> list[dict]:
        return copy.deepcopy(self._v[chave])

    def somente_leitura(self) -> LeitorCatalogo:
        return LeitorCatalogo(self)
