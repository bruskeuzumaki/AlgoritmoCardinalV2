"""Serviço do mundo: o simulador atrás de uma API, pronto para um cliente com gráficos.

- `Servico` é a lógica (testável sem rede): mundo vivo, jogadores de visita, lutas ao vivo.
- `criar_servidor` põe isto atrás de HTTP (só biblioteca padrão): JSON + eventos (SSE) + o cliente web.

Princípios (os mesmos do resto do projeto):
  - o servidor decide TUDO: o cliente manda o que a mão fez (ver `protocolo.py`) e recebe um retrato
    reproduzido do zero, a cada vez;
  - nada privado sai daqui: o mundo público mostra zonas, monstros, marés, estouros e rumores, nunca
    atributos, sorte ou histórico de ninguém;
  - o Cardinal continua isolado: o serviço lê o mundo, não o altera por fora das regras (um abate de
    um visitante tira UM monstro do território, como qualquer caçador).
"""

from __future__ import annotations

import collections
import copy
import datetime
import functools
import json
import math
import mimetypes
import random
import re
import secrets
import sys
import threading
import traceback
import zlib
import time
from dataclasses import dataclass, field, replace
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Iterable, Optional
from urllib.parse import urlparse

from . import arquivo, ladrilhos
from .bestiario import BESTIARIO, PLURAL, ZONAS, Monstro, monstros_da_zona, rolar_drops
from .caminhos import CAMINHOS
from .cacada_livre import PODER_MINIMO_DA_ZONA
from .ciclo import Ciclo
from .combate import Arma, poder_base, poder_do_monstro
from .combate_gestos import (HP_DO_JOGADOR, LIMITE_DE_LUTA, NORMAL, VIDA_DO_MONSTRO, Combatente, ErroDeLuta, Ritmo,
                             agenda, reproduzir)
from .constituicao import CONSTITUICAO
from .habilidades import HABILIDADES
from .historia import (GUARDIAO_CAIU, GUARDIAO_ECO, GUARDIAO_EM_PAZ, NOTICIA_BLOCO_SUBIU, NOTICIA_FASE, NOTICIA_GUARDIAO_CAIU, NOTICIA_GUARDIAO_PAZ, PEDREIRA_ELO,
                       SERVE_PARA, BOLSA_CHEIA, BOLSA_QUASE, BOLSA_TROCOU, CASEBRE_A_VENDA, CASEBRE_ATRASADO, CASEBRE_COMPRADO, CONSERTO_DA_SUA_MAO, CONSERTO_DE_OUTRA_MAO, LAMINA_CAIU, LAMINA_GASTA,
                       INFORMANTE_CARAVANA, INFORMANTE_NOME, DANO_VEM, DUPLA_NAO, LA_DENTRO, campo_mudou,
                       CAVALEIRO_ECO, CAVALEIRO_PRIMEIRA, ESPADA_DO_CAVALEIRO, LEMBRANCA_DO_CAVALEIRO, NOTICIA_DIVIDA, PALAVRA_DADA,
                       PALAVRA_QUEBRADA, TEXTO_DA_ESPADA, TEXTO_DA_LEMBRANCA, LAMINA_PALAVRA, ARMA_COMUM, MESTRA_REFAZ, OFICINA, OFICINA_BANHO, OFICINA_COR, OFICINA_DE_NINGUEM, OFICINA_DE_OUTRO, OFICINA_DE_QUEM, OFICINA_METAL, OFICINA_NO_PONTO, OFICINA_REAQUECER, OFICINA_SEM_BANHO, OFICINA_VEREDITO, LOTE_FECHADO, MAESTRIA_NENHUMA, MAESTRIA_SEGUE, ONDE_SE_ACHA, COMPLEMENTO_FAZ, COMPLEMENTO_NOME, MASMORRA_EM_PAZ, MASMORRA_VENCIDA, NOTICIA_EM_PAZ, NOTICIA_VENCIDA, descrever, dito_do_abate, e_batida, eco_da_forja, fala_da_mestra,
                       NOTICIA_CARAVANA_FERRO, NOTICIA_CARAVANA_PERDIDA,
                       CARAVANA_E_O_RISCA, CARAVANA_OUVIU_O_RISCA, INFORMANTE_E_O_RISCA, INFORMANTE_E_O_RISCA_CAIDO, INFORMANTE_OUVIU_O_RISCA, MARCA_DO_RISCO, MESTRA_E_O_RISCA,
                       MESTRA_E_O_RISCA_CAIDO, MESTRA_TIRA_A_MARCA, NOTICIA_RISCA_CAIU, REI_DEIXOU_A_PEDRA, RISCA_ACORDOU, RISCA_FALTA, RISCA_SABE, RISCA_VENCIDO, RISCO_ANTIGO)
from . import combate_classico as classico
from .guilda import VIVOS
from .persistencia import Banco, ErroDoMundo
from .rumores import VISITAVEIS, para_a_tela
from . import acervo, andar, atributos, caravana, casebre, chamados, cinzal, conselho, conversa, divida as divida_, dupla, encomenda, estrada, guardiao, informante, jornada, leilao, mapa, masmorra, minerio, obras, observatorio, previsao, risca_chao, silencio, terreno, vestigios
from . import zona_viva as zv
from .ferraria import RECEITAS, MATERIAIS, ErroDeForja
from .ferraria import ao_vivo as forja_ao_vivo
from .ferraria.ao_vivo import ErroDeProtocoloDaForja
from . import alquimia
from . import raridade as raridade_
from .oficio import dita as qualidade_dita, qualidade_da_nota as oficio_qualidade
from . import serie
from .alquimia import ao_vivo as alq_ao_vivo
from .alquimia.ao_vivo import ErroDeProtocoloDaAlquimia
from .progressao import xp_de_abate
from .protocolo import (ErroDeProtocolo, parametros_do_ponto_fraco, ponto_fraco, regras_publicas, traduzir,
                        MAX_ENTRADAS)

TOLERANCIA_FUTURO = 0.6      # s: o cliente não age no futuro do servidor (além do atraso da rede)
TOLERANCIA_ATRASO = 0.4      # s: nem manda, depois de ver o resultado, uma ação datada do passado
ESPERA_DO_GESTO = 1.0        # s: um gesto de toques só acaba quando a pessoa para; o cliente espera a pausa antes de mandar
VALIDADE_DA_LUTA = 600.0
MAX_ACEITOS = 5
VIDA_DO_ECO = 5000.0                # a lembrança do Guardião: só daquele grupo, e se vence numa descida
SEMANA = 7 * 86400.0
PAGA_DA_CARAVANA = 36               # moedas, com a carga inteira, para quem andou junto
FERRO_DA_CARAVANA = 16.0            # o que chega à vila por dia do mundo, se alguém acompanhou
TIPOS_PUBLICOS = ("rumor", "estouro", "mare", "mutacao", "feito")
UMA_NOTICIA_A_CADA = 60.0           # segundos: mais que isso e ninguém lê nenhuma
PESO_DA_NOTICIA = {"estouro": 3, "feito": 2, "mare": 2, "mutacao": 1}      # quando várias esperam a mesma vez, fica a que pesa mais

PARA_OS_OUTROS = "Este pedido é para outros aventureiros."
# O que só interessa a quem programa. O jogo mostra "Alguma coisa deu errado" (Zona.cpp, FraseDaJanela) e reconhece estas palavras, por isso elas não mudam aqui
MOTIVO_TECNICO = re.compile(r"desconhecid|malformad|ação do futuro|ação antiga demais|entradas demais")
NOMES = {"campo_aberto": "Campo Aberto", "dungeon": "Depósito do Rei Golem", "ruinas_antigas": "Ruínas Antigas",
         "abismo_da_forja": "Abismo da Forja", "coracao_da_forja": "Coração da Forja", "fundo": "Fundo da Pedreira"}

PRESETS: dict[str, dict[str, Any]] = {                        # os caminhos de quem acorda (mundos/<mundo>/caminhos.json)
    c.id: {"nome": c.nome, "classe": c.classe, "nivel": c.nivel, "arma": c.arma, "habilidades": c.habilidades, "calor": c.calor, "texto": c.texto}
    for c in CAMINHOS.values()}


# O treino: o mesmo combate, num ritmo lento e sem consequências. Cada lição só termina quando o SERVIDOR
# viu, na reprodução da luta, o que ela pede. Os textos mudam conforme o dispositivo.
_PARADO = Ritmo(atacar=False, vida=60.0, piso_hp=True)
_LENTO = Ritmo(aviso_extra=1.5, atraso_inicial=1.2, espaco_extra=2.2, dano=0.15, vida=60.0, piso_hp=True)
_FINAL = Ritmo(aviso_extra=0.7, atraso_inicial=1.2, espaco_extra=1.0, dano=0.4, vida=0.25, piso_hp=True)
LICOES: tuple[dict[str, Any], ...] = (
    {"id": "golpe", "titulo": "Golpear o ponto fraco", "meta": 3, "ritmo": _PARADO,
     "texto": {"mouse": "Arraste o mouse (ou o dedo) de cima para baixo, rápido, cruzando o ponto brilhante.",
               "teclado": "Arraste o mouse de cima para baixo, rápido, cruzando o ponto brilhante. (Golpear é sempre no mouse ou toque.)"},
     "dica": "O ponto passeia pelo trilho: acompanhe-o e golpeie por cima dele."},
    {"id": "esquiva", "titulo": "Esquivar", "meta": 3, "ritmo": _LENTO,
     "texto": {"mouse": "Quando uma faixa acender, arraste a partir do CHÃO para o lado oposto, saindo dela.",
               "teclado": "Quando uma faixa acender, aperte A (esquerda), S (centro) ou D (direita): vá para uma faixa que NÃO está acesa."},
     "dica": "Esquive antes do anel fechar. Sair da faixa em chamas é o que conta."},
    {"id": "aparo", "titulo": "Aparar", "meta": 2, "ritmo": _LENTO,
     "texto": {"mouse": "Toque (clique) na faixa que está acendendo, bem perto do impacto. Quanto mais perto, menos dano.",
               "teclado": "Aperte Q, W ou E, na mesma faixa que está acendendo (esquerda, centro, direita), perto do impacto."},
     "dica": "Aparar é na MESMA faixa do ataque. Esquivar é fora dela."},
    {"id": "habilidade", "titulo": "Desenhar uma habilidade", "meta": 1, "ritmo": _PARADO,
     "texto": {"mouse": "Escolha a habilidade (tecla 1 ou clique nela) e desenhe o traço dourado no ar, de cima da arena.",
               "teclado": "Aperte 1 para escolher a habilidade e desenhe o traço dourado com o mouse."},
     "dica": "A forma e a direção contam; o tamanho e a posição, não."},
    {"id": "final", "titulo": "Primeira luta guiada", "meta": 1, "ritmo": _FINAL,
     "texto": {"mouse": "Junte tudo: golpeie o ponto, esquive ou apare os ataques e derrote o monstro.",
               "teclado": "Junte tudo: golpeie com o mouse, defenda com o teclado e derrote o monstro."},
     "dica": "Sem pressa: este monstro é lento e fraco."},
)
LICAO = {l["id"]: l for l in LICOES}
LUTAS_DE_APRENDIZ = 5       # as primeiras lutas reais têm aviso mais longo, que encurta a cada luta


def ritmo_do_aprendiz(lutas_feitas: int) -> Ritmo:
    """Ajuda das primeiras lutas: só mais tempo para reagir. Some por inteiro depois de LUTAS_DE_APRENDIZ."""
    f = max(0.0, (LUTAS_DE_APRENDIZ - lutas_feitas) / LUTAS_DE_APRENDIZ)
    return NORMAL if f <= 0 else Ritmo(aviso_extra=0.5 * f, atraso_inicial=1.0 * f)


def _grava_o_leilao(f):
    """Depois de mexer no leilão, personagens e mundo vão juntos para o disco: moedas e peças não podem ficar num e faltar no outro.
    Quem joga não espera o disco: a resposta sai na hora e o fio do banco grava em seguida."""
    @functools.wraps(f)
    def embrulho(self, *a, **k):
        try:
            with self.trava:
                try:
                    return f(self, *a, **k)
                finally:               # mesmo se a rota recusou: ela pode ter liquidado vencidos antes de recusar
                    self._mundo_pendente = True        # ainda com a trava: nenhum salvamento pega o personagem sem o mundo
        finally:
            self._gravar_logo()
    return embrulho


TRAVA_LENTA = 0.5                                   # segundos: se o salvamento segura o jogo mais que isto, o servidor avisa no terminal
PEDIDO_LENTO = 1.5                                  # segundos: acima disso o servidor avisa no terminal


NOTAS_DA_OFICINA = (30.0, 90.0)          # da peça que saiu mal à que saiu bem: é a faixa que a tela da forja promete
BICHOS_DA_OFICINA = ("lobo_cinzento", "javali_de_ferro", "golem_de_minerio")
VISTA_COMUM = {arma: obras.vista(obras.completar({"id": 0, "receita": r, "material": "ferro_bruto", "nota": 0, "trincou": False, "nascenca": 0, "titulo": ""}, "normal"))      # a arma igual à de todo mundo
               for arma, r in (("espada", "espada_curta"), ("cajado", "cajado"), ("arco", "arco"), ("sino", "sino"))}
NA_MAO_DITA = {"espada": "a espada", "cajado": "o cajado", "arco": "o arco", "sino": "o sino"}

def _sem_aldric(texto: str) -> str:
    """Mundo antigo ainda tem pedidos no nome do ferreiro velho, que desceu. Quem assina por ele é a oficina."""
    return texto.replace("Ferreiro Aldric", "Oficina da Vila")


class ErroDoServico(Exception):
    def __init__(self, mensagem: str, status: int = 400) -> None:
        super().__init__(mensagem)
        self.status = status


OBRAS_DE_LOTE_MAX = 60           # obras de lote que uma pessoa guarda sem entregar: o resto espera na saída, sem prazo


ENTREGUES_GUARDADAS = 20


def _podar_entregues(v: "Visitante") -> None:
    """Peça que já saiu das mãos (vendida, entregue, em encomenda) não fica na lista para sempre. Ficam as do leilão vivo (voltam se o lote falhar), as emprestadas a um companheiro,
    a de maior número (o próximo número nunca repete) e as ENTREGUES_GUARDADAS mais recentes."""
    mortas = [o for o in v.obras if o.get("entregue") and o.get("no_leilao") is None and not o.get("emprestada")]
    if len(mortas) <= ENTREGUES_GUARDADAS:
        return
    topo = max(o["id"] for o in v.obras)
    sai = {id(o) for o in sorted(mortas, key=lambda o: o["id"])[:len(mortas) - ENTREGUES_GUARDADAS] if o["id"] != topo}
    v.obras[:] = [o for o in v.obras if id(o) not in sai]


def _id_da_obra(v: "Visitante") -> int:
    """O número da próxima obra: nunca repete, nem se algum dia uma obra puder sair da lista."""
    return max((o["id"] for o in v.obras), default=0) + 1


def _e_um(x: Any, dos: Any) -> bool:
    """`x in dos` que aceita qualquer coisa vinda da rede: lista e objeto não têm hash, e perguntariam com um erro."""
    return isinstance(x, str) and x in dos


def _frascos_do_registro(brutos: Any) -> list[dict[str, Any]]:
    """Um registro antigo ou torto não derruba o personagem: frasco sem o que precisa é descartado, o resto segue."""
    bons: list[dict[str, Any]] = []
    for f in brutos if isinstance(brutos, list) else []:
        if (isinstance(f, dict) and isinstance(f.get("id"), int) and not isinstance(f["id"], bool)
                and isinstance(f.get("produto"), str) and isinstance(f.get("nota"), (int, float)) and not isinstance(f["nota"], bool)
                and isinstance(f.get("queimou"), bool) and all(f["id"] != b["id"] for b in bons)):
            bons.append({"raridade": "normal", **f} if f.get("raridade") in raridade_.RARIDADES or "raridade" not in f else {**f, "raridade": "normal"})
    return bons


@dataclass
class Visitante:
    token: str
    preset: str
    combatente: Combatente
    xp: float = 0.0
    inventario: list[tuple[str, str]] = field(default_factory=list)
    vitorias: int = 0
    derrotas: int = 0
    licoes: set[str] = field(default_factory=set)
    obras: list[dict[str, Any]] = field(default_factory=list)
    frascos: list[dict[str, Any]] = field(default_factory=list)      # o que preparou na alquimia e ainda não usou
    serie: dict[str, Any] = field(default_factory=serie.nova)          # maestria, provas e a fila de produção em série (serie.py)
    frasco_seq: int = 0                       # o id do último frasco feito: nunca volta atrás, nem quando o frasco é usado
    conquistas: dict[str, int] = field(default_factory=dict)      # masmorra -> quantas vezes
    divida: dict[str, Any] = field(default_factory=divida_.nova)   # a conta com o Cavaleiro (divida.py)
    mapas: dict[str, str] = field(default_factory=dict)            # zona -> o que já viu dela (mapa.py)
    fornalhas: list[str] = field(default_factory=list)             # as que acendeu pelas estradas (andar.py)
    sussurros: str = "todos"                                      # de quem aceita sussurro (conversa.QUEM_SUSSURRA)
    silenciados: dict[str, str] = field(default_factory=dict)      # id público -> apelido de quem esta pessoa não quer ouvir (conversa.py)
    observa: str = ""                         # aceitou entrar nas contagens: "gente", "teste" ou nada (observatorio.py)
    palavra: str = ""                         # pid de quem tem a sua palavra
    sem_palavra_ate: int = 0                  # dia até o qual ninguém aceita a sua
    chegou: list[str] = field(default_factory=list)      # o que a caixa do leilão e das encomendas trouxe, até a tela ler (não se guarda)
    casa: dict[str, Any] = field(default_factory=casebre.nova)      # o casebre e o baú (casebre.py)
    jornada: dict[str, Any] = field(default_factory=jornada.nova)        # em que passo da jornada está (jornada.py)
    ouvido: dict[str, Any] = field(default_factory=informante.novo)     # o que contou à informante e o que comprou dela
    estrada: dict[str, Any] = field(default_factory=dict)          # níveis e árvores (estrada.py); vazia: já existia com um caminho pronto
    empunhada: int = 0                        # id da obra na mão; 0 = a espada comum
    moedas: int = 0
    aceitos: dict[str, dict[str, Any]] = field(default_factory=dict)   # pedidos e contratos da Guilda em curso
    unicos: dict[str, Any] = field(default_factory=dict)               # o que viveu com os bichos que são um só (risca_chao.nova), e em "ganhou" o que só se ganha uma vez
    qualidade: int = 0                                                 # a maior raridade que já teve ou fez (índice): a tela só fala das que a pessoa conhece
    vestigios: list[str] = field(default_factory=list)                  # o que já examinou no mundo, em ordem
    companheiro: bool = False     # simulado: nasceu pronto, não ganha nível e recebe a arma de quem o leva (dupla.py); só em mundo de teste
    da_porta: str = ""            # a classe, se é um dos dois que esperam na porta do Depósito (chave de dupla.QUEM)
    pid: str = ""                 # id público (o que os outros jogadores veem; o token nunca sai)
    apelido: str = ""


_APELIDO = re.compile(r"^[0-9A-Za-zÀ-ÖØ-öø-ÿ][0-9A-Za-zÀ-ÖØ-öø-ÿ _'-]{1,14}[0-9A-Za-zÀ-ÖØ-öø-ÿ]$")
_NOMES_PADRAO = ("Andarilho", "Forasteira", "Viajante", "Recruta", "Errante", "Aprendiz")
TAMANHO_DO_GRUPO = 5
VALIDADE_DO_CONVITE = 120.0   # s
DIAS_SEM_PALAVRA = 30          # quem quebra uma palavra espera isto para dar outra
BOLSA_AVISA = 5                # com tantos lugares livres na bolsa, a pessoa é avisada uma vez
CONVERSA_DO_FUNDO = 90.0       # s em que a Mestra continua no assunto do martelo: abrir os contratos e voltar não troca a fala


def _novo_pid() -> str:
    return "j" + secrets.token_hex(4)


def _apelido_padrao(pid: str) -> str:
    return f"{_NOMES_PADRAO[int(pid[1:3], 16) % len(_NOMES_PADRAO)]} {int(pid[3:7], 16) % 1000:03d}"


@dataclass
class Forja:
    id: str
    token: str
    receita: str
    material: str
    dispositivo: str
    inicio: float
    entradas: list[dict[str, Any]] = field(default_factory=list)
    concluida: bool = False
    complemento: str = ""              # o que prender nela se a peça sair inteira


@dataclass
class Bancada:
    """Uma sessão de alquimia aberta. Igual à forja: o servidor guarda os gestos e reproduz do zero."""
    id: str
    token: str
    receita: str
    dispositivo: str
    inicio: float
    entradas: list[dict[str, Any]] = field(default_factory=list)
    concluida: bool = False


FRASCOS_MAX = 12             # frascos na mochila; com ela cheia a bancada nem abre (nada se perde no fim)

CHANCE_DO_NATIVO = 0.85      # numa região de caça, quantos são do bicho que mora nela
FORA_DA_MEMORIA = 1800.0     # s sem falar com o servidor: o personagem fica só no banco, até voltar
ZONA_OCIOSA = 60.0           # s sem contato: o visitante sai da zona (numa zona compartilhada, não fica parado lá)
TOLERANCIA_DA_ZONA = 1.0     # s: entrada atrasada até isto é aplicada no instante atual

DISPOSITIVOS = ("mouse", "teclado", "toque", "vr", "camera")


@dataclass
class Luta:
    id: str
    token: str
    monstro: Monstro
    perigo: float
    patamar: float
    semente: int
    inicio: float
    zona: str
    chefe: bool
    ritmo: Ritmo = NORMAL
    licao: Optional[str] = None
    entradas: list[dict[str, Any]] = field(default_factory=list)
    concluida: bool = False
    modo: str = "gestos"          # "gestos" (navegador, VR) ou "classico" (alvo selecionado, cliente Unity)
    errante: bool = False         # zona vazia: monstro que não pertence ao território


def _com_nascenca(obra: dict[str, Any], pid: str, token: str) -> dict[str, Any]:
    """Obras de antes de cada peça ser única ganham um número que é sempre o mesmo."""
    return {"autor": pid, "nascenca": zlib.crc32(f"{token}:{obra.get('id')}".encode()), **obra}


ESPERA_DO_AVISO_DA_BORDA = 8.0      # s entre dois avisos de borda para a mesma pessoa
AVISO_DA_BORDA = "A estrada acaba aqui: além da névoa as terras ainda não existem. Volte pelo caminho."
AVISO_DA_BORDA_EM_LUTA = "Agora não dá para cruzar: quem está em luta ou caído fica onde está. Passada a luta, siga."
CURTO_DA_BORDA, CURTO_DA_BORDA_EM_LUTA = "O caminho acaba aqui", "Em luta, não se cruza"          # o que flutua sobre a pessoa; o de cima vai para a caixa de conversa


class Servico:
    def __init__(self, semente: int = 3, dias: int = 90, relogio: Callable[[], float] = time.monotonic,
                 n_jogadores: int = 60, banco: Optional[Banco] = None, ano_da_divida: int = divida_.ANO, leiloeiros: int = 0) -> None:
        self.relogio = relogio
        self.ano_da_divida = ano_da_divida
        self._do_fundo: dict[str, float] = {}                       # token -> até quando a Mestra fala do martelo
        self.palavras_pedidas: dict[str, str] = {}                  # token -> token a quem ofereceu a palavra
        self.trava = threading.RLock()
        self._salvando = threading.Lock()          # um salvamento por vez: o mais novo nunca perde para o mais velho
        self.mudou = threading.Condition(self.trava)
        self.semente = semente
        self.banco = banco
        self.rng = random.Random(semente * 7919 + 1)
        self.visitantes: dict[str, Visitante] = {}
        self.lutas: dict[str, Luta] = {}
        self.forjas: dict[str, Forja] = {}
        self.bancadas: dict[str, Bancada] = {}
        self.zonas_vivas: dict[str, dict[str, Any]] = {}            # sessões: zid -> visitante numa zona
        self.zonas_compartilhadas: dict[str, dict[str, Any]] = {}   # zona -> {"viva": ZonaViva, "inicio": relógio}
        self.pids: dict[str, str] = {}                              # pid -> token
        self.grupos: dict[str, dict[str, Any]] = {}                 # gid -> {"lider": token, "membros": [tokens]}
        self.grupo_de_token: dict[str, str] = {}
        self.chamados: dict[str, dict[str, Any]] = {}              # a janela de cada um (chamados.py); só na memória
        self.conversa = conversa.Conversa()
        self.convites: dict[str, dict[str, dict[str, Any]]] = {}    # token convidado -> gid -> {"de", "expira"}
        self.eventos: list[dict[str, Any]] = []
        self.vitrine: list[dict[str, Any]] = []                     # dos eventos, os que chegam à tela de quem joga; só na memória
        self.tremores = 0                                           # quantas Batidas vieram de onde ainda não se vai
        self._mare_contada = False                                  # a última notícia de maré foi a do começo?
        self._vitrine_em, self._vitrine_espera = -math.inf, None    # quando saiu a última notícia, e a que espera a vez
        self.observatorio = observatorio.Observatorio()
        self.atalho_de_teste = False
        self.normal_de_teste: Optional[tuple[str, int]] = None     # (caminho, nível): quem nasce já é Normal; só em mundo de teste
        self.risca_perto = False                                    # quem entra no campo chega a poucos passos dele; só em mundo de teste
        self.risca_facil = False                                    # o Risca-Chão com pouca vida e mão leve (o risco continua letal), para ver a luta toda; só em mundo de teste
        self.paradeiro = risca_chao.Paradeiro(self.relogio)         # onde o Risca-Chão está; sai do relógio, e não se grava
        self.deposito_de_teste = False                              # os bichos do Depósito quase sem vida, para conferir o final; só em mundo de teste
        self.mochila_de_teste = False                               # acorda com metal para forjar; só em mundo de teste
        self.passo_de_teste = ""                                    # em que passo da jornada acorda quem é criado agora; só em mundo de teste
        self._sumiu_la: dict[str, float] = {}                       # token -> quando a pessoa sumiu de dentro de uma masmorra, sem ter saído por vontade
        self._falas: dict[str, list[tuple[float, str, str]]] = {}   # token de quem ouve -> [(quando, token de quem fala, o quê)]
        self._conversou: dict[str, tuple[str, float]] = {}          # token -> (a conversa que a dupla já teve com ela, quando); "" ao se afastar
        self.nivel_de_teste = 1                                     # em que nível um Aprendiz novo acorda; só em mundo de teste
        self.conselho = conselho.Conselho()                         # o que o autor aprovou para os campos de caça
        self._conselho_lido, self._conselho_em = -1, ""             # a revisão que está valendo e o dia da última análise
        self._ferro_da_estrada = self._perda_da_estrada = -1         # o último dia do mundo em que a caravana mudou alguma coisa
        self._golpe_de_veio: dict[str, float] = {}                  # pid -> quando a mão pode voltar a bater num veio
        self._apareceram: set[str] = set()                         # quem falou com o servidor desde o último salvamento
        self._visto: dict[str, float] = {}                         # token -> quando falou com o servidor pela última vez
        self._salvos: dict[str, str] = {}          # token -> último JSON gravado (só grava o que mudou)
        self._parar = threading.Event()
        self._mundo_pendente = False               # algo passou entre um personagem e o mundo: o próximo salvamento leva os dois
        self._acordar_banco = threading.Event()
        self._fio: Optional[threading.Thread] = None
        self._fio_do_banco: Optional[threading.Thread] = None
        def molde() -> Ciclo:
            return Ciclo(seed=semente, n_jogadores=n_jogadores, ferraria=True, leiloeiros=leiloeiros)

        foto, self.situacao_do_mundo = (banco.carregar_mundo(molde) if banco else (None, "sem banco: nada é salvo"))
        if foto is not None and foto["semente"] != semente and banco.oficial:
            self.semente = semente = foto["semente"]      # o mundo oficial é um só: quem manda é o que está salvo
        if foto is not None and foto["semente"] != semente:
            foto, self.situacao_do_mundo = None, (f"a foto do mundo é da semente {foto.get('semente')}, não da {semente}: "
                                                  "o mundo será simulado de novo")
        if foto is not None:
            self.ciclo = foto["ciclo"]
            self.eventos = foto["eventos"]
            self._cronica_vista = foto["cronica_vista"]
            self.rng.setstate(foto["rng"])
            self.mundo_id = foto["mundo_id"]
        else:
            self.ciclo = molde().rodar(dias)
            self._cronica_vista = len(self.ciclo.cronica)
            self.mundo_id = secrets.token_hex(6)
            if banco:
                self.salvar(com_mundo=True)             # o mundo existe desde o primeiro instante
        self.ciclo.mundo.leilao = leilao.conferir(self.ciclo.mundo.leilao)
        self.ciclo.mundo.encomendas = encomenda.conferir(self.ciclo.mundo.encomendas)
        self.ciclo.mundo.veios = minerio.conferir(self.ciclo.mundo.veios)      # mundo de antes dos veios: todos nascem cheios
        if foto is not None:
            self._estrear_arquivo()
        for e in self.eventos[-60:]:                                 # o que já tinha acontecido: quem chega lê a mais recente que lhe serve
            if (texto := para_a_tela(e["texto"])) is not None:
                self._por_na_vitrine({**e, "texto": texto, "batida": False})
        self._vitrine_em = -math.inf
        self.ouvir_conselho()

    # --- a pedreira e o primeiro Guardião ----------------------------------------------------------
    @property
    def _do_guardiao(self) -> dict[str, Any]:
        return guardiao.completar(self.ciclo.mundo.guardiao)

    def contar_pessoas(self) -> None:
        """Quantas pessoas apareceram na semana: é o tamanho da preparação."""
        n = self.banco.quantos_jogaram(time.time() - SEMANA) if self.banco is not None else sum(v.observa != "teste" for v in self.visitantes.values())
        with self.trava:
            self._do_guardiao["pessoas"] = max(1, n)
            self._olhar_a_pedreira()

    def _olhar_a_pedreira(self) -> None:
        if guardiao.conferir(self._do_guardiao, self.ciclo.mundo.saberes, self.ciclo.dia, self.banco is not None and self.banco.oficial):
            self._registrar_evento("guardiao", NOTICIA_BLOCO_SUBIU)

    def acordar_guardiao(self, fase: int, ensaio: int = 0) -> None:
        """Só para testar a luta: pula a preparação, e pode fixar para quantos ela é medida (0: segue quem descer). O mundo oficial não aceita."""
        if self.banco is not None and self.banco.oficial:
            raise ErroDoServico("no mundo oficial ninguém acorda o Guardião por comando")
        with self.trava:
            self._do_guardiao["ensaio"] = max(0, min(guardiao.ASSALTO_MAX, ensaio))
            guardiao.acordar(self._do_guardiao, self.ciclo.dia, fase)
            self.atalho_de_teste = True                             # quem entrar já conhece a fornalha da pedreira

    def pedreira(self, token: Any, zid: Any, acao: Any = "ver", obra: Any = None) -> dict[str, Any]:
        """Diante do bloco: ver o que falta, dar um elo, pedir o nome na pedra ou receber o que é seu."""
        with self.trava:
            z = self._zona(zid, token)
            viva = self.zonas_compartilhadas[z["zona"]]["viva"]
            j, v, g = viva.jogadores[z["pid"]], self._visitante(token), self._do_guardiao
            if z["lugar"] != "campo_aberto" or j.caido(viva.t) or not guardiao.ao_alcance(j.pos):
                raise ErroDoServico("chegue perto do bloco da pedreira")
            if not _e_um(acao, ("ver", "elo", "nome", "receber")):
                raise ErroDoServico("ação desconhecida")
            dito, ajudou, recebeu = "", guardiao.tem_parte(g, v.pid), "guardiao_premio" in v.conquistas
            if acao == "elo":
                try:
                    guardiao.por_elo(g, v.pid, next((o for o in v.obras if isinstance(obra, int) and not isinstance(obra, bool) and o["id"] == obra), None), self._id_na_mao(v))
                except guardiao.ErroDaPedreira as e:
                    raise ErroDoServico(str(e)) from None
                self._trocou_com_o_mundo(ja=True)                    # a peça some das mãos e vira corrente
                dito = PEDREIRA_ELO[g["elos"] % len(PEDREIRA_ELO)]
                self._notar(v, "gasto", "elo")
                self._olhar_a_pedreira()
            elif acao == "nome":
                if not ajudou:
                    raise ErroDoServico("a pedra guarda o nome de quem ajudou")
                if g["nomes"].pop(v.pid, None) is None:
                    g["nomes"][v.pid] = v.apelido
            elif acao == "receber":
                if g["estado"] != guardiao.VENCIDO or not ajudou or recebeu:
                    raise ErroDoServico("não há nada guardado aqui para você")
                if v.pid in g["venceram"]:                           # a lasca é de quem o derrubou; quem abriu o caminho tem o resto
                    if len(v.inventario) >= CONSTITUICAO.bolsa_max:
                        raise ErroDoServico("abra espaço na bolsa primeiro")
                    v.inventario.append(guardiao.PREMIO)
                v.moedas += guardiao.MOEDAS_DE_QUEM_AJUDOU
                v.conquistas["guardiao_premio"] = 1
                recebeu = True
            return {**guardiao.para_ver(g, self.ciclo.mundo.saberes), "dito": dito, "ajudou": guardiao.tem_parte(g, v.pid), "venceu": v.pid in g["venceram"], "gravado": v.pid in g["nomes"],
                    "receber": g["estado"] == guardiao.VENCIDO and guardiao.tem_parte(g, v.pid) and not recebeu,
                    "servem": [{"id": o["id"], "nome": o["nome"] or o["titulo"], "nota": o["nota"]} for o in guardiao.servem_de_elo(v.obras, self._id_na_mao(v))], "jogador": self._perfil(v)}

    def _porta_do_fundo(self, token: str, antes: Optional[dict[str, Any]]) -> str:
        gid = self.grupo_de_token.get(token)
        eco = self._do_guardiao["estado"] == guardiao.VENCIDO
        dos_meus = {z["zona"] for z in self.zonas_vivas.values() if z["lugar"] == "fundo" and (z["token"] == token or gid and self.grupo_de_token.get(z["token"]) == gid)}
        dos_meus = {k for k in dos_meus if k in self.zonas_compartilhadas and self.zonas_compartilhadas[k]["viva"].eco == eco}
        if dos_meus:
            return min(dos_meus)                                    # ninguém desce longe do próprio grupo
        if self._do_guardiao["estado"] not in (guardiao.ACORDADO, guardiao.VENCIDO):
            raise ErroDoServico("o bloco ainda tapa a descida")
        j = self.zonas_compartilhadas[antes["zona"]]["viva"].jogadores.get(antes["pid"]) if antes else None
        if antes is None or antes["lugar"] != "campo_aberto" or j is None or math.dist(j.pos, guardiao.PEDREIRA) > 8.0:
            raise ErroDoServico("a descida fica na Pedreira Calada")
        if not eco:                                                 # o assalto: todos no mesmo salão, enquanto couber e ele ainda escutar
            for k, zc in sorted(self.zonas_compartilhadas.items()):
                viva = zc["viva"]
                if k.startswith("fundo:") and not viva.eco and not viva.vencida and viva.ele.estado == "ociosa" and len(viva.jogadores) < zv.MAX_JOGADORES:
                    return k
        return f"fundo:{secrets.token_hex(4)}"

    def _salao(self, ao_cair: Any, grupo_de: Any) -> silencio.Silencio:
        """O salão de um assalto. Depois que ele caiu, é só a lembrança, na medida de um grupo."""
        g = self._do_guardiao
        eco = g["estado"] == guardiao.VENCIDO

        def ao_ferir(pid: str, valor: float) -> None:
            v = self.visitantes.get(self.pids.get(pid, ""))
            if v is not None:
                v.xp += valor / 100.0

        def ao_chegar_a(resta: float, acabou: bool) -> None:
            fase = 0 if eco else guardiao.chegar_a(g, resta, acabou)
            if fase:                                                # a primeira vez que alguém o viu assim
                self._registrar_evento("guardiao", NOTICIA_FASE[fase - 2])

        def ao_vencer(pids: list[str], em_paz: bool) -> dict[str, dict[str, Any]]:
            if not eco and g["estado"] != guardiao.VENCIDO:
                guardiao.vencer(g, em_paz, self.ciclo.dia, pids)
                self._trocou_com_o_mundo(ja=True)
                self._registrar_evento("guardiao", NOTICIA_GUARDIAO_PAZ if em_paz else NOTICIA_GUARDIAO_CAIU)
            for pid in pids:
                v = self.visitantes.get(self.pids.get(pid, ""))
                if v is None:
                    continue
                qual = "eco_do_guardiao" if eco else "guardiao_em_paz" if em_paz else "guardiao"
                v.conquistas[qual] = v.conquistas.get(qual, 0) + 1
            return {pid: {"texto": GUARDIAO_ECO if eco else GUARDIAO_EM_PAZ if em_paz else GUARDIAO_CAIU} for pid in pids}

        return silencio.Silencio(self.rng.randrange(1, 2 ** 31), {} if eco else g, ao_ferir, ao_vencer, ao_cair, grupo_de, eco, ao_chegar_a,
                                 VIDA_DO_ECO / silencio.DO_ECO if eco else silencio.VIDA_POR_LUGAR)

    def ouvir_conselho(self, hoje: Optional[datetime.date] = None) -> None:
        """Uma vez por dia o Cardinal lê as contagens e propõe; a cada chamada, o que o autor decidiu passa a valer."""
        if self.banco is None:
            return
        hoje = hoje or datetime.date.today()
        if self._conselho_em != hoje.isoformat():
            linhas = self.banco.observacoes(3 * conselho.JANELA)      # o bastante para medir o antes e o depois

            def analisar(d: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
                c = conselho.Conselho(d)
                antes = len(c.julgadas)
                return c.para_guardar() if c.analisar(linhas, hoje) or len(c.julgadas) > antes else None
            self.banco.mudar_conselho(analisar)
            self._conselho_em = hoje.isoformat()
        if self.banco.conselho()[0] == self._conselho_lido:
            return
        boatos: list[str] = []
        novo: list[conselho.Conselho] = []

        def contar(d: Optional[dict[str, Any]]) -> Optional[dict[str, Any]]:
            c = conselho.Conselho(d)
            novo.append(c)
            boatos.extend(c.por_contar())
            return c.para_guardar() if boatos else None
        self._conselho_lido = self.banco.mudar_conselho(contar)
        with self.trava:
            self.conselho = novo[0]                 # as criaturas vivas terminam a vida como são; as próximas já vêm com a regra nova
            for b in boatos:
                self._registrar_evento("rumor", b)

    # --- persistência -----------------------------------------------------------------
    @staticmethod
    def _registro(v: Visitante, mundo_id: str) -> dict[str, Any]:
        return {"versao": 1, "preset": v.preset, "xp": v.xp, "inventario": [list(d) for d in v.inventario],
                "vitorias": v.vitorias, "derrotas": v.derrotas, "licoes": sorted(v.licoes), "obras": v.obras, "frascos": v.frascos, "frasco_seq": v.frasco_seq, "serie": v.serie,
                "moedas": v.moedas, "aceitos": v.aceitos, "calor": v.combatente.calor, "mundo_id": mundo_id,
                "pid": v.pid, "apelido": v.apelido, "vestigios": v.vestigios, "empunhada": v.empunhada,
                "conquistas": v.conquistas, "divida": v.divida, "mapas": v.mapas, "fornalhas": v.fornalhas, "casa": v.casa, "ouvido": v.ouvido, "silenciados": v.silenciados, "sussurros": v.sussurros, "jornada": v.jornada, "estrada": v.estrada, "observa": v.observa, "palavra": v.palavra, "sem_palavra_ate": v.sem_palavra_ate, "unicos": v.unicos, "qualidade": v.qualidade, **({"companheiro": True, "da_porta": v.da_porta} if v.companheiro else {})}

    def _do_registro(self, token: str, r: dict[str, Any]) -> Visitante:
        p = PRESETS[r["preset"]]
        cb = Combatente(token, poder_base(p["classe"], p["arma"], p["nivel"]),
                        tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], float(r.get("calor", p["calor"])), r["preset"])
        aceitos = dict(r.get("aceitos", {}))
        if r.get("mundo_id") != self.mundo_id:
            # o mundo foi refeito: pedidos do mundo antigo não existem mais (contratos continuam)
            aceitos = {k: a for k, a in aceitos.items() if not k.startswith("pedido:")}
        pid = r.get("pid") or _novo_pid()        # personagens de antes do multijogador ganham um id público agora
        v = Visitante(token, r["preset"], cb, xp=float(r.get("xp", 0.0)),
                      inventario=[tuple(d) for d in r.get("inventario", [])], vitorias=int(r.get("vitorias", 0)),
                      derrotas=int(r.get("derrotas", 0)), licoes=set(r.get("licoes", [])), obras=[obras.completar(_com_nascenca(o, pid, token), p["classe"]) for o in r.get("obras", [])],
                      frascos=_frascos_do_registro(r.get("frascos")),
                      serie=(serie_conferida := serie.conferir(r.get("serie"), {*alquimia.RECEITAS, *minerio.CUSTO_DA_PECA}))[0],
                      frasco_seq=max([int(r.get("frasco_seq", 0)) if isinstance(r.get("frasco_seq", 0), int) else 0, *[f["id"] for f in _frascos_do_registro(r.get("frascos"))]]),
                      moedas=int(r.get("moedas", 0)), aceitos=aceitos, pid=pid, apelido=r.get("apelido") or _apelido_padrao(pid),
                      vestigios=list(r.get("vestigios", [])), empunhada=int(r.get("empunhada", 0)),
                      conquistas=dict(r.get("conquistas", {})), divida=divida_.lida(r.get("divida", {})),
                      mapas=dict(r.get("mapas", {})), fornalhas=list(r.get("fornalhas", [])), casa={**casebre.nova(), **r.get("casa", {})}, ouvido={**informante.novo(), **r.get("ouvido", {})}, jornada={**jornada.nova(), **r.get("jornada", {})}, observa=str(r.get("observa", "")), silenciados=dict(r.get("silenciados", {})), sussurros=next((x for x in conversa.QUEM_SUSSURRA if x == r.get("sussurros")), "todos"), palavra=r.get("palavra", ""), unicos=dict(r.get("unicos") or {}), qualidade=min(len(raridade_.RARIDADES) - 1, max(0, int(r.get("qualidade") or 0))), sem_palavra_ate=int(r.get("sem_palavra_ate", 0)), companheiro=r.get("companheiro") is True, da_porta=r.get("da_porta", "") if r.get("companheiro") is True and r.get("da_porta") in dupla.QUEM else "")
        if r.get("mundo_id") != self.mundo_id:
            v.divida["vence"] = min(v.divida["vence"], self.ciclo.dia + self.ano_da_divida)      # o calendário recomeçou
            v.divida["espera"] = v.sem_palavra_ate = 0
        if (r.get("jornada") or {}).get("v") is None and r.get("jornada") and isinstance(v.jornada.get("passo"), int) and v.jornada["passo"] >= jornada.VEIO_NO_INDICE:
            v.jornada["passo"] += 1                          # a jornada de antes do passo do veio: o índice salvo vale um a mais
            if v.jornada["passo"] >= len(jornada.TUTORIAL) and "fim" not in v.jornada["fatos"]:
                v.jornada["fatos"].append("fim")             # já acabou e já recebeu: não recebe de novo
        v.jornada["v"] = jornada.VERSAO
        v.estrada = {**estrada.nova(), **r.get("estrada", {})} if r.get("estrada") else {}
        atributos.conferir(v.estrada, "atributos" in (r.get("estrada") or {}))
        if v.preset == "aprendiz" and "estrada" not in r:              # o aprendiz de antes não tinha para onde ir: o que viveu conta
            v.estrada = estrada.nova()
            estrada.ganhar(v.estrada, v.preset, v.xp)
            for o in v.obras:
                if o["autor"] == pid:
                    estrada.forjou(v.estrada, o["nota"], o["trincou"])
        for item in serie_conferida[1]:                          # o material de um lote que não passou na conferência volta, até onde a bolsa cabe
            if len(v.inventario) < CONSTITUICAO.bolsa_max:
                v.inventario.append(item)
            else:                                                # o resto não some em silêncio nem estoura a bolsa: vira o preço dele em moedas
                v.moedas += self.ciclo.armazem.preco_de_compra(item[1] if item[1] in raridade_.RARIDADES else "normal")
        serie.reancorar(v.serie, self.ciclo.dia)
        self._restaurar_do_leilao(v, r.get("mundo_id") != self.mundo_id)
        self._pesar_a_arma(v)
        self.pids[pid] = token
        return v

    def _estrear_arquivo(self) -> None:
        """Um mundo de antes do arquivo (ou de antes de um registro dele) traz o histórico inteiro na foto. Vai todo de uma vez, antes de abrir a porta:
        com gente jogando seriam muitos segundos. A foto de antes fica guardada como cópia."""
        if not arquivo.ha_estreia(self.ciclo, self._cronica_vista):
            return
        antes = dict(self.ciclo.arquivados)
        print("Guardando o histórico deste mundo no arquivo (uma vez só; num mundo antigo leva alguns minutos)...", file=sys.stderr)
        try:
            self.salvar(com_mundo=True, motivo="arquivo")
        except Exception as e:
            if self.ciclo.arquivados != antes:                # o mundo já passou; o que falhou veio depois, e o próximo salvamento completa
                print(f"[banco] falha ao salvar: {e}", file=sys.stderr)
                return
            if self.banco.oficial:
                raise ErroDoMundo(f"o histórico não pôde ir para o arquivo ({type(e).__name__}: {e})") from e
            print(f"[banco] o histórico continua na foto, como antes: {e}", file=sys.stderr)

    def salvar(self, com_mundo: bool = False, motivo: str = "") -> dict[str, Any]:
        """Grava os personagens que mudaram e, se pedido, a foto do mundo. Seguro de chamar a qualquer hora."""
        if self.banco is None:
            return {"personagens": 0, "mundo": 0}
        with self._salvando:
            return self._salvar(com_mundo, motivo)

    def _trocou_com_o_mundo(self, ja: bool = False) -> None:
        """Algo passou entre um personagem e o mundo: os dois vão para o disco juntos. Chame com a trava na mão, na mesma vez da troca.
        `ja` é para o que só acontece uma vez, ou não tem volta: acorda o banco em vez de esperar o próximo salvamento."""
        self._mundo_pendente = True
        if ja:
            self._acordar_banco.set()

    def _gravar_logo(self) -> None:
        """Pede o salvamento do mundo sem esperar por ele. Sem o fio do banco (nos testes), grava aqui mesmo."""
        if self._fio_do_banco is not None and self._fio_do_banco.is_alive():
            self._acordar_banco.set()
        else:
            self.salvar(com_mundo=True)

    def _salvar(self, com_mundo: bool, motivo: str = "") -> dict[str, Any]:
        levou: dict[str, Any] = {"mundo": com_mundo, "pendente": False, "quem": set()}
        try:
            return self._gravar(levou, motivo)
        except BaseException:                      # nada disto foi para o disco: o próximo leva tudo
            with self.trava:                       # só uma troca de verdade prende o personagem ao mundo: sem ela, foto que falha não impede salvar as pessoas
                self._mundo_pendente = self._mundo_pendente or levou["pendente"]
                self._apareceram |= levou["quem"]
            raise

    def _gravar(self, levou: dict[str, Any], motivo: str) -> dict[str, Any]:
        with self.trava:
            segurou = time.monotonic()
            levou["pendente"] = self._mundo_pendente
            com_mundo = levou["mundo"] or self._mundo_pendente
            self._mundo_pendente = False
            levou["quem"] = self._apareceram
            mudaram = {}
            # só quem apareceu desde a última vez; junto com o mundo, confere todos, para ninguém ficar para trás
            quem = list(self.visitantes) if com_mundo else [t for t in self._apareceram if t in self.visitantes]
            self._apareceram = set()
            for token in quem:
                v = self.visitantes[token]
                r = self._registro(v, self.mundo_id)
                txt = json.dumps(r, sort_keys=True, ensure_ascii=False)
                if self._salvos.get(token) != txt:
                    mudaram[token] = (json.dumps(r, ensure_ascii=False), txt)      # em texto já: `r` aponta para o personagem vivo, e o disco demora
            levou["quem"] |= set(mudaram)
            contagens = self.observatorio.tirar()
            negativo = None
            novos: list[dict[str, Any]] = []
            macos: list[arquivo.Maco] = []
            if com_mundo:
                novos = self.eventos[self.banco.paginas_do_livro(self.mundo_id):]
                macos = arquivo.separar(self.ciclo, self._cronica_vista)
                with arquivo.como_ficara(self.ciclo, macos) as sairam:
                    negativo = Banco.fotografar({"semente": self.semente, "ciclo": self.ciclo, "eventos": self.eventos,
                                                 "cronica_vista": self._cronica_vista - sairam, "rng": self.rng.getstate(),
                                                 "mundo_id": self.mundo_id})
                dia = self.ciclo.dia
            gasto = time.monotonic() - segurou
            if gasto > TRAVA_LENTA:                         # todo pedido espera a trava: é daqui que vêm as respostas lentas num mundo de muitos dias
                print(f"[salvando] segurou o jogo por {gasto:.1f} s (foto do mundo: {len(negativo) // 1024 // 1024 if negativo else 0} MB, dia {self.ciclo.dia})", file=sys.stderr)
        self.banco.anotar_observacoes(contagens)
        tamanho = 0
        registros = {t: r for t, (r, _) in mudaram.items()}
        if negativo is not None:
            tamanho = self.banco.salvar_mundo(Banco.revelar(negativo), dia, self.mundo_id, macos, motivo, registros)       # fora da trava: ninguém espera
            if macos:
                with self.trava:                              # só agora, com o banco confirmado: se falhar antes, nada sai da memória
                    self._cronica_vista -= arquivo.soltar(self.ciclo, macos)
            self._gravados(mudaram)
            self.banco.anotar_no_livro(self.mundo_id, novos)      # depois da foto: se cair no meio, o próximo completa
        else:
            self.banco.salvar_personagens(registros)
            self._gravados(mudaram)
        return {"personagens": len(mudaram), "mundo": tamanho}

    def _gravados(self, mudaram: dict[str, tuple[str, str]]) -> None:
        for t, (_, txt) in mudaram.items():
            self._salvos[t] = txt

    def descarregar(self) -> int:
        """Tira da memória quem foi embora há tempo, já salvo e sem laço com ninguém. Ao voltar, vem do banco como estava."""
        if self.banco is None:
            return 0
        with self.trava:
            agora = self.relogio()
            presos = {z["token"] for z in self.zonas_vivas.values()} | {l.token for l in self.lutas.values()} | {f.token for f in self.forjas.values()} | {b.token for b in self.bancadas.values()}
            presos |= set(self.grupo_de_token) | set(self.palavras_pedidas) | set(self.palavras_pedidas.values())
            for para, convites in self.convites.items():
                vivos = [c["de"] for c in convites.values() if c["expira"] > agora]
                if vivos:
                    presos |= {para, *vivos}
            saem = [t for t, v in self.visitantes.items() if t not in presos and not v.palavra and agora - self._visto.setdefault(t, agora) > FORA_DA_MEMORIA
                    and self._salvos.get(t) == json.dumps(self._registro(v, self.mundo_id), sort_keys=True, ensure_ascii=False)]
            for t in saem:
                pid = self.visitantes.pop(t).pid
                self.pids.pop(pid, None)
                self.conversa.esquecer(pid)
                for d in (self._salvos, self._visto, self.convites, self._sumiu_la, self._falas, self._conversou):
                    d.pop(t, None)
                self._apareceram.discard(t)
            return len(saem)

    def iniciar_salvamento(self, segundos: float = 5.0, mundo_a_cada: int = 12) -> None:
        """Personagens a cada `segundos`; o mundo a cada `mundo_a_cada` rodadas (1 min no padrão)."""
        if self.banco is None:
            return

        def laco() -> None:
            n, proxima = 0, time.monotonic() + segundos
            while True:
                acordou = self._acordar_banco.wait(max(0.0, proxima - time.monotonic()))
                if self._parar.is_set():
                    return
                self._acordar_banco.clear()
                if acordou and time.monotonic() < proxima:       # alguém mexeu no leilão: grava já, sem mudar o compasso do resto
                    try:
                        self.salvar()                            # o mundo vai junto se algo passou entre ele e um personagem
                    except Exception as e:
                        print(f"[banco] falha ao salvar: {e}")
                    continue
                n, proxima = n + 1, time.monotonic() + segundos
                try:
                    self.salvar(com_mundo=(n % mundo_a_cada == 0))
                    self.ouvir_conselho()
                    if n % mundo_a_cada == 0:
                        self.contar_pessoas()
                        self.descarregar()
                except Exception as e:                    # o jogo segue; o próximo salvamento tenta de novo
                    print(f"[banco] falha ao salvar: {e}")
        self._fio_do_banco = threading.Thread(target=laco, daemon=True)
        self._fio_do_banco.start()

    # --- o mundo -------------------------------------------------------------------
    def avancar_dia(self) -> list[dict[str, Any]]:
        with self.trava:
            self.ciclo.passo()
            self._cobrar_as_casas()
            self._liquidar_leiloes()
            self._liquidar_encomendas()
            novos = []
            for e in self.ciclo.cronica[self._cronica_vista:]:
                if e["tipo"] in TIPOS_PUBLICOS:
                    novos.append({"id": len(self.eventos) + len(novos), "dia": e["dia"], "tipo": e["tipo"],
                                  "texto": e["texto"]})
            self._cronica_vista = len(self.ciclo.cronica)
            self.eventos += novos
            for e in novos:
                self._expor(e)
            self.mudou.notify_all()
            return novos

    def _expor(self, e: dict[str, Any], ja: bool = False) -> None:
        """Leva um evento à vitrine: só de onde se pode ir, com nome de gente e uma notícia por minuto. A crônica guarda todos."""
        texto, batida = para_a_tela(e["texto"]), e_batida(e["texto"])
        if texto is None:
            self.tremores += batida                                  # a Batida de longe não vira notícia, mas o chão treme
            return
        if e["tipo"] == "mare" and not self._mare_que_serve("recua" not in texto):
            return
        pronta = {**e, "texto": texto, "batida": batida}
        if ja or batida:
            self._por_na_vitrine(pronta)
        elif (espera := self._vitrine_espera) is None or PESO_DA_NOTICIA.get(e["tipo"], 0) >= PESO_DA_NOTICIA.get(espera["tipo"], 0):
            self._vitrine_espera = pronta
        self._soltar_noticia()

    def _mare_que_serve(self, comeca: bool) -> bool:
        """A notícia da maré não diz onde é: só sai a de um lugar que se visita, e o fim só depois de se ter contado o começo."""
        if comeca:
            return any(z in self.ciclo.aberto.mare for z in VISITAVEIS)
        if (espera := self._vitrine_espera) is not None and espera["tipo"] == "mare":
            self._vitrine_espera = None                              # acabou antes de alguém saber
            return self._mare_contada and "recua" in espera["texto"]
        return self._mare_contada

    def _por_na_vitrine(self, e: dict[str, Any]) -> None:
        ultimo = self.vitrine[-1]["id"] if self.vitrine else -1
        self.vitrine = [*self.vitrine, {**e, "id": max(e["id"], ultimo + 1)}][-12:]      # o cliente só lê id maior que o último
        self._vitrine_em = self.relogio()
        if e["tipo"] == "mare":
            self._mare_contada = "recua" not in e["texto"]

    def _soltar_noticia(self) -> None:
        if self._vitrine_espera is not None and self.relogio() - self._vitrine_em >= UMA_NOTICIA_A_CADA:
            e, self._vitrine_espera = self._vitrine_espera, None
            self._por_na_vitrine(e)

    def _registrar_evento(self, tipo: str, texto: str) -> None:
        self.eventos.append({"id": len(self.eventos), "dia": self.ciclo.dia, "tipo": tipo, "texto": texto, "batida": e_batida(texto)})
        self._expor(self.eventos[-1], ja=True)                      # o que alguém fez não espera
        self.mudou.notify_all()

    def iniciar_relogio(self, segundos_por_dia: float) -> None:
        def laco() -> None:
            while not self._parar.wait(segundos_por_dia):
                self.avancar_dia()
        self._fio = threading.Thread(target=laco, daemon=True)
        self._fio.start()

    def parar(self) -> None:
        self._parar.set()
        self._acordar_banco.set()
        with self.trava:
            self.mudou.notify_all()

    def mundo_publico(self) -> dict[str, Any]:
        with self.trava:
            self._soltar_noticia()
            ab, c = self.ciclo.aberto, self.ciclo
            zonas = []
            for z in ZONAS:
                monstros = [{"id": m.id, "nome": m.nome, "chefe": m.chefe, "disponivel": ab.disponivel(m.id)}
                            for m in BESTIARIO if m.zona == z]
                zonas.append({"id": z, "nome": NOMES[z], "poder_minimo": PODER_MINIMO_DA_ZONA[z],
                              "mare": z in ab.mare, "estouro": z in ab.transbordando,
                              "mutacao": ab.mutacao.get(z, 0), "monstros": monstros})
            pedidos = [{"id": p.id, "texto": _sem_aldric(p.texto), "emissor": _sem_aldric(p.emissor), "recompensa": p.recompensa,
                        "expira_em": p.expira_em, "tipo": p.tipo, "zona": (p.coleta or {}).get("zona", "")}
                       for p in c.guilda.abertos()[:6]]
            return {"dia": c.dia, "zonas": zonas, "marcos": c.imoveis.marcos_no_mapa(),
                    "eventos": self.vitrine, "tremores": self.tremores, "pedidos": pedidos}

    def eventos_apos(self, ultimo: int, espera: float) -> list[dict[str, Any]]:
        with self.mudou:
            if not any(e["id"] > ultimo for e in self.eventos) and not self._parar.is_set():
                self.mudou.wait(espera)
            return [e for e in self.eventos if e["id"] > ultimo]

    # --- visitantes --------------------------------------------------------------------
    def novo_visitante(self, preset: str) -> dict[str, Any]:
        """Todos acordam como Aprendiz. Um caminho pronto só serve para teste, e o mundo oficial o recusa."""
        if not _e_um(preset, PRESETS):
            raise ErroDoServico("preset desconhecido")
        if preset != "aprendiz" and self.banco is not None and self.banco.oficial:
            raise ErroDoServico("neste mundo todos acordam como aprendiz")
        with self.trava:
            token = self._criar(preset)
            if preset == "aprendiz" and self.nivel_de_teste > 1 and not (self.banco is not None and self.banco.oficial):
                self.visitantes[token].estrada["nivel"] = min(self.nivel_de_teste, estrada.NIVEIS["aprendiz"])
            if self.passo_de_teste and not (self.banco is not None and self.banco.oficial):
                v = self.visitantes[token]
                jornada.comecar_em(v.jornada, self.passo_de_teste)
                v.fornalhas += [f for f in ("encruzilhada", "pouso") if jornada.PASSOS.index(self.passo_de_teste) > jornada.PASSOS.index("fogo_pouso")]
            if self.mochila_de_teste and not (self.banco is not None and self.banco.oficial):
                self.visitantes[token].inventario += [("ferro_bruto", "normal")] * 8 + [("ferro_refinado", "normal")] * 2 + [("aco", "normal")] * 2 + [("couro_da_loba", "incomum")]
            if preset == "aprendiz" and self.normal_de_teste and not (self.banco is not None and self.banco.oficial):
                self._nascer_normal(self.visitantes[token], *self.normal_de_teste)
            self._pesar_a_arma(self.visitantes[token])
        return {"token": token, **self.perfil(token)}

    def _criar(self, preset: str) -> str:
        p, token, pid = PRESETS[preset], secrets.token_hex(8), _novo_pid()
        cb = Combatente(token, poder_base(p["classe"], p["arma"], p["nivel"]),
                        tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], p["calor"], preset)
        self.visitantes[token] = Visitante(token, preset, cb, pid=pid, apelido=_apelido_padrao(pid), estrada=estrada.nova() if preset == "aprendiz" else {})
        self.pids[pid] = token
        return token

    def novo_companheiro(self, preset: Any, nivel: Any) -> dict[str, Any]:
        """Um companheiro simulado, de classe comum e no nível pedido. Os dois da porta são sempre os mesmos: quem os pede de novo recebe os de antes, com as armas que já têm."""
        if self.banco is not None and self.banco.oficial:
            raise ErroDoServico("neste mundo todos acordam como aprendiz")
        if not _e_um(preset, estrada.ESTRADAS):
            raise ErroDoServico("companheiro pede uma classe da estrada")
        if isinstance(nivel, bool) or not isinstance(nivel, int) or not 1 <= nivel <= estrada.NIVEIS["normal"]:
            raise ErroDoServico(f"nível de 1 a {estrada.NIVEIS['normal']}")
        with self.trava:
            nome = dupla.nome_de(preset) if preset in dupla.QUEM else ""
            if nome and (ja := self._da_porta(preset)) is not None:
                return {"token": ja.token, **self.perfil(ja.token)}
            v = self.visitantes[self._criar("aprendiz")]
            v.companheiro, v.da_porta = True, preset if nome else ""
            self._nascer_normal(v, preset, nivel)
            atributos.por(v.estrada, atributos.sugerir(v.estrada, preset))
            self._pesar_a_arma(v)
            if nome and not any(o.apelido.casefold() == nome.casefold() for o in self.visitantes.values()) and (self.banco is None or self.banco.dono_do_apelido(nome) is None):
                v.apelido = nome
            return {"token": v.token, **self.perfil(v.token)}

    def _da_porta(self, preset: str) -> Optional[Visitante]:
        """O Guerreiro ou o Guardião da porta que este mundo já tem, pela marca dele: o nome pode ser de outra pessoa."""
        token = next((o.token for o in self.visitantes.values() if o.da_porta == preset), None)
        if token is None and self.banco is not None:
            token = next((t for t, r in self.banco.companheiros().items() if r.get("da_porta") == preset), None)
        return self._visitante(token) if token is not None else None

    ROTAS_DE_COMPANHEIRO = ("/api/perfil", "/api/apelido", "/api/observatorio", "/api/zona/entrar", "/api/zona/entradas", "/api/zona/sair", "/api/grupo", "/api/grupo/aceitar",
                            "/api/grupo/recusar", "/api/grupo/sair", "/api/atributos", "/api/conversa", "/api/fornalha/viajar")

    def conferir_quem(self, rota: str, token: Any) -> None:
        """O companheiro simulado anda, luta e conversa. O que ele carrega é de outra pessoa: com a chave dele ninguém vende, leiloa nem guarda nada."""
        if rota in self.ROTAS_DE_COMPANHEIRO:
            return                                               # as do dia a dia não esperam a trava duas vezes
        with self.trava:
            v = self.visitantes.get(token) if isinstance(token, str) else None
            simulado = v is not None and v.companheiro
        if simulado:
            raise ErroDoServico("um companheiro simulado não faz isso")

    def conferir_normal_de_teste(self) -> None:
        caminho, nivel = self.normal_de_teste or ("", 0)
        if caminho not in estrada.ESTRADAS or not 1 <= nivel <= estrada.NIVEIS["normal"]:
            raise KeyError(caminho)

    def _nascer_normal(self, v: Visitante, caminho: str, nivel: int) -> None:
        """Só para testar: pula o Aprendiz e põe a pessoa no degrau Normal da classe, no nível pedido."""
        v.estrada["nivel"] = estrada.ESCOLHE
        estrada.escolher(v.estrada, caminho)
        v.estrada["nivel"] = nivel
        v.preset = caminho
        v.combatente = Combatente(v.token, estrada.poder(v.estrada, caminho), estrada.habilidades(v.estrada, caminho), estrada.arma(v.estrada, caminho), v.combatente.calor, caminho)

    def _visitante(self, token: Any) -> Visitante:
        v = self.visitantes.get(token) if isinstance(token, str) else None
        if v is None and isinstance(token, str) and self.banco is not None and len(token) <= 64:
            r = self.banco.carregar_personagem(token)     # personagem de uma sessão anterior do servidor
            if r is not None and r.get("preset") in PRESETS:
                with self.trava:
                    v = self.visitantes.setdefault(token, self._do_registro(token, r))
                    self._salvos.setdefault(token, json.dumps(r, sort_keys=True, ensure_ascii=False))
        if v is None:
            raise ErroDoServico("jogador desconhecido", HTTPStatus.UNAUTHORIZED)
        self._apareceram.add(token)
        self._visto[token] = self.relogio()
        self._receber_do_leilao(v)
        self._receber_das_encomendas(v)
        _podar_entregues(v)
        return v

    def _notar(self, v: Optional[Visitante], tema: str, oque: str, valor: float = 1.0) -> None:
        if v is not None and v.observa:
            self.observatorio.notar(v.observa, v.pid, tema, oque, valor)

    def observar(self, token: Any, aceita: Any, teste: Any = False) -> dict[str, Any]:
        """A pessoa aceita, ou deixa de aceitar, entrar nas contagens. Deixar de aceitar vale na hora."""
        with self.trava:
            v = self._visitante(token)
            v.observa = "" if aceita is not True else observatorio.TESTE if teste is True else observatorio.GENTE
            return {"aceita": bool(v.observa)}

    def perfil(self, token: str) -> dict[str, Any]:
        with self.trava:
            return self._perfil(self._visitante(token))

    def perfil_da_tela(self, token: str) -> dict[str, Any]:
        """O perfil que a tela pede por conta própria: leva também o aviso do que chegou na caixa, uma vez só."""
        with self.trava:
            v = self._visitante(token)
            p = self._perfil(v)
            p["chegou"] = " ".join(v.chegou)
            v.chegou.clear()
            return p

    def _perfil(self, v: Visitante) -> dict[str, Any]:
        # a resposta vira texto depois que a trava é solta: só cópias saem daqui
        self._conhece(v)                                   # todo ganho passa por aqui antes de poder ser vendido
        p = PRESETS[v.preset]
        return {"preset": v.preset, "estrada": estrada.para_ver(v.estrada, v.preset), "nome": p["nome"], "texto": p["texto"], "poder": round(v.combatente.poder, 2), "atributos": self._atributos(v),
                "id": v.pid, "apelido": v.apelido,
                "calor": v.combatente.calor, "xp": round(v.xp, 1),
                "licoes_feitas": [l["id"] for l in LICOES if l["id"] in v.licoes], "vitorias": v.vitorias, "derrotas": v.derrotas,
                "obras": [{**o, "qualidade": qualidade_dita(o.get("qualidade", ""))} for o in [x for x in v.obras if not x.get("entregue")][-8:]], "frascos": [{**f, "qualidade": qualidade_dita(f.get("qualidade", ""))} for f in v.frascos], "armas": self._armas(v), "empunhada": v.empunhada, "conquistas": dict(v.conquistas),
                "arma_comum": {"nome": ARMA_COMUM[CAMINHOS[v.preset].na_mao], "vista": VISTA_COMUM[CAMINHOS[v.preset].na_mao], "dano": previsao.na_tela(previsao.dano(v.combatente, 1.0))},
                "moedas": v.moedas, "cabe_na_bolsa": CONSTITUICAO.bolsa_max, "marca": dict(MARCA_DO_RISCO) if self._tem_a_marca(v) else None, "casa": bool(v.casa["nivel"]), "observa": bool(v.observa), "diario": vestigios.diario(v.vestigios),
                "inventario": self._mostrar_itens(v.inventario),
                "habilidades": [{"id": h.id, "nome": h.nome, "gesto": h.gesto, "custo_calor": h.custo_calor}
                                for h in v.combatente.habilidades if h.gesto]}

    def _atributos(self, v: Visitante) -> dict[str, Any]:
        cb, na_mao = v.combatente, self._na_mao(v)
        tc = {h: classico.tecnica(HABILIDADES[h]) for h in ("guarda", "passo_para_o_lado", "folego")}
        return atributos.para_ver(v.estrada, v.preset, previsao.dano(cb, cb.fio) / cb.golpe, na_mao["nome"] if na_mao is not None else ARMA_COMUM[CAMINHOS[v.preset].na_mao], HP_DO_JOGADOR,
                                  tc["guarda"].valor, tc["passo_para_o_lado"].recarga, tc["folego"].valor, estrada.pontos_do_proximo(v.estrada), previsao.NA_TELA)

    def nos_atributos(self, token: Any, acao: Any, pontos: Any = None) -> dict[str, Any]:
        """Pôr os pontos livres, ou pedir à Mestra que devolva todos, por moedas. Nunca no meio de uma luta."""
        with self.trava:
            v = self._visitante(token)
            if not _e_um(acao, ("por", "sugerido", "refazer")):
                raise ErroDoServico("ação desconhecida")
            perto_dela = False
            for z in self.zonas_vivas.values():
                viva = self.zonas_compartilhadas[z["zona"]]["viva"]
                j = viva.jogadores.get(v.pid) if z["token"] == token else None
                if j is None:
                    continue
                if j.caido(viva.t) or viva.metido_em_luta(v.pid):
                    raise ErroDoServico("espere a luta acabar", HTTPStatus.CONFLICT)
                perto_dela = z["lugar"] == "campo_aberto" and math.dist(j.pos, jornada.MESTRA) <= jornada.PERTO_DA_MESTRA
            texto = ""
            if acao != "refazer":
                try:
                    atributos.por(v.estrada, pontos if acao == "por" else atributos.sugerir(v.estrada, v.preset))
                except atributos.ErroDosAtributos as e:
                    raise ErroDoServico(str(e)) from None
            else:
                preco = atributos.preco_de_refazer(v.estrada)
                if not perto_dela:
                    raise ErroDoServico("só a Mestra da Guilda devolve os pontos, e ela fica na vila")
                if not preco:
                    raise ErroDoServico("você ainda não pôs nenhum ponto")
                if v.moedas < preco:
                    raise ErroDoServico(f"faltam {preco - v.moedas} moedas")
                v.moedas -= preco
                self.ciclo.moedas_de_treino += preco             # sai do mundo, como a taxa de treino
                self._notar(v, "gasto", "refazer", preco)
                atributos.devolver(v.estrada)
                texto = MESTRA_REFAZ
            self._mostrar_arma(v)
            for zc in self.zonas_compartilhadas.values():
                if v.pid in zc["viva"].jogadores:
                    zc["viva"].mudou(v.pid)
                    zc["viva"]._ev("atributos", para=v.pid, barra=classico.barra_de_habilidades(v.combatente, zc["viva"]._sempre_velha))      # as recargas mudaram
            return {"texto": texto, **self._perfil(v)}

    def _mostrar_itens(self, itens: list) -> list[dict[str, Any]]:
        return [{"material": m, "raridade": r, "engasta": obras.serve_de_nucleo(m, r), "prende": m in obras.COMPLEMENTOS, "apagado": m in obras.ENCANTOS and not obras.serve_de_nucleo(m, r),
                 "valor": 0 if m in casebre.DE_UMA_VEZ else self.ciclo.armazem.preco_de_compra(r), "serve": SERVE_PARA.get(m, ""), **descrever(m)} for m, r in itens]

    # --- o casebre da encruzilhada ---------------------------------------------------------------
    def casebre(self, token: Any, zid: Any, acao: Any = "ver", material: Any = None, raridade: Any = None, quantos: Any = 1) -> dict[str, Any]:
        """Na soleira: ver, comprar, guardar e tirar. Todos entram pelo mesmo lugar, e cada um encontra a própria casa."""
        with self.trava:
            z = self._zona(zid, token)
            viva = self.zonas_compartilhadas[z["zona"]]["viva"]
            j, v = viva.jogadores[z["pid"]], self._visitante(token)
            if z["lugar"] != "campo_aberto" or j.caido(viva.t) or not andar.na_soleira(j.pos):
                raise ErroDoServico("o casebre fica na encruzilhada, e você não está diante dele")
            if not _e_um(acao, ("ver", "comprar", "guardar", "tirar")):
                raise ErroDoServico("ação desconhecida")
            texto = ""
            pago = casebre.acertar(v.casa, v.moedas)
            v.moedas -= pago
            self.ciclo.imoveis.moedas_de_manutencao += pago
            try:
                if acao == "comprar":
                    preco = casebre.comprar(v.casa, v.moedas)
                    v.moedas -= preco
                    self.ciclo.imoveis.moedas_de_compra += preco
                    self._notar(v, "gasto", "casebre", preco)
                    texto = CASEBRE_COMPRADO
                elif acao in ("guardar", "tirar"):
                    if not isinstance(material, str) or not isinstance(raridade, str) or isinstance(quantos, bool) or not isinstance(quantos, int) or quantos < 1:
                        raise ErroDoServico("item inválido")
                    getattr(casebre, acao)(v.casa, v.inventario, (material, raridade), quantos)
            except casebre.ErroDaCasa as e:
                raise ErroDoServico(str(e)) from None
            minha = bool(v.casa["nivel"])
            if not texto:
                texto = CASEBRE_A_VENDA if not minha else CASEBRE_ATRASADO if v.casa["atrasada"] else casebre.nota(self.ciclo.dia, v.pid)
            return {"minha": minha, "texto": texto, "preco": casebre.preco(v.casa), "manutencao": CONSTITUICAO.imoveis[0][2], "atrasada": v.casa["atrasada"],
                    "bau": self._mostrar_itens(v.casa["bau"]), "cabe": casebre.cabe_no_bau(v.casa) or CONSTITUICAO.imoveis[0][3], "jogador": self._perfil(v)}

    # --- a informante do Pouso ---------------------------------------------------------------------
    def _ouvidos(self, v: Visitante) -> list[tuple[str, str, tuple[float, float]]]:
        onde = mapa.viu(v.mapas.get("campo_aberto", ""), informante.POSTO)
        return ([("mp_ouvido", INFORMANTE_NOME, informante.POSTO)] if onde else []) + \
            informante.no_mapa(v.ouvido, v.mapas.get("campo_aberto", ""), v.fornalhas, self.mundo_id)

    def _o_que_se_ouve(self) -> list[str]:
        """De graça, e muda com o dia: a caça, a estrada e o que anda diferente. Só o que é verdade agora."""
        dia, ab, regs = self.ciclo.dia, self.ciclo.aberto, mapa.REGIOES["campo_aberto"]
        fartos = sorted(regs, key=lambda r: (-ab.disponivel(r.nativo), r.id))
        um = fartos[dia % 3]
        out = [f"{um.nome}? {mapa.fartura(ab.disponivel(um.nativo))}"]
        mudados = [(r, self.conselho.campo(r.id)["dificuldade"]) for r in regs if self.conselho.campo(r.id)["dificuldade"] != 1.0]
        if mudados:
            r, d = mudados[dia % len(mudados)]
            out.append(campo_mudou("dificuldade", d > 1.0, r.nome))
        for quando, texto in ((self._ferro_da_estrada, INFORMANTE_CARAVANA[0]), (self._perda_da_estrada, INFORMANTE_CARAVANA[1])):
            if 0 <= dia - quando <= 1 and quando >= 0:
                out.append(texto)
                break
        return out

    def informante(self, token: Any, zid: Any, acao: Any = "ouvir", sobre: Any = None) -> dict[str, Any]:
        """Ao lado do poço do Pouso: ouvir, comprar uma notícia ou contar o que se viu."""
        with self.trava:
            z = self._zona(zid, token)
            viva = self.zonas_compartilhadas[z["zona"]]["viva"]
            j, v = viva.jogadores[z["pid"]], self._visitante(token)
            if z["lugar"] != "campo_aberto" or j.caido(viva.t) or not informante.ao_alcance(j.pos):
                raise ErroDoServico("ela fala baixo: chegue perto")
            jornada.viver(v.jornada, "oria")
            if not _e_um(acao, ("ouvir", "comprar", "contar", "risca")):
                raise ErroDoServico("ação desconhecida")
            saberes, visto, dia = self.ciclo.mundo.saberes, v.mapas.get("campo_aberto", ""), self.ciclo.dia
            vendas = lambda: informante.a_venda(v.ouvido, saberes, visto, v.fornalhas, dia)
            assuntos = lambda: informante.para_contar(v.ouvido, saberes, visto, v.fornalhas, v.vestigios)
            dito = " ".join(informante.atualizar(v.ouvido, saberes, self.mundo_id))
            try:
                if acao == "risca":
                    dito = INFORMANTE_E_O_RISCA_CAIDO if self._risca_caiu() is not None else f"{INFORMANTE_E_O_RISCA} {INFORMANTE_OUVIU_O_RISCA}".replace("{onde}", self.paradeiro.dito)
                elif acao == "comprar":
                    preco, dito = informante.comprar(v.ouvido, sobre, vendas(), v.moedas, self.mundo_id)
                    v.moedas -= preco
                    self._notar(v, "gasto", "noticia", preco)
                elif acao == "contar":
                    antes = sum(saberes.values())
                    paga, dito = informante.contar(v.ouvido, sobre, assuntos(), saberes, len(v.vestigios))
                    self._trocou_com_o_mundo()
                    if sum(saberes.values()) > antes and self._do_guardiao["estado"] == guardiao.PARADA:
                        guardiao.ajudar(self._do_guardiao, v.pid)
                        self._olhar_a_pedreira()
                    v.moedas += paga
            except informante.ErroDaInformante as e:
                raise ErroDoServico(str(e)) from None
            return {"nome": INFORMANTE_NOME, "fala": informante.fala(v.ouvido, dia), "dito": dito, "hoje": self._o_que_se_ouve(),
                    "vende": vendas(), "conte": assuntos(), "moedas": v.moedas, "risca": self._assunto_do_risca(v)["ha"]}

    def _cobrar_as_casas(self) -> None:
        """O dia virou: paga a manutenção quem tem casa e está no mundo agora."""
        for ses in list(self.zonas_vivas.values()):
            v = self.visitantes.get(ses["token"])
            if v is None or not v.casa["nivel"]:
                continue
            em_dia = not v.casa["atrasada"]
            pago = casebre.passar_o_dia(v.casa, v.moedas)
            v.moedas -= pago
            self.ciclo.imoveis.moedas_de_manutencao += pago
            if em_dia and v.casa["atrasada"]:
                self.zonas_compartilhadas[ses["zona"]]["viva"]._ev("casa", para=v.pid, texto=CASEBRE_ATRASADO)

    # --- a lâmina na mão ------------------------------------------------------------------
    @staticmethod
    def _porque_nao_empunha(v: Visitante, obra: dict[str, Any]) -> str:
        """Vazio se a peça é a arma do caminho dela. Senão, o motivo, dito sem rodeio."""
        minha, desta = CAMINHOS[v.preset].na_mao, obras.ARMA_DE.get(obra["receita"], "espada")
        if minha == desta:
            return ""
        return f"A sua classe luta com {NA_MAO_DITA[minha]}, e esta peça não vale nela. Guarde-a, venda-a ou dê a quem luta com {NA_MAO_DITA[desta]}."

    def _na_mao(self, v: Visitante) -> Optional[dict[str, Any]]:
        o = next((o for o in v.obras if o["id"] == v.empunhada and obras.pode_empunhar(o)), None)
        return None if o is None or self._porque_nao_empunha(v, o) else o

    def _id_na_mao(self, v: Visitante) -> int:
        """O que não se vende, não se dá e não se entrega. Quem trocou de classe não segura mais a arma antiga, mesmo que `empunhada` ainda a aponte."""
        o = self._na_mao(v)
        return o["id"] if o is not None else 0

    def _armas(self, v: Visitante) -> list[dict[str, Any]]:
        """As lâminas que dá para empunhar: a da mão sempre, e as mais novas."""
        boas = [o for o in v.obras if obras.pode_empunhar(o)]
        naos = {o["id"]: self._porque_nao_empunha(v, o) for o in boas}
        soltas, de_lote = [o for o in boas if not o.get("em_serie")], [o for o in boas if o.get("em_serie")]
        mostra = [o for o in boas if o["id"] == v.empunhada or o in soltas[-9:] or o in de_lote[-9:]]      # as de lote têm cota própria: senão as antigas nunca chegam à venda
        return [{k: o[k] for k in ("id", "nome", "titulo", "receita", "material", "nota", "qualidade", "raridade", "palavras", "vividos")}
                | {"qualidade": qualidade_dita(o["qualidade"]), "na_mao": o["id"] == v.empunhada and not naos[o["id"]], "porque_nao": naos[o["id"]], "arma": obras.ARMA_DE[o["receita"]], "fio": round(obras.fio(o), 2),
                   "dano": 0 if naos[o["id"]] else previsao.na_tela(previsao.dano(v.combatente, obras.fio(o))), "complemento": COMPLEMENTO_NOME.get(o.get("complemento"), ""), "complemento_faz": COMPLEMENTO_FAZ.get(o.get("complemento"), ""), "em_serie": bool(o.get("em_serie")), "minha": o["autor"] == v.pid, "com_historia": bool(o["encanto"] or o["palavras"]), "conta": [] if naos[o["id"]] else self._conta_do_dano(v, o), "ganho": 0.0 if naos[o["id"]] else round(100 * (obras.fio(o) - 1.0), 1), "vista": obras.vista(o), **self._desgaste(v, o),
                   "encanto": descrever(o["encanto"]["material"])["nome"] if o["encanto"] else "", **self._o_que_a_faz_unica(o)} for o in reversed(mostra)]

    @staticmethod
    def _conta_do_dano(v: Visitante, o: dict[str, Any]) -> list[dict[str, Any]]:
        """O dano da tela em parcelas que fecham: o que o arredondamento deixa sobrar vai para o metal."""
        comum, cheio = previsao.dano(v.combatente, 1.0), previsao.na_tela(previsao.dano(v.combatente, obras.fio(o)))
        partes = {k: previsao.na_tela(comum * x) for k, x in obras.de_onde_vem(o).items()}
        partes["metal"] += cheio - previsao.na_tela(comum) - sum(partes.values())
        dito = {"metal": DANO_VEM["metal"].format(metal=OFICINA_METAL[o["material"]][0].lower() if o["material"] in OFICINA_METAL else "ferro bruto"),
                "nota": DANO_VEM["sua_mao" if o["autor"] == v.pid else "outra_mao"].format(nota=round(o["nota"])),
                "raridade": DANO_VEM["raridade"].format(raridade=raridade_.NA_TELA[o["raridade"]]), "desgaste": DANO_VEM["desgaste"]}
        return [{"de": DANO_VEM["estrada"], "quanto": previsao.na_tela(comum)}, *({"de": dito[k], "quanto": n} for k, n in partes.items() if n)]

    @staticmethod
    def _desgaste(v: Visitante, o: dict[str, Any]) -> dict[str, Any]:
        preco, ate = obras.conserto(o, v.pid)
        como = obras.estado(o)
        return {"durabilidade": o["durabilidade"], "estado": como, "como_esta": LAMINA_GASTA[como], "conserto": preco, "volta_ate": ate}

    def consertar(self, token: Any, obra_id: Any) -> dict[str, Any]:
        """Na bigorna da vila. As moedas saem do mundo: viram carvão, ferro e o dia de alguém."""
        with self.trava:
            v = self._visitante(token)
            obra = next((o for o in v.obras if o["id"] == obra_id and obras.pode_empunhar(o)), None)
            if obra is None:
                raise ErroDoServico("obra desconhecida")
            preco, ate = obras.conserto(obra, v.pid)
            if not preco:
                raise ErroDoServico("ela não precisa de conserto")
            if v.moedas < preco:
                raise ErroDoServico(f"faltam {preco - v.moedas} moedas")
            v.moedas -= preco
            self.ciclo.moedas_de_reparo += preco
            obra["durabilidade"] = ate
            self._mostrar_arma(v)
            self._notar(v, "gasto", "conserto", preco)
            return {**self.perfil(token), "texto": CONSERTO_DA_SUA_MAO if ate >= 1.0 else CONSERTO_DE_OUTRA_MAO}

    @staticmethod
    def _o_que_a_faz_unica(o: dict[str, Any]) -> dict[str, Any]:
        """Peça que veio da história, e não da forja: tem desenho próprio e conta de onde veio."""
        if o["autor"] != "cavaleiro":
            return {"icone": "", "unica": False, "historia": ""}
        so_uma = o["nome"] == ESPADA_DO_CAVALEIRO
        return {"icone": "devolvida", "unica": so_uma, "historia": TEXTO_DA_ESPADA if so_uma else TEXTO_DA_LEMBRANCA}

    def _pesar_a_arma(self, v: Visitante) -> None:
        p, cb = PRESETS[v.preset], v.combatente
        if v.estrada:
            cb.poder, cb.arma, cb.habilidades, cb.caminho = estrada.poder(v.estrada, v.preset), estrada.arma(v.estrada, v.preset), estrada.habilidades(v.estrada, v.preset), v.preset
            cb.heranca = estrada.heranca(v.estrada)
            if (lamina := self._na_mao(v)) is not None and lamina["autor"] == v.pid:
                cb.arma = replace(cb.arma, forjada_por_si=True)
        else:
            cb.poder = poder_base(p["classe"], p["arma"], p["nivel"])
        na_mao = self._na_mao(v)
        cb.fio, cb.prende = obras.fio(na_mao), (na_mao or {}).get("complemento") or ""
        for dom, vale in atributos.dons(v.estrada, v.preset, HP_DO_JOGADOR).items():
            setattr(cb, dom, vale)
        cb.tecnica = obras.ganho_da_nota(na_mao) if na_mao is not None and obras.ARMA_DE[na_mao["receita"]] == "espada" else 0.0       # as lutas da regra velha nunca viram um cajado forjado

    @staticmethod
    def _teto(v: Visitante) -> str:
        """A raridade até onde a pessoa forja."""
        return estrada.teto_do_oficio(v.estrada) if v.estrada else PRESETS[v.preset]["classe"]

    def _andar_aberto(self) -> Optional[int]:
        """Até onde o mundo oficial já abriu: a subida de degrau espera o Andar. Mundo de teste não espera."""
        if self.banco is None or not self.banco.oficial:
            return None
        return 2 if guardiao.ANDAR_DE_BAIXO else 1

    def _viver(self, v: Visitante, quanto: float = 0.0, mudou: Optional[list[dict[str, Any]]] = None) -> None:
        """Experiência, e o que ela mudou. A pessoa fica sabendo onde estiver, e a barra dela se refaz."""
        if v.companheiro:
            return                                               # a força dele é fixa: quem cresce é a pessoa
        mudou = [*(mudou or []), *estrada.ganhar(v.estrada, v.preset, quanto, self._andar_aberto())]
        if not mudou:
            return
        self._mostrar_arma(v)
        for zc in self.zonas_compartilhadas.values():
            if v.pid in zc["viva"].jogadores:
                zc["viva"].mudou(v.pid)
                for m in mudou:
                    zc["viva"]._ev("estrada", para=v.pid, **m, barra=classico.barra_de_habilidades(v.combatente, zc["viva"]._sempre_velha))

    def na_estrada(self, token: Any, acao: Any, caminho: Any) -> dict[str, Any]:
        """Provar um caminho, devolver o que foi emprestado, ou escolher de vez. Nunca no meio de uma luta."""
        with self.trava:
            v = self._visitante(token)
            if not _e_um(acao, ("provar", "escolher", "fundir", "jeito")) or not _e_um(caminho, (*PRESETS, *HABILIDADES) if acao == "jeito" else PRESETS):
                raise ErroDoServico("ação desconhecida")
            for z in self.zonas_vivas.values():
                viva = self.zonas_compartilhadas[z["zona"]]["viva"]
                j = viva.jogadores.get(v.pid) if z["token"] == token else None
                if j is not None and (z["lugar"] != "campo_aberto" or j.caido(viva.t) or j.conj is not None or viva.em_combate(v.pid)):
                    raise ErroDoServico("espere a luta acabar, no campo aberto", HTTPStatus.CONFLICT)
            try:
                if acao == "escolher":
                    mudou = [estrada.escolher(v.estrada, caminho)]
                elif acao == "jeito":
                    mudou = [estrada.escolher_jeito(v.estrada, v.preset, caminho)]
                elif acao == "fundir":
                    mudou = [estrada.fundir(v.estrada, caminho)]
                else:
                    estrada.provar(v.estrada, caminho)
                    mudou = [{"titulo": PRESETS[caminho]["nome"], "texto": CAMINHOS[caminho].dom if caminho != "aprendiz" else "Você devolve o que pegou emprestado.", "aprendeu": []}]
            except estrada.ErroDaEstrada as e:
                raise ErroDoServico(str(e)) from None
            if acao != "jeito":
                v.preset = caminho
            self._viver(v, 0.0, mudou)
            self._mostrar_arma(v)
            return {"texto": mudou[0]["texto"], **self._perfil(v)}

    def _mostrar_arma(self, v: Visitante) -> None:
        self._pesar_a_arma(v)
        for zc in self.zonas_compartilhadas.values():
            j = zc["viva"].jogadores.get(v.pid)
            if j is not None:
                o = self._na_mao(v)
                j.arma = obras.vista(o) if o is not None and obras.ARMA_DE[o["receita"]] == "espada" else ""      # cajado, arco e sino o jogo já desenha pelo caminho
                j.postura = v.preset

    def _a_lamina_viu(self, v: Visitante, feito: str, viva: zv.ZonaViva) -> None:
        obra = self._na_mao(v)
        palavra = obras.viver(obra, feito) if obra else None
        if palavra:
            self._mostrar_arma(v)
            viva._ev("lamina", para=v.pid, palavra=palavra, nome=obra["nome"], texto=LAMINA_PALAVRA)

    def empunhar(self, token: Any, obra_id: Any) -> dict[str, Any]:
        """`obra_id` 0 guarda a lâmina e volta à espada comum."""
        with self.trava:
            v = self._visitante(token)
            if isinstance(obra_id, bool) or not isinstance(obra_id, int):
                raise ErroDoServico("obra inválida")
            obra = next((o for o in v.obras if o["id"] == obra_id and obras.pode_empunhar(o)), None)
            if obra_id and obra is None:
                raise ErroDoServico("essa peça não serve para empunhar")
            if obra is not None and (nao := self._porque_nao_empunha(v, obra)):
                raise ErroDoServico(nao)
            v.empunhada = obra_id
            self._mostrar_arma(v)
            return self.perfil(token)

    def prender(self, token: Any, obra_id: Any, material: Any) -> dict[str, Any]:
        """Prende um complemento na arma, ou o tira (material vazio). O que sai volta para a bolsa, mesmo cheia: não há segunda vez."""
        with self.trava:
            v = self._visitante(token)
            obra = next((o for o in v.obras if type(obra_id) is int and o["id"] == obra_id), None)
            if obra is None or obra.get("entregue"):
                raise ErroDoServico("obra desconhecida")
            if material == "":
                antes, obra["complemento"] = obra.get("complemento"), None
                if antes is None:
                    raise ErroDoServico("esta arma não tem complemento")
            else:
                tem = next((i for i in v.inventario if i[0] == material), None) if isinstance(material, str) else None
                if tem is None:
                    raise ErroDoServico("isso não está na sua mochila")
                try:
                    antes = obras.prender(obra, material)
                except obras.ErroDaObra as e:
                    raise ErroDoServico(str(e)) from None
                v.inventario.remove(tem)
            if antes:
                v.inventario.append((antes, obras.COMPLEMENTO_RARIDADE.get(antes, "incomum")))
            self._mostrar_arma(v)
            return self.perfil(token)

    def engastar(self, token: Any, obra_id: Any, material: Any, raridade: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            obra = next((o for o in v.obras if o["id"] == obra_id), None)
            if obra is None or obra.get("entregue"):
                raise ErroDoServico("obra desconhecida")
            if not isinstance(material, str) or not isinstance(raridade, str) or (material, raridade) not in v.inventario:
                raise ErroDoServico("isso não está na sua mochila")
            try:
                obras.engastar(obra, material, raridade, self._teto(v))
            except obras.ErroDaObra as e:
                raise ErroDoServico(str(e)) from None
            v.inventario.remove((material, raridade))
            self._mostrar_arma(v)
            return self.perfil(token)

    # --- a luta ao vivo -----------------------------------------------------------------
    @staticmethod
    def _so_no_mundo(v: Visitante) -> None:
        if CAMINHOS[v.preset].no_mundo:
            raise ErroDoServico("esta classe ainda não tem gestos: ela se joga no mundo aberto")

    def iniciar_luta(self, token: str, zona: str, chefe: bool = False) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._so_no_mundo(v)
            if zona not in ZONAS:
                raise ErroDoServico("zona desconhecida")
            ab = self.ciclo.aberto
            alvos = [m for m in monstros_da_zona(zona, chefe) if ab.disponivel(m.id) >= 1]
            errante = False
            if not alvos:
                if chefe:
                    raise ErroDoServico("o chefe não está aqui agora")
                # os caçadores simulados limparam a zona: um monstro errante aparece para o jogador real,
                # com as mesmas regras, mas o abate dele não mexe no território (ele não era de lá)
                alvos, errante = list(monstros_da_zona(zona, False)), True
                if not alvos:
                    raise ErroDoServico("não há ninguém para enfrentar por aqui agora")
            m = self.rng.choice(alvos)
            pat = m.patamar
            nivel_mut = ab.mutacao.get(zona, 0)
            if nivel_mut:
                c = CONSTITUICAO
                pat *= 1.0 + nivel_mut * (c.mutacao_fator_chefe if m.chefe else c.mutacao_fator_comuns)
            semente = self.rng.randrange(1, 2 ** 31)
            ritmo = ritmo_do_aprendiz(v.vitorias + v.derrotas)
            luta = Luta(secrets.token_hex(6), token, m, m.perigo, pat, semente, self.relogio(), zona, m.chefe, ritmo)
            luta.errante = errante
            self.lutas[luta.id] = luta
            self._varrer()
            return {"ajuda_de_aprendiz": round(ritmo.aviso_extra, 2),"luta": luta.id, "semente": semente,
                    "monstro": {"id": m.id, "nome": m.nome, "chefe": m.chefe, "mutacao": nivel_mut if m.chefe else 0,
                                "errante": errante},
                    "ponto_fraco": parametros_do_ponto_fraco(semente),
                    "regras": regras_publicas(), "limite": LIMITE_DE_LUTA,
                    "jogador": self.perfil(token)}

    def iniciar_treino(self, token: str, licao: str) -> dict[str, Any]:
        """Uma lição do treino: monstro de brinquedo, ritmo lento, nada de XP, drops ou mudança no mundo."""
        with self.trava:
            v = self._visitante(token)
            self._so_no_mundo(v)
            if not _e_um(licao, LICAO):
                raise ErroDoServico("lição desconhecida")
            lc = LICAO[licao]
            m = next(m for m in BESTIARIO if m.id == "coelho_chifrudo")
            semente = self.rng.randrange(1, 2 ** 31)
            luta = Luta(secrets.token_hex(6), token, m, 0.0, 1.0, semente, self.relogio(), "treino", False,
                        lc["ritmo"], licao)
            self.lutas[luta.id] = luta
            self._varrer()
            return {"luta": luta.id, "semente": semente, "treino": True,
                    "monstro": {"id": m.id, "nome": "Boneco de treino" if licao != "final" else m.nome, "chefe": False, "mutacao": 0},
                    "licao": self._info_licao(licao), "ponto_fraco": parametros_do_ponto_fraco(semente),
                    "regras": regras_publicas(), "limite": LIMITE_DE_LUTA, "jogador": self.perfil(token)}

    @staticmethod
    def _info_licao(licao: str) -> dict[str, Any]:
        lc = LICAO[licao]
        i = [x["id"] for x in LICOES].index(licao)
        return {"id": licao, "titulo": lc["titulo"], "meta": lc["meta"], "texto": lc["texto"], "dica": lc["dica"],
                "numero": i + 1, "total": len(LICOES), "proxima": LICOES[i + 1]["id"] if i + 1 < len(LICOES) else None}

    def _progresso(self, l: Luta, res: Any, log: list[dict[str, Any]], agora: float) -> dict[str, Any]:
        lc = LICAO[l.licao]
        feito = {"golpe": lambda: sum(1 for a in log if a["acao"] == "golpear" and a["t"] <= agora and abs(a["mira"]) < 0.5),
                 "esquiva": lambda: sum(1 for _, d in res.desfechos if d == "esquivou"),
                 "aparo": lambda: sum(1 for _, d in res.desfechos if d == "aparou"),
                 "habilidade": lambda: sum(1 for _, _, p in res.habilidades_usadas),
                 "final": lambda: 1 if res.venceu else 0}[l.licao]()
        return {"id": l.licao, "progresso": min(feito, lc["meta"]), "meta": lc["meta"], "cumprida": feito >= lc["meta"]}

    def _varrer(self) -> None:
        agora = self.relogio()
        for k in [k for k, l in self.lutas.items() if agora - l.inicio > VALIDADE_DA_LUTA]:
            del self.lutas[k]
        for k in [k for k, f in self.forjas.items() if agora - f.inicio > forja_ao_vivo.LIMITE_DA_FORJA + 60]:
            del self.forjas[k]
        for k in [k for k, b in self.bancadas.items() if agora - b.inicio > alq_ao_vivo.LIMITE_DA_ALQUIMIA + 60]:
            del self.bancadas[k]
        for k in [k for k, z in self.zonas_vivas.items() if agora - z["contato"] > ZONA_OCIOSA]:
            self._fechar_zona(k)

    # --- a forja ao vivo (bancada de prática: nada sai para o mundo) --------------------------
    @staticmethod
    def catalogo_da_forja() -> dict[str, Any]:
        return {"receitas": [{"id": r["id"], "titulo": r["titulo"], "nivel": r["nivel"], "perfil_alvo": r["perfil_alvo"],
                              "requer_tempera": r["requer_tempera"]} for r in RECEITAS.values()],
                "materiais": [{"id": m.nome, "qualidade": m.qualidade} for m in MATERIAIS.values()],
                "regras": forja_ao_vivo.regras_publicas()}

    @staticmethod
    def _conselho(receita: str, material: str) -> tuple[str, str]:
        """O banho certo para esta peça neste metal, e o que fazer depois dele. A bancada repete os dois na hora."""
        if not RECEITAS[receita]["requer_tempera"]:
            return OFICINA_SEM_BANHO, ""
        cor = OFICINA_COR.get(receita, "palha")
        return OFICINA_BANHO.get(material, ""), OFICINA_REAQUECER.replace("{cor}", cor) if material == "aco" else OFICINA_NO_PONTO

    def oficina(self, token: Any) -> dict[str, Any]:
        """A tela da forja antes do fogo: o que dá para fazer, o que falta e onde buscar, e o que muda na luta com cada metal."""
        with self.trava:
            v = self._visitante(token)
            minha, cb, teto, pecas = CAMINHOS[v.preset].na_mao, v.combatente, self._teto(v), self._pecas_forjadas(v)
            hoje = previsao.na_tela(previsao.dano(cb, cb.fio))

            def metal(receita: str, qual: str) -> dict[str, Any]:
                pede, tem = minerio.custo_no_metal(receita, qual), minerio.quantos(v.inventario, qual)
                nome, dito = OFICINA_METAL[qual]
                falta = ""
                if tem < pede:
                    falta = f"Falta {nome.lower()}: {pede - tem}. "
                    if qual == minerio.MATERIAL:
                        falta += "Bata no veio, ao sul da vila."
                    elif pecas < minerio.PECAS_PARA_FUNDIR[qual]:
                        falta += f"Ele se faz com a Mestra da Guilda, em Fundição, depois de {minerio.PECAS_PARA_FUNDIR[qual]} peças forjadas. Você forjou {pecas}."
                    else:
                        falta += "Faça mais com a Mestra da Guilda, em Fundição."
                saida = {"id": qual, "nome": nome, "dito": dito, "pede": pede, "tem": tem, "falta": falta, "conselho": self._conselho(receita, qual)[0]}
                if obras.ARMA_DE.get(receita) != minha:
                    return saida
                pecas_ = [obras.completar({"receita": receita, "titulo": "", "material": qual, "nota": n, "trincou": False, "autor": "", "nascenca": 0}, teto)
                          for n in NOTAS_DA_OFICINA]
                pior, melhor = (obras.fio(o) for o in pecas_)
                de, ate = (previsao.na_tela(previsao.dano(cb, x)) for x in (pior, melhor))
                como = "sim" if de > hoje else "talvez" if ate > hoje else "igual" if ate == hoje else "nao"      # pelos números que a pessoa vê
                return saida | {"dano_de": de, "dano_ate": ate, "mais_de": de - hoje, "mais_ate": ate - hoje, "raridade": pecas_[0]["raridade"],
                                "compara": como, "veredito": OFICINA_VEREDITO[como]}

            receitas = []
            for rid, r in RECEITAS.items():
                if rid not in minerio.CUSTO_DA_PECA:
                    continue
                arma = obras.ARMA_DE.get(rid, "")
                texto, cuidado = OFICINA[rid]
                metais = [metal(rid, m) for m in minerio.METAIS]
                receitas.append({"id": rid, "titulo": r["titulo"], "maestria": self._ficha_da_receita(v, rid)["maestria"], "arma": arma, "grupo": "sua" if arma == minha else "outra" if arma else "simples", "de_quem": OFICINA_DE_QUEM.get(arma, ""),
                                 "texto": texto, "cuidado": cuidado, "da": any(not m["falta"] for m in metais), "metais": metais,
                                 "fora": "" if arma == minha else OFICINA_DE_OUTRO if arma else OFICINA_DE_NINGUEM})
            receitas.sort(key=lambda x: ("sua", "outra", "simples").index(x["grupo"]))
            da_mao = self._na_mao(v)
            atual = {"nome": ARMA_COMUM[minha], "detalhe": "A que todos recebem", "dano": hoje, "raridade": "normal", "complemento": ""} if da_mao is None else {
                "nome": da_mao["nome"], "detalhe": f"{da_mao['titulo']} de {OFICINA_METAL[da_mao['material']][0].lower()}, nota {round(da_mao['nota'])}", "dano": hoje,
                "raridade": da_mao["raridade"], "complemento": COMPLEMENTO_NOME.get(da_mao.get("complemento"), "")}
            return {"receitas": receitas, "com": (da_mao or {}).get("nome", ""), "atual": atual,
                    "complementos": [{"id": m, "nome": descrever(m)["nome"], "faz": COMPLEMENTO_FAZ[m], "tem": minerio.quantos(v.inventario, m)}
                                     for m in obras.COMPLEMENTOS if minerio.quantos(v.inventario, m) > 0]}

    def iniciar_forja(self, token: str, receita: Any, material: Any, dispositivo: Any = "mouse", complemento: Any = "") -> dict[str, Any]:
        with self.trava:
            self._visitante(token)
            if not _e_um(receita, RECEITAS):
                raise ErroDoServico("receita desconhecida")
            if not _e_um(material, MATERIAIS):
                raise ErroDoServico("material desconhecido")
            disp = dispositivo if _e_um(dispositivo, DISPOSITIVOS) else "mouse"     # só para telemetria; não muda regra
            self._conferir_metal(self.visitantes[token], receita, material)
            if complemento and not (_e_um(complemento, obras.COMPLEMENTOS) and receita in obras.ARMA_DE and minerio.quantos(self.visitantes[token].inventario, complemento)):
                raise ErroDoServico("isso não serve de complemento nesta peça")
            f = Forja(secrets.token_hex(6), token, receita, material, disp, self.relogio(), complemento=complemento or "")
            self.forjas[f.id] = f
            self._varrer()
            r = RECEITAS[receita]
            return {"forja": f.id, "receita": {"id": r["id"], "titulo": r["titulo"], "perfil_alvo": r["perfil_alvo"],
                                               "requer_tempera": r["requer_tempera"]},
                    "conselho": dict(zip(("banho", "depois"), self._conselho(receita, material))),
                    "material": material, "regras": forja_ao_vivo.regras_publicas(),
                    "retrato": self._retrato_da_forja(f, 0.0, [])}

    def _forja(self, forja_id: Any, token: Any) -> Forja:
        f = self.forjas.get(forja_id) if isinstance(forja_id, str) else None
        if f is None or f.token != token:
            raise ErroDoServico("forja desconhecida", HTTPStatus.NOT_FOUND)
        return f

    def _reproduzir_forja(self, f: Forja, ate: float):
        ev = forja_ao_vivo.traduzir(f.entradas)
        return forja_ao_vivo.reproduzir(RECEITAS[f.receita], f.material, ev, ate)

    def _retrato_da_forja(self, f: Forja, agora: float, novas: list[dict[str, Any]]) -> dict[str, Any]:
        s, bancada, respostas = self._reproduzir_forja(f, agora)
        return {"t": round(agora, 3), "fase": s.fase, "onde": bancada["onde"], "fole": bancada["fole"],
                "cor": s.cor() if s.fase == "forja" else None,
                "incandescencia": forja_ao_vivo.incandescencia(s.T) if s.fase == "forja" else 0.0,
                "perfil": [round(e, 4) for e in s.espessura], "golpes": s.golpes,
                "temperada": s.temperada, "trincou": s.trincou, "revenida": s.revenida,
                "acabamento": round(s.acabamento, 3), "respostas": respostas[-len(novas):] if novas else [],
                "limite": forja_ao_vivo.LIMITE_DA_FORJA}

    def entradas_da_forja(self, forja_id: Any, token: Any, novas: Any) -> dict[str, Any]:
        with self.trava:
            f = self._forja(forja_id, token)
            if f.concluida:
                raise ErroDoServico("forja já concluída", HTTPStatus.CONFLICT)
            if not isinstance(novas, list):
                raise ErroDoServico("entradas malformadas")
            if len(f.entradas) + len(novas) > forja_ao_vivo.MAX_ENTRADAS:
                raise ErroDoServico("entradas demais")
            agora = min(forja_ao_vivo.LIMITE_DA_FORJA, self.relogio() - f.inicio)
            anteriores = len(f.entradas)
            try:
                traduzidas = forja_ao_vivo.traduzir(novas)
                for a in traduzidas:
                    if a["t"] > agora + TOLERANCIA_FUTURO:
                        raise ErroDeProtocoloDaForja("ação do futuro")
                    if a["t"] < agora - TOLERANCIA_ATRASO - (ESPERA_DO_GESTO if a["tipo"] == "lixa" else 0.0):
                        raise ErroDeProtocoloDaForja("ação antiga demais")
                f.entradas += novas
                retrato = self._retrato_da_forja(f, agora, traduzidas)
            except (ErroDeProtocoloDaForja, ErroDeForja) as e:
                del f.entradas[anteriores:]                            # nada do lote recusado fica
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            return retrato

    @staticmethod
    def _conferir_metal(v: Visitante, receita: str, material: str) -> int:
        """A forja gasta o metal que escolheu. Sem ele, a peça não começa: o ferro vem do veio, e o refinado e o aço, da fundição."""
        if receita not in minerio.CUSTO_DA_PECA:
            return 0                                                       # receita antiga, sem custo definido
        n = minerio.custo_no_metal(receita, material)
        if minerio.quantos(v.inventario, material) < n:
            veio = " Bata no veio de ferro, ao sul da vila." if material == minerio.MATERIAL else " Faça mais com a Mestra da Guilda, em Fundição."
            raise ErroDoServico(f"Faltam {n - minerio.quantos(v.inventario, material)} de {material.replace('_', ' ')} na mochila.{veio}")
        return n

    @staticmethod
    def _pecas_forjadas(v: Visitante) -> int:
        """A reputação do ferreiro: peças que ele mesmo forjou ao vivo (as de lote não contam)."""
        return sum(1 for o in v.obras if o["autor"] == v.pid and not o.get("em_serie"))

    def fundicao_ver(self, token: Any) -> dict[str, Any]:
        """O que a fundição faz, para a tela mostrar sem repetir a regra."""
        with self.trava:
            v = self._visitante(token)
            return {"fundicao": [{"produto": k, "de": de, "por": por, "carvao": c, "pede": minerio.PECAS_PARA_FUNDIR.get(k, 0)} for k, (de, por, c) in minerio.FUNDICAO.items()],
                    "mais": minerio.VEZES_POR_FUNDIDA, "pecas": self._pecas_forjadas(v)}

    def fundir(self, token: Any, produto: Any, vezes: Any = 1) -> dict[str, Any]:
        """Ferro bruto vira refinado, e o refinado vira aço. Perde-se metade a cada passo e paga-se o carvão em moedas."""
        with self.trava:
            v = self._visitante(token)
            pede = minerio.PECAS_PARA_FUNDIR.get(produto, 0) if isinstance(produto, str) else 0
            if self._pecas_forjadas(v) < pede:
                raise ErroDoServico(f"A fornalha só lhe dá {produto.replace('_', ' ')} depois de {pede} peças forjadas por você (tem {self._pecas_forjadas(v)}).")
            try:
                gasto = minerio.fundir(v.inventario, produto, vezes, v.moedas)
            except minerio.ErroDoVeio as e:
                raise ErroDoServico(str(e)) from None
            v.moedas -= gasto
            return {"produto": produto, "vezes": vezes, "carvao": gasto, "jogador": self.perfil(token)}

    def concluir_forja(self, forja_id: Any, token: Any) -> dict[str, Any]:
        with self.trava:
            f = self._forja(forja_id, token)
            if f.concluida:
                raise ErroDoServico("forja já concluída", HTTPStatus.CONFLICT)
            v = self.visitantes[token]
            gasto = self._conferir_metal(v, f.receita, f.material)           # vendido ou fundido no meio: a peça não sai
            agora = min(forja_ao_vivo.LIMITE_DA_FORJA, self.relogio() - f.inicio)
            s, _, _ = self._reproduzir_forja(f, agora)
            item = s.finalizar()
            f.concluida = True
            obra = {"id": _id_da_obra(v), "entregue": False,
                    "receita": f.receita, "titulo": RECEITAS[f.receita]["titulo"], "material": f.material,
                    "nota": item.score, "qualidade": item.tier, "trincou": item.trincou,
                    "autor": v.pid, "nascenca": secrets.randbits(32)}       # o que faz dela única; a aparência nasce daqui
            obra = obras.completar(obra, self._teto(v))
            minerio.gastar(v.inventario, f.material, gasto)            # só depois de a obra existir: erro antes disso não custa metal
            v.obras.append(obra)
            preso = ""
            if f.complemento and not obra["trincou"] and (tem := next((i for i in v.inventario if i[0] == f.complemento), None)) is not None:
                obras.prender(obra, f.complemento)                     # trincou, ou o material foi embora no meio: a peça sai sem ele, e ele fica onde está
                v.inventario.remove(tem)
                preso = COMPLEMENTO_NOME[f.complemento]
            serie.registrar_ao_vivo(v.serie, f.receita, item.score, obra["raridade"], item.trincou)      # a prova e a maestria do lote de armas
            if obra["receita"] in jornada.LAMINAS and not obra["trincou"]:
                jornada.viver(v.jornada, "lamina")
                jornada.forjou(v.jornada, item.score, self._nota_da_primeira(v))
            self._notar(v, "forja", f"{f.receita}:{f.material}", item.score)
            if obras.pode_empunhar(obra) and not self._porque_nao_empunha(v, obra):
                for m in BESTIARIO:                                    # para calibrar, e nunca para a tela: que metal deixa que bicho fácil demais
                    if m.id in BICHOS_DA_OFICINA:
                        self._notar(v, "golpes", f"{m.id}:{f.receita}:{f.material}", previsao.luta(v.combatente, obras.fio(obra), m, *((masmorra.VIDA_DAQUI, masmorra.MAO_DAQUI) if m.zona == "dungeon" else ())).golpes)
            self._viver(v, 0.0, estrada.forjou(v.estrada, item.score, item.trincou))
            eco, respondeu = eco_da_forja(item.score, item.trincou, obra["id"])
            del self.forjas[f.id]
            return {"obra": obra["id"], "nome": obra["nome"], "de_empunhar": obras.pode_empunhar(obra) and not self._porque_nao_empunha(v, obra), "complemento": preso, "raridade": obra["raridade"], "raridade_dita": raridade_.NA_TELA[obra["raridade"]],
                    "item": {"nota": item.score, "qualidade": item.tier, "forma": item.forma, "dureza": item.dureza,
                             "tenacidade": item.tenacidade, "acabamento": item.acabamento, "trincou": item.trincou,
                             "golpes": item.golpes, "tempo": item.tempo_total, "valor": item.valor},
                    "defeitos": [{"etapa": d["etapa"], "gravidade": d["gravidade"], "mensagem": d["mensagem"]}
                                 for d in item.defeitos],
                    "eco": eco, "respondeu": respondeu, "dispositivo": f.dispositivo, "jogador": self.perfil(token)}

    # --- a alquimia ao vivo: o mesmo molde da forja; o que sai da bancada é um frasco na mochila ----------
    @staticmethod
    def catalogo_da_alquimia() -> dict[str, Any]:
        return {"receitas": [{"id": r["id"], "titulo": r["titulo"], "nivel": r["nivel"], "produto": r["produto"],
                              "ingredientes": [{"id": i["ingrediente"], "porcoes": i["quantidade"], "nome": descrever(i["ingrediente"])["nome"]}
                                               for i in r["itens"]]} for r in alquimia.RECEITAS.values()],
                "regras": alq_ao_vivo.regras_publicas()}

    @staticmethod
    def _faltam(v: Visitante, receita: dict[str, Any]) -> list[str]:
        """Um de cada ingrediente. Quem tem de sobra não fica sem."""
        bolsa = list(v.inventario)
        faltam = []
        for i in receita["itens"]:
            achou = next((d for d in bolsa if d[0] == i["ingrediente"]), None)
            if achou is None:
                faltam.append(descrever(i["ingrediente"])["nome"])
            else:
                bolsa.remove(achou)
        return faltam

    def iniciar_alquimia(self, token: str, receita: Any, dispositivo: Any = "mouse") -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not _e_um(receita, alquimia.RECEITAS):
                raise ErroDoServico("receita desconhecida")
            r = alquimia.RECEITAS[receita]
            if faltam := self._faltam(v, r):
                raise ErroDoServico("faltam ingredientes: " + ", ".join(faltam))
            if len(v.frascos) >= FRASCOS_MAX:
                raise ErroDoServico("a mochila de frascos está cheia: use ou venda algum à Guilda antes de preparar outro")
            disp = dispositivo if _e_um(dispositivo, DISPOSITIVOS) else "mouse"
            for k in [k for k, x in self.bancadas.items() if x.token == token]:
                del self.bancadas[k]                                   # uma bancada por pessoa; a anterior não gastou nada
            b = Bancada(secrets.token_hex(6), token, receita, disp, self.relogio())
            self.bancadas[b.id] = b
            self._varrer()
            return {"bancada": b.id, "receita": {"id": r["id"], "titulo": r["titulo"], "produto": r["produto"]},
                    "regras": alq_ao_vivo.regras_publicas(), "retrato": self._retrato_da_bancada(b, 0.0, [])}

    def _bancada(self, bancada_id: Any, token: Any) -> Bancada:
        b = self.bancadas.get(bancada_id) if isinstance(bancada_id, str) else None
        if b is None or b.token != token:
            raise ErroDoServico("bancada desconhecida", HTTPStatus.NOT_FOUND)
        return b

    def _reproduzir_bancada(self, b: Bancada, ate: float):
        r = alquimia.RECEITAS[b.receita]
        return alq_ao_vivo.reproduzir(r, alquimia.INGREDIENTES, alq_ao_vivo.traduzir(b.entradas, r), ate)

    def _retrato_da_bancada(self, b: Bancada, agora: float, novas: list[dict[str, Any]]) -> dict[str, Any]:
        """O que se vê: aspecto, textura e cheiro. Temperatura e nota nunca saem daqui."""
        _, mesa, respostas = self._reproduzir_bancada(b, agora)
        return {"t": round(agora, 3), **mesa, "respostas": respostas[-len(novas):] if novas else [],
                "limite": alq_ao_vivo.LIMITE_DA_ALQUIMIA}

    def entradas_da_alquimia(self, bancada_id: Any, token: Any, novas: Any) -> dict[str, Any]:
        with self.trava:
            b = self._bancada(bancada_id, token)
            if b.concluida:
                raise ErroDoServico("bancada já concluída", HTTPStatus.CONFLICT)
            if not isinstance(novas, list):
                raise ErroDoServico("entradas malformadas")
            if len(b.entradas) + len(novas) > alq_ao_vivo.MAX_ENTRADAS:
                raise ErroDoServico("entradas demais")
            agora = min(alq_ao_vivo.LIMITE_DA_ALQUIMIA, self.relogio() - b.inicio)
            anteriores = len(b.entradas)
            r = alquimia.RECEITAS[b.receita]
            try:
                for a in alq_ao_vivo.traduzir(novas, r):
                    if a["t"] > agora + TOLERANCIA_FUTURO:
                        raise ErroDeProtocoloDaAlquimia("ação do futuro")
                    if a["t"] < agora - TOLERANCIA_ATRASO - (ESPERA_DO_GESTO if a["tipo"] in ("moer", "mexer") else 0.0):
                        raise ErroDeProtocoloDaAlquimia("ação antiga demais")
                b.entradas += novas
                retrato = self._retrato_da_bancada(b, agora, novas)
                self._reproduzir_bancada(b, agora + TOLERANCIA_FUTURO + 1e-6)       # o que começa já já também tem de caber
            except (ErroDeProtocoloDaAlquimia, alquimia.ErroDeAlquimia) as e:
                del b.entradas[anteriores:]                            # nada do lote recusado fica
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            return retrato

    def concluir_alquimia(self, bancada_id: Any, token: Any) -> dict[str, Any]:
        with self.trava:
            b = self._bancada(bancada_id, token)
            if b.concluida:
                raise ErroDoServico("bancada já concluída", HTTPStatus.CONFLICT)
            v = self.visitantes[token]
            r = alquimia.RECEITAS[b.receita]
            if faltam := self._faltam(v, r):
                raise ErroDoServico("faltam ingredientes: " + ", ".join(faltam))          # a bancada continua aberta
            if len(v.frascos) >= FRASCOS_MAX:
                raise ErroDoServico("a mochila de frascos está cheia: use ou venda algum à Guilda antes de fechar este")
            agora = min(alq_ao_vivo.LIMITE_DA_ALQUIMIA, self.relogio() - b.inicio)
            try:
                s, _, _ = self._reproduzir_bancada(b, agora)
            except alquimia.ErroDeAlquimia as e:
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            f = alquimia.avaliar(s)
            gastos, bolsa = [], list(v.inventario)               # tudo conferido numa cópia antes de mexer na mochila
            for i in r["itens"]:                                  # o que usou sai, e do que há, o mais simples
                d = min((x for x in bolsa if x[0] == i["ingrediente"]),
                        key=lambda x: raridade_.RARIDADES.index(x[1]) if x[1] in raridade_.RARIDADES else len(raridade_.RARIDADES))
                bolsa.remove(d)
                gastos.append(d)
            v.frasco_seq += 1
            rar = raridade_.RARIDADES[min(min(raridade_.indice(d[1]) for d in gastos), raridade_.indice(self._teto(v)))]   # o que gastou e o teto da classe
            frasco = {"id": v.frasco_seq, "receita": f.receita_id, "produto": f.produto,
                      "titulo": r["titulo"], "nota": f.nota, "qualidade": f.qualidade, "queimou": f.queimou, "raridade": rar,
                      "autor": v.pid, "nascenca": secrets.randbits(32)}
            serie.registrar_ao_vivo(v.serie, f.receita_id, f.nota, rar, f.queimou)
            for d in gastos:
                v.inventario.remove(d)
            b.concluida = True
            v.frascos.append(frasco)
            del self.bancadas[b.id]
            return {"frasco": frasco["id"], "titulo": r["titulo"], "qualidade": f.qualidade, "nota": f.nota, "queimou": f.queimou,
                    "valor": f.valor, "venda": self._venda_do_frasco(frasco), "raridade": rar, "repara": alquimia.quanto_repara(f.nota, f.queimou, raridade_.indice(rar)),
                    "defeitos": [{"etapa": d["etapa"], "gravidade": d["gravidade"], "mensagem": d["mensagem"]} for d in f.defeitos],
                    "dispositivo": b.dispositivo, "jogador": self.perfil(token)}

    def _venda_do_frasco(self, f: dict[str, Any]) -> int:
        """O que a Guilda paga por este frasco (a tela mostra este número, não o valor de tabela)."""
        r = alquimia.RECEITAS.get(f.get("receita"))
        custo = self.ciclo.armazem.preco_de_compra(f.get("raridade", "normal")) * (len(r["itens"]) if r else 1)
        return alquimia.preco_do_frasco(custo, float(f["nota"]), bool(f["queimou"]))

    def vender_frasco(self, token: Any, frasco_id: Any) -> dict[str, Any]:
        """A Guilda compra o frasco pelo que custaram os ingredientes, mais um pouco pela nota. É a saída de quem não tem lâmina para untar."""
        with self.trava:
            v = self._visitante(token)
            f = next((x for x in v.frascos if isinstance(frasco_id, int) and not isinstance(frasco_id, bool) and x["id"] == frasco_id), None)
            if f is None:
                raise ErroDoServico("esse frasco não está na sua mochila")
            moedas = self._venda_do_frasco(f)
            v.frascos.remove(f)
            v.moedas += moedas
            return {"moedas": moedas, "jogador": self.perfil(token)}

    @_grava_o_leilao
    def vender_obra_de_lote(self, token: Any, obra_id: Any) -> dict[str, Any]:
        """A Guilda compra a peça de lote (nunca a de assinatura nem a que está na mão) pelo custo do ferro, no máximo. É a saída das armas em série."""
        with self.trava:
            v = self._visitante(token)
            o = next((x for x in v.obras if isinstance(obra_id, int) and not isinstance(obra_id, bool) and x["id"] == obra_id), None)
            if o is None:
                raise ErroDoServico("essa obra não está na sua lista")
            if o.get("entregue"):
                raise ErroDoServico("essa obra já saiu das suas mãos")
            if not o.get("em_serie"):
                raise ErroDoServico("a Guilda só compra peças de lote: obra de assinatura é para encomenda ou para você")
            if self._id_na_mao(v) == o["id"]:
                raise ErroDoServico("guarde essa arma antes de vendê-la")
            if o.get("complemento"):
                raise ErroDoServico("remova antes o complemento desta arma")
            if o.get("encanto") or o.get("palavras"):
                raise ErroDoServico("essa arma tem núcleo ou palavras: a Guilda não leva o que já tem história")
            base = self.ciclo.armazem.preco_de_compra(raridade_.minima(o["raridade"], "incomum")) * minerio.CUSTO_DA_PECA.get(o["receita"], 1)
            moedas = minerio.preco_da_peca(base, float(o["nota"]), float(o["durabilidade"]))
            L = self._leilao()
            revenda = math.ceil(base * (1.0 + CONSTITUICAO.margem_da_guilda))
            try:
                leilao.guilda_poe(L, self._peca_para_leilao(o), revenda, self.ciclo.dia)       # a Guilda revende: quem precisa de uma faca compra por aqui
            except leilao.ErroDoLeilao as e:
                raise ErroDoServico(str(e)) from None
            o["entregue"] = True
            v.moedas += moedas
            self._mostrar_arma(v)
            return {"moedas": moedas, "obra": o["id"], "jogador": self.perfil(token)}

    # --- a casa de leilões (leilao.py) -------------------------------------------------------------------------------------
    def _leilao(self) -> dict[str, Any]:
        return self.ciclo.mundo.leilao

    @staticmethod
    def _peca_para_leilao(o: dict[str, Any]) -> dict[str, Any]:
        """A obra como vai para o lote: uma cópia limpa dos marcadores da bolsa de quem vendeu."""
        c = copy.deepcopy(o)
        for k in ("no_leilao", "_volta", "_vendida", "vendida"):
            c.pop(k, None)
        c["entregue"] = False
        return c

    def _receber_obra(self, v: Visitante, obra: dict[str, Any]) -> None:
        """Uma peça chega a quem a comprou, ou volta a quem a pôs (a mesma obra, com o mesmo número)."""
        vendida = obra.get("_vendida")
        if vendida is not None:
            orig = next((x for x in v.obras if x.get("no_leilao") == vendida), None)
            if orig is not None:
                orig.pop("no_leilao", None)
                orig["vendida"] = True
            return
        volta = obra.get("_volta")
        if volta is not None:
            orig = next((x for x in v.obras if x.get("no_leilao") == volta), None)
            if orig is not None:
                orig["entregue"] = False
                orig.pop("no_leilao", None)
                return
        emprestada = obra.pop("_emprestada", None)
        nova = self._peca_para_leilao(obra)
        if emprestada is not None and (orig := next((x for x in v.obras if x["id"] == emprestada), None)) is not None:
            if orig.pop("emprestada", False):                    # senão ela já voltou, e isto é a sombra de uma foto mais velha do mundo
                orig.update({**nova, "id": orig["id"]})          # a mesma peça, com o que viveu na mão do companheiro
            return
        nova["id"] = _id_da_obra(v)
        v.obras.append(nova)

    def _restaurar_do_leilao(self, v: Visitante, mundo_refeito: bool) -> None:
        """Peça que ficou em leilão que o mundo não conhece mais (mundo refeito, ou foto mais velha que o personagem) volta a quem a pôs."""
        vivos = {l["id"] for l in self._leilao().get("lotes", []) if l["vendedor"] == v.pid}
        # o lote que fechou com a pessoa fora espera na caixa: é ela, logo depois, que diz se a peça foi vendida ou volta. Devolver aqui faria duas
        caixa = self._leilao().get("caixa", {}).get(v.pid, {"obras": []})
        vivos |= {n for o in caixa["obras"] for n in (o.get("_vendida"), o.get("_volta")) if n is not None}
        for o in v.obras:
            if o.get("no_leilao") is not None and (mundo_refeito or o["no_leilao"] not in vivos):
                o["entregue"] = False
                o.pop("no_leilao", None)
        self._restaurar_emprestadas(v, caixa["obras"])

    def _restaurar_emprestadas(self, v: Visitante, na_caixa: list[dict[str, Any]]) -> None:
        """Peça emprestada que não está com companheiro nenhum, nem à espera na caixa, volta a quem a emprestou."""
        fora = [o for o in v.obras if o.get("emprestada")]
        if not fora:
            return
        deles = {o.token: o.obras for o in self.visitantes.values() if o.companheiro}
        if self.banco is not None:
            deles = {**{t: r.get("obras", []) for t, r in self.banco.companheiros().items()}, **deles}
        vivas = {x.get("_emprestada") for x in na_caixa} | {x.get("de_id") for xs in deles.values() for x in xs if x.get("de") == v.pid}
        for o in fora:
            if o["id"] not in vivas:
                o["entregue"] = False
                o.pop("emprestada")

    def _receber_do_leilao(self, v: Visitante) -> None:
        """O que ficou esperando por quem estava fora: moedas e peças chegam na primeira vez que a pessoa aparece."""
        caixa = leilao.retirar_da_caixa(self.ciclo.mundo.leilao, v.pid) if self.ciclo.mundo.leilao else None
        if caixa:
            self._trocou_com_o_mundo()
            v.moedas += caixa["moedas"]
            for o in caixa["obras"]:
                self._receber_obra(v, o)
            self._avisar_da_caixa(v, caixa["moedas"], sum(1 for o in caixa["obras"] if "_vendida" not in o))

    def _entregar_a(self, pid: str, moedas: int = 0, obra: Optional[dict[str, Any]] = None) -> None:
        """Entrega agora a quem está no mundo; quem está fora recebe na caixa, ao voltar."""
        v = self.visitantes.get(self.pids.get(pid, ""))
        if v is None:
            leilao.guardar(self._leilao(), pid, moedas, obra)
            return
        self._trocou_com_o_mundo()                # saiu do mundo e entrou no personagem
        v.moedas += moedas
        if obra is not None:
            self._receber_obra(v, obra)

    def _liquidar_leiloes(self) -> int:
        fechados = leilao.liquidar(self._leilao(), self.ciclo.dia)
        for r in fechados:
            self._fechar_lote(r)
        return len(fechados)

    def _fechar_lote(self, r: dict[str, Any]) -> None:
        if str(r["vendedor"]).startswith(leilao.SIMULADO):
            self.ciclo.pagar_lote_simulado(r)                        # o simulado não tem caixa: a oficina dele recebe, ou a peça vira sucata
            if not r.get("sem_venda"):
                self._entregar_a(r["comprador"], 0, r["obra"])
            return
        if r.get("sem_venda"):
            if r["vendedor"] != leilao.GUILDA:
                self._entregar_a(r["vendedor"], 0, {**r["obra"], "_volta": r["lote"]})
            return
        if r["vendedor"] != leilao.GUILDA:
            self._entregar_a(r["vendedor"], r["liquido"], {"_vendida": r["lote"]})        # a obra original de quem vendeu fica marcada como vendida
        self._entregar_a(r["comprador"], 0, r["obra"])

    def _lote_para_ver(self, l: dict[str, Any], v: Visitante) -> dict[str, Any]:
        o = l["obra"]
        dono = "Guilda" if l["vendedor"] == leilao.GUILDA else "você" if l["vendedor"] == v.pid else "um aventureiro"
        return {"id": l["id"], "obra": {"receita": o["receita"], "titulo": o["titulo"], "nome": o.get("nome", ""), "raridade": o["raridade"], "nota": o["nota"],
                                        "qualidade": qualidade_dita(o["qualidade"]), "durabilidade": o["durabilidade"], "vista": obras.vista({**o, "nascenca": l["id"]}),
                                        "historia": bool(o.get("encanto") or o.get("palavras"))},
                "vendedor": dono, "meu": l["vendedor"] == v.pid, "valor": leilao.valor_de_referencia(o),
                "lance": l["lance"], "lidero": l["lance_de"] == v.pid, "proximo_lance": None if l["minimo"] is None else leilao.proximo_lance_minimo(l),
                "compre_ja": l["compre_ja"], "maximo": l["teto"], "dias_restantes": None if l["fim"] is None else max(0, l["fim"] - self.ciclo.dia)}

    def leilao_ver(self, token: Any, pagina: Any = 0, receita: Any = "", raridade: Any = "") -> dict[str, Any]:
        """Os lotes abertos, do mais perto de acabar ao sem prazo. `receita` e `raridade` (texto vazio = todas) filtram."""
        with self.trava:
            v = self._visitante(token)
            mudou = self._liquidar_leiloes()
            v = self._visitante(token)
            lotes = sorted(self._leilao()["lotes"], key=lambda l: (l["vendedor"] != v.pid, l["fim"] is None, l["fim"] or 0, l["id"]))      # os seus primeiro
            a_vista = {l["obra"]["raridade"] for l in lotes}
            if isinstance(receita, str) and receita:
                lotes = [l for l in lotes if l["obra"]["receita"] == receita]
            if isinstance(raridade, str) and raridade:
                lotes = [l for l in lotes if l["obra"]["raridade"] == raridade]
            n = 40
            pg = pagina if type(pagina) is int and 0 <= pagina < max(1, -(-len(lotes) // n)) else 0
            r = {"lotes": [self._lote_para_ver(l, v) for l in lotes[pg * n:(pg + 1) * n]], "pagina": pg, "paginas": max(1, -(-len(lotes) // n)), "total": len(lotes),
                 "duracoes": list(leilao.DURACOES), "receitas": sorted(minerio.CUSTO_DA_PECA), "raridades": self._raridades_conhecidas(v, a_vista), "dia": self.ciclo.dia, "jogador": self.perfil(token)}
        if mudou:
            self._gravar_logo()
        return r

    @_grava_o_leilao
    def leilao_anunciar(self, token: Any, obra_id: Any, dias: Any, compre_ja: Any = False) -> dict[str, Any]:
        """Põe uma peça sua. O preço não é seu: o lance mínimo é o valor dela, e o "compre já" é a fórmula. Só a duração é escolha."""
        with self.trava:
            v = self._visitante(token)
            self._liquidar_leiloes()
            o = next((x for x in v.obras if isinstance(obra_id, int) and not isinstance(obra_id, bool) and x["id"] == obra_id), None)
            if o is None or o.get("entregue"):
                raise ErroDoServico("essa obra não está na sua lista")
            tem_historia = bool(o.get("encanto") or o.get("palavras"))
            if o.get("em_serie"):
                raise ErroDoServico("peça de lote não se leiloa: venda-a à Guilda, que a revende")
            if o["autor"] == "cavaleiro":
                raise ErroDoServico("essa lembrança não se leiloa")
            if not tem_historia and o["autor"] != v.pid:
                raise ErroDoServico("só quem fez a peça a leiloa")
            if self._id_na_mao(v) == o["id"]:
                raise ErroDoServico("guarde essa arma antes de leiloá-la")
            if o.get("complemento"):
                raise ErroDoServico("remova antes o complemento desta arma")
            try:
                l = leilao.anunciar(self._leilao(), v.pid, self._peca_para_leilao(o), self.ciclo.dia, dias, compre_ja is True)
            except leilao.ErroDoLeilao as e:
                raise ErroDoServico(str(e)) from None
            o["entregue"], o["no_leilao"] = True, l["id"]
            self._mostrar_arma(v)
            return {"lote": l["id"], "jogador": self.perfil(token)}

    @_grava_o_leilao
    def leilao_lance(self, token: Any, lote: Any, valor: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_leiloes()
            try:
                m = leilao.dar_lance(self._leilao(), lote, v.pid, valor, v.moedas, self.ciclo.dia)
            except leilao.ErroDoLeilao as e:
                raise ErroDoServico(str(e)) from None
            v.moedas -= m["tirar"]
            if m["devolver"]:
                self._entregar_a(m["devolver"][0], m["devolver"][1])
            return {"jogador": self.perfil(token)}

    @_grava_o_leilao
    def leilao_comprar(self, token: Any, lote: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_leiloes()
            try:
                m = leilao.comprar_ja(self._leilao(), lote, v.pid, v.moedas, self.ciclo.dia)
            except leilao.ErroDoLeilao as e:
                raise ErroDoServico(str(e)) from None
            v.moedas -= m["tirar"]
            if m["devolver"]:
                self._entregar_a(m["devolver"][0], m["devolver"][1])
            self._fechar_lote(m["venda"])
            return {"pago": m["tirar"], "jogador": self.perfil(token)}

    @_grava_o_leilao
    def leilao_cancelar(self, token: Any, lote: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_leiloes()
            try:
                l = leilao.cancelar(self._leilao(), lote, v.pid)
            except leilao.ErroDoLeilao as e:
                raise ErroDoServico(str(e)) from None
            self._receber_obra(v, {**l["obra"], "_volta": l["id"]})
            self._mostrar_arma(v)
            return {"jogador": self.perfil(token)}

    # --- as encomendas entre jogadores (encomenda.py) ----------------------------------------------------------------------
    def _encomendas(self) -> dict[str, Any]:
        return self.ciclo.mundo.encomendas

    def _preco_do_reagente(self) -> int:
        return self.ciclo.armazem.preco_de_compra("normal")

    def _receber_das_encomendas(self, v: Visitante) -> None:
        """O que ficou esperando por quem estava fora: ouro, reagentes e peças."""
        E = self.ciclo.mundo.encomendas
        caixa = encomenda.retirar_da_caixa(E, v.pid) if E else None
        if caixa:
            self._trocou_com_o_mundo()
            v.moedas += caixa["moedas"]
            for m, r in caixa["itens"]:
                self._reagente_para(v, m, r)
            for o in caixa.get("obras", []):
                self._receber_obra(v, o)
            self._avisar_da_caixa(v, caixa["moedas"], len(caixa.get("obras", [])), len(caixa["itens"]))

    @staticmethod
    def _avisar_da_caixa(v: Visitante, moedas: int, pecas: int, reagentes: int = 0) -> None:
        partes = []
        if pecas:
            partes.append(f"{pecas} peça" + ("s" if pecas > 1 else ""))
        if reagentes:
            partes.append(f"{reagentes} de ferro")
        if moedas:
            partes.append(f"{moedas} moeda" + ("s" if moedas > 1 else ""))
        if not partes:
            return
        dito = partes[0] if len(partes) == 1 else ", ".join(partes[:-1]) + " e " + partes[-1]
        v.chegou.append(dito + (" esperavam por você." if len(partes) > 1 or pecas > 1 or moedas > 1 else " esperava por você."))

    def _reagente_para(self, v: Visitante, material: str, raridade: str) -> None:
        """Reagente que chega: cabe na bolsa, ou vira o preço dele em moedas (a bolsa cheia nunca perde nada, nem o mundo cria ferro de graça)."""
        if len(v.inventario) < CONSTITUICAO.bolsa_max:
            v.inventario.append((material, raridade))
        else:
            v.moedas += self._preco_do_reagente()

    def _devolver_encomenda(self, e: dict[str, Any]) -> None:
        """Ouro e reagentes de volta a quem pediu, na hora se está no mundo, ou na caixa."""
        v = self.visitantes.get(self.pids.get(e["de"], ""))
        itens = [(minerio.MATERIAL, "normal")] * e["reagentes"]
        if v is None:
            encomenda.guardar(self._encomendas(), e["de"], e["ouro"], itens)
            return
        self._trocou_com_o_mundo()
        v.moedas += e["ouro"]
        for m, r in itens:
            self._reagente_para(v, m, r)

    def _liquidar_encomendas(self) -> int:
        desfeitas = encomenda.liquidar(self._encomendas(), self.ciclo.dia)
        for e in desfeitas:
            self._devolver_encomenda(e)
        return len(desfeitas)

    def _encomenda_para_ver(self, e: dict[str, Any], v: Visitante) -> dict[str, Any]:
        def nome(pid: Optional[str]) -> Optional[str]:
            if pid is None:
                return None
            if pid == v.pid:
                return "você"
            o = self.visitantes.get(self.pids.get(pid, ""))
            return o.apelido if o is not None else "um aventureiro"
        lo, hi = encomenda.faixa_de_ouro(e["receita"], e["nota_min"], e["raridade_min"], e["reagentes"], self._preco_do_reagente())
        return {"id": e["id"], "receita": e["receita"], "nota_min": e["nota_min"], "raridade_min": e["raridade_min"], "reagentes": e["reagentes"],
                "ouro": e["ouro"], "de": nome(e["de"]), "minha": e["de"] == v.pid, "para": nome(e["para"]), "dirigida_a_mim": e["para"] == v.pid,
                "estado": e["estado"], "aceita_por": nome(e["aceita_por"]), "aceitei": e["aceita_por"] == v.pid,
                "dias_restantes": max(0, e["ate"] - self.ciclo.dia), "piso": lo, "teto": hi}

    def _ferreiros_no_mundo(self, v: Visitante) -> list[str]:
        """Apelidos de quem já forjou e está no mundo: a quem se pode direcionar um pedido (só estes podem aceitar)."""
        return sorted(o.apelido for o in self.visitantes.values() if o.pid != v.pid and any(x["autor"] == o.pid for x in o.obras))[:30]

    def encomenda_ver(self, token: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            mudou = self._liquidar_encomendas()
            lista = [e for e in self._encomendas()["lista"] if e["de"] == v.pid or e["aceita_por"] == v.pid or (e["estado"] == "aberta" and e["para"] in (None, v.pid))]
            lista.sort(key=lambda e: (e["de"] != v.pid, e["aceita_por"] != v.pid, e["para"] != v.pid, e["ate"], e["id"]))
            r = {"encomendas": [self._encomenda_para_ver(e, v) for e in lista[:100]], "receitas": {k: minerio.custo(k) for k in minerio.CUSTO_DA_PECA},
                 "pecas": sorted(minerio.CUSTO_DA_PECA), "raridades": self._raridades_conhecidas(v), "ferreiros": self._ferreiros_no_mundo(v), "dia": self.ciclo.dia, "jogador": self.perfil(token)}
        if mudou:
            self._gravar_logo()
        return r

    def encomenda_preco(self, token: Any, receita: Any, nota_min: Any, raridade_min: Any, reagentes: Any) -> dict[str, Any]:
        """O ouro mínimo e o máximo que a Guilda aceita para este pedido, antes de publicar."""
        with self.trava:
            self._visitante(token)
            try:
                lo, hi = encomenda.faixa_de_ouro(receita, nota_min, raridade_min, reagentes, self._preco_do_reagente())
            except encomenda.ErroDaEncomenda as e:
                raise ErroDoServico(str(e)) from None
            return {"piso": lo, "teto": hi}

    @_grava_o_leilao
    def encomenda_publicar(self, token: Any, receita: Any, nota_min: Any, raridade_min: Any, reagentes: Any, ouro: Any,
                           para: Any = None, reabrir: Any = False) -> dict[str, Any]:
        """Publica o pedido e põe em depósito o ouro e os reagentes. `para` é o apelido de um ferreiro no mundo (ele tem 2 dias para aceitar)."""
        with self.trava:
            v = self._visitante(token)
            self._liquidar_encomendas()
            alvo = None
            if para not in (None, ""):
                alvo = self._por_apelido(para).pid
            if type(reagentes) is not int or reagentes < 0:
                raise ErroDoServico("quantos reagentes? (um número inteiro)")
            meus = [i for i in v.inventario if i == (minerio.MATERIAL, "normal")]       # a raridade do ferro não viaja no depósito: só o comum
            if len(meus) < reagentes:
                raise ErroDoServico("você não tem tanto ferro comum na mochila")
            if type(ouro) is int and ouro > v.moedas:
                raise ErroDoServico("você não tem tanto ouro")
            try:
                e = encomenda.publicar(self._encomendas(), v.pid, receita, nota_min, raridade_min, reagentes, ouro, self.ciclo.dia,
                                       self._preco_do_reagente(), alvo, reabrir is True)
            except encomenda.ErroDaEncomenda as x:
                raise ErroDoServico(str(x)) from None
            v.moedas -= e["ouro"]
            for d in meus[:reagentes]:
                v.inventario.remove(d)
            return {"encomenda": e["id"], "jogador": self.perfil(token)}

    @_grava_o_leilao
    def encomenda_aceitar(self, token: Any, eid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_encomendas()
            if not any(o.get("autor") == v.pid for o in v.obras):
                raise ErroDoServico("só quem já forjou uma peça aceita encomendas")
            try:
                encomenda.aceitar(self._encomendas(), eid, v.pid, self.ciclo.dia, self._teto(v))
            except encomenda.ErroDaEncomenda as x:
                raise ErroDoServico(str(x)) from None
            return {"jogador": self.perfil(token)}

    @_grava_o_leilao
    def encomenda_recusar(self, token: Any, eid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_encomendas()
            try:
                desfeita = encomenda.recusar(self._encomendas(), eid, v.pid, self.ciclo.dia)
            except encomenda.ErroDaEncomenda as x:
                raise ErroDoServico(str(x)) from None
            if desfeita is not None:
                self._devolver_encomenda(desfeita)
            return {"jogador": self.perfil(token)}

    @_grava_o_leilao
    def encomenda_cancelar(self, token: Any, eid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._liquidar_encomendas()
            try:
                e = encomenda.cancelar(self._encomendas(), eid, v.pid)
            except encomenda.ErroDaEncomenda as x:
                raise ErroDoServico(str(x)) from None
            self._devolver_encomenda(e)
            return {"jogador": self.perfil(token)}

    @_grava_o_leilao
    def encomenda_entregar(self, token: Any, eid: Any, obra_id: Any) -> dict[str, Any]:
        """Quem aceitou entrega uma peça que ele mesmo fez. A Guilda confere, paga (menos o imposto) e leva a peça a quem pediu."""
        with self.trava:
            v = self._visitante(token)
            self._liquidar_encomendas()
            o = next((x for x in v.obras if type(obra_id) is int and x["id"] == obra_id), None)
            if o is None:
                raise ErroDoServico("essa obra não está na sua lista")
            if self._id_na_mao(v) == o["id"]:
                raise ErroDoServico("guarde essa arma antes de entregá-la")
            if o.get("complemento"):
                raise ErroDoServico("remova antes o complemento desta arma")
            try:
                r = encomenda.entregar(self._encomendas(), eid, v.pid, o, self.ciclo.dia)
            except encomenda.ErroDaEncomenda as x:
                raise ErroDoServico(str(x)) from None
            o["entregue"] = True
            v.moedas += r["liquido"]
            for _ in range(r["reagentes"]):
                self._reagente_para(v, minerio.MATERIAL, "normal")
            pedinte = self.visitantes.get(self.pids.get(r["de"], ""))
            if pedinte is not None:
                self._receber_obra(pedinte, self._peca_para_leilao(o))
            else:
                E = self._encomendas()
                c = E["caixa"].setdefault(r["de"], {"moedas": 0, "itens": []})
                c.setdefault("obras", []).append(self._peca_para_leilao(o))
            self._mostrar_arma(v)
            return {"moedas": r["liquido"], "imposto": r["imposto"], "jogador": self.perfil(token)}

    def usar_frasco(self, token: Any, frasco_id: Any, obra_id: Any) -> dict[str, Any]:
        """Óleo de Lâmina: devolve um pouco do fio de uma obra, no campo e sem moeda. Sem o que consertar, o frasco fica."""
        with self.trava:
            v = self._visitante(token)
            f = next((x for x in v.frascos if isinstance(frasco_id, int) and not isinstance(frasco_id, bool) and x["id"] == frasco_id), None)
            if f is None:
                raise ErroDoServico("esse frasco não está na sua mochila")
            if f["produto"] != "oleo":
                raise ErroDoServico("esse frasco não serve para isto")
            obra = next((o for o in v.obras if isinstance(obra_id, int) and not isinstance(obra_id, bool) and o["id"] == obra_id), None)
            if obra is None:
                raise ErroDoServico("obra desconhecida")
            if obra.get("entregue"):
                raise ErroDoServico("essa obra já saiu das suas mãos")
            if not obras.reparar(obra, v.pid, alquimia.quanto_repara(float(f["nota"]), bool(f["queimou"]), raridade_.indice(f.get("raridade", "normal")))):
                raise ErroDoServico("essa arma já está inteira: o frasco fica para depois")
            v.frascos.remove(f)
            self._mostrar_arma(v)
            return self.perfil(token)

    # --- a fila de produção em série (serie.py): lote com o relógio do mundo, com ou sem a pessoa no jogo -----------------
    @staticmethod
    def _categoria_da_serie(receita: str) -> str:
        if receita in alquimia.RECEITAS:
            return "consumivel"
        if receita in minerio.CUSTO_DA_PECA:
            return "equipamento"
        raise ErroDoServico("esta receita ainda não tem produção em série")

    @staticmethod
    def _irmas(receita: str) -> tuple[str, ...]:
        if receita in minerio.FAMILIA:
            return minerio.FAMILIA[receita]
        produto = alquimia.RECEITAS[receita]["produto"]
        return tuple(k for k, r in alquimia.RECEITAS.items() if r["produto"] == produto and k != receita)

    @staticmethod
    def _conhece(v: Visitante) -> int:
        """A maior raridade que a pessoa já teve, fez ou alcançou na classe. Só cresce: vender não faz esquecer.
        É o que impede uma lista de contar quais existem (o autor, 01/01/2027)."""
        vistas = [r for _, r in (*v.inventario, *v.casa["bau"])] + [str(o.get("raridade", "")) for o in (*v.obras, *v.frascos)]
        vistas += ["rara" if v.estrada.get("hibrido") else v.estrada["degrau"] if v.estrada else PRESETS[v.preset]["classe"]]      # sem estrada: já existia pronto
        vistas += [(v.estrada.get("oficio") or {}).get("degrau", "")]
        v.qualidade = max([v.qualidade, *(raridade_.indice(r) for r in set(vistas) if r in raridade_.RARIDADES), *v.serie["provas"].values()])
        return v.qualidade

    def _raridades_conhecidas(self, v: Visitante, a_vista: Iterable[str] = ()) -> list[str]:
        """Para escolher numa lista: as que a pessoa conhece (quem conhece uma conhece as de baixo) e, acima disso, só as que estão à vista dela agora."""
        ate, a_vista = self._conhece(v), set(a_vista)
        return [r for i, r in enumerate(raridade_.RARIDADES) if i <= ate or r in a_vista]

    def _ficha_da_receita(self, v: Visitante, receita: str) -> dict[str, Any]:
        """O que toda tela de ofício mostra de uma receita: o nível de maestria, o que ela pede e as chances do lote. Serve a qualquer ofício com série."""
        feita, da_forja = serie.prova(v.serie, receita), receita in minerio.CUSTO_DA_PECA
        pede = collections.Counter([minerio.MATERIAL] * minerio.custo(receita) if da_forja else [i["ingrediente"] for i in alquimia.RECEITAS[receita]["itens"]])
        tem = {m: sorted(raridade_.indice(r) for x, r in v.inventario if x == m and r in raridade_.RARIDADES) for m in pede}
        # a raridade do que cada peça gastaria, na ordem em que iniciar_lote tira da mochila: o mais simples primeiro
        gasta = [min(tem[m][n * q] for m, q in pede.items()) for n in range(min(serie.LOTE_MAXIMO, *(len(tem[m]) // q for m, q in pede.items())))]
        categoria, teto, irmas = self._categoria_da_serie(receita), raridade_.indice(self._teto(v)), self._irmas(receita)
        faixas: list[dict[str, Any]] = []
        for n in range(1, max(1, len(gasta)) + 1) if feita >= 0 else ():
            partes = serie.chances(v.serie, receita, categoria, gasta[:n] or [0], teto, irmas)
            if faixas and faixas[-1]["partes"] == partes:
                faixas[-1]["ate"] = n
            else:
                faixas.append({"ate": n, "partes": partes})
        return {"maestria": {"raridade": raridade_.RARIDADES[feita] if feita >= 0 else "", "dito": raridade_.NA_TELA[raridade_.RARIDADES[feita]] if feita >= 0 else "",
                             "nota": MAESTRIA_SEGUE if feita >= 0 else MAESTRIA_NENHUMA},
                "materiais": [{"id": m, "nome": descrever(m)["nome"], "pede": q, "tem": len(tem[m]), "onde": ONDE_SE_ACHA.get(m, "")} for m, q in pede.items()],
                "lote": {"da": len(gasta), "fechado": "" if feita >= 0 else LOTE_FECHADO,
                         "chances": [{"ate": f["ate"], "partes": [{"raridade": raridade_.RARIDADES[k], "dito": raridade_.NA_TELA[raridade_.RARIDADES[k]], "em_cem": p}
                                                                   for k, p in enumerate(f["partes"]) if p]} for f in faixas]}}

    def _fila_para_ver(self, v: Visitante) -> dict[str, Any]:
        dia = self.ciclo.dia
        serie.reancorar(v.serie, dia)
        return {"vagas": v.serie["vagas"], "dia": dia,
                "receitas": [{"id": k, "titulo": r["titulo"], "aberta": serie.prova(v.serie, k) >= 0,
                              "provada": raridade_.RARIDADES[serie.prova(v.serie, k)] if serie.prova(v.serie, k) >= 0 else None,
                              "ingredientes": [i["ingrediente"] for i in r["itens"]], "oficio": "alquimia", **self._ficha_da_receita(v, k)} for k, r in alquimia.RECEITAS.items()]
                           + [{"id": k, "titulo": RECEITAS[k]["titulo"], "aberta": serie.prova(v.serie, k) >= 0,
                               "provada": raridade_.RARIDADES[serie.prova(v.serie, k)] if serie.prova(v.serie, k) >= 0 else None,
                               "ingredientes": [minerio.MATERIAL] * minerio.custo(k), "oficio": "forja", **self._ficha_da_receita(v, k)} for k in minerio.CUSTO_DA_PECA],
                "fila": [{"posicao": n, "receita": j["receita"], "oficio": "alquimia" if j["receita"] in alquimia.RECEITAS else "forja", "titulo": (alquimia.RECEITAS.get(j["receita"]) or RECEITAS[j["receita"]])["titulo"], "pecas": j["pecas"], "prontas": serie.feitas(j, dia) - j["entregues"],
                          "retiradas": j["entregues"], "falta_dias": max(0, j["inicio"] + j["pecas"] * serie.DIAS_POR_PECA - dia)}
                         for n, j in enumerate(v.serie["fila"])]}

    def fila_de_producao(self, token: Any) -> dict[str, Any]:
        with self.trava:
            return self._fila_para_ver(self._visitante(token))

    def iniciar_lote(self, token: Any, receita: Any, pecas: Any) -> dict[str, Any]:
        """O material de cada peça sai da mochila agora (o mais simples primeiro) e volta inteiro se a pessoa cancelar."""
        with self.trava:
            v = self._visitante(token)
            if not _e_um(receita, alquimia.RECEITAS) and not _e_um(receita, minerio.CUSTO_DA_PECA):
                raise ErroDoServico("receita desconhecida")
            if not isinstance(pecas, int) or isinstance(pecas, bool) or not 1 <= pecas <= serie.LOTE_MAXIMO:
                raise ErroDoServico(f"um lote tem de 1 a {serie.LOTE_MAXIMO} peças")
            bolsa, gastos = list(v.inventario), []
            if receita in minerio.CUSTO_DA_PECA:                         # forja: ferro bruto da mochila, o mais simples primeiro
                try:
                    gastos = minerio.juntar(bolsa, receita, pecas, lambda r: raridade_.indice(r) if r in raridade_.RARIDADES else len(raridade_.RARIDADES))
                except minerio.ErroDoVeio as e:
                    raise ErroDoServico(str(e)) from None
            r = alquimia.RECEITAS.get(receita, {"itens": []})
            for _ in range(pecas if receita not in minerio.CUSTO_DA_PECA else 0):
                grupo = []
                for i in r["itens"]:
                    tem = [x for x in bolsa if x[0] == i["ingrediente"]]
                    if not tem:
                        raise ErroDoServico(f"faltam ingredientes para {pecas} peças: {descrever(i['ingrediente'])['nome']}")
                    d = min(tem, key=lambda x: raridade_.indice(x[1]) if x[1] in raridade_.RARIDADES else len(raridade_.RARIDADES))
                    bolsa.remove(d)
                    grupo.append(d)
                gastos.append(grupo)
            try:
                serie.iniciar(v.serie, receita, self._categoria_da_serie(receita), gastos, self.ciclo.dia,
                              secrets.randbits(32), raridade_.indice(self._teto(v)), self._irmas(receita))
            except serie.ErroDeSerie as e:
                raise ErroDoServico(str(e)) from None
            v.inventario[:] = bolsa                                     # só depois de o lote abrir
            return {**self._fila_para_ver(v), "jogador": self.perfil(token)}

    def _lote(self, v: Visitante, posicao: Any) -> dict[str, Any]:
        serie.reancorar(v.serie, self.ciclo.dia)
        if not isinstance(posicao, int) or isinstance(posicao, bool) or not 0 <= posicao < len(v.serie["fila"]):
            raise ErroDoServico("não há esse lote na fila")
        return v.serie["fila"][posicao]

    def retirar_lote(self, token: Any, posicao: Any) -> dict[str, Any]:
        """Passa para a mochila de frascos o que já ficou pronto. O que não couber espera na saída, sem prazo."""
        with self.trava:
            v = self._visitante(token)
            j = self._lote(v, posicao)
            da_forja = j["receita"] in minerio.CUSTO_DA_PECA
            espaco = OBRAS_DE_LOTE_MAX - sum(not o.get("entregue") for o in v.obras) if da_forja else FRASCOS_MAX - len(v.frascos)
            if serie.feitas(j, self.ciclo.dia) <= j["entregues"]:
                raise ErroDoServico("ainda não há peça pronta neste lote")
            if espaco <= 0:
                raise ErroDoServico("a lista de obras está cheia: entregue alguma em um pedido da Guilda; o que está pronto espera aqui" if da_forja
                                    else "a mochila de frascos está cheia: use ou venda algum à Guilda; o que está pronto espera aqui")
            if da_forja:
                saiu = serie.retirar(v.serie, j, self.ciclo.dia, espaco)
                for p in saiu:
                    obra = obras.completar({"id": _id_da_obra(v), "entregue": False, "receita": p["receita"], "titulo": RECEITAS[p["receita"]]["titulo"],
                                            "material": minerio.MATERIAL, "nota": p["nota"], "qualidade": oficio_qualidade(p["nota"]), "trincou": False,
                                            "autor": v.pid, "nascenca": secrets.randbits(32), "em_serie": True}, self._teto(v))
                    obra["raridade"] = p["raridade"]             # o lote já sorteou: a raridade é a do sorteio, nunca acima da classe
                    v.obras.append(obra)
                return {"retirados": len(saiu), "raridades": [p["raridade"] for p in saiu], "obras": [o["id"] for o in v.obras[len(v.obras) - len(saiu):]],
                        **self._fila_para_ver(v), "jogador": self.perfil(token)}
            r = alquimia.RECEITAS[j["receita"]]
            saiu = serie.retirar(v.serie, j, self.ciclo.dia, espaco)
            for p in saiu:
                v.frasco_seq += 1
                v.frascos.append({"id": v.frasco_seq, "receita": p["receita"], "produto": r["produto"], "titulo": r["titulo"],
                                  "nota": p["nota"], "qualidade": oficio_qualidade(p["nota"]), "queimou": False, "raridade": p["raridade"],
                                  "autor": v.pid, "nascenca": secrets.randbits(32), "em_serie": True})
            return {"retirados": len(saiu), "raridades": [p["raridade"] for p in saiu], **self._fila_para_ver(v), "jogador": self.perfil(token)}

    def cancelar_lote(self, token: Any, posicao: Any) -> dict[str, Any]:
        """O que já ficou pronto continua esperando a retirada; o material do resto volta inteiro para a mochila."""
        with self.trava:
            v = self._visitante(token)
            j = self._lote(v, posicao)
            if len(v.inventario) + sum(len(g) for g in j["itens"][serie.feitas(j, self.ciclo.dia):]) > CONSTITUICAO.bolsa_max:
                raise ErroDoServico("a mochila não comporta o material de volta: abra espaço primeiro (o lote continua na fila)")
            volta = serie.cancelar(v.serie, j, self.ciclo.dia)
            v.inventario.extend(volta)
            return {"devolvidos": len(volta), **self._fila_para_ver(v), "jogador": self.perfil(token)}

    def _luta(self, luta_id: Any, token: Any) -> Luta:
        l = self.lutas.get(luta_id) if isinstance(luta_id, str) else None
        if l is None or l.token != token:
            raise ErroDoServico("luta desconhecida", HTTPStatus.NOT_FOUND)
        return l

    def _retrato(self, l: Luta, ate: float) -> tuple[Any, list[dict[str, Any]]]:
        cb = self.visitantes[l.token].combatente
        log = traduzir(l.entradas, [cb], l.semente)
        res = reproduzir([cb], l.perigo, l.semente, log, patamar=l.patamar, ate=ate, ritmo=l.ritmo)
        return res, log

    def entradas(self, luta_id: str, token: str, novas: list[dict[str, Any]]) -> dict[str, Any]:
        with self.trava:
            l = self._luta(luta_id, token)
            if l.modo != "gestos":
                raise ErroDoServico("esta luta é do modo clássico: use /api/classico/entradas")
            if l.concluida:
                raise ErroDoServico("luta já concluída", HTTPStatus.CONFLICT)
            agora = min(LIMITE_DE_LUTA, self.relogio() - l.inicio)
            if not isinstance(novas, list):
                raise ErroDoServico("entradas malformadas")
            if len(l.entradas) + len(novas) > MAX_ENTRADAS:
                raise ErroDoServico("entradas demais")
            cb = self.visitantes[token].combatente
            anteriores = len(l.entradas)
            try:
                traduzidas = traduzir(novas, [cb], l.semente)          # recusa o que é impossível
                for a in traduzidas:
                    if a["t"] > agora + TOLERANCIA_FUTURO:
                        raise ErroDeProtocolo("ação do futuro")
                    if a["t"] < agora - TOLERANCIA_ATRASO:
                        raise ErroDeProtocolo("ação antiga demais")
                antes, _ = self._retrato(l, agora)
                l.entradas += novas
                res, log = self._retrato(l, agora)
            except (ErroDeProtocolo, ErroDeLuta) as e:
                del l.entradas[anteriores:]                            # nada do lote recusado fica
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            return self._snapshot(l, res, log, agora, traduzidas, sum(res.dano) - sum(antes.dano))

    def _snapshot(self, l: Luta, res: Any, log: list[dict[str, Any]], agora: float, traduzidas: list[dict[str, Any]], dano_do_lote: float) -> dict[str, Any]:
        vida_total = VIDA_DO_MONSTRO * poder_do_monstro(l.perigo, l.patamar) * l.ritmo.vida
        ataques = [{"t_impacto": a.t_impacto, "aviso": a.aviso, "lado": a.lado}
                   for a in agenda(l.perigo, l.semente, 1, ritmo=l.ritmo) if agora - 0.6 <= a.t_impacto <= agora + 2.0]
        recarga = {k.split(":", 1)[1]: round(max(0.0, v - agora), 2) for k, v in res.recarga.items() if v > agora}
        tr = [{k: v for k, v in a.items() if k != "tracado"} for a in traduzidas]
        licao = self._progresso(l, res, log, agora) if l.licao else None
        return {"t": round(agora, 3), "encerrada": bool(res.encerrada or res.venceu or (licao and licao["cumprida"])),
                "licao": licao, "desfechos": [{"t": t, "r": d} for t, d in res.desfechos[-4:]],
                "venceu": res.venceu, "monstro": {"vida": round(res.vida_do_monstro / vida_total, 4)},
                "jogador": {"hp": round(res.hp[0], 1), "hp_max": HP_DO_JOGADOR, "folego": round(res.folego[0], 1),
                            "calor": round(res.calor_restante[0], 1), "recarga": recarga,
                            "caido": 0 in res.derrubados},
                "ataques": ataques, "fraco_x": round(ponto_fraco(agora, l.semente), 4),
                "dano": round(sum(res.dano), 1), "dano_do_lote": round(dano_do_lote, 1),
                "falhas_de_gesto": res.falhas_de_gesto, "traduzidas": tr}

    def concluir(self, luta_id: str, token: str) -> dict[str, Any]:
        with self.trava:
            l = self._luta(luta_id, token)
            if l.concluida:
                raise ErroDoServico("luta já concluída", HTTPStatus.CONFLICT)
            agora = min(LIMITE_DE_LUTA, self.relogio() - l.inicio)
            if l.modo == "classico":
                return self._concluir_classico(l, agora)
            res, log = self._retrato(l, agora)
            prog = self._progresso(l, res, log, agora) if l.licao else None
            if not (res.encerrada or res.venceu or (prog and prog["cumprida"])):
                raise ErroDoServico("a luta ainda não terminou", HTTPStatus.CONFLICT)
            l.concluida = True
            v = self.visitantes[token]
            if prog is not None:                       # treino: aprende-se, não se ganha nada
                if prog["cumprida"]:
                    v.licoes.add(l.licao)
                del self.lutas[l.id]
                return {"treino": True, "cumprida": prog["cumprida"], "licao": self._info_licao(l.licao),
                        "tempo": round(res.tempo, 2), "jogador": self.perfil(token)}
            v.combatente.calor = max(0.0, res.calor_restante[0])
            out: dict[str, Any] = {"venceu": res.venceu, "tempo": round(res.tempo, 2), "dano": round(sum(res.dano), 1),
                                   "habilidades_usadas": [{"id": h, "precisao": round(p, 2)} for _, h, p in res.habilidades_usadas],
                                   "falhas_de_gesto": res.falhas_de_gesto, "acoes": len(log)}
            return self._recompensar(l, v, res.venceu, out)

    def _recompensar(self, l: Luta, v: Visitante, venceu: bool, out: dict[str, Any]) -> dict[str, Any]:
            if venceu:
                rng = random.Random(l.semente ^ 0x5EED)
                drops = rolar_drops(l.monstro, 10.0, rng)
                xp = xp_de_abate(l.perigo, l.patamar, v.combatente.poder, l.chefe)
                v.xp += xp
                v.vitorias += 1
                drops, _ = casebre.recolher(v.inventario, drops)
                if not l.errante:
                    try:
                        self.ciclo.aberto.abater(l.monstro.id)      # o mundo sente: um monstro a menos
                    except ValueError:
                        pass
                out.update({"drops": [{"material": m, "raridade": r} for m, r in drops], "xp": round(xp, 1)})
            else:
                v.derrotas += 1
                out.update({"drops": [], "xp": 0.0})
            out["jogador"] = self.perfil(v.token)
            del self.lutas[l.id]
            return out

    # --- zona viva compartilhada (várias criaturas, vários jogadores; cliente Unity) ------------------
    # Uma simulação por zona, com o relógio próprio; cada visitante entra com uma sessão (zid) que guarda o
    # deslocamento entre o relógio dele (t das entradas, a partir da entrada) e o da zona.
    def _porta_da_masmorra(self, token: str, antes: Optional[dict[str, Any]]) -> str:
        """Em que masmorra esta pessoa entra: a do grupo, ou uma só dela. Entra quem está na boca, ou quem o grupo já espera lá."""
        gid = self.grupo_de_token.get(token)
        chave = f"dungeon:{gid or token}"
        if chave in self.zonas_compartilhadas:
            return chave
        j = self.zonas_compartilhadas[antes["zona"]]["viva"].jogadores.get(antes["pid"]) if antes else None
        if antes is None or antes["lugar"] != "campo_aberto" or j is None or math.dist(j.pos, masmorra.BOCA) > 8.0:
            raise ErroDoServico("a entrada fica no Campo Aberto, a leste da vila")
        return chave

    def _zona_compartilhada(self, chave: str, zona: str) -> dict[str, Any]:
        zc = self.zonas_compartilhadas.get(chave)
        if zc is not None:
            return zc
        ab = self.ciclo.aberto
        zc = {"inicio": self.relogio()}

        def ocupados() -> dict[str, int]:
            cont: dict[str, int] = {}
            z = zc.get("viva")
            if z is not None:
                for c in z.criaturas:
                    if c.viva and not c.errante and c.monstro is not None:
                        cont[c.monstro.id] = cont.get(c.monstro.id, 0) + 1
            return cont

        def escolher(regiao: str = ""):
            usados = ocupados()
            todos = list(monstros_da_zona(zona, False))
            livres = [m for m in todos if ab.disponivel(m.id) - usados.get(m.id, 0) >= 1]
            nativo = next((m for r in mapa.REGIOES.get(chave, ()) if r.id == regiao for m in todos if m.id == r.nativo), None)
            if nativo is not None and self.rng.random() < CHANCE_DO_NATIVO:
                # o bicho do lugar vem primeiro; se o território se esgotou, passa um de fora, que não conta nele
                errante, m = nativo not in livres, nativo
            else:
                errante, m = not livres, self.rng.choice(livres or todos)
            pat = m.patamar * (self.conselho.campo(regiao)["dificuldade"] if regiao else 1.0)
            nivel = ab.mutacao.get(zona, 0)
            if nivel:
                pat *= 1.0 + nivel * CONSTITUICAO.mutacao_fator_comuns
            return m, pat, errante

        def ao_abater(c, pids: list[str]) -> dict[str, dict[str, Any]]:
            out: dict[str, dict[str, Any]] = {}
            subiram: list[tuple[Visitante, float]] = []
            for pid in pids:                  # cada participante: o seu XP e o seu saque
                token = self.pids.get(pid)
                v = self.visitantes.get(token) if token else None
                if v is None:
                    continue
                rng = random.Random(self.rng.randrange(1, 2 ** 31))
                drops = rolar_drops(c.monstro, 10.0, rng)
                xp = xp_de_abate(c.monstro.perigo, c.patamar, v.combatente.poder, False)
                v.xp += xp
                v.vitorias += 1
                tinha, trocados = len(v.inventario), []
                drops, ficou = casebre.recolher(v.inventario, drops, trocados=trocados)
                if trocados:                                     # o que já era da pessoa saiu: isso se diz sempre, com nome, e numa fala só
                    zc["viva"]._ev("bolsa_cheia", para=pid, trocou=True,
                                   texto=" ".join(BOLSA_TROCOU.format(saiu=descrever(a[0])["nome"], entrou=descrever(b[0])["nome"]) for a, b in trocados))
                elif ficou:
                    zc["viva"]._ev("bolsa_cheia", para=pid, texto=BOLSA_CHEIA)
                self._bolsa_enchendo(v, tinha, zc["viva"])
                if zona == "campo_aberto" and pid in zc["viva"].jogadores:
                    jornada.abateu(v.jornada, c.regiao, c.monstro.id)
                    self._notar(v, "abate", c.regiao or mapa.onde(zc["viva"].jogadores[pid].pos))      # o campo é o do bicho, mesmo que a luta tenha corrido para longe
                    if pids == [pid] and grupo_de(pid) is None:
                        self.observatorio.notar_luta(v.observa, v.pid, c.regiao, False, estrada.rotulo(v.estrada, v.preset), c.monstro.id)
                for ses in self.zonas_vivas.values():
                    if ses["token"] == token:
                        ses["abates"] += 1
                if zona == "campo_aberto" and c.monstro.id == "lobo_cinzento" and (lamina := self._na_mao(v)) is not None and lamina["autor"] == v.pid:
                    jornada.viver(v.jornada, "lobo")
                out[pid] = {"dito": dito_do_abate(c.monstro.id, c.monstro.nome, drops, v.vitorias), "xp": round(xp, 1), "drops": [{"material": m, "raridade": r} for m, r in drops],
                            "contratos": self._progresso_de_caca(v, zona, c.monstro.id)}
                self._a_lamina_viu(v, "abates", zc["viva"])
                estrada.contar(v.estrada, "abates")
                if (minha := self._na_mao(v)) is not None and minha["autor"] == v.pid:
                    estrada.contar(v.estrada, "abates_com_a_sua")
                subiram.append((v, xp))
                if any(o != pid and grupo_de(pid) is not None and grupo_de(o) == grupo_de(pid) for o in pids):
                    self._a_lamina_viu(v, "juntos", zc["viva"])
            if not c.errante:
                try:
                    ab.abater(c.monstro.id)        # o mundo sente: um monstro a menos (uma vez, não por participante)
                except ValueError:
                    pass
            for v, xp in subiram:
                self._viver(v, xp)
            return out

        def ao_cair(pid: str) -> None:
            v = self.visitantes.get(self.pids.get(pid, ""))
            if v is not None and zona == "campo_aberto" and pid in zc["viva"].jogadores and zc["viva"].jogadores[pid].derrubado_por == cinzal.ID:
                return                                           # cair diante da loba não custa nada: nem o fio da lâmina
            if v is not None:
                v.derrotas += 1
                lamina = self._na_mao(v)
                if lamina is not None and lamina["durabilidade"] > 0 and not v.companheiro:        # a peça emprestada volta como foi
                    dele = v.combatente.heranca and lamina["autor"] == v.pid
                    obras.desgastar(lamina, parte=0.5 if dele and "mao_de_ferreiro" in v.combatente.heranca else 1.0)
                    self._pesar_a_arma(v)
                    zc["viva"]._ev("desgaste", para=pid, texto=LAMINA_CAIU.replace("{nome}", lamina["nome"]))
                if zona == "campo_aberto" and pid in zc["viva"].jogadores:
                    quem = zc["viva"].criatura(zc["viva"].jogadores[pid].derrubado_por)
                    self._notar(v, "queda", quem.regiao if quem is not None and quem.regiao else mapa.onde(zc["viva"].jogadores[pid].pos))
                    if quem is not None and quem.participantes <= {pid} and grupo_de(pid) is None:
                        self.observatorio.notar_luta(v.observa, v.pid, quem.regiao, True, estrada.rotulo(v.estrada, v.preset), quem.monstro.id)

        def grupo_de(pid: str) -> Optional[str]:
            return self.grupo_de_token.get(self.pids.get(pid, ""))

        def ao_vencer(pids: list[str], em_paz: bool) -> dict[str, dict[str, Any]]:
            texto = MASMORRA_EM_PAZ if em_paz else self.rng.choice(MASMORRA_VENCIDA)
            rei = zc["viva"].criatura(masmorra.REI)
            ganhos = ao_abater(rei, pids) if em_paz else {}        # vencido na luta, o abate já rendeu
            for pid in pids:
                v = self.visitantes.get(self.pids.get(pid, ""))
                if v is not None:
                    qual = "dungeon_em_paz" if em_paz else "dungeon"
                    v.conquistas[qual] = v.conquistas.get(qual, 0) + 1
                    if not v.companheiro and self._ganhar_uma_vez(v, "pedra_da_conta"):
                        zc["viva"]._ev("unico", para=pid, momento="presente", texto=REI_DEIXOU_A_PEDRA, nome=COMPLEMENTO_NOME["pedra_da_conta"], faz=COMPLEMENTO_FAZ["pedra_da_conta"])
            self._registrar_evento("conquista", NOTICIA_EM_PAZ if em_paz else NOTICIA_VENCIDA)
            return {pid: {"texto": texto, **ganhos.get(pid, {})} for pid in zc["viva"].jogadores}

        if zona == "dungeon":
            zc["viva"] = masmorra.Masmorra(self.rng.randrange(1, 2 ** 31), ao_abater, ao_cair, grupo_de, ao_vencer)
            if self.deposito_de_teste and not (self.banco is not None and self.banco.oficial):
                zc["viva"].medida_de_teste = 0.1                  # entra na conta no primeiro golpe de cada bicho (_crescer)

            def ao_dizer(quando: str) -> None:
                """O que acontece lá dentro dá à dupla motivo para falar. Quem os chamou ouve; e se perderam, eles dizem por quê."""
                aqui = [self.visitantes[t] for t in (self.pids.get(p, "") for p in zc["viva"].jogadores) if t in self.visitantes]
                for v in [x for x in aqui if not x.companheiro]:
                    for o in [x for x in aqui if x.da_porta and self._mesmo_grupo(v, x)]:
                        qual = quando if quando != "perdeu" else "perdeu_armada" if self._na_mao(o) is not None else "perdeu_estrada"
                        self._falar(v, o, qual, 0.2 if quando == "tochas" else 3.0, 1.3 if quando == "tochas" else dupla.ENTRE_FALAS)

            zc["viva"].ao_dizer = ao_dizer
        elif zona == "fundo":
            zc["viva"] = self._salao(ao_cair, grupo_de)
        else:
            zc["viva"] = zv.ZonaViva(zona, self.rng.randrange(1, 2 ** 31), escolher, ao_abater, ao_cair, grupo_de,
                                     terreno.da_zona(chave), tuple((r.id, r.centro, r.raio) for r in mapa.REGIOES.get(chave, ())),
                                     CONSTITUICAO.campo_criaturas_max, lambda rid: self.conselho.campo(rid)["criaturas"], vazia_sem_regiao=chave != zona,
                                     vida_do_campo=mapa.VIDA_DO_CAMPO)       # o ladrilho tem o chão e os campos dele

        def ao_levantar(pid: str) -> None:
            v = self.visitantes.get(self.pids.get(pid, ""))
            if v is not None:
                self._a_lamina_viu(v, "levantou", zc["viva"])
                divida_.anotar(v.divida, "levantou")

        zc["viva"].ao_levantar = ao_levantar

        def com_quem(pid: str) -> Optional[str]:
            v = self.visitantes.get(self.pids.get(pid, ""))
            return v.palavra or None if v is not None else None

        zc["viva"].palavra_de = com_quem

        def ao_acontecer(tipo: str, k: dict[str, Any]) -> None:
            """O que uma classe vive vira conta. A pessoa não vê a conta, nem sabe que ela existe."""
            quem = k.get("por") if tipo == "curou" else k.get("jogador") if tipo in ("interrompeu", "segurou", "transbordou", "arte") else None
            v = self.visitantes.get(self.pids.get(quem, "")) if quem else None
            if v is not None and v.estrada and v.estrada["degrau"] != "aprendiz":
                estrada.contar(v.estrada, f"arte:{k['id']}" if tipo == "arte" else tipo)

        zc["viva"].ao_acontecer = ao_acontecer

        def ao_reparar(pid: str, raio: float, quanto: float) -> int:
            """As lâminas de quem pede e do grupo dele, ali perto. Com `quanto` 0, só conta as que precisam."""
            js, feitas = zc["viva"].jogadores, 0
            for o in js.values():
                if o.pid != pid and (grupo_de(pid) is None or grupo_de(o.pid) != grupo_de(pid) or math.dist(o.pos, js[pid].pos) > raio):
                    continue
                dono = self.visitantes.get(self.pids.get(o.pid, ""))
                lamina = self._na_mao(dono) if dono is not None else None
                if lamina is not None and obras.reparar(lamina, o.pid, quanto):
                    feitas += 1
                    if quanto:
                        self._pesar_a_arma(dono)
            return feitas

        zc["viva"].ao_reparar = ao_reparar
        if zona == "campo_aberto":
            def ao_poupar(pid: str) -> None:
                v = self.visitantes.get(self.pids.get(pid, ""))
                if v is not None:
                    estrada.contar(v.estrada, "poupou")

            def ao_usar(j: zv.Jogador, oque: str) -> Optional[str]:
                if oque in cinzal.ACOES:
                    cena = next((s["cinzal"] for s in self.zonas_vivas.values() if s["pid"] == j.pid and s.get("cinzal")), None)
                    return cena.usar(zc["viva"], j, oque) if cena else "não há nada assim aqui"
                enc = next((s["encontro"] for s in self.zonas_vivas.values() if s["pid"] == j.pid and s.get("encontro")), None)
                return enc.usar(zc["viva"], j, oque, self.ciclo.dia) if enc else "não há nada assim aqui"

            zc["viva"].fogem, zc["viva"].ao_poupar, zc["viva"].ao_usar = True, ao_poupar, ao_usar

            t_ = ladrilhos.ladrilho_da_zona(chave) or andar.ORIGEM
            zc["viva"].fogos = (*(f.pos for f in andar.fornalhas_de(t_)), *((jornada.OFICINA,) if t_ == andar.ORIGEM else ()))        # de onde um mago tira calor: as fornalhas do ladrilho

            def ao_chegar(destino: str, carga: float, pids: list[str]) -> None:
                for pid in pids:
                    v = self.visitantes.get(self.pids.get(pid, ""))
                    if v is not None:
                        paga = round(PAGA_DA_CARAVANA * (0.4 + 0.6 * carga))
                        v.moedas += paga
                        self._notar(v, "caravana", "acompanhou")
                        if destino == "vila":
                            divida_.anotar(v.divida, "acompanhou")
                        zc["viva"]._ev("caravana", para=pid, momento="pagamento", moedas=paga, texto="", destino=destino)
                if destino == "vila" and pids and self._ferro_da_estrada != self.ciclo.dia:
                    self._ferro_da_estrada = self.ciclo.dia          # no máximo uma vez por dia do mundo
                    self.ciclo.mundo.aplicar_rendimento({"recurso": "ferro", "quantidade": round(FERRO_DA_CARAVANA * carga, 1)})
                    self._registrar_evento("caravana", NOTICIA_CARAVANA_FERRO)
                    g = self._do_guardiao
                    if g["estado"] == guardiao.PARADA and "ferro" not in g["feitos"]:
                        g["ferro"] += 1                              # parte dele vai para a corrente da pedreira
                        self._trocou_com_o_mundo()                   # quem acompanhou já foi pago: a ajuda dele não pode sumir. No máximo uma vez por dia do mundo
                        for pid in pids:
                            guardiao.ajudar(g, pid)
                        self._olhar_a_pedreira()

            def ao_perder(destino: str, pids: list[str]) -> None:
                for pid in pids:
                    self._notar(self.visitantes.get(self.pids.get(pid, "")), "caravana", "perdeu")
                if destino == "vila" and not pids and self._perda_da_estrada != self.ciclo.dia:
                    self._perda_da_estrada = self.ciclo.dia
                    self._registrar_evento("caravana", NOTICIA_CARAVANA_PERDIDA)

            if chave == zona:                  # a caravana é uma só, a do ladrilho de origem
                zc["caravana"] = caravana.Caravana(self.rng.randrange(1, 2 ** 31), ao_chegar, ao_perder)
                zc["risca"] = zc["viva"].unico = self._por_o_risca_chao(zc)
                zc["caravana"].do_dia = self._o_que_dizem_do_risca

                def ao_passar(viva: zv.ZonaViva) -> None:
                    zc["caravana"].passar(viva)
                    zc["risca"].passar(viva)

                zc["viva"].ao_passar = ao_passar
            for c in zc["viva"].criaturas:
                if c.viva:
                    c.foge = 0.0 < c.monstro.perigo <= 0.35 and zc["viva"].rng_do_medo.random() < zv.CHANCE_DE_FUGIR
        self.zonas_compartilhadas[chave] = zc
        return zc

    # --- o Risca-Chão (risca_chao.py) ------------------------------------------------------------------------
    def _dele(self, v: Visitante) -> dict[str, Any]:
        d = v.unicos.setdefault(risca_chao.MONSTRO, risca_chao.nova())
        for k, x in risca_chao.nova().items():
            d.setdefault(k, x)
        return d

    def _risca_caiu(self) -> Optional[int]:
        """Em que lugar ele caiu, se já caiu."""
        caido = self.ciclo.mundo.unicos_caidos.get(risca_chao.MONSTRO)
        return None if caido is None else min(max(0, int(caido.get("lugar", 0))), len(risca_chao.LUGARES) - 1)

    def _perto_do_risca(self, viva: zv.ZonaViva) -> Optional[tuple[float, float]]:
        """Um ponto de chão livre a 75 m dele, de onde se vai andando até lá."""
        x, z = self.paradeiro.onde
        for k in range(24):
            p = (round(x + 75.0 * math.cos(math.pi + k * math.pi / 12), 2), round(z + 75.0 * math.sin(math.pi + k * math.pi / 12), 2))
            if viva.terreno is None or viva.terreno.livre(p) and viva.terreno.reta(p, (x, z)):
                return p
        return None

    def _tem_a_marca(self, v: Visitante) -> bool:
        return self._risca_caiu() is None and bool((v.unicos.get(risca_chao.MONSTRO) or {}).get("marca"))

    @staticmethod
    def _ganhar_uma_vez(v: Visitante, material: str) -> bool:
        """O que só se ganha uma vez na vida entra mesmo com a bolsa cheia. Falso se ela já ganhou."""
        ja = v.unicos.setdefault("ganhou", [])
        if material in ja:
            return False
        ja.append(material)
        v.inventario.append((material, obras.COMPLEMENTO_RARIDADE.get(material, "incomum")))
        return True

    def _por_o_risca_chao(self, zc: dict[str, Any]) -> risca_chao.RiscaChao:
        def de(pid: str) -> Optional[Visitante]:
            v = self.visitantes.get(self.pids.get(pid, ""))
            return v if v is not None and not v.companheiro else None

        def dela(pid: str) -> Optional[dict[str, Any]]:
            return None if (v := de(pid)) is None else self._dele(v)

        def ao_perder(pid: str) -> None:
            """A primeira derrota ensina: experiência, uma vez só, e a marca."""
            if (v := de(pid)) is None:
                return
            zc["viva"]._ev("unico", para=pid, momento="marca", texto=RISCA_ACORDOU, **MARCA_DO_RISCO)
            xp = risca_chao.ENSINA * xp_de_abate(risca_chao.PERIGO, risca_chao.PATAMAR, v.combatente.poder, False)
            v.xp += xp
            self._viver(v, xp)

        def ao_vencer(pids: list[str]) -> None:
            self.ciclo.mundo.unicos_caidos[risca_chao.MONSTRO] = {"dia": self.ciclo.dia, "lugar": self.paradeiro.lugar, "quem": list(pids)}
            self._trocou_com_o_mundo(ja=True)                        # é uma vez só: uma queda do servidor não pode dar outra
            self._registrar_evento("conquista", NOTICIA_RISCA_CAIU)
            for pid in pids:
                if (v := de(pid)) is None:
                    continue
                self._dele(v)["venceu"] = True
                v.conquistas[risca_chao.MONSTRO] = 1
                self._ganhar_uma_vez(v, "lasca_da_lamina")
                zc["viva"]._ev("unico", para=pid, momento="venceu", texto=RISCA_VENCIDO, nome=COMPLEMENTO_NOME["lasca_da_lamina"], faz=COMPLEMENTO_FAZ["lasca_da_lamina"], sabe=RISCA_SABE, falta=RISCA_FALTA)
                xp = 4 * risca_chao.ENSINA * xp_de_abate(risca_chao.PERIGO, risca_chao.PATAMAR, v.combatente.poder, True)
                v.xp += xp
                self._viver(v, xp)

        return risca_chao.RiscaChao(self.paradeiro, dela, self._risca_caiu, ao_perder, ao_vencer, facil=self.risca_facil and not (self.banco is not None and self.banco.oficial))

    def _o_que_dizem_do_risca(self) -> tuple[str, ...]:
        """Os carregadores falam dele enquanto ele anda por aí."""
        return () if self._risca_caiu() is not None else (CARAVANA_E_O_RISCA, CARAVANA_OUVIU_O_RISCA.replace("{onde}", self.paradeiro.dito))

    def na_mestra_o_risca(self, token: Any, unguento: Any = False) -> dict[str, Any]:
        """Perguntar à Mestra pelo Risca-Chão, ou pedir que ela tire a marca dele. Devolve o quadro, com a fala dela no lugar da do dia."""
        with self.trava:
            v = self._visitante(token)
            ses = next((z for z in self.zonas_vivas.values() if z["token"] == token and z["lugar"] == "campo_aberto"), None)
            if ses is None or math.dist(self.zonas_compartilhadas[ses["zona"]]["viva"].jogadores[v.pid].pos, jornada.MESTRA) > jornada.PERTO_DA_MESTRA:
                raise ErroDoServico("a Mestra da Guilda fica na vila")
            fala = MESTRA_E_O_RISCA if self._risca_caiu() is None else MESTRA_E_O_RISCA_CAIDO
            if unguento is True:
                if not self._tem_a_marca(v):
                    raise ErroDoServico("você não tem marca nenhuma para tirar")
                usa = [next((i for i in v.inventario if i[0] == m), None) for m in risca_chao.UNGUENTO]
                if None in usa:
                    raise ErroDoServico("falta " + " e ".join(descrever(m)["nome"] for m, i in zip(risca_chao.UNGUENTO, usa) if i is None))
                for i in usa:
                    v.inventario.remove(i)
                self._dele(v)["marca"] = False
                fala = MESTRA_TIRA_A_MARCA
            return {**self.quadro_da_guilda(token), "fala": fala, "jogador": self._perfil(v)}

    def _agora_da_zona(self, zc: dict[str, Any]) -> float:
        return self.relogio() - zc["inicio"]

    def entrar_na_zona(self, token: str, zona: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not _e_um(zona, (*ZONAS, "fundo")):
                raise ErroDoServico("zona desconhecida")
            antes = next((z for z in self.zonas_vivas.values() if z["token"] == token), None)
            if self.atalho_de_teste and "pedreira" not in v.fornalhas:
                v.fornalhas.append("pedreira")
            lugar, chave = zona, zona
            if zona == "dungeon":
                chave = self._porta_da_masmorra(token, antes)
            elif zona == "fundo":
                chave = self._porta_do_fundo(token, antes)
            volta = {"dungeon": masmorra.DIANTE_DA_BOCA, "fundo": guardiao.DIANTE}.get(antes["lugar"]) if antes is not None and zona == "campo_aberto" else None
            por_vontade = antes is not None and antes["lugar"] in dupla.DENTRO and self.relogio() - antes["contato"] <= dupla.SILENCIO
            for k in [k for k, z in self.zonas_vivas.items() if z["token"] == token]:
                self._fechar_zona(k)
            if por_vontade or lugar in dupla.DENTRO:
                self._sumiu_la.pop(token, None)
            elif token in self._sumiu_la:
                self._chamar_de_volta(v)
            zc = self._zona_compartilhada(chave, lugar)
            viva: zv.ZonaViva = zc["viva"]
            viva.avancar(self._agora_da_zona(zc))
            desde_min = viva._prox_evento - 1         # o histórico de antes da chegada não é reenviado
            try:
                viva.entrar(v.pid, v.combatente, v.apelido, ritmo_do_aprendiz(v.vitorias + v.derrotas))
            except ValueError as e:
                raise ErroDoServico(str(e), HTTPStatus.SERVICE_UNAVAILABLE)
            if antes is None and zona == "campo_aberto" and self.risca_perto and not v.companheiro and not (self.banco is not None and self.banco.oficial):
                volta = self._perto_do_risca(viva)
            if volta:
                viva.jogadores[v.pid].pos = viva.jogadores[v.pid].desejado = volta
            self._mostrar_arma(v)
            zid = secrets.token_hex(6)
            agora = self.relogio()
            sessao = {"id": zid, "token": token, "zona": chave, "lugar": lugar, "pid": v.pid, "inicio": agora,
                      "offset": agora - zc["inicio"], "contato": agora, "abates": 0,
                      "desde_min": desde_min,
                      "encontro": divida_.Encontro(v.divida, self.ano_da_divida, self._saldou) if lugar == "campo_aberto" else None,
                      "cinzal": cinzal.Encontro(v.jornada, self._decidiu_no_cinzal) if lugar == "campo_aberto" else None}
            self.zonas_vivas[zid] = sessao
            self._varrer()
            return {"zona_viva": zid, "zona": zona, "nome": NOMES.get(zona, zona), "id": v.pid, "apelido": v.apelido,
                    "barra": classico.barra_de_habilidades(v.combatente, viva._sempre_velha),
                    "regras": {**classico.regras_publicas(), "ponto_de_renascer": list(viva.ponto_de_renascer),
                               "coleira": zv.COLEIRA, "renascimento": zv.RENASCIMENTO,
                               "golpe_pesado": zv.TEMPO_DO_GOLPE_PESADO, "interrompem": list(zv.INTERROMPEM),
                               "renascer_sozinho": zv.RENASCER_SOZINHO, "caido_max": zv.CAIDO_MAX, "boca": list(masmorra.BOCA) if lugar == "campo_aberto" else [],
                               "regioes": mapa.publicas(lugar), "fornalhas": self._fornalhas(v) if lugar == "campo_aberto" else [],          # quem entra, entra pelo vale
                               "veios": self._veios() if lugar == "campo_aberto" else [],
                               "informante": list(informante.POSTO) if lugar == "campo_aberto" else [],
                               "pedreira": {"pos": list(guardiao.PEDREIRA), "aberta": self._do_guardiao["estado"] in (guardiao.ACORDADO, guardiao.VENCIDO)} if lugar == "campo_aberto" else {},
                               "soleira": list(andar.SOLEIRA) if lugar == "campo_aberto" else [],
                               "tempo_de_reanimar": zv.TEMPO_DE_REANIMAR, "alcance_de_reanimar": zv.ALCANCE_DE_REANIMAR},
                    **({"planta": masmorra.planta_publica()} if lugar == "dungeon" else {"planta": silencio.planta_publica()} if lugar == "fundo" else {}),
                    "retrato": self._retrato_da_sessao(sessao, 0)}

    def _saldou(self, pid: str, como: str) -> str:
        """A conta com o Cavaleiro se fechou. Na paz, o primeiro muda o mundo; os outros vivem a lembrança."""
        v = self.visitantes[self.pids[pid]]
        feito = {"paz": "divida_em_paz", "venceu": "divida_na_espada"}.get(como)
        if feito is None:
            return ""
        v.conquistas[feito] = v.conquistas.get(feito, 0) + 1
        if como != "paz":
            return ""
        desfeitos = self.ciclo.mundo.juramentos_desfeitos
        primeiro = "divida" not in desfeitos
        if primeiro:
            desfeitos["divida"] = self.ciclo.dia
            self._trocou_com_o_mundo(ja=True)                        # sem isto, uma queda faria um segundo "primeiro", com outra espada única
            self._registrar_evento("juramento", NOTICIA_DIVIDA)
        if primeiro or v.conquistas[feito] == 1:
            obra = {"id": _id_da_obra(v), "entregue": False, "receita": "espada_curta", "titulo": "Espada do Cavaleiro", "material": "aco",
                    "nota": 88 if primeiro else 70, "qualidade": "Obra-prima" if primeiro else "Excelente", "trincou": False, "autor": "cavaleiro",
                    "nascenca": secrets.randbits(32), "nome": ESPADA_DO_CAVALEIRO if primeiro else LEMBRANCA_DO_CAVALEIRO,
                    "raridade": "epica" if primeiro else "incomum", "palavras": ["ANDRO"]}
            v.obras.append(obras.completar(obra, self._teto(v)))
        return CAVALEIRO_PRIMEIRA if primeiro else CAVALEIRO_ECO

    # --- a palavra entre jogadores: só existe num mundo em que a dívida foi paga ------------------------------
    def _laco(self, v: Visitante, o: Visitante) -> str:
        if v.palavra == o.pid:
            return "dada"
        if self.palavras_pedidas.get(v.token) == o.token:
            return "pedida"
        return "recebida" if self.palavras_pedidas.get(o.token) == v.token else ""

    def dar_palavra(self, token: Any, pid: Any) -> dict[str, Any]:
        """Os dois precisam querer. Cada pessoa só tem uma palavra para dar."""
        with self.trava:
            v = self._visitante(token)
            o = self.visitantes.get(self.pids.get(pid, "")) if isinstance(pid, str) else None
            if "divida" not in self.ciclo.mundo.juramentos_desfeitos:
                raise ErroDoServico("palavra, hoje, é só palavra")
            if o is None or o is v or self.grupo_de_token.get(token) is None or self.grupo_de_token.get(o.token) != self.grupo_de_token[token]:
                raise ErroDoServico("só se dá a palavra a alguém do grupo")
            if v.palavra or o.palavra:
                raise ErroDoServico("a sua palavra já está dada" if v.palavra else f"{o.apelido} já deu a palavra a alguém")
            for q, nome in ((v, "você quebrou"), (o, f"{o.apelido} quebrou")):
                if self.ciclo.dia < q.sem_palavra_ate:
                    raise ErroDoServico(f"{nome} uma palavra há pouco tempo. Ninguém aceita outra ainda")
            if self.palavras_pedidas.get(o.token) == token:
                del self.palavras_pedidas[o.token]
                self.palavras_pedidas.pop(token, None)
                v.palavra, o.palavra = o.pid, v.pid
                self._avisar(v, "palavra", momento="dada", com=o.apelido, texto=PALAVRA_DADA)
                self._avisar(o, "palavra", momento="dada", com=v.apelido, texto=PALAVRA_DADA)
            else:
                self.palavras_pedidas[token] = o.token
                self._avisar(o, "palavra", momento="recebida", com=v.apelido, texto="")
            return self.grupo(token)

    def _avisar(self, v: Visitante, tipo: str, **k: Any) -> None:
        for zc in self.zonas_compartilhadas.values():
            if v.pid in zc["viva"].jogadores:
                zc["viva"]._ev(tipo, para=v.pid, **k)

    def _quebrar_palavra(self, v: Visitante) -> None:
        """Deixou para trás, caído, quem tinha a sua palavra. Quem ficou não perde nada."""
        o = self.visitantes.get(self.pids.get(v.palavra, ""))
        v.palavra, v.sem_palavra_ate = "", self.ciclo.dia + DIAS_SEM_PALAVRA
        for q, com in ((v, o), (o, v)):
            if q is not None:
                q.palavra = ""
                self._avisar(q, "palavra", momento="quebrada", com=com.apelido if com else "", texto=PALAVRA_QUEBRADA)

    def _soltar_palavra(self, v: Visitante) -> None:
        """O grupo acabou sem ninguém caído: a palavra se devolve, sem mancha."""
        o = self.visitantes.get(self.pids.get(v.palavra, ""))
        v.palavra = ""
        if o is not None:
            o.palavra = ""

    def _conferir_palavra(self, token: str) -> None:
        """Esta pessoa vai embora (da zona ou do grupo). Se quem tem a palavra dela está caído ali, é abandono."""
        v = self.visitantes.get(token)
        if v is None or not v.palavra:
            return
        for zc in self.zonas_compartilhadas.values():
            viva = zc["viva"]
            eu, ela = viva.jogadores.get(v.pid), viva.jogadores.get(v.palavra)
            if eu is not None and ela is not None and ela.caido(viva.t) and not eu.caido(viva.t):
                return self._quebrar_palavra(v)

    def _retrato_da_sessao(self, ses: dict[str, Any], desde: int) -> dict[str, Any]:
        """O retrato da zona no relógio do cliente (t a partir da entrada dele)."""
        viva: zv.ZonaViva = self.zonas_compartilhadas[ses["zona"]]["viva"]
        off = ses["offset"]
        evoff = ses.get("ev_off", 0)               # depois de atravessar para outra zona, os números dos eventos seguem os que o cliente já viu
        r = viva.retrato(ses["pid"], max(desde - evoff, ses["desde_min"]))

        def rel(x: float) -> float:
            return round(x - off, 3)

        r["t"] = rel(r["t"])
        cj = r["jogador"]["conjurando"]
        if cj["id"]:
            cj["inicio"], cj["fim"] = rel(cj["inicio"]), rel(cj["fim"])
        eventos = []
        for e in r["eventos"]:
            e = {k: x for k, x in e.items() if k not in ("para", "fora")}
            for k in ("t", "fim", "ate"):
                if k in e and not isinstance(e[k], bool):         # `fim` também é sim ou não, no evento da jornada
                    e[k] = rel(e[k])
            if evoff:
                e["n"] += evoff
            ses["n_max"] = max(ses.get("n_max", 0), e["n"])
            eventos.append(e)
        r["eventos"] = eventos
        enc = ses.get("encontro")
        if enc is not None:
            r["cavaleiro"] = enc.retrato(viva, viva.jogadores[ses["pid"]], self.ciclo.dia)
        if ses.get("cinzal") is not None and (cena := ses["cinzal"].retrato(viva, viva.jogadores[ses["pid"]])) is not None:
            r["cinzal"] = cena
        bicho = self.zonas_compartilhadas[ses["zona"]].get("risca")
        if bicho is not None and (cena := bicho.retrato(viva, viva.jogadores[ses["pid"]])) is not None:
            r["unico"] = cena
        carroca = self.zonas_compartilhadas[ses["zona"]].get("caravana")
        if carroca is not None:
            r["caravana"] = carroca.retrato(viva, ses["pid"])
        if (dela := estrada.resumo(self.visitantes[ses["token"]].estrada, self.visitantes[ses["token"]].preset)):
            r["estrada"] = dela
        if ses["lugar"] == "campo_aberto":
            r["jornada"] = self._na_jornada(ses, viva, carroca)
            r["janela"] = self._chamar(ses, viva, carroca)
            r["chamados"] = chamados.em_curso(self.visitantes[ses["token"]].aceitos)
        self._ouvir_a_dupla(ses, viva)
        v = self.visitantes[ses["token"]]
        r["vestigios"] = vestigios.perto(ses["lugar"], tuple(r["jogador"]["pos"]), v.vestigios, getattr(viva, "vencida", False))
        if "masmorra" in r and viva.vencida and jornada.no_fundo(v.jornada):
            visto = vestigios.MARTELO in v.vestigios
            r["masmorra"]["fazer"], r["masmorra"]["falta_ver"] = LA_DENTRO[visto], not visto
        return r

    def _na_jornada(self, ses: dict[str, Any], viva: zv.ZonaViva, carroca: Optional[caravana.Caravana]) -> Optional[dict[str, Any]]:
        v = self.visitantes[ses["token"]]
        if v.companheiro:
            return None
        dela = v.jornada
        deles = self._companheiros_dela(v)
        chamados_, ha_dupla = sum(bool(o.da_porta) for o in deles), True
        if dela["passo"] >= jornada.PASSOS.index("porta"):       # só no fim do capítulo isto importa
            ha_dupla = any(z["token"] in self.visitantes and self.visitantes[z["token"]].da_porta for z in self.zonas_vivas.values())
        if dela["passo"] < len(jornada.PASSOS):
            andou = carroca.andados.get(v.pid, 0.0) if carroca is not None else 0.0
            if jornada.ao_lado_da_caravana(dela, max(0.0, andou - ses.get("andou", andou))) >= jornada.METROS_COM_A_CARAVANA:
                jornada.viver(dela, "caravana")
            ses["andou"] = andou
            antes = dela["passo"]
            if quantos := jornada.andar_nela(dela, abates=v.vitorias, moedas=v.moedas, obras=v.obras, pid=v.pid, fornalhas=v.fornalhas, ouvido=v.ouvido, ferro=any(i[0] in minerio.METAIS for i in v.inventario),
                                             subida=v.estrada, pos=viva.jogadores[ses["pid"]].pos, chamados=chamados_, martelo=vestigios.MARTELO in v.vestigios):
                self._viver(v, sum(jornada.XP_DA_PARTE if jornada.parte_de(n) is not None else estrada.POR_PASSO for n in range(antes, dela["passo"])))
                e = jornada.cumpriu(dela, quantos, chamados_ >= jornada.DA_DUPLA)
                v.moedas += e["moedas"]
                for campo in jornada.PASSOS[antes:dela["passo"]]:       # o chamado do mesmo campo descansa: ninguém pede duas vezes a mesma coisa
                    for c in chamados.CHAMADOS:
                        if campo in jornada.PAGA and c["onde"] == campo and c["objetivo"]["tipo"] == "caca":
                            chamados.cumpriu(self._chamado_de(ses["token"]), chamados.PREFIXO + c["id"], self.relogio())
                if not dela["dispensada"]:
                    viva._ev("jornada", para=v.pid, **e)
        return jornada.para_ver(dela, carroca.pos if carroca is not None else None, v.vitorias, jornada.ao_lado_da_caravana(dela),
                                v.estrada["nivel"] if v.estrada and v.estrada["degrau"] == "aprendiz" else estrada.ESCOLHE, v.fornalhas, chamados_,
                                dupla.fazer([self._na_mao(o) is not None for o in deles if o.da_porta]), ha_dupla)

    def _decidiu_no_cinzal(self, pid: str, como: str) -> None:
        """As duas respostas valem o mesmo: o que renderiam os lobos do chamado de lá. Só uma delas deixa alguma coisa na bolsa."""
        v = self.visitantes.get(self.pids.get(pid, ""))
        if v is None:
            return
        if como == "terminou":
            v.inventario.append(cinzal.MATERIAL)                 # entra mesmo com a bolsa cheia: não há segunda vez
        xp = cinzal.VALE_LOBOS * xp_de_abate(cinzal.PERIGO_DO_LOBO, 1.0, v.combatente.poder, False)
        v.xp += xp
        self._viver(v, xp)

    # --- os chamados: a missão que aparece onde a pessoa está ---------------------------------------------
    def _chamado_de(self, token: str) -> dict[str, Any]:
        return self.chamados.setdefault(token, chamados.novo())

    def _chamar(self, ses: dict[str, Any], viva: zv.ZonaViva, carroca: Optional[caravana.Caravana]) -> Optional[dict[str, Any]]:
        v, m, j, agora = self.visitantes[ses["token"]], self._chamado_de(ses["token"]), viva.jogadores[ses["pid"]], self.relogio()
        ao_lado = carroca.andados.get(v.pid, 0.0) if carroca is not None else 0.0
        for cid in [k for k in v.aceitos if k.startswith(chamados.PREFIXO)]:
            if chamados.andamento(v.aceitos[cid], j.pos, ao_lado):
                a = v.aceitos.pop(cid)
                v.moedas += a["recompensa"]
                chamados.cumpriu(m, cid, agora)
                self._notar(v, "contrato", f"entregou:{self._que_contrato(cid)}")
                viva._ev("chamado_cumprido", para=v.pid, titulo=a["titulo"], texto=a["fim"], moedas=a["recompensa"])
                self._viver(v, estrada.POR_PEDIDO)
        ensinado = v.jornada["dispensada"] or v.jornada["passo"] >= chamados.PRIMEIRO_PASSO
        pode = ensinado and not (ses.get("cinzal") is not None and ses["cinzal"].em_cena) and not j.caido(viva.t) and j.conj is None and not viva.metido_em_luta(v.pid) and len(v.aceitos) < MAX_ACEITOS
        # os bichos que estão ali, e não a conta do mundo: os caçadores da simulação a deixam quase sempre no chão
        de_pe = lambda monstro, r: sum(b.viva and b.monstro is not None and b.monstro.id == monstro and math.dist(b.pos, r.centro) <= r.raio + 6.0 for b in viva.criaturas)
        na_estrada = carroca.pos if carroca is not None and carroca.estado == "andando" else None
        c = chamados.olhar(m, agora, pode, j.pos, v.aceitos, de_pe, na_estrada, jornada.agora(v.jornada))
        return chamados.para_ver(c, m["ate"] - agora) if c is not None else None

    def responder_chamado(self, token: Any, cid: Any, aceitar: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            m = self._chamado_de(token)
            if not isinstance(aceitar, bool):
                raise ErroDoServico("diga se aceita a missão")
            c = m["aberta"]
            if c is None or chamados.PREFIXO + c["id"] != cid or self.relogio() >= m["ate"]:
                raise ErroDoServico("essa missão já passou", HTTPStatus.CONFLICT)
            if aceitar and len(v.aceitos) >= MAX_ACEITOS:
                raise ErroDoServico(f"no máximo {MAX_ACEITOS} pedidos ao mesmo tempo")
            chamados.fechar(m, self.relogio(), "aceitou" if aceitar else "recusou")
            if aceitar:
                self._notar(v, "contrato", f"aceitou:{self._que_contrato(cid)}")
                carroca = next((self.zonas_compartilhadas[z["zona"]].get("caravana") for z in self.zonas_vivas.values() if z["token"] == token), None)
                v.aceitos[cid] = chamados.aceito(c, carroca.andados.get(v.pid, 0.0) if carroca is not None else 0.0)
            return {"aceito": aceitar, "chamados": chamados.em_curso(v.aceitos)}

    def seguir_jornada(self, token: Any, seguir: Any) -> dict[str, Any]:
        """Dispensar a guia, ou chamá-la de volta. O que já se fez continua feito."""
        with self.trava:
            v = self._visitante(token)
            if not isinstance(seguir, bool):
                raise ErroDoServico("diga se quer seguir a jornada")
            if jornada.parte_de(v.jornada["passo"]) is not None:       # fora do tutorial, largar é devolver a oferta, e chamar de volta é aceitá-la
                self._responder_oferta(v, seguir)
            else:
                v.jornada["dispensada"] = not seguir
            return {"seguindo": seguir, "acabou": v.jornada["passo"] >= len(jornada.PASSOS)}

    @staticmethod
    def _nota_da_primeira(v: Visitante) -> Optional[float]:
        """A nota da primeira lâmina inteira, feita ao vivo, que a pessoa ainda tem."""
        dele = [o for o in v.obras if o["autor"] == v.pid and o["receita"] in jornada.LAMINAS and not o["trincou"] and not o.get("em_serie")]
        return min(dele, key=lambda o: o["id"])["nota"] if dele else None

    def _responder_oferta(self, v: Visitante, aceitar: bool) -> None:
        jornada.responder(v.jornada, aceitar, self._nota_da_primeira(v))

    def responder_oferta(self, token: Any, parte: Any, aceitar: Any) -> dict[str, Any]:
        """O sim ou o não a quem oferece a próxima parte da história. Recusar não custa nada: a oferta espera."""
        with self.trava:
            v = self._visitante(token)
            if not isinstance(aceitar, bool):
                raise ErroDoServico("diga se aceita")
            p = jornada.oferta(v.jornada)
            if p is None or jornada.PARTES[p][0] != parte:
                raise ErroDoServico("ninguém está oferecendo isso agora", HTTPStatus.CONFLICT)
            self._responder_oferta(v, aceitar)
            return {"aceita": aceitar, "parte": parte}

    def examinar(self, zid: Any, token: Any, vestigio: Any) -> dict[str, Any]:
        """Examinar algo do mundo. O servidor confere se o jogador está mesmo ali e de pé."""
        with self.trava:
            z = self._zona(zid, token)
            j = self.zonas_compartilhadas[z["zona"]]["viva"].jogadores[z["pid"]]
            v = self._visitante(token)
            achado = None if j.caido(self.zonas_compartilhadas[z["zona"]]["viva"].t) else \
                vestigios.examinar(vestigio, z["lugar"], j.pos, v.vestigios, getattr(self.zonas_compartilhadas[z["zona"]]["viva"], "vencida", False))
            if achado is None:
                raise ErroDoServico("não há nada assim aqui perto")
            self._notar(v, "vestigio", vestigio)
            if vestigio == "risco" and self._risca_caiu() is not None:
                achado = {**{k: x for k, x in achado.items() if k not in ("sabe", "falta")}, "texto": RISCO_ANTIGO}
            return {**achado, "diario": vestigios.diario(v.vestigios)}

    @staticmethod
    def _fornalhas(v: Visitante, t: andar.Ladrilho = andar.ORIGEM) -> list[dict[str, Any]]:
        """As fornalhas do ladrilho `t`. A viagem rápida entre ladrilhos ainda não existe: a lista é só do ladrilho em que a pessoa está."""
        dela = set(andar.acesas(v.fornalhas))
        return [{"id": f.id, "nome": f.nome, "pos": list(f.pos), "acesa": f.id in dela} for f in andar.fornalhas_de(t)]

    def _diante_do_fogo(self, zid: Any, token: Any) -> tuple[Visitante, zv.ZonaViva, zv.Jogador, andar.Fornalha]:
        z = self._zona(zid, token)
        viva = self.zonas_compartilhadas[z["zona"]]["viva"]
        j = viva.jogadores[z["pid"]]
        f = andar.ao_alcance(j.pos) if z["lugar"] == "campo_aberto" and not j.caido(viva.t) else None
        if f is None:
            raise ErroDoServico("não há fornalha aqui perto")
        return self._visitante(token), viva, j, f

    def acender_fornalha(self, token: Any, zid: Any) -> dict[str, Any]:
        with self.trava:
            v, _, _, f = self._diante_do_fogo(zid, token)
            nova = f.id not in andar.acesas(v.fornalhas)
            if nova:
                v.fornalhas.append(f.id)
                self._notar(v, "fornalha", f.id)
            return {"nova": nova, "id": f.id, "nome": f.nome, "texto": f.texto, "fornalhas": self._fornalhas(v, andar.ladrilho_de(f.pos))}

    def _veios(self, t: andar.Ladrilho = andar.ORIGEM) -> list[dict[str, Any]]:
        """O que a pessoa sabe de cada veio do ladrilho `t`: onde está e como parece estar, numa palavra. O número nunca sai."""
        return [{"id": x.id, "nome": x.nome, "pos": list(x.pos), "nivel": minerio.nivel(self.ciclo.mundo.veios, x.id, self.ciclo.dia)} for x in andar.veios_de(t)]

    def extrair_veio(self, token: Any, zid: Any) -> dict[str, Any]:
        """Um golpe de picareta no veio que está ao alcance. O ferro é do mundo: o que sai deixa de estar lá, e volta com os dias."""
        with self.trava:
            z = self._zona(zid, token)
            viva = self.zonas_compartilhadas[z["zona"]]["viva"]
            j = viva.jogadores[z["pid"]]
            vo = andar.veio_ao_alcance(j.pos) if z["lugar"] == "campo_aberto" and not j.caido(viva.t) else None
            if vo is None:
                raise ErroDoServico("não há veio aqui perto")
            v, agora = self._visitante(token), self.relogio()
            if agora < self._golpe_de_veio.get(v.pid, 0.0):
                raise ErroDoServico("a picareta ainda treme na sua mão: espere um instante")
            jornada.bateu_no_veio(v.jornada, vo.id)
            try:
                saiu = minerio.tirar(self.ciclo.mundo.veios, vo.id, self.ciclo.dia, random.Random(secrets.randbits(32)), CONSTITUICAO.bolsa_max - len(v.inventario))
            except minerio.ErroDoVeio as e:
                raise ErroDoServico(str(e)) from None
            self._golpe_de_veio = {p: ate for p, ate in self._golpe_de_veio.items() if ate > agora}      # só o que ainda espera
            self._golpe_de_veio[v.pid] = agora + minerio.ESPERA_ENTRE_GOLPES
            tinha = len(v.inventario)
            v.inventario.extend((minerio.MATERIAL, r) for r in saiu)
            self._bolsa_enchendo(v, tinha, viva)
            if saiu:
                jornada.viver(v.jornada, "veio")
            self._notar(v, "veio", vo.id, len(saiu))
            return {"id": vo.id, "nome": vo.nome, "texto": vo.texto, "pedacos": [{"material": minerio.MATERIAL, "raridade": r} for r in saiu],
                    "nivel": minerio.nivel(self.ciclo.mundo.veios, vo.id, self.ciclo.dia), "veios": self._veios(andar.ladrilho_de(vo.pos)), "jogador": self.perfil(token)}

    def viajar(self, token: Any, zid: Any, para: Any) -> dict[str, Any]:
        """De uma fornalha acesa a outra. O fogo não leva quem está lutando."""
        with self.trava:
            v, viva, j, f = self._diante_do_fogo(zid, token)
            dela, destino = andar.acesas(v.fornalhas), andar._de(para)
            if f.id not in dela:
                raise ErroDoServico("esta fornalha está apagada")
            if destino is None or destino.id not in dela:
                raise ErroDoServico("você ainda não acendeu essa fornalha")
            if destino.id == f.id:
                raise ErroDoServico("você já está aqui")
            if andar.ladrilho_de(destino.pos) != andar.ladrilho_de(f.pos):
                raise ErroDoServico("o fogo daqui não leva tão longe")
            if viva.em_combate(j.pid) or j.conj is not None:
                raise ErroDoServico("o fogo não leva quem está lutando")
            onde = andar.chegada(destino)
            viva._levar(j, viva.terreno.livre_perto(onde) or onde if viva.terreno else onde)
            self._notar(v, "viagem", destino.id)
            return {"id": destino.id, "nome": destino.nome}

    def mapa(self, token: Any) -> dict[str, Any]:
        """O mapa desta pessoa: só o que ela já viu, e o que se conta da caça em cada região. Do ladrilho em que ela está agora (o vale, se não está em campo)."""
        with self.trava:
            v = self._visitante(token)
            ses = next((z for z in self.zonas_vivas.values() if z["token"] == token and z["lugar"] == "campo_aberto"), None)
            t = (ladrilhos.ladrilho_da_zona(ses["zona"]) if ses else None) or andar.ORIGEM
            chave = ses["zona"] if ses and t != andar.ORIGEM else "campo_aberto"
            ab = self.ciclo.aberto
            nome = NOMES["campo_aberto"] if t == andar.ORIGEM else ladrilhos.nome_do(t)
            ouvidos = [o for o in self._ouvidos(v) if andar.ladrilho_de(o[2]) == t]       # o que a informante contou, só do ladrilho que se desenha
            return {"zona": chave, "nome": nome, "ladrilho": list(t), "canto": list(mapa.canto_do(t)), "lado": mapa.LADO,
                    **mapa.desenhar(chave, v.mapas.get("campo_aberto", ""), v.vestigios, v.fornalhas, ouvidos, t),
                    "fartura": {r.id: mapa.fartura(ab.disponivel(r.nativo)) for r in mapa.REGIOES.get(chave, ())}}

    # --- a Guilda de Aventureiros para o jogador real ------------------------------------------
    # Contratos de caça (sempre há, repetíveis, sem efeito no mundo além dos abates) e os pedidos do mundo que o
    # jogador consegue cumprir de verdade: caçadas (contam os abates na zona viva) e encomendas de equipamento
    # (entrega uma obra da forja com a nota pedida). Aceitar reserva o pedido: os aventureiros simulados deixam
    # de vê-lo. Entregar cumpre o pedido no mundo (o mundo muda como mudaria com qualquer aventureiro).
    def _pedido_do_mundo(self, pid: str):
        if not pid.startswith("pedido:"):
            return None
        try:
            n = int(pid.split(":", 1)[1])
        except ValueError:
            return None
        return next((p for p in self.ciclo.guilda.pedidos if p.id == n), None)

    def _info_pedido(self, p, v: Visitante) -> dict[str, Any]:
        info = {"id": f"pedido:{p.id}", "emissor": _sem_aldric(p.emissor), "texto": _sem_aldric(p.texto), "recompensa": p.recompensa,
                "expira_em": p.expira_em, "tipo": p.tipo, "do_mundo": True, "disponivel": True, "motivo": "",
                "requisito": "", "receita": "", "total": 0}
        if p.exigencia is not None:
            r = RECEITAS.get(p.exigencia.get("receita", ""))
            info.update(receita=p.exigencia.get("receita", ""), total=int(p.exigencia.get("qualidade_minima", 0)),
                        requisito=f"Forjar {r['titulo'] if r else '?'} com nota {p.exigencia.get('qualidade_minima', 0)} ou mais")
        elif p.coleta is not None:
            if p.coleta.get("chefe"):
                info.update(disponivel=False, motivo=PARA_OS_OUTROS)
            elif p.coleta.get("zona") != "campo_aberto":
                info.update(disponivel=False, motivo=PARA_OS_OUTROS)
            info.update(total=int(p.coleta.get("abates", 1)),
                        requisito=f"Abater {p.coleta.get('abates', 1)} criaturas {'nas' if p.coleta.get('zona') == 'ruinas_antigas' else 'no'} {NOMES.get(p.coleta.get('zona'), p.coleta.get('zona'))}")
        else:
            info.update(disponivel=False, motivo=PARA_OS_OUTROS, requisito="Serviço da Guilda")
        return info

    def _progresso_de_caca(self, v: Visitante, zona: str, monstro_id: str) -> list[dict[str, Any]]:
        out = []
        for pid, a in v.aceitos.items():
            if a["tipo"] != "caca" or a["zona"] != zona or (a.get("monstro") and a["monstro"] != monstro_id):
                continue
            if a["feitos"] < a["total"]:
                a["feitos"] += 1
                out.append({"id": pid, "titulo": a["titulo"], "feitos": a["feitos"], "total": a["total"]})
        return out

    def _expirar_aceitos(self, v: Visitante) -> list[str]:
        sairam = []
        for pid in list(v.aceitos):
            p = self._pedido_do_mundo(pid)
            if p is None and pid.startswith("pedido:"):       # já foi para o arquivo, ou uma cópia restaurada é de antes dele: não há o que cumprir
                del v.aceitos[pid]
                sairam.append(pid)
                continue
            if p is not None and (self.ciclo.dia >= p.expira_em or p.estado not in VIVOS):
                if p.estado in VIVOS:                          # senão o dia já o encerrou, enquanto a pessoa estava fora
                    p.estado, p.encerrado_em = "venceu_com_visitante", self.ciclo.dia
                del v.aceitos[pid]
                self._trocou_com_o_mundo()
                sairam.append(pid)
        return sairam

    def quadro_da_guilda(self, token: str, conversa: bool = False) -> dict[str, Any]:
        """`conversa`: a pessoa abriu a boca com ela. Só assim a notícia do fundo conta: vender ou entregar um contrato não a gasta."""
        with self.trava:
            v = self._visitante(token)
            ses = next((z for z in self.zonas_vivas.values() if z["token"] == token and z["lugar"] == "campo_aberto"), None)
            if ses is not None and math.dist(self.zonas_compartilhadas[ses["zona"]]["viva"].jogadores[v.pid].pos, jornada.MESTRA) <= jornada.PERTO_DA_MESTRA:
                jornada.falou_com_a_mestra(v.jornada)
                if conversa and jornada.contou_do_fundo(v.jornada):
                    self._do_fundo[token] = self.relogio() + CONVERSA_DO_FUNDO
            expirados = self._expirar_aceitos(v)
            contratos = []
            for c in CONTRATOS:
                contratos.append({**c, "do_mundo": False, "disponivel": True, "motivo": "", "receita": "",
                                  "requisito": f"Abater {c['abates']} {PLURAL.get(c['monstro'], c['monstro'])}",
                                  "total": c["abates"], "emissor": "Mestra da Guilda", "expira_em": 0, "tipo": "contrato"})
            pedidos = [self._info_pedido(p, v) for p in self.ciclo.guilda.abertos()]
            meus = []
            for pid, a in v.aceitos.items():
                if pid.startswith(chamados.PREFIXO):                 # cumpre-se no lugar, e anda no retrato
                    continue
                pronto = a["feitos"] >= a["total"] if a["tipo"] == "caca" else bool(self._para_entregar(v, a)[1])
                meus.append({"id": pid, "titulo": a["titulo"], "tipo": a["tipo"], "feitos": a["feitos"], "total": a["total"],
                             "receita": a.get("receita", ""), "recompensa": a["recompensa"], "pronto": pronto,
                             "monstro": a.get("monstro", ""), "regioes": mapa.regioes_da_missao(a)})
            leva = [r for m, r in v.inventario if m not in casebre.DE_UMA_VEZ]
            saque = sum(self.ciclo.armazem.preco_de_compra(r) for r in leva)
            fala = fala_da_mestra(self.ciclo.dia, v.vitorias == 0 and not v.aceitos, any(m["pronto"] for m in meus), len(leva), self.relogio() < self._do_fundo.get(token, 0.0), self._risca_caiu() is None)
            return {"dia": self.ciclo.dia, "fala": fala, "moedas": v.moedas, "contratos": contratos, "pedidos": pedidos, "meus": meus,
                    "risca": self._assunto_do_risca(v), "saque": {"itens": len(leva), "valor": saque}, "expirados": expirados, "refazer": atributos.preco_de_refazer(v.estrada)}

    @staticmethod
    def _bolsa_enchendo(v: Visitante, tinha: int, viva: zv.ZonaViva) -> None:
        """Passou agora do ponto em que faltam poucos lugares? Diz, antes de ela encher longe da vila."""
        if tinha < CONSTITUICAO.bolsa_max - BOLSA_AVISA <= len(v.inventario) < CONSTITUICAO.bolsa_max:
            viva._ev("bolsa_cheia", para=v.pid, texto=BOLSA_QUASE, trocou=True)

    def _assunto_do_risca(self, v: Visitante) -> dict[str, Any]:
        """O que há a dizer do Risca-Chão a esta pessoa. Antes de andar pela estrada, nada: um susto de cada vez."""
        sabe = v.jornada["dispensada"] or v.jornada["passo"] >= chamados.PRIMEIRO_PASSO or any((v.unicos.get(risca_chao.MONSTRO) or {}).values())
        falta = [descrever(m)["nome"] for m in risca_chao.UNGUENTO if not any(i[0] == m for i in v.inventario)]
        return {"ha": sabe, "marca": self._tem_a_marca(v), "falta": " e ".join(falta)}

    def aceitar_pedido(self, token: str, pid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not isinstance(pid, str):
                raise ErroDoServico("pedido inválido")
            if pid in v.aceitos:
                raise ErroDoServico("você já aceitou este pedido", HTTPStatus.CONFLICT)
            if len(v.aceitos) >= MAX_ACEITOS:
                raise ErroDoServico(f"no máximo {MAX_ACEITOS} pedidos ao mesmo tempo")
            c = next((c for c in CONTRATOS if c["id"] == pid), None)
            if c is not None:
                self._notar(v, "contrato", f"aceitou:{self._que_contrato(pid)}")
                v.aceitos[pid] = {"tipo": "caca", "zona": c["zona"], "monstro": c["monstro"], "feitos": 0,
                                  "total": c["abates"], "titulo": c["titulo"], "recompensa": c["recompensa"]}
                return self.quadro_da_guilda(token)
            p = self._pedido_do_mundo(pid)
            if p is None or p.estado != "aberto":
                raise ErroDoServico("esse pedido já não está no quadro", HTTPStatus.CONFLICT)
            info = self._info_pedido(p, v)
            if not info["disponivel"]:
                raise ErroDoServico(info["motivo"])
            self._notar(v, "contrato", f"aceitou:{self._que_contrato(pid)}")
            p.estado = "com_visitante"                     # reservado: os simulados não o veem mais
            self._trocou_com_o_mundo()
            self.ciclo.guilda.registrar_aceite(p)
            if p.exigencia is not None:
                v.aceitos[pid] = {"tipo": "encomenda", "receita": info["receita"], "feitos": 0, "total": info["total"],
                                  "titulo": info["requisito"], "recompensa": p.recompensa}
            else:
                v.aceitos[pid] = {"tipo": "caca", "zona": p.coleta["zona"], "monstro": "", "feitos": 0,
                                  "total": info["total"], "titulo": info["requisito"], "recompensa": p.recompensa}
            return self.quadro_da_guilda(token)

    @staticmethod
    def _que_contrato(pid: str) -> str:
        return pid if any(c["id"] == pid for c in CONTRATOS) or chamados.qual(pid) else "pedido do mundo"

    def abandonar_pedido(self, token: str, pid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not _e_um(pid, v.aceitos):
                raise ErroDoServico("pedido não aceito", HTTPStatus.NOT_FOUND)
            self._notar(v, "contrato", f"abandonou:{self._que_contrato(pid)}")
            del v.aceitos[pid]
            if pid.startswith(chamados.PREFIXO):
                chamados.cumpriu(self._chamado_de(token), pid, self.relogio())                # descansa como se estivesse feito
                return self.quadro_da_guilda(token)
            p = self._pedido_do_mundo(pid)
            if p is not None and p.estado == "com_visitante":
                p.estado = "aberto"                        # volta ao quadro
                self._trocou_com_o_mundo()
            return self.quadro_da_guilda(token)

    def _para_entregar(self, v: Visitante, a: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """(as obras que atendem à encomenda, as que a Guilda pode levar). A lâmina da mão, a que tem núcleo e a que
        ganhou palavra nunca vão embora por engano."""
        servem = [o for o in v.obras if o["receita"] == a["receita"] and not o.get("entregue")
                  and not o.get("trincou") and o["nota"] >= a["total"]]
        na_mao = self._id_na_mao(v)
        return servem, [o for o in servem if o["id"] != na_mao and not o.get("encanto") and not o.get("palavras") and not o.get("complemento")]

    def entregar_pedido(self, token: str, pid: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._expirar_aceitos(v)
            a = v.aceitos.get(pid) if isinstance(pid, str) and not pid.startswith(chamados.PREFIXO) else None
            if a is None:
                raise ErroDoServico("pedido não aceito (ou venceu)", HTTPStatus.NOT_FOUND)
            obra = None
            if a["tipo"] == "caca":
                if a["feitos"] < a["total"]:
                    raise ErroDoServico(f"faltam {a['total'] - a['feitos']} abates")
            else:
                servem, boas = self._para_entregar(v, a)
                if not servem:
                    raise ErroDoServico("nenhuma obra sua atende à encomenda (receita e nota)")
                if not boas:
                    if any(o.get("complemento") and o["id"] != self._id_na_mao(v) and not o.get("encanto") and not o.get("palavras") for o in servem):
                        raise ErroDoServico("remova antes o complemento desta arma")
                    raise ErroDoServico("a única que serve é a sua arma, e essa a Guilda não leva: forje outra")
                obra = max(boas, key=lambda o: o["nota"])
                obra["entregue"] = True
            del v.aceitos[pid]
            self._notar(v, "contrato", f"entregou:{self._que_contrato(pid)}")
            v.moedas += a["recompensa"]
            self._viver(v, estrada.POR_PEDIDO)
            mudanca = ""
            p = self._pedido_do_mundo(pid)
            if p is not None:
                c = self.ciclo
                c.guilda.cumprir(p, c.dia)
                self._trocou_com_o_mundo()
                rend = dict(p.rendimento)
                if obra is not None and "quantidade" in rend:
                    rend["quantidade"] = round(rend["quantidade"] * max(0.6, min(1.3, obra["nota"] / 70.0)), 1)
                c.mundo.aplicar_rendimento(rend)
                c.mundo.necessidade(p.necessidade_id).estado = "atendida"
                c._log("cumprido", f"Pedido #{p.id} cumprido por um aventureiro visitante ({rend})")
                mudanca = "O mundo sentiu: o pedido foi cumprido."
                self._registrar_evento("pedido", f"{_sem_aldric(p.emissor)} recebeu o que pediu: um aventureiro cumpriu o pedido da Guilda.")
            out = self.quadro_da_guilda(token)
            out["entregue"] = {"id": pid, "recompensa": a["recompensa"], "mudanca": mudanca,
                               "obra": obra["titulo"] + f" (nota {obra['nota']})" if obra else ""}
            return out

    def vender_saque(self, token: str, so: Any = None) -> dict[str, Any]:
        """A Mestra compra a mochila inteira ou, com `so` ({material, raridade, quantos}), só o que a pessoa escolheu."""
        with self.trava:
            v = self._visitante(token)
            if not v.inventario:
                raise ErroDoServico("a mochila está vazia")
            leva = [i for i in v.inventario if i[0] not in casebre.DE_UMA_VEZ]      # o que só vem uma vez ela não compra: ninguém perde sem querer
            if so is not None:
                if not isinstance(so, dict) or not isinstance(n := so.get("quantos"), int) or isinstance(n, bool) or n < 1:
                    raise ErroDoServico("diga o que vender, e quantos")
                leva = [i for i in leva if i[0] == so.get("material") and i[1] == so.get("raridade")][:n]
                if len(leva) < n:
                    raise ErroDoServico("você não tem tudo isso para vender")
            if not leva:
                raise ErroDoServico("o que sobrou na mochila a Mestra não compra")
            total = self.ciclo.armazem.comprar(leva)
            n = len(leva)
            for i in leva:
                v.inventario.remove(i)
            v.moedas += total
            jornada.viver(v.jornada, "venda")
            out = self.quadro_da_guilda(token)
            out["venda"] = {"itens": n, "moedas": total}
            return out

    def _zona(self, zid: Any, token: Any) -> dict[str, Any]:
        z = self.zonas_vivas.get(zid) if isinstance(zid, str) else None
        if z is None or z["token"] != token:
            raise ErroDoServico("zona viva desconhecida (entre de novo)", HTTPStatus.NOT_FOUND)
        return z

    def entradas_da_zona(self, zid: Any, token: Any, novas: Any, desde: Any = 0) -> dict[str, Any]:
        with self.trava:
            z = self._zona(zid, token)
            zc = self.zonas_compartilhadas[z["zona"]]
            viva: zv.ZonaViva = zc["viva"]
            off = z["offset"]
            agora = self.relogio() - z["inicio"]          # no relógio do cliente
            passou, z["contato"] = min(1.0, self.relogio() - z["contato"]), self.relogio()
            try:
                trad = zv.traduzir(novas, self.visitantes[token].combatente)
                for e in trad:
                    if e["t"] > agora + TOLERANCIA_FUTURO:
                        raise zv.ErroDaZona("ação do futuro")
                    if e["tipo"] not in ("posicao", "janela") and e["t"] + off < viva.t - TOLERANCIA_DA_ZONA:        # posição atrasada vale como a de agora
                        raise zv.ErroDaZona("ação antiga demais")
            except zv.ErroDaZona as e:
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            self._varrer()                                # quem sumiu sem sair não fica de alvo na zona
            agora_z = agora + off
            for e in trad:
                viva.avancar(max(viva.t, min(e["t"] + off, agora_z)))
                viva.aplicar(z["pid"], e)
            viva.avancar(max(viva.t, agora_z))
            j = viva.jogadores.get(z["pid"])
            d = desde if isinstance(desde, int) and not isinstance(desde, bool) else 0
            if j is not None and (nova := self._conferir_a_borda(z, viva, j, d)) is not None:
                viva, j = nova                      # atravessou: o resto do passo é na zona nova
            if j is not None:
                self.visitantes[token].combatente.calor = max(0.0, j.calor)
                if z["lugar"] == "campo_aberto" and self.visitantes[token].observa:
                    for e in trad:
                        if e["tipo"] == "habilidade":
                            self._notar(self.visitantes[token], "habilidade", e["id"])
                    z["demora"] = z.get("demora", 0.0) + passou
                    if z["demora"] >= 10.0:                      # de dez em dez segundos: contar não pode pesar
                        luta = next((c.regiao for c in viva.criaturas if c.viva and c.regiao and j.pid in c.ameaca), "")
                        self._notar(self.visitantes[token], "tempo", luta or mapa.onde(j.pos), z["demora"])      # o tempo e o abate contam no mesmo campo
                        z["demora"] = 0.0
                if z["lugar"] == "campo_aberto" and z.get("celula") != (mapa.ladrilho(j.pos), mapa.celula(j.pos)):
                    z["celula"], mapas = (mapa.ladrilho(j.pos), mapa.celula(j.pos)), self.visitantes[token].mapas
                    mapas[z["lugar"]] = mapa.olhar(mapas.get(z["lugar"], ""), j.pos)
                if z.get("encontro") is not None:
                    z["encontro"].passar(viva, j, self.ciclo.dia)
                    (viva.avisados.add if self.visitantes[token].divida["fase"] in ("devida", "cobranca") else viva.avisados.discard)(j.pid)
                if z.get("cinzal") is not None:
                    z["cinzal"].passar(viva, j)
            return self._retrato_da_sessao(z, d)

    # --- a borda entre ladrilhos (A2.3b): regra em ladrilhos.conferir; coordenadas sempre as globais do Andar ----------------------
    def _conferir_a_borda(self, z: dict[str, Any], viva: zv.ZonaViva, j: zv.Jogador, cursor: int) -> Optional[tuple[zv.ZonaViva, zv.Jogador]]:
        """Quem chega à borda do ladrilho: continua, passa para a zona vizinha ou é posto de volta dentro. A sessão é a mesma; ao cruzar, o cliente recebe o evento `ladrilho`.
        Devolve a zona e a pessoa de agora se ela atravessou. Quem está caído ou conjurando, em luta ou no duelo da dívida não cruza."""
        t = ladrilhos.ladrilho_da_zona(z["zona"])
        if t is None:
            return None
        v = self.visitantes[z["token"]]
        em_luta = (viva.em_combate(j.pid) or j.caido(viva.t) or j.conj is not None or j.fora_da_luta or j.quedas > 0 or v.divida["fase"] in ("oferta", "duelo", "joelhos"))
        como, x = ladrilhos.conferir(j.pos, t, em_luta)
        if como == ladrilhos.BARRA and x is not None:
            do_outro_lado = mapa.ladrilho(j.pos) != t and ladrilhos.existe(mapa.ladrilho(j.pos))          # há terra lá, mas quem luta não cruza; senão a borda é fechada para todos
            viva._levar(j, x)                                   # como qualquer outro salto: o cliente aceita a correção
            if self.relogio() - z.get("borda_em", -ESPERA_DO_AVISO_DA_BORDA) >= ESPERA_DO_AVISO_DA_BORDA:      # o relógio do serviço, não o da zona: não volta ao trocar de zona
                z["borda_em"] = self.relogio()                          # quem encosta na borda ouve por quê, e não a cada passo
                luta = em_luta and do_outro_lado
                viva._ev("borda", para=j.pid, jogador=j.pid, texto=AVISO_DA_BORDA_EM_LUTA if luta else AVISO_DA_BORDA, curto=CURTO_DA_BORDA_EM_LUTA if luta else CURTO_DA_BORDA)
        elif como == ladrilhos.PASSA:
            if (nova := self._cruzar(z, viva, j, x, cursor)) is not None:
                nova[0]._ev("ladrilho", para=j.pid, jogador=j.pid, zona=z["zona"], nome=ladrilhos.nome_do(x), regioes=mapa.publicas(z["zona"]),
                            fornalhas=self._fornalhas(v, x), veios=self._veios(x))      # o cliente só recebe campos, fornalhas e veios ao entrar no jogo: ao cruzar, recebe os do ladrilho novo
                return nova
            viva._levar(j, ladrilhos._para_dentro(j.pos, t))
        return None

    def _cruzar(self, z: dict[str, Any], viva: zv.ZonaViva, j: zv.Jogador, destino: ladrilhos.Ladrilho, cursor: int) -> Optional[tuple[zv.ZonaViva, zv.Jogador]]:
        """Leva a mesma pessoa (vida, recargas, tudo) para a zona do ladrilho vizinho, no mesmo ponto. Não coube lá: ela fica onde estava."""
        chave, v = ladrilhos.zona_do(destino), self.visitantes[z["token"]]
        zc = self._zona_compartilhada(chave, z["lugar"])
        nova: zv.ZonaViva = zc["viva"]
        try:
            nova.avancar(max(nova.t, self._agora_da_zona(zc)))
            if len(nova.jogadores) >= zv.MAX_JOGADORES:
                return None
            self._conferir_palavra(z["token"])               # ainda só na zona velha: quem a tem não é visto "abandonando" numa zona em que acabou de chegar
            try:
                nova.receber(j, viva.t)
            except ValueError:
                return None
            if z.get("encontro") is not None:
                z["encontro"].sair(viva, z["pid"])
                z["encontro"].mudou_de_zona(nova.t)
            if z.get("cinzal") is not None:
                z["cinzal"].sair(viva, z["pid"])
            viva.avisados.discard(z["pid"])
            viva.sair(z["pid"])
            velha = z["zona"]
            if not viva.jogadores:
                self.zonas_compartilhadas.pop(velha, None)
            z["zona"], z["offset"], z["desde_min"] = chave, z["inicio"] - zc["inicio"], nova._prox_evento - 1
            z["ev_off"] = max(cursor, z.get("n_max", 0)) - z["desde_min"]
            return nova, j
        finally:
            if not nova.jogadores and self.zonas_compartilhadas.get(chave) is zc:      # nada deu certo: a zona vazia não fica
                del self.zonas_compartilhadas[chave]

    def sair_da_zona(self, zid: Any, token: Any) -> dict[str, Any]:
        with self.trava:
            z = self._zona(zid, token)
            abates = z["abates"]
            self._fechar_zona(z["id"])
            return {"abates": abates, "jogador": self.perfil(token)}

    def _fechar_zona(self, zid: str) -> None:
        z = self.zonas_vivas.pop(zid, None)
        if z is None:
            return
        if z["lugar"] in dupla.DENTRO:
            self._sumiu_la[z["token"]] = self.relogio()          # quem entra noutro lugar logo em seguida apaga isto
        zc = self.zonas_compartilhadas.get(z["zona"])
        if zc is None:
            return
        viva: zv.ZonaViva = zc["viva"]
        viva.avancar(max(viva.t, self._agora_da_zona(zc)))
        self._conferir_palavra(z["token"])
        if z.get("encontro") is not None:
            z["encontro"].sair(viva, z["pid"])
        if z.get("cinzal") is not None:
            z["cinzal"].sair(viva, z["pid"])
        viva.avisados.discard(z["pid"])
        j = viva.sair(z["pid"])
        if j is not None and z["token"] in self.visitantes:
            self.visitantes[z["token"]].combatente.calor = max(0.0, j.calor)
        if not viva.jogadores:
            del self.zonas_compartilhadas[z["zona"]]      # ninguém mais: a zona dorme (as criaturas voltam ao território)

    # --- apelido e grupos ------------------------------------------------------------------------
    def mudar_apelido(self, token: Any, apelido: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not isinstance(apelido, str) or not _APELIDO.match(apelido.strip()):
                raise ErroDoServico("apelido inválido: 3 a 16 letras, números, espaço, hífen ou apóstrofo")
            apelido = " ".join(apelido.split())
            if dupla.e_da_dupla(apelido) and not v.companheiro or any(o.apelido.casefold() == apelido.casefold() and o is not v for o in self.visitantes.values()):
                raise ErroDoServico("esse apelido já está em uso", HTTPStatus.CONFLICT)
            dono = self.banco.dono_do_apelido(apelido) if self.banco is not None else None
            if dono not in (None, token) and dono not in self.visitantes:      # quem está na memória já foi conferido, com o apelido de agora
                raise ErroDoServico("esse apelido já está em uso", HTTPStatus.CONFLICT)
            v.apelido = apelido
            for zc in self.zonas_compartilhadas.values():
                j = zc["viva"].jogadores.get(v.pid)
                if j is not None:
                    j.apelido = apelido
            return self.perfil(token)

    def _por_apelido(self, apelido: Any) -> Visitante:
        if isinstance(apelido, str):
            alvo = " ".join(apelido.split()).casefold()
            for o in self.visitantes.values():
                if o.apelido.casefold() == alvo:
                    return o
        raise ErroDoServico("ninguém com esse apelido está no mundo agora", HTTPStatus.NOT_FOUND)

    def _membro_publico(self, token: str, lider: str, quem_ve: Visitante) -> dict[str, Any]:
        o = self.visitantes[token]
        zona = next((z["lugar"] for z in self.zonas_vivas.values() if z["token"] == token), "")
        return {"id": o.pid, "apelido": o.apelido, "lider": token == lider, "zona": zona, "palavra": self._laco(quem_ve, o) if o is not quem_ve else "",
                **({"sumiu_la": True} if token in self._sumiu_la else {}), **(self._companheiro_para_ver(o, quem_ve) if o.companheiro and not quem_ve.companheiro else {})}

    # --- a dupla da porta do Depósito (dupla.py) --------------------------------------------------
    def _companheiro_para_ver(self, o: Visitante, quem_ve: Visitante) -> dict[str, Any]:
        """A arma que ele usa e as suas que servem nele. O dano é o dele, com cada uma: é essa a comparação que importa."""
        na_mao = self._na_mao(o)

        def peca(p: dict[str, Any]) -> dict[str, Any]:
            return {k: p[k] for k in ("id", "nome", "titulo", "material", "nota", "raridade")} | {
                "vista": obras.vista(p), "dano": previsao.na_tela(previsao.dano(o.combatente, obras.fio(p))), "icone": self._o_que_a_faz_unica(p)["icone"]}
        minha = self._id_na_mao(quem_ve)
        cabem = [p for p in quem_ve.obras if obras.pode_empunhar(p) and not self._porque_nao_empunha(o, p) and p["id"] != minha]
        return {"companheiro": True, "classe": PRESETS[o.preset]["nome"], "dano_comum": previsao.na_tela(previsao.dano(o.combatente, 1.0)), "vista_comum": VISTA_COMUM[CAMINHOS[o.preset].na_mao],
                "arma": {**peca(na_mao), "sua": na_mao.get("de") == quem_ve.pid} if na_mao is not None else None,
                "pode_dar": sorted(map(peca, cabem), key=lambda p: (-p["dano"], -p["nota"]))[:36]}

    def armar(self, token: Any, pid: Any, obra_id: Any) -> dict[str, Any]:
        """Entrega uma peça sua a um companheiro do grupo, que a empunha na hora. `obra_id` 0 pede de volta. Nada se perde: a que sai da mão dele volta a quem a deu."""
        with self.trava:
            v = self._visitante(token)
            o = self.visitantes.get(self.pids.get(pid, "")) if isinstance(pid, str) else None
            if o is None or not o.companheiro or v.companheiro or not self._mesmo_grupo(v, o):
                raise ErroDoServico(DUPLA_NAO["longe"])
            if isinstance(obra_id, bool) or not isinstance(obra_id, int):
                raise ErroDoServico("obra inválida")
            antes = next((x for x in o.obras if x.get("de")), None)          # a emprestada, esteja na mão dele ou não
            if obra_id == 0:
                if antes is None or antes.get("de") != v.pid:
                    raise ErroDoServico(DUPLA_NAO["nada"].format(nome=o.apelido))
                quando = "devolveu"
            else:
                obra = next((x for x in v.obras if x["id"] == obra_id and obras.pode_empunhar(x)), None)
                if obra is None or (nao := self._porque_nao_empunha(o, obra)):
                    raise ErroDoServico("essa peça não serve para empunhar" if obra is None else f"{o.apelido} luta com {NA_MAO_DITA[CAMINHOS[o.preset].na_mao]}")
                if obra_id == self._id_na_mao(v):
                    raise ErroDoServico(DUPLA_NAO["na_mao"])
                quando = "recebeu" if antes is None else "trocou" if antes.get("de") == v.pid else "recebeu"
            if antes is not None:
                o.obras.remove(antes)
                dono, numero = antes.pop("de", ""), antes.pop("de_id", 0)
                de_volta, longe = {**antes, "_emprestada": numero}, dono not in self.pids or self.pids[dono] not in self.visitantes
                if longe:
                    self._entregar_a(dono, 0, de_volta)          # quem a deu está fora: espera na caixa
                else:
                    self._receber_obra(self.visitantes[self.pids[dono]], de_volta)
            o.empunhada = 0
            if obra_id:
                dela = {**self._peca_para_leilao(obra), "id": _id_da_obra(o), "de": v.pid, "de_id": obra["id"]}
                obra["entregue"] = obra["emprestada"] = True
                o.obras.append(dela)
                o.empunhada = dela["id"]
            self._mostrar_arma(o)
            self._trocou_com_o_mundo(ja=True)                    # quem deu, quem recebeu e a caixa vão juntos para o disco: uma queda não perde nem dobra a peça
            self._falar(v, o, quando)
            return {**self.grupo(token), "texto": f"{o.apelido} agora usa {obra['nome']}." if obra_id else f"{o.apelido} devolveu a sua arma."}

    def _falar(self, ouve: Visitante, quem: Visitante, quando: str, daqui_a: float = 0.4, entre: float = dupla.ENTRE_FALAS) -> None:
        if quem.da_porta:                                       # outro companheiro de teste não tem o que dizer
            fila = self._falas[ouve.token] = [f for f in self._falas.get(ouve.token, []) if f[1] != quem.token]      # o que ele ia dizer já não vem ao caso
            depois_da_outra = fila[-1][0] + entre if fila else 0.0      # um fala, e só então o outro
            fila.append((max(self.relogio() + daqui_a, depois_da_outra), quem.token, dupla.fala(dupla.nome_de(quem.da_porta), quando)))

    def _companheiros_dela(self, v: Visitante) -> list[Visitante]:
        g = self.grupos.get(self.grupo_de_token.get(v.token, ""))
        return [o for o in (self.visitantes[t] for t in g["membros"]) if o.companheiro] if g is not None else []

    def _chamar_de_volta(self, v: Visitante) -> None:
        """O jogo dela caiu lá dentro, e ela acordou no campo: quem ficou diz que ainda está lá."""
        la = [o for o in self._companheiros_dela(v) if any(z["token"] == o.token and z["lugar"] in dupla.DENTRO for z in self.zonas_vivas.values())]
        for o in la:
            self._falar(v, o, "la_embaixo", 2.0)

    def _ouvir_a_dupla(self, ses: dict[str, Any], viva: zv.ZonaViva) -> None:
        """Perto da porta, a dupla puxa conversa; e o que ela tem a dizer chega um de cada vez. Só quem está ali com eles ouve."""
        v, agora = self.visitantes[ses["token"]], self.relogio()
        if v.companheiro:
            return
        if ses["lugar"] == "campo_aberto":
            eu = viva.jogadores[ses["pid"]]
            conversa_, desde = self._conversou.get(v.token, ("", -1e9))
            livres = [o for o in (self.visitantes.get(self.pids.get(p, "")) for p in viva.jogadores) if o is not None and o.da_porta and o.token not in self.grupo_de_token]
            ali = [o for o in livres if dupla.perto(eu.pos, viva.jogadores[o.pid].pos, bool(conversa_)) and dupla.perto(viva.jogadores[o.pid].pos, dupla.QUEM[o.da_porta][1], False)]
            if not ali:
                if conversa_:
                    self._conversou[v.token] = ("", desde)
            elif not eu.caido(viva.t):
                qual = "cedo" if v.estrada and v.estrada["degrau"] == "aprendiz" else "pronta"
                if qual != conversa_ and (agora - desde > dupla.DESCANSO or conversa_):
                    self._conversou[v.token] = (qual, agora)
                    for o in sorted(ali, key=lambda o: list(dupla.QUEM).index(o.da_porta)):
                        self._falar(v, o, qual)
        fila = self._falas.get(v.token)
        if not fila:
            return
        for quando, de, texto in [f for f in fila if f[0] <= agora]:
            fila.remove((quando, de, texto))
            o = self.visitantes.get(de)
            if o is not None and o.pid not in v.silenciados:
                viva._ev("fala", para=v.pid, canal="grupo" if self._mesmo_grupo(v, o) else "perto", de=o.pid, apelido=o.apelido, texto=texto, cru=texto)

    def grupo(self, token: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            agora = self.relogio()
            meus = self.convites.get(token, {})
            for gid in [g for g, c in meus.items() if c["expira"] < agora or g not in self.grupos]:
                del meus[gid]
            convites = [{"grupo": gid, "de": self.visitantes[c["de"]].apelido, "expira_em": round(c["expira"] - agora, 1)}
                        for gid, c in meus.items() if c["de"] in self.visitantes]
            gid = self.grupo_de_token.get(token)
            if gid is None:
                return {"grupo": None, "convites": convites}
            g = self.grupos[gid]
            return {"grupo": {"id": gid, "membros": [self._membro_publico(t, g["lider"], v) for t in g["membros"]],
                              "voce_lidera": g["lider"] == token, "maximo": TAMANHO_DO_GRUPO,
                              "palavras": "divida" in self.ciclo.mundo.juramentos_desfeitos},
                    "convites": convites}

    def convidar(self, token: Any, apelido: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            o = self._por_apelido(apelido)
            if o is v:
                raise ErroDoServico("você não pode convidar a si mesmo")
            if v.pid in o.silenciados:
                raise ErroDoServico(f"{o.apelido} não está aceitando convites")
            if o.token in self.grupo_de_token:
                raise ErroDoServico(f"{o.apelido} já está num grupo")
            if o.companheiro and not v.companheiro:
                onde = next((z["lugar"] for z in self.zonas_vivas.values() if z["token"] == token), "")
                if nao := dupla.porque_nao(bool(v.estrada) and v.estrada["degrau"] == "aprendiz", onde, o.da_porta):
                    raise ErroDoServico(nao)
            gid = self.grupo_de_token.get(token)
            if gid is None:
                gid = "g" + secrets.token_hex(4)
                self.grupos[gid] = {"lider": token, "membros": [token]}
                self.grupo_de_token[token] = gid
            g = self.grupos[gid]
            if len(g["membros"]) >= TAMANHO_DO_GRUPO:
                raise ErroDoServico("o grupo está cheio")
            self.convites.setdefault(o.token, {})[gid] = {"de": token, "expira": self.relogio() + VALIDADE_DO_CONVITE}
            return self.grupo(token)

    def aceitar_convite(self, token: Any, gid: Any) -> dict[str, Any]:
        with self.trava:
            self._visitante(token)
            c = self.convites.get(token, {}).pop(gid, None) if isinstance(gid, str) else None
            if c is None or c["expira"] < self.relogio() or gid not in self.grupos:
                raise ErroDoServico("convite inexistente ou vencido", HTTPStatus.NOT_FOUND)
            if token in self.grupo_de_token:
                raise ErroDoServico("saia do seu grupo antes de entrar em outro")
            g = self.grupos[gid]
            if len(g["membros"]) >= TAMANHO_DO_GRUPO:
                raise ErroDoServico("o grupo está cheio")
            g["membros"].append(token)
            self.grupo_de_token[token] = gid
            o = self.visitantes[token]
            if o.companheiro and (quem := self.visitantes.get(c["de"])) is not None and not quem.companheiro:
                self._falar(quem, o, "ja_tem" if self._na_mao(o) is not None else "pede_arma", 1.0)
            return self.grupo(token)

    def recusar_convite(self, token: Any, gid: Any) -> dict[str, Any]:
        with self.trava:
            self._visitante(token)
            if isinstance(gid, str):
                self.convites.get(token, {}).pop(gid, None)
            return self.grupo(token)

    def sair_do_grupo(self, token: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            self._conferir_palavra(token)
            gid = self.grupo_de_token.pop(token, None)
            self._sumiu_la.pop(token, None)
            if gid is not None:
                g = self.grupos[gid]
                if v.palavra:
                    self._soltar_palavra(v)
                self.palavras_pedidas = {a: b for a, b in self.palavras_pedidas.items() if token not in (a, b)}
                g["membros"].remove(token)
                if len(g["membros"]) <= 1:            # grupo de um não é grupo
                    for t in g["membros"]:
                        self.grupo_de_token.pop(t, None)
                    del self.grupos[gid]
                elif g["lider"] == token:
                    g["lider"] = next((t for t in g["membros"] if not self.visitantes[t].companheiro), g["membros"][0])      # simulado não manda em gente
            return self.grupo(token)

    # --- a conversa ------------------------------------------------------------------------------
    def _a_quem(self, v: Visitante, para: Any) -> Visitante:
        """A pessoa do sussurro, pelo id ou pelo apelido, se ela aceita ouvir esta."""
        o = self.visitantes.get(self.pids.get(para, "")) if isinstance(para, str) else None
        o = o or self._por_apelido(para)
        if o is v:
            raise ErroDoServico("falar sozinho não precisa de sussurro")
        if o.pid in v.silenciados:
            raise ErroDoServico(f"você escolheu não ouvir {o.apelido}")
        if not any(z["token"] == o.token for z in self.zonas_vivas.values()):
            raise ErroDoServico(f"{o.apelido} não está no mundo agora", HTTPStatus.NOT_FOUND)
        if o.sussurros != "todos" and not self.conversa.respondendo(v.pid, o.pid, self.relogio()) and not (o.sussurros == "grupo" and self._mesmo_grupo(v, o)):
            raise ErroDoServico(f"{o.apelido} " + ("só ouve sussurro de quem está no grupo" if o.sussurros == "grupo" else "não está ouvindo sussurros"))
        return o

    def _mesmo_grupo(self, v: Visitante, o: Visitante) -> bool:
        g = self.grupo_de_token.get(v.token)
        return g is not None and g == self.grupo_de_token.get(o.token)

    def aceitar_sussurros(self, token: Any, de: Any) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not _e_um(de, conversa.QUEM_SUSSURRA):
                raise ErroDoServico("todos, grupo ou ninguem")
            v.sussurros = de
            self.conversa.encerrar_sussurros(v.pid, self.relogio())
            return self.silenciar(token)

    def dizer(self, token: Any, canal: Any, texto: Any, para: Any = None) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if not _e_um(canal, conversa.CANAIS):
                raise ErroDoServico("esse canal não existe")
            g = self.grupos.get(self.grupo_de_token.get(token, ""))
            if canal == "grupo" and g is None:
                raise ErroDoServico("você não está num grupo")
            aqui = next((z for z in self.zonas_vivas.values() if z["token"] == token), None)
            if aqui is None:
                raise ErroDoServico("só se conversa dentro do mundo", HTTPStatus.CONFLICT)
            if self.banco is not None and self.banco.calado_ate(v.pid) > time.time():
                raise ErroDoServico(conversa.RECUSAS["calado"], HTTPStatus.UNPROCESSABLE_ENTITY)
            o = self._a_quem(v, para) if canal == "sussurro" else None
            try:
                if o is not None:
                    self.conversa.pode_sussurrar(v.pid, o.pid, self._mesmo_grupo(v, o), v.vitorias < conversa.NOVATO, self.relogio())
                if canal == "grito":
                    self.conversa.pode_gritar(v.pid, self.relogio())
                coberto, cru = self.conversa.dizer(v.pid, texto, self.relogio(), v.vitorias < conversa.NOVATO)
            except conversa.Recusada as e:
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            if o is not None:
                return self._sussurrar(v, o, coberto, cru)
            if canal == "grito":
                self.conversa.gritou(v.pid, self.relogio())
            do_grupo = {self.visitantes[t].pid for t in g["membros"]} if canal == "grupo" else set()
            voz = conversa.GRITO if canal == "grito" else conversa.PERTO
            perto = 0
            for nome, zc in self.zonas_compartilhadas.items():
                viva: zv.ZonaViva = zc["viva"]
                if canal != "grupo" and nome != aqui["zona"]:
                    continue
                daqui = viva.jogadores.get(v.pid)
                alcanca = {pid for pid, j in viva.jogadores.items() if (pid in do_grupo if canal == "grupo" else daqui is not None and math.dist(j.pos, daqui.pos) <= voz)}
                ouve = {pid for pid in alcanca if v.pid not in self.visitantes[self.pids[pid]].silenciados}
                if not ouve:
                    continue
                # um acontecimento só por zona, escondido de quem não deve ouvir
                viva._ev("fala", fora=[p for p in viva.jogadores if p not in ouve], canal=canal, de=v.pid, apelido=v.apelido, texto=coberto, cru=cru)
                for pid in ouve:
                    self.conversa.ouviu(pid, {"de": v.pid, "apelido": v.apelido, "canal": canal, "texto": cru, "quando": round(time.time())})
                perto += len(alcanca - {v.pid})
                if canal == "grito" and daqui is not None:
                    viva.gritar(v.pid)                             # o mundo também escuta
            return {"dito": coberto, "perto": perto}             # conta quem o silenciou também: ninguém descobre que foi silenciado

    def _sussurrar(self, v: Visitante, o: Visitante, coberto: str, cru: str) -> dict[str, Any]:
        """Um acontecimento só para cada um dos dois, onde quer que estejam."""
        self.conversa.sussurrou(v.pid, o.pid, self.relogio())
        for quem in (v, o):
            if quem is o and v.pid in o.silenciados:
                continue                                            # quem foi silenciado nunca fica sabendo
            for zc in self.zonas_compartilhadas.values():
                if quem.pid in zc["viva"].jogadores:
                    zc["viva"]._ev("fala", para=quem.pid, canal="sussurro", de=v.pid, apelido=v.apelido, com=o.pid, com_nome=o.apelido, texto=coberto, cru=cru)
                    self.conversa.ouviu(quem.pid, {"de": v.pid, "apelido": v.apelido, "canal": "sussurro", "com": o.pid, "texto": cru, "quando": round(time.time())})
        return {"dito": coberto, "perto": 1, "para": {"id": o.pid, "apelido": o.apelido}}

    def _quem_e(self, v: Visitante, pid: Any) -> str:
        """O apelido de alguém que esta pessoa viu ou ouviu."""
        if not isinstance(pid, str) or pid == v.pid:
            raise ErroDoServico("escolha outra pessoa")
        o = self.visitantes.get(self.pids.get(pid, ""))
        nome = o.apelido if o is not None else next((f["apelido"] for f in self.conversa.lembra(v.pid, pid) if f["de"] == pid), v.silenciados.get(pid))
        if nome is None:
            raise ErroDoServico("ninguém com esse id por aqui", HTTPStatus.NOT_FOUND)
        return nome

    def silenciar(self, token: Any, pid: Any = None, calar: Any = True) -> dict[str, Any]:
        """Deixar de ouvir alguém, ou voltar a ouvir. A outra pessoa não é avisada. Sem `pid`, só mostra a lista."""
        with self.trava:
            v = self._visitante(token)
            if pid is not None:
                nome = self._quem_e(v, pid)
                if calar is True:
                    if pid not in v.silenciados and len(v.silenciados) >= conversa.MAX_SILENCIADOS:
                        raise ErroDoServico("sua lista está cheia")
                    v.silenciados[pid] = nome
                else:
                    v.silenciados.pop(pid, None)
            return {"silenciados": [{"id": p, "apelido": a} for p, a in v.silenciados.items()], "sussurros": v.sussurros}

    def denunciar(self, token: Any, pid: Any, motivo: Any) -> dict[str, Any]:
        """Leva junto o que quem denuncia ouviu, e já silencia. Sem nada ouvido, não há o que denunciar."""
        with self.trava:
            v = self._visitante(token)
            if not _e_um(motivo, conversa.MOTIVOS):
                raise ErroDoServico("diga o motivo")
            nome, ouvido = self._quem_e(v, pid), self.conversa.lembra(v.pid, pid)
            if not ouvido:
                raise ErroDoServico("essa pessoa não disse nada perto de você há pouco", HTTPStatus.CONFLICT)
            if self.banco is not None:
                self.banco.anotar_denuncia(v.pid, pid, nome, motivo, ouvido)
            self.conversa.denunciado(pid, v.pid, self.grupo_de_token.get(token), self.relogio())
            return self.silenciar(token, pid)

    # --- combate clássico (alvo selecionado; cliente Unity) ------------------------------------
    def iniciar_classico(self, token: str, zona: str, chefe: bool = False) -> dict[str, Any]:
        """Mesma escolha de monstro e mesmo efeito no mundo da luta por gestos; muda só a forma de agir."""
        ini = self.iniciar_luta(token, zona, chefe)
        with self.trava:
            l = self.lutas[ini["luta"]]
            l.modo = "classico"
            cb = self.visitantes[token].combatente
            ini.pop("ponto_fraco", None)
            ini["regras"] = classico.regras_publicas()
            ini["barra"] = classico.barra_de_habilidades(cb)
            ini["modo"] = "classico"
            ini["retrato"] = self._retrato_classico(l, 0.0)
            return ini

    def _log_classico(self, l: Luta) -> list[dict[str, Any]]:
        return classico.traduzir(l.entradas, self.visitantes[l.token].combatente)

    def _retrato_classico(self, l: Luta, agora: float) -> dict[str, Any]:
        cb = self.visitantes[l.token].combatente
        r = classico.reproduzir(cb, l.perigo, l.semente, self._log_classico(l), agora, l.patamar, l.ritmo)
        return {"t": r.t, "encerrada": r.encerrada, "venceu": r.venceu,
                "jogador": {"hp": round(r.hp, 1), "hp_max": HP_DO_JOGADOR, "calor": round(r.calor, 1),
                            "pos": [round(r.jogador[0], 3), round(r.jogador[1], 3)],
                            "conjurando": r.conjurando or {"id": "", "inicio": 0.0, "fim": 0.0}, "recarga_global": round(max(0.0, r.gcd_ate - r.t), 2),
                            "recargas": {k: round(v - r.t, 2) for k, v in r.recargas.items()},
                            "recargas_lista": [{"id": k, "resta": round(v - r.t, 2)} for k, v in r.recargas.items()],
                            "defesa": round(max(0.0, r.defesa_ate - r.t), 2)},
                "monstro": {"vida": round(r.vida_do_monstro / r.vida_total, 4), "pos": [round(r.monstro[0], 3), round(r.monstro[1], 3)],
                            "aggro": r.aggro, "atordoado": round(max(0.0, r.atordoado_ate - r.t), 2)},
                "dano": round(r.dano, 1), "eventos": [e for e in r.eventos if e["t"] >= r.t - 2.0]}

    def entradas_classico(self, luta_id: Any, token: Any, novas: Any) -> dict[str, Any]:
        with self.trava:
            l = self._luta(luta_id, token)
            if l.modo != "classico":
                raise ErroDoServico("esta luta não é do modo clássico")
            if l.concluida:
                raise ErroDoServico("luta já concluída", HTTPStatus.CONFLICT)
            if not isinstance(novas, list) or len(l.entradas) + len(novas) > classico.MAX_ENTRADAS:
                raise ErroDoServico("entradas malformadas")
            agora = min(LIMITE_DE_LUTA, self.relogio() - l.inicio)
            anteriores = len(l.entradas)
            try:
                for a in classico.traduzir(novas, self.visitantes[token].combatente):
                    if a["t"] > agora + TOLERANCIA_FUTURO:
                        raise classico.ErroDoClassico("ação do futuro")
                    if a["t"] < agora - TOLERANCIA_ATRASO:
                        raise classico.ErroDoClassico("ação antiga demais")
                l.entradas += novas
                return self._retrato_classico(l, agora)
            except classico.ErroDoClassico as e:
                del l.entradas[anteriores:]
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)

    def _concluir_classico(self, l: Luta, agora: float) -> dict[str, Any]:
        v = self.visitantes[l.token]
        r = classico.reproduzir(v.combatente, l.perigo, l.semente, self._log_classico(l), agora, l.patamar, l.ritmo)
        if not r.encerrada:
            raise ErroDoServico("a luta ainda não terminou", HTTPStatus.CONFLICT)
        l.concluida = True
        v.combatente.calor = max(0.0, r.calor)
        out: dict[str, Any] = {"venceu": r.venceu, "tempo": round(r.t, 2), "dano": round(r.dano, 1), "modo": "classico",
                               "habilidades_usadas": [{"id": h} for h in r.habilidades_usadas]}
        return self._recompensar(l, v, r.venceu, out)


# Contratos permanentes da Guilda: sempre há trabalho de caça no Campo Aberto, mesmo com o quadro do mundo vazio.
CONTRATOS = acervo.fichas(acervo.ler("contratos"), "contrato", {"monstro": str, "zona": str, "abates": int, "recompensa": int, "titulo": str, "texto": str})


# --- HTTP ------------------------------------------------------------------------------
RAIZ_DO_CLIENTE = Path(__file__).resolve().parent.parent / "cliente"


def _manipulador(servico: Servico) -> type[BaseHTTPRequestHandler]:
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        # Cabeçalho e corpo saem juntos, numa escrita só, e sem espera de confirmação (Nagle). Com duas escritas pequenas numa conexão que se reaproveita (o caso
        # do Unreal), a segunda esperava a confirmação da primeira: 40 ms por pedido no Linux e perto de 200 ms no Windows, em TODA ida ao servidor, mesmo local.
        # Quem escreve aos poucos (os eventos) já chama flush() a cada passo.
        wbufsize = 65536
        disable_nagle_algorithm = True

        def log_message(self, *a: Any) -> None:     # silencioso; erros vão na resposta
            pass

        def _json(self, dados: Any, status: int = 200) -> None:
            corpo = json.dumps(dados, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _arquivo(self, caminho: str) -> None:
            rel = "index.html" if caminho in ("", "/") else caminho.lstrip("/").removeprefix("cliente/")
            alvo = (RAIZ_DO_CLIENTE / rel).resolve()
            if RAIZ_DO_CLIENTE.resolve() not in alvo.parents or not alvo.is_file():
                return self._json({"erro": "não encontrado"}, 404)
            corpo = alvo.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", (mimetypes.guess_type(alvo.name)[0] or "application/octet-stream") + "; charset=utf-8"
                             if alvo.suffix in (".html", ".js", ".css") else (mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"))
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _eventos(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            ultimo = servico.eventos[-1]["id"] if servico.eventos else -1
            try:
                self.wfile.write(b": aberto\n\n")
                self.wfile.flush()
                while not servico._parar.is_set():
                    novos = servico.eventos_apos(ultimo, 10.0)
                    if novos:
                        ultimo = novos[-1]["id"]
                        for e in novos:
                            self.wfile.write(f"data: {json.dumps(e, ensure_ascii=False)}\n\n".encode())
                    else:
                        self.wfile.write(f"event: dia\ndata: {servico.ciclo.dia}\n\n".encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            self.close_connection = True

        def do_GET(self) -> None:
            r = urlparse(self.path).path
            try:
                if r == "/api/mundo":
                    return self._json(servico.mundo_publico())
                if r == "/api/regras":
                    return self._json({"regras": regras_publicas(),
                                       "presets": {k: {"nome": p["nome"], "texto": p["texto"]} for k, p in PRESETS.items() if not CAMINHOS[k].no_mundo},
                                       "caminhos": [{"id": c.id, "nome": c.nome, "dom": c.dom, "texto": c.texto, "na_mao": c.na_mao,
                                                     "habilidades": [{"id": h, "nome": HABILIDADES[h].nome, "texto": HABILIDADES[h].texto} for h in c.habilidades]} for c in CAMINHOS.values()],
                                       "licoes": [Servico._info_licao(l["id"]) for l in LICOES],
                                       "forja": Servico.catalogo_da_forja(), "alquimia": Servico.catalogo_da_alquimia()})
                if r == "/api/eventos":
                    return self._eventos()
                if r.startswith("/api/"):
                    return self._json({"erro": "não encontrado"}, 404)
                return self._arquivo(r)
            except ErroDoServico as e:
                return self._json({"erro": str(e)}, e.status)

        def do_POST(self) -> None:
            inicio = time.monotonic()
            try:
                self._post()
            finally:
                gasto = time.monotonic() - inicio
                if gasto > PEDIDO_LENTO:                        # o cliente desiste em 10 s: pedido lento aqui vira "sem resposta" lá
                    print(f"[lento] {urlparse(self.path).path} levou {gasto:.1f} s", file=sys.stderr)

        def _post(self) -> None:
            r = urlparse(self.path).path
            try:
                try:
                    n = int(self.headers.get("Content-Length") or 0)
                except ValueError:
                    n = -1
                if n < 0:
                    self.close_connection = True                # sem saber o tamanho, o resto da conversa não faz sentido
                    raise ErroDoServico("tamanho inválido")
                if n > 2_000_000:
                    self.close_connection = True
                    raise ErroDoServico("corpo grande demais", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                try:
                    d = json.loads(self.rfile.read(n) or b"{}")
                except (ValueError, RecursionError):
                    raise ErroDoServico("JSON inválido")
                if not isinstance(d, dict):
                    raise ErroDoServico("JSON inválido")
                servico.conferir_quem(r, d.get("token"))
                if r == "/api/jogador":
                    return self._json(servico.novo_companheiro(d.get("preset"), d["nivel"]) if "nivel" in d else servico.novo_visitante(d.get("preset", "aprendiz")))
                if r == "/api/perfil":
                    return self._json(servico.perfil_da_tela(d.get("token")))
                if r == "/api/treino/iniciar":
                    return self._json(servico.iniciar_treino(d.get("token"), d.get("licao")))
                if r == "/api/luta/iniciar":
                    return self._json(servico.iniciar_luta(d.get("token"), d.get("zona"), bool(d.get("chefe"))))
                if r == "/api/luta/entradas":
                    return self._json(servico.entradas(d.get("luta"), d.get("token"), d.get("entradas", [])))
                if r == "/api/luta/concluir":
                    return self._json(servico.concluir(d.get("luta"), d.get("token")))
                if r == "/api/guilda":
                    return self._json(servico.quadro_da_guilda(d.get("token"), True))
                if r == "/api/guilda/aceitar":
                    return self._json(servico.aceitar_pedido(d.get("token"), d.get("pedido")))
                if r == "/api/guilda/abandonar":
                    return self._json(servico.abandonar_pedido(d.get("token"), d.get("pedido")))
                if r == "/api/guilda/entregar":
                    return self._json(servico.entregar_pedido(d.get("token"), d.get("pedido")))
                if r == "/api/guilda/vender":
                    return self._json(servico.vender_saque(d.get("token"), d["so"] or {} if "so" in d else None))
                if r == "/api/guilda/risca":
                    return self._json(servico.na_mestra_o_risca(d.get("token"), d.get("pedido") == "unguento"))
                if r == "/api/zona/entrar":
                    return self._json(servico.entrar_na_zona(d.get("token"), d.get("zona")))
                if r == "/api/zona/entradas":
                    return self._json(servico.entradas_da_zona(d.get("zona_viva"), d.get("token"), d.get("entradas", []),
                                                               d.get("desde", 0)))
                if r == "/api/zona/sair":
                    return self._json(servico.sair_da_zona(d.get("zona_viva"), d.get("token")))
                if r == "/api/fornalha/acender":
                    return self._json(servico.acender_fornalha(d.get("token"), d.get("zona_viva")))
                if r == "/api/veio/extrair":
                    return self._json(servico.extrair_veio(d.get("token"), d.get("zona_viva")))
                if r == "/api/fornalha/viajar":
                    return self._json(servico.viajar(d.get("token"), d.get("zona_viva"), d.get("para")))
                if r == "/api/chamado":
                    return self._json(servico.responder_chamado(d.get("token"), d.get("id"), d.get("aceitar")))
                if r == "/api/estrada":
                    return self._json(servico.na_estrada(d.get("token"), d.get("acao"), d.get("caminho")))
                if r == "/api/atributos":
                    return self._json(servico.nos_atributos(d.get("token"), d.get("acao"), d.get("pontos")))
                if r == "/api/jornada":
                    return self._json(servico.seguir_jornada(d.get("token"), d.get("seguir")))
                if r == "/api/jornada/oferta":
                    return self._json(servico.responder_oferta(d.get("token"), d.get("parte"), d.get("aceitar")))
                if r == "/api/mapa":
                    return self._json(servico.mapa(d.get("token")))
                if r == "/api/vestigios/examinar":
                    return self._json(servico.examinar(d.get("zona_viva"), d.get("token"), d.get("vestigio")))
                if r == "/api/observatorio":
                    return self._json(servico.observar(d.get("token"), d.get("aceita"), d.get("teste")))
                if r == "/api/apelido":
                    return self._json(servico.mudar_apelido(d.get("token"), d.get("apelido")))
                if r == "/api/grupo":
                    return self._json(servico.grupo(d.get("token")))
                if r == "/api/grupo/armar":
                    return self._json(servico.armar(d.get("token"), d.get("id"), d.get("obra")))
                if r == "/api/grupo/convidar":
                    return self._json(servico.convidar(d.get("token"), d.get("apelido")))
                if r == "/api/grupo/aceitar":
                    return self._json(servico.aceitar_convite(d.get("token"), d.get("grupo")))
                if r == "/api/grupo/recusar":
                    return self._json(servico.recusar_convite(d.get("token"), d.get("grupo")))
                if r == "/api/grupo/palavra":
                    return self._json(servico.dar_palavra(d.get("token"), d.get("id")))
                if r == "/api/grupo/sair":
                    return self._json(servico.sair_do_grupo(d.get("token")))
                if r == "/api/conversa":
                    return self._json(servico.dizer(d.get("token"), d.get("canal", "perto"), d.get("texto"), d.get("para")))
                if r == "/api/conversa/sussurros":
                    return self._json(servico.aceitar_sussurros(d.get("token"), d.get("de")))
                if r == "/api/conversa/silenciar":
                    return self._json(servico.silenciar(d.get("token"), d.get("id"), d.get("silenciar", True)))
                if r == "/api/conversa/denunciar":
                    return self._json(servico.denunciar(d.get("token"), d.get("id"), d.get("motivo")))
                if r == "/api/classico/iniciar":
                    return self._json(servico.iniciar_classico(d.get("token"), d.get("zona"), bool(d.get("chefe"))))
                if r == "/api/classico/entradas":
                    return self._json(servico.entradas_classico(d.get("luta"), d.get("token"), d.get("entradas", [])))
                if r == "/api/classico/concluir":
                    return self._json(servico.concluir(d.get("luta"), d.get("token")))
                if r == "/api/forja/iniciar":
                    return self._json(servico.iniciar_forja(d.get("token"), d.get("receita"), d.get("material"),
                                                            d.get("dispositivo", "mouse"), d.get("complemento", "")))
                if r == "/api/forja/oficina":
                    return self._json(servico.oficina(d.get("token")))
                if r == "/api/forja/entradas":
                    return self._json(servico.entradas_da_forja(d.get("forja"), d.get("token"), d.get("entradas", [])))
                if r == "/api/arma/empunhar":
                    return self._json(servico.empunhar(d.get("token"), d.get("obra")))
                if r == "/api/arma/consertar":
                    return self._json(servico.consertar(d.get("token"), d.get("obra")))
                if r == "/api/informante":
                    return self._json(servico.informante(d.get("token"), d.get("zona_viva"), d.get("acao", "ouvir"), d.get("sobre")))
                if r == "/api/pedreira":
                    return self._json(servico.pedreira(d.get("token"), d.get("zona_viva"), d.get("acao", "ver"), d.get("obra")))
                if r == "/api/casebre":
                    return self._json(servico.casebre(d.get("token"), d.get("zona_viva"), d.get("acao", "ver"), d.get("material"), d.get("raridade"), d.get("quantos", 1)))
                if r == "/api/arma/complemento":
                    return self._json(servico.prender(d.get("token"), d.get("obra"), d.get("material", "")))
                if r == "/api/arma/engastar":
                    return self._json(servico.engastar(d.get("token"), d.get("obra"), d.get("material"), d.get("raridade")))
                if r == "/api/forja/concluir":
                    return self._json(servico.concluir_forja(d.get("forja"), d.get("token")))
                if r == "/api/alquimia/iniciar":
                    return self._json(servico.iniciar_alquimia(d.get("token"), d.get("receita"), d.get("dispositivo", "mouse")))
                if r == "/api/alquimia/entradas":
                    return self._json(servico.entradas_da_alquimia(d.get("bancada"), d.get("token"), d.get("entradas", [])))
                if r == "/api/alquimia/concluir":
                    return self._json(servico.concluir_alquimia(d.get("bancada"), d.get("token")))
                if r == "/api/producao":
                    return self._json(servico.fila_de_producao(d.get("token")))
                if r == "/api/producao/iniciar":
                    return self._json(servico.iniciar_lote(d.get("token"), d.get("receita"), d.get("pecas")))
                if r == "/api/producao/retirar":
                    return self._json(servico.retirar_lote(d.get("token"), d.get("lote")))
                if r == "/api/producao/cancelar":
                    return self._json(servico.cancelar_lote(d.get("token"), d.get("lote")))
                if r == "/api/encomenda":
                    return self._json(servico.encomenda_ver(d.get("token")))
                if r == "/api/encomenda/preco":
                    return self._json(servico.encomenda_preco(d.get("token"), d.get("receita"), d.get("nota_min"), d.get("raridade_min"), d.get("reagentes")))
                if r == "/api/encomenda/publicar":
                    return self._json(servico.encomenda_publicar(d.get("token"), d.get("receita"), d.get("nota_min"), d.get("raridade_min"), d.get("reagentes"),
                                                                 d.get("ouro"), d.get("para"), d.get("reabrir", False)))
                if r == "/api/encomenda/aceitar":
                    return self._json(servico.encomenda_aceitar(d.get("token"), d.get("id")))
                if r == "/api/encomenda/recusar":
                    return self._json(servico.encomenda_recusar(d.get("token"), d.get("id")))
                if r == "/api/encomenda/cancelar":
                    return self._json(servico.encomenda_cancelar(d.get("token"), d.get("id")))
                if r == "/api/encomenda/entregar":
                    return self._json(servico.encomenda_entregar(d.get("token"), d.get("id"), d.get("obra")))
                if r == "/api/fundicao/ver":
                    return self._json(servico.fundicao_ver(d.get("token")))
                if r == "/api/fundicao":
                    return self._json(servico.fundir(d.get("token"), d.get("produto"), d.get("vezes", 1)))
                if r == "/api/leilao":
                    return self._json(servico.leilao_ver(d.get("token"), d.get("pagina", 0), d.get("receita", ""), d.get("raridade", "")))
                if r == "/api/leilao/anunciar":
                    return self._json(servico.leilao_anunciar(d.get("token"), d.get("obra"), d.get("dias"), d.get("compre_ja", False)))
                if r == "/api/leilao/lance":
                    return self._json(servico.leilao_lance(d.get("token"), d.get("lote"), d.get("valor")))
                if r == "/api/leilao/comprar":
                    return self._json(servico.leilao_comprar(d.get("token"), d.get("lote")))
                if r == "/api/leilao/cancelar":
                    return self._json(servico.leilao_cancelar(d.get("token"), d.get("lote")))
                if r == "/api/obra/vender":
                    return self._json(servico.vender_obra_de_lote(d.get("token"), d.get("obra")))
                if r == "/api/alquimia/vender":
                    return self._json(servico.vender_frasco(d.get("token"), d.get("frasco")))
                if r == "/api/alquimia/usar":
                    return self._json(servico.usar_frasco(d.get("token"), d.get("frasco"), d.get("obra")))
                return self._json({"erro": "não encontrado"}, 404)
            except ErroDoServico as e:
                if MOTIVO_TECNICO.search(str(e)):
                    print(f"[recusado] {r}: {e}", file=sys.stderr)
                try:
                    return self._json({"erro": str(e)}, int(e.status))
                except ConnectionError:
                    self.close_connection = True
            except ConnectionError:                             # quem pediu foi embora (fechou, cancelou ou estourou o tempo dele)
                self.close_connection = True
            except Exception:                                   # erro nosso: quem joga recebe uma resposta, e nós, o rastro
                print(f"[erro] {r}\n{traceback.format_exc()}", file=sys.stderr)
                try:
                    return self._json({"erro": "algo deu errado por aqui"}, 500)
                except ConnectionError:
                    self.close_connection = True

    return H


class _Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True
    request_queue_size = 128          # o padrão (5) derruba conexões quando muitos chegam no mesmo instante


def criar_servidor(servico: Servico, host: str = "127.0.0.1", porta: int = 8765) -> ThreadingHTTPServer:
    return _Servidor((host, porta), _manipulador(servico))
