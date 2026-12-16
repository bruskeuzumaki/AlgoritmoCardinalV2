"""Revisão do mundo: roda várias sementes e resume os números principais (calibração provisória)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import statistics as st
import sys
from collections import Counter

from cardinal.ciclo import Ciclo
from cardinal.raridade import RARIDADES

DIAS = 360


def medir(seed: int) -> dict:
    c = Ciclo(seed=seed, ferraria=True).rodar(DIAS)
    e = c.expedicoes
    zonas = Counter(x.zona for x in e)
    mortes = Counter(x.zona for x in e if x.morreu)
    classes = Counter()
    for p in c.personagens.values():
        for slot, cid in p.classes.items():
            classes[c.classes._def(cid).raridade] += 1
    niveis = [max(p.niveis.values(), default=1) for p in c.personagens.values()]
    ms = c.missoes.estatisticas()
    return {
        "seed": seed,
        "exp": dict(zonas),
        "morte": {z: round(mortes[z] / zonas[z], 2) for z in zonas},
        "classes": dict(classes),
        "nivel_medio": round(st.mean(niveis), 2), "nivel_max": max(niveis),
        "missoes": ms["por_estado"], "vias": ms["vias"], "desavencas": len(c.desavencas.todas),
        "estouros": Counter(x.tipo for x in c.estouro.historico),
        "mutacoes": Counter(x.tipo for x in c.mutacao.historico),
        "feitos": len(c.feitos.todos()),
        "hibridos": c.hibridos_aceitos if isinstance(c.hibridos_aceitos, int) else len(c.hibridos_aceitos),
        "propostas": Counter(c.admin.proposta(i).estado for i in range(1, 400) if c.admin.proposta(i)),
        "pago_no_chamado": c.pago_no_chamado,
        "vendas_nao_feitas": c.vendas_nao_feitas, "vendas_perdidas": c.vendas_perdidas,
        "mochilas_no_fim": sum(len(m) for m in c.saque_pendente.values()),
        "mares": Counter(e.zona for e in c.mare.historico if e.tipo == "mare"), "reanimacoes": c.reanimacoes, "pago_na_mare": c.pago_na_mare,
        "reparos": {"oficinas": c.reparos_em_oficinas, "moedas_oficinas": c.moedas_de_reparo_em_oficinas,
                    "mundo": c.reparos_no_mundo, "moedas_mundo": c.moedas_de_reparo, "desgastes": c.desgastes},
    }


if __name__ == "__main__":
    for s in (int(x) for x in sys.argv[1:]) or (3, 7, 11):
        print(medir(s))
