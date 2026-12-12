"""Caça livre no mundo aberto: ninguém pediu, o jogador simplesmente vai caçar.

- Os monstros são um recurso finito por território, com recuperação lenta: caçar
  demais esvazia a região (e o chefe da dungeon só volta depois de dias).
- Dungeons pedem grupo para o chefe; cada membro rola os PRÓPRIOS drops com a PRÓPRIA
  sorte (loot pessoal: a sorte é privada e ninguém depende da sorte do outro).
- O resultado alimenta os contadores secretos das classes (abates, chefes, mortes...).
- A luta em si é abstrata aqui (cardinal.combate.resolver), pronta para ser trocada
  pelo simulador de combate por gestos.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .bestiario import BESTIARIO, ZONAS_DE_MASMORRA, Monstro, monstros_da_zona, rolar_drops
from .classes import Personagem, RegistroDeClasses
from .combate import Arma, p_vitoria, poder_base, poder_do_personagem, resolver
from .combate_gestos import lutar
from .constituicao import CONSTITUICAO, Constituicao
from .progressao import participou, perfil_de_combate, xp_de_abate
from .raridade import indice

CAPACIDADE = {"coelho_chifrudo": 40, "lobo_cinzento": 40, "javali_de_ferro": 20, "golem_de_minerio": 12,
              "elemental_de_brasa": 8, "rei_golem": 1, "aprendiz_de_pedra": 20, "sentinela_de_pedra": 10, "guardiao_das_ruinas": 1,
              "salamandra_do_abismo": 6, "tita_de_brasa": 1,
              "guardiao_do_nucleo": 5, "colosso_do_coracao": 1}
REGENERACAO_DIARIA = 0.12     # fração da capacidade que volta por dia
REGENERACAO_DO_CHEFE = 1 / 6  # o chefe volta em ~6 dias
ENCONTROS = {"campo_aberto": 5, "dungeon": 4, "ruinas_antigas": 4, "abismo_da_forja": 3, "coracao_da_forja": 3}
# poder mínimo do jogador (classe, nível e arma) para a zona fazer sentido; abaixo disso é suicídio
PODER_MINIMO_DA_ZONA = {"campo_aberto": 0.0, "dungeon": 1.5, "ruinas_antigas": 2.9, "abismo_da_forja": 4.2, "coracao_da_forja": 6.0}
GRUPO_MINIMO_PARA_CHEFE = 2


class MundoAberto:
    def __init__(self) -> None:
        self.atual: dict[str, float] = {m.id: float(CAPACIDADE[m.id]) for m in BESTIARIO}
        self.abates_do_dia: dict[str, int] = {}
        self.transbordando: set[str] = set()   # zonas de masmorra em estouro: seus monstros vazam para o campo
        self.adaptacao: dict[str, int] = {}    # nível de adaptação de cada masmorra
        self.mutacao: dict[str, int] = {}      # nível de mutação do chefe de cada masmorra
        self.campo_devastado = False           # durante o estouro o campo não se regenera
        self.mare: set[str] = set()            # zonas comuns em maré de monstros

    def avancar(self) -> None:
        for m in BESTIARIO:
            if self.campo_devastado and m.zona == "campo_aberto":
                continue
            taxa = REGENERACAO_DO_CHEFE if m.chefe else REGENERACAO_DIARIA
            if m.zona in self.mare and not m.chefe:   # a maré enche a zona
                taxa *= CONSTITUICAO.mare_regeneracao
            self.atual[m.id] = min(float(CAPACIDADE[m.id]), self.atual[m.id] + CAPACIDADE[m.id] * taxa)

    def disponivel(self, monstro_id: str) -> int:
        return int(math.floor(self.atual[monstro_id] + 1e-9))

    def abater(self, monstro_id: str) -> None:
        if self.disponivel(monstro_id) < 1:
            raise ValueError("não há esse monstro por aqui")
        self.atual[monstro_id] -= 1.0
        self.abates_do_dia[monstro_id] = self.abates_do_dia.get(monstro_id, 0) + 1

    def populacao_da_zona(self, zona: str) -> int:
        return sum(self.disponivel(m.id) for m in BESTIARIO if m.zona == zona)


@dataclass
class Expedicao:
    zona: str
    membros: list[str]
    encontros: int = 0
    vitorias: int = 0
    morreu: bool = False
    chefe_abatido: bool = False
    abates: list[str] = field(default_factory=list)
    drops: dict[str, list[tuple[str, str]]] = field(default_factory=dict)
    habilidades_usadas: int = 0
    chefe_mutante: int = 0   # nível de mutação do chefe abatido nesta saída (0 = forma normal)
    xp: dict[str, float] = field(default_factory=dict)   # xp ganho por cada membro (já com as regras)
    reanimados: int = 0   # derrotas evitadas por reanimação durante uma maré


def _sortear(pool: list[Monstro], mundo: MundoAberto, rng: random.Random) -> Monstro | None:
    pesos = [(m, mundo.disponivel(m.id)) for m in pool if mundo.disponivel(m.id) > 0]
    if not pesos:
        return None
    x = rng.random() * sum(w for _, w in pesos)
    acc = 0.0
    for m, w in pesos:
        acc += w
        if x < acc:
            return m
    return pesos[-1][0]


def monstros_ao_alcance(comuns: list[Monstro], poder: float, c: Constituicao) -> list[Monstro]:
    """O campo não é um sorteio cego: quem acabou de começar não esbarra em monstros que o venceriam com folga
    e quem já é forte não perde tempo com os triviais. Se nada sobra, vale a lista inteira (nunca esvazia a zona)."""
    ao_alcance = [m for m in comuns
                  if c.protecao_vitoria_min <= p_vitoria(poder, m.perigo, m.patamar) <= c.protecao_vitoria_max]
    return ao_alcance or comuns


def expedicao(zona: str, grupo: list[tuple[Personagem, float]], reg: RegistroDeClasses,
              mundo: MundoAberto, rng: random.Random,
              c: Constituicao = CONSTITUICAO, gestos: bool = False) -> Expedicao:
    """Uma saída de caça. `grupo` = [(personagem, precisão do gesto 0..1)]."""
    exp = Expedicao(zona, [p.id for p, _ in grupo], drops={p.id: [] for p, _ in grupo},
                    xp={p.id: 0.0 for p, _ in grupo})
    poder_de = {}
    for p, _ in grupo:
        r, n, f = perfil_de_combate(reg, p)
        poder_de[p.id] = poder_base(r, p.arma, n, f)
    poder_do_grupo = 0.0
    if not gestos:
        poderes = []
        for p, precisao in grupo:
            poder, usadas = poder_do_personagem(reg, p, precisao, c=c)
            poderes.append(poder)
            exp.habilidades_usadas += len(usadas)
        poder_do_grupo = poderes[0] if len(poderes) == 1 else 0.75 * sum(poderes)
    comuns = monstros_da_zona(zona)
    chefes = monstros_da_zona(zona, chefe=True)
    limite = ENCONTROS[zona]
    if zona == "campo_aberto" and min(poder_de.values()) < c.iniciante_poder_max:
        limite = min(limite, c.iniciante_encontros)   # o iniciante volta para casa mais cedo: saídas mais curtas
    encurtada = False
    if zona == "ruinas_antigas" and min(poder_de.values()) < PODER_MINIMO_DA_ZONA[zona] + c.entrada_margem_de_poder:
        limite = min(limite, c.entrada_encontros)     # quem acabou de chegar às Ruínas faz saídas mais curtas...
        encurtada = True                              # ...e não enfrenta o chefe nelas
    for i in range(limite):
        ultimo = i == limite - 1
        alvo = None
        if ultimo and not encurtada and chefes and len(grupo) >= GRUPO_MINIMO_PARA_CHEFE and mundo.disponivel(chefes[0].id) >= 1:
            alvo = chefes[0]
        transbordado = False
        if alvo is None and zona == "campo_aberto" and mundo.transbordando and rng.random() < c.estouro_transbordo:
            origem = rng.choice(sorted(mundo.transbordando))
            alvo = _sortear(monstros_da_zona(origem), mundo, rng)
            transbordado = alvo is not None
        if alvo is None:
            pool = (monstros_ao_alcance(comuns, min(poder_de.values()), c)
                    if zona in ("campo_aberto", "ruinas_antigas") else comuns)
            alvo = _sortear(pool, mundo, rng) or _sortear(comuns, mundo, rng)
        if alvo is None:
            break  # a região está vazia
        pat = alvo.patamar * (c.estouro_enfurecimento if transbordado else 1.0)
        pat *= 1.0 + mundo.adaptacao.get(alvo.zona, 0) * c.adaptacao_fator
        nivel_mut = mundo.mutacao.get(alvo.zona, 0)
        if nivel_mut:
            pat *= 1.0 + nivel_mut * (c.mutacao_fator_chefe if alvo.chefe else c.mutacao_fator_comuns)
        exp.encontros += 1
        if gestos:
            res = lutar(grupo, reg, alvo.perigo, rng.randrange(1, 2 ** 31), rng, c, pat)
            exp.habilidades_usadas += len(res.habilidades_usadas)
            venceu = res.venceu
            presentes = [participou(d, sum(res.dano), len(grupo)) for d in res.dano]
        else:
            venceu = resolver(poder_do_grupo, alvo.perigo, rng, pat)
            presentes = [True] * len(grupo)
        if not venceu and zona in mundo.mare and len(grupo) >= 2 and rng.random() < min(
                c.mare_reanimacao_max, c.mare_reanimacao_por_aliado * (len(grupo) - 1)):
            exp.reanimados += 1   # um aliado de pé levanta o caído: o grupo recua sem derrota nem desgaste
            break
        if not venceu:
            exp.morreu = True
            for p, _ in grupo:
                p.registrar("mortes")
            break
        mundo.abater(alvo.id)
        exp.vitorias += 1
        exp.abates.append(alvo.id)
        exp.chefe_abatido = exp.chefe_abatido or alvo.chefe
        if alvo.chefe:
            exp.chefe_mutante = nivel_mut
        for (p, _), presente in zip(grupo, presentes):
            if presente:   # quem não bateu em nada não ganha xp nem contadores (sem carregar ninguém)
                exp.xp[p.id] += xp_de_abate(alvo.perigo, pat, poder_de[p.id], alvo.chefe) * (
                    c.mare_xp_fator if zona in mundo.mare else 1.0)
            if not presente:
                continue   # carregado não leva xp, contadores nem saque: a sorte só rola para quem lutou
            p.registrar("monstros_abatidos")
            if alvo.chefe:
                p.registrar("chefes_abatidos")
            a = p.arma
            if a is not None and a.forjada_por_si:
                p.registrar("abates_com_arma_propria")
            if a is not None and indice(a.raridade) >= 2:
                p.registrar("abates_com_arma_rara")
            if a is not None and indice(a.raridade) >= 3:
                p.registrar("abates_com_arma_epica")
            exp.drops[p.id].extend(rolar_drops(alvo, p.sorte, rng, c))  # loot pessoal, sorte própria
            if alvo.chefe and nivel_mut:   # derrotar a forma evoluída rende mais saque (a sorte continua sendo a única regra)
                for _ in range(nivel_mut * c.mutacao_drops_extra_por_nivel):
                    exp.drops[p.id].extend(rolar_drops(alvo, p.sorte, rng, c))
    if zona in ZONAS_DE_MASMORRA and not exp.morreu and exp.vitorias >= 3:
        for p, _ in grupo:
            p.registrar("dungeons_completas")
    return exp
