"""Estudo "e se": o que acontece quando muitos jogadores têm a classe de combate lendária?

Injeta uma coorte lendária no dia 0 (fração `f` dos 60 jogadores) e roda o mundo. A coorte mantém a classe
mesmo com muitas mortes (assunção do estudo: eles já sabem preservá-la), para medir o EFEITO no mundo, não a
dificuldade de conseguir a classe. Compara com o mundo sem lendários (f=0) na mesma semente.

Uso: python3 estudos/estudo_lendarios.py <dias> <semente> [<fração> ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import json
import random
import statistics as st
import sys
from collections import Counter

from cardinal.ciclo import Ciclo
from cardinal.combate import poder_base
from cardinal.progressao import perfil_de_combate


def gini(xs: list[float]) -> float:
    xs = sorted(xs)
    n, s = len(xs), sum(xs)
    if n == 0 or s == 0:
        return 0.0
    return sum((2 * i - n + 1) * x for i, x in enumerate(xs)) / (n * s)


def rodar(dias: int, seed: int, f: float) -> dict:
    c = Ciclo(seed=seed, ferraria=True)
    ids = sorted(c.personagens)
    coorte = set(random.Random(99).sample(ids, round(f * len(ids))))
    for jid in coorte:
        p = c.personagens[jid]
        antiga = p.classes.get("combate")
        if antiga:
            c.classes.portadores[antiga] = c.classes.portadores.get(antiga, 1) - 1
        p.classes["combate"], p.niveis["combate"], p.xp["combate"] = "guerreiro_lendaria", 1, 0.0
        c.classes.portadores["guerreiro_lendaria"] = c.classes.portadores.get("guerreiro_lendaria", 0) + 1
    for _ in range(dias // 30):
        c.rodar(30)
        for jid in coorte:   # assunção do estudo: a coorte não perde a classe pelas mortes
            c.personagens[jid].contadores["mortes"] = 0.0
            c.personagens[jid].perdidas.discard("guerreiro_lendaria")
    poderes = sorted(poder_base(*perfil_de_combate(c.classes, p)[:1], p.arma, *perfil_de_combate(c.classes, p)[1:])
                     for p in c.personagens.values())
    elite = [x for x in c.expedicoes if x.zona in ("ruinas_antigas", "abismo_da_forja")]
    todas = [x for x in c.expedicoes]
    moedas = [c.registro.saldo(j) for j in ids]
    return {
        "f": f, "coorte": len(coorte),
        "poder_mediano": round(st.median(poderes), 2), "poder_topo10": round(st.mean(poderes[-6:]), 2),
        "razao_topo_mediana": round(st.mean(poderes[-6:]) / st.median(poderes), 2),
        "morte_elite": round(sum(x.morreu for x in elite) / max(1, len(elite)), 3),
        "morte_geral": round(sum(x.morreu for x in todas) / max(1, len(todas)), 3),
        "expedicoes_elite": len(elite),
        "chefes_abatidos": sum(1 for x in todas if x.chefe_abatido),
        "estouros": dict(Counter(e.tipo for e in c.estouro.historico)),
        "mutacoes": dict(Counter(e.tipo for e in c.mutacao.historico)),
        "feitos": len(c.feitos.todos()),
        "gini_moedas": round(gini([float(m) for m in moedas]), 3),
        "compras_mercado": c.compras, "vendas_nao_feitas": c.vendas_nao_feitas,
        "reparo_no_mundo": c.moedas_de_reparo, "reparo_em_oficinas": c.moedas_de_reparo_em_oficinas,
        "lendarios_no_fim": sum(1 for p in c.personagens.values() if p.classes.get("combate") == "guerreiro_lendaria"),
    }


if __name__ == "__main__":
    dias, seed = int(sys.argv[1]), int(sys.argv[2])
    for f in [float(x) for x in sys.argv[3:]] or [0.0, 0.05, 0.15, 0.30]:
        print(json.dumps({"seed": seed, **rodar(dias, seed, f)}, ensure_ascii=False), flush=True)
