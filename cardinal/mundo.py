"""Simulação do Mundo: estado persistente e DETERMINÍSTICO.

Sem IA generativa aqui: realismo exige consistência. A economia e as facções
evoluem por regras simples e previsíveis; o aleatório vem só dos jogadores.
"""

from __future__ import annotations

from typing import Any, Optional

from .conteudo import FACCOES
from .constituicao import CONSTITUICAO, Constituicao
from .modelos import Faccao, Necessidade

ORDEM = "ordem_do_martelo"
SEITA = "seita_das_cinzas"


class Mundo:
    def __init__(self, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.c = constituicao
        self.dia = 0
        self.recursos: dict[str, float] = {"ferro": 45.0}
        self.juramentos_desfeitos: dict[str, int] = {}       # qual -> dia. Só acontece uma vez, e não tem volta
        self.unicos_caidos: dict[str, dict] = {}             # o bicho que era um só -> em que dia e onde caiu (risca_chao.py). Uma vez, e para sempre
        self.saberes: dict[str, int] = {}                    # o que já contaram à informante -> quantas pessoas, nunca quem
        self.leilao: dict = {}                               # a casa de leilões (leilao.py): lotes abertos, caixa de quem está fora; vazio = nenhum
        self.encomendas: dict = {}                           # as encomendas entre jogadores (encomenda.py): ouro e reagentes em depósito, caixa de quem está fora; vazio = nenhuma
        self.veios: dict = {}                                # o que resta em cada veio de ferro e desde que dia (minerio.py); vazio = todos cheios
        self.guardiao: dict = {}                             # o primeiro Guardião: a preparação, a vida que resta, quem ajudou (guardiao.py)
        self.limiar_escassez = 35.0
        self.consumo_ferro = 10.0
        self.producao_base = 3.0
        self.limiar_ameaca = 50.0
        self.faccoes: dict[str, Faccao] = {
            fid: Faccao(fid, d["nome"], d["influencia"]) for fid, d in FACCOES.items()
        }
        self.faccoes[ORDEM].tensao_com[SEITA] = 20.0
        self.faccoes[SEITA].tensao_com[ORDEM] = 20.0
        self.necessidades: list[Necessidade] = []
        self._prox_id = 1
        self.dias_no_teto: dict[str, int] = {fid: 0 for fid in self.faccoes}
        self.arsenal_ativo = False
        self.armazem = None
        self.limiar_nucleos = 0
        self.desgaste_arsenal = 0.0
        self.limiar_arsenal = 0.0

    def ativar_arsenal(self, inicial: float = 30.0, desgaste: float = 4.0, limiar: float = 20.0) -> None:
        """Liga o arsenal da Ordem: o equipamento se gasta e precisa ser forjado."""
        self.arsenal_ativo = True
        self.recursos["arsenal"] = inicial
        self.desgaste_arsenal = desgaste
        self.limiar_arsenal = limiar

    def ativar_nucleos(self, armazem, limiar: int) -> None:
        """Liga a demanda por materiais de monstro: a Guilda compra quando o armazém seca."""
        self.armazem = armazem
        self.limiar_nucleos = limiar

    def retirar(self, recurso: str, quantidade: float) -> float:
        """Tira do estoque da vila o que houver, até `quantidade`. Devolve o que saiu."""
        saiu = max(0.0, min(quantidade, self.recursos.get(recurso, 0.0)))
        self.recursos[recurso] = self.recursos.get(recurso, 0.0) - saiu
        return saiu

    # --- economia -------------------------------------------------------
    def producao_ferro(self) -> float:
        # A Ordem forte protege a mina; a Seita forte a sabota.
        diff = self.faccoes[ORDEM].influencia - self.faccoes[SEITA].influencia
        return self.producao_base * (1 + diff / 200.0)

    def avancar_economia(self) -> None:
        self.recursos["ferro"] = max(
            0.0, self.recursos["ferro"] - self.consumo_ferro + self.producao_ferro()
        )
        if self.arsenal_ativo:
            self.recursos["arsenal"] = max(0.0, self.recursos["arsenal"] - self.desgaste_arsenal)

    # --- necessidades ---------------------------------------------------
    def _tem_necessidade_ativa(self, tipo: str) -> bool:
        return any(n.tipo == tipo and n.estado != "atendida" for n in self.necessidades)

    def detectar_necessidades(self, dia: int) -> list[Necessidade]:
        novas: list[Necessidade] = []
        ferro = self.recursos["ferro"]
        if ferro < self.limiar_escassez and not self._tem_necessidade_ativa("escassez_recurso"):
            grav = round(min(1.0, 1 - ferro / self.limiar_escassez), 2)
            novas.append(
                Necessidade(self._prox_id, dia, "escassez_recurso",
                            {"local": "vila_piloto", "recurso": "ferro"}, grav)
            )
            self._prox_id += 1
        seita = self.faccoes[SEITA].influencia
        if seita >= self.limiar_ameaca and not self._tem_necessidade_ativa("ameaca_faccao"):
            grav = round(min(1.0, max(0.1, (seita - 50) / 40)), 2)
            novas.append(
                Necessidade(self._prox_id, dia, "ameaca_faccao",
                            {"local": "vila_piloto", "faccao": SEITA}, grav)
            )
            self._prox_id += 1
        if (self.arsenal_ativo and self.recursos["arsenal"] < self.limiar_arsenal
                and not self._tem_necessidade_ativa("demanda_equipamento")):
            grav = round(min(1.0, max(0.1, 1 - self.recursos["arsenal"] / self.limiar_arsenal)), 2)
            novas.append(
                Necessidade(self._prox_id, dia, "demanda_equipamento",
                            {"local": "vila_piloto", "recurso": "arsenal"}, grav)
            )
            self._prox_id += 1
        if (self.armazem is not None and self.armazem.nucleos("incomum") < self.limiar_nucleos
                and not self._tem_necessidade_ativa("demanda_material")):
            grav = round(min(1.0, max(0.1, 1 - self.armazem.nucleos("incomum") / self.limiar_nucleos)), 2)
            novas.append(
                Necessidade(self._prox_id, dia, "demanda_material",
                            {"local": "vila_piloto", "material": "nucleo"}, grav)
            )
            self._prox_id += 1
        self.necessidades.extend(novas)
        return novas

    def necessidade(self, nid: int) -> Necessidade:
        return next(n for n in self.necessidades if n.id == nid)

    # --- efeitos no mundo -----------------------------------------------
    def aplicar_efeito_faccao(self, faccao: str, delta: float) -> None:
        f = self.faccoes[faccao]
        f.influencia = self.c.limitar_influencia(f.influencia + delta)

    def aplicar_tensao(self, delta: float) -> None:
        a, b = self.faccoes[ORDEM], self.faccoes[SEITA]
        novo = self.c.limitar_tensao(a.tensao_com[SEITA] + delta)
        a.tensao_com[SEITA] = novo
        b.tensao_com[ORDEM] = novo

    def tensao(self) -> float:
        return self.faccoes[ORDEM].tensao_com[SEITA]

    def aplicar_rendimento(self, rendimento: dict[str, Any]) -> None:
        """O que uma missão cumprida muda na Simulação."""
        if "recurso" in rendimento:
            self.recursos[rendimento["recurso"]] += rendimento["quantidade"]
        for ef in rendimento.get("efeitos", []):
            self.aplicar_efeito_faccao(ef["faccao"], ef["delta_influencia"])
        if "delta_tensao" in rendimento:
            self.aplicar_tensao(rendimento["delta_tensao"])

    def decair_tensao(self) -> None:
        if self.tensao() > 10:
            self.aplicar_tensao(-1)

    def contar_teto(self, margem: float = 5.0) -> None:
        for fid, f in self.faccoes.items():
            if f.influencia >= self.c.influencia_max - margem:
                self.dias_no_teto[fid] += 1
            else:
                self.dias_no_teto[fid] = 0

    def instantaneo(self) -> dict[str, Optional[float]]:
        extra = {"arsenal": round(self.recursos["arsenal"], 1)} if self.arsenal_ativo else {}
        return {
            **extra,
            "dia": self.dia,
            "ferro": round(self.recursos["ferro"], 1),
            "ordem": round(self.faccoes[ORDEM].influencia, 1),
            "seita": round(self.faccoes[SEITA].influencia, 1),
            "tensao": round(self.tensao(), 1),
        }
