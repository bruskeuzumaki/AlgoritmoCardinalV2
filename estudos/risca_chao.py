"""O Risca-Chão contra grupos simulados, com o golpe de verdade. Não muda o jogo: só mede.

    python3 -m estudos.risca_chao guerreiro,guardiao,cacador 8 aco [LUTAS]
    ERRO=0.15 python3 -m estudos.risca_chao ...      # de cada dez riscos, em quantos a pessoa reage errado e foge (padrão 0.15)
    VIDA=20000 MAO=4.2 ...                           # experimenta outra força

O simulado demora de 0,4 a 0,9 s a entender o risco, levanta quem cai e volta da vila andando. É régua, e não gente."""
from __future__ import annotations

import math
import os
import random
import statistics as st
import sys

from cardinal import atributos, estrada, obras, risca_chao as rc, terreno, zona_viva as zv
from cardinal import combate_classico as classico
from cardinal.caminhos import CAMINHOS
from cardinal.combate_gestos import Combatente
from companheiro import DE_LONGE, PASSO, de_longe, escolher_arte

ERRO = float(os.environ.get("ERRO", 0.15))
if "VIDA" in os.environ:
    rc.VIDA_DE = ((99, float(os.environ["VIDA"])),)
rc.MAO = float(os.environ.get("MAO", rc.MAO))
REC = {"espada": "espada_curta", "cajado": "cajado", "arco": "arco", "sino": "sino"}


def pessoa(quem: str, nivel: int, metal: str, nota: int = 70) -> Combatente:
    e = {**estrada.nova(), "nivel": nivel, **({} if quem == "aprendiz" else {"degrau": "normal"})}
    atributos.por(e, atributos.sugerir(e, quem))
    cb = Combatente(quem, estrada.poder(e, quem), estrada.habilidades(e, quem), estrada.arma(e, quem), 0.0, quem)
    for dom, vale in atributos.dons(e, quem, 100.0).items():
        setattr(cb, dom, vale)
    if metal != "-":
        cb.fio = obras.fio({"material": metal, "nota": nota, "raridade": "normal", "receita": REC[CAMINHOS[quem].na_mao], "durabilidade": 1.0})
    return cb


def lutar(quem: list[str], nivel: int, metal: str, semente: int) -> dict:
    relogio = [0.0]
    ter = terreno.da_zona("campo_aberto")
    z = zv.ZonaViva("campo_aberto", semente, lambda *_: None, lambda c, p: {}, None, lambda pid: "g", ter, (), vazia_sem_regiao=True)
    dele: dict[str, dict] = {}
    fim: dict = {}
    p = rc.Paradeiro(lambda: z.t, random.Random(semente))
    r_ = rc.RiscaChao(p, lambda pid: dele.setdefault(pid, rc.nova()), lambda: fim.get("lugar"), lambda pid: None, lambda pids: fim.update(lugar=0, t=z.t, pids=pids), random.Random(semente))
    z.unico, z.ao_passar = r_, r_.passar
    cx, cz = p.onde
    rng = random.Random(semente)
    g = {}
    for i, q in enumerate(quem):
        cb = pessoa(q, nivel, metal)
        j = z.entrar(f"p{i}", cb)
        pos = [cx - 20.0, cz + 3.0 * i]
        j.pos = j.desejado = tuple(pos)
        b = classico.barra_de_habilidades(cb)
        g[j.pid] = {"q": q, "cb": cb, "j": j, "b": b, "pos": pos, "longe": de_longe(b), "ve": 0.0, "erra": False, "risco": None, "fez": 0.0}
    quedas = {"ataque": 0, "golpe_pesado": 0, "risco": 0}
    visto, t, comecou, minimo = 0, 0.0, None, 1.0
    while t < 720 and not fim:
        t += PASSO
        z.avancar(t)
        c = r_.bicho(z)
        for e in z.eventos:
            if e["n"] > visto:
                visto = e["n"]
                if e["tipo"] == "derrota":
                    quedas["total"] = quedas.get("total", 0) + 1
                elif e["tipo"] == "ferido" and e["golpe"] in quedas and z.jogadores[e["para"]].caido(z.t):
                    quedas[e["golpe"]] += 1
                elif e["tipo"] == "dano":
                    g[e["de"]]["fez"] += e["valor"]
        if fim or c is None:
            continue
        if comecou is None and c.estado == "combate":
            comecou = t
        if comecou is not None and c.estado in ("mancando", "voltando"):
            break
        if c.viva:
            minimo = min(minimo, c.vida / c.vida_total)
        risco = r_.risco if r_.risco is not None and r_.risco["fase"] != "afasta" else None
        for pid, x in g.items():
            j, pos = x["j"], x["pos"]
            if j.caido(z.t):
                continue
            r = z.retrato(pid, z._prox_evento)
            if math.dist(pos, j.pos) > 1.5:
                pos[:] = list(j.pos)
            vivo = next((a for a in r["criaturas"] if a["id"] == rc.ID), None)
            para, para_a = None, 0.0
            if risco is not None and x["risco"] is not risco:
                x["risco"], x["ve"], x["erra"] = risco, z.t + rng.uniform(0.4, 0.9), rng.random() < ERRO
            no_risco = risco is not None and z.t >= x["ve"]
            caido = next((o for o in g.values() if o["j"].caido(z.t) and z._levantavel(o["j"]) and math.dist(o["j"].pos, pos) < 45), None)
            if r_.fora(pid):
                continue
            if no_risco and risco["quem"] == pid and pid not in risco["livres"]:
                para = c.pos if not x["erra"] else (2 * pos[0] - c.pos[0], 2 * pos[1] - c.pos[1])
            elif no_risco and risco["quem"] != pid and risco["rumo"] is None and _na_linha(pos, c.pos, risco["mira"]):
                a = math.atan2(risco["mira"][1] - c.pos[1], risco["mira"][0] - c.pos[0]) + math.pi / 2
                para = (pos[0] + 6 * math.cos(a), pos[1] + 6 * math.sin(a))
            elif c.pesado_ate > z.t and c.alvo == pid and x["q"] != "guardiao" and _sai(x, c, rng, z.t):
                d = math.dist(pos, c.pos) or 1.0
                para = (pos[0] + (pos[0] - c.pos[0]) / d * 5, pos[1] + (pos[1] - c.pos[1]) / d * 5)
            elif caido is not None and risco is None and c.alvo != pid:
                if math.dist(caido["j"].pos, pos) > 3.0:
                    para, para_a = caido["j"].pos, 2.5
                elif not r["jogador"]["conjurando"]["id"]:
                    z.aplicar(pid, {"tipo": "reanimar", "alvo": caido["j"].pid})
            elif vivo is not None and vivo["estado"] in ("combate", "ociosa") or math.dist(pos, p.onde) > 30:
                d = math.dist(pos, c.pos)
                arte = escolher_arte(r, x["b"], vivo, pos, rng) if vivo is not None and d < 60 else None
                if arte:
                    z.aplicar(pid, arte)
                fica = DE_LONGE if x["longe"] else 2.2
                if not r["jogador"]["conjurando"]["id"] and d > fica + 0.4 and not (arte and x["longe"]):
                    para, para_a = c.pos, fica
            if para is not None and (d := math.dist(pos, para)) > para_a + 0.05:
                k = min(6.8 * PASSO, d - para_a) / d
                novo = (pos[0] + (para[0] - pos[0]) * k, pos[1] + (para[1] - pos[1]) * k)
                pos[:] = novo
            z.aplicar(pid, {"tipo": "posicao", "x": pos[0], "z": pos[1]})
    dura = (fim.get("t", t)) - (comecou or t)
    return {"venceu": bool(fim), "dura": dura, "resta": 0.0 if fim else minimo, "quedas": quedas, "dps": {x["q"]: x["fez"] / max(1.0, dura) for x in g.values()}}


def _sai(x, c, rng, t) -> bool:
    """Viu a cabeçada e vai sair de perto? Sete em dez, com meio segundo para reagir."""
    if x.get("cabecada") != c.pesado_ate:
        x["cabecada"], x["sai_em"] = c.pesado_ate, t + rng.uniform(0.3, 0.7) if rng.random() < 0.7 else math.inf
    return t >= x["sai_em"]


def _na_linha(p, a, b) -> bool:
    d = math.dist(a, b) or 1.0
    ux, uz = (b[0] - a[0]) / d, (b[1] - a[1]) / d
    s = (p[0] - a[0]) * ux + (p[1] - a[1]) * uz
    return 4.0 < s < d + rc.PASSA and abs((p[0] - a[0]) * uz - (p[1] - a[1]) * ux) < rc.LARGO + 0.8


def main() -> None:
    quem, nivel, metal = sys.argv[1].split(","), int(sys.argv[2]), sys.argv[3]
    n = int(sys.argv[4]) if len(sys.argv) > 4 else 4
    x = [lutar(quem, nivel, metal, 11 + k) for k in range(n)]
    ok = [a for a in x if a["venceu"]]
    soma = {k: round(st.mean(a["dps"][k] for a in x), 1) for k in x[0]["dps"]}
    print(f"{'+'.join(q[:4] for q in quem):30} nv{nivel} {metal:15} vence {len(ok)}/{n}  dura {st.mean(a['dura'] for a in x):5.0f} s  falta {st.mean(a['resta'] for a in x):4.0%}  "
          f"quedas {st.mean(a['quedas'].get('total', 0) for a in x):4.1f} (risco {st.mean(a['quedas']['risco'] for a in x):.1f}, comum {st.mean(a['quedas']['ataque'] for a in x):.1f}, cabeçada {st.mean(a['quedas']['golpe_pesado'] for a in x):.1f})  por s {soma}", flush=True)


if __name__ == "__main__":
    main()
