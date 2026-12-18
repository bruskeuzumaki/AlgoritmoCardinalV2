"""Os caminhos estão no mesmo degrau? Cada um luta sozinho contra cada bicho, muitas vezes, com o mesmo companheiro de mentira.

Uso: python3 estudos/caminhos.py [lutas]
Mostra quanto tempo leva, quanta vida sobra e quantas vezes cai. É uma régua: diz quem destoa, não quem é melhor nas mãos de gente.
"""
import math
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal import combate_classico as classico  # noqa: E402
from cardinal import zona_viva as zv  # noqa: E402
from cardinal.bestiario import BESTIARIO  # noqa: E402
from cardinal.caminhos import CAMINHOS  # noqa: E402
from cardinal.combate import poder_base  # noqa: E402
from cardinal.combate_gestos import Combatente  # noqa: E402
from cardinal.habilidades import HABILIDADES  # noqa: E402
from companheiro import DE_LONGE, PASSO, de_longe, escolher_arte  # noqa: E402

BICHO = {m.id: m for m in BESTIARIO}


def combatente(quem):
    p = CAMINHOS[quem]
    return Combatente(quem, poder_base(p.classe, p.arma, p.nivel), tuple(HABILIDADES[h] for h in p.habilidades), p.arma, p.calor, quem)


def lutar(quem, monstro, semente, limite=240.0, quantos=1):
    """(segundos, vida que sobra, caiu?) de uma pessoa contra `quantos` bichos, um de cada vez no alvo."""
    m = BICHO[monstro]
    z = zv.ZonaViva("campo_aberto", semente, lambda: (m, m.patamar, False), lambda c, p: {})
    z.criaturas = z.criaturas[:quantos]
    for i, c in enumerate(z.criaturas):
        c.ponto = c.pos = c.destino = (i * 2.5, 0.0)
    cb = combatente(quem)
    j, rng, barra = z.entrar("a", cb), random.Random(semente), classico.barra_de_habilidades(cb)
    pos, t, comecou, longe = [0.0, -14.0], 0.0, None, de_longe(barra)
    j.pos = j.desejado = tuple(pos)
    while t < limite:
        t += PASSO
        r = z.retrato("a", z._prox_evento)
        if math.dist(pos, r["jogador"]["pos"]) > 1.5:
            pos = list(r["jogador"]["pos"])
        vivos = [c for c in r["criaturas"] if c["estado"] != "morta"]
        if not vivos or j.caido(z.t):
            break
        c = min(vivos, key=lambda c: (not c["contra_voce"], c["vida"], math.dist(pos, c["pos"])))
        arte, d, fica = escolher_arte(r, barra, c, pos, rng), math.dist(pos, c["pos"]), DE_LONGE if longe else 2.2
        if not r["jogador"]["conjurando"]["id"] and d > fica + 0.4 and not (arte and longe):
            k = min(6.5 * PASSO, d - fica) / d
            pos = [pos[0] + (c["pos"][0] - pos[0]) * k, pos[1] + (c["pos"][1] - pos[1]) * k]
        if arte:
            z.aplicar("a", arte)
        z.aplicar("a", {"tipo": "posicao", "x": pos[0], "z": pos[1]})
        z.avancar(t)
        if comecou is None and any(c.estado == "combate" for c in z.criaturas):
            comecou = t
    return t - (comecou or t), j.hp, j.caido(z.t)


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    for monstro, quantos in (("lobo_cinzento", 1), ("javali_de_ferro", 1), ("lobo_cinzento", 3), ("golem_de_minerio", 1)):
        print(f"{BICHO[monstro].nome} x{quantos}")
        for quem in CAMINHOS:
            x = [lutar(quem, monstro, 7 + k, quantos=quantos) for k in range(n)]
            print(f"  {CAMINHOS[quem].nome:20} {statistics.mean(a for a, _, _ in x):5.1f} s   sobra {statistics.mean(b for _, b, _ in x):4.0f}   cai {sum(c for _, _, c in x) / n:4.0%}")
