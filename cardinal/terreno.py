"""Onde dá para pisar em cada zona: linha livre, caminho em volta dos obstáculos e o ponto livre mais próximo.

O mapa (mapas/<zona>.json) sai da mesma geometria que o jogador vê (cliente-unreal/Fonte/gerar_cena.py --caminhos):
uma célula a cada 0,5 m, 1 = livre. Zona sem mapa é campo aberto, sem obstáculos.
"""

from __future__ import annotations

import heapq
import json
import math
from functools import lru_cache
from pathlib import Path
from typing import Optional

Ponto = tuple[float, float]

_LIVRE = bytes(1 if b == ord("1") else 0 for b in range(256))      # uma linha vira bytes: as terras largas têm 4 milhões de células
PASTA = Path(__file__).resolve().parent / "mapas"
MAX_CELULAS = 6000                  # quanto uma busca pode abrir antes de desistir (uns 40 m de rodeio)
_VIZINHOS = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
             (1, 1, math.sqrt(2)), (1, -1, math.sqrt(2)), (-1, 1, math.sqrt(2)), (-1, -1, math.sqrt(2))]


def comprimento(pontos: list[Ponto]) -> float:
    return sum(math.dist(a, b) for a, b in zip(pontos, pontos[1:]))


def cortar_no_fim(pontos: list[Ponto], sobra: float) -> list[Ponto]:
    """O mesmo caminho, parando `sobra` metros antes do fim."""
    falta = comprimento(pontos) - sobra
    if falta <= 0:
        return pontos[:1]
    saida = pontos[:1]
    for a, b in zip(pontos, pontos[1:]):
        d = math.dist(a, b)
        if d >= falta:
            k = falta / d if d else 0.0
            return saida + [(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)]
        falta -= d
        saida.append(b)
    return saida


class Terreno:
    def __init__(self, origem: Ponto, celula: float, linhas: list):
        self.ox, self.oz = origem
        self.cel = celula
        self.linhas = linhas                       # linhas[0] é a borda sul
        self.n, self.m = len(linhas), len(linhas[0])

    @classmethod
    def ler(cls, arquivo: Path) -> "Terreno":
        d = json.loads(arquivo.read_text(encoding="utf-8"))
        c = d["colunas"]
        return cls(tuple(d["origem"]), d["celula"], [format(int(x, 16), f"0{c}b").encode().translate(_LIVRE) for x in d["linhas"]])

    # --- células ---------------------------------------------------------------------------------
    def _celula(self, p: Ponto) -> tuple[int, int]:
        return math.floor((p[1] - self.oz) / self.cel), math.floor((p[0] - self.ox) / self.cel)

    def _centro(self, c: tuple[int, int]) -> Ponto:
        return self.ox + (c[1] + 0.5) * self.cel, self.oz + (c[0] + 0.5) * self.cel

    def _ok(self, i: int, j: int) -> bool:
        return 0 <= i < self.n and 0 <= j < self.m and bool(self.linhas[i][j])

    def livre(self, p: Ponto) -> bool:
        return self._ok(*self._celula(p))

    def livre_perto(self, p: Ponto, raio: float = 3.0) -> Optional[Ponto]:
        """O próprio ponto, se livre; senão o centro da célula livre mais próxima."""
        if self.livre(p):
            return p
        i0, j0 = self._celula(p)
        k = math.ceil(raio / self.cel)
        perto = [(math.dist(p, self._centro((i, j))), (i, j)) for i in range(i0 - k, i0 + k + 1)
                 for j in range(j0 - k, j0 + k + 1) if self._ok(i, j)]
        d, c = min(perto, default=(math.inf, (0, 0)))
        return self._centro(c) if d <= raio else None

    # --- linhas e caminhos -------------------------------------------------------------------------
    def reta(self, a: Ponto, b: Ponto) -> bool:
        """Dá para ir de a até b em linha reta? A saída não conta: quem está encostado numa pedra pode se afastar."""
        n = max(1, math.ceil(math.dist(a, b) / (self.cel * 0.4)))
        return all(self._ok(*self._celula((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)))
                   for k in range(1, n + 1))

    def caminho(self, a: Ponto, b: Ponto) -> Optional[list[Ponto]]:
        """Pontos de a até b em volta dos obstáculos (ou até o ponto livre junto de b); None se não há passagem."""
        fim = self.livre_perto(b)
        inicio = self.livre_perto(a)
        if fim is None or inicio is None:
            return None
        if self.reta(a, fim):
            return [a, fim]
        s, g = self._celula(inicio), self._celula(fim)
        custo = {s: 0.0}
        de: dict[tuple[int, int], tuple[int, int]] = {}
        fila = [(math.dist(s, g), s)]
        fechados: set[tuple[int, int]] = set()
        while fila and len(fechados) < MAX_CELULAS:
            _, c = heapq.heappop(fila)
            if c in fechados:
                continue
            if c == g:
                break
            fechados.add(c)
            for di, dj, w in _VIZINHOS:
                v = (c[0] + di, c[1] + dj)
                if v in fechados or not self._ok(*v):
                    continue
                if di and dj and not (self._ok(c[0] + di, c[1]) and self._ok(c[0], c[1] + dj)):
                    continue                        # não corta quina
                novo = custo[c] + w
                if novo < custo.get(v, math.inf):
                    custo[v], de[v] = novo, c
                    heapq.heappush(fila, (novo + math.dist(v, g), v))
        if g not in de:
            return None
        celulas = [g]
        while celulas[-1] != s:
            celulas.append(de[celulas[-1]])
        pontos = [a] + [self._centro(c) for c in reversed(celulas[1:-1])] + [fim]
        # estica: só ficam os cantos em que é preciso virar
        saida, i = [a], 0
        while i < len(pontos) - 1:
            k = i + 1
            while k + 1 < len(pontos) and self.reta(pontos[i], pontos[k + 1]):
                k += 1
            saida.append(pontos[k])
            i = k
        return saida


def arquivo_da_zona(zona: str) -> str:
    """O nome do arquivo do mapa de uma zona. A de um ladrilho ("campo_aberto:1,0") vira "campo_aberto_1_0": ':' e ',' não servem em nome de arquivo no Windows."""
    return zona.replace(":", "_").replace(",", "_")


@lru_cache(maxsize=None)
def da_zona(zona: str) -> Optional[Terreno]:
    arquivo = PASTA / f"{arquivo_da_zona(zona)}.json"
    return Terreno.ler(arquivo) if arquivo.exists() else None
