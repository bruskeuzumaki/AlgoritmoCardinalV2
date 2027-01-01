"""Combate por gestos: o jogador age no tempo, o servidor simula e confere.

Mesma ideia da forja (ver ferraria/sessao.py): o cliente VR manda um LOG de gestos
(golpear, esquivar, aparar, habilidade com o traçado desenhado no ar) e o servidor
REPRODUZ a luta do zero. O resultado vem só do que o log permite fazer:
  - o monstro ataca numa agenda determinística (aviso, faixa, alvo) conhecida pela
    semente, como um telégrafo visível para o jogador;
  - golpe depende de velocidade e de mira no ponto fraco; sem fôlego, não golpeia;
  - esquivar e aparar têm janelas de tempo; defesa errada ou tardia leva o dano;
  - habilidade exige o TRAÇADO do gesto: a precisão (0..1) sai da semelhança com o
    desenho da habilidade, e a habilidade só vale se a classe a concede, a arma serve
    e há calor da forja (as regras de `habilidades.py`).
O poder da classe e da arma (combate.poder_base) escala o dano; o resto é gesto.
Um log impossível (velocidade humana excedida, traço que teletransporta, ações mais
rápidas que o intervalo mínimo) é recusado por `validar_log`.

`jogar` é o jogador sintético que gera logs para a simulação. Números são calibração.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Optional

from .combate import Arma, _aplicavel, bonus_da_habilidade, poder_base, poder_do_monstro
from .constituicao import CONSTITUICAO, Constituicao
from .habilidades import HABILIDADES, Habilidade
from .progressao import perfil_de_combate

LIMITE_DE_LUTA = 90.0        # segundos; depois disso o monstro enfurece e a luta está perdida
INTERVALO_MINIMO = 0.25      # s entre ações do mesmo jogador
VELOCIDADE_MAXIMA = 12.0     # m/s de lâmina que um braço humano alcança
PASSO_MAXIMO_DO_TRACO = 0.8  # distância máxima entre pontos consecutivos do traçado
ALCANCE_DO_BRACO = 1.5
HP_DO_JOGADOR = 100.0
FOLEGO_MAXIMO = 100.0
FOLEGO_POR_SEGUNDO = 12.0
CUSTO_GOLPE, CUSTO_ESQUIVA, CUSTO_APARO = 8.0, 15.0, 10.0
RECARGA_HABILIDADE = 5.0
PRECISAO_MINIMA = 0.35       # abaixo disso o gesto "falha" e a habilidade se perde

DANO_DO_JOGADOR = 4.0        # dano de um golpe perfeito por unidade de poder
VIDA_DO_MONSTRO = 62.0       # por unidade de poder do monstro
ENFURECE_EM = 60.0           # s: o dano do monstro dobra a cada ENFURECE_EM de luta
ESCALA_DE_GRUPO = 0.6        # cada aliado a mais engrossa o monstro (vida compartilhada)
DANO_DO_MONSTRO = 13.0       # por golpe e por unidade de poder do monstro, antes da resistência


class ErroDeLuta(Exception):
    """Log de gestos inválido (fisicamente impossível ou malformado)."""


# --- gestos desenhados no ar -------------------------------------------------
def _linha(ang: float, n: int = 12) -> list[tuple[float, float]]:
    return [(math.cos(ang) * (i / (n - 1) - .5), math.sin(ang) * (i / (n - 1) - .5)) for i in range(n)]


def _arco(a0: float, a1: float, n: int = 16, r: float = .5) -> list[tuple[float, float]]:
    return [(r * math.cos(a0 + (a1 - a0) * i / (n - 1)), r * math.sin(a0 + (a1 - a0) * i / (n - 1))) for i in range(n)]


def _ziguezague(picos: int, n_por: int = 6) -> list[tuple[float, float]]:
    """Vai e vem com `picos` subidas e descidas ao longo do eixo x."""
    total = picos * n_por
    return [(i / (total - 1) - .5, .25 * (1 if (i // n_por) % 2 == 0 else -1) * (1 if i % n_por < n_por / 2 else -1))
            for i in range(total)]


def _espiral(voltas: float = 1.5, n: int = 24) -> list[tuple[float, float]]:
    return [((.1 + .4 * i / (n - 1)) * math.cos(2 * math.pi * voltas * i / (n - 1)),
             (.1 + .4 * i / (n - 1)) * math.sin(2 * math.pi * voltas * i / (n - 1))) for i in range(n)]


def _v() -> list[tuple[float, float]]:
    return [(-.5 + i / 11 * .5, .5 - i / 11) for i in range(12)] + [(i / 11 * .5, -.5 + i / 11) for i in range(1, 12)]


GESTOS: dict[str, list[tuple[float, float]]] = {
    "corte_firme": _linha(-math.pi / 4),
    "investida": _linha(0.0),
    "lamina_ressoante": _ziguezague(3),
    "juramento": _arco(0, 2 * math.pi, 28),
    "olhar": _arco(0, math.pi, 14),
    "couraca": _v(),
    "lamina_eterna": _espiral(1.5),
    "golpe_de_brasa": _arco(math.pi, 0, 14),
    "golpe_de_martelo": _linha(-math.pi / 2),
    "forja_de_campo": _espiral(1.0, 18),
    "tempera_em_batalha": _ziguezague(2),
    "golpe_de_forja": _v()[::-1],
    "heranca_primordial": _espiral(2.5, 30),
}


def _reamostrar(pts: list[tuple[float, float]], n: int = 24) -> list[tuple[float, float]]:
    if len(pts) < 2:
        return [pts[0]] * n if pts else [(0.0, 0.0)] * n
    acum = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        acum.append(acum[-1] + math.hypot(x1 - x0, y1 - y0))
    total = acum[-1]
    if total == 0:
        return [pts[0]] * n
    saida, j = [], 0
    for i in range(n):
        alvo = total * i / (n - 1)
        while j < len(acum) - 2 and acum[j + 1] < alvo:
            j += 1
        seg = acum[j + 1] - acum[j]
        f = 0.0 if seg == 0 else (alvo - acum[j]) / seg
        saida.append((pts[j][0] + f * (pts[j + 1][0] - pts[j][0]), pts[j][1] + f * (pts[j + 1][1] - pts[j][1])))
    return saida


def _normalizar(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
    r = _reamostrar(pts)
    cx = sum(x for x, _ in r) / len(r)
    cy = sum(y for _, y in r) / len(r)
    r = [(x - cx, y - cy) for x, y in r]
    lado = max(max(x for x, _ in r) - min(x for x, _ in r), max(y for _, y in r) - min(y for _, y in r)) or 1.0
    return [(x / lado, y / lado) for x, y in r]


def precisao_do_gesto(tracado: list[tuple[float, float]], gesto: str) -> float:
    """0..1: semelhança do traçado com o desenho do gesto (posição e tamanho livres;
    direção e forma contam)."""
    a, b = _normalizar(tracado), _normalizar(GESTOS[gesto])
    d = sum(math.hypot(x0 - x1, y0 - y1) for (x0, y0), (x1, y1) in zip(a, b)) / len(a)
    return max(0.0, 1.0 - d / 0.30)


# --- agenda do monstro --------------------------------------------------------
@dataclass(frozen=True)
class Ataque:
    t_impacto: float
    aviso: float
    lado: int       # -1, 0, 1
    alvo: int       # índice do combatente visado (se estiver de pé)


@dataclass(frozen=True)
class Ritmo:
    """Ritmo da luta. O NORMAL é o jogo; os outros são ajudas de aprendizado (treino e primeiras lutas).
    Mudam só o tempo e a força do monstro: as regras de defesa são as mesmas."""
    aviso_extra: float = 0.0     # s a mais de aviso antes de cada ataque
    atraso_inicial: float = 0.0  # s a mais até o primeiro ataque
    espaco_extra: float = 0.0    # s a mais entre ataques
    dano: float = 1.0            # multiplicador do dano do monstro
    vida: float = 1.0            # multiplicador da vida do monstro
    atacar: bool = True          # False: o monstro só fica parado (lição de golpe)
    piso_hp: bool = False        # True: ninguém cai (treino)


NORMAL = Ritmo()


def agenda(perigo: float, semente: int, n_alvos: int, duracao: float = LIMITE_DE_LUTA,
           ritmo: Ritmo = NORMAL) -> list[Ataque]:
    if not ritmo.atacar:
        return []
    rng = random.Random(semente * 2654435761 % (2 ** 32))
    t, saida = 1.8 + ritmo.atraso_inicial, []
    while t < duracao:
        saida.append(Ataque(round(t, 3), round(0.95 - 0.4 * perigo + ritmo.aviso_extra, 3), rng.choice((-1, 0, 1)),
                            rng.randrange(n_alvos)))
        t += max(1.1, 2.6 - 1.0 * perigo + rng.uniform(-0.4, 0.4)) + ritmo.espaco_extra
    return saida


# --- log e validação ----------------------------------------------------------
@dataclass
class Combatente:
    id: str
    poder: float                       # combate.poder_base: classe e arma
    habilidades: tuple[Habilidade, ...] = ()
    arma: Optional[Arma] = None
    calor: float = 0.0
    caminho: str = ""                 # caminhos.CAMINHOS: só a luta no mundo olha
    heranca: tuple[str, ...] = ()     # o que um híbrido guarda das duas árvores (estrada.HIBRIDOS)
    fio: float = 1.0                  # o que a peça forjada soma ao golpe (obras.fio)
    tecnica: float = 0.0              # o ganho pequeno de antes, só para o Guardião da Pedreira e o Cavaleiro
    # --- o que os atributos dão (atributos.dons); só a luta no mundo olha ---
    golpe: float = 1.0                # multiplica o golpe
    vida: float = HP_DO_JOGADOR       # a vida cheia
    guarda_mais: float = 0.0          # soma ao que a Guarda segura
    mao: float = 1.0                  # o golpe comum sai este tanto mais depressa (Destreza, para quem não é Caçador)
    aguenta: float = 1.0              # o que a pessoa apanha é dividido por isto (a Força do Guardião do aço)
    passo: float = 1.0                # divide a recarga do Passo para o Lado
    artes: float = 1.0                # divide a recarga das outras habilidades
    prende: str = ""                  # o complemento preso na arma da mão (obras.COMPLEMENTOS)
    cura: float = 1.0                 # multiplica o que ela cura


@dataclass
class Resultado:
    venceu: bool
    tempo: float
    derrubados: list[int]
    habilidades_usadas: list[tuple[int, str, float]]  # (combatente, id, precisão)
    falhas_de_gesto: int
    calor_restante: list[float]
    vida_do_monstro: float
    dano: list[float] = field(default_factory=list)   # dano causado por cada combatente
    hp: list[float] = field(default_factory=list)       # vida de cada combatente no fim do trecho reproduzido
    folego: list[float] = field(default_factory=list)   # fôlego de cada um nesse instante
    recarga: dict[str, float] = field(default_factory=dict)  # "quem:habilidade" -> instante em que volta a servir
    encerrada: bool = False                             # vitória, todos caídos ou limite de tempo
    desfechos: list[tuple[float, str]] = field(default_factory=list)  # (t do impacto, "esquivou"|"aparou"|"levou")


def validar_log(log: list[dict[str, Any]], n: int) -> None:
    ultimo: dict[int, float] = {}
    anterior = 0.0
    for e in log:
        if not isinstance(e, dict) or e.get("acao") not in ("golpear", "esquivar", "aparar", "habilidade"):
            raise ErroDeLuta("ação desconhecida")
        t, q = e.get("t"), e.get("quem")
        if isinstance(t, bool) or not isinstance(t, (int, float)) or not math.isfinite(t) or not 0 <= t <= LIMITE_DE_LUTA:
            raise ErroDeLuta("tempo inválido")
        if not isinstance(q, int) or isinstance(q, bool) or not 0 <= q < n:
            raise ErroDeLuta("combatente inválido")
        if t < anterior:
            raise ErroDeLuta("log fora de ordem")
        anterior = t
        if q in ultimo and t - ultimo[q] < INTERVALO_MINIMO - 1e-9:
            raise ErroDeLuta("ações rápidas demais para um braço humano")
        ultimo[q] = t
        a = e["acao"]
        if a == "golpear":
            v, m = e.get("vel"), e.get("mira")
            if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in (v, m)):
                raise ErroDeLuta("golpe malformado")
            if not 0 <= v <= VELOCIDADE_MAXIMA:
                raise ErroDeLuta("velocidade de golpe impossível")
            if abs(m) > 1:
                raise ErroDeLuta("mira fora do alvo")
        elif a in ("esquivar", "aparar"):
            if e.get("lado") not in (-1, 0, 1):
                raise ErroDeLuta("lado inválido")
        else:
            tr = e.get("tracado")
            if e.get("id") not in HABILIDADES or not isinstance(tr, list) or not 8 <= len(tr) <= 128:
                raise ErroDeLuta("habilidade malformada")
            for i, pt in enumerate(tr):
                if (not isinstance(pt, (list, tuple)) or len(pt) != 2
                        or not all(isinstance(x, (int, float)) and math.isfinite(x) and abs(x) <= ALCANCE_DO_BRACO for x in pt)):
                    raise ErroDeLuta("traçado fora do alcance do braço")
                if i and math.hypot(pt[0] - tr[i - 1][0], pt[1] - tr[i - 1][1]) > PASSO_MAXIMO_DO_TRACO:
                    raise ErroDeLuta("traçado teletransporta")


# --- reprodução autoritativa --------------------------------------------------
def _fator_golpe(vel: float, mira: float) -> float:
    fv = min(1.0, vel / 6.0)
    fm = 1.4 if abs(mira) < 0.15 else 1.0 - 0.4 * abs(mira)
    return fv * fm


def reproduzir(combatentes: list[Combatente], perigo: float, semente: int, log: list[dict[str, Any]],
               c: Constituicao = CONSTITUICAO, patamar: float = 1.0, ate: float = LIMITE_DE_LUTA,
               ritmo: Ritmo = NORMAL) -> Resultado:
    """Reproduz a luta do zero. `ate` corta no instante dado: é o retrato ao vivo da luta
    (o cliente pergunta; quem decide é sempre esta função)."""
    n = len(combatentes)
    validar_log(log, n)
    ate = min(ate, LIMITE_DE_LUTA)
    M = poder_do_monstro(perigo, patamar)
    dano_causado = [0.0] * n
    vida_m = VIDA_DO_MONSTRO * M * (1.0 + ESCALA_DE_GRUPO * (n - 1)) * ritmo.vida
    desfechos: list[tuple[float, str]] = []
    hp = [HP_DO_JOGADOR] * n
    folego = [FOLEGO_MAXIMO] * n
    t_folego = [0.0] * n
    calor = [x.calor for x in combatentes]
    recarga: dict[tuple[int, str], float] = {}
    usadas: list[tuple[int, str, float]] = []
    falhas = 0
    caidos: set[int] = set()
    passivo = [sum(h.potencia for h in x.habilidades if not h.ativa and _aplicavel(h, x.arma, x.calor))
               for x in combatentes]
    teto_hab = 1.0 + 3.0 * (c.habilidade_potencia_max - 1.0)
    defesas: dict[int, list[dict[str, Any]]] = {i: [] for i in range(n)}
    for e in log:
        if e["acao"] in ("esquivar", "aparar"):
            defesas[e["quem"]].append(e)
    ataques = agenda(perigo, semente, n, ritmo=ritmo)
    eventos = [(e["t"], 1, i, e) for i, e in enumerate(log)] + [(a.t_impacto, 0, i, a) for i, a in enumerate(ataques)]
    eventos.sort(key=lambda x: (x[0], x[1], x[2]))  # impacto antes da ação no mesmo instante
    tempo = 0.0
    def _retrato(venceu: bool, vida: float, fim: bool) -> Resultado:
        f = [min(FOLEGO_MAXIMO, folego[i] + max(0.0, min(tempo if fim else ate, LIMITE_DE_LUTA) - t_folego[i]) * FOLEGO_POR_SEGUNDO)
             for i in range(n)]
        rec = {f"{q}:{h}": v for (q, h), v in recarga.items()}
        return Resultado(venceu, tempo, sorted(caidos), usadas, falhas, calor, vida, dano_causado,
                         list(hp), f, rec, fim, desfechos)

    for t, tipo, _, e in eventos:
        if t > ate:
            break
        tempo = t
        if tipo == 0:                                   # impacto do monstro
            vivos = [i for i in range(n) if i not in caidos]
            if not vivos:
                break
            alvo = next(((e.alvo + k) % n for k in range(n) if (e.alvo + k) % n not in caidos))
            esq = [d for d in defesas[alvo] if d["acao"] == "esquivar" and e.t_impacto - e.aviso <= d["t"] <= e.t_impacto - 0.05
                   and d["lado"] != e.lado]
            apa = [d for d in defesas[alvo] if d["acao"] == "aparar" and d["lado"] == e.lado
                   and e.t_impacto - 0.5 <= d["t"] <= e.t_impacto + 0.05]
            if esq:
                desfechos.append((e.t_impacto, "esquivou"))
                continue
            dano = (DANO_DO_MONSTRO * M / math.sqrt(max(0.5, combatentes[alvo].poder))
                    * (1.0 + e.t_impacto / ENFURECE_EM) * ritmo.dano)
            if apa:
                d = max(apa, key=lambda x: x["t"])
                dano *= 0.0 if d["t"] >= e.t_impacto - 0.3 else 0.5
            desfechos.append((e.t_impacto, "aparou" if apa else "levou"))
            hp[alvo] -= dano
            if ritmo.piso_hp:
                hp[alvo] = max(hp[alvo], 1.0)
            if hp[alvo] <= 0:
                caidos.add(alvo)
                if len(caidos) == n:
                    break
            continue
        q = e["quem"]
        if q in caidos:
            continue
        folego[q] = min(FOLEGO_MAXIMO, folego[q] + (t - t_folego[q]) * FOLEGO_POR_SEGUNDO)
        t_folego[q] = t
        a = e["acao"]
        custo = {"golpear": CUSTO_GOLPE, "esquivar": CUSTO_ESQUIVA, "aparar": CUSTO_APARO, "habilidade": CUSTO_GOLPE}[a]
        if folego[q] < custo:
            continue                                    # sem fôlego: a ação não acontece
        folego[q] -= custo
        # arma fraca demais para o monstro raspa na pele dele: o gesto perfeito não compensa tudo
        penetracao = min(1.0, 1.2 * (combatentes[q].poder / M) ** 0.7)
        golpe_cheio = DANO_DO_JOGADOR * combatentes[q].poder * penetracao * combatentes[q].fio
        if a == "golpear":
            causado = golpe_cheio * _fator_golpe(e["vel"], e["mira"]) * (1.0 + passivo[q])
            vida_m -= causado
            dano_causado[q] += causado
        elif a == "habilidade":
            h = HABILIDADES[e["id"]]
            if (h not in combatentes[q].habilidades or h.gesto is None or not _aplicavel(h, combatentes[q].arma, calor[q])
                    or t < recarga.get((q, h.id), 0.0)):
                continue
            calor[q] -= h.custo_calor
            recarga[(q, h.id)] = t + RECARGA_HABILIDADE
            prec = precisao_do_gesto([tuple(p) for p in e["tracado"]], h.gesto)
            if prec < PRECISAO_MINIMA:
                falhas += 1
                continue
            mult = min(teto_hab, 1.0 + 3.0 * bonus_da_habilidade(h, combatentes[q].arma, prec))
            vida_m -= golpe_cheio * mult
            dano_causado[q] += golpe_cheio * mult
            usadas.append((q, h.id, prec))
        if vida_m <= 0:
            return _retrato(True, 0.0, True)
    encerrada = len(caidos) == n or ate >= LIMITE_DE_LUTA
    tempo = ate if not encerrada else tempo
    return _retrato(False, max(0.0, vida_m), encerrada)


# --- jogador sintético --------------------------------------------------------
def _traco_do_jogador(gesto: str, habil: float, rng: random.Random) -> list[list[float]]:
    sigma = 0.02 + 0.12 * (1.0 - habil)
    ex, ey = rng.gauss(0, sigma), rng.gauss(0, sigma)
    nx = ny = 0.0
    pts = []
    for x, y in GESTOS[gesto]:                 # tremor correlacionado: a mão não teletransporta
        nx = 0.7 * nx + rng.gauss(0, sigma * 0.7)
        ny = 0.7 * ny + rng.gauss(0, sigma * 0.7)
        pts.append([max(-ALCANCE_DO_BRACO, min(ALCANCE_DO_BRACO, x + nx + ex)),
                    max(-ALCANCE_DO_BRACO, min(ALCANCE_DO_BRACO, y + ny + ey))])
    for i in range(1, len(pts)):               # uma mão humana nunca salta mais que o passo máximo
        dx, dy = pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]
        d = math.hypot(dx, dy)
        if d > 0.9 * PASSO_MAXIMO_DO_TRACO:
            k = 0.9 * PASSO_MAXIMO_DO_TRACO / d
            pts[i] = [pts[i - 1][0] + dx * k, pts[i - 1][1] + dy * k]
    return pts


def jogar(combatentes: list[Combatente], habilidades_dos_jogadores: list[float], perigo: float,
          semente: int, rng: random.Random) -> list[dict[str, Any]]:
    """Gera o log de um grupo de jogadores sintéticos. `habilidade` 0..1 muda reflexo,
    mira, velocidade e a limpeza do traçado."""
    n = len(combatentes)
    ataques = agenda(perigo, semente, n)
    log: list[dict[str, Any]] = []
    for q, (cb, s) in enumerate(zip(combatentes, habilidades_dos_jogadores)):
        s = max(0.0, min(1.0, s))
        defesa = []
        for a in ataques:
            if a.alvo != q or rng.random() > 0.35 + 0.6 * s:
                continue
            t_reacao = a.t_impacto - a.aviso + max(0.12, rng.gauss(0.55 - 0.3 * s, 0.08))
            if rng.random() < 0.35 * s:
                defesa.append({"t": a.t_impacto - rng.uniform(0.03, 0.25) - 0.01, "quem": q, "acao": "aparar",
                               "lado": a.lado if rng.random() < 0.5 + 0.5 * s else rng.choice((-1, 0, 1))})
            else:
                seguro = [x for x in (-1, 0, 1) if x != a.lado]
                lado = rng.choice(seguro) if rng.random() < 0.55 + 0.45 * s else a.lado
                defesa.append({"t": t_reacao, "quem": q, "acao": "esquivar", "lado": lado})
        ofensa = []
        t = 0.4
        calor = cb.calor
        usaveis = [h for h in cb.habilidades if h.gesto is not None]
        recarga = {h.id: 0.0 for h in usaveis}
        while t < LIMITE_DE_LUTA:
            pronta = [h for h in usaveis if t >= recarga[h.id] and _aplicavel(h, cb.arma, calor)]
            if pronta and rng.random() < 0.8:
                h = max(pronta, key=lambda x: x.potencia)
                calor -= h.custo_calor
                recarga[h.id] = t + RECARGA_HABILIDADE
                ofensa.append({"t": t, "quem": q, "acao": "habilidade", "id": h.id,
                               "tracado": _traco_do_jogador(h.gesto, s, rng)})
            else:
                ofensa.append({"t": t, "quem": q, "acao": "golpear",
                               "vel": max(0.5, min(11.0, rng.gauss(5.0 + 4.0 * s, 1.5 - 0.8 * s))),
                               "mira": max(-1.0, min(1.0, rng.gauss(0.0, 0.65 * (1.0 - s) + 0.1)))})
            t += max(INTERVALO_MINIMO + 0.01, 0.55 + 0.5 * (1.0 - s) + rng.gauss(0, 0.08))
        mesclado = sorted([d for d in defesa if 0 <= d["t"] <= LIMITE_DE_LUTA], key=lambda x: x["t"])
        feitos: list[dict[str, Any]] = []
        for d in mesclado:                       # a defesa tem prioridade, respeitando o intervalo
            if not feitos or d["t"] - feitos[-1]["t"] >= INTERVALO_MINIMO:
                feitos.append(d)
        for o in ofensa:
            if all(abs(o["t"] - f["t"]) >= INTERVALO_MINIMO for f in feitos):
                feitos.append(o)
        feitos.sort(key=lambda x: x["t"])
        log += feitos
    log.sort(key=lambda x: x["t"])
    return log


def lutar(grupo: list[tuple[Any, float]], reg: Any, perigo: float, semente: int, rng: random.Random,
          c: Constituicao = CONSTITUICAO, patamar: float = 1.0) -> Resultado:
    """Uma luta de ponta a ponta para a simulação: monta os combatentes a partir dos
    personagens, gera o log dos jogadores sintéticos, REPRODUZ no servidor e aplica o
    desfecho (calor gasto, contadores). `grupo` = [(personagem, habilidade 0..1)]."""
    cbs = []
    for p, _ in grupo:
        classe, nivel, fator = perfil_de_combate(reg, p)
        cbs.append(Combatente(p.id, poder_base(classe, p.arma, nivel, fator),
                              tuple(HABILIDADES[h] for h in reg.habilidades_de(p)), p.arma, p.calor))
    log = jogar(cbs, [s for _, s in grupo], perigo, semente, rng)
    res = reproduzir(cbs, perigo, semente, log, c, patamar)
    for i, (p, _) in enumerate(grupo):
        p.calor = max(0.0, res.calor_restante[i])
    for q, hid, _ in res.habilidades_usadas:
        grupo[q][0].registrar("habilidades_de_oficio_usadas" if HABILIDADES[hid].tipo != "combate"
                              else "habilidades_de_combate_usadas")
    return res
