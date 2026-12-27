"""A informante do Pouso: compra o que você viu, vende o que os outros viram, e avisa quando é só conversa.

O que ela sabe é o que as pessoas de verdade contaram a ela. Quem acha uma fornalha ou um lugar pode vender a notícia; dali em diante
ela é CERTA para todo mundo, e a marca no mapa de quem compra é exata. O que ninguém confirmou ela vende como BOATO, mais barato: a
marca é larga e, às vezes, o lado é o errado. Quem comprou um boato fica sabendo de graça quando alguém o confirma.
  - O mundo guarda só quantas pessoas contaram cada coisa, nunca quem.
  - Inscrição e encontro secreto ela escuta e não vende. O mapa não denuncia segredo, e ela também não.
  - Cada notícia se vende uma vez por pessoa: não vira renda.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass
from typing import Any, Iterable

from . import andar, mapa
from .constituicao import CONSTITUICAO, Constituicao
from .historia import (INFORMANTE_CONFIRMOU, INFORMANTE_DIAS, INFORMANTE_FUNDO, INFORMANTE_JA_SABIA, INFORMANTE_MENTIRA, INFORMANTE_NOVIDADE, INFORMANTE_PEDRA,
                       INFORMANTE_PEDRAS, INFORMANTE_PRIMEIRA)

POSTO: andar.Ponto = (15.8, -733.6)       # ao lado do poço
BOATO, CERTO = "boato", "certo"
PEDRA = "pedra"                           # as inscrições: ela quer ouvir, e só
POR_DIA = 3                               # quantas coisas ela tem para vender num dia
MUITAS_PEDRAS = 5


class ErroDaInformante(ValueError):
    """A mensagem é para o jogador."""


@dataclass(frozen=True)
class Saber:
    id: str
    nome: str
    vago: str                             # como se fala disso sem dizer o que é
    pos: andar.Ponto


_VAGOS = {"Torre do Vigia Cego": "uma parede alta que olha para um lado só", "A Pedreira Calada": "umas pedras que alguém largou no meio do serviço",
          "Ponte do Meio": "um lugar em que o rio se deixa atravessar", "Casebre da Encruzilhada": "um teto com luz por dentro e ninguém em casa"}
_VAGO = "coisa feita por gente, de pé, e ninguém por perto"      # lugar novo que ainda não tem o seu boato
SABERES = (*(Saber(f"fornalha:{f.id}", f.nome, "uma fornalha que ninguém alimenta", f.pos) for f in andar.FORNALHAS if f.id not in (andar.A_DA_VILA, "pouso")),
           *(Saber(f"lugar:{nome}", nome, _VAGOS.get(nome, _VAGO), pos) for _, nome, pos in andar.LUGARES[1:]),
           *(Saber(f"fornalha:{f.id}", f.nome, "uma fornalha que ninguém alimenta", f.pos) for f in andar.TODAS_AS_FORNALHAS if f not in andar.FORNALHAS))     # as dos outros ladrilhos (A3.6)
_DE = {s.id: s for s in SABERES}


def novo() -> dict[str, Any]:
    return {"contou": [], "sabe": {}}


def ao_alcance(pos: andar.Ponto) -> bool:
    return math.dist(pos, POSTO) <= andar.ALCANCE


def conhece(s: Saber, visto: str, fornalhas: Iterable[str]) -> bool:
    """A pessoa esteve lá: acendeu a fornalha, ou enxergou o lugar."""
    return s.id.split(":", 1)[1] in set(fornalhas) if s.id.startswith("fornalha:") else mapa.viu(visto, s.pos)


# --- onde fica, na boca dela ------------------------------------------------------------------------------
def _torto(s: Saber, mundo_id: str) -> int:
    return zlib.crc32(f"{mundo_id}:{s.id}".encode())


def onde_dizem(s: Saber, mundo_id: str) -> andar.Ponto:
    """Onde o boato aponta: perto da verdade em dois de cada três; no terceiro, o lado errado. Sempre o mesmo para o mesmo mundo."""
    n = _torto(s, mundo_id)
    dx, dz = s.pos[0] - POSTO[0], s.pos[1] - POSTO[1]
    giro = math.radians((55 if n // 3 % 2 else -55) if n % 3 == 0 else (n // 7 % 17) - 8)
    x, z = POSTO[0] + dx * math.cos(giro) - dz * math.sin(giro), POSTO[1] + dx * math.sin(giro) + dz * math.cos(giro)
    (x0, z0), lado, folga = mapa.canto_do(andar.ladrilho_de(s.pos)), andar.LADO, 40.0       # o boato erra o rumo, mas não sai do ladrilho do lugar
    return min(max(x, x0 + folga), x0 + lado - folga), min(max(z, z0 + folga), z0 + lado - folga)


def rumo(pos: andar.Ponto) -> str:
    dx, dz = pos[0] - POSTO[0], pos[1] - POSTO[1]
    lado = ("a leste", "a nordeste", "ao norte", "a noroeste", "a oeste", "a sudoeste", "ao sul", "a sudeste")[round(math.atan2(dz, dx) / (math.pi / 4)) % 8]
    d = math.hypot(dx, dz)
    return f"{lado}, " + ("aqui pertinho" if d < 150 else "a uma boa caminhada" if d < 350 else "longe" if d < 620 else "quase do outro lado do Andar")


def dizer(s: Saber, certeza: str, mundo_id: str) -> str:
    if certeza == CERTO:
        return f"{s.nome}. Fica {rumo(s.pos)}. Teve gente lá, e voltou para contar."
    return f"Dizem que há {s.vago} {rumo(onde_dizem(s, mundo_id))}. Dizem. Eu só repito."


# --- comprar e vender -----------------------------------------------------------------------------------------
def atualizar(dela: dict[str, Any], saberes: dict[str, int], mundo_id: str) -> list[str]:
    """O boato que alguém confirmou depois que a pessoa comprou vira certeza, de graça. Devolve o que ela tem a dizer sobre isso."""
    falas = []
    for sid, certeza in dela["sabe"].items():
        if certeza == BOATO and saberes.get(sid) and sid in _DE:
            dela["sabe"][sid] = CERTO
            falas.append((INFORMANTE_MENTIRA if _torto(_DE[sid], mundo_id) % 3 == 0 else INFORMANTE_CONFIRMOU).replace("{nome}", _DE[sid].nome))
    return falas


def a_venda(dela: dict[str, Any], saberes: dict[str, int], visto: str, fornalhas: Iterable[str], dia: int, c: Constituicao = CONSTITUICAO) -> list[dict[str, Any]]:
    """O que ela tem hoje para esta pessoa: nunca o que a pessoa já viu ou já comprou."""
    falta = [s for s in SABERES if s.id not in dela["sabe"] and not conhece(s, visto, fornalhas)]
    inicio = dia % len(falta) if falta else 0
    hoje = [falta[(inicio + k) % len(falta)] for k in range(min(POR_DIA, len(falta)))]
    return [{"id": s.id, "nome": s.vago[0].upper() + s.vago[1:], "certeza": CERTO if saberes.get(s.id) else BOATO,
             "preco": c.informante_certo if saberes.get(s.id) else c.informante_boato} for s in hoje]


def para_contar(dela: dict[str, Any], saberes: dict[str, int], visto: str, fornalhas: Iterable[str], vestigios: Iterable[str], c: Constituicao = CONSTITUICAO) -> list[dict[str, Any]]:
    out = [{"id": s.id, "nome": s.nome, "paga": c.informante_repetida if saberes.get(s.id) else c.informante_novidade, "novidade": not saberes.get(s.id)}
           for s in SABERES if s.id not in dela["contou"] and conhece(s, visto, fornalhas)]
    quantos = len(list(vestigios))
    if quantos and PEDRA not in dela["contou"] or quantos >= MUITAS_PEDRAS and PEDRA * 2 not in dela["contou"]:
        out.append({"id": PEDRA, "nome": "As palavras gravadas que você achou", "paga": 0, "novidade": True})
    return out


def comprar(dela: dict[str, Any], sid: Any, ofertas: list[dict[str, Any]], moedas: int, mundo_id: str) -> tuple[int, str]:
    oferta = next((o for o in ofertas if o["id"] == sid), None) if isinstance(sid, str) else None
    if oferta is None:
        raise ErroDaInformante("isso ela não tem para vender hoje")
    if moedas < oferta["preco"]:
        raise ErroDaInformante(f"faltam {oferta['preco'] - moedas} moedas")
    dela["sabe"][sid] = oferta["certeza"]
    return oferta["preco"], dizer(_DE[sid], oferta["certeza"], mundo_id)


def contar(dela: dict[str, Any], sid: Any, assuntos: list[dict[str, Any]], saberes: dict[str, int], quantos_vestigios: int) -> tuple[int, str]:
    """Quem conta recebe, e o mundo passa a saber. Devolve (quanto ela paga, o que ela diz)."""
    a = next((x for x in assuntos if x["id"] == sid), None) if isinstance(sid, str) else None
    if a is None:
        raise ErroDaInformante("ela já ouviu isso de você, ou você ainda não viu")
    if sid == PEDRA:
        muitas = quantos_vestigios >= MUITAS_PEDRAS
        dela["contou"] += [x for x in ((PEDRA, PEDRA * 2) if muitas else (PEDRA,)) if x not in dela["contou"]]
        return 0, INFORMANTE_PEDRAS if muitas else INFORMANTE_PEDRA
    dela["contou"].append(sid)
    saberes[sid] = saberes.get(sid, 0) + 1
    falas = INFORMANTE_NOVIDADE if a["novidade"] else INFORMANTE_JA_SABIA
    return a["paga"], falas[_torto(_DE[sid], "") % len(falas)].replace("{nome}", a["nome"])


def fala(dela: dict[str, Any], dia: int) -> str:
    if not dela["contou"] and not dela["sabe"]:
        return INFORMANTE_PRIMEIRA
    return INFORMANTE_FUNDO[dia // 5 % len(INFORMANTE_FUNDO)] if dia % 5 == 0 else INFORMANTE_DIAS[dia % len(INFORMANTE_DIAS)]


def no_mapa(dela: dict[str, Any], visto: str, fornalhas: Iterable[str], mundo_id: str) -> list[tuple[str, str, andar.Ponto]]:
    """(ícone, nome, onde) do que ela contou e a pessoa ainda não foi ver."""
    out = []
    for sid, certeza in dela["sabe"].items():
        s = _DE.get(sid)
        if s is not None and not conhece(s, visto, fornalhas) and not mapa.viu(visto, s.pos):
            out.append(("mp_certo", s.nome, s.pos) if certeza == CERTO else ("mp_boato", "Dizem: " + s.vago, onde_dizem(s, mundo_id)))
    return out
