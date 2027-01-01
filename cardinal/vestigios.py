"""Vestígios: coisas do mundo que o jogador examina de perto, e o diário que nasce delas.

Cada inscrição traz uma palavra de uma língua esquecida. O jogo nunca traduz: mostra onde a palavra apareceu e o
palpite que qualquer um faria. A última palavra fica sem palpite, e quem juntar as outras chega a ela sozinho.

Os lugares saem daqui, do servidor: o cliente só sabe dos vestígios que estão perto do jogador.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Optional

ONDE_O_MARTELO = (5.6, 97.0)      # o mesmo de masmorra.MARTELO
ALCANCE = 3.6          # m: dá para examinar
VISTA = 16.0           # m: o brilho aparece


@dataclass(frozen=True)
class Vestigio:
    id: str
    zona: str
    nome: str
    pos: tuple[float, float]
    texto: str
    inscricao: str = ""
    palavra: str = ""
    palpite: str = ""
    sabe: str = ""                 # o que a pessoa passa a saber, e a pergunta que fica: só no que a jornada manda olhar
    falta: str = ""
    so_vencida: bool = False       # só aparece com o dono do lugar já resolvido


VESTIGIOS = (
    Vestigio("lampiao", "campo_aberto", "O lampião da estrada", (10.6, 26.0),
             "Ninguém da vila se lembra de ter acendido este lampião, nem de tê-lo visto apagado. Debaixo do vidro, onde a "
             "fuligem não pega, há uma palavra raspada com capricho.", "VEL", "vel", "chama?"),
    Vestigio("viga", "campo_aberto", "A viga do chalé", (-10.75, 29.25),
             "A casa é nova, a viga não. Veio de outro lugar e já estava gravada quando a ergueram. O dono conta que a avó "
             "passava o dedo nas letras antes do jantar, para chamar todo mundo à mesa.", "KAR", "kar", "gente, família?"),
    Vestigio("argola", "campo_aberto", "A argola caída", (-1.2, 71.6),
             "Uma argola de ferro em que caberia um boi. O metal está gasto de um lado só, do jeito que se gasta o cabo de "
             "uma ferramenta, e a palavra foi gravada bem onde os dedos se fechariam.", "ANDRO", "andro", "mão?"),
    Vestigio("coluna", "campo_aberto", "A coluna partida", (-6.75, 75.25),
             "Restou a lista de alguma coisa. Os nomes foram arrancados a cinzel, com raiva, mas quem fez isso deixou a "
             "palavrinha que vinha antes de cada um. Ninguém perde tempo com as palavras pequenas.", "AL · AL · AL", "al", "a, o?"),
    Vestigio("martelada", "campo_aberto", "A marca na pedra", (9.5, 16.0),
             "Um afundamento redondo, liso como o fundo de uma tigela. Parece marca de martelo. Só que, para deixar uma "
             "marca deste tamanho, o ferreiro teria de ser mais alto que a torre da vila, e a pancada teria de vir de baixo."),
    Vestigio("soleira", "campo_aberto", "A soleira das ruínas", (6.0, 76.2),
             "As folhas de pedra não encostam uma na outra. Pela fresta passa luz e passa calor, mas não passa vento. No alto "
             "do arco, cada palavra tem a altura de um homem.", "VEL KAR · VEL ANDRO · AL DRAVA", "drava", ""),
    Vestigio("batente", "campo_aberto", "A pedra do batente", (-15.5, -23.2),
             "A capela nunca teve folha para fechar, e não é por abandono: o batente é liso, sem furo de dobradiça. Na altura da mão, alguém "
             "gravou um conselho na língua comum: entra quem confia, e quem confia entra de mãos vazias."),
    Vestigio("riscos", "campo_aberto", "Os riscos na parede", (-18.6, -23.7),
             "Riscos de faca, um por dia, em fileiras certinhas. São muitas mãos diferentes e muitos anos diferentes. Em todas as "
             "fileiras o último risco é o mais fundo. Embaixo de uma delas, com letra firme: devolvido com juros."),
    Vestigio("risco", "campo_aberto", "Um risco na terra", (207.0, -214.0),
             "Parece marca de roda, mas é uma só, e funda. Vai reta até uma pedra e continua do outro lado. A pedra está partida ao meio, e o corte é liso.",
             sabe="Não foi carroça.", falta="O que corta pedra sem diminuir o passo?"),
    Vestigio("escala", "dungeon", "A escala do turno", (-4.4, 2.0),
             "Três colunas gravadas na parede: quem carrega, quem pesa, quem descansa. A última está gasta de tanto dedo. "
             "Embaixo, em letra miúda e apressada: ele só escuta o gongo, e só se vier como vem no portão."),
    Vestigio("mesa", "dungeon", "A mesa do turno da noite", (8.2, 45.0),
             "Canecas de pedra, uma para cada trabalhador, viradas para baixo. A do capataz é maior e está de pé, seca. Pelo "
             "pó, faz muito tempo que ele espera alguém vir dizer que podem parar."),
    Vestigio("martelo", "dungeon", "O martelo", ONDE_O_MARTELO,
             "Um martelo de ferreiro, encostado na parede, de pé. Ninguém o deixou cair. O cabo está gasto no formato de uma mão só. "
             "Não há mais nada aqui, e não há mais ninguém.", sabe="O ferreiro velho chegou até aqui.", falta="Por onde ele seguiu sem o martelo?", so_vencida=True),
)
MARTELO = "martelo"

PALAVRAS = tuple(v.palavra for v in VESTIGIOS if v.palavra)
ULTIMA = "drava"
SEM_PALPITE = "Só esta ninguém arrisca dizer. Está gravada no lugar em que se poria a mão para entrar."
REVELACAO = ("Você lê a frase inteira, devagar, e chega à última palavra sem precisar que ninguém a explique. Então o chão "
             "responde: uma batida, outra, outra. Vêm do outro lado. Quem bate escuta um instante, como quem espera que abram.")


def _de(vid: Any) -> Optional[Vestigio]:
    return next((v for v in VESTIGIOS if v.id == vid), None)


def perto(zona: str, pos: tuple[float, float], vistos: Iterable[str], vencida: bool = False) -> list[dict[str, Any]]:
    """O que o jogador enxerga daqui. `ao_alcance` é o que ele pode examinar agora."""
    vistos = set(vistos)
    out = []
    for v in VESTIGIOS:
        d = math.dist(pos, v.pos)
        if v.zona == zona and d <= VISTA and (vencida or not v.so_vencida):
            out.append({"id": v.id, "nome": v.nome, "pos": list(v.pos), "visto": v.id in vistos, "ao_alcance": d <= ALCANCE})
    return out


def palavras_de(vistos: Iterable[str]) -> list[str]:
    vistos = set(vistos)
    return [v.palavra for v in VESTIGIOS if v.palavra and v.id in vistos]


def entendeu_tudo(vistos: Iterable[str]) -> bool:
    return set(palavras_de(vistos)) == set(PALAVRAS)


def diario(vistos: Iterable[str]) -> dict[str, Any]:
    """O que o jogador anotou: lugares e palavras, com palpite. Nada do que ele ainda não viu."""
    vistos = set(vistos)
    anotados = [{"id": v.id, "nome": v.nome, "texto": v.texto, "inscricao": v.inscricao} for v in VESTIGIOS if v.id in vistos]
    palavras = [{"palavra": v.palavra.upper(), "palpite": v.palpite or SEM_PALPITE, "onde": v.nome}
                for v in VESTIGIOS if v.palavra and v.id in vistos]
    return {"vestigios": anotados, "palavras": palavras, "completo": entendeu_tudo(vistos)}


def examinar(vid: Any, zona: str, pos: tuple[float, float], vistos: list[str], vencida: bool = False) -> Optional[dict[str, Any]]:
    """Examina um vestígio ao alcance e o anota em `vistos`. None se não há nada assim aqui."""
    v = _de(vid)
    if v is None or v.zona != zona or math.dist(pos, v.pos) > ALCANCE or v.so_vencida and not vencida:
        return None
    novo = v.id not in vistos
    antes = entendeu_tudo(vistos)
    if novo:
        vistos.append(v.id)
    out = {"id": v.id, "nome": v.nome, "texto": v.texto, "inscricao": v.inscricao, "novo": novo, "batidas": 0, **({"sabe": v.sabe, "falta": v.falta} if v.sabe else {})}
    # a frase só se fecha diante da soleira, com todas as outras palavras já encontradas
    if v.palavra == ULTIMA and entendeu_tudo(vistos):
        out["revelacao"], out["batidas"] = REVELACAO, 3
        out["primeira_vez"] = not antes or novo
    return out
