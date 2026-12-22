"""O acervo: o conteúdo de um mundo em arquivos, fora do código (decisão 5 da arquitetura, autorizada pelo autor em 17/12/2026).

O núcleo não sabe que está em Veldrava. Cada mundo é uma pasta em `mundos/`, e outro jogo sobre o mesmo núcleo é outra pasta:
a variável CARDINAL_MUNDO escolhe qual. Já moram aqui: criaturas e materiais, contratos e chamados, habilidades e caminhos, e o desenho do primeiro Andar (`andar1/`). As falas, as receitas e as
habilidades ainda vêm do código, e passam uma família de cada vez.
Um arquivo torto não abre o servidor: o erro diz o arquivo, a linha de conteúdo e o que falta, para quem escreve sem programar.
"""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterable, Iterator

MUNDOS = Path(__file__).resolve().parents[1] / "mundos"
MUNDO = os.environ.get("CARDINAL_MUNDO", "veldrava")


class ErroNoAcervo(ValueError):
    """O conteúdo não serve. A mensagem é para quem o escreveu."""


def ler(nome: str, mundo: str = "", mundos: Path = MUNDOS) -> Any:
    caminho = mundos / (mundo or MUNDO) / f"{nome}.json"
    try:
        return json.loads(caminho.read_text(encoding="utf-8"), object_pairs_hook=lambda pares: _sem_repetir(pares, caminho))
    except FileNotFoundError:
        raise ErroNoAcervo(f"falta o arquivo {caminho}") from None
    except json.JSONDecodeError as e:
        raise ErroNoAcervo(f"{caminho}, linha {e.lineno}: {e.msg}") from None


@contextmanager
def conferindo(nome: str) -> Iterator[None]:
    """Em volta de quem monta objetos a partir de `nome`.json: campo que falta ou dado torto vira erro com o nome do arquivo."""
    try:
        yield
    except KeyError as e:
        raise ErroNoAcervo(f"{nome}.json: falta o campo {e.args[0]!r}") from None
    except (TypeError, ValueError, IndexError) as e:
        raise ErroNoAcervo(f"{nome}.json: dado torto ({e})") from None


def _sem_repetir(pares: list[tuple[str, Any]], caminho: Path) -> dict[str, Any]:
    d = dict(pares)
    if len(d) != len(pares):
        raise ErroNoAcervo(f"{caminho}: um campo aparece duas vezes em {str(d)[:80]}")
    return d


def fichas(xs: Any, oque: str, campos: dict[str, Any], opcionais: Iterable[str] = ()) -> list[dict[str, Any]]:
    """Confere uma lista de fichas com `id`: nada falta, nada sobra, nada se repete, e cada campo é do tipo certo."""
    if not isinstance(xs, list):
        raise ErroNoAcervo(f"{oque}: era para ser uma lista")
    vistos: set[str] = set()
    for x in xs:
        quem = f"{oque} {x.get('id', '(sem id)')!r}" if isinstance(x, dict) else f"{oque}: {x!r}"
        if not isinstance(x, dict) or not isinstance(x.get("id"), str) or not x["id"]:
            raise ErroNoAcervo(f"{quem}: cada ficha precisa de um id")
        if x["id"] in vistos:
            raise ErroNoAcervo(f"{quem}: o id se repete")
        vistos.add(x["id"])
        if faltam := campos.keys() - x.keys():
            raise ErroNoAcervo(f"{quem}: falta {', '.join(sorted(faltam))}")
        if sobram := x.keys() - campos.keys() - set(opcionais) - {"id"}:
            raise ErroNoAcervo(f"{quem}: campo desconhecido: {', '.join(sorted(sobram))}")
        for k, tipo in campos.items():
            if not isinstance(x[k], tipo) or isinstance(x[k], bool) and tipo is not bool:
                raise ErroNoAcervo(f"{quem}: {k} não pode ser {x[k]!r}")
    return xs
