"""Oficinas: onde se forja. Jogadores entram numa oficina ou criam a sua.

Regras (limites vêm da Constituição; nem o dono nem o Cardinal passam delas):
  - existe sempre a FORJA COMUNAL da vila, aberta a todos, que só trabalha
    ferro bruto (quem quer aço precisa de reputação, e reputação vem de entregas);
  - criar uma oficina custa moedas (sumidouro) e cada pessoa pertence a uma só;
  - o dono pode cobrar uma taxa sobre a recompensa, até o teto da Constituição;
  - o resto é dividido entre quem forjou, pelo trabalho de cada um nos gestos;
  - o estoque de ferro vem do estoque da vila (em barras): forjar disputa ferro com todos.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from .constituicao import CONSTITUICAO, Constituicao
from .ferraria.avaliacao import ItemForjado
from .modelos import Pedido
from .raridade import indice
from .mundo import Mundo

ID_COMUNAL = 0
# O ferro da vila é contado em "barras" do estoque da vila. Cada kg de peça pronta
# consome várias: minério vira ferro com perda (carvão, escória, refino).
UNIDADES_DE_FERRO_POR_KG = 4.0


def ferro_necessario(receita: dict[str, Any]) -> float:
    from .ferraria.receitas import PERDA_NA_FORJA
    return receita["massa_kg"] * PERDA_NA_FORJA * UNIDADES_DE_FERRO_POR_KG


class ErroDeOficina(Exception):
    """Pedido recusado pelas regras do mundo."""


@dataclass
class Oficina:
    id: int
    nome: str
    dono: Optional[str]  # None = forja comunal (NPC)
    criada_em: int
    membros: dict[str, int] = field(default_factory=dict)  # jogador -> dia em que entrou
    taxa: float = 0.15
    estoque_ferro: float = 0.0
    reputacao: float = 0.0
    cofre: int = 0
    entregas: int = 0
    aberta: bool = True

    @property
    def comunal(self) -> bool:
        return self.dono is None


class RegistroDeOficinas:
    def __init__(self, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.c = constituicao
        self.oficinas: dict[int, Oficina] = {
            ID_COMUNAL: Oficina(ID_COMUNAL, "Forja Comunal da Vila", None, 0, taxa=0.20)
        }
        self.carteiras: dict[str, int] = {}
        self.pago_em_encomendas = 0   # recompensas de encomendas pagas pela Guilda (fonte de moedas)
        self._onde: dict[str, int] = {}  # jogador -> oficina (só quem pertence a uma)
        self._prox = 1

    # --- consulta --------------------------------------------------------
    def oficina_de(self, jogador: str) -> Optional[Oficina]:
        oid = self._onde.get(jogador)
        return self.oficinas[oid] if oid is not None else None

    def saldo(self, jogador: str) -> int:
        return self.carteiras.get(jogador, 0)

    def creditar(self, jogador: str, moedas: int) -> None:
        self.carteiras[jogador] = self.carteiras.get(jogador, 0) + int(moedas)

    def abertas_com_vaga(self) -> list[Oficina]:
        return [o for o in self.oficinas.values()
                if not o.comunal and o.aberta and len(o.membros) < self.c.max_membros_oficina]

    # --- ciclo de vida ---------------------------------------------------
    def criar(self, jogador: str, nome: str, dia: int) -> Oficina:
        nome = (nome or "").strip()
        if not 3 <= len(nome) <= 30:
            raise ErroDeOficina("o nome deve ter entre 3 e 30 caracteres")
        if any(o.nome.casefold() == nome.casefold() for o in self.oficinas.values()):
            raise ErroDeOficina("já existe uma oficina com esse nome")
        if jogador in self._onde:
            raise ErroDeOficina("você já pertence a uma oficina; saia antes de criar outra")
        if self.saldo(jogador) < self.c.oficina_custo_criacao:
            raise ErroDeOficina(f"criar uma oficina custa {self.c.oficina_custo_criacao} moedas")
        self.carteiras[jogador] -= self.c.oficina_custo_criacao  # as moedas saem do mundo
        o = Oficina(self._prox, nome, jogador, dia, membros={jogador: dia})
        self.oficinas[o.id] = o
        self._onde[jogador] = o.id
        self._prox += 1
        return o

    def entrar(self, jogador: str, oficina_id: int, dia: int) -> Oficina:
        o = self.oficinas.get(oficina_id)
        if o is None or o.comunal:
            raise ErroDeOficina("oficina inexistente")
        if jogador in self._onde:
            raise ErroDeOficina("você já pertence a uma oficina")
        if not o.aberta:
            raise ErroDeOficina("a oficina não está aceitando membros")
        if len(o.membros) >= self.c.max_membros_oficina:
            raise ErroDeOficina("a oficina está cheia")
        o.membros[jogador] = dia
        self._onde[jogador] = o.id
        return o

    def sair(self, jogador: str, mundo: Optional[Mundo] = None) -> Optional[Oficina]:
        """Sai da oficina. O dono que sai passa o comando a quem entrou primeiro;
        se não sobrar ninguém, a oficina fecha (o ferro do estoque volta à vila)."""
        o = self.oficina_de(jogador)
        if o is None:
            raise ErroDeOficina("você não pertence a nenhuma oficina")
        del o.membros[jogador]
        del self._onde[jogador]
        if not o.membros:
            if mundo is not None:
                mundo.recursos["ferro"] += o.estoque_ferro
            del self.oficinas[o.id]
            return None
        if o.dono == jogador:
            o.dono = min(o.membros, key=lambda m: (o.membros[m], m))
        return o

    def definir_taxa(self, jogador: str, taxa: float) -> float:
        o = self.oficina_de(jogador)
        if o is None or o.dono != jogador:
            raise ErroDeOficina("só o dono define a taxa")
        if not 0.0 <= taxa <= self.c.taxa_max_oficina:
            raise ErroDeOficina(f"a taxa vai de 0 a {self.c.taxa_max_oficina:.0%} (Constituição)")
        o.taxa = float(taxa)
        return o.taxa

    # --- reputação e materiais -------------------------------------------
    def materiais(self, oficina: Oficina) -> tuple[str, ...]:
        mats = ["ferro_bruto"]
        if oficina.reputacao >= self.c.reputacao_para_refinado:
            mats.append("ferro_refinado")
        if oficina.reputacao >= self.c.reputacao_para_aco:
            mats.append("aco")
        return tuple(mats)

    # --- ferro -----------------------------------------------------------
    def abastecer(self, oficina: Oficina, mundo: Mundo, kg: float) -> float:
        """Puxa ferro do estoque da vila, até o limite de estoque da oficina."""
        espaco = self.c.estoque_maximo(max(1, len(oficina.membros))) - oficina.estoque_ferro
        pedido = max(0.0, min(kg, espaco))
        recebido = mundo.retirar("ferro", pedido)
        oficina.estoque_ferro += recebido
        return recebido

    def gastar_ferro(self, oficina: Oficina, kg: float) -> None:
        if kg > oficina.estoque_ferro + 1e-9:
            raise ErroDeOficina("ferro insuficiente na oficina")
        oficina.estoque_ferro -= kg

    def pagar_venda(self, oficina: Oficina, liquido: int, creditos: dict[str, float]) -> dict[str, Any]:
        """Divide o líquido de uma venda: taxa da oficina, resto pelo trabalho de cada um."""
        taxa = int(liquido * oficina.taxa)
        oficina.cofre += taxa
        partes = _repartir(liquido - taxa, creditos)
        for jogador, moedas in partes.items():
            self.creditar(jogador, moedas)
        return {"taxa": taxa, "partes": partes}

    # --- entrega ---------------------------------------------------------
    def avaliar_entrega(self, pedido: Pedido, item: ItemForjado, receita_id: str,
                        raridade: Optional[str] = None) -> Optional[str]:
        """Devolve o motivo da recusa, ou None se a peça atende a encomenda."""
        ex = pedido.exigencia
        if ex is None:
            return "este pedido não é uma encomenda de equipamento"
        if receita_id != ex["receita"]:
            return f"a encomenda pede {ex['receita']}"
        if item.trincou:
            return "a peça trincou"
        exigida = ex.get("raridade_minima", "normal")
        if raridade is not None and indice(raridade) < indice(exigida):
            return f"a encomenda pede raridade {exigida}, a peça saiu {raridade}"
        if item.score < ex["qualidade_minima"]:
            return f"qualidade {item.score:.0f} abaixo do mínimo {ex['qualidade_minima']}"
        return None

    def pagar(self, oficina: Oficina, pedido: Pedido, item: ItemForjado,
              creditos: dict[str, float]) -> dict[str, Any]:
        """Paga a recompensa: taxa da oficina, resto dividido pelo trabalho de cada um."""
        ex = pedido.exigencia or {}
        minimo = ex.get("qualidade_minima", 0)
        excesso = max(0.0, item.score - minimo) / max(1.0, 100.0 - minimo)
        total = int(min(self.c.recompensa_max,
                        round(pedido.recompensa * (1.0 + self.c.bonus_qualidade_max * excesso))))
        taxa = int(total * oficina.taxa)
        a_repartir = total - taxa
        oficina.cofre += taxa
        self.pago_em_encomendas += total
        partes = _repartir(a_repartir, creditos)
        for jogador, moedas in partes.items():
            self.creditar(jogador, moedas)
        oficina.entregas += 1
        oficina.reputacao += max(1.0, (item.score - 40.0) / 6.0)
        return {"total": total, "taxa": taxa, "partes": partes, "oficina": oficina.id}


def _repartir(total: int, creditos: dict[str, float]) -> dict[str, int]:
    """Divide inteiros sem perder nem inventar moedas: o resto vai a quem mais fez."""
    if not creditos or total <= 0:
        return {}
    soma = sum(creditos.values())
    partes = {j: int(total * c / soma) for j, c in creditos.items()}
    sobra = total - sum(partes.values())
    ordem = sorted(creditos, key=lambda j: (-creditos[j], j))
    for j in ordem[:sobra]:
        partes[j] += 1
    return partes
