"""Obras: o que faz a lâmina de um jogador ser só dele.

Uma obra guarda o que ela É (receita, metal, nota, quem fez, número de nascença), o núcleo que recebeu e o que VIVEU na
mão de quem a empunha. O cliente transforma isso em forma, cor, brilho e inscrições, sempre as mesmas para todos.

A aparência, o núcleo e as palavras não dão poder. Só a TÉCNICA dá, e pouco: a nota acima de 40 soma até 8% ao poder de quem
empunha, para a mão do ferreiro valer sem obrigar ninguém a forjar. A raridade segue a regra do equipamento: o metal e o núcleo a elevam, e a classe de quem forja é o
teto. Peça normal não brilha.

As palavras: uma lâmina vivida ganha inscrições que ninguém gravou. Cada uma nasce de um jeito de viver (lutar, lutar
junto, levantar alguém). O jogo não diz por quê, nem o que querem dizer.
"""

from __future__ import annotations

from typing import Any, Optional

from .combate import Arma, custo_do_reparo
from .constituicao import CONSTITUICAO, Constituicao
from .equipamento import raridade_possivel
from .historia import nome_da_lamina
from .raridade import indice

DE_EMPUNHAR = ("faca", "espada_curta")
# material da caça -> de que jeito a lâmina brilha (o cliente desenha)
ENCANTOS = {"presa_afiada": "uivo", "nucleo_de_ferro_selvagem": "furia", "nucleo_de_minerio": "terra", "nucleo_de_brasa": "brasa",
            "nucleo_de_runa": "runa", "nucleo_do_abismo": "abismo", "nucleo_primordial": "primordial",
            "lasca_do_silencio": "silencio"}
# palavra -> (o que conta, quantas vezes)
PALAVRAS = {"ANDRO": ("levantou", 1), "KAR": ("juntos", 10), "VEL": ("abates", 25)}
NOTA_QUE_PESA = 40.0
GANHO_MAXIMO = 0.08
FEITOS = tuple(f for f, _ in PALAVRAS.values())


class ErroDaObra(ValueError):
    """A obra não pode receber isso. A mensagem é para o jogador."""


def completar(obra: dict[str, Any], teto: str) -> dict[str, Any]:
    """Campos que faltam numa obra (nova, ou de antes de existirem). Nunca troca o que ela já tem."""
    lamina = obra["receita"] in DE_EMPUNHAR and not obra["trincou"]
    padrao = {"encanto": None, "vividos": {f: 0 for f in FEITOS}, "palavras": [], "durabilidade": 1.0,
              "raridade": "normal" if obra["trincou"] else raridade_possivel(obra["material"], teto),
              "nome": nome_da_lamina(obra["nascenca"]) if lamina else ""}
    return {**padrao, **obra}


def pode_empunhar(obra: dict[str, Any]) -> bool:
    return obra["receita"] in DE_EMPUNHAR and not obra["trincou"] and not obra.get("entregue")


def serve_de_nucleo(material: str, raridade: str) -> bool:
    return material in ENCANTOS and indice(raridade) >= 1


def ganho_da_nota(obra: Optional[dict[str, Any]]) -> float:
    """Fração somada ao poder de quem empunha. Nota baixa nunca atrapalha, e o desgaste só encolhe este ganho, até o piso."""
    if obra is None:
        return 0.0
    cheio = GANHO_MAXIMO * max(0.0, min(100.0, obra["nota"]) - NOTA_QUE_PESA) / (100.0 - NOTA_QUE_PESA)
    piso = CONSTITUICAO.durabilidade_piso
    return cheio * (piso + (1.0 - piso) * obra.get("durabilidade", 1.0))


# --- desgaste e conserto: as mesmas regras das armas do mundo simulado (combate.py) -------------------------
def desgastar(obra: dict[str, Any], c: Constituicao = CONSTITUICAO, parte: float = 1.0) -> None:
    obra["durabilidade"] = round(max(0.0, obra.get("durabilidade", 1.0) - c.desgaste_por_derrota * parte), 3)


def reparar(obra: dict[str, Any], dono: str, quanto: float, c: Constituicao = CONSTITUICAO) -> bool:
    """No campo, sem bigorna nem moeda: um pouco do fio, até onde a bigorna iria. Verdadeiro se havia o que fazer."""
    _, ate = conserto(obra, dono, c)
    d = obra.get("durabilidade", 1.0)
    if d >= ate:
        return False
    if quanto:
        obra["durabilidade"] = round(min(ate, d + quanto), 3)
    return True


def estado(obra: dict[str, Any]) -> str:
    d = obra.get("durabilidade", 1.0)
    return "inteira" if d >= 0.95 else "marcada" if d >= 0.6 else "gasta" if d >= 0.25 else "cega"


def conserto(obra: dict[str, Any], dono: str, c: Constituicao = CONSTITUICAO) -> tuple[int, float]:
    """(preço, até onde volta). Quem forjou a própria lâmina a devolve inteira; a de outra mão, só até certo ponto.
    Preço 0: não há o que consertar."""
    ate = 1.0 if obra["autor"] == dono else c.reparo_restaura_npc
    d = obra.get("durabilidade", 1.0)
    if d >= ate:
        return 0, ate
    custo = custo_do_reparo(Arma(obra["raridade"], obra["nota"], durabilidade=d), c)
    return max(1, round(custo * dict(c.reparo_npc_fator_por_raridade)[obra["raridade"]])), ate


def vista(obra: Optional[dict[str, Any]]) -> str:
    """O que os olhos dos outros precisam saber, curto porque vai em todo retrato da zona."""
    if obra is None:
        return ""
    e = obra["encanto"]
    return "|".join((obra["receita"], obra["material"], str(int(round(obra["nota"]))), obra["raridade"], str(obra["nascenca"]),
                     ENCANTOS[e["material"]] if e else "", ",".join(obra["palavras"])))


def engastar(obra: dict[str, Any], material: str, raridade: str, teto: str) -> None:
    """Põe um núcleo na lâmina. O anterior, se havia, se desfaz no fogo."""
    if not pode_empunhar(obra):
        raise ErroDaObra("só uma lâmina inteira recebe um núcleo")
    if material not in ENCANTOS:
        raise ErroDaObra("isso só faria fumaça")
    if indice(raridade) < 1:
        raise ErroDaObra("este está apagado por dentro: procure um mais raro")
    nova = raridade_possivel(obra["material"], teto, raridade)
    if indice(nova) < 1:
        raise ErroDaObra("a sua mão ainda não sustenta esse brilho: a classe precisa crescer")
    obra["encanto"] = {"material": material, "raridade": raridade}
    obra["raridade"] = nova


def viver(obra: dict[str, Any], feito: str) -> Optional[str]:
    """A lâmina viu acontecer. Devolve a palavra que apareceu nela agora, se apareceu."""
    obra["vividos"][feito] = obra["vividos"].get(feito, 0) + 1
    for palavra, (qual, quantas) in PALAVRAS.items():
        if qual == feito and palavra not in obra["palavras"] and obra["vividos"][feito] >= quantas:
            obra["palavras"].append(palavra)
            return palavra
    return None
