"""Simulação longa: fotografia a cada ano simulado (360 dias), para ver a curva de progressão e o topo do jogo.

Uso: python3 estudos/revisao_longa.py <anos> <semente> [<semente> ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import json
import statistics as st
import sys
from collections import Counter

from cardinal.ciclo import Ciclo

ANO = 360


def foto(c: Ciclo, ini: int) -> dict:
    janela = [x for x in c.expedicoes[ini:]]
    z = Counter(x.zona for x in janela)
    m = Counter(x.zona for x in janela if x.morreu)
    classes = Counter()
    for p in c.personagens.values():
        for slot in ("combate", "profissao", "legado"):
            r = c.classes.raridade_da_classe(p, slot)
            if r:
                classes[f"{slot}:{r}"] += 1
    niveis = [max(p.niveis.values(), default=1) for p in c.personagens.values()]
    return {
        "dia": c.dia, "expedicoes": dict(z),
        "morte": {k: round(m[k] / z[k], 2) for k in z},
        "classes": dict(sorted(classes.items())),
        "nivel_medio": round(st.mean(niveis), 2), "nivel_max": max(niveis),
        "hibridos": c.hibridos_aceitos,
        "missoes": c.missoes.estatisticas()["por_estado"],
        "estouros": dict(Counter(e.tipo for e in c.estouro.historico)),
        "mutacoes": dict(Counter(e.tipo for e in c.mutacao.historico)),
        "feitos": len(c.feitos.todos()),
        "desgastes": c.desgastes, "reparo_no_mundo": c.moedas_de_reparo, "reparo_em_oficinas": c.moedas_de_reparo_em_oficinas,
        "vendas_nao_feitas": c.vendas_nao_feitas,
    }


if __name__ == "__main__":
    anos, sementes = int(sys.argv[1]), [int(s) for s in sys.argv[2:]]
    for s in sementes:
        c = Ciclo(seed=s, ferraria=True)
        for a in range(anos):
            ini = len(c.expedicoes)
            c.rodar(ANO)
            print(json.dumps({"seed": s, "ano": a + 1, **foto(c, ini)}, ensure_ascii=False), flush=True)
