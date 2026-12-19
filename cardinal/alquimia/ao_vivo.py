"""Alquimia ao vivo: o jogador prepara em tempo real, com mouse, teclado ou (depois) VR.

Mesmo princípio da forja (ferraria/ao_vivo.py): o cliente manda o que a mão fez, com o relógio dele; o servidor confere, traduz e
reproduz a sessão do zero a cada retrato. Uma mão só: dois gestos não se sobrepõem no tempo.

Entradas (t: segundos desde o início, no relógio do cliente; `toques` são [t, lado], lado -1 ou 1):
  {"tipo":"moer", "ing":id, "toques":[[t,lado],...]}   moer no pilão: alternar os lados num ritmo regular.
  {"tipo":"despejar", "ing":id, "t0":..., "t":...}      derramar no frasco: a quantidade vem do tempo (TAXA_DE_DESPEJO por segundo).
  {"tipo":"chama", "t":..., "nivel":0..1}               a chama sob o frasco (0 apaga).
  {"tipo":"mexer", "toques":[[t,lado],...]}             mexer com a colher: o mesmo ritmo regular.
  {"tipo":"engarrafar", "t":...}                         fecha o frasco.

O que o cliente não pode fazer: dizer a quantidade, a temperatura, a finura ou a nota. Campos extras são ignorados.
"""

from __future__ import annotations

from typing import Any

from ..oficio import PAUSA_MAXIMA, ErroDeProtocoloDeOficio, numero, ritmo_dos_toques, tempo
from . import fisica as F
from .sessao import ErroDeAlquimia, SessaoDeAlquimia

LIMITE_DA_ALQUIMIA = 600.0    # s: uma sessão
MAX_ENTRADAS = 400
GESTO_MAXIMO = 90.0           # s: um gesto só (moer ou mexer)
DESPEJO_MIN, DESPEJO_MAX = 0.2, 10.0


class ErroDeProtocoloDaAlquimia(ErroDeProtocoloDeOficio):
    """Entrada malformada ou impossível."""


def regras_publicas() -> dict[str, Any]:
    """O que o cliente precisa para desenhar e treinar (nada que decida o resultado)."""
    return {"limite": LIMITE_DA_ALQUIMIA, "taxa_de_despejo": F.TAXA_DE_DESPEJO, "dose_maxima": F.DOSE_MAXIMA,
            "aspectos": [n for _, n in F.ASPECTOS], "texturas": [n for _, n in F.TEXTURAS]}


def _t(v: Any, nome: str = "t") -> float:
    return tempo(v, LIMITE_DA_ALQUIMIA, ErroDeProtocoloDaAlquimia, nome)


def _ing(e: dict[str, Any], receita: dict[str, Any]) -> str:
    ing = e.get("ing")
    if not isinstance(ing, str) or ing not in {i["ingrediente"] for i in receita["itens"]}:
        raise ErroDeProtocoloDaAlquimia("isso não entra nesta receita")
    return ing


def traduzir(entradas: Any, receita: dict[str, Any]) -> list[dict[str, Any]]:
    """Entradas brutas -> eventos com início (`t0`) e fim (`t`), em ordem. O que é impossível é recusado."""
    if not isinstance(entradas, list) or len(entradas) > MAX_ENTRADAS:
        raise ErroDeProtocoloDaAlquimia("entradas malformadas")
    ev: list[dict[str, Any]] = []
    for e in entradas:
        if not isinstance(e, dict):
            raise ErroDeProtocoloDaAlquimia("entrada malformada")
        tipo = e.get("tipo")
        if tipo in ("moer", "mexer"):
            ing = _ing(e, receita) if tipo == "moer" else None
            dur, precisao = ritmo_dos_toques(e.get("toques"), LIMITE_DA_ALQUIMIA, ErroDeProtocoloDaAlquimia, "toques")
            if dur > GESTO_MAXIMO:
                raise ErroDeProtocoloDaAlquimia("um gesto só não dura tanto")
            t0, t1 = _t(e["toques"][0][0]), _t(e["toques"][-1][0])
            if t1 - t0 > dur + 1e-6 + PAUSA_MAXIMA:
                raise ErroDeProtocoloDaAlquimia("toques longe demais uns dos outros: o tempo parado não é um gesto só")
            ev.append({"tipo": tipo, "t0": t0, "t": t1, "segundos": round(dur, 3), "precisao": round(precisao, 3), **({"ing": ing} if ing else {})})
        elif tipo == "despejar":
            ing, t0, t1 = _ing(e, receita), _t(e.get("t0"), "t0"), _t(e.get("t"))
            if not DESPEJO_MIN <= t1 - t0 <= DESPEJO_MAX:
                raise ErroDeProtocoloDaAlquimia("o despejo durou tempo demais ou de menos")
            ev.append({"tipo": "despejar", "t0": t0, "t": t1, "segundos": round(t1 - t0, 3), "ing": ing})
        elif tipo == "chama":
            n, t = numero(e.get("nivel"), "nivel", ErroDeProtocoloDaAlquimia), _t(e.get("t"))
            if not 0.0 <= n <= 1.0:
                raise ErroDeProtocoloDaAlquimia("nível da chama fora de [0, 1]")
            ev.append({"tipo": "chama", "t0": t, "t": t, "nivel": n})
        elif tipo == "engarrafar":
            t = _t(e.get("t"))
            ev.append({"tipo": "engarrafar", "t0": t, "t": t})
        else:
            raise ErroDeProtocoloDaAlquimia("tipo de entrada desconhecido")
    ev.sort(key=lambda a: (a["t0"], a["t"]))
    for antes, depois in zip(ev, ev[1:]):
        if depois["t0"] < antes["t"] - 1e-9:
            raise ErroDeProtocoloDaAlquimia("uma mão só: um gesto começou antes de o outro acabar")
    return ev


def _textura(s: SessaoDeAlquimia) -> dict[str, str]:
    return {k: F.textura(s.fino(k)) for k in s.itens}


def reproduzir(receita: dict[str, Any], ingredientes: dict[str, dict[str, Any]], eventos: list[dict[str, Any]], ate: float
               ) -> tuple[SessaoDeAlquimia, dict[str, Any], list[dict[str, Any]]]:
    """Reproduz a sessão do zero até `ate`. Devolve (sessão, o que se vê na bancada, a resposta de cada gesto).
    Gesto fora de hora levanta ErroDeAlquimia."""
    s = SessaoDeAlquimia(receita, ingredientes)
    respostas: list[dict[str, Any]] = []
    for e in eventos:
        if e["t0"] > ate:
            break
        if s.pronta:
            raise ErroDeAlquimia("o frasco já foi fechado")
        s.avancar(max(0.0, e["t0"] - s.tempo))
        tipo, r = e["tipo"], {"t": e["t"], "tipo": e["tipo"]}
        if tipo == "chama":
            s.chama(e["nivel"])
            r["resposta"] = "chama apagada" if e["nivel"] == 0 else "chama ajustada"
        elif tipo == "moer":
            s.moer(e["ing"], e["segundos"], e["precisao"])
            s.avancar(max(0.0, e["t"] - s.tempo))
            r.update(ing=e["ing"], resposta=f"moído até {F.textura(s.fino(e['ing']))}")
        elif tipo == "despejar":
            s.despejar(e["ing"], e["segundos"])
            s.avancar(max(0.0, e["t"] - s.tempo))
            r.update(ing=e["ing"], resposta="entrou no frasco")
        elif tipo == "mexer":
            s.avancar(max(0.0, e["t"] - s.tempo), mexendo=True)
            s.mexer(e["segundos"], e["precisao"])
            r["resposta"] = "mexido"
        elif tipo == "engarrafar":
            s.fechar()
            r["resposta"] = "frasco fechado"
        respostas.append(r)
    if not s.pronta and ate > s.tempo:
        s.avancar(ate - s.tempo)
    bancada = {"aspecto": F.aspecto(s.T), "chama": s.nivel, "textura": _textura(s), "volume": round(s.volume, 2),
               "cheiro_de_queimado": s.queima > 0.05, "pronta": s.pronta}
    return s, bancada, respostas
