#!/usr/bin/env python3
"""Demo da Ferraria: forja por gestos, física simplificada e artesãos simulados.

Uso:  python3 demos/demo_ferraria.py [--seed N]
"""

from __future__ import annotations

import argparse
import json
import random
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ferraria import (APRENDIZ, MESTRE, NOVATO, RECEITAS, ErroDeForja,  # noqa: E402
                               SessaoDeForja, forjar, reproduzir)


def barras(perfil, alvo, largura=24):
    linhas = []
    for i, (p, a) in enumerate(zip(perfil, alvo)):
        n, m = round(p * largura), round(a * largura)
        barra = ["#" if k < n else " " for k in range(largura)]
        if m < largura:
            barra[m] = "|" if barra[m] == " " else "+"
        linhas.append(f"   zona {i} {''.join(barra)} {p:.2f} (alvo {a:.2f})")
    return "\n".join(linhas)


def titulo(t):
    print(f"\n{'=' * 70}\n{t}\n{'=' * 70}")


def sessao_narrada(seed):
    titulo("1) Uma faca de aço, forjada por um mestre — gesto a gesto")
    receita = RECEITAS["faca"]
    item, s = forjar(receita, "aco", MESTRE, random.Random(seed))
    resumo = {}
    for g in s.log:
        resumo[g["acao"]] = resumo.get(g["acao"], 0) + 1
    print("gestos feitos:", ", ".join(f"{k} x{v}" for k, v in resumo.items()))
    print("perfil final da peça (# = metal, | = alvo):")
    print(barras(s.perfil(), receita["perfil_alvo"]))
    print(f"\nResultado: {item.tier} (nota {item.score:.0f}) — dureza {item.dureza:.0f}, "
          f"tenacidade {item.tenacidade:.2f}, valor {item.valor:.0f} moedas")
    return item, s, receita


def comparacao(n=30):
    titulo(f"2) Habilidade x receita x material  (média de {n} forjas; entre () = peças trincadas)")
    print(f"{'receita':<14}{'material':<16}{'mestre':>14}{'aprendiz':>14}{'novato':>14}")
    for rid in ("ferradura", "faca", "espada_curta"):
        for mat in ("ferro_bruto", "ferro_refinado", "aco"):
            cel = []
            for art in (MESTRE, APRENDIZ, NOVATO):
                itens = [forjar(RECEITAS[rid], mat, art, random.Random(i))[0] for i in range(n)]
                cel.append(f"{st.mean(i.score for i in itens):5.1f} ({sum(i.trincou for i in itens):>2})")
            print(f"{rid:<14}{mat:<16}{cel[0]:>14}{cel[1]:>14}{cel[2]:>14}")
    print("\nLeitura: a habilidade separa os níveis em toda receita; o aço rende mais, mas")
    print("pune quem não domina a têmpera (trincas). Números são marcadores de calibração.")


def erros_classicos():
    titulo("3) Erros clássicos e o que o diagnóstico diz")
    faca = RECEITAS["faca"]

    def mostrar(nome, s):
        item = s.finalizar()
        print(f"\n- {nome}: {item.tier} (nota {item.score:.0f}) — etapa crítica: {item.etapa_critica()}")
        for d in item.defeitos[:3]:
            print(f"    [{d['etapa']}] {d['mensagem']}")

    s = SessaoDeForja(faca, "aco")
    s.aquecer(120, fole=1.0)
    s.normalizar()
    mostrar("fogo forte demais (queimou o ferro)", s)

    s = SessaoDeForja(faca, "aco")
    s.aquecer(60, fole=0.6)
    s.esperar(40)
    for _ in range(8):
        s.martelar(0.5, 0.8)
    s.normalizar()
    mostrar("martelou a peça fria", s)

    s = SessaoDeForja(faca, "aco")
    s.espessura = [1.0, 1.0, 0.9, 0.6, 0.4, 0.25, 0.2, 0.15]
    s.T = 870.0
    s.temperar("agua")
    mostrar("aço desigual direto na água", s)

    s = SessaoDeForja(faca, "aco")
    s.espessura = list(faca["perfil_alvo"])
    s.T = 700.0
    s.temperar("oleo")
    mostrar("temperou antes da temperatura crítica", s)


def contrato_vr(seed):
    titulo("4) Contrato com o cliente (VR): o servidor reproduz o log de gestos")
    receita = RECEITAS["espada_curta"]
    item, s = forjar(receita, "aco", MESTRE, random.Random(seed))
    log = json.loads(json.dumps(s.log))
    print(f"cliente enviou {len(log)} gestos; exemplo: {log[0]} ... {log[-1]}")
    refeito = reproduzir(receita, "aco", log).finalizar()
    print(f"servidor recalculou: nota {refeito.score:.1f} — idêntico ao original: {refeito == item}")
    adulterado = log + [{"acao": "definir_nota", "valor": 100}]
    try:
        reproduzir(receita, "aco", adulterado)
    except ErroDeForja as e:
        print(f"gesto inventado recusado: {e}")
    print("O cliente só manda gestos (posição, força, tempo); a nota sai sempre da física do servidor.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args()
    sessao_narrada(a.seed)
    comparacao()
    erros_classicos()
    contrato_vr(a.seed)


if __name__ == "__main__":
    main()
