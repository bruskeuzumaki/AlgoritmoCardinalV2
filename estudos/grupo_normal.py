"""A1.5, em grupo: cada classe do Normal faz diferença? Cinco pessoas (uma de cada classe, nível 8 do Normal) na luta do fundo da pedreira,
medida para cinco (`tamanho`), fase 1, comparando o grupo inteiro com o grupo sem cada classe.

Uso: python3 estudos/grupo_normal.py [tentativas] [nivel]
Régua com bot (`companheiro.NoFundo`), não gente. Mede a vida do Guardião tirada por segundo de luta (mais é melhor); a luta acaba quando a fase fecha ou passa de 240 s.
"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import caminhos     # noqa: E402
import guardiao     # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 6
NIVEL = int(sys.argv[2]) if len(sys.argv) > 2 else 8
CLASSES = ("guerreiro", "guardiao", "mago", "cacador", "sacerdotisa")
LIMITE = 240.0


def medir(quem):
    guardiao.QUEM = tuple(quem)
    guardiao.combatente = lambda c: caminhos.na_estrada(c, "normal", NIVEL)
    r = [guardiao.tentar(1, len(quem), 0.97, 100 + k, LIMITE, len(quem)) for k in range(N)]
    return st.mean(x[1] / max(1.0, x[0]) for x in r), st.mean(x[0] for x in r)


def main():
    print(f"Grupo de cinco no Normal {NIVEL}, fase 1 do Guardião, {N} tentativas de {LIMITE:.0f} s (vida tirada por segundo; mais é melhor).")
    base, seg = medir(CLASSES)
    print(f"  os cinco:           tirou {base:6.2f}/s  em {seg:5.0f} s")
    for c in CLASSES:
        resto = [x for x in CLASSES if x != c]
        t, seg = medir(resto)
        print(f"  sem {c:12s}   tirou {t:6.2f}/s  em {seg:5.0f} s   ({(t - base) / base * 100:+.0f}% do grupo inteiro)")


main()
