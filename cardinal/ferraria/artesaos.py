"""Artesãos simulados: ferreiros sintéticos que LEEM cor, miram, erram e se impacientam.

Representam o jogador (ou um NPC). A física não sabe quem está forjando: o
artesão só toma decisões a partir do que um ferreiro pode perceber (cor da peça,
perfil aproximado) e as executa pela mesma API de gestos de um cliente VR.
O Cardinal nunca vê estes atributos, só os resultados.
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass
from typing import Union

from . import fisica as F
from .avaliacao import ItemForjado, pontuacao_do_tratamento
from .sessao import Material, SessaoDeForja


@dataclass(frozen=True)
class Artesao:
    nome: str
    leitura_de_cor: float    # erra menos a cor (e portanto a temperatura)
    precisao: float          # acerta onde bate e mede melhor o perfil
    controle_de_forca: float  # modula a força perto da medida final
    paciencia: float         # prob. de reaquecer quando a peça esfria
    conhecimento: float      # acerta cor de têmpera, meio e revenimento
    dedicacao: float         # tempo e cuidado no acabamento

    @classmethod
    def sortear(cls, nome: str, rng: random.Random, centro: float = 0.6) -> "Artesao":
        def v() -> float:
            return F.limitar(rng.gauss(centro, 0.18), 0.05, 0.99)
        return cls(nome, v(), v(), v(), v(), v(), v())


MESTRE = Artesao("mestre", 0.95, 0.95, 0.95, 0.97, 0.97, 0.95)
APRENDIZ = Artesao("aprendiz", 0.65, 0.65, 0.65, 0.70, 0.60, 0.70)
NOVATO = Artesao("novato", 0.30, 0.30, 0.30, 0.35, 0.20, 0.40)


def _perceber(s: SessaoDeForja, art: Artesao, rng: random.Random) -> str:
    """A cor que o artesão ACHA que está vendo (leitura imperfeita)."""
    return F.cor_aparente(s.T + rng.gauss(0.0, 15.0 + 140.0 * (1.0 - art.leitura_de_cor)))


def _aquecer_ate(s: SessaoDeForja, art: Artesao, rng: random.Random, cor_alvo: str, fole: float) -> None:
    alvo = F.indice_da_cor(cor_alvo)
    for _ in range(60):
        if F.indice_da_cor(_perceber(s, art, rng)) >= alvo:
            return
        s.aquecer(2.0, fole)


def _martelar_ate_o_perfil(s: SessaoDeForja, art: Artesao, rng: random.Random,
                           fole: float, max_golpes: int) -> None:
    alvo = s.receita["perfil_alvo"]
    n = s.n
    sigma_medida = 0.01 + 0.10 * (1.0 - art.precisao)
    tolerancia = 0.03 + 0.07 * (1.0 - art.precisao)
    sigma_posicao = 0.01 + 0.12 * (1.0 - art.precisao)
    sigma_forca = 0.02 + 0.25 * (1.0 - art.controle_de_forca)
    limite_frio = F.indice_da_cor("vermelho cereja")
    while s.golpes < max_golpes:
        if F.indice_da_cor(_perceber(s, art, rng)) < limite_frio:
            if rng.random() < art.paciencia:
                _aquecer_ate(s, art, rng, "laranja", fole)
            # impaciente: continua batendo na peça fria
        excessos = [(s.espessura[i] + rng.gauss(0.0, sigma_medida)) - alvo[i] for i in range(n)]
        i = max(range(n), key=lambda k: excessos[k])
        if excessos[i] <= tolerancia:
            return
        posicao = F.limitar((i + 0.5) / n + rng.gauss(0.0, sigma_posicao))
        if rng.random() < art.controle_de_forca:
            ideal = F.limitar(0.35 + 2.0 * excessos[i], 0.15, 1.0)
        else:
            ideal = 0.9  # sem controle: bate sempre forte
        forca = F.limitar(ideal + rng.gauss(0.0, sigma_forca), 0.05, 1.0)
        s.martelar(posicao, forca)


def _temperar(s: SessaoDeForja, art: Artesao, rng: random.Random, fole: float) -> None:
    C = s.material.carbono
    Tc = F.temperatura_critica(C)
    sabe = rng.random() < art.conhecimento
    if sabe:
        cor_alvo = "vermelho cereja" if Tc <= 790.0 else "vermelho claro"
        meio = "agua" if C < 0.4 else "oleo"
    else:
        cor_alvo = rng.choice(["vermelho escuro", "vermelho cereja", "amarelo"])
        meio = rng.choice(["agua", "agua", "oleo", "ar"])
    fole_t = 0.9 if F.indice_da_cor(cor_alvo) >= F.indice_da_cor("laranja") else 0.55
    _aquecer_ate(s, art, rng, cor_alvo, fole_t)
    if sabe:
        s.aquecer(2.0, fole_t)  # uniformiza a temperatura antes de mergulhar
    s.temperar(meio)


def _reverter(s: SessaoDeForja, art: Artesao, rng: random.Random) -> None:
    if rng.random() < art.conhecimento:
        base = pontuacao_do_tratamento(s)
        melhor, melhor_pontos = None, base + 0.01
        for cor in F.CORES_DE_REVENIMENTO:
            teste = copy.deepcopy(s)
            teste.revenir(cor, 60.0)
            p = pontuacao_do_tratamento(teste)
            if p > melhor_pontos:
                melhor, melhor_pontos = cor, p
        if melhor:
            s.revenir(melhor, 60.0)
    elif rng.random() < 0.5:
        s.revenir(rng.choice(list(F.CORES_DE_REVENIMENTO)), 60.0)


def forjar(receita: dict, material: Union[str, Material], artesao: Artesao,
           rng: random.Random, max_golpes: int = 300) -> tuple[ItemForjado, SessaoDeForja]:
    """Forja uma peça do começo ao fim e devolve (item, sessão com o log de gestos)."""
    s = SessaoDeForja(receita, material)
    fole = 0.65 if rng.random() < artesao.conhecimento else rng.uniform(0.6, 1.0)
    _aquecer_ate(s, artesao, rng, "laranja", fole)
    _martelar_ate_o_perfil(s, artesao, rng, fole, max_golpes)
    if receita["requer_tempera"]:
        _temperar(s, artesao, rng, fole)
        if not s.trincou:
            _reverter(s, artesao, rng)
    else:
        s.normalizar()
    if not s.trincou:
        tempo = receita["tempo_acabamento"] * (0.4 + 0.7 * artesao.dedicacao)
        precisao = F.limitar(0.15 + 0.85 * artesao.precisao + rng.gauss(0.0, 0.05))
        s.acabar(tempo, precisao)
    return s.finalizar(), s
