"""A1.5: a árvore do degrau Normal está equilibrada? Cada classe, em níveis do Normal, contra os mesmos bichos.

Uso: python3 estudos/arvore_normal.py [lutas]
Mostra, por classe e nível: tempo para abater, vida que sobra e quedas. Com `lutas` seeds por célula. É uma régua, não uma pessoa:
diz quem destoa. Rode também numa cópia do código de antes (git worktree) para comparar antes e depois.
Metas do plano (a1-arvore.md, seção 7): quedas até 15% nos campos comuns e 25% nos de elite; as cinco classes dentro de ±20% no tempo.
"""
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from caminhos import lutar, na_estrada  # noqa: E402

from cardinal import estrada  # noqa: E402

CAMPOS = (("lobo_cinzento", 1), ("javali_de_ferro", 1), ("lobo_cinzento", 3), ("golem_de_minerio", 1))
NIVEIS = (1, 4, 8)


def celula(quem, nivel, monstro, quantos, n):
    x = [lutar(quem, monstro, 11 + k, quantos=quantos, cb=na_estrada(quem, "normal", nivel)) for k in range(n)]
    return statistics.mean(a for a, _, _ in x), statistics.mean(b for _, b, _ in x), sum(c for _, _, c in x) / n


if __name__ == "__main__":
    n = int(next((a for a in sys.argv[1:] if a.isdigit()), 40))
    tempos: dict[tuple, dict[str, float]] = {}
    for monstro, quantos in CAMPOS:
        print(f"{monstro} x{quantos}")
        for nivel in NIVEIS:
            for quem in estrada.ESTRADAS:
                t, sobra, cai = celula(quem, nivel, monstro, quantos, n)
                tempos.setdefault((monstro, quantos, nivel), {})[quem] = t
                print(f"  nível {nivel}  {quem:12} {t:6.1f} s   sobra {sobra:4.0f}   cai {cai:4.0%}")
    print("\nTempo relativo à média das cinco (meta: dentro de ±20%)")
    for (monstro, quantos, nivel), por in tempos.items():
        m = statistics.mean(por.values())
        print(f"  {monstro} x{quantos} nível {nivel}: " + "  ".join(f"{q[:4]} {v / m - 1:+.0%}" for q, v in por.items()))
