"""A jornada: o que fazer agora, e o que vem depois, para quem acabou de acordar na estrada.

Nove passos que levam da vila ao Pouso usando só o que o mundo já tem. Um de cada vez: uma frase na tela e uma marca no mapa.
  - Não tranca nada. Quem faz o mundo noutra ordem encontra o passo já cumprido, e quem não quer ser guiado dispensa.
  - Quem diz que um passo foi cumprido é o que a pessoa fez, e não um botão.
  - Segredo nunca entra aqui: a jornada mostra a estrada, não o que há fora dela.
Os textos moram em historia.JORNADA, na mesma ordem.
"""

from __future__ import annotations

from typing import Any, Iterable, Optional

from . import andar, informante, mapa
from .historia import FAZER, JORNADA

MESTRA, OFICINA = (p for _, _, p in mapa.DA_VILA)
PERTO_DA_MESTRA = 4.6
ABATES = 3
METROS_COM_A_CARAVANA = 40.0
MOEDAS_NO_FIM = 30
LAMINAS = ("faca", "espada_curta")
VERSAO = 2                                                      # 2: o passo do veio entrou no índice 3
PASSOS = ("mestra", "caca", "venda", "veio", "lamina", "lobo", "fornalha", "caravana", "oria")
VEIO_NO_INDICE = PASSOS.index("veio")
_R = {r.id: r for r in mapa.REGIOES["campo_aberto"]}
_F = {f.id: f for f in andar.FORNALHAS}
ONDE: dict[str, tuple[andar.Ponto, float]] = {                 # a marca: um ponto, ou um campo largo
    "mestra": (MESTRA, 0.0), "caca": (_R["baixada"].centro, _R["baixada"].raio), "venda": (MESTRA, 0.0), "veio": (andar.VEIOS[0].pos, 0.0), "lamina": (OFICINA, 0.0),
    "lobo": (_R["mata"].centro, _R["mata"].raio), "fornalha": (_F["encruzilhada"].pos, 0.0), "oria": (informante.POSTO, 0.0)}


def nova() -> dict[str, Any]:
    return {"passo": 0, "fatos": [], "dispensada": False, "v": VERSAO}


def viver(dela: dict[str, Any], fato: str) -> None:
    if fato in PASSOS and fato not in dela["fatos"]:
        dela["fatos"].append(fato)


def _feito(passo: str, dela: dict[str, Any], abates: int, moedas: int, obras: Iterable[dict[str, Any]], pid: str, fornalhas: Iterable[str], ouvido: dict[str, Any], ferro: bool = False) -> bool:
    if passo in dela["fatos"]:
        return True
    if passo == "caca":
        return abates >= ABATES
    if passo == "venda":
        return moedas > 0
    if passo == "veio":                                          # quem já tem ferro, ou já forjou, não precisa que lhe mostrem de onde ele vem
        return ferro or any(o["autor"] == pid for o in obras)
    if passo == "lamina":
        return any(o["autor"] == pid and o["receita"] in LAMINAS and not o["trincou"] for o in obras)
    if passo == "fornalha":
        return "encruzilhada" in fornalhas
    if passo == "caravana":                                      # quem chegou ao Pouso por conta própria não volta atrás por ela
        return "oria" in dela["fatos"] or bool(ouvido["contou"] or ouvido["sabe"])
    return passo == "oria" and bool(ouvido["contou"] or ouvido["sabe"])


def andar_nela(dela: dict[str, Any], **vida: Any) -> int:
    """Avança até o primeiro passo por fazer. Devolve quantos se cumpriram agora."""
    antes = dela["passo"]
    while dela["passo"] < len(PASSOS) and _feito(PASSOS[dela["passo"]], dela, **vida):
        dela["passo"] += 1
    return dela["passo"] - antes


def _quanto(passo: str, abates: int, metros: float) -> tuple[int, int]:
    """Quanto do passo já está feito, e de quanto. O que se cumpre de uma vez só vai de 0 a 1."""
    if passo == "caca":
        return min(abates, ABATES), ABATES
    if passo == "caravana":
        return min(int(metros), int(METROS_COM_A_CARAVANA)), int(METROS_COM_A_CARAVANA)
    return 0, 1


def para_ver(dela: dict[str, Any], caravana: Optional[andar.Ponto] = None, abates: int = 0, metros: float = 0.0) -> Optional[dict[str, Any]]:
    """O passo de agora, ou nada: ela acabou, ou a pessoa a dispensou."""
    n = dela["passo"]
    if dela["dispensada"] or n >= len(PASSOS):
        return None
    titulo, texto, _ = JORNADA[n]
    onde = (caravana, 0.0) if PASSOS[n] == "caravana" and caravana is not None else ONDE.get(PASSOS[n])
    feitos, de = _quanto(PASSOS[n], abates, metros)
    return {"passo": n + 1, "qual": PASSOS[n], "total": len(PASSOS), "titulo": titulo, "texto": texto, "fazer": FAZER[n], "feitos": feitos, "total_do_passo": de,
            "marca": {"pos": [round(onde[0][0], 1), round(onde[0][1], 1)], "raio": onde[1]} if onde else None}


def tarefa_cumprida(dela: dict[str, Any], quantos: int = 1) -> str:
    """O que se acabou de fazer, nas mesmas palavras em que foi pedido. Quem já tinha feito vários passos ouve os três últimos."""
    return " · ".join(FAZER[max(0, dela["passo"] - min(quantos, 3)):dela["passo"]])


def ao_cumprir(dela: dict[str, Any]) -> str:
    """O que o mundo diz do último passo cumprido."""
    return JORNADA[dela["passo"] - 1][2]
