"""Os caminhos que uma pessoa pode escolher ao acordar, e o que cada um tem de só seu.

As fichas moram em mundos/<mundo>/caminhos.json. Todo caminho paga o que ganha: quem fere de longe se fere mais fácil, quem faz
muito estrago faz muito barulho. Nenhum tem mais poder que os outros do mesmo degrau (estudos/caminhos.py mede).
  toque    o golpe comum: alcance, força, intervalo. Quem toca de longe precisa parar para tocar.
  folego   a reserva própria (o Calor do mago, a Voz da sacerdotisa): como enche, como esvazia e o que acontece no excesso.
  fere     quanto a pessoa sofre de cada golpe; barulho, quanto se faz ouvir.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from . import acervo
from .combate import Arma
from .habilidades import HABILIDADES
from .raridade import RARIDADES

NAS_MAOS = ("espada", "cajado", "arco", "sino")


@dataclass(frozen=True)
class Toque:
    alcance: float
    forca: float
    cada: float
    ganha: float = 0.0


@dataclass(frozen=True)
class Reserva:
    nome: str
    comeca: float
    repouso: float                # para onde vai quando ninguém luta
    volta: float                  # por segundo, até o repouso
    na_luta: float = 0.0          # por segundo, lutando
    transborda: float = 0.0       # a vida que se perde ao passar de 100
    em_brasa: float = 101.0       # daqui para cima fere mais, e se queima
    brasa_forca: float = 0.0
    brasa_custa: float = 0.0
    do_fogo: float = 0.0          # por segundo, junto de uma fornalha
    ate_do_fogo: float = 0.0


@dataclass(frozen=True)
class Caminho:
    id: str
    nome: str
    dom: str
    texto: str
    classe: str
    nivel: int
    arma: Arma
    habilidades: tuple[str, ...]
    calor: float
    na_mao: str
    fere: float = 1.0
    barulho: float = 1.0
    toque: Optional[Toque] = None
    folego: Optional[Reserva] = None
    no_mundo: bool = False        # só se joga na luta por alvo


def conferir(xs: Any) -> dict[str, Caminho]:
    out = {}
    for x in acervo.fichas(xs, "caminho", {"nome": str, "dom": str, "texto": str, "classe": str, "nivel": int, "arma": dict, "habilidades": list, "calor": (int, float), "na_mao": str},
                           ("fere", "barulho", "toque", "folego", "no_mundo")):
        quem = f"caminho {x['id']!r}"
        if x["classe"] not in RARIDADES or x["arma"].get("raridade") not in RARIDADES or x["na_mao"] not in NAS_MAOS:
            raise acervo.ErroNoAcervo(f"{quem}: classe, arma ou o que leva na mão não existe")
        if not x["habilidades"] or any(h not in HABILIDADES for h in x["habilidades"]):
            raise acervo.ErroNoAcervo(f"{quem}: habilidade que não existe")
        if any(HABILIDADES[h].no_mundo for h in x["habilidades"]) and not x.get("no_mundo"):
            raise acervo.ErroNoAcervo(f"{quem}: tem habilidade que só existe no mundo, e não diz no_mundo")
        try:
            toque, folego = Toque(**x["toque"]) if "toque" in x else None, Reserva(**x["folego"]) if "folego" in x else None
        except TypeError as e:
            raise acervo.ErroNoAcervo(f"{quem}: {e}") from None
        if any(HABILIDADES[h].tecnica is not None and HABILIDADES[h].tecnica.custa for h in x["habilidades"]) and folego is None:
            raise acervo.ErroNoAcervo(f"{quem}: gasta uma reserva que não tem")
        a = x["arma"]
        out[x["id"]] = Caminho(**{**x, "arma": Arma(a["raridade"], float(a["qualidade"]), bool(a.get("propria"))), "habilidades": tuple(x["habilidades"]), "toque": toque, "folego": folego})
    return out


CAMINHOS: dict[str, Caminho] = conferir(acervo.ler("caminhos"))
