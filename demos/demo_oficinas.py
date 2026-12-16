#!/usr/bin/env python3
"""Demo das Oficinas: jogadores forjam juntos, criam a própria oficina e abastecem o mundo.

Uso:  python3 demos/demo_oficinas.py [--seed N] [--dias N]
"""

from __future__ import annotations

import argparse
import copy
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo  # noqa: E402
from cardinal.constituicao import CONSTITUICAO as C  # noqa: E402
from cardinal.ferraria import (APRENDIZ, MESTRE, RECEITAS, ErroDeForja, SessaoEmEquipe,  # noqa: E402
                               forjar_em_equipe)
from cardinal.oficinas import ErroDeOficina, RegistroDeOficinas  # noqa: E402


def titulo(t):
    print(f"\n{'=' * 72}\n{t}\n{'=' * 72}")


def regras_da_oficina():
    titulo("1) Criar, entrar e as regras que ninguém passa")
    r = RegistroDeOficinas()
    r.creditar("Ana", 200)
    r.creditar("Bia", 50)

    def tenta(descricao, f):
        try:
            res = f()
            print(f"  ok     {descricao}")
            return res
        except ErroDeOficina as e:
            print(f"  RECUSA {descricao}: {e}")

    o = tenta("Ana cria a 'Forja da Ana'", lambda: r.criar("Ana", "Forja da Ana", 1))
    tenta("Bia tenta criar outra (não tem moedas)", lambda: r.criar("Bia", "Forja da Bia", 1))
    tenta("Bia entra na forja da Ana", lambda: r.entrar("Bia", o.id, 2))
    tenta("Ana cobra 60% de taxa", lambda: r.definir_taxa("Ana", 0.6))
    tenta("Ana cobra 20% de taxa", lambda: r.definir_taxa("Ana", 0.2))
    tenta("Bia tenta mudar a taxa", lambda: r.definir_taxa("Bia", 0.0))
    print(f"  Materiais liberados: {r.materiais(o)}  (reputação {o.reputacao:.0f}; refinado exige "
          f"{C.reputacao_para_refinado:.0f}, aço exige {C.reputacao_para_aco:.0f})")


def equipe(seed):
    titulo("2) Uma espada forjada por duas pessoas (mestre + aprendiz)")
    membros = {"Aldric (mestre)": MESTRE, "Lia (aprendiz)": APRENDIZ}
    item, _, cred = forjar_em_equipe(RECEITAS["espada_curta"], "aco", membros, random.Random(seed))
    solo, _, _ = forjar_em_equipe(RECEITAS["espada_curta"], "aco", {"Lia (aprendiz)": APRENDIZ}, random.Random(seed))
    print(f"  Lia sozinha:       {solo.tier} (nota {solo.score:.0f}){' — trincou' if solo.trincou else ''}")
    print(f"  Aldric + Lia:      {item.tier} (nota {item.score:.0f})")
    print("  Crédito pelo trabalho: " + ", ".join(f"{k} {v:.0%}" for k, v in cred.items()))

    r = RegistroDeOficinas()
    r.creditar("Aldric", 300)
    o = r.criar("Aldric", "Forja de Aldric", 1)
    r.entrar("Lia", o.id, 2)
    r.definir_taxa("Aldric", 0.15)
    from cardinal.modelos import Pedido
    p = Pedido(1, 1, "demanda_equipamento", "modelo:encomenda_espadas", 1, "Capitã Verra", "ordem_do_martelo",
               [], 150, {}, 0, 5, "", exigencia={"receita": "espada_curta", "qualidade_minima": 58})
    motivo = r.avaliar_entrega(p, item, "espada_curta")
    if motivo:
        print(f"  Entrega recusada: {motivo}")
        return
    pag = r.pagar(o, p, item, {"Aldric": cred["Aldric (mestre)"], "Lia": cred["Lia (aprendiz)"]})
    print(f"  Encomenda paga: {pag['total']} moedas = taxa da oficina {pag['taxa']} + "
          f"Aldric {pag['partes']['Aldric']} + Lia {pag['partes']['Lia']}")


def mao_na_massa():
    titulo("3) Dois jogadores reais forjando a mesma peça (gestos com autor)")
    s = SessaoEmEquipe(RECEITAS["faca"], "aco", ["Aldric", "Lia"])
    s.gesto("Lia", "aquecer", segundos=40, fole=0.65)
    for _ in range(8):
        s.gesto("Aldric", "martelar", posicao=0.5, forca=0.7)
        s.gesto("Aldric", "aquecer", segundos=3, fole=0.65)
    try:
        s.gesto("Intruso", "martelar", posicao=0.5, forca=1.0)
    except ErroDeForja as e:
        print(f"  gesto de estranho recusado: {e}")
    item, cred = s.finalizar()
    print(f"  Peça sem têmpera: {item.tier} (nota {item.score:.0f}); crédito: "
          + ", ".join(f"{k} {v:.0%}" for k, v in cred.items()))
    print("  (a passagem da peça entre as duas pessoas custa segundos, e a peça esfria)")


def barra(valores, largura=50):
    topo = max(valores) or 1
    return "".join("▁▂▃▄▅▆▇█"[min(7, int(v / topo * 7.99))] for v in valores[:largura])


def mundo(seed, dias):
    titulo(f"4) {dias} dias na Vila Piloto com a ferraria ligada ao mundo")
    c = Ciclo(seed=seed, ferraria=True).rodar(dias)
    reg = c.registro
    print("  arsenal (a cada 3 dias):", barra([s["arsenal"] for s in c.serie][::3]))
    print("  ferro   (a cada 3 dias):", barra([s["ferro"] for s in c.serie][::3]))
    print("\n  Eventos de destaque:")
    for e in c.cronica:
        if e["tipo"] in ("oficina", "rumor", "consequencia") and e.get("relevante", True):
            print(f"   dia {e['dia']:>3}  {e['texto'][:100]}")
    print("\n  Oficinas no fim:")
    for o in reg.oficinas.values():
        print(f"   {o.nome:<24} membros {len(o.membros):>2}  entregas {o.entregas:>3}  "
              f"reputação {o.reputacao:>5.0f}  materiais {','.join(m.replace('ferro_', '') for m in reg.materiais(o))}")
    falhas = sum(1 for p in c.guilda.pedidos if p.exigencia and p.estado in ("falhou", "expirou_visto_e_recusado"))
    total = sum(1 for p in c.guilda.pedidos if p.exigencia)
    print(f"\n  Encomendas: {total} emitidas, {sum(o.entregas for o in reg.oficinas.values())} entregues, "
          f"{falhas} falharam de verdade; {c.sem_ferro_dias} tentativas barradas por falta de ferro.")


def mínimo_impossivel(seed):
    titulo("5) Automelhoria: o Cardinal percebe que o mínimo de qualidade está alto demais")
    c = Ciclo(seed=seed, ferraria=True, n_jogadores=80)
    for k in ("modelo:encomenda_espadas", "modelo:encomenda_facas", "modelo:encomenda_ferraduras"):
        d = copy.deepcopy(c.catalogo.atual(k))
        d["exigencia"]["qualidade_minima"] = 82
        c.catalogo.publicar(k, d, autor="designers", motivo="teste: mínimo exigente", dia=0)
    c.rodar(90)
    for p in c.admin.propostas.values():
        if p.diffs[0]["caminho"] == ["exigencia", "qualidade_minima"]:
            ev = p.evidencia
            print(f"  dia {p.criada_em}: {p.motivo}")
            print(f"     evidência: {ev['concluidas']}/{ev['tentativas']} entregas, IC95 {ev['ic95_conclusao']}, "
                  f"etapa que mais falha: {ev['etapa_que_mais_falha']}; risco {p.risco}; estado {p.estado}")
    print(f"  Enquanto isso o arsenal da vila ficou em {c.mundo.recursos['arsenal']:.0f} e a Ordem em "
          f"{c.mundo.faccoes['ordem_do_martelo'].influencia:.0f}.")
    print(f"  Limites da Constituição: o Cardinal nunca baixa o mínimo de {C.qualidade_minima_piso} "
          f"(arma fraca mata), e quem decide é o Admin.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--dias", type=int, default=120)
    a = ap.parse_args()
    regras_da_oficina()
    equipe(a.seed)
    mao_na_massa()
    mundo(a.seed, a.dias)
    mínimo_impossivel(a.seed)


if __name__ == "__main__":
    main()
