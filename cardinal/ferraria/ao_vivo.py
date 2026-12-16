"""Forja ao vivo: o jogador forja em tempo real, com mouse, teclado ou (depois) VR.

Mesmo princípio do combate (`protocolo.py`): o cliente manda o que a mão fez; o servidor traduz para os
gestos da `SessaoDeForja` e reproduz a forja do zero a cada retrato. O relógio é o do jogador: enquanto a
peça está na bigorna ela esfria de verdade, e no fogo ela esquenta conforme o fole.

Espaço da bigorna (igual para todos os dispositivos):
  x: posição ao longo da peça, 0 (ponta da esquerda) a 1 (direita); fora disso o martelo bate na bigorna;
  y: altura da cabeça do martelo acima da face da peça, em metros (0 = contato; para cima é positivo);
  t: segundos desde o início da sessão, no relógio do cliente.

Entradas:
  {"tipo":"batida", "pontos":[[x,y,t],...]}           balanço do martelo (mouse hoje, mão do VR depois).
      O golpe acontece quando a cabeça cruza y = 0. Força = velocidade de descida medida na trajetória,
      limitada pelo braço (`balanco.py`): sem levantar o martelo não há golpe forte.
  {"tipo":"batida_carregada", "t0":..., "t":..., "x":...}   teclado: segurar a tecla carrega a força,
      soltar bate em `x`. Força cheia com CARGA_PLENA segundos.
  {"tipo":"peca", "t":..., "onde":"fogo"|"bigorna"}   pôr a peça no fogo ou tirá-la.
  {"tipo":"fole", "t":..., "nivel":0..1}               quanto o fole sopra (quão quente o fogo fica).
  {"tipo":"temperar", "t":..., "meio":"ar"|"oleo"|"agua"}
  {"tipo":"normalizar", "t":...}                       deixar esfriar devagar, sem têmpera.
  {"tipo":"revenir", "t0":..., "t":...}                segurar a peça temperada sobre o fogo e soltar quando
      a película de óxido chega à cor desejada (a cor vem do tempo: REVENIR_INICIO + REVENIR_TAXA·s).
  {"tipo":"lixa", "pontos":[[x,y,t],...]}              lixar com o mouse/mão: passadas ao longo da peça.
  {"tipo":"lixa_tecla", "toques":[[t,lado],...]}       lixar no teclado: alternar ← e → num ritmo regular.

O que o cliente não pode fazer: dizer a força, a cor, a temperatura ou a nota. Campos extras são ignorados.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from ..balanco import limite_pelo_curso
from . import fisica as F
from .sessao import ErroDeForja, SessaoDeForja

LIMITE_DA_FORJA = 900.0        # s: uma sessão ao vivo
MAX_PONTOS = 600
MAX_ENTRADAS = 3000
X_MIN, X_MAX = -0.5, 1.5       # alcance lateral do martelo (a peça vai de 0 a 1)
Y_MIN, Y_MAX = -0.3, 1.5       # altura do martelo (abaixo de 0 é o martelo já na peça)
ELEVACAO_MINIMA = 0.06         # m: sem levantar ao menos isto, é só encostar o martelo
VELOCIDADE_PLENA = 6.0         # m/s: força 1 (a mesma referência do golpe de espada)
VELOCIDADE_MAXIMA = 9.0        # m/s: teto de um braço com martelo
JANELA_DE_IMPACTO = 0.08       # s: a velocidade é medida no último trecho antes do contato
FORCA_MINIMA = 0.03
INTERVALO_ENTRE_BATIDAS = 0.35  # s: o braço não bate mais rápido que isto
CARGA_PLENA = 1.0              # s segurando a tecla para a força cheia
CARGA_MAXIMA = 4.0
REVENIR_INICIO, REVENIR_TAXA, REVENIR_MAX = 150.0, 8.0, 40.0   # °C, °C/s, s
FOLE_INICIAL = 0.5
MEIOS = tuple(F.SEVERIDADE_DO_MEIO)


class ErroDeProtocoloDaForja(Exception):
    """Entrada malformada ou impossível."""


def regras_publicas() -> dict[str, Any]:
    """O que o cliente precisa para desenhar e treinar (nada que decida o resultado)."""
    return {"elevacao_minima": ELEVACAO_MINIMA, "velocidade_plena": VELOCIDADE_PLENA,
            "intervalo_entre_batidas": INTERVALO_ENTRE_BATIDAS, "carga_plena": CARGA_PLENA,
            "carga_maxima": CARGA_MAXIMA, "limite": LIMITE_DA_FORJA, "fole_inicial": FOLE_INICIAL,
            "revenir": {"inicio": REVENIR_INICIO, "taxa": REVENIR_TAXA, "max": REVENIR_MAX,
                        "cores": dict(F.CORES_DE_REVENIMENTO)},
            "meios": list(MEIOS), "escala_de_cor": list(F.ESCALA_DE_COR)}


# --- validação ---------------------------------------------------------------------------
def _num(v: Any, nome: str) -> float:
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise ErroDeProtocoloDaForja(f"{nome} inválido")
    return float(v)


def _tempo(v: Any, nome: str = "t") -> float:
    t = _num(v, nome)
    if not 0.0 <= t <= LIMITE_DA_FORJA:
        raise ErroDeProtocoloDaForja("tempo fora da sessão")
    return t


def _pontos(e: dict[str, Any]) -> list[tuple[float, float, float]]:
    pts = e.get("pontos")
    if not isinstance(pts, list) or not 2 <= len(pts) <= MAX_PONTOS:
        raise ErroDeProtocoloDaForja("trajetória sem pontos suficientes")
    out: list[tuple[float, float, float]] = []
    for p in pts:
        if not isinstance(p, (list, tuple)) or len(p) != 3:
            raise ErroDeProtocoloDaForja("ponto malformado")
        x, y, t = _num(p[0], "x"), _num(p[1], "y"), _tempo(p[2])
        if not (X_MIN <= x <= X_MAX and Y_MIN <= y <= Y_MAX):
            raise ErroDeProtocoloDaForja("ponto fora do alcance do braço")
        if out and t < out[-1][2]:
            raise ErroDeProtocoloDaForja("pontos fora de ordem")
        out.append((x, y, t))
    return out


# --- o balanço do martelo -----------------------------------------------------------------
def medir_batida(pts: list[tuple[float, float, float]]) -> dict[str, Any]:
    """Trajetória da cabeça do martelo -> golpe (ou finta, ou toque leve, ou bigorna).
    A mesma conta vale para o mouse e para a mão do VR."""
    impacto = next((i for i in range(1, len(pts)) if pts[i][1] <= 0.0 < pts[i - 1][1]), None)
    if impacto is None:
        return {"tipo": "finta", "t": pts[-1][2]}
    (x0, y0, t0), (x1, y1, t1) = pts[impacto - 1], pts[impacto]
    k = y0 / (y0 - y1)
    t_imp, x_imp = t0 + k * (t1 - t0), x0 + k * (x1 - x0)
    elevacao = max(p[1] for p in pts[:impacto])
    # velocidade de descida: a maior média entre um ponto do último trecho (JANELA_DE_IMPACTO) e o contato.
    # Médias sobre ao menos 20 ms não deixam um tremor de mouse ou de rastreador virar um golpe.
    topo = max(range(impacto), key=lambda i: pts[i][1])
    descida = 0.0
    for j in range(topo, impacto):
        dt = t_imp - pts[j][2]
        if dt <= JANELA_DE_IMPACTO + 1e-9 or j == topo:
            descida = max(descida, max(0.0, pts[j][1]) / max(0.02, dt))
    vel = min(VELOCIDADE_MAXIMA, descida, limite_pelo_curso(elevacao))
    forca = min(1.0, vel / VELOCIDADE_PLENA)
    base = {"t": round(t_imp, 4), "x": round(x_imp, 4), "vel": round(vel, 3), "elevacao": round(elevacao, 3)}
    if elevacao < ELEVACAO_MINIMA or forca < FORCA_MINIMA:
        return {"tipo": "toque_leve", **base}
    if not 0.0 <= x_imp <= 1.0:
        return {"tipo": "bigorna", **base}           # errou a peça: o martelo bate na bigorna
    return {"tipo": "martelar", "posicao": round(x_imp, 4), "forca": round(forca, 4), **base}


def medir_lixa(pts: list[tuple[float, float, float]]) -> tuple[float, float]:
    """Passadas de lixa -> (segundos, precisão 0..1): cobrir a peça toda, firme e num ritmo regular."""
    dur = pts[-1][2] - pts[0][2]
    na_peca = [p for p in pts if 0.0 <= p[0] <= 1.0 and abs(p[1]) <= 0.2]
    if dur <= 0 or len(na_peca) < 2:
        return 0.0, 0.0
    zonas = {min(7, int(p[0] * 8)) for p in na_peca}
    cobertura = len(zonas) / 8
    media = sum(p[1] for p in na_peca) / len(na_peca)
    firmeza = 1.0 - min(1.0, math.sqrt(sum((p[1] - media) ** 2 for p in na_peca) / len(na_peca)) / 0.08)
    inversoes = sum(1 for i in range(1, len(pts) - 1)
                    if (pts[i][0] - pts[i - 1][0]) * (pts[i + 1][0] - pts[i][0]) < 0)
    freq = inversoes / dur
    ritmo = 1.0 if 1.0 <= freq <= 5.0 else max(0.0, 1.0 - abs(freq - (1.0 if freq < 1.0 else 5.0)) / 2.0)
    segundos = dur * len(na_peca) / len(pts)
    return segundos, F.limitar(0.4 * cobertura + 0.3 * firmeza + 0.3 * ritmo)


def medir_lixa_tecla(toques: Any) -> tuple[float, float]:
    """Lixar no teclado: alternar esquerda/direita num ritmo regular."""
    if not isinstance(toques, list) or not 2 <= len(toques) <= MAX_PONTOS:
        raise ErroDeProtocoloDaForja("toques de lixa malformados")
    ts, lados = [], []
    for q in toques:
        if not isinstance(q, (list, tuple)) or len(q) != 2 or q[1] not in (-1, 1) or isinstance(q[1], bool):
            raise ErroDeProtocoloDaForja("toque de lixa malformado")
        t = _tempo(q[0])
        if ts and t < ts[-1]:
            raise ErroDeProtocoloDaForja("toques fora de ordem")
        ts.append(t), lados.append(q[1])
    dur = ts[-1] - ts[0]
    if dur <= 0:
        return 0.0, 0.0
    alternancia = sum(1 for a, b in zip(lados, lados[1:]) if a != b) / (len(lados) - 1)
    inter = [b - a for a, b in zip(ts, ts[1:])]
    media = sum(inter) / len(inter)
    cv = math.sqrt(sum((i - media) ** 2 for i in inter) / len(inter)) / media if media > 0 else 1.0
    freq = 1.0 / media if media > 0 else 99.0
    ritmo = 1.0 if 2.0 <= freq <= 8.0 else max(0.0, 1.0 - abs(freq - (2.0 if freq < 2.0 else 8.0)) / 3.0)
    return dur, F.limitar(0.4 * alternancia + 0.3 * ritmo + 0.3 * (1.0 - min(1.0, cv)))


def cor_do_revenimento(segundos: float) -> Optional[str]:
    """A cor que a película de óxido atinge depois de `segundos` sobre o fogo (None: ainda sem cor)."""
    temp = REVENIR_INICIO + REVENIR_TAXA * segundos
    cores = [c for c, tc in sorted(F.CORES_DE_REVENIMENTO.items(), key=lambda kv: kv[1]) if temp >= tc - 5.0]
    return cores[-1] if cores else None


# --- tradução: entradas brutas -> eventos da linha do tempo ---------------------------------
def traduzir(entradas: Any) -> list[dict[str, Any]]:
    """Entradas brutas -> eventos ordenados no tempo. O que é impossível é recusado; batidas mais
    rápidas que um braço são descartadas."""
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS:
        raise ErroDeProtocoloDaForja("entradas malformadas")
    ev: list[dict[str, Any]] = []
    for e in entradas:
        if not isinstance(e, dict):
            raise ErroDeProtocoloDaForja("entrada malformada")
        tipo = e.get("tipo")
        if tipo == "batida":
            ev.append(medir_batida(_pontos(e)))
        elif tipo == "batida_carregada":
            t0, t = _tempo(e.get("t0"), "t0"), _tempo(e.get("t"))
            x = _num(e.get("x"), "x")
            if not 0.0 <= x <= 1.0:
                raise ErroDeProtocoloDaForja("x fora da peça")
            dur = t - t0
            if not 0.05 <= dur <= CARGA_MAXIMA:
                raise ErroDeProtocoloDaForja("carga fora do intervalo")
            ev.append({"tipo": "martelar", "t": t, "posicao": round(x, 4),
                       "forca": round(min(1.0, dur / CARGA_PLENA), 4), "carga": round(dur, 3)})
        elif tipo == "peca":
            if e.get("onde") not in ("fogo", "bigorna"):
                raise ErroDeProtocoloDaForja("lugar desconhecido para a peça")
            ev.append({"tipo": "peca", "t": _tempo(e.get("t")), "onde": e["onde"]})
        elif tipo == "fole":
            n = _num(e.get("nivel"), "nivel")
            if not 0.0 <= n <= 1.0:
                raise ErroDeProtocoloDaForja("nível do fole fora de [0, 1]")
            ev.append({"tipo": "fole", "t": _tempo(e.get("t")), "nivel": n})
        elif tipo == "temperar":
            if e.get("meio") not in MEIOS:
                raise ErroDeProtocoloDaForja("meio de têmpera desconhecido")
            ev.append({"tipo": "temperar", "t": _tempo(e.get("t")), "meio": e["meio"]})
        elif tipo == "normalizar":
            ev.append({"tipo": "normalizar", "t": _tempo(e.get("t"))})
        elif tipo == "revenir":
            t0, t = _tempo(e.get("t0"), "t0"), _tempo(e.get("t"))
            if not 0.0 < t - t0 <= REVENIR_MAX:
                raise ErroDeProtocoloDaForja("tempo de revenimento fora do intervalo")
            cor = cor_do_revenimento(t - t0)
            ev.append({"tipo": "revenir", "t": t, "cor": cor} if cor else {"tipo": "sem_cor", "t": t})
        elif tipo == "lixa":
            pts = _pontos(e)
            s, p = medir_lixa(pts)
            ev.append({"tipo": "lixa", "t": pts[-1][2], "segundos": round(s, 3), "precisao": round(p, 3)})
        elif tipo == "lixa_tecla":
            s, p = medir_lixa_tecla(e.get("toques"))
            ev.append({"tipo": "lixa", "t": _tempo(e["toques"][-1][0]), "segundos": round(s, 3), "precisao": round(p, 3)})
        else:
            raise ErroDeProtocoloDaForja("tipo de entrada desconhecido")
    ev.sort(key=lambda a: a["t"])
    limpo: list[dict[str, Any]] = []
    ultima = -1e9
    for a in ev:
        if a["tipo"] == "martelar":
            if a["t"] - ultima < INTERVALO_ENTRE_BATIDAS - 1e-9:
                continue                       # mais rápido que um braço: descartada
            ultima = a["t"]
        limpo.append(a)
    return limpo


# A mão do jogador rende mais que a conta dos artesãos: menos repetição, as mesmas decisões.
GOLPE_RENDE = 1.6
LIXA_RENDE = 3.0


# --- reprodução ------------------------------------------------------------------------------
def _resposta_da_batida(w: float) -> str:
    if w >= 0.8:
        return "o metal cedeu bem"
    if w >= 0.3:
        return "duro: está esfriando"
    return "frio: não cede, só tensiona"


def reproduzir(receita: dict[str, Any], material: str, eventos: list[dict[str, Any]], ate: float
               ) -> tuple[SessaoDeForja, dict[str, Any], list[dict[str, Any]]]:
    """Reproduz a forja do zero até `ate` (relógio da sessão). Devolve (sessão, estado da bancada,
    respostas de cada evento). Gesto fora de hora levanta ErroDeForja."""
    s = SessaoDeForja(receita, material)
    bancada = {"onde": "bigorna", "fole": FOLE_INICIAL}
    cursor = 0.0
    respostas: list[dict[str, Any]] = []
    lixa_s, lixa_p = 0.0, 0.0

    def avancar(t: float) -> None:
        nonlocal cursor
        dt = t - cursor
        if dt > 1e-6 and s.fase == "forja":
            while dt > 1e-6:
                passo = min(dt, 600.0)
                if bancada["onde"] == "fogo":
                    s.aquecer(passo, bancada["fole"])
                else:
                    s.esperar(passo)
                dt -= passo
        cursor = max(cursor, t)

    for e in eventos:
        if e["t"] > ate:
            break
        avancar(e["t"])
        tipo, r = e["tipo"], {"t": e["t"], "tipo": e["tipo"]}
        if tipo == "peca":
            if s.fase != "forja":
                raise ErroDeForja("a peça já saiu da forja")
            bancada["onde"] = e["onde"]
        elif tipo == "fole":
            bancada["fole"] = e["nivel"]
        elif tipo == "martelar":
            if s.fase != "forja":
                raise ErroDeForja("a peça já foi temperada ou normalizada: não se martela mais")
            if bancada["onde"] == "fogo":
                raise ErroDeForja("tire a peça do fogo antes de martelar")
            out = s.martelar(e["posicao"], e["forca"], pausa=0.0, rende=GOLPE_RENDE)
            w = out["trabalhabilidade"]
            r.update(posicao=e["posicao"], forca=e["forca"], cor=out["cor"], resposta=_resposta_da_batida(w))
        elif tipo == "temperar":
            out = s.temperar(e["meio"])
            bancada["onde"] = "banho"
            r.update(meio=e["meio"], trincou=out["trincou"],
                     resposta="TRINCOU no banho" if out["trincou"] else
                     ("endureceu" if out["endurecimento"] > 0.5 else "quase não endureceu"))
        elif tipo == "normalizar":
            s.normalizar()
            bancada["onde"] = "bancada"
            r.update(resposta="esfriando devagar: macia e sem tensões")
        elif tipo == "revenir":
            out = s.revenir(e["cor"], 60.0)
            r.update(cor=e["cor"], resposta=f"revenida até {e['cor'].replace('_', ' ')}")
        elif tipo == "sem_cor":
            r.update(resposta="ainda sem cor de óxido: segure mais tempo sobre o fogo")
        elif tipo == "lixa":
            if s.fase == "forja":
                raise ErroDeForja("só se lixa a peça fria (depois de temperar ou normalizar)")
            lixa_p = (lixa_p * lixa_s + e["precisao"] * e["segundos"]) / max(1e-9, lixa_s + e["segundos"])
            lixa_s += e["segundos"]
            r.update(segundos=e["segundos"], precisao=e["precisao"])
        elif tipo in ("finta", "toque_leve", "bigorna"):
            r.update(resposta={"finta": "o martelo não desceu até a peça", "toque_leve": "só encostou o martelo",
                               "bigorna": "errou a peça: bateu na bigorna"}[tipo], vel=e.get("vel"))
        respostas.append(r)
    avancar(ate)
    if lixa_s > 0:
        s.acabar(lixa_s * LIXA_RENDE, lixa_p)      # as passadas de lixa somam num só acabamento
    return s, bancada, respostas


def incandescencia(T: float) -> float:
    """0 (escuro) .. 1 (branco): o brilho que o cliente pinta. É o que o olho vê, não um número."""
    return round(F.limitar((T - 480.0) / 900.0), 3)
