"""Quanto pesa a luta do fundo da pedreira: grupos de mentira, com mais ou menos atenção às regras, tentam várias vezes.

Uso: python3 estudos/guardiao.py [tentativas] [pessoas]
Com 10 pessoas ou mais, a luta é medida para esse tanto de gente; com menos, para o assalto de 40, que é o de verdade. Um terceiro número
muda isso: python3 estudos/guardiao.py 6 4 4 é um ensaio de quatro.
Mostra, por fase, quanto tempo um grupo aguenta e quanto tira por tentativa. É uma régua para calibrar, não uma promessa: gente de verdade
erra de outros jeitos, e aprende.
"""
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal import combate_classico as classico  # noqa: E402
from cardinal import silencio  # noqa: E402
from cardinal.combate import poder_base  # noqa: E402
from cardinal.combate_gestos import Combatente  # noqa: E402
from cardinal.habilidades import HABILIDADES  # noqa: E402
from cardinal.servico import PRESETS  # noqa: E402
from companheiro import PASSO, NoFundo  # noqa: E402

TOTAL = 10_000_000.0


def combatente(preset):
    p = PRESETS[preset]
    return Combatente(preset, poder_base(p["classe"], p["arma"], p["nivel"]), tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], p["calor"])


def tentar(fase, pessoas, atencao, semente, limite=600.0, tamanho=None):
    """(segundos de luta, vida tirada). A vida começa no alto da fase pedida e é grande demais para acabar."""
    conta = {"vida": TOTAL * {1: 1.0, 2: 0.66, 3: 0.33}[fase], "vida_total": TOTAL, "fim": "", "tamanho": tamanho or (pessoas if pessoas >= 10 else 40)}
    antes = conta["vida"]
    z = silencio.Silencio(semente, conta, lambda p, v: None, lambda p, e: {}, grupo_de=lambda p: "g")
    rng = random.Random(semente)
    bots = {}
    for i in range(pessoas):
        cb = combatente(("guerreiro", "guardiao", "guerreiro", "ferreiro", "guerreiro")[i % 5])
        j = z.entrar(f"p{i}", cb)
        j.pos = j.desejado = ((i % 10 - 4.5) * 1.6, 16.0 + i // 10 * 1.4)
        bots[f"p{i}"] = (NoFundo(random.Random(rng.random()), classico.barra_de_habilidades(cb), atencao), list(j.pos))
    t, comecou = 0.0, None
    while t < limite:
        t += PASSO
        for pid, (b, pos) in bots.items():
            r = z.retrato(pid, z._prox_evento)
            pos = list(r["jogador"]["pos"]) if silencio._dist(pos, r["jogador"]["pos"]) > 1.5 else pos
            pos, entradas = b.decidir(r, pos, t)
            bots[pid] = (b, pos)
            for e in [*entradas, {"tipo": "posicao", "x": pos[0], "z": pos[1]}]:
                z.aplicar(pid, e)
        z.avancar(t)
        if comecou is None and z.ele.estado == "combate":
            comecou = t
        if comecou is not None and (z.ele.estado == "ociosa" or not z.no_salao()):
            break
    return t - (comecou or t), antes - conta["vida"]


if __name__ == "__main__":
    n, pessoas = int(sys.argv[1]) if len(sys.argv) > 1 else 12, int(sys.argv[2]) if len(sys.argv) > 2 else 4
    medida = int(sys.argv[3]) if len(sys.argv) > 3 else None
    print(f"{pessoas} pessoas, {n} tentativas de cada")
    for atencao in (0.5, 0.85, 0.97):
        for fase in (1, 2, 3):
            x = [tentar(fase, pessoas, atencao, 100 + k, tamanho=medida) for k in range(n)]
            print(f"  atenção {atencao:.0%}, fase {fase}: aguenta {statistics.median(a for a, _ in x):5.0f} s, tira {statistics.median(b for _, b in x):7.0f} de vida, {statistics.median(b for _, b in x) / pessoas:5.0f} por pessoa ({statistics.median(b / max(a, 1) for a, b in x):4.1f} por s)")
