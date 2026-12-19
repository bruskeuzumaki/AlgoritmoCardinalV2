"""A conversa entre quem joga: por perto, no grupo, aos gritos e ao pé do ouvido, com filtro antes de qualquer pessoa ler.

  - O que nunca passa (ofensa a quem a pessoa é, assédio, telefone, documento, endereço, link) é recusado, e quem escreveu sabe por quê.
    O texto recusado não é guardado em lugar nenhum.
  - Palavrão comum é coberto. Quem quiser ler como foi dito desliga isso nas próprias opções: o jogo é para 16 anos.
  - Disfarce conta: acento, número no lugar de letra, letra repetida, letras separadas por espaço ou ponto, telefone partido em várias mensagens.
  - Cada um pode silenciar qualquer pessoa, para sempre, e denunciar. A denúncia leva junto o que quem denuncia ouviu.
  - Sussurro ninguém em volta vê, então tem guarda própria: cada um diz de quem aceita, e quem mal chegou não sussurra a desconhecido.
  - Só a conversa denunciada vai para o banco. O resto mora na memória, por pouco tempo.
As palavras ficam em mundos/<mundo>/conversa.json. Um filtro de palavras erra para os dois lados; por isso existem o silêncio e a denúncia.
"""

from __future__ import annotations

import re
import unicodedata
from collections import deque
from typing import Any, Iterable, Optional

from . import acervo

CANAIS = ("perto", "grupo", "grito", "sussurro")
TAMANHO = 180                        # letras
PERTO = 32.0                         # m: até onde a voz chega
GRITO, GRITO_CADA = 96.0, 12.0        # m, s: o grito vai três vezes mais longe, e cansa a garganta
QUEM_SUSSURRA = ("todos", "grupo", "ninguem")
DESCONHECIDOS, EM_QUANTO = 4, 600.0  # a quantas pessoas sem laço dá para sussurrar, em quantos segundos: anúncio se faz assim
NOVATO = 3                           # abates: antes disso, a conversa é mais devagar (é quem se cria para encher a praça de anúncio)
RITMO, RITMO_DE_NOVATO = (5, 10.0), (2, 10.0)       # mensagens em segundos
REPETIDA = 20.0                      # s
JUNTA_NUMEROS = 45.0                 # s: telefone partido em pedaços ainda é telefone
OUVIDAS = 30                         # o que cada um ainda lembra ter ouvido, para uma denúncia
QUANTOS_CALAM, JANELA, DESCANSO = 3, 3600.0, 1800.0      # denúncias de pessoas sem laço entre si, em quanto tempo, e quanto a voz descansa
MOTIVOS = ("ofensa", "assedio", "anuncio", "dado_pessoal", "outro")
MAX_SILENCIADOS = 300

_TROCAS = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a", "$": "s", "!": "i", "|": "i"})
_LINK = re.compile(r"https?:|www\.|\b[\w-]{2,}\.(?:com|net|org|gg|io|ly|app|tv|xyz|site|online|link|shop|br)\b|\bponto com\b", re.I)
_EMAIL = re.compile(r"\S+\s?@\s?[\w-]+\s?\.\s?\w{2,}|\barroba\b.*\bponto\b", re.I)
_DIGITOS = re.compile(r"(?:\d[\s().,+/_-]*){8,}")
_RUA = re.compile(r"\b(?:rua|avenida|av\.?|travessa|alameda|rodovia)\s+[^\d]{2,40}\d{1,5}\b", re.I)
_NUMEROS = {"zero": "0", "um": "1", "dois": "2", "tres": "3", "quatro": "4", "cinco": "5", "seis": "6", "meia": "6", "sete": "7", "oito": "8", "nove": "9"}


class Recusada(Exception):
    """A mensagem não sai. `motivo` é a chave em "recusas"."""

    def __init__(self, motivo: str) -> None:
        super().__init__(RECUSAS[motivo])
        self.motivo = motivo


def _chapa(s: str) -> str:
    """Sem acento, sem caixa, sem número no lugar de letra, sem letra repetida."""
    s = "".join(c for c in unicodedata.normalize("NFKD", re.sub(r"[!|]+(?=\s|$)", "", s).casefold()) if not unicodedata.combining(c)).translate(_TROCAS)
    return re.sub(r"(.)\1+", r"\1", re.sub(r"[^a-z ]", "", s))


def conferir(d: Any) -> tuple[frozenset[str], frozenset[str], frozenset[str], dict[str, str]]:
    if not isinstance(d, dict) or set(d) != {"nunca", "pessoal", "cobrir", "recusas"}:
        raise acervo.ErroNoAcervo("conversa: precisa de nunca, pessoal, cobrir e recusas, e só deles")
    for k in ("nunca", "pessoal", "cobrir"):
        if not isinstance(d[k], list) or not all(isinstance(x, str) and _chapa(x).strip() for x in d[k]):
            raise acervo.ErroNoAcervo(f"conversa: {k} é uma lista de palavras")
    precisa = {"nunca", "dado", "endereco", "depressa", "repetida", "calado", "vazia", "grito", "novato", "muitos"}
    if not isinstance(d["recusas"], dict) or set(d["recusas"]) != precisa or not all(isinstance(x, str) and x for x in d["recusas"].values()):
        raise acervo.ErroNoAcervo(f"conversa: recusas precisa de {', '.join(sorted(precisa))}")
    return frozenset(map(_chapa, d["nunca"])), frozenset(map(_chapa, d["pessoal"])), frozenset(map(_chapa, d["cobrir"])), d["recusas"]


NUNCA, PESSOAL, COBRIR, RECUSAS = conferir(acervo.ler("conversa"))


def _pedacos(palavras: list[str]) -> Iterable[tuple[int, int, str]]:
    """(de, até, como soa): cada palavra, cada grupo de até quatro, e as letras soltas juntas."""
    chapas = [_chapa(p) for p in palavras]
    for i in range(len(chapas)):
        for n in range(1, 5):
            if i + n <= len(chapas):
                yield i, i + n, " ".join(x for x in chapas[i:i + n] if x)
    i = 0
    while i < len(chapas):
        f = i
        while f < len(chapas) and len(chapas[f]) == 1:
            f += 1
        if f - i >= 2:
            for a in range(i, f - 1):                            # "e o c u": a palavra pode começar no meio das letras soltas
                for b in range(a + 2, f + 1):
                    if b - a >= 3 or (a, b) == (i, f):
                        yield a, b, re.sub(r"(.)\1+", r"\1", "".join(chapas[a:b]))
        i = max(f, i + 1)


def _e_uma(soa: str, lista: frozenset[str]) -> bool:
    return soa in lista or soa.endswith("s") and soa[:-1] in lista


def limpar(texto: Any) -> str:
    """Uma linha só, sem caractere invisível (que serve para disfarçar e para quebrar a tela dos outros)."""
    if not isinstance(texto, str) or len(texto) > 4 * TAMANHO:
        raise Recusada("vazia")
    s = "".join(c for c in unicodedata.normalize("NFC", re.sub(r"\s", " ", texto)) if unicodedata.category(c)[0] != "C")
    s = re.sub(r"([^\w\s])\1{3,}", r"\1\1\1", re.sub(r"(\w)\1{5,}", r"\1\1\1", s))
    s = " ".join(s.split())[:TAMANHO].strip()
    if not s:
        raise Recusada("vazia")
    return s


def _numeros(s: str) -> str:
    """Só os algarismos, contando os escritos por extenso."""
    return "".join(_NUMEROS.get(p, "".join(c for c in p if c.isdigit())) for p in
                   "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c)).replace("-", " ").split())


def _por_extenso(s: str) -> int:
    seguidos = maior = 0
    for p in "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c)).replace(",", " ").replace("-", " ").split():
        seguidos = seguidos + 1 if p in _NUMEROS or p.isdigit() else 0
        maior = max(maior, seguidos)
    return maior


def filtrar(s: str) -> str:
    """Devolve o texto com os palavrões cobertos, ou recusa."""
    if _EMAIL.search(s) or _DIGITOS.search(s) or _RUA.search(s) or _por_extenso(s) >= 8:
        raise Recusada("dado")
    if _LINK.search(s):
        raise Recusada("endereco")
    palavras = s.split(" ")
    cobre: set[int] = set()
    for de, ate, soa in _pedacos(palavras):
        if _e_uma(soa, NUNCA):
            raise Recusada("nunca")
        if _e_uma(soa, PESSOAL):
            raise Recusada("dado")
        if _e_uma(soa, COBRIR):
            cobre.update(range(de, ate))
    return " ".join("*" * min(6, max(3, len(p))) if i in cobre else p for i, p in enumerate(palavras))


class Conversa:
    """O que se lembra enquanto o servidor está ligado."""

    def __init__(self) -> None:
        self._ritmo: dict[str, deque[float]] = {}
        self._ultima: dict[str, tuple[float, str]] = {}
        self._algarismos: dict[str, tuple[float, str]] = {}
        self._ouviu: dict[str, deque[dict[str, Any]]] = {}
        self._denuncias: dict[str, dict[str, tuple[float, str]]] = {}   # pid -> quem denunciou -> (quando, o grupo dele)
        self._descansa: dict[str, float] = {}                         # pid -> até quando
        self._gritou: dict[str, float] = {}
        self._encerrou: dict[str, float] = {}                         # quando a pessoa mudou de ideia sobre ouvir sussurros
        self._sussurrou: dict[str, dict[str, float]] = {}             # quem -> a quem -> quando

    def pode_gritar(self, pid: str, agora: float) -> None:
        if agora - self._gritou.get(pid, -1e9) < GRITO_CADA:
            raise Recusada("grito")

    def gritou(self, pid: str, agora: float) -> None:
        self._gritou[pid] = agora

    def respondendo(self, pid: str, para: str, agora: float) -> bool:
        """A outra pessoa sussurrou a esta há pouco: responder sempre pode."""
        quando = self._sussurrou.get(para, {}).get(pid, -1e9)
        return agora - quando <= EM_QUANTO and quando > self._encerrou.get(para, -1e9)

    def encerrar_sussurros(self, pid: str, agora: float) -> None:
        """Quem muda de ideia sobre ouvir sussurros não deve resposta a ninguém. O limite de desconhecidos continua contando."""
        self._encerrou[pid] = agora

    def pode_sussurrar(self, pid: str, para: str, conhecido: bool, novato: bool, agora: float) -> None:
        if conhecido or self.respondendo(pid, para, agora):
            return
        if novato:
            raise Recusada("novato")
        recentes = {p for p, t in self._sussurrou.get(pid, {}).items() if agora - t <= EM_QUANTO}
        if para not in recentes and len(recentes) >= DESCONHECIDOS:
            raise Recusada("muitos")

    def sussurrou(self, pid: str, para: str, agora: float) -> None:
        dele = {p: t for p, t in self._sussurrou.get(pid, {}).items() if agora - t <= EM_QUANTO}
        self._sussurrou[pid] = {**dele, para: agora}

    def dizer(self, pid: str, texto: Any, agora: float, novato: bool) -> tuple[str, str]:
        """(coberto, como foi dito). Recusada se não pode sair."""
        if agora < self._descansa.get(pid, 0.0):
            raise Recusada("calado")
        s = limpar(texto)
        quantas, tempo = RITMO_DE_NOVATO if novato else RITMO
        fila = self._ritmo.setdefault(pid, deque())
        while fila and agora - fila[0] > tempo:
            fila.popleft()
        if len(fila) >= quantas:
            raise Recusada("depressa")
        fila.append(agora)                                            # a recusada também conta: ninguém testa o filtro à vontade
        coberto = filtrar(s)
        quando, antes = self._algarismos.get(pid, (-1e9, ""))
        so_numeros = _numeros(s) if sum(c.isalpha() for c in s) <= 2 or _por_extenso(s) >= 2 else ""
        junto = (antes if agora - quando <= JUNTA_NUMEROS else "") + so_numeros
        if so_numeros:
            self._algarismos[pid] = (agora, junto[-12:])
            if len(junto) >= 8:
                raise Recusada("dado")
        quando, antes = self._ultima.get(pid, (-1e9, ""))
        if _chapa(s) == antes and antes and agora - quando <= REPETIDA:
            raise Recusada("repetida")
        self._ultima[pid] = (agora, _chapa(s))
        return coberto, s

    def ouviu(self, quem: str, fala: dict[str, Any]) -> None:
        self._ouviu.setdefault(quem, deque(maxlen=OUVIDAS)).append(fala)

    def lembra(self, quem: str, de: str) -> list[dict[str, Any]]:
        """O que esta pessoa ouviu há pouco, se nisso há alguma fala de `de`."""
        # sussurro de uma terceira pessoa é dela: não vai junto numa denúncia que não é sobre ela
        tudo = [f for f in self._ouviu.get(quem, ()) if f["canal"] != "sussurro" or {f["de"], f.get("com")} == {quem, de}]
        return tudo if any(f["de"] == de for f in tudo) else []

    def denunciado(self, pid: str, por: str, grupo: Optional[str], agora: float) -> bool:
        """Anota. Verdadeiro se a voz dele descansa a partir de agora. Um grupo inteiro vale por uma pessoa só."""
        dele = self._denuncias.setdefault(pid, {})
        dele[por] = (agora, grupo or por)
        recentes = {g for t, g in dele.values() if agora - t <= JANELA}
        if len(recentes) < QUANTOS_CALAM:
            return False
        self._descansa[pid] = agora + DESCANSO
        dele.clear()
        return True

    def esquecer(self, pid: str) -> None:
        for d in (self._ritmo, self._ultima, self._algarismos, self._ouviu):         # grito e sussurro ficam: sair e voltar não zera o limite
            d.pop(pid, None)
