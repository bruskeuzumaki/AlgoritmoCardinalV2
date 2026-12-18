"""Quanto pesa a luta do fundo da pedreira: grupos de mentira, com mais ou menos atenção às regras, tentam várias vezes.

Uso: python3 estudos/guardiao.py [tentativas] [pessoas]
A luta é medida para esse tanto de gente, e nunca para menos de 10. Um terceiro número
muda isso: python3 estudos/guardiao.py 6 4 4 é um ensaio de quatro. Com --inteira no fim, a luta toda, do começo ao fim.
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

QUEM = ("guerreiro", "sacerdotisa", "mago", "cacador", "guardiao", "guerreiro", "sacerdotisa", "mago", "cacador", "ferreiro")      # um assalto variado
SEM_FIM = 1_000_000.0                # por lugar: vida que não acaba, para medir uma fase de cada vez


def combatente(preset):
    p = PRESETS[preset]
    return Combatente(preset, poder_base(p["classe"], p["arma"], p["nivel"]), tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], p["calor"], preset)


DA_PARA_SAIR = ("mao", "impeto", "pedra", "eco", "pedido", "grito")      # o que avisa antes de cair: quem conhece a luta não está lá


def saber_sair(z, pericia, rng):
    """Os companheiros são desajeitados. `pericia` é a parte dos golpes avisados de que uma pessoa treinada teria saído."""
    de_verdade = z._acertar
    z._acertar = lambda c, j, f, tipo: None if tipo in DA_PARA_SAIR and rng.random() < pericia else de_verdade(c, j, f, tipo)


def tentar(fase, pessoas, atencao, semente, limite=600.0, tamanho=None, por_lugar=SEM_FIM, pericia=0.0):
    """(segundos de luta, vida tirada, parte que restava). Com `por_lugar` a luta tem fim, e a parte que resta diz até onde se chegou."""
    tirado = [0.0]
    resta = []
    z = silencio.Silencio(semente, {"fim": "", "ensaio": tamanho or max(10, pessoas), "comeco": fase}, lambda p, v: tirado.__setitem__(0, tirado[0] + v), lambda p, e: {},
                          grupo_de=lambda p: "g", ao_chegar_a=lambda r, acabou: resta.append(r), por_lugar=por_lugar)
    rng = random.Random(semente)
    saber_sair(z, pericia, random.Random(semente + 1))
    bots = {}
    for i in range(pessoas):
        cb = combatente(QUEM[i % len(QUEM)])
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
        if comecou is not None and (z.vencida or z.ele.estado == "ociosa" or not z.no_salao()):
            break
    return t - (comecou or t), tirado[0], 0.0 if z.vencida else min([z.vida / z.vida_total, *resta])


if __name__ == "__main__":
    n, pessoas = int(sys.argv[1]) if len(sys.argv) > 1 else 12, int(sys.argv[2]) if len(sys.argv) > 2 else 4
    medida = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else None
    print(f"{pessoas} pessoas, {n} tentativas de cada")
    if "--inteira" in sys.argv:
        for pericia in (0.0, 0.5, 0.7, 0.8, 0.9, 0.97):
            x = [tentar(1, pessoas, 0.97, 100 + k, 1800.0, medida, silencio.VIDA_POR_LUGAR, pericia) for k in range(n)]
            print(f"  sai de {pericia:.0%} dos golpes: vence {sum(r == 0 for _, _, r in x)} de {n}; resta {statistics.median(r for _, _, r in x):.0%} dele, no meio; {statistics.median(a for a, _, _ in x):.0f} s")
        raise SystemExit
    for atencao in (0.5, 0.85, 0.97):
        for fase in (1, 2, 3):
            x = [tentar(fase, pessoas, atencao, 100 + k, tamanho=medida) for k in range(n)]
            print(f"  atenção {atencao:.0%}, fase {fase}: aguenta {statistics.median(a for a, _, _ in x):5.0f} s, tira {statistics.median(b for _, b, _ in x):7.0f} de vida, {statistics.median(b for _, b, _ in x) / pessoas:5.0f} por pessoa ({statistics.median(b / max(a, 1) for a, b, _ in x):4.1f} por s)")
