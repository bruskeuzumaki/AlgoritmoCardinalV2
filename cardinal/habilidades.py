"""Habilidades: o que cada classe permite fazer em combate.

Três tipos, de propósito:
  - combate: do especialista; não gasta recurso de forja e vale com qualquer arma.
  - oficio:  habilidade de ferreiro de efeito pequeno em combate (ler a arma).
  - hibrida: poder que vem da MAESTRIA DA FORJA: só funciona com a arma que o próprio
             personagem forjou, gasta "calor da forja" e cresce com a raridade e a
             qualidade dessa arma.

O ferreiro lutador perde do especialista no combate puro, e ganha onde pode usar a
própria obra e o calor da forja. As potências abaixo são marcas de calibração; o teto
total vem da Constituição (`habilidade_potencia_max`).

As fichas moram em mundos/<mundo>/habilidades.json. `no_mundo`: só existe na luta por alvo, no mundo aberto, e ainda não tem
gesto desenhado; as que não têm gesto nem isso são passivas.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from . import acervo

EFEITOS = ("dano", "investida", "defesa", "colher", "area", "fornalha", "marca", "laco", "passo", "recuo", "cura", "repique", "coro", "chamar", "guarda", "folego", "reparo")


@dataclass(frozen=True)
class Tecnica:
    """Como uma habilidade funciona na luta por alvo."""
    recarga: float
    conjuracao: float = 0.0
    alcance_min: float = 0.0
    alcance_max: float = 3.5      # o alcance do corpo (combate_classico.ALCANCE_CORPO)
    efeito: str = "dano"
    duracao: float = 0.0
    raio: float = 0.0
    valor: float = 0.0            # vida curada, metros de um salto ou parte de um aumento, conforme o efeito
    custa: float = 0.0            # da reserva do caminho (Calor, Voz)
    ganha: float = 0.0
    surpresa: float = 1.0         # quanto multiplica em quem ainda não viu a pessoa
    interrompe: bool = False      # faz o bicho esquecer o golpe pesado
    a_distancia: bool = False


@dataclass(frozen=True)
class Habilidade:
    id: str
    nome: str
    tipo: str                         # "combate" | "oficio" | "hibrida"
    potencia: float                   # bônus de poder (somado ao multiplicador 1.0)
    custo_calor: float = 0.0
    exige_obra_propria: bool = False  # só vale com arma forjada pelo próprio personagem
    arma_minima: Optional[str] = None  # raridade mínima da arma (qualquer arma)
    gesto: Optional[str] = None       # gesto da VR que a ativa (a validar no simulador de combate)
    no_mundo: bool = False
    texto: str = ""
    tecnica: Optional[Tecnica] = None

    @property
    def ativa(self) -> bool:
        return self.gesto is not None or self.no_mundo


def conferir(xs: Any) -> dict[str, Habilidade]:
    numero = (int, float)
    campos = {f: None for f in Tecnica.__dataclass_fields__}
    out = {}
    for x in acervo.fichas(xs, "habilidade", {"nome": str, "tipo": str, "potencia": numero},
                           ("custo_calor", "exige_obra_propria", "arma_minima", "gesto", "no_mundo", "texto", "tecnica")):
        quem, t = f"habilidade {x['id']!r}", x.get("tecnica")
        if x["tipo"] not in ("combate", "oficio", "hibrida"):
            raise acervo.ErroNoAcervo(f"{quem}: tipo desconhecido")
        if t is not None:
            if not isinstance(t, dict) or t.keys() - campos.keys() or t.get("efeito", "dano") not in EFEITOS or not isinstance(t.get("recarga"), numero):
                raise acervo.ErroNoAcervo(f"{quem}: técnica torta: {t!r}")
        if x.get("no_mundo") and t is None:
            raise acervo.ErroNoAcervo(f"{quem}: o que só existe no mundo precisa de técnica")
        out[x["id"]] = Habilidade(**{**x, "tecnica": Tecnica(**t) if t is not None else None})
    return out


HABILIDADES: dict[str, Habilidade] = conferir(acervo.ler("habilidades"))
