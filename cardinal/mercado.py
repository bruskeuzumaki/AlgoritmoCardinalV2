"""Mercado entre jogadores: oficinas vendem equipamento, qualquer um compra.

Regras do mundo (Constituição), valem para todos:
  - o preço anunciado fica numa faixa em torno do valor de referência da peça
    (sem preço absurdo para lavar moedas entre contas);
  - ninguém compra a própria obra (ela é sua, não é venda);
  - cada oficina tem um número máximo de ofertas abertas (sem encher a vitrine);
  - o mercado cobra um imposto que SAI do mundo;
  - oferta velha expira, e a peça volta à Guilda como sucata.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .constituicao import CONSTITUICAO, Constituicao
from .equipamento import Equipamento


class ErroDeMercado(Exception):
    """Operação recusada pelas regras do mercado."""


@dataclass
class Oferta:
    id: int
    equip: Equipamento
    oficina_id: int
    creditos: dict[str, float]   # quem forjou e quanto cada um fez: a venda se divide assim
    preco: int
    criada_em: int
    expira_em: int
    estado: str = "aberta"        # aberta | vendida | expirada
    comprador: Optional[str] = None


class Mercado:
    def __init__(self, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.c = constituicao
        self.ofertas: dict[int, Oferta] = {}
        self._prox = 1
        self.imposto_total = 0
        self.sucata_paga = 0
        self.vendas: list[tuple[str, float]] = []  # (raridade, preço / valor de referência)

    # --- consulta ---------------------------------------------------------
    def abertas(self) -> list[Oferta]:
        return [o for o in self.ofertas.values() if o.estado == "aberta"]

    def abertas_da_oficina(self, oficina_id: int) -> list[Oferta]:
        return [o for o in self.abertas() if o.oficina_id == oficina_id]

    def faixa_de_preco(self, equip: Equipamento) -> tuple[int, int]:
        ref = max(1, equip.valor)
        return (max(1, int(round(ref * self.c.mercado_preco_min))), int(round(ref * self.c.mercado_preco_max)))

    def indice_de_precos(self, raridade: Optional[str] = None) -> Optional[float]:
        """Média de (preço pago / valor de referência). Visão do Admin: nada individual."""
        xs = [r for rar, r in self.vendas if raridade is None or rar == raridade]
        return sum(xs) / len(xs) if xs else None

    # --- operações --------------------------------------------------------
    def anunciar(self, oficina_id: int, equip: Equipamento, creditos: dict[str, float],
                 preco: int, dia: int) -> Oferta:
        if equip.item.trincou:
            raise ErroDeMercado("peça trincada não se vende")
        if any(o.equip.id == equip.id and equip.id for o in self.abertas()):
            raise ErroDeMercado("peça já anunciada")
        lo, hi = self.faixa_de_preco(equip)
        if not lo <= preco <= hi:
            raise ErroDeMercado(f"preço fora da faixa do mercado ({lo} a {hi})")
        if len(self.abertas_da_oficina(oficina_id)) >= self.c.mercado_max_ofertas_por_oficina:
            raise ErroDeMercado("a oficina já tem ofertas demais abertas")
        o = Oferta(self._prox, equip, oficina_id, dict(creditos), int(preco), dia,
                   dia + self.c.mercado_validade_dias)
        self.ofertas[o.id] = o
        self._prox += 1
        return o

    def comprar(self, oferta_id: int, comprador: str, saldo: int) -> dict:
        """Fecha a venda. Devolve {'total', 'imposto', 'liquido'}; quem chama move as moedas."""
        o = self.ofertas.get(oferta_id)
        if o is None or o.estado != "aberta":
            raise ErroDeMercado("oferta indisponível")
        if comprador in o.equip.autores:
            raise ErroDeMercado("ninguém compra a própria obra")
        if saldo < o.preco:
            raise ErroDeMercado("moedas insuficientes")
        imposto = int(o.preco * self.c.mercado_imposto)
        o.estado, o.comprador = "vendida", comprador
        self.imposto_total += imposto
        self.vendas.append((o.equip.raridade, o.preco / max(1, o.equip.valor)))
        return {"total": o.preco, "imposto": imposto, "liquido": o.preco - imposto, "oferta": o}

    def expirar(self, dia: int) -> list[tuple[Oferta, int]]:
        """Ofertas vencidas viram sucata paga pela Guilda. Devolve [(oferta, moedas da sucata)]."""
        saida = []
        for o in self.abertas():
            if dia >= o.expira_em:
                o.estado = "expirada"
                sucata = int(o.equip.valor * self.c.mercado_sucata)
                self.sucata_paga += sucata
                saida.append((o, sucata))
        return saida
