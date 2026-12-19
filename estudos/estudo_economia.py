"""Estudo da economia: massa de moedas, fontes e sumidouros, e concentração, ano a ano.

Uso: python3 estudos/estudo_economia.py <anos> <semente> [<semente> ...]
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import json
import statistics as st
import sys

from cardinal.ciclo import Ciclo

ANO = 360


def gini(xs: list[float]) -> float:
    xs = sorted(xs)
    n, s = len(xs), sum(xs)
    return 0.0 if not s else sum((2 * i - n + 1) * x for i, x in enumerate(xs)) / (n * s)


def foto(c: Ciclo, anterior: dict) -> dict:
    carteiras = [c.registro.saldo(j.id) for j in c.jogadores]
    cofres = sum(o.cofre for o in c.registro.oficinas.values())
    massa = sum(carteiras) + cofres
    fontes = c.armazem.gasto_em_compras + c.pago_no_chamado + c.pago_na_mare
    sumidouros = c.moedas_de_reparo + c.mercado.imposto_total + c.moedas_de_multas + c.moedas_de_manutencao + c.moedas_de_treino + c.imoveis.moedas_de_compra + c.imoveis.moedas_de_manutencao + c.moedas_de_mecenato_taxa + c.mundo.leilao.get("imposto", 0)
    ordenadas = sorted(carteiras, reverse=True)
    f = {"dia": c.dia, "massa": massa, "mediana": int(st.median(carteiras)), "media": int(st.mean(carteiras)),
         "gini": round(gini(carteiras), 2), "top10_share": round(sum(ordenadas[:6]) / max(1, sum(carteiras)), 2),
         "cofres": cofres, "fontes_acum": fontes, "sumidouros_acum": sumidouros,
         "reparo_em_oficinas_acum": c.moedas_de_reparo_em_oficinas,
         "encomendas_acum": c.registro.pago_em_encomendas, "sucata_acum": c.mercado.sucata_paga, "vendas_da_guilda_acum": c.armazem.recebido_em_vendas,
         "treino_acum": c.moedas_de_treino, "imoveis_compra_acum": c.imoveis.moedas_de_compra, "imoveis_manut_acum": c.imoveis.moedas_de_manutencao,
         "com_imovel": sum(1 for n in c.imoveis.nivel.values() if n), "mansoes": sum(1 for n in c.imoveis.nivel.values() if n == 3), "solares": sum(1 for n in c.imoveis.nivel.values() if n == 4), "hospedes": sum(len(v) for v in c.imoveis.hospedes.values()), "mecenato_pago": c.recompensas_de_mecenato, "mecenato_taxa": c.moedas_de_mecenato_taxa,
         "pedidos_acum": c.moedas_de_pedidos, "missoes_acum": c.moedas_de_missoes, "coleta_acum": c.moedas_de_coleta,
         "caca_acum": c.armazem.gasto_em_compras - c.moedas_de_coleta,
         "leilao_vendas_acum": c.vendas_no_leilao, "leilao_compras_acum": c.compras_no_leilao, "leilao_imposto_acum": c.mundo.leilao.get("imposto", 0),
         "leilao_lotes_abertos": len(c.mundo.leilao.get("lotes", [])), "mercado_antigo_vendas_acum": len(c.mercado.vendas)}
    f["fontes_ano"] = fontes - anterior.get("fontes_acum", 0)
    f["sumidouros_ano"] = sumidouros - anterior.get("sumidouros_acum", 0)
    f["razao_sumidouro_fonte"] = round(f["sumidouros_ano"] / f["fontes_ano"], 3) if f["fontes_ano"] else None
    return f


if __name__ == "__main__":
    LEILOEIROS = 0
    if "--leiloeiros" in sys.argv:
        i = sys.argv.index("--leiloeiros")
        LEILOEIROS = int(sys.argv[i + 1])
        del sys.argv[i:i + 2]
    anos, sementes = int(sys.argv[1]), [int(s) for s in sys.argv[2:]]
    for s in sementes:
        c = Ciclo(seed=s, ferraria=True, leiloeiros=LEILOEIROS)
        ant: dict = {}
        for a in range(anos):
            c.rodar(ANO)
            ant = foto(c, ant)
            print(json.dumps({"seed": s, "ano": a + 1, **ant}, ensure_ascii=False), flush=True)
