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

SLOTS = ("combate", "profissao", "legado")  # legado = linhagem híbrida, cruza as duas árvores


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
    # Linhagens cruzam as árvores: (slot, linha, raridade mínima) que o personagem já precisa ter.
    requer: tuple[tuple[str, str, str], ...] = ()
    # Teto de portadores simultâneos (None = sem teto). Fica configurável: o número final
    # sai de uma projeção de longo prazo (ex.: 10 anos), não de um palpite.
    limite_portadores: Optional[int] = None
    habilidades: tuple[str, ...] = ()
    # Classe que só se obtém ao CONCLUIR uma missão secreta: pode saltar degraus (como o
    # tomo do primeiro episódio de Overgeared) e substitui a classe do slot.
    via_missao: Optional[str] = None


class ClasseDesconhecida(KeyError):
    pass


class ErroDeHibrido(Exception):
    """Entrada num híbrido recusada."""


@dataclass
class Personagem:
    id: str
    sorte: float = 10.0                       # estatística privada; afeta SÓ a qualidade dos drops
    classes: dict[str, str] = field(default_factory=dict)       # slot -> classe_id
    contadores: dict[str, float] = field(default_factory=dict)
    perdidas: set[str] = field(default_factory=set)             # classes que não dá mais para obter
    historico: list[tuple[int, str]] = field(default_factory=list)  # (dia, classe obtida)
    calor: float = 0.0   # recurso que a forja dá ao ferreiro e as habilidades de ofício gastam
    niveis: dict[str, int] = field(default_factory=dict)    # slot -> nível dentro da classe
    xp: dict[str, float] = field(default_factory=dict)
    arma: Any = None     # equipamento em uso (cardinal.combate.Arma); None = arma comum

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
        self.portadores: dict[str, int] = {}  # classe -> quantos personagens a têm agora

    @staticmethod
    def _validar(d: ClasseDef) -> None:
        indice(d.raridade)
        if d.slot not in SLOTS:
            raise ValueError(f"{d.id}: slot inválido")
        if d.raridade == "normal" and (d.condicoes or d.evolui_de):
            raise ValueError(f"{d.id}: classe normal é de partida: sem condições nem evolução")
        if d.via_missao and (d.condicoes or d.evolui_de or d.requer):
            raise ValueError(f"{d.id}: classe de missão não tem condições de contador nem degrau anterior")
        if d.raridade != "normal" and not d.condicoes and not d.via_missao:
            raise ValueError(f"{d.id}: classe acima de normal precisa de condições")
        if d.slot == "legado" and not d.requer:
            raise ValueError(f"{d.id}: toda porta de linhagem precisa exigir classes das outras árvores")
        if d.slot != "legado" and d.requer:
            raise ValueError(f"{d.id}: só linhagens cruzam árvores")
        if d.limite_portadores is not None and d.limite_portadores < 1:
            raise ValueError(f"{d.id}: limite de portadores inválido")
        for _, _, r in d.requer:
            indice(r)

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
            p.niveis[d.slot], p.xp[d.slot] = 1, 0.0
            p.historico.append((0, cid))
            self.portadores[cid] = self.portadores.get(cid, 0) + 1
        return p

    def _requisitos_ok(self, d: ClasseDef, p: Personagem) -> bool:
        for slot, linha, rmin in d.requer:
            cid = p.classes.get(slot)
            if cid is None:
                return False
            atual = self._def(cid)
            if atual.linha != linha or indice(atual.raridade) < indice(rmin):
                return False
        return True

    def habilidades_de(self, p: Personagem) -> list[str]:
        """Habilidades de todas as classes do personagem e dos degraus que ele já subiu."""
        ids: list[str] = []
        for cid in p.classes.values():
            while cid is not None:
                d = self._def(cid)
                ids.extend(h for h in d.habilidades if h not in ids)
                cid = d.evolui_de
        return ids

    def raridade_da_classe(self, p: Personagem, slot: str) -> Optional[str]:
        cid = p.classes.get(slot)
        return self._def(cid).raridade if cid else None

    def teto_de_forja(self, p: Personagem) -> str:
        """Raridade máxima que o personagem pode criar com a sua classe de profissão."""
        base = self.raridade_da_classe(p, "profissao") or "normal"
        hib = self.raridade_da_classe(p, "legado")
        return hib if hib and indice(hib) > indice(base) else base

    @staticmethod
    def _evolucao_de_hibrido(d: ClasseDef, p: Personagem) -> bool:
        """O personagem já é híbrido e esta é a próxima classe da MESMA linhagem."""
        return d.slot == "legado" and d.evolui_de is not None and p.classes.get("legado") == d.evolui_de

    def _disponivel(self, d: ClasseDef, p: Personagem) -> bool:
        """A classe pode ser obtida agora por este personagem (condições, limitações, requisitos)?
        Híbrido: evolui de dentro; quem ainda não é híbrido só chega por uma PORTA (os pais)."""
        if d.slot == "legado":
            if self._evolucao_de_hibrido(d, p):
                caminho = True
            else:
                caminho = "legado" not in p.classes and self._requisitos_ok(d, p)
        else:
            caminho = (p.classes.get(d.slot) == d.evolui_de and self._requisitos_ok(d, p)
                       and not (d.slot in ("combate", "profissao") and "legado" in p.classes))  # pais congelados
        return (caminho
                and d.raridade != "normal"
                and d.via_missao is None
                and d.id not in p.perdidas
                and d.id not in p.classes.values()
                and indice(d.raridade) > indice(self.raridade_da_classe(p, d.slot) or "normal")
                and all(_vale(c, p) for c in d.condicoes)
                and (d.limite_portadores is None or self.portadores.get(d.id, 0) < d.limite_portadores))

    # --- o híbrido é uma escolha: nunca vem sozinho -------------------------------
    def ofertas_de_hibrido(self, p: Personagem) -> list[ClasseDef]:
        """Híbridos que o personagem já merece. A oferta só aparece quando as condições
        secretas valem; ela fica aberta (sem prazo) até o jogador decidir."""
        for d in self._defs.values():
            if d.id not in p.perdidas and any(not _vale(l, p) for l in d.limitacoes):
                p.perdidas.add(d.id)
        portas = [d for d in self._defs.values() if d.slot == "legado" and self._disponivel(d, p)]
        melhor: dict[str, ClasseDef] = {}   # por linhagem, só a porta mais alta que ele merece
        for d in portas:
            if d.linha not in melhor or indice(d.raridade) > indice(melhor[d.linha].raridade):
                melhor[d.linha] = d
        return list(melhor.values())

    def aceitar_hibrido(self, p: Personagem, classe_id: str, dia: int, confirmou_sem_volta: bool = False) -> ClasseDef:
        """Entra no híbrido. Exige a confirmação explícita de que NÃO HÁ VOLTA: os ramos de
        combate e de ofício congelam. Não existe desfazer (desfazer espalharia como chegar lá)."""
        if not confirmou_sem_volta:
            raise ErroDeHibrido("é preciso confirmar que entende que não há volta")
        d = self._def(classe_id)
        if d not in self.ofertas_de_hibrido(p):
            raise ErroDeHibrido("essa classe não está disponível para este personagem")
        p.classes[d.slot] = d.id
        p.niveis[d.slot], p.xp[d.slot] = 1, 0.0
        self.portadores[d.id] = self.portadores.get(d.id, 0) + 1
        p.historico.append((dia, d.id))
        return d

    def conceder_por_missao(self, p: Personagem, classe_id: str, dia: int) -> ClasseDef:
        """A classe de uma missão secreta concluída. Troca a classe do slot (mesmo saltando
        degraus) e não depende dos contadores: o caminho foi a própria missão."""
        d = self._def(classe_id)
        if d.via_missao is None:
            raise ValueError(f"{classe_id} não é classe de missão")
        if classe_id in p.perdidas:
            raise ValueError("classe perdida para este personagem")
        if d.slot in ("combate", "profissao") and "legado" in p.classes:
            raise ValueError("os ramos de quem escolheu um híbrido estão congelados")
        antiga = p.classes.get(d.slot)
        if antiga == classe_id:
            return d
        if antiga is not None:
            self.portadores[antiga] = self.portadores.get(antiga, 1) - 1
        p.classes[d.slot] = classe_id
        p.niveis[d.slot], p.xp[d.slot] = 1, 0.0
        self.portadores[classe_id] = self.portadores.get(classe_id, 0) + 1
        p.historico.append((dia, classe_id))
        return d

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
            candidatas = [d for d in self._defs.values() if self._disponivel(d, p)
                          and (d.slot != "legado" or self._evolucao_de_hibrido(d, p))]   # porta = oferta, nunca automática
            if candidatas:
                d = max(candidatas, key=lambda x: indice(x.raridade))
                antiga = p.classes.get(d.slot)
                if antiga is not None:
                    self.portadores[antiga] = self.portadores.get(antiga, 1) - 1
                p.classes[d.slot] = d.id
                p.niveis[d.slot], p.xp[d.slot] = 1, 0.0   # a nova classe recomeça no nível 1 (e em atributos maiores)
                self.portadores[d.id] = self.portadores.get(d.id, 0) + 1
                p.historico.append((dia, d.id))
                novas.append(d)
                mudou = True
        return novas


# ----------------------------------------------------------------------
# Conteúdo inicial (placeholder dos designers): linhas de ferreiro e de guerreiro.
# Os números são marcas de calibração; o que importa é a ESTRUTURA do segredo.
# ----------------------------------------------------------------------
def _linha(linha: str, slot: str, nomes: tuple[str, ...], condicoes: list[tuple[dict, ...]],
           limitacoes: list[tuple[dict, ...]], habilidades: tuple[tuple[str, ...], ...] = (),
           requer: tuple[tuple[tuple[str, str, str], ...], ...] = ()) -> list[ClasseDef]:
    """Monta uma linha. As linhas de profissão e combate começam em normal; as de linhagem
    (slot 'legado') começam em rara e terminam em lendária."""
    defs: list[ClasseDef] = []
    anterior: Optional[str] = None
    deslocamento = len(RARIDADES) - len(nomes) if slot == "legado" else 0
    for i, nome in enumerate(nomes):
        raridade = RARIDADES[i + deslocamento]
        cid = f"{linha}_{raridade}"
        inicial = raridade == "normal"
        defs.append(ClasseDef(
            cid, nome, slot, raridade, linha, anterior,
            () if inicial else condicoes[i], () if inicial else limitacoes[i],
            requer[i] if requer else (), None, habilidades[i] if habilidades else ()))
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
            (), (),
            ({"contador": "pecas_trincadas", "max": 15},),
            ({"contador": "pecas_trincadas", "max": 10},),
            ({"contador": "pecas_trincadas", "max": 6},),  # o lendário não admite descuido
        ],
        habilidades=((), ("olho_de_ferreiro",), ("brasa_na_lamina",), ("martelo_de_batalha",), ("forja_de_campo",)),
    ),
    *_linha(
        "guerreiro", "combate",
        ("Recruta", "Guerreiro", "Guerreiro Veterano", "Campeão", "Herói Lendário"),
        condicoes=[
            (),
            ({"contador": "monstros_abatidos", "min": 30},),
            ({"contador": "monstros_abatidos", "min": 150}, {"contador": "dungeons_completas", "min": 3}),
            ({"contador": "chefes_abatidos", "min": 18}, {"contador": "dungeons_completas", "min": 15}),
            ({"contador": "chefes_abatidos", "min": 35}, {"contador": "dungeons_completas", "min": 30}),
        ],
        limitacoes=[(), (), (), ({"contador": "mortes", "max": 40},), ({"contador": "mortes", "max": 20},)],
        habilidades=((), ("golpe_firme",), ("investida",), ("lamina_ressoante",), ("juramento_de_aco",)),
    ),
    # Linhagens: aparecem só para quem cruzou as duas árvores, e não são anunciadas.
    *_linha(
        "forjador_de_guerra", "legado",
        ("Forjador de Guerra", "Martelo Ardente", "Herdeiro da Forja Primordial"),
        condicoes=[
            ({"contador": "abates_com_arma_propria", "min": 40}, {"contador": "habilidades_de_oficio_usadas", "min": 20}),
            ({"contador": "abates_com_arma_propria", "min": 150}, {"contador": "chefes_abatidos", "min": 8}),
            ({"contador": "abates_com_arma_propria", "min": 500}, {"contador": "chefes_abatidos", "min": 30},
             {"contador": "forjou_r_epica", "min": 10}),
        ],
        limitacoes=[
            ({"contador": "mortes", "max": 60},),
            ({"contador": "mortes", "max": 40}, {"contador": "pecas_trincadas", "max": 12}),
            ({"contador": "mortes", "max": 15}, {"contador": "pecas_trincadas", "max": 6}),
        ],
        habilidades=(("tempera_em_batalha",), ("golpe_de_forja",), ("heranca_da_forja_primordial",)),
        requer=((("profissao", "ferreiro", "rara"), ("combate", "guerreiro", "incomum")),
                (("profissao", "ferreiro", "epica"), ("combate", "guerreiro", "rara")),
                (("profissao", "ferreiro", "lendaria"), ("combate", "guerreiro", "epica"))),
    ),
    *_linha(
        "guardiao_do_aco", "legado",
        ("Guardião do Aço", "Sentinela de Ferro", "Custódio da Lâmina Eterna"),
        condicoes=[
            ({"contador": "abates_com_arma_rara", "min": 60},),
            ({"contador": "abates_com_arma_rara", "min": 200}, {"contador": "chefes_abatidos", "min": 10}),
            ({"contador": "abates_com_arma_epica", "min": 150}, {"contador": "chefes_abatidos", "min": 35}),
        ],
        limitacoes=[({"contador": "mortes", "max": 50},), ({"contador": "mortes", "max": 30},),
                    ({"contador": "mortes", "max": 12},)],
        habilidades=(("olhar_do_armeiro",), ("couraca_de_ferro",), ("lamina_eterna",)),
        requer=((("combate", "guerreiro", "rara"), ("profissao", "ferreiro", "incomum")),
                (("combate", "guerreiro", "epica"), ("profissao", "ferreiro", "incomum")),
                (("combate", "guerreiro", "lendaria"), ("profissao", "ferreiro", "rara"))),
    ),
]


# Classes que só chegam por missão secreta (conteúdo dos designers). Os nomes e a ligação com
# a missão ficam aqui, longe do Cardinal e dos jogadores.
CLASSES_DE_MISSAO: list[ClasseDef] = [
    ClasseDef("forjador_de_reliquias", "Forjador de Relíquias", "profissao", "rara", "ferreiro",
              habilidades=("olho_de_ferreiro", "brasa_na_lamina"), via_missao="o_martelo_esquecido",
              limitacoes=({"contador": "pecas_trincadas", "max": 40},)),
    ClasseDef("cacador_de_lendas", "Caçador de Lendas", "combate", "epica", "guerreiro",
              habilidades=("golpe_firme", "investida", "lamina_ressoante"), via_missao="o_rastro_do_lobo_cinzento"),
    ClasseDef("sucessor_do_tomo", "Sucessor do Tomo Primordial", "profissao", "lendaria", "ferreiro",
              habilidades=("olho_de_ferreiro", "brasa_na_lamina", "martelo_de_batalha", "forja_de_campo"),
              via_missao="o_tomo_do_barao"),
]
