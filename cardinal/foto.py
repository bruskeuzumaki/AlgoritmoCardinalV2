"""A foto do mundo num formato próprio, que sobrevive às mudanças do código.

O mundo é um grafo de objetos. Aqui ele vira JSON puro (nomes de classe, campos e valores) e volta a ser grafo mesmo
que o código tenha mudado no meio:
  - campo novo no código: recebe o valor padrão, ou o de um mundo recém-criado;
  - campo que saiu do código: em dataclass é deixado de lado, nas outras classes fica guardado;
  - classe que mudou de nome ou de arquivo: entra em RENOMEADAS;
  - mudança de sentido (unidade, estrutura): entra em CONVERSOES, uma função por versão do formato;
  - REGRAS vêm sempre do código de hoje (Constituição, definições de classes e missões, criaturas novas).
    A foto guarda o que ACONTECEU, não as regras.

Ler uma foto não executa nada dela: só se criam objetos de classes do pacote `cardinal`. Ao contrário do pickle, um
arquivo adulterado não vira código.
"""

from __future__ import annotations

import base64
import copy
import dataclasses
import importlib
import json
import random
import zlib
from collections import Counter, defaultdict, deque
from typing import Any, Callable

from .constituicao import CONSTITUICAO, Constituicao

# 2 (27/12/2026): o histórico antigo mora no arquivo (arquivo.py). Nada muda na leitura; o número novo existe para que um código
# de antes RECUSE a foto, em vez de abri-la sem o começo das listas e repetir a numeração das peças.
# 3 (28/12/2026): os eventos da telemetria também saíram, e o Cardinal lê as somas. Um código de antes acharia que nada foi tentado.
FORMATO = 3
# "módulo.Classe" de antes -> de agora, sem o prefixo `cardinal.`
RENOMEADAS: dict[str, str] = {}
# formato antigo -> função que recebe o dicionário inteiro da foto e o devolve no formato seguinte.
# Os maços do arquivo passam por aqui também: neles a raiz é {"itens": [...]}, sem `ciclo`.
CONVERSOES: dict[int, Callable[[dict[str, Any]], dict[str, Any]]] = {1: lambda d: d, 2: lambda d: d}

_FABRICAS = {"int": int, "float": float, "list": list, "dict": dict, "set": set, "Counter": Counter}
_SIMPLES = (str, int, float, bool, type(None))


class ErroDaFoto(Exception):
    """A foto não pode ser lida com o código de hoje."""


# --- escrever ------------------------------------------------------------------------------------
def _nome(t: Any) -> str:
    if not t.__module__.startswith("cardinal."):
        raise ErroDaFoto(f"não sei guardar {t.__module__}.{t.__qualname__}")
    return f"{t.__module__[9:]}.{t.__qualname__}"


def _escrever_grafo(raiz: Any) -> dict[str, Any]:
    vezes: Counter = Counter()

    def contar(o: Any) -> None:
        if isinstance(o, _SIMPLES):
            return
        vezes[id(o)] += 1
        if vezes[id(o)] > 1 or callable(o):
            return
        if isinstance(o, dict):
            for k, v in o.items():
                contar(k)
                contar(v)
        elif isinstance(o, (list, tuple, set, frozenset, deque)):
            for v in o:
                contar(v)
        elif not isinstance(o, (bytes, random.Random)):
            for v in vars(o).values():
                contar(v)

    contar(raiz)
    # o mesmo objeto visto em dois lugares continua sendo um só depois de voltar
    marcados: dict[int, int] = {}
    tabela: list[Any] = []

    def corpo(o: Any) -> Any:
        if isinstance(o, dict):
            pares = [[valor(k), valor(v)] for k, v in o.items()]
            if type(o) is dict:
                return {"d": pares}
            if isinstance(o, defaultdict):
                f = o.default_factory
                return {"dd": pares, "f": f.__name__ if f in _FABRICAS.values() else _recusar(f)}
            return {"cn": pares} if type(o) is Counter else _recusar(o)
        if type(o) is list:
            return {"l": [valor(v) for v in o]}
        if type(o) is set:
            return {"s": [valor(v) for v in o]}
        if isinstance(o, deque):
            return {"q": [valor(v) for v in o], "m": o.maxlen}
        if isinstance(o, random.Random):
            v, estado, gauss = o.getstate()
            return {"r": [v, list(estado), gauss]}
        return {"o": _nome(type(o)), "c": {k: valor(v) for k, v in vars(o).items()}}

    def valor(o: Any) -> Any:
        if isinstance(o, _SIMPLES):
            return o
        if type(o) is tuple:
            return {"t": [valor(v) for v in o]}
        if type(o) is frozenset:
            return {"fs": [valor(v) for v in o]}
        if isinstance(o, bytes):
            return {"b": base64.b64encode(o).decode()}
        if callable(o) and hasattr(o, "__qualname__"):
            return {"fn": _nome(o)}
        if vezes[id(o)] < 2:
            return corpo(o)
        if id(o) not in marcados:
            marcados[id(o)] = len(tabela)
            tabela.append(None)
            tabela[marcados[id(o)]] = corpo(o)
        return {"@": marcados[id(o)]}

    return {"raiz": valor(raiz), "tabela": tabela}


def _recusar(o: Any) -> Any:
    raise ErroDaFoto(f"não sei guardar {o!r}")


def escrever(conteudo: dict[str, Any]) -> bytes:
    dados = {"formato": FORMATO, **_escrever_grafo(conteudo)}
    return zlib.compress(json.dumps(dados, ensure_ascii=False, separators=(",", ":")).encode(), 6)


# --- ler -------------------------------------------------------------------------------------------
def _achar(nome: str) -> Any:
    nome = RENOMEADAS.get(nome, nome)
    modulo, _, qual = nome.rpartition(".")
    try:
        achado = getattr(importlib.import_module(f"cardinal.{modulo}"), qual)
    except (ImportError, AttributeError, ValueError):
        raise ErroDaFoto(f"{nome} não existe mais no código: ponha o nome novo em RENOMEADAS") from None
    if getattr(achado, "__module__", "") != f"cardinal.{modulo}":
        raise ErroDaFoto(f"{nome} não é deste módulo")
    return achado


class _Leitor:
    def __init__(self, dados: dict[str, Any]) -> None:
        self.tabela = dados["tabela"]
        self.prontos: dict[int, Any] = {}
        self.objetos: list[Any] = []
        self.raiz = self.valor(dados["raiz"])

    def valor(self, d: Any) -> Any:
        if not isinstance(d, dict):
            return d
        if "@" in d:
            i = d["@"]
            if i not in self.prontos:
                self.prontos[i] = casca = self._casca(self.tabela[i])
                self._encher(casca, self.tabela[i])
            return self.prontos[i]
        if "t" in d:
            return tuple(self.valor(v) for v in d["t"])
        if "fs" in d:
            return frozenset(self.valor(v) for v in d["fs"])
        if "b" in d:
            return base64.b64decode(d["b"])
        if "fn" in d:
            f = _achar(d["fn"])
            if isinstance(f, type) or not callable(f):
                raise ErroDaFoto(f"{d['fn']} não é uma função")
            return f
        casca = self._casca(d)
        self._encher(casca, d)
        return casca

    def _casca(self, d: dict[str, Any]) -> Any:
        if "d" in d:
            return {}
        if "l" in d:
            return []
        if "s" in d:
            return set()
        if "q" in d:
            return deque(maxlen=d["m"])
        if "dd" in d:
            return defaultdict(_FABRICAS[d["f"]])
        if "cn" in d:
            return Counter()
        if "r" in d:
            return random.Random(0)
        t = _achar(d["o"])
        if not isinstance(t, type):
            raise ErroDaFoto(f"{d['o']} não é uma classe")
        o = object.__new__(t)
        self.objetos.append(o)
        return o

    def _encher(self, o: Any, d: dict[str, Any]) -> None:
        for marca in ("d", "dd", "cn"):
            if marca in d:
                for k, v in d[marca]:
                    o[self.valor(k)] = self.valor(v)
                return
        if "l" in d or "q" in d:
            o.extend(self.valor(v) for v in d.get("l", d.get("q")))
        elif "s" in d:
            o.update(self.valor(v) for v in d["s"])
        elif "r" in d:
            v, estado, gauss = d["r"]
            o.setstate((v, tuple(estado), gauss))
        else:
            # frozen também é preenchida: aqui só se devolve o que ela já era
            o.__dict__.update({k: self.valor(v) for k, v in d["c"].items()})


def _unicos(raiz: Any) -> dict[type, Any]:
    """Os objetos do mundo de que só existe um (gestores, registros), por classe."""
    achados: dict[type, list[Any]] = {}
    vistos: set[int] = set()
    pilha = [raiz]
    while pilha:
        o = pilha.pop()
        if isinstance(o, _SIMPLES) or id(o) in vistos:
            continue
        vistos.add(id(o))
        if isinstance(o, dict):
            pilha += [*o.keys(), *o.values()]
        elif isinstance(o, (list, tuple, set, frozenset, deque)):
            pilha += list(o)
        elif type(o).__module__.startswith("cardinal."):
            achados.setdefault(type(o), []).append(o)
            pilha += list(getattr(o, "__dict__", {}).values())
    return {t: l[0] for t, l in achados.items() if len(l) == 1}


def _completar(objetos: list[Any], raiz: Any, molde: Any) -> list[str]:
    """Campos que o código ganhou depois da foto. Devolve o que foi completado."""
    de_hoje, da_foto = _unicos(molde), _unicos(raiz)
    memo: dict[int, Any] = {id(o): da_foto[t] for t, o in de_hoje.items() if t in da_foto}
    memo[id(CONSTITUICAO)] = CONSTITUICAO
    feitos: set[str] = set()
    for o in objetos:
        t = type(o)
        tem = o.__dict__
        if dataclasses.is_dataclass(t):
            campos = {f.name: f for f in dataclasses.fields(t)}
            for sobra in [k for k in tem if k not in campos]:
                del tem[sobra]
            for nome, f in campos.items():
                if nome in tem:
                    continue
                if f.default is not dataclasses.MISSING:
                    tem[nome] = f.default
                elif f.default_factory is not dataclasses.MISSING:
                    tem[nome] = f.default_factory()
                else:
                    raise ErroDaFoto(f"{t.__name__}.{nome} é novo e não tem valor padrão: dê um padrão ou escreva uma conversão")
                feitos.add(f"{t.__name__}.{nome}")
        elif t in de_hoje:
            for nome, v in vars(de_hoje[t]).items():
                if nome not in tem:
                    tem[nome] = copy.deepcopy(v, memo)       # ligado aos gestores da foto, não aos do molde
                    feitos.add(f"{t.__name__}.{nome}")
    return sorted(feitos)


def _atualizar_regras(ciclo: Any, molde: Any) -> None:
    """As regras são as do código de hoje; conteúdo novo entra, e o que já estava no mundo fica."""
    for nome in ("classes", "missoes"):
        velho, novo = getattr(ciclo, nome), getattr(molde, nome)
        velho._defs = {**velho._defs, **novo._defs}
    for chave, versoes in molde.catalogo._v.items():
        ciclo.catalogo._v.setdefault(chave, copy.deepcopy(versoes))
    for nome in ("aberto", "estouro", "mutacao", "adaptacao", "mare"):
        velho, novo = getattr(ciclo, nome), getattr(molde, nome)
        for campo, v in vars(novo).items():
            if isinstance(v, dict):
                for k, x in v.items():
                    getattr(velho, campo).setdefault(k, copy.deepcopy(x))


def ler(dados: bytes, molde: Any) -> tuple[dict[str, Any], list[str]]:
    """(conteúdo, campos completados). `molde` é um ciclo recém-criado com o código de hoje."""
    d = _abrir(dados)
    try:
        leitor = _Leitor(d)
        conteudo = leitor.raiz
        ciclo = conteudo["ciclo"]
        feitos = _completar(leitor.objetos, ciclo, molde)
    except (KeyError, IndexError, TypeError, ValueError, RecursionError) as e:
        raise ErroDaFoto(f"a foto não abriu ({type(e).__name__}: {e})") from None
    for o in leitor.objetos:
        for k, v in o.__dict__.items():
            if type(v) is Constituicao:
                o.__dict__[k] = CONSTITUICAO
    _atualizar_regras(ciclo, molde)
    return conteudo, feitos


def ler_itens(dados: bytes) -> list[Any]:
    """Um maço do arquivo (arquivo.py), no mesmo formato da foto e com a mesma tolerância a mudança de código."""
    d = _abrir(dados)
    try:
        leitor = _Leitor(d)
        _completar(leitor.objetos, None, None)
        return leitor.raiz["itens"]
    except (KeyError, IndexError, TypeError, ValueError, RecursionError) as e:
        raise ErroDaFoto(f"o maço não abriu ({type(e).__name__}: {e})") from None


def _abrir(dados: bytes) -> dict[str, Any]:
    try:
        d = json.loads(zlib.decompress(dados))
        formato = d["formato"]
    except (zlib.error, ValueError, KeyError, TypeError) as e:
        raise ErroDaFoto(f"a foto está danificada ({type(e).__name__})") from None
    if formato > FORMATO:
        raise ErroDaFoto(f"a foto é do formato {formato} e este código só conhece até o {FORMATO}: atualize o código")
    while formato < FORMATO:
        if formato not in CONVERSOES:
            raise ErroDaFoto(f"falta a conversão do formato {formato}")
        d = CONVERSOES[formato](d)
        formato += 1
    return d


def conferir(ciclo: Any) -> None:
    """Um dia de ensaio numa cópia: se o mundo não anda com o código de hoje, é melhor saber antes de abri-lo."""
    try:
        copy.deepcopy(ciclo).passo()
    except Exception as e:
        raise ErroDaFoto(f"o mundo abriu, mas não consegue avançar um dia ({type(e).__name__}: {e})") from e
