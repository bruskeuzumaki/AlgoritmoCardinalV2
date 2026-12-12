"""Classes: linhas de evolução com condições SECRETAS e restritas.

Regras do projeto:
  - todo personagem começa só com classes normais;
  - as classes de maior raridade se destravam por condições dentro do jogo,
    sem missão, rumor ou dica que as anuncie: a recompensa é a própria classe;
  - algumas classes têm LIMITAÇÕES: se o personagem sair do caminho, perde a
    chance de tê-la, para sempre, naquele personagem;
  - o Cardinal não lê nem edita este catálogo (ele nem entra no catálogo que o
    Cardinal enxerga): se pudesse, acabaria vazando ou facilitando o segredo.
    Só designers (humanos) veem as condições.

Condições são dados sobre os CONTADORES do personagem, que só crescem. Por isso
uma limitação "no máximo N" que foi ultrapassada nunca mais volta atrás.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional

from .raridade import RARIDADES, indice

SLOTS = ("combate", "profissao")  # uma classe de cada tipo por personagem


@dataclass(frozen=True)
class ClasseDef:
    id: str
    nome: str
    slot: str
    raridade: str
    linha: str                       # ex.: "ferreiro"
    evolui_de: Optional[str] = None  # classe anterior da linha (None = classe inicial)
    condicoes: tuple[dict[str, Any], ...] = ()    # todas precisam valer: {"contador": c, "min": n}
    limitacoes: tuple[dict[str, Any], ...] = ()   # nenhuma pode ser violada: {"contador": c, "max": n}


class ClasseDesconhecida(KeyError):
    pass


@dataclass
class Personagem:
    id: str
    sorte: float = 10.0                       # estatística privada; afeta SÓ a qualidade dos drops
    classes: dict[str, str] = field(default_factory=dict)       # slot -> classe_id
    contadores: dict[str, float] = field(default_factory=dict)
    perdidas: set[str] = field(default_factory=set)             # classes que não dá mais para obter
    historico: list[tuple[int, str]] = field(default_factory=list)  # (dia, classe obtida)

    def registrar(self, evento: str, n: float = 1.0) -> None:
        if n < 0:
            raise ValueError("contadores só crescem")
        self.contadores[evento] = self.contadores.get(evento, 0.0) + n

    def contagem(self, evento: str) -> float:
        return self.contadores.get(evento, 0.0)


def _vale(cond: dict[str, Any], p: Personagem) -> bool:
    v = p.contagem(cond["contador"])
    if "min" in cond and v < cond["min"]:
        return False
    if "max" in cond and v > cond["max"]:
        return False
    return True


class RegistroDeClasses:
    """Catálogo secreto de classes + a regra de evolução. Só designers veem as condições."""

    def __init__(self, definicoes: Iterable[ClasseDef], designers: Iterable[str] = ("designer",)) -> None:
        self._defs: dict[str, ClasseDef] = {}
        for d in definicoes:
            self._validar(d)
            self._defs[d.id] = d
        for d in self._defs.values():
            if d.evolui_de is not None and d.evolui_de not in self._defs:
                raise ValueError(f"{d.id}: evolui_de aponta para classe inexistente")
        self._designers = frozenset(designers)

    @staticmethod
    def _validar(d: ClasseDef) -> None:
        indice(d.raridade)
        if d.slot not in SLOTS:
            raise ValueError(f"{d.id}: slot inválido")
        if d.raridade == "normal" and (d.condicoes or d.evolui_de):
            raise ValueError(f"{d.id}: classe normal é de partida: sem condições nem evolução")
        if d.raridade != "normal" and not d.condicoes:
            raise ValueError(f"{d.id}: classe acima de normal precisa de condições")

    # --- o que o jogador pode ver ----------------------------------------
    def descricao_publica(self, classe_id: str) -> dict[str, str]:
        """Nome e raridade. NUNCA as condições, nem quantas existem."""
        d = self._def(classe_id)
        return {"id": d.id, "nome": d.nome, "raridade": d.raridade, "slot": d.slot}

    def classes_iniciais(self, slot: str) -> list[str]:
        return [d.id for d in self._defs.values() if d.slot == slot and d.raridade == "normal"]

    # --- o que só designers veem -----------------------------------------
    def definicao_completa(self, classe_id: str, ator: str) -> ClasseDef:
        if ator not in self._designers:
            raise PermissionError("as condições das classes são secretas")
        return self._def(classe_id)

    def _def(self, classe_id: str) -> ClasseDef:
        try:
            return self._defs[classe_id]
        except KeyError:
            raise ClasseDesconhecida(classe_id) from None

    # --- personagens -----------------------------------------------------
    def criar_personagem(self, jogador: str, classe_inicial: str, sorte: float = 10.0,
                         profissao_inicial: Optional[str] = None) -> Personagem:
        p = Personagem(jogador, sorte=sorte)
        for cid in (classe_inicial, profissao_inicial):
            if cid is None:
                continue
            d = self._def(cid)
            if d.raridade != "normal":
                raise ValueError("só classes normais na criação do personagem")
            p.classes[d.slot] = cid
            p.historico.append((0, cid))
        return p

    def raridade_da_classe(self, p: Personagem, slot: str) -> Optional[str]:
        cid = p.classes.get(slot)
        return self._def(cid).raridade if cid else None

    def teto_de_forja(self, p: Personagem) -> str:
        """Raridade máxima que o personagem pode criar com a sua classe de profissão."""
        return self.raridade_da_classe(p, "profissao") or "normal"

    def avaliar(self, p: Personagem, dia: int) -> list[ClasseDef]:
        """Aplica perdas e evoluções. Devolve as classes NOVAS obtidas agora.

        Não há aviso prévio: quem chama só vê a classe quando ela já veio.
        Uma evolução substitui a classe do slot. Se mais de uma variante
        estiver disponível, vence a de maior raridade (e, em empate, a que
        o designer listou primeiro): a escolha do jogador é tema futuro.
        """
        for d in self._defs.values():
            if d.id not in p.perdidas and any(not _vale(l, p) for l in d.limitacoes):
                p.perdidas.add(d.id)
        novas: list[ClasseDef] = []
        mudou = True
        while mudou:
            mudou = False
            candidatas = [
                d for d in self._defs.values()
                if d.raridade != "normal"
                and d.id not in p.perdidas
                and d.id not in p.classes.values()
                and p.classes.get(d.slot) == d.evolui_de
                and indice(d.raridade) > indice(self.raridade_da_classe(p, d.slot) or "normal")
                and all(_vale(c, p) for c in d.condicoes)
            ]
            if candidatas:
                d = max(candidatas, key=lambda x: indice(x.raridade))
                p.classes[d.slot] = d.id
                p.historico.append((dia, d.id))
                novas.append(d)
                mudou = True
        return novas


# ----------------------------------------------------------------------
# Conteúdo inicial (placeholder dos designers): linhas de ferreiro e de guerreiro.
# Os números são marcas de calibração; o que importa é a ESTRUTURA do segredo.
# ----------------------------------------------------------------------
def _linha(linha: str, slot: str, nomes: tuple[str, ...], condicoes: list[tuple[dict, ...]],
           limitacoes: list[tuple[dict, ...]]) -> list[ClasseDef]:
    defs: list[ClasseDef] = []
    anterior: Optional[str] = None
    for i, nome in enumerate(nomes):
        cid = f"{linha}_{RARIDADES[i]}"
        defs.append(ClasseDef(cid, nome, slot, RARIDADES[i], linha, anterior,
                              condicoes[i] if i else (), limitacoes[i] if i else ()))
        anterior = cid
    return defs


CLASSES_INICIAIS: list[ClasseDef] = [
    *_linha(
        "ferreiro", "profissao",
        ("Aprendiz de Ferreiro", "Ferreiro", "Mestre Ferreiro", "Ferreiro Épico", "Ferreiro Lendário"),
        condicoes=[
            (),
            ({"contador": "forjou_q_boa", "min": 12},),
            ({"contador": "forjou_q_rara", "min": 20}, {"contador": "entregas_guilda", "min": 25}),
            ({"contador": "forjou_q_mestre", "min": 25}, {"contador": "forjou_r_rara", "min": 3}),
            ({"contador": "forjou_r_epica", "min": 15}, {"contador": "forjou_q_mestre", "min": 80}),
        ],
        limitacoes=[
            (),
            (),
            ({"contador": "pecas_trincadas", "max": 15},),
            ({"contador": "pecas_trincadas", "max": 10},),
            ({"contador": "pecas_trincadas", "max": 6},),  # o lendário não admite descuido
        ],
    ),
    *_linha(
        "guerreiro", "combate",
        ("Recruta", "Guerreiro", "Guerreiro Veterano", "Campeão", "Herói Lendário"),
        condicoes=[
            (),
            ({"contador": "monstros_abatidos", "min": 30},),
            ({"contador": "monstros_abatidos", "min": 150}, {"contador": "dungeons_completas", "min": 3}),
            ({"contador": "chefes_abatidos", "min": 5},),
            ({"contador": "chefes_abatidos", "min": 25}, {"contador": "dungeons_completas", "min": 20}),
        ],
        limitacoes=[(), (), (), ({"contador": "mortes", "max": 40},), ({"contador": "mortes", "max": 10},)],
    ),
]
