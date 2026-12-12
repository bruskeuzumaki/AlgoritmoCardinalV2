"""Avaliação do item forjado, com diagnóstico que aponta a ETAPA culpada.

O diagnóstico faz duas coisas: dá ao jogador o retorno de um mestre ferreiro
("trincou porque a peça estava grossa de um lado e fina do outro") e dá ao
Cardinal a etapa onde as falhas se concentram, no mesmo vocabulário do funil.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from . import fisica as F
from .receitas import PERDA_NA_FORJA

ETAPAS = ("aquecer", "martelar", "temperar", "revenir", "acabar")
TIERS = ((85.0, "Mestre"), (72.0, "Rara"), (55.0, "Boa"), (35.0, "Comum"), (0.0, "Refugo"))


@dataclass
class ItemForjado:
    receita_id: str
    material: str
    score: float
    tier: str
    forma: float
    dureza: float
    tenacidade: float
    homogeneidade: float
    acabamento: float
    fissuras: float
    trincou: bool
    valor: int
    ferro_consumido: float
    golpes: int
    tempo_total: float
    defeitos: list[dict[str, Any]] = field(default_factory=list)

    @property
    def codigos(self) -> list[str]:
        return [d["codigo"] for d in self.defeitos]

    def etapa_critica(self):
        """Etapa do defeito mais grave, ou None se a peça saiu limpa."""
        graves = [d for d in self.defeitos if d["gravidade"] >= 2]
        pool = graves or self.defeitos
        if not pool:
            return None
        return max(pool, key=lambda d: d["gravidade"])["etapa"]


def _forma(s) -> tuple[float, float]:
    """(forma 0..1, maior desgaste além do alvo). Excesso de metal é corrigível; falta, não."""
    alvo = s.receita["perfil_alvo"]
    erros = []
    pior_fino = 0.0
    for e, a in zip(s.espessura, alvo):
        d = e - a
        if d < 0:
            pior_fino = max(pior_fino, -d)
        erros.append(min(1.0, (-d * 1.5 if d < 0 else d) / 0.25))
    return 1.0 - sum(erros) / len(erros), pior_fino


def pontuacao_do_tratamento(s) -> float:
    """Só dureza e tenacidade (usada por quem escolhe a cor de revenimento)."""
    r = s.receita
    dur = F.limitar(1.0 - abs(s.dureza - r["dureza_alvo"]) / 20.0)
    ten = F.limitar(s.tenacidade / r["tenacidade_min"])
    return 0.5 * dur + 0.5 * ten


def diagnosticar(s, forma: float, pior_fino: float, acab: float) -> list[dict[str, Any]]:
    r = s.receita
    d: list[dict[str, Any]] = []

    def add(codigo: str, etapa: str, gravidade: int, msg: str) -> None:
        d.append({"codigo": codigo, "etapa": etapa, "gravidade": gravidade, "mensagem": msg})

    if s.queima > 0.15:
        add("queimado", "aquecer", 3 if s.queima > 0.5 else 2,
            "O ferro queimou no fogo (branco, soltando faíscas): perdeu carbono e ficou esfarelento. "
            "Tire a peça do fogo no amarelo.")
    if s.golpes and s.golpes_frios / s.golpes > 0.15:
        add("martelagem_fria", "martelar", 2 if s.golpes_frios / s.golpes > 0.3 else 1,
            "Muitos golpes com a peça fria (abaixo do vermelho cereja): isso só cria tensões e trincas. "
            "Volte ao fogo antes que a cor apague.")
    if forma < 0.7:
        add("forma_irregular", "martelar", 2 if forma < 0.5 else 1,
            "O perfil ficou longe do alvo. Mire na zona mais grossa e bata mais leve perto da medida final.")
    if pior_fino > 0.10:
        add("perfil_fino_demais", "martelar", 1,
            "Alguma zona ficou mais fina que o alvo. Metal não volta: diminua a força perto do fim.")
    if s.temperada and s.austenitizou is False:
        add("tempera_fria", "temperar", 2,
            f"Temperada abaixo da temperatura crítica (~{F.temperatura_critica(s.carbono):.0f} °C): "
            "não endureceu. Aqueça até o vermelho claro antes de mergulhar.")
    if s.temperada and s.grao > 0.3:
        add("grao_grosso", "temperar", 2,
            "Temperada quente demais: o grão cresceu e a peça ficou quebradiça. Mergulhe logo ao atingir a cor certa.")
    if s.trincou:
        add("trincou_na_tempera", "temperar", 3,
            "A peça TRINCOU no banho. Meio muito severo para este teor de carbono, ou peça grossa de um lado e "
            "fina do outro, ou com tensões de martelagem fria. Óleo é mais brando que água.")
    elif s.fissuras >= 0.5:
        add("fissuras", "temperar" if s.temperada else "martelar", 2,
            "A peça tem microfissuras: vai quebrar sob carga.")
    if r["requer_tempera"] and s.temperada and not s.trincou and s.dureza < r["dureza_alvo"] - 8:
        etapa = "temperar" if s.austenitizou is False or s.revenida is False else "revenir"
        add("mole_demais", etapa, 1,
            "Dureza abaixo do esperado: o fio vai amassar. Mais carbono (aço), banho mais severo ou menos revenimento.")
    if r["requer_tempera"] and not s.temperada:
        add("sem_tempera", "temperar", 2, "A receita pede têmpera e a peça foi só normalizada: ficou macia.")
    if not s.trincou and s.tenacidade < r["tenacidade_min"] * 0.7:
        add("quebradica", "revenir", 2,
            "Frágil demais: falta revenimento (ou a têmpera foi forte demais). Reveni até a cor palha ou marrom.")
    if acab < 0.5:
        add("acabamento_pobre", "acabar", 1, "Acabamento incompleto: dedique mais tempo e cuidado ao polimento.")
    if s.material.qualidade < 0.7:
        add("material_limita", "aquecer", 0,
            f"O material ({s.material.nome}) limita a qualidade máxima desta peça.")
    return d


def avaliar(s) -> ItemForjado:
    r = s.receita
    forma, pior_fino = _forma(s)
    homog = s.material.pureza * (1.0 - min(1.0, s.queima))
    dur = F.limitar(1.0 - abs(s.dureza - r["dureza_alvo"]) / 20.0)
    ten = F.limitar(s.tenacidade / r["tenacidade_min"])
    base = 0.30 * forma + 0.25 * dur + 0.20 * ten + 0.10 * homog + 0.15 * s.acabamento
    penal = 1.0 - min(0.6, 0.25 * s.fissuras) - min(0.3, 0.5 * s.tensao)
    # O material escala a nota (não a corta): bom material não substitui a técnica,
    # e a habilidade continua aparecendo mesmo com ferro ruim.
    fator_material = 0.55 + 0.45 * s.material.qualidade
    score = 100.0 * base * max(0.0, penal) * fator_material
    if s.trincou:
        score = 0.0
    score = round(F.limitar(score, 0.0, 100.0), 1)
    tier = next(nome for limite, nome in TIERS if score >= limite)
    base_valor = r["valor_base"]
    valor = round(base_valor * 0.05) if s.trincou else round(base_valor * (0.25 + 1.75 * (score / 100.0) ** 2))
    return ItemForjado(
        receita_id=r["id"], material=s.material.nome, score=score, tier=tier,
        forma=round(forma, 3), dureza=round(s.dureza, 1), tenacidade=round(s.tenacidade, 3),
        homogeneidade=round(homog, 3), acabamento=round(s.acabamento, 3),
        fissuras=round(s.fissuras, 3), trincou=s.trincou, valor=int(valor),
        ferro_consumido=round(r["massa_kg"] * PERDA_NA_FORJA, 2),
        golpes=s.golpes, tempo_total=round(s.tempo, 1),
        defeitos=diagnosticar(s, forma, pior_fino, s.acabamento),
    )
