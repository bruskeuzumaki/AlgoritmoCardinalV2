"""Árvore unificada de classes: um tronco só, a partir do nível 1.

Todo personagem nasce na RAIZ (o Aventureiro). Dela saem os ramos de combate e de ofício;
os ramos se cruzam nos nós híbridos (o personagem precisa ter subido os dois), e as classes
de missão são portas laterais. Daí em diante:
  - quem entra num híbrido evolui só por ele: os ramos-pai ficam congelados (o híbrido
    não "desponta" como guerreiro ou ferreiro puro);
  - a árvore é do designer: o jogador só enxerga os nós por onde já passou.
O módulo constrói o grafo a partir das definições de classe e confere a sanidade da árvore.
"""

from __future__ import annotations

from collections import deque
from typing import Any, Iterable, Optional

from .classes import ClasseDef, Personagem, RegistroDeClasses
from .raridade import indice

RAIZ = "aventureiro"


class ArvoreInvalida(Exception):
    pass


class ArvoreUnificada:
    def __init__(self, classes: RegistroDeClasses, designers: Iterable[str] = ("designer",)) -> None:
        self._reg = classes
        self._designers = frozenset(designers)
        self.defs: dict[str, ClasseDef] = dict(classes._defs)
        self.arestas: dict[str, list[tuple[str, str]]] = {RAIZ: []}   # origem -> [(destino, tipo)]
        for d in self.defs.values():
            self.arestas.setdefault(d.id, [])
        for d in self.defs.values():
            if d.via_missao is not None:
                self.arestas[RAIZ].append((d.id, "missao"))      # porta lateral, sem dica de onde
            elif d.slot == "legado":
                if d.evolui_de is not None:
                    self.arestas[d.evolui_de].append((d.id, "evolucao"))
                for slot, linha, rmin in d.requer:                  # as portas: os dois ramos convergem
                    pai = next(x for x in self.defs.values() if x.slot == slot and x.linha == linha
                               and x.raridade == rmin and x.via_missao is None)
                    self.arestas[pai.id].append((d.id, "ponte"))
            elif d.evolui_de is not None:
                self.arestas[d.evolui_de].append((d.id, "evolucao"))
            else:
                self.arestas[RAIZ].append((d.id, "tronco"))
        self.validar()

    # --- sanidade ----------------------------------------------------------
    def alcancaveis(self, origem: str = RAIZ) -> set[str]:
        visto, fila = {origem}, deque([origem])
        while fila:
            for dest, _ in self.arestas[fila.popleft()]:
                if dest not in visto:
                    visto.add(dest)
                    fila.append(dest)
        return visto

    def validar(self) -> None:
        if self.alcancaveis() != set(self.defs) | {RAIZ}:
            raise ArvoreInvalida("há classe inalcançável a partir da raiz")
        for d in self.defs.values():                   # sem ciclos: só se sobe de raridade
            for dest, tipo in self.arestas[d.id]:
                if tipo != "missao" and indice(self.defs[dest].raridade) < indice(d.raridade):
                    raise ArvoreInvalida(f"{d.id}->{dest} desce de raridade")
        for d in self.defs.values():
            if d.slot == "legado":  # toda porta é alcançável pelos DOIS ramos
                for slot, linha, _ in d.requer:
                    ramo = next(x for x in self.defs.values() if x.slot == slot and x.linha == linha
                                and x.evolui_de is None and x.via_missao is None)
                    if d.id not in self.alcancaveis(ramo.id):
                        raise ArvoreInvalida(f"{d.id} não é alcançável pelo ramo {linha}")

    def folhas(self) -> list[str]:
        return sorted(d.id for d in self.defs.values()
                      if not [a for a in self.arestas[d.id] if a[1] != "missao"])

    def caminho(self, destino: str) -> list[str]:
        """Menor caminho da raiz até a classe (visão do designer)."""
        ant = {RAIZ: None}
        fila = deque([RAIZ])
        while fila:
            n = fila.popleft()
            for dest, _ in self.arestas[n]:
                if dest not in ant:
                    ant[dest] = n
                    fila.append(dest)
        saida, n = [], destino
        while n is not None:
            saida.append(n)
            n = ant[n]
        return saida[::-1]

    # --- visões ---------------------------------------------------------------
    def visao_completa(self, ator: str) -> dict[str, list[tuple[str, str]]]:
        if ator not in self._designers:
            raise PermissionError("a árvore completa é dos designers")
        return {k: list(v) for k, v in self.arestas.items()}

    def visao_do_jogador(self, p: Personagem) -> dict[str, Any]:
        """Só o que o personagem já viveu. Nada do que vem depois, nem quantas portas existem."""
        passou = [cid for _, cid in p.historico]
        return {"raiz": RAIZ, "percorrido": [self._reg.descricao_publica(c) for c in passou],
                "atual": {s: self._reg.descricao_publica(c) for s, c in p.classes.items()},
                "congelados": [s for s in ("combate", "profissao") if "legado" in p.classes and s in p.classes]}
