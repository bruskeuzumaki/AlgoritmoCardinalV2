"""Quanto vale um ponto de atributo, nas cinco classes, com as regras do jogo (cardinal/atributos.py). Não muda o jogo: só mede.

    python3 estudos/atributos.py [lutas]          # as lutas: distribuição sugerida, e tudo num atributo só
    python3 estudos/atributos.py --jeitos [lutas]  # cada jeito de crescer em cada classe, para dizer quais valem (atributos.JEITOS_DE)
    python3 estudos/atributos.py --longe          # o ciclo de qualidades e o custo dos níveis, sem luta
"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from caminhos import lutar, na_estrada  # noqa: E402

from cardinal import atributos, estrada  # noqa: E402
from cardinal.combate_gestos import HP_DO_JOGADOR  # noqa: E402

LUTAS = (("lobo_cinzento", 1), ("lobo_cinzento", 3), ("javali_de_ferro", 1), ("javali_de_ferro", 2), ("golem_de_minerio", 1))


def pessoa(quem: str, degrau: str, nivel: int, forma: str):
    """`forma`: "nada", "sugerida" ou o nome de um atributo, que recebe todos os pontos."""
    e = {**estrada.nova(), "degrau": degrau, "nivel": nivel}
    if degrau != "aprendiz":
        e["atributos"]["guardados"] = atributos.POR_NIVEL["aprendiz"] * (estrada.NIVEIS["aprendiz"] - 1)
    if forma != "nada":
        atributos.por(e, atributos.sugerir(e, quem) if forma == "sugerida" else {forma: atributos.livres(e)})
    cb = na_estrada(quem, degrau, nivel)
    for dom, vale in atributos.dons(e, quem, HP_DO_JOGADOR).items():
        setattr(cb, dom, vale)
    return cb


def medir(cb, quem, bicho, quantos, n):
    x = [lutar(quem, bicho, 11 + k, quantos=quantos, cb=cb) for k in range(n)]
    return st.mean(a for a, _, _ in x), st.mean(max(0.0, b) / cb.vida for _, b, _ in x), sum(c for _, _, c in x) / n


def lutas(n: int) -> None:
    for quem, degrau, nivel in [("aprendiz", "aprendiz", 4), ("aprendiz", "aprendiz", 8)] + [(q, "normal", 1) for q in estrada.ESTRADAS]:
        print(f"\n{quem}, {degrau} {nivel}")
        print(" " * 15 + "".join(f"{b.split('_')[0]} x{q}".rjust(24) for b, q in LUTAS))
        for forma in ("nada", "sugerida", *atributos.NOMES):
            cb = pessoa(quem, degrau, nivel, forma)
            linha = f"  {forma:13}"
            for b, q in LUTAS:
                t, sobra, cai = medir(cb, quem, b, q, n)
                linha += f"{t:5.1f}s sobra{sobra:4.0%} cai{cai:4.0%}".rjust(24)
            print(linha, flush=True)


def jeitos(n: int) -> None:
    """Regra de aceite: nenhum jeito vence em tudo, e nenhum cai muito mais que os outros nos níveis em que a luta se vence."""
    bichos = (("javali_de_ferro", 2), ("golem_de_minerio", 1), ("javali_de_ferro", 3))
    for quem, degrau, nivel in [("aprendiz", "aprendiz", 8)] + [(q, "normal", k) for q in estrada.ESTRADAS for k in (1, 4, 8)]:
        print(f"\n{quem}, {degrau} {nivel}" + "".join(f"{b.split('_')[0]} x{q}".rjust(24) for b, q in bichos))
        for jeito in atributos.JEITOS:
            e = {**estrada.nova(), "degrau": degrau, "nivel": nivel}
            e["atributos"]["guardados"] = 35 if degrau != "aprendiz" else 0
            if atributos.JEITOS[jeito][2] == atributos.principal(e, quem):
                continue                                  # a segunda escolha já é o principal dela
            atributos.por(e, atributos.sugerir(e, quem, jeito))
            cb = na_estrada(quem, degrau, nivel)
            for dom, vale in atributos.dons(e, quem, HP_DO_JOGADOR).items():
                setattr(cb, dom, vale)
            oferece = jeito in atributos.JEITOS_DE.get(quem, atributos.JEITOS_DOS_OUTROS)
            print(f"  {jeito:11}{'*' if oferece else ' '}" + "".join("{:5.1f}s sobra{:4.0%} cai{:4.0%}".format(*medir(cb, quem, b, q, n)).rjust(24) for b, q in bichos), flush=True)


def longe() -> None:
    print("Distribuição sugerida, 30 níveis em cada qualidade (o nível volta a 1 e os pontos ficam)")
    pontos, s = 35, atributos.JEITOS["resistente"][1]
    golpe, vida = (lambda p: 1 + atributos.GOLPE * s * p), (lambda p: HP_DO_JOGADOR + atributos.VIDA * (1 - s) * p)
    for q in list(atributos.POR_NIVEL)[1:]:
        r, antes = atributos.POR_NIVEL[q], golpe(pontos)
        a, b = pontos + r, pontos + 30 * r
        print(f"  {q:9} nível 1: x{golpe(a):.2f}, vida {vida(a):.0f}   nível 30: x{golpe(b):.2f}, vida {vida(b):.0f}   (+{golpe(b) / antes - 1:.0%} no degrau)")
        pontos = b
    print("\nCusto de chegar a um nível da classe comum, se cada um custar r vezes o anterior, a partir de 32")
    for r in (1.10, 1.15, 1.20):
        print(f"  r={r:.2f}  " + "  ".join(f"nível {n}: {32 * (r ** (n - 1) - 1) / (r - 1):9.0f}" for n in (10, 20, 30, 40)))


if __name__ == "__main__":
    if "--longe" in sys.argv:
        longe()
    elif "--jeitos" in sys.argv:
        jeitos(int(next((a for a in sys.argv[1:] if a.isdigit()), 24)))
    else:
        lutas(int(next((a for a in sys.argv[1:] if a.isdigit()), 24)))
