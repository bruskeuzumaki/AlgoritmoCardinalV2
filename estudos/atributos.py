"""Quanto vale um ponto de atributo, nas cinco classes. Não muda o jogo: só mede, antes de o autor aprovar os números.

    python3 estudos/atributos.py [lutas]          # as lutas
    python3 estudos/atributos.py --longe          # a conta da qualidade da classe e do custo dos níveis, sem luta

O atributo principal entra como a peça forjada (`Combatente.fio`: só no golpe de quem bate). A Vitalidade entra como vida.
A cura da Sacerdotisa não cresce aqui, então o Espírito dela está medido só pelo golpe.
"""
import statistics as st
import sys
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from caminhos import lutar, na_estrada  # noqa: E402

from cardinal import artes, estrada  # noqa: E402
from cardinal import zona_viva as zv  # noqa: E402

DANO_POR_PONTO = 0.01
VIDA_POR_PONTO = 3.0
POR_NIVEL = {"comum": 5, "incomum": 7, "rara": 10, "epica": 14, "lendaria": 20}
FORMAS = (("hoje", 0.0, 0.0), ("sugerida", 0.6, 0.4), ("tudo no golpe", 1.0, 0.0), ("tudo na vida", 0.0, 1.0))
LUTAS = (("lobo_cinzento", 1), ("lobo_cinzento", 3), ("javali_de_ferro", 1), ("javali_de_ferro", 2), ("golem_de_minerio", 1))


@contextmanager
def vida(quanto: float):
    antes, entrar = zv.HP_DO_JOGADOR, zv.ZonaViva.entrar

    def com_vida(self, *a, **k):
        j = entrar(self, *a, **k)
        j.hp = quanto
        return j
    zv.HP_DO_JOGADOR = artes.HP_DO_JOGADOR = quanto
    zv.ZonaViva.entrar = com_vida
    try:
        yield
    finally:
        zv.HP_DO_JOGADOR = artes.HP_DO_JOGADOR = antes
        zv.ZonaViva.entrar = entrar


def medir(quem, degrau, nivel, pontos, no_golpe, na_vida, bicho, quantos, n):
    cb = replace(na_estrada(quem, degrau, nivel), fio=1.0 + DANO_POR_PONTO * pontos * no_golpe)
    cheia = 100.0 + VIDA_POR_PONTO * pontos * na_vida
    with vida(cheia):
        x = [lutar(quem, bicho, 11 + k, quantos=quantos, cb=cb) for k in range(n)]
    return st.mean(a for a, _, _ in x), st.mean(max(0.0, b) / cheia for _, b, _ in x), sum(c for _, _, c in x) / n


def lutas(n: int) -> None:
    gente = [("aprendiz", "aprendiz", 4, 15), ("aprendiz", "aprendiz", 8, 35)] + [(q, "normal", 1, 35 + 5) for q in estrada.ESTRADAS]
    for quem, degrau, nivel, pontos in gente:
        print(f"\n{quem}, {degrau} {nivel}, {pontos} pontos")
        print(" " * 16 + "".join(f"{b.split('_')[0]} x{q}".rjust(24) for b, q in LUTAS))
        for nome, g, v in FORMAS:
            linha = f"  {nome:14}"
            for b, q in LUTAS:
                t, sobra, cai = medir(quem, degrau, nivel, pontos, g, v, b, q, n)
                linha += f"{t:5.1f}s sobra{sobra:4.0%} cai{cai:4.0%}".rjust(24)
            print(linha, flush=True)


def longe() -> None:
    print("Pontos e força do golpe com a distribuição sugerida (35 pontos do Aprendiz mais os da classe)")
    print(f"{'nível':>6}" + "".join(q.rjust(22) for q in POR_NIVEL))
    for n in (8, 15, 20, 30, 40, 60):
        p = {q: 35 + r * (n - 8) for q, r in POR_NIVEL.items()}
        print(f"{n:>6}" + "".join(f"{x:5d} x{1 + DANO_POR_PONTO * .6 * x:4.2f} vida{100 + VIDA_POR_PONTO * .4 * x:4.0f}".rjust(22) for x in p.values()))
    print("\nCusto dos níveis se cada um custar r vezes o anterior, a partir de 32 (o primeiro nível da classe comum hoje)")
    for r in (1.10, 1.15, 1.20):
        print(f"  r={r:.2f}  " + "  ".join(f"até o {8 + k}: {32 * (r ** k - 1) / (r - 1):9.0f}" for k in (7, 12, 22, 32, 52)))


if __name__ == "__main__":
    if "--longe" in sys.argv:
        longe()
    else:
        lutas(int(next((a for a in sys.argv[1:] if a.isdigit()), 30)))
