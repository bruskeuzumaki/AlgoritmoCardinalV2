#!/usr/bin/env python3
"""Demo: classes secretas, raridade, drops por sorte e a Guilda comprando materiais.

Uso:  python3 demos/demo_classes.py [--seed N] [--dias N]
"""

from __future__ import annotations

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.bestiario import rolar_raridade  # noqa: E402
from cardinal.ciclo import Ciclo  # noqa: E402
from cardinal.classes import CLASSES_INICIAIS, RegistroDeClasses  # noqa: E402
from cardinal.equipamento import classificar, raridade_possivel  # noqa: E402
from cardinal.raridade import RARIDADES  # noqa: E402


def titulo(t):
    print(f"\n{'=' * 72}\n{t}\n{'=' * 72}")


def segredo():
    titulo("1) O segredo: o jogador só vê o que já conquistou")
    reg = RegistroDeClasses(CLASSES_INICIAIS)
    p = reg.criar_personagem("Ana", "guerreiro_normal", profissao_inicial="ferreiro_normal")
    print("  O que Ana pode ver da classe lendária:", reg.descricao_publica("ferreiro_lendaria"))
    try:
        reg.definicao_completa("ferreiro_lendaria", "Ana")
    except PermissionError as e:
        print(f"  Ana tenta ler as condições: recusado ({e})")
    print("  Só designers leem as condições; o Cardinal nem recebe este catálogo.")
    p.registrar("pecas_trincadas", 16)
    p.registrar("forjou_q_boa", 12)
    reg.avaliar(p, 1)
    print(f"\n  Ana forja 12 peças boas, mas trinca 16 delas: classe atual '{p.classes['profissao']}'.")
    p.registrar("forjou_q_rara", 20)
    p.registrar("entregas_guilda", 25)
    reg.avaliar(p, 2)
    print(f"  Depois cumpre o resto da linha, e continua '{p.classes['profissao']}': "
          f"a limitação foi violada e a classe se perdeu nesse personagem.")
    print(f"  Classes perdidas (só o servidor sabe): {sorted(p.perdidas)}")


def sorte():
    titulo("2) Sorte: o único fator da raridade de um drop (teto do monstro: épica)")
    print(f"  {'sorte':>6}" + "".join(f"{r:>10}" for r in RARIDADES[:4]))
    for s in (0, 25, 50, 100):
        rng = random.Random(1)
        cont = Counter(rolar_raridade(s, "epica", rng) for _ in range(20000))
        print(f"  {s:>6}" + "".join(f"{cont[r] / 200:>9.1f}%" for r in RARIDADES[:4]))
    print("  (a sorte não muda se o monstro solta algo, nem quanto: só a raridade)")


def regra_de_forja():
    titulo("3) Raridade = menor entre a classe do ferreiro e o material")
    print(f"  {'classe':<10}{'metal':<16}{'núcleo':<10}-> raridade possível")
    for teto, metal, nucleo in (("normal", "aco", "lendaria"), ("incomum", "aco", None),
                                 ("rara", "aco", "rara"), ("epica", "aco", "lendaria"),
                                 ("lendaria", "aco", "lendaria")):
        print(f"  {teto:<10}{metal:<16}{str(nucleo):<10}-> {raridade_possivel(metal, teto, nucleo)}")
    print("  Lendário só sai de classe lendária E de núcleo lendário. Habilidade não compra raridade.")


def mundo(seed, dias):
    titulo(f"4) {dias} dias: classes evoluindo, caçadas e núcleos")
    c = Ciclo(seed=seed, ferraria=True).rodar(dias)
    print("  Classes de profissão:", dict(c.distribuicao_de_classes()))
    print("  Classes de combate:  ", dict(c.distribuicao_de_classes("combate")))
    print("  Equipamentos forjados por raridade:", dict(Counter(e.raridade for e in c.equipamentos)))
    print("  Núcleos comprados da Guilda pelas oficinas:", dict(Counter(c.nucleos_usados)) or "nenhum")
    print(f"  Guilda: pagou {c.armazem.gasto_em_compras} moedas por materiais e vendeu {c.armazem.recebido_em_vendas}"
          f" (a margem sai do mundo).")
    cacadas = Counter(p.estado for p in c.guilda.pedidos if p.coleta)
    print("  Caçadas:", dict(cacadas))
    print("\n  Marcos (sem nomes de jogadores):")
    for e in c.cronica:
        if e["tipo"] in ("classe", "drop") and e.get("relevante"):
            print(f"   dia {e['dia']:>3}  {e['texto']}")
    melhor = max(c.equipamentos, key=lambda q: (RARIDADES.index(q.raridade), q.item.score))
    print(f"\n  Melhor peça: {melhor.nome_completo}, valor {melhor.valor} moedas")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--dias", type=int, default=360)
    a = ap.parse_args()
    segredo()
    sorte()
    regra_de_forja()
    mundo(a.seed, a.dias)


if __name__ == "__main__":
    main()
