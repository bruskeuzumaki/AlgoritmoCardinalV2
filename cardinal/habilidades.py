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

from dataclasses import dataclass, field
from typing import Any, Optional

from . import acervo

EFEITOS = ("dano", "investida", "defesa", "colher", "area", "fornalha", "marca", "laco", "passo", "recuo", "cura", "repique", "coro", "chamar", "guarda", "folego", "reparo",
           # A1.2 (20/12/2026), a árvore nova do degrau Normal
           "lento", "firme", "devolve", "provocar", "proteger", "ficar", "queima", "armadilha", "rastro", "escudo", "represa", "jeito")
# O que um jeito (a escolha do nível 7) pode mexer, e até quanto: cada valor é a mudança relativa (0.15 = 15% a mais; negativo, a menos).
# O jeito é um jeito de jogar, não força extra: o teto é baixo de propósito e as duas escolhas de uma classe se compensam.
JEITOS = {
    "dano": "o que a pessoa fere, em tudo", "dano_um": "o que fere um alvo só (golpe comum e artes de um alvo)",
    "toma": "o que apanha", "corre": "a velocidade de corrida", "alcance": "o alcance do que fere de longe",
    "ritmo": "a velocidade do golpe comum", "area": "o raio das artes em área e das curas em área",
    "cura_um": "a cura num só", "cura_area": "a cura em área",
}
JEITO_MAX = 0.35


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
    linha: bool = False           # area: fere tudo numa linha (do corpo até alcance_max, com `raio` de largura), em vez de um círculo
    para_gente: bool = False      # colher: devolve o calor a um aliado em vez de tirá-lo do bicho (Calor Emprestado)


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
    faz: str = ""                     # o que ela faz, sem poesia, para quem está escolhendo a classe; {duracao} vem da técnica
    tecnica: Optional[Tecnica] = None
    jeito: Optional[dict[str, float]] = field(default=None, compare=False, hash=False)   # só nas habilidades de efeito "jeito" (passivas): o que mudam, ver JEITOS

    @property
    def ativa(self) -> bool:
        return self.gesto is not None or self.no_mundo


def conferir(xs: Any) -> dict[str, Habilidade]:
    numero = (int, float)
    campos = {f: None for f in Tecnica.__dataclass_fields__}
    out = {}
    for x in acervo.fichas(xs, "habilidade", {"nome": str, "tipo": str, "potencia": numero},
                           ("custo_calor", "exige_obra_propria", "arma_minima", "gesto", "no_mundo", "texto", "faz", "tecnica", "jeito")):
        quem, t = f"habilidade {x['id']!r}", x.get("tecnica")
        if x["tipo"] not in ("combate", "oficio", "hibrida"):
            raise acervo.ErroNoAcervo(f"{quem}: tipo desconhecido")
        if t is not None:
            if not isinstance(t, dict) or t.keys() - campos.keys() or t.get("efeito", "dano") not in EFEITOS or not isinstance(t.get("recarga"), numero):
                raise acervo.ErroNoAcervo(f"{quem}: técnica torta: {t!r}")
        if x.get("no_mundo") and t is None:
            raise acervo.ErroNoAcervo(f"{quem}: o que só existe no mundo precisa de técnica")
        j = x.get("jeito")
        if (t is not None and t.get("efeito") == "jeito") != (j is not None):
            raise acervo.ErroNoAcervo(f"{quem}: jeito e efeito de jeito andam juntos")
        if j is not None:
            if not isinstance(j, dict) or not j or j.keys() - JEITOS.keys() or any(isinstance(v, bool) or not isinstance(v, numero) or abs(v) > JEITO_MAX for v in j.values()):
                raise acervo.ErroNoAcervo(f"{quem}: jeito torto: {j!r}")
            if x.get("no_mundo") or x.get("gesto"):
                raise acervo.ErroNoAcervo(f"{quem}: jeito é passivo")
        if t is not None:
            if t.get("efeito") in ("lento", "proteger") and not 0.0 <= t.get("valor", 0.0) <= 1.0:
                raise acervo.ErroNoAcervo(f"{quem}: o valor de {t['efeito']} é uma fração, de 0 a 1")
            if t.get("para_gente") and t.get("efeito") != "colher":
                raise acervo.ErroNoAcervo(f"{quem}: só o colher pode dar a um aliado")
            if t.get("efeito") == "devolve" and not t.get("interrompe"):
                raise acervo.ErroNoAcervo(f"{quem}: o que devolve recarga interrompe")
            if any(isinstance(v, str) for k, v in t.items() if k != "efeito"):
                raise acervo.ErroNoAcervo(f"{quem}: técnica torta: {t!r}")
        if t is not None and t.get("efeito") in ("represa", "jeito") and (x.get("no_mundo") or x.get("gesto")):
            raise acervo.ErroNoAcervo(f"{quem}: a represa e o jeito não se usam, valem sempre")
        if t is not None and t.get("efeito") == "area" and t.get("duracao", 0) > 0 and not t.get("valor", 0) > 0:
            raise acervo.ErroNoAcervo(f"{quem}: área que dura precisa dizer quanto fere a cada segundo (valor)")
        if t is not None and t.get("efeito") == "represa" and not (t.get("duracao", 0) > 0 and t.get("valor", 0) > 0):
            raise acervo.ErroNoAcervo(f"{quem}: a represa precisa de duração e valor")
        try:
            x = {**x, "faz": x.get("faz", "").format(**{"duracao": f"{(t or {})['duracao']:g}".replace(".", ",")} if "duracao" in (t or {}) else {})}
        except (KeyError, ValueError, IndexError):
            raise acervo.ErroNoAcervo(f"{quem}: `faz` só pode citar {{duracao}}, e a técnica precisa ter uma") from None
        out[x["id"]] = Habilidade(**{**x, "tecnica": Tecnica(**t) if t is not None else None})
    return out


HABILIDADES: dict[str, Habilidade] = conferir(acervo.ler("habilidades"))
