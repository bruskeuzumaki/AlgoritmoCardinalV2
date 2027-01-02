"""A jornada: o que fazer agora, e o que vem depois, para quem acabou de acordar na estrada.

Nove passos que levam da vila ao Pouso, e mais duas partes, que trazem de volta da estrada até a porta do Depósito, usando só o que o mundo
já tem. Um passo de cada vez: uma frase na tela e uma marca no mapa.
  - O tutorial anda sozinho. As outras partes alguém oferece, e a pessoa aceita ou recusa: a oferta recusada espera, sem custo, com quem a fez.
  - Não tranca nada. Quem faz o mundo noutra ordem encontra o passo já cumprido, e quem não quer ser guiado dispensa.
  - Quem diz que um passo foi cumprido é o que a pessoa fez, e não um botão.
  - Segredo nunca entra aqui: a jornada mostra a estrada, não o que há fora dela.
Os textos moram em historia.JORNADA, na mesma ordem.
"""

from __future__ import annotations

import math
from typing import Any, Iterable, Optional

from . import andar, estrada, informante, mapa, masmorra
from .historia import CINZAL_SABE, CONTE_A_MESTRA, DEPOIS_DO_CAPITULO, FALTA_NIVEL, FAZER, FAZER_NO_CINZAL, FIM_DO_CAPITULO, JORNADA, MESTRA_E_O_NO, NO_FUNDO_COM_ELES, OFERTAS, PROCURE

MESTRA, OFICINA = (p for _, _, p in mapa.DA_VILA)
PERTO_DA_MESTRA = 4.6
ABATES = 3
METROS_COM_A_CARAVANA = 40.0
MOEDAS_NO_FIM = 30                                              # em Ória, onde o tutorial acaba
CONTOU = "contou_do_fundo"                 # o fato de quem já contou à Mestra o que viu lá embaixo
LAMINAS = ("faca", "espada_curta", "cajado", "arco", "sino")      # a arma de cada um: quem já escolheu o caminho forja a sua
VERSAO = 3                                                      # 2: o passo do veio entrou no índice 3. 3: as partes que se oferecem, e a conta de cada campo
TUTORIAL = ("mestra", "caca", "venda", "veio", "lamina", "lobo", "fornalha", "caravana", "oria")
PASSOS = (*TUTORIAL, "fogo_pouso", "campina", "cinzal", "fogo_lago", "prova", "bosque", "dentes", "pedreira",
          "melhor", "charneca", "livro", "lombada", "classe", "porta", "dupla", "fundo")      # passo novo entra no fim: o personagem guarda o índice
VEIO_NO_INDICE = PASSOS.index("veio")
PARTES: tuple[tuple[str, str, int, int], ...] = (               # (id, quem oferece, do passo, até antes do passo)
    ("ferreiro", "oria", len(TUTORIAL), PASSOS.index("melhor")), ("volta", "mestra", PASSOS.index("melhor"), len(PASSOS)))
CACA = {"campina": (6, 12), "bosque": (5, 24), "dentes": (5, 34), "charneca": (6, 12), "lombada": (3, 20)}      # campo: (quantos do bicho dele, moedas), como no chamado de lá
PAGA = {**{c: m for c, (_, m) in CACA.items()}, "cinzal": 28}      # moedas ao cumprir: as do chamado do mesmo campo, que descansa enquanto isso
FOGO = {"fogo_pouso": "pouso", "fogo_lago": "lago", "pedreira": "pedreira"}
TREMEM = ("mestra", "fogo_lago", "fundo")                                # o que se diz ao cumprir fala do chão que bate, e ele bate
BOA = estrada.BOA                                               # quem já começou com uma peça boa não precisa vencê-la: qualquer outra inteira serve
PERTO_DA_PORTA = 6.0
DA_DUPLA = 2                                                    # "Pão para três" se cumpre com os dois da porta no grupo
XP_DA_PARTE = 4.0                                               # por passo depois do tutorial. Boa lâmina dá mais poder, e mais poder, menos experiência por bicho: com 3 (o do tutorial), quem forjava bem parava no nível 7
_R = {r.id: r for r in mapa.REGIOES["campo_aberto"]}
_F = {f.id: f for f in andar.FORNALHAS}
ONDE: dict[str, tuple[andar.Ponto, float]] = {                 # a marca: um ponto, ou um campo largo
    "mestra": (MESTRA, 0.0), "caca": (_R["baixada"].centro, _R["baixada"].raio), "venda": (MESTRA, 0.0), "veio": (andar.VEIOS[0].pos, 0.0), "lamina": (OFICINA, 0.0),
    "lobo": (_R["mata"].centro, _R["mata"].raio), "fornalha": (_F["encruzilhada"].pos, 0.0), "oria": (informante.POSTO, 0.0),
    **{c: (_R[c].centro, _R[c].raio) for c in PAGA}, **{p: (_F[f].pos, 0.0) for p, f in FOGO.items()},
    "melhor": (OFICINA, 0.0), "livro": (MESTRA, 0.0), "porta": (masmorra.DIANTE_DA_BOCA, 0.0), "dupla": (masmorra.DIANTE_DA_BOCA, 0.0), "fundo": (masmorra.DIANTE_DA_BOCA, 0.0)}      # provar e escolher se fazem em qualquer lugar: sem marca


def nova() -> dict[str, Any]:
    return {"passo": 0, "fatos": [], "dispensada": False, "v": VERSAO, "partes": {}, "conta": {}}


def comecar_em(dela: dict[str, Any], passo: str) -> None:
    """Só para testar: a pessoa acorda neste passo, com as ofertas de antes dele aceitas."""
    dela["passo"] = PASSOS.index(passo)
    if dela["passo"] >= len(TUTORIAL):
        dela["fatos"].append("fim")
    dela["partes"] = {quem: "aceita" for quem, _, de, _ in PARTES if de <= dela["passo"]}


def viver(dela: dict[str, Any], fato: str) -> None:
    if (fato in PASSOS or fato == "ferro_da_pedreira") and fato not in dela["fatos"]:
        dela["fatos"].append(fato)


def ao_lado_da_caravana(dela: dict[str, Any], mais: float = 0.0) -> float:
    """Metros andados ao lado da carroça, somados entre viagens e guardados com a pessoa."""
    if mais > 0.0:
        dela["conta"]["caravana"] = round(dela["conta"].get("caravana", 0.0) + mais, 2)
    return dela["conta"].get("caravana", 0.0)


def contou_do_fundo(dela: dict[str, Any]) -> bool:
    """Está diante da Mestra: é agora que ela ouve do martelo? Verdadeiro uma vez só, depois do fim do capítulo."""
    if dela["passo"] < len(PASSOS) or CONTOU in dela["fatos"]:
        return False
    dela["fatos"].append(CONTOU)
    return True


def agora(dela: dict[str, Any]) -> str:
    """O nome do passo em que a pessoa está andando; vazio se acabou, se dispensou ou se a parte ainda espera um sim."""
    n = dela["passo"]
    return PASSOS[n] if n < len(PASSOS) and not dela["dispensada"] and _aceita(dela, n) else ""


def no_fundo(dela: dict[str, Any]) -> bool:
    """O que falta é o que há no fundo do Depósito? Quem desceu sem chamar a dupla também está aqui."""
    return agora(dela) in ("dupla", "fundo")


def parte_de(n: int) -> Optional[int]:
    """Qual das partes oferecidas tem o passo `n`; nenhuma, no tutorial e depois do fim."""
    return next((i for i, (_, _, de, ate) in enumerate(PARTES) if de <= n < ate), None)


def _aceita(dela: dict[str, Any], n: int) -> bool:
    p = parte_de(n)
    return p is None or dela["partes"].get(PARTES[p][0]) == "aceita"


def oferta(dela: dict[str, Any]) -> Optional[int]:
    """A parte que está à espera de resposta (ou de a pessoa mudar de ideia)."""
    return None if _aceita(dela, dela["passo"]) else parte_de(dela["passo"])


def responder(dela: dict[str, Any], aceitar: bool, primeira: Optional[float] = None) -> None:
    """O sim ou o não à parte de agora. `primeira`: a nota da primeira lâmina de quem forjou antes de a jornada guardar isso."""
    p = parte_de(dela["passo"])
    if p is None:
        return
    dela["partes"][PARTES[p][0]] = "aceita" if aceitar else "recusada"
    if aceitar:
        dela["dispensada"] = False
        if primeira is not None:
            dela.setdefault("primeira", primeira)


def abateu(dela: dict[str, Any], campo: str, monstro: str) -> None:
    """Conta só o bicho do campo, e só enquanto é esse o passo: cada lugar tem a sua vez de contar o que sabe."""
    if agora(dela) == campo and campo in CACA and _R[campo].nativo == monstro:
        dela["conta"][campo] = min(CACA[campo][0], dela["conta"].get(campo, 0) + 1)


def forjou(dela: dict[str, Any], nota: float, primeira: Optional[float] = None) -> None:
    """Uma lâmina inteira, ao vivo. A primeira que a pessoa ainda tem fica de régua para a que se pede depois."""
    regua = dela.setdefault("primeira", nota if primeira is None else primeira)
    if agora(dela) == "melhor" and (nota > regua or regua >= BOA or nota == regua):      # igual só na mesma peça: quem nunca tinha forjado não faz duas
        viver(dela, "melhor")


def falou_com_a_mestra(dela: dict[str, Any]) -> None:
    viver(dela, "mestra")
    if agora(dela) == "livro":
        viver(dela, "livro")


def bateu_no_veio(dela: dict[str, Any], veio: str) -> None:
    """Vale o golpe, e não o que caiu: o veio é do mundo, e pode estar seco por causa dos outros."""
    if veio == "pedreira" and agora(dela) == "pedreira":
        viver(dela, "ferro_da_pedreira")


def _feito(passo: str, dela: dict[str, Any], abates: int, moedas: int, obras: Iterable[dict[str, Any]], pid: str, fornalhas: Iterable[str], ouvido: dict[str, Any], ferro: bool = False,
           subida: Optional[dict[str, Any]] = None, pos: Optional[andar.Ponto] = None, chamados: int = 0, martelo: bool = False) -> bool:
    if passo in dela["fatos"]:
        return True
    if passo in CACA:
        return dela["conta"].get(passo, 0) >= CACA[passo][0]
    if passo in FOGO:
        return FOGO[passo] in fornalhas and (passo != "pedreira" or "ferro_da_pedreira" in dela["fatos"])
    if passo in ("prova", "classe"):                             # personagem de antes da estrada já nasceu com a classe
        return not subida or subida["degrau"] != "aprendiz" or (passo == "prova" and bool(subida["prova"]))
    if passo == "porta":
        return pos is not None and math.dist(pos, masmorra.DIANTE_DA_BOCA) <= PERTO_DA_PORTA
    if passo == "dupla":
        return chamados >= DA_DUPLA or martelo                   # quem já foi ao fundo sem eles não volta à porta para chamá-los
    if passo == "fundo":                                         # a jornada só anda no campo: isto se cumpre ao voltar
        return martelo
    if passo == "caca":
        return abates >= ABATES
    if passo == "venda":
        return moedas > 0
    if passo == "veio":                                          # quem já tem ferro, ou já forjou, não precisa que lhe mostrem de onde ele vem
        return ferro or any(o["autor"] == pid for o in obras)
    if passo == "lamina":
        return any(o["autor"] == pid and o["receita"] in LAMINAS and not o["trincou"] for o in obras)
    if passo == "fornalha":
        return "encruzilhada" in fornalhas
    if passo == "caravana":                                      # quem chegou ao Pouso por conta própria não volta atrás por ela
        return "oria" in dela["fatos"] or bool(ouvido["contou"] or ouvido["sabe"])
    return passo == "oria" and bool(ouvido["contou"] or ouvido["sabe"])


def andar_nela(dela: dict[str, Any], **vida: Any) -> int:
    """Avança até o primeiro passo por fazer. Devolve quantos se cumpriram agora."""
    antes = dela["passo"]
    while dela["passo"] < len(PASSOS) and _aceita(dela, dela["passo"]) and _feito(PASSOS[dela["passo"]], dela, **vida):
        dela["passo"] += 1
    return dela["passo"] - antes


def _quanto(passo: str, dela: dict[str, Any], abates: int, metros: float, nivel: int, fornalhas: Iterable[str], chamados: int = 0) -> tuple[int, int]:
    """Quanto do passo já está feito, e de quanto. O que se cumpre de uma vez só vai de 0 a 1."""
    if passo == "caca":
        return min(abates, ABATES), ABATES
    if passo == "caravana":
        return min(int(metros), int(METROS_COM_A_CARAVANA)), int(METROS_COM_A_CARAVANA)
    if passo == "cinzal":
        return (len(_cinzal(dela)["rastros"]), 3) if _no_cinzal(dela) is None else (0, 1)
    if passo in CACA:
        return dela["conta"].get(passo, 0), CACA[passo][0]
    if passo == "pedreira":
        return int("pedreira" in fornalhas) + int("ferro_da_pedreira" in dela["fatos"]), 2
    if passo == "dupla":
        return min(chamados, DA_DUPLA), DA_DUPLA
    if passo in NIVEL and nivel < NIVEL[passo]:
        return nivel, NIVEL[passo]
    return 0, 1


def _cinzal(dela: dict[str, Any]) -> dict[str, Any]:
    return dela.get("cinzal") or {"rastros": [], "rendeu": False, "fim": ""}


def _no_cinzal(dela: dict[str, Any]) -> Optional[str]:
    """O que se pede ali agora; nada, enquanto ainda faltam rastros. Quem conta a história é cinzal.py."""
    d = _cinzal(dela)
    return FAZER_NO_CINZAL[2] if d["fim"] else FAZER_NO_CINZAL[1] if d["rendeu"] else FAZER_NO_CINZAL[0] if len(d["rastros"]) >= 3 else None


def _pergunta(dela: dict[str, Any], passo: str) -> str:
    """O que a pessoa ainda não sabe: fica no painel até a próxima descoberta, e a do Cinzal a leva até o lago."""
    d = _cinzal(dela)
    if passo == "fogo_lago" and d["fim"]:
        return CINZAL_SABE["avental"][1]
    if passo != "cinzal":
        return ""
    return CINZAL_SABE["escolha"][1] if d["rendeu"] else CINZAL_SABE[d["rastros"][-1]][1] if d["rastros"] else ""


NIVEL = {"prova": estrada.PROVA, "classe": estrada.ESCOLHE}


def para_ver(dela: dict[str, Any], caravana: Optional[andar.Ponto] = None, abates: int = 0, metros: float = 0.0, nivel: int = estrada.ESCOLHE,
             fornalhas: Iterable[str] = (), chamados: int = 0, com_eles: str = "", ha_dupla: bool = True) -> Optional[dict[str, Any]]:
    """O passo de agora, a oferta que espera resposta, ou nada, se a pessoa dispensou a guia.

    `com_eles`: a tarefa de quem já tem a dupla no grupo (armar, ou descer); vazia, se não tem.
    `quieta`: a oferta foi recusada. Fica no mapa e na boca de quem a fez, e sai do caminho."""
    n, p = dela["passo"], parte_de(dela["passo"])
    if dela["dispensada"] and (p is None or _aceita(dela, n)):       # dispensou depois do fim, e o capítulo cresceu: continua sem guia
        return None
    if n >= len(PASSOS):                                         # o capítulo acabou: a tela não fica vazia, e não manda a lugar nenhum
        titulo, _, texto = JORNADA[-1]
        falta = CONTOU not in dela["fatos"]                      # antes do mundo aberto, a conversa com quem a mandou lá
        return _ver("depois", 1, 1, titulo, NO_FUNDO_COM_ELES[1] if com_eles else texto, CONTE_A_MESTRA if falta else DEPOIS_DO_CAPITULO, (0, 1), ONDE["mestra"] if falta else None)
    if PASSOS[n] == "dupla" and not ha_dupla and _aceita(dela, n):      # onde ninguém espera na porta, a tela não manda chamar quem não existe
        n += 1
    if p is not None and not _aceita(dela, n):
        titulo, texto, sim, nao, recusou = OFERTAS[p]
        quem = PARTES[p][1]
        return {**_ver("oferta", 1, 1, titulo, texto, PROCURE[p], (0, 1), ONDE["oria" if quem == "oria" else "mestra"]),
                "quieta": dela["dispensada"] or dela["partes"].get(PARTES[p][0]) == "recusada",
                "oferta": {"parte": PARTES[p][0], "quem": quem, "titulo": titulo, "texto": texto, "aceitar": sim, "recusar": nao, "recusou": recusou}}
    passo, (titulo, texto, _) = PASSOS[n], JORNADA[n]
    de, ate = (0, len(TUTORIAL)) if p is None else PARTES[p][2:]
    fazer = FALTA_NIVEL[passo].format(n=NIVEL[passo]) if passo in NIVEL and nivel < NIVEL[passo] else FAZER[n]
    onde = (caravana, 0.0) if passo == "caravana" and caravana is not None else ONDE.get(passo)
    if passo == "cinzal" and (pede := _no_cinzal(dela)) is not None:
        fazer, onde = pede, (ONDE[passo][0], 0.0)                # o meio da cinza, que ela já viu: não é segredo
    if passo == "fundo" and com_eles:
        fazer, texto = com_eles, NO_FUNDO_COM_ELES[0]
    pergunta = _pergunta(dela, passo)
    return {**_ver(passo, n - de + 1, ate - de, titulo, texto, fazer, _quanto(passo, dela, abates, metros, nivel, fornalhas, chamados), onde), **({"pergunta": pergunta} if pergunta else {})}


def _ver(qual: str, passo: int, total: int, titulo: str, texto: str, fazer: str, quanto: tuple[int, int], onde: Optional[tuple[andar.Ponto, float]]) -> dict[str, Any]:
    return {"passo": passo, "qual": qual, "total": total, "titulo": titulo, "texto": texto, "fazer": fazer, "feitos": quanto[0], "total_do_passo": quanto[1],
            "marca": {"pos": [round(onde[0][0], 1), round(onde[0][1], 1)], "raio": onde[1]} if onde else None}


def tarefa_cumprida(dela: dict[str, Any], quantos: int = 1) -> str:
    """O que se acabou de fazer, nas mesmas palavras em que foi pedido. Quem já tinha feito vários passos ouve os três últimos."""
    if dela["passo"] == len(PASSOS):                             # quem desceu sem a dupla não a chamou: no fim, só o fim
        quantos = 1
    return " · ".join(FAZER[max(0, dela["passo"] - min(quantos, 3)):dela["passo"]])


def ao_cumprir(dela: dict[str, Any], quantos: int = 1, com_eles: bool = False) -> str:
    """O que o mundo diz do último passo cumprido. No caminho do ferreiro, dos dois últimos: cada lugar guarda um pedaço da história."""
    n = dela["passo"]
    if n == len(PASSOS):                                         # o fim fala sozinho: o passo de antes não se mistura com ele
        return NO_FUNDO_COM_ELES[1] if com_eles else JORNADA[-1][2]
    if n <= len(TUTORIAL):                                       # quem caçou antes de falar com a Mestra ainda precisa saber de quem desceu
        return " ".join(JORNADA[i][2] for i in ([0] if 1 < n == quantos else []) + [n - 1])
    return " ".join(JORNADA[i][2] for i in range(max(len(TUTORIAL), n - min(quantos, 2)), n)) + (
        " " + MESTRA_E_O_NO if "livro" in PASSOS[n - quantos:n] and _cinzal(dela)["fim"] == "terminou" else "")      # só quem trouxe o nó ouve isto


def cumpriu(dela: dict[str, Any], quantos: int, com_eles: bool = False) -> dict[str, Any]:
    """O evento de quem acabou de cumprir `quantos` passos, e o que ele paga. O prêmio do tutorial é um só, mesmo se a lista crescer."""
    n = dela["passo"]
    feitos = PASSOS[n - quantos:n]
    moedas = sum(PAGA.get(p, 0) for p in feitos)
    if n >= len(TUTORIAL) and "fim" not in dela["fatos"]:
        dela["fatos"].append("fim")
        moedas += MOEDAS_NO_FIM
    fim = n >= len(PASSOS)
    return {"texto": ao_cumprir(dela, quantos, com_eles), "tarefa": tarefa_cumprida(dela, quantos), "fim": fim, "moedas": moedas, "treme": any(p in TREMEM for p in feitos),
            **(dict(zip(("sabe", "falta"), CINZAL_SABE["avental"])) if feitos and feitos[-1] == "cinzal" and _cinzal(dela)["fim"] else {}),
            **({"letreiro": FIM_DO_CAPITULO[0], "letreiro_menor": FIM_DO_CAPITULO[1]} if fim else {})}
