"""Missões secretas: o convite chega sozinho, a condição nunca é mostrada.

Inspiração (episódio 1 de Overgeared): uma missão de alto risco leva a um tomo lendário
e a uma classe que muda o jogo; os designers não esperavam que alguém chegasse ali tão
cedo. Aqui:

  - o GATILHO é um conjunto de contadores como o das classes, avaliado em silêncio;
    o jogador só vê o convite de um NPC (nunca "você cumpriu X");
  - quanto mais rara a classe, mais duras as etapas (sempre SOLO: nenhuma etapa exige
    grupo, e o perigo é limitado pela Constituição);
  - há uma DECISÃO: entregar o bem ao solicitante ou ficar com ele (roubar). Ambas as
    vias dão a classe; roubar abre uma desavença (ver desavencas.py), entregar dá moedas
    e reputação. Também se pode desistir: a missão dorme e o mundo oferece um desvio;
  - derrota numa etapa não é morte (não conta nas limitações de classe) e a etapa se refaz;
  - concluir antes do previsto dispara um ALERTA aos designers (como a reunião de
    emergência da SATISFY quando o tomo apareceu dois anos antes do planejado).
O Cardinal não vê definições, gatilhos nem jogadores daqui.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Optional

from .classes import Personagem, RegistroDeClasses, _vale
from .constituicao import CONSTITUICAO, Constituicao
from .raridade import indice

PERIGO_FINAL_POR_RARIDADE = {"incomum": 0.3, "rara": 0.45, "epica": 0.65, "lendaria": 0.85}


@dataclass(frozen=True)
class EtapaSecreta:
    tipo: str                   # combate | oficio | decisao
    texto: str
    perigo: float = 0.0
    receita: Optional[str] = None
    qualidade_minima: float = 0.0
    patamar: float = 1.0        # escala o poder do inimigo: a missão acompanha o patamar da classe


@dataclass(frozen=True)
class MissaoDef:
    id: str
    titulo: str
    raridade: str
    classe_alvo: str
    slot: str
    solicitante: str
    faccao: str
    gatilho: tuple[dict[str, Any], ...]
    etapas: tuple[EtapaSecreta, ...]
    texto_do_convite: str
    recompensa_honesta: int = 0
    gravidade_do_roubo: float = 0.5
    previsto_para_dia: Optional[int] = None   # quando os designers esperavam a 1ª conclusão
    patamar: float = 1.0                      # poder dos inimigos (rara 1.0, épica 1.2, lendária 1.3)


@dataclass
class Instancia:
    id: int
    missao_id: str
    jogador: str
    estado: str = "convite"   # convite | ativa | decidindo | concluida | dormente | desviada
    etapa: int = 0
    tentativas: int = 0
    convite_em: int = 0
    expira_em: int = 0
    dormente_desde: Optional[int] = None
    solicitante: str = ""
    ajuste_perigo: float = 0.0
    desvio_de: Optional[int] = None
    via: Optional[str] = None


@dataclass
class Desfecho:
    via: str
    classe: str
    moedas: int
    desavenca_gravidade: float
    antecipacao: Optional[int]


class RegistroDeMissoes:
    def __init__(self, defs: Iterable[MissaoDef], classes: RegistroDeClasses,
                 designers: Iterable[str] = ("designer",), c: Constituicao = CONSTITUICAO) -> None:
        self._defs = {d.id: d for d in defs}
        self.classes = classes
        self._designers = frozenset(designers)
        self.c = c
        for d in self._defs.values():
            self._validar(d)
        self.instancias: list[Instancia] = []
        self._prox = 1
        self.alertas: list[dict[str, Any]] = []     # só para os designers
        self.concluidas_por_via: dict[str, int] = {"entregar": 0, "roubar": 0}

    def _validar(self, d: MissaoDef) -> None:
        indice(d.raridade)
        if d.raridade == "normal":
            raise ValueError(f"{d.id}: missão secreta é para classes acima de normal")
        alvo = self.classes._def(d.classe_alvo)
        if alvo.via_missao != d.id or alvo.raridade != d.raridade or alvo.slot != d.slot:
            raise ValueError(f"{d.id}: a classe-alvo não aponta de volta para a missão")
        if not d.gatilho:
            raise ValueError(f"{d.id}: sem gatilho")
        if sum(e.tipo == "decisao" for e in d.etapas) != 1 or d.etapas[-1].tipo != "decisao":
            raise ValueError(f"{d.id}: precisa de exatamente uma decisão, no fim")
        for e in d.etapas:
            if e.tipo not in ("combate", "oficio", "decisao"):
                raise ValueError(f"{d.id}: etapa '{e.tipo}' não é solo")  # nada de grupo
            if e.perigo > self.c.missao_perigo_max:
                raise ValueError(f"{d.id}: perigo acima do máximo da Constituição")
        finais = [e.perigo for e in d.etapas if e.tipo == "combate"]
        if finais and max(finais) < PERIGO_FINAL_POR_RARIDADE[d.raridade] - 0.1:
            raise ValueError(f"{d.id}: mais fácil do que a raridade pede")

    # --- só designers veem o gatilho --------------------------------------
    def definicao_completa(self, missao_id: str, ator: str) -> MissaoDef:
        if ator not in self._designers:
            raise PermissionError("os gatilhos das missões secretas são secretos")
        return self._defs[missao_id]

    def definicao_publica(self, inst: Instancia) -> dict[str, Any]:
        """O que o jogador lê: quem pede, o que diz, quanto falta. Nunca o gatilho."""
        d = self._defs[inst.missao_id]
        return {"solicitante": inst.solicitante, "texto": d.texto_do_convite, "titulo": d.titulo,
                "etapas": len(d.etapas), "etapa_atual": inst.etapa, "estado": inst.estado}

    def def_(self, inst: Instancia) -> MissaoDef:
        return self._defs[inst.missao_id]

    # --- convite ----------------------------------------------------------
    def convites(self, p: Personagem, dia: int, recusa: Callable[[str, str], bool] = lambda j, parte: False) -> list[Instancia]:
        """Verifica em silêncio os gatilhos; devolve convites novos. Uma missão convida uma vez
        (os desvios são criados à parte) e nunca para classe que o jogador já superou."""
        novos = []
        for d in self._defs.values():
            if any(i.missao_id == d.id and i.jogador == p.id for i in self.instancias):
                continue
            if d.classe_alvo in p.perdidas or d.classe_alvo in p.classes.values():
                continue
            if d.slot in ("combate", "profissao") and "legado" in p.classes:
                continue          # quem escolheu o híbrido não volta a evoluir os ramos-pai
            atual = self.classes.raridade_da_classe(p, d.slot) or "normal"
            if indice(atual) >= indice(d.raridade):
                continue
            if not all(_vale(g, p) for g in d.gatilho):
                continue
            if recusa(p.id, d.solicitante):
                continue
            inst = Instancia(self._prox, d.id, p.id, convite_em=dia, solicitante=d.solicitante)
            self._prox += 1
            self.instancias.append(inst)
            novos.append(inst)
        return novos

    def encerrar_dos_ramos_congelados(self, jogador: str) -> int:
        """Ao escolher o híbrido, missões dos ramos-pai ainda abertas se encerram, sem punição."""
        n = 0
        for i in self.do_jogador(jogador):
            if i.estado in ("convite", "ativa", "decidindo", "dormente") and self._defs[i.missao_id].slot in ("combate", "profissao"):
                i.estado, n = "encerrada", n + 1
        return n

    def do_jogador(self, jogador: str) -> list[Instancia]:
        return [i for i in self.instancias if i.jogador == jogador]

    def aceitar(self, inst: Instancia, dia: int) -> None:
        inst.estado, inst.expira_em = "ativa", dia + self.c.missao_prazo_dias

    # --- execução ---------------------------------------------------------
    def etapa_atual(self, inst: Instancia) -> EtapaSecreta:
        d = self._defs[inst.missao_id]
        e = d.etapas[inst.etapa]
        if e.tipo == "combate":
            e = EtapaSecreta(e.tipo, e.texto, min(self.c.missao_perigo_max, e.perigo + inst.ajuste_perigo),
                             patamar=d.patamar)
        return e

    def passo(self, inst: Instancia, executor: Callable[[EtapaSecreta, Instancia], bool], dia: int) -> str:
        """Tenta a etapa atual. Devolve: 'avancou' | 'refazer' | 'decidir' | 'dormente'."""
        if inst.estado != "ativa":
            return inst.estado
        if dia > inst.expira_em:
            inst.estado, inst.dormente_desde = "dormente", dia   # sem punição: só adormece
            return "dormente"
        e = self.etapa_atual(inst)
        if e.tipo == "decisao":
            inst.estado = "decidindo"
            return "decidir"
        if executor(e, inst):
            inst.etapa += 1
            if self._defs[inst.missao_id].etapas[inst.etapa].tipo == "decisao":
                inst.estado = "decidindo"
                return "decidir"
            return "avancou"
        inst.tentativas += 1       # derrota não é morte: a etapa se refaz
        return "refazer"

    def decidir(self, inst: Instancia, escolha: str, p: Personagem, dia: int) -> Optional[Desfecho]:
        """entregar | roubar | desistir. Entregar e roubar concedem a classe."""
        if inst.estado != "decidindo":
            raise ValueError("a missão não está na decisão")
        d = self._defs[inst.missao_id]
        if escolha == "desistir":
            inst.estado, inst.dormente_desde = "dormente", dia
            return None
        if escolha not in ("entregar", "roubar"):
            raise ValueError("escolha inválida")
        self.classes.conceder_por_missao(p, d.classe_alvo, dia)
        inst.estado, inst.via = "concluida", escolha
        self.concluidas_por_via[escolha] += 1
        p.registrar(f"missao_{d.id}_concluida")
        p.registrar("missoes_secretas_concluidas")
        p.registrar("missoes_concluidas_honestamente" if escolha == "entregar" else "obras_tomadas_do_solicitante")
        antecipacao = None
        if d.previsto_para_dia is not None and dia < d.previsto_para_dia:
            antecipacao = d.previsto_para_dia - dia
            self.alertas.append({"dia": dia, "missao": d.id, "raridade": d.raridade,
                                 "antecipacao_dias": antecipacao})
        return Desfecho(escolha, d.classe_alvo,
                        d.recompensa_honesta if escolha == "entregar" else 0,
                        d.gravidade_do_roubo if escolha == "roubar" else 0.0, antecipacao)

    # --- desvio: o mundo não deixa o jogador sem caminho -------------------
    def dormentes_ha(self, dia: int) -> list[Instancia]:
        return [i for i in self.instancias if i.estado == "dormente" and i.dormente_desde is not None
                and dia - i.dormente_desde >= self.c.missao_dormente_dias]

    def criar_desvio(self, inst: Instancia, desvio: dict[str, Any], dia: int) -> Instancia:
        """Nova instância da MESMA missão com outro solicitante, um pouco mais difícil e
        com prazo maior. A original fica 'desviada'. O estado de roubo/desavença não bloqueia."""
        novo = Instancia(self._prox, inst.missao_id, inst.jogador, "ativa", convite_em=dia,
                         expira_em=dia + self.c.missao_prazo_dias + desvio["prazo_extra"],
                         solicitante=desvio["solicitante"],
                         ajuste_perigo=inst.ajuste_perigo + desvio["ajuste_perigo"], desvio_de=inst.id)
        self._prox += 1
        inst.estado = "desviada"
        self.instancias.append(novo)
        return novo

    def estatisticas(self) -> dict[str, Any]:
        """Visão agregada (Admin e Cardinal): sem identidade, sem classe."""
        from collections import Counter
        est = Counter(i.estado for i in self.instancias)
        return {"instancias": len(self.instancias), "por_estado": dict(est), "vias": dict(self.concluidas_por_via)}


# --- conteúdo dos designers ------------------------------------------------------------
MISSOES_INICIAIS: list[MissaoDef] = [
    MissaoDef(
        "o_martelo_esquecido", "O Martelo Esquecido", "rara", "forjador_de_reliquias", "profissao",
        "mestre_orsk", "ordem_do_martelo",
        gatilho=({"contador": "forjou_q_boa", "min": 25}, {"contador": "entregas_guilda", "min": 8},
                 {"contador": "pecas_trincadas", "max": 20}),
        etapas=(EtapaSecreta("combate", "Atravessar a mina abandonada", perigo=0.35),
                EtapaSecreta("combate", "Enfrentar o guardião do salão do martelo", perigo=0.5),
                EtapaSecreta("oficio", "Reacender a forja velha com uma peça digna", receita="espada_curta", qualidade_minima=60),
                EtapaSecreta("decisao", "O martelo do velho mestre está em suas mãos")),
        texto_do_convite="O velho Orsk te chama de canto: perdeu o martelo do mestre numa mina e já não tem forças para ir buscá-lo.",
        recompensa_honesta=180, gravidade_do_roubo=0.4, previsto_para_dia=120),
    MissaoDef(
        "o_rastro_do_lobo_cinzento", "O Rastro do Lobo Cinzento", "epica", "cacador_de_lendas", "combate",
        "capitao_brenn", "ordem_do_martelo",
        gatilho=({"contador": "monstros_abatidos", "min": 120}, {"contador": "chefes_abatidos", "min": 3},
                 {"contador": "mortes", "max": 60}),
        etapas=(EtapaSecreta("combate", "Seguir o rastro pelo vale", perigo=0.5),
                EtapaSecreta("combate", "Sobreviver à emboscada da matilha", perigo=0.65),
                EtapaSecreta("combate", "Caçar o Lobo Cinzento", perigo=0.75),
                EtapaSecreta("decisao", "O troféu do Lobo está em suas mãos")),
        texto_do_convite="O Capitão Brenn lhe entrega um mapa sem dizer de onde veio: o Lobo Cinzento ressurgiu.",
        recompensa_honesta=420, gravidade_do_roubo=0.65, previsto_para_dia=240, patamar=1.2),
    MissaoDef(
        "o_tomo_do_barao", "O Tomo do Barão", "lendaria", "sucessor_do_tomo", "profissao",
        "barao_aldrik", "ordem_do_martelo",
        gatilho=({"contador": "forjou_q_mestre", "min": 40}, {"contador": "forjou_r_rara", "min": 3},
                 {"contador": "pecas_trincadas", "max": 8}),
        etapas=(EtapaSecreta("combate", "Cruzar a masmorra proibida dos antigos ferreiros", perigo=0.7),
                EtapaSecreta("combate", "Vencer o guardião da câmara do tomo", perigo=0.85),
                EtapaSecreta("oficio", "Forjar a chave de aço que abre a câmara", receita="espada_curta", qualidade_minima=75),
                EtapaSecreta("decisao", "O Tomo Primordial está em suas mãos")),
        texto_do_convite="O Barão Aldrik, que nunca fala com forasteiros, pede uma audiência: quer o livro lendário das lendas.",
        recompensa_honesta=900, gravidade_do_roubo=0.9, previsto_para_dia=720, patamar=1.3),
]
