#!/usr/bin/env python3
"""Demo do Algoritmo Cardinal: roda o ciclo completo da Vila Piloto.

Uso:
    python3 demos/demo.py                    # seed 7, 120 dias
    python3 demos/demo.py --seed 3 --dias 90
    python3 demos/demo.py --completo         # crônica inteira, sem filtrar

Gera em saida/: cronica.md, serie.csv, propostas.json, auditoria.json,
catalogo_historico.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.ciclo import Ciclo  # noqa: E402
from cardinal.modelos import Proposta  # noqa: E402
from cardinal.privacidade import PerfilJogador, conferir_compartilhamento  # noqa: E402

SAIDA = Path(__file__).resolve().parents[1] / "saida"
ROTINA = {"pedido", "necessidade", "cumprido"}
BLOCOS = "▁▂▃▄▅▆▇█"


def spark(valores: list[float], lo: float, hi: float) -> str:
    def b(v: float) -> str:
        i = int((v - lo) / (hi - lo + 1e-9) * (len(BLOCOS) - 1))
        return BLOCOS[max(0, min(len(BLOCOS) - 1, i))]
    return "".join(b(v) for v in valores)


def titulo(txt: str) -> None:
    print(f"\n{'=' * 78}\n{txt}\n{'=' * 78}")


def fabricar(ciclo: Ciclo, alvo_tipo: str, chave: str, diffs: list[dict], motivo: str,
             risco: str, versao_base: int | None = None) -> Proposta:
    return Proposta(
        id=900 + len(ciclo.admin.propostas), criada_em=ciclo.dia, alvo_tipo=alvo_tipo,
        alvo_chave=chave,
        versao_base=ciclo.catalogo.versao(chave) if versao_base is None else versao_base,
        diffs=diffs, motivo=motivo, evidencia={"origem": "demo de guard-rails"},
        simulacao={"metodo": "n/a"}, risco_declarado=risco, risco=risco)


def parte_ciclo(ciclo: Ciclo, completo: bool) -> None:
    titulo(f"PARTE 1 - O ciclo completo ({ciclo.dia} dias, {len(ciclo.jogadores)} testadores)")
    for e in ciclo.cronica:
        if completo or e["tipo"] not in ROTINA or e.get("relevante"):
            print(f"  dia {e['dia']:3d}  [{e['tipo']:<12}] {e['texto']}")
    ferro = [s["ferro"] for s in ciclo.serie][::3]
    seita = [s["seita"] for s in ciclo.serie][::3]
    ordem = [s["ordem"] for s in ciclo.serie][::3]
    print("\n  Trajetória (1 caractere = 3 dias)")
    print(f"    ferro  {spark(ferro, 0, 80)}  (0 a 80)")
    print(f"    ordem  {spark(ordem, 10, 90)}  (10 a 90)")
    print(f"    seita  {spark(seita, 10, 90)}  (10 a 90)")
    estados = Counter(p.estado for p in ciclo.guilda.pedidos)
    print(f"\n  Pedidos por estado final: {dict(estados)}")
    print("  (expirou_sem_ser_visto não conta como falha dos jogadores; "
          "falhou e expirou_visto_e_recusado contam)")
    props = Counter(p.estado for p in ciclo.admin.propostas.values())
    print(f"  Propostas: {dict(props) or 'nenhuma'}")
    print(f"  Auditoria íntegra: {ciclo.auditoria.verificar()} "
          f"({len(ciclo.auditoria.registros())} registros)")


def parte_guardrails(ciclo: Ciclo) -> None:
    titulo("PARTE 2 - Guard-rails: o Cardinal propõe, a Constituição e o Admin decidem")
    adm = ciclo.admin

    p1 = adm.submeter(fabricar(
        ciclo, "constituicao", "constituicao", [{"caminho": ["influencia_max"], "de": 90, "para": 100}],
        "elevar o teto de influência", "baixo", versao_base=0))
    print(f"  a) Cardinal tenta editar a Constituição -> {p1.estado}: {p1.violacoes}")

    chave = "consequencia:escassez_enfraquece_ordem"
    p2 = adm.submeter(fabricar(
        ciclo, "consequencia", chave, [{"caminho": ["reversivel"], "de": True, "para": False}],
        "tornar o efeito permanente", "medio"))
    print(f"  b) Cardinal tenta criar efeito irreversível -> {p2.estado}: {p2.violacoes}")

    p3 = adm.submeter(fabricar(
        ciclo, "consequencia", chave,
        [{"caminho": ["efeitos", 0, "delta_influencia"], "de": 10, "para": 12}],
        "a seita deveria crescer mais com a escassez", "baixo"))
    print(f"  c) Mexer no efeito de uma consequência: o Cardinal declarou risco "
          f"'{p3.risco_declarado}', a Constituição calculou '{p3.risco}'")
    v0 = ciclo.catalogo.versao(chave)
    adm.aprovar(p3.id, "admin_1", ciclo.dia, "ok")
    print(f"     após 1 aprovação: {p3.estado} (exige {ciclo.c.aprovacoes_necessarias(p3.risco)})")
    adm.aprovar(p3.id, "admin_2", ciclo.dia, "ok")
    print(f"     após 2 aprovações: {p3.estado}; catálogo v{v0} -> v{ciclo.catalogo.versao(chave)}")
    adm.reverter(p3.id, "admin_1", ciclo.dia, "teste de rollback")
    print(f"     rollback: {p3.estado}; histórico:")
    for h in ciclo.catalogo.historico(chave):
        print(f"       v{h['versao']} por {h['autor']}: {h['motivo']}")
    print(f"  Auditoria íntegra após tudo isso: {ciclo.auditoria.verificar()}")


def parte_privacidade(ciclo: Ciclo) -> None:
    titulo("PARTE 3 - Privacidade: estatísticas só do dono; telemetria só com consentimento")
    srv = ciclo.servidor
    perfil = PerfilJogador("jogador-000", srv)
    perfil.atualizar("nivel", 42)
    perfil.atualizar("espada", "Rara (qualidade 87)")
    try:
        perfil.ler("jogador-001")
    except PermissionError as e:
        print(f"  outro jogador tenta ler o perfil -> PermissionError: {e}")
    comp = perfil.compartilhar("espada", "jogador-001", ciclo.dia, duracao_dias=1)
    print(f"  jogador-000 mostra SÓ a espada a jogador-001, por 1 dia -> "
          f"válido: {conferir_compartilhamento(srv, comp, 'jogador-001', ciclo.dia)}")
    forjado = replace(comp, valor="Lendária (qualidade 100)")
    print(f"  valor forjado -> válido: {conferir_compartilhamento(srv, forjado, 'jogador-001', ciclo.dia)}")
    print(f"  terceiro tentando usar -> válido: {conferir_compartilhamento(srv, comp, 'jogador-002', ciclo.dia)}")
    print(f"  depois do prazo -> válido: {conferir_compartilhamento(srv, comp, 'jogador-001', ciclo.dia + 2)}")

    consentem = [j for j in ciclo.jogadores if j.consente]
    nao = {ciclo.telemetria.pseudonimo(j.id) for j in ciclo.jogadores if not j.consente}
    vistos = {e.jogador for e in ciclo.telemetria._eventos}
    print(f"\n  {len(consentem)} de {len(ciclo.jogadores)} testadores consentiram; "
          f"{ciclo.telemetria.total_eventos()} eventos gravados")
    print(f"  pseudônimos de não consentidores presentes na telemetria: {len(vistos & nao)}")


def exportar(ciclo: Ciclo) -> None:
    SAIDA.mkdir(exist_ok=True)
    with open(SAIDA / "cronica.md", "w", encoding="utf-8") as f:
        f.write("# Crônica da Vila Piloto\n\n")
        for e in ciclo.cronica:
            f.write(f"- **dia {e['dia']}** `{e['tipo']}` {e['texto']}\n")
    with open(SAIDA / "serie.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(ciclo.serie[0]))
        w.writeheader()
        w.writerows(ciclo.serie)
    props = [p.__dict__ for p in ciclo.admin.propostas.values()]
    (SAIDA / "propostas.json").write_text(json.dumps(props, ensure_ascii=False, indent=2), encoding="utf-8")
    (SAIDA / "auditoria.json").write_text(
        json.dumps(ciclo.auditoria.registros(), ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    hist = {k: ciclo.catalogo.historico(k) for k in ciclo.catalogo.chaves()}
    (SAIDA / "catalogo_historico.json").write_text(
        json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nArquivos gerados em {SAIDA}/")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--dias", type=int, default=120)
    ap.add_argument("--jogadores", type=int, default=60)
    ap.add_argument("--completo", action="store_true", help="mostra também pedidos e necessidades de rotina")
    args = ap.parse_args()

    ciclo = Ciclo(seed=args.seed, n_jogadores=args.jogadores).rodar(args.dias)
    parte_ciclo(ciclo, args.completo)
    exportar(ciclo)  # exporta o estado do ciclo ANTES dos testes de guard-rail
    parte_guardrails(ciclo)
    parte_privacidade(ciclo)


if __name__ == "__main__":
    main()
