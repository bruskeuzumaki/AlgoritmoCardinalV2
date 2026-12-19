"""O previsor: o Cardinal aprende com lutas de mentira o que acontece depois de mexer na dificuldade de um campo.

Antes ele só dizia a direção ("vai cair menos"). Agora diz quanto: dado quanto se cai hoje num campo e o passo que se propõe, uma rede
pequena estima a queda de depois, com faixa. A rede é treinada fora do jogo (`estudos/treinar_previsor.py`, nas lutas do motor), e aqui
só se faz a conta: biblioteca padrão, sem nada para instalar. Os pesos moram em `mundos/<mundo>/previsor.json`, com a medida de quanto
ele erra em lutas que nunca viu.
  - Só recebe agregados: a queda do campo, o bicho do campo e o passo. Nunca gente, classe ou conversa.
  - É conselheiro, não juiz: a previsão entra na proposta, e quem decide continua sendo a pessoa (cardinal.md, regra 1).
  - A faixa não é fórmula de livro: sai do quanto ele errou, em campos de mentira que não serviram para treinar, onde a queda era parecida e jogava tanta gente por dia.
  - Sem arquivo, ou com arquivo torto que o acervo recusa, ele cala e o conselho volta à direção só. Nunca inventa número.
  - Treinado em mentira, vale como mentira até a regra 22 de cardinal.md: o placar do mundo real diz se ele acerta com gente.
"""

from __future__ import annotations

import math
from typing import Any, Optional

from . import acervo

CAI_MIN, CAI_MAX = 0.005, 0.995       # fora disto o logit explode: 0% e 100% de uma amostra não são certeza
Z = 1.96


def logit(p: float) -> float:
    p = min(max(p, CAI_MIN), CAI_MAX)
    return math.log(p / (1.0 - p))


def sigmoide(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x)) if x >= 0 else math.exp(x) / (1.0 + math.exp(x))


def tracos(bichos: list[str], bicho: str, queda: float, razao: float) -> list[float]:
    """O que a rede enxerga: qual bicho, quanto se cai hoje (em logit) e o tamanho do passo (em log). Nada mais."""
    l, r = logit(queda), math.log(razao)
    return [1.0 if b == bicho else 0.0 for b in bichos] + [l, r, l * r]


def suave(x: float) -> float:
    """softplus: sempre positivo."""
    return x + math.log1p(math.exp(-x)) if x > 0 else math.log1p(math.exp(x))


def _passa(rede: dict[str, Any], x: list[float], passo: float) -> float:
    """O que a rede soma ao logit: o passo (em log) vezes uma inclinação sempre positiva. Mais difícil nunca faz cair menos."""
    oculta = [math.tanh(b + sum(w * v for w, v in zip(linha, x))) for linha, b in zip(rede["w1"], rede["b1"])]
    return passo * suave(rede["b2"] + sum(w * h for w, h in zip(rede["w2"], oculta)))


class Previsor:
    def __init__(self, ficha: dict[str, Any]) -> None:
        self.bichos: list[str] = list(ficha["bichos"])
        self.redes: list[dict[str, Any]] = list(ficha["redes"])
        self.faixas: dict[str, Any] = dict(ficha["faixas"])
        self.medidas: dict[str, Any] = dict(ficha.get("medidas", {}))
        self._conferir()

    def _conferir(self) -> None:
        """Ficha torta é recusada inteira aqui, e não dentro de uma previsão no meio do ciclo do servidor."""
        def bom(x: Any) -> bool:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and abs(x) < 1e3
        entra = len(self.bichos) + 3
        if not self.bichos or not self.redes:
            raise acervo.ErroNoAcervo("previsor: faltam bichos ou redes")
        for r in self.redes:
            w1, b1, w2 = r["w1"], r["b1"], r["w2"]
            if not (w1 and len(w1) == len(b1) == len(w2)) or any(len(l) != entra for l in w1) or not all(bom(v) for l in w1 for v in l) \
                    or not all(bom(v) for v in (*b1, *w2, r["b2"])):
                raise acervo.ErroNoAcervo("previsor: uma rede não tem o tamanho certo ou tem número inválido")
        f = self.faixas
        linhas, colunas = len(f["limites_das_pessoas"]) + 1, len(f["limites_da_queda"]) + 1
        if len(f["sobra"]) != linhas or any(len(l) != colunas or any(len(c) != 2 or not all(bom(v) for v in c) for c in l) for l in f["sobra"]):
            raise acervo.ErroNoAcervo("previsor: a tabela de faixas não bate com os limites")

    def _delta(self, bicho: str, queda: float, razao: float) -> tuple[float, float]:
        """(média, desvio) do que a rede soma ao logit da queda. O desvio é a discordância entre as redes do conjunto."""
        x = tracos(self.bichos, bicho, queda, razao)
        d = [_passa(r, x, math.log(razao)) for r in self.redes]
        m = sum(d) / len(d)
        return m, math.sqrt(sum((v - m) ** 2 for v in d) / len(d))

    def _sobra(self, depois: float, pessoas: int) -> tuple[float, float]:
        """Quanto a previsão errou, para baixo e para cima, em 95% dos campos de mentira de queda parecida e com tanta gente jogando."""
        f = self.faixas
        i = sum(depois >= e for e in f["limites_da_queda"])
        j = sum(pessoas >= e for e in f["limites_das_pessoas"])
        return f["sobra"][j][i]

    def prever(self, bicho: str, queda: float, de: float, para: float, pessoas: int) -> Optional[dict[str, Any]]:
        """A queda de quem luta sozinho depois de a dificuldade ir de `de` para `para`, partindo de `queda`, vista com até `pessoas` num dia."""
        if bicho not in self.bichos or de <= 0 or para <= 0 or pessoas <= 0:
            return None
        m, s = self._delta(bicho, queda, para / de)
        depois = sigmoide(logit(queda) + m)
        if queda >= CAI_MIN:              # o limite de 0,5% não pode fazer aliviar parecer subir, nem endurecer parecer descer
            depois = min(depois, queda) if para < de else max(depois, queda) if para > de else depois
        baixo, alto = self._sobra(depois, pessoas)
        return {"queda_agora": round(queda, 3), "queda_depois": round(depois, 3), "faixa": [round(max(0.0, depois + baixo), 3), round(min(1.0, depois + alto), 3)],
                "discordancia": round(s, 3)}


def carregar(mundo: str = "") -> Optional[Previsor]:
    """O previsor do mundo, ou nada. Arquivo ausente é normal; arquivo torto também não derruba o servidor."""
    try:
        ficha = acervo.ler("previsor", mundo)
        return Previsor(ficha)
    except (acervo.ErroNoAcervo, KeyError, TypeError, ValueError, AttributeError):
        return None
