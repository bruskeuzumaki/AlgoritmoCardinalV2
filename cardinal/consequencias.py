"""Consequências: falhas reais e COLETIVAS mudam o mundo.

Princípios (todos vêm das decisões do projeto):
  - coletivo, nunca individual: o gatilho conta falhas agregadas numa janela;
  - ignorado != falhado: pedidos que ninguém viu não contam;
  - aviso antes do efeito: rumores sobem a tensão de forma visível;
  - contrapeso: facção dominante gera resistência (sem espiral de morte);
  - o efeito é limitado pela Constituição e é reversível.
"""

from __future__ import annotations

from typing import Any

from .catalogo import LeitorCatalogo
from .constituicao import CONSTITUICAO, Constituicao
from .modelos import FALHAS_REAIS, Pedido
from .mundo import Mundo


class MotorDeConsequencias:
    def __init__(self, catalogo: LeitorCatalogo, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.catalogo = catalogo
        self.c = constituicao
        self._ultimo_disparo: dict[str, int] = {}
        self._avisos: set[tuple[str, int, int]] = set()

    def contar_falhas_reais(self, regra: dict, chave: str, dia: int, pedidos: list[Pedido]) -> int:
        g = regra["gatilho"]
        inicio = max(dia - g["janela_dias"], self._ultimo_disparo.get(chave, -10**9))
        return sum(
            1 for p in pedidos
            if p.tipo == g["tipo"]
            and p.estado in FALHAS_REAIS
            and p.encerrado_em is not None
            and inicio < p.encerrado_em <= dia
        )

    def avaliar(self, dia: int, mundo: Mundo, pedidos: list[Pedido]) -> list[dict[str, Any]]:
        registros: list[dict[str, Any]] = []
        for chave in self.catalogo.chaves("consequencia:"):
            regra = self.catalogo.atual(chave)
            falhas = self.contar_falhas_reais(regra, chave, dia, pedidos)
            ultimo = self._ultimo_disparo.get(chave, -10**9)
            if dia - ultimo < regra["cooldown_dias"]:
                continue
            if falhas >= regra["gatilho"]["falhas_reais_na_janela"]:
                for ef in regra["efeitos"]:
                    delta = max(-self.c.max_delta_influencia_por_efeito,
                                min(self.c.max_delta_influencia_por_efeito, ef["delta_influencia"]))
                    mundo.aplicar_efeito_faccao(ef["faccao"], delta)
                mundo.aplicar_tensao(max(-self.c.max_delta_tensao_por_efeito,
                                         min(self.c.max_delta_tensao_por_efeito, regra["delta_tensao"])))
                self._ultimo_disparo[chave] = dia
                registros.append({"tipo": "efeito", "regra": chave, "falhas": falhas,
                                  "efeitos": regra["efeitos"]})
            elif falhas >= regra["aviso_em"]:
                marca = (chave, ultimo, falhas)
                if marca not in self._avisos:
                    self._avisos.add(marca)
                    mundo.aplicar_tensao(2)  # a tensão sobe de forma visível
                    registros.append({"tipo": "aviso", "regra": chave, "falhas": falhas,
                                      "rumor": regra["rumor"]})
        return registros

    def aplicar_contrapeso(self, mundo: Mundo) -> list[dict[str, Any]]:
        """Facção acima do limiar gera resistência diária, até voltar ao limiar.

        A resistência é UMA por facção: se várias regras a descrevem, vale a mais
        forte. Somá-las faria a resistência depender de quantas regras existem.
        """
        ativos: dict[str, tuple[str, dict]] = {}
        for chave in self.catalogo.chaves("consequencia:"):
            cp = self.catalogo.atual(chave)["contrapeso"]
            f = mundo.faccoes[cp["faccao"]]
            if f.influencia <= cp["limiar_influencia"]:
                continue
            atual = ativos.get(cp["faccao"])
            if atual is None or cp["delta_por_dia"] < atual[1]["delta_por_dia"]:
                ativos[cp["faccao"]] = (chave, cp)
        registros: list[dict[str, Any]] = []
        for fid, (chave, cp) in ativos.items():
            f = mundo.faccoes[fid]
            antes = f.influencia
            f.influencia = self.c.limitar_influencia(
                max(cp["limiar_influencia"], f.influencia + cp["delta_por_dia"]))
            if f.influencia != antes:
                registros.append({"tipo": "contrapeso", "regra": chave,
                                  "faccao": fid, "de": antes, "para": f.influencia})
        return registros
