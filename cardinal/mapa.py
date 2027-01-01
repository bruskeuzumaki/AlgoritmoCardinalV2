"""O mapa: onde cada bicho vive, o que cada pessoa já viu e para onde uma missão aponta.

As REGIÕES são os campos de caça. Uma missão aceita marca a região inteira, nunca um ponto: diz para onde ir e deixa o procurar
para quem joga. O mapa de cada pessoa começa em branco e se desenha por onde ela anda. Lugar que ela não viu não aparece, e nada
aqui avisa que há algo a descobrir.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

from . import acervo, andar
from .bestiario import BESTIARIO
from .masmorra import BOCA
from .vestigios import VESTIGIOS

# o mapa do Andar inteiro: o canto sudoeste e o lado, em metros (a mesma imagem de gerar_terras.py)
CANTO, LADO = andar.CANTO, andar.LADO
CELULAS = 128
CELULA = LADO / CELULAS
VISTA = 17.0                      # m: até onde os olhos desenham dentro do vale
VISTA_NO_ABERTO = 46.0            # nas terras largas enxerga-se mais longe
_ANTIGA = ((-80.0, -40.0), 32, 5.0)        # a grade de quando só havia o vale: canto, células, tamanho
PONTOS_POR_REGIAO = 3
NOMES = {m.id: m.nome for m in BESTIARIO}


@dataclass(frozen=True)
class Regiao:
    id: str
    nome: str
    centro: tuple[float, float]
    raio: float
    nativo: str                   # quem vive ali
    vida: float = 1.0             # quanta vida os bichos de lá têm, comparados aos do pé da vila


# Os campos e os lugares moram em mundos/<mundo>/andar1/regioes.json (decisão 5 da arquitetura).
_D = acervo.ler("andar1/regioes")
with acervo.conferindo("andar1/regioes"):
    REGIOES = {z: tuple(Regiao(r["id"], r["nome"], (float(r["centro"][0]), float(r["centro"][1])), float(r["raio"]), r["nativo"], float(r.get("vida", 1.0))) for r in rs) for z, rs in _D["regioes"].items()}
    if torto := [r.id for rs in REGIOES.values() for r in rs if not 0.1 <= r.vida <= 10.0]:
        raise acervo.ErroNoAcervo(f"andar1/regioes.json: vida fora de 0,1 a 10 em {', '.join(torto)}")
VIDA_DO_CAMPO = {r.id: r.vida for rs in REGIOES.values() for r in rs}


def _lugares(xs: list[dict[str, Any]]) -> tuple[tuple[str, str, tuple[float, float]], ...]:
    """`ref` aponta para o que já tem dono em outro arquivo: a boca da masmorra e os lugares do Andar."""
    saida: list[tuple[str, str, tuple[float, float]]] = []
    for x in xs:
        if x.get("ref") == "andar.lugares":
            saida.extend(andar.LUGARES)
        elif x.get("ref") == "masmorra.boca":
            saida.append((x["icone"], x["nome"], BOCA))
        elif "ref" in x:
            raise acervo.ErroNoAcervo(f"andar1/regioes.json: lugar {x.get('nome', '?')!r} aponta para {x['ref']!r}, que não existe")
        else:
            saida.append((x["icone"], x["nome"], (float(x["onde"][0]), float(x["onde"][1]))))
    return tuple(saida)


# (ícone, nome, onde). Os da vila todo mundo conhece; os outros só entram no mapa de quem passou por perto
with acervo.conferindo("andar1/regioes"):
    DA_VILA = _lugares(_D["da_vila"])
    LUGARES = {z: _lugares(xs) for z, xs in _D["lugares"].items()}


def onde(pos: tuple[float, float]) -> str:
    """O lugar em que alguém está, com um nome que serve para contar."""
    r = next((r for rs in REGIOES.values() for r in rs if math.dist(pos, r.centro) <= r.raio), None)       # as regiões de cada ladrilho cabem no retângulo dele: não se cruzam
    if r is not None:
        return r.id
    if math.hypot(*pos) < 26:
        return "vila"
    if math.dist(pos, andar.LUGARES[0][2]) < 60:
        return "pouso"
    return "estrada" if min(andar.distancia(pos, c) for c in andar.TODOS_OS_CAMINHOS) < 7 else "ermo"


def regiao_de(monstro: str, zona: str) -> Optional[Regiao]:
    return next((r for r in REGIOES.get(zona, ()) if r.nativo == monstro), None)


def regioes_da_missao(aceito: dict[str, Any]) -> list[str]:
    """Para onde a missão aponta. Caçada sem bicho certo vale em qualquer campo da zona."""
    if aceito["tipo"] == "chegar":
        return [aceito["regiao"]]
    if aceito["tipo"] != "caca":
        return []
    return [r.id for r in REGIOES.get(aceito["zona"], ()) if not aceito.get("monstro") or r.nativo == aceito["monstro"]]


def publicas(zona: str) -> list[dict[str, Any]]:
    return [{"id": r.id, "nome": r.nome, "pos": list(r.centro), "raio": r.raio, "nativo": NOMES[r.nativo]} for r in REGIOES.get(zona, ())]


# --- o que a pessoa já viu ---------------------------------------------------------------------------------------
# O Andar é uma grade de LADRILHOS de LADO metros; o de origem (0, 0) é o vale e as terras de hoje, e os outros se contam a partir dele
# (índices com sinal: oeste e sul são negativos). Cada ladrilho tem CELULAS x CELULAS células, um bit por célula, linha 0 = sul.
# Guardado assim: "a2:" e, para cada ladrilho em que a pessoa já viu algo, "ti,tj=hex", separados por ";". Ladrilho vazio não se guarda.
# Os formatos de antes ("a1:hex", a grade só do vale e a do Andar sozinho) são lidos como o ladrilho de origem.
Ladrilho = tuple[int, int]
ORIGEM: Ladrilho = (0, 0)
MARCA_A1 = "a1:"
MARCA = "a2:"                     # como começa um mapa desenhado nesta grade


def _global(pos: tuple[float, float]) -> tuple[int, int]:
    """A célula de `pos` contada a partir do canto do ladrilho de origem, sem limite."""
    return math.floor((pos[0] - CANTO[0]) / CELULA), math.floor((pos[1] - CANTO[1]) / CELULA)


def ladrilho(pos: tuple[float, float]) -> Ladrilho:
    gi, gj = _global(pos)
    return gi // CELULAS, gj // CELULAS


def canto_do(t: Ladrilho) -> tuple[float, float]:
    """O canto sudoeste de um ladrilho, em metros."""
    return CANTO[0] + t[0] * LADO, CANTO[1] + t[1] * LADO


def celula(pos: tuple[float, float]) -> tuple[int, int]:
    """A célula de `pos` dentro do ladrilho em que ela está."""
    gi, gj = _global(pos)
    return gi % CELULAS, gj % CELULAS


def _hexa(texto: str) -> int:
    """Um mapa de ladrilho em hexadecimal. Texto torto, negativo ou maior que a grade vale zero: nunca dá célula que a pessoa não viu."""
    try:
        bits = int(texto, 16)
    except ValueError:
        return 0
    return bits if 0 <= bits < 1 << CELULAS * CELULAS else 0


def _bits(visto: str) -> dict[Ladrilho, int]:
    """Lê o mapa guardado. Os de antes das terras largas e do Andar em ladrilhos são passados para esta grade: ninguém perde o que já desenhou.
    O que estiver torto no texto é descartado, e o resto se aproveita."""
    if not visto or not isinstance(visto, str):
        return {}
    if visto.startswith(MARCA):
        feito: dict[Ladrilho, int] = {}
        for parte in filter(None, visto[len(MARCA):].split(";")):
            t, _, hexa = parte.partition("=")
            ti, _, tj = t.partition(",")
            try:
                chave = (int(ti), int(tj))
            except ValueError:
                continue
            if (bits := _hexa(hexa)):
                feito[chave] = bits
        return feito
    if visto.startswith(MARCA_A1):
        bits = _hexa(visto[len(MARCA_A1):])
        return {ORIGEM: bits} if bits else {}
    antigo, v, (canto, n, lado) = _hexa(visto) if len(visto) <= 4 * 32 * 32 else 0, 0, _ANTIGA
    for j in range(n):
        for i in range(n):
            if antigo >> (j * n + i) & 1:
                gi, gj = _global((canto[0] + (i + 0.5) * lado, canto[1] + (j + 0.5) * lado))
                if ladrilho((canto[0] + (i + 0.5) * lado, canto[1] + (j + 0.5) * lado)) == ORIGEM:
                    v |= 1 << (gj % CELULAS * CELULAS + gi % CELULAS)
    return {ORIGEM: v} if v else {}


def _texto(bits: dict[Ladrilho, int]) -> str:
    return MARCA + ";".join(f"{t[0]},{t[1]}={b:x}" for t, b in sorted(bits.items()) if b)


def _vista(pos: tuple[float, float]) -> float:
    x0, z0, x1, z1 = andar.VALE
    return VISTA if x0 <= pos[0] <= x1 and z0 <= pos[1] <= z1 else VISTA_NO_ABERTO


def olhar(visto: str, pos: tuple[float, float]) -> str:
    feito, ate = _bits(visto), _vista(pos)
    gi, gj = _global(pos)
    alcance = math.ceil(ate / CELULA)
    for j in range(gj - alcance, gj + alcance + 1):
        for i in range(gi - alcance, gi + alcance + 1):
            centro = (CANTO[0] + (i + 0.5) * CELULA, CANTO[1] + (j + 0.5) * CELULA)
            if math.dist(centro, pos) <= ate:
                t = (i // CELULAS, j // CELULAS)
                feito[t] = feito.get(t, 0) | 1 << ((j % CELULAS) * CELULAS + i % CELULAS)
    return _texto(feito)


def viu(visto: str, pos: tuple[float, float]) -> bool:
    i, j = celula(pos)
    return bool(_bits(visto).get(ladrilho(pos), 0) >> (j * CELULAS + i) & 1)


def linhas(visto: str, t: Ladrilho = ORIGEM) -> list[str]:
    """Para o cliente: CELULAS textos de 0 e 1 deste ladrilho, do sul para o norte e do oeste para o leste."""
    v = format(_bits(visto).get(t, 0), f"0{CELULAS * CELULAS}b")[::-1]
    return [v[j * CELULAS:(j + 1) * CELULAS] for j in range(CELULAS)]


def fartura(quantos: float) -> str:
    """O que se conta na Guilda sobre a caça de um lugar. Sem número: é boato de caçador."""
    return ("Os caçadores voltam de lá carregados." if quantos >= 8 else "Há caça, para quem procura." if quantos >= 3
            else "Quase não se vê mais nada por lá. O campo está cansado.")


def desenhar(zona: str, visto: str, vestigios_vistos: Iterable[str], fornalhas: Iterable[str] = (), ouvidos: Iterable[tuple] = (), t: Ladrilho = ORIGEM) -> dict[str, Any]:
    """`ouvidos`: o que a informante contou e a pessoa ainda não foi ver (informante.no_mapa). `t`: o ladrilho que se desenha."""
    vistos = set(vestigios_vistos)
    lugares = list(DA_VILA if zona == "campo_aberto" else ()) + [p for p in LUGARES.get(zona, ()) if viu(visto, p[2])]
    lugares += [("mp_vestigio", v.nome, v.pos) for v in VESTIGIOS if v.zona == zona and v.id in vistos]
    dela = set(andar.acesas(fornalhas))
    if zona.split(":")[0] == "campo_aberto":
        lugares += [("mp_fornalha" if f.id in dela else "mp_fornalha_fria", f.nome, f.pos) for f in andar.fornalhas_de(t) if f.id in dela or viu(visto, f.pos)]
    lugares += list(ouvidos)
    return {"visto": linhas(visto, t), "lugares": [{"icone": i, "nome": n, "pos": list(p)} for i, n, p in lugares]}
