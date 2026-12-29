"""Guilda de Aventureiros: transforma NECESSIDADES do mundo em PEDIDOS.

A missão nasce de uma carência real da simulação, não é sorteada. Os modelos
base são escritos por designers; o Gerador só varia parâmetros (recompensa,
emissor) dentro dos limites da Constituição. Em produção, uma camada de IA
generativa poderia redigir o texto, sempre sobre fatos que a Simulação já
definiu; aqui o texto vem de um template para manter o protótipo determinístico.
"""

from __future__ import annotations

import random
from collections import defaultdict
from typing import Optional

from .catalogo import LeitorCatalogo
from .constituicao import CONSTITUICAO, Constituicao
from .modelos import Necessidade, Pedido
from .raridade import indice


VIVOS = ("aberto", "com_visitante")        # no quadro, ou reservado por um jogador


class Guilda:
    def __init__(self, catalogo: LeitorCatalogo, rng: random.Random,
                 constituicao: Constituicao = CONSTITUICAO) -> None:
        self.catalogo = catalogo
        self.rng = rng
        self.c = constituicao
        self.pedidos: list[Pedido] = []
        self._prox_id = 1
        self._vistos: dict[int, set[str]] = defaultdict(set)
        # contagens agregadas por (modelo, versão): sem identidade de jogador
        self.vistos_por_versao: dict[tuple[str, int], int] = defaultdict(int)
        self.aceitos_por_versao: dict[tuple[str, int], int] = defaultdict(int)

    # --- emissão --------------------------------------------------------
    def emitir(self, necessidade: Necessidade, dia: int, capacidade: str = "lendaria") -> Pedido:
        """`capacidade` é a maior raridade que a vila já consegue forjar (informação pública
        do quadro de ofícios). A Guilda não pede o que ninguém pode fazer: pedido impossível
        seria uma dica de que existe progressão escondida."""
        candidatos = [
            k for k in self.catalogo.chaves("modelo:")
            if self.catalogo.atual(k)["atende"] == necessidade.tipo
            and indice(self.catalogo.atual(k).get("exigencia", {}).get("raridade_minima", "normal"))
            <= indice(capacidade)
        ]
        chave = self.rng.choice(candidatos)
        modelo = self.catalogo.atual(chave)
        base = modelo["recompensa_base"]
        recompensa = round(base * (1 + 0.5 * necessidade.gravidade))
        recompensa = int(max(self.c.recompensa_min, min(self.c.recompensa_max, recompensa)))
        emissor = self.rng.choice(modelo["emissores"])
        pedido = Pedido(
            id=self._prox_id,
            necessidade_id=necessidade.id,
            tipo=necessidade.tipo,
            modelo_id=chave,
            modelo_versao=self.catalogo.versao(chave),
            emissor=emissor,
            faccao=modelo.get("faccao"),
            etapas=list(modelo.get("etapas", {})),
            exigencia=dict(modelo["exigencia"]) if "exigencia" in modelo else None,
            coleta=dict(modelo["coleta"]) if "coleta" in modelo else None,
            recompensa=recompensa,
            rendimento=modelo["rendimento"],
            criado_em=dia,
            expira_em=dia + modelo["expira_dias"],
            texto=modelo["texto"].format(emissor=emissor),
        )
        self._prox_id += 1
        self.pedidos.append(pedido)
        necessidade.estado = "em_atendimento"
        return pedido

    # --- quadro ---------------------------------------------------------
    def abertos(self) -> list[Pedido]:
        return [p for p in self.pedidos if p.estado == "aberto"]

    def registrar_visualizacao(self, pedido: Pedido, pseudonimo: str) -> None:
        if pseudonimo not in self._vistos[pedido.id]:
            self._vistos[pedido.id].add(pseudonimo)
            pedido.visto_por += 1
            self.vistos_por_versao[(pedido.modelo_id, pedido.modelo_versao)] += 1

    def registrar_aceite(self, pedido: Pedido) -> None:
        pedido.tentativas += 1
        self.aceitos_por_versao[(pedido.modelo_id, pedido.modelo_versao)] += 1

    def cumprir(self, pedido: Pedido, dia: int) -> None:
        pedido.estado = "cumprido"
        pedido.encerrado_em = dia

    # --- expiração e classificação -------------------------------------
    def expirar(self, dia: int) -> list[Pedido]:
        """Encerra pedidos vencidos e classifica o motivo de cada um. O que está com um jogador vence como os outros,
        mesmo que ele nunca volte para dizer."""
        encerrados: list[Pedido] = []
        for p in self.pedidos:
            if p.estado not in VIVOS or dia < p.expira_em:
                continue
            if p.estado == "com_visitante":
                p.estado = "venceu_com_visitante"
            elif p.tentativas > 0:
                p.estado = "falhou"
            elif p.visto_por > 0:
                p.estado = "expirou_visto_e_recusado"
            else:
                p.estado = "expirou_sem_ser_visto"
            p.encerrado_em = dia
            encerrados.append(p)
        return encerrados

    def taxa_aceite(self, modelo_id: str, versao: int) -> Optional[dict]:
        vistos = self.vistos_por_versao[(modelo_id, versao)]
        aceitos = self.aceitos_por_versao[(modelo_id, versao)]
        if vistos == 0:
            return None
        return {"vistos": vistos, "aceitos": aceitos, "taxa": aceitos / vistos}
