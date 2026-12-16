#!/usr/bin/env python3
"""Demo: duas árvores, linhagens híbridas, habilidades de ofício e caça livre.

Uso:  python3 demos/demo_linhagens.py [--seed N] [--dias N]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo  # noqa: E402
from cardinal.classes import CLASSES_INICIAIS, RegistroDeClasses  # noqa: E402
from cardinal.combate import Arma, poder_do_personagem  # noqa: E402
from cardinal.habilidades import HABILIDADES  # noqa: E402

REG = RegistroDeClasses(CLASSES_INICIAIS)


def titulo(t):
    print(f"\n{'=' * 72}\n{t}\n{'=' * 72}")


def pers(prof, comb, legado=None, arma=None, calor=0.0):
    p = REG.criar_personagem("x", "guerreiro_normal", profissao_inicial="ferreiro_normal")
    p.classes["profissao"], p.classes["combate"] = prof, comb
    if legado:
        p.classes["legado"] = legado
    p.arma, p.calor = arma, calor
    return p


def poder():
    titulo("1) O ferreiro que luta: o poder vem da própria obra")
    casos = [
        ("Guerreiro épico, arma comum", pers("ferreiro_normal", "guerreiro_epica")),
        ("Ferreiro épico sem arma própria", pers("ferreiro_epica", "guerreiro_normal")),
        ("Ferreiro épico + arma rara própria + calor", pers("ferreiro_epica", "guerreiro_normal",
                                                           arma=Arma("rara", 90, True), calor=100)),
        ("Forjador de Guerra, sem arma própria", pers("ferreiro_epica", "guerreiro_rara", "forjador_de_guerra_epica",
                                                      calor=100)),
        ("Forjador de Guerra, arma rara própria + calor", pers("ferreiro_epica", "guerreiro_rara",
                                                              "forjador_de_guerra_epica", Arma("rara", 90, True), 100)),
    ]
    for nome, p in casos:
        pot, usadas = poder_do_personagem(REG, p, precisao=0.9)
        print(f"  {nome:<48} poder {pot:5.1f}   habilidades: {', '.join(HABILIDADES[h].nome for h in usadas) or '-'}")
    print("\n  No combate puro o especialista vence. A linhagem só passa dele usando a própria obra e o calor")
    print("  da forja (que esfria 15% por dia, então não dá para estocar).")


def mundo(seed, dias):
    titulo(f"2) {dias} dias: caça livre, classes evoluindo e linhagens surgindo")
    c = Ciclo(seed=seed, ferraria=True).rodar(dias)
    ex = c.expedicoes
    print(f"  Expedições: {len(ex)}  (mortes em {100 * sum(e.morreu for e in ex) / len(ex):.0f}%, "
          f"chefes abatidos {sum(e.chefe_abatido for e in ex)})")
    print("  Classes de combate:   ", dict(c.distribuicao_de_classes("combate")))
    print("  Classes de profissão: ", dict(c.distribuicao_de_classes("profissao")))
    print("  Linhagens:            ", dict(c.distribuicao_de_classes("legado")))
    print(f"  Guilda: {c.vendas_nao_feitas} drops não vendidos por falta de orçamento diário "
          f"({c.c.orcamento_diario_guilda_cacada} moedas).")
    print("  Campo aberto agora:", {k: round(v) for k, v in c.aberto.atual.items()})
    print("\n  Marcos (sem nomes):")
    for e in c.cronica:
        if e["tipo"] == "classe" and e.get("relevante"):
            print(f"   dia {e['dia']:>3}  {e['texto']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--dias", type=int, default=360)
    a = ap.parse_args()
    poder()
    mundo(a.seed, a.dias)


if __name__ == "__main__":
    main()
