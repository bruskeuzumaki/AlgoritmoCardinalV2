"""Os cinco atributos da pessoa: quantos pontos cada nível dá, onde ela os pôs e o que cada um muda (decisões do autor, 31/12/2026).

O nível dá pontos, e a qualidade da classe diz quantos (POR_NIVEL). Ao escolher a classe, e a cada qualidade nova, o nível volta a 1 e os
pontos já ganhos ficam (`guardados`): ninguém dispara no dia da troca, e ninguém começa a classe nova mais fraco.
O atributo principal da classe aumenta o golpe. Os outros servem a qualquer classe, para nenhum ponto ser jogado fora sem a pessoa saber.
A sorte fica fora daqui, e a experiência não olha para isto: quem distribuiu bem não passa a ganhar menos por bicho.
Os números foram medidos com `python3 estudos/atributos.py`.
"""

from __future__ import annotations

from typing import Any, Optional

NOMES = {"forca": "Força", "destreza": "Destreza", "inteligencia": "Inteligência", "espirito": "Espírito", "vitalidade": "Vitalidade"}
POR_NIVEL = {"aprendiz": 5, "normal": 5, "incomum": 7, "rara": 10, "epica": 14, "lendaria": 20}
INICIO = 10                      # com quanto todos acordam em cada um; o efeito conta daí em diante
PRINCIPAL = {"mago": "inteligencia", "cacador": "destreza", "sacerdotisa": "espirito"}      # os outros caminhos lutam com lâmina: Força
# os jeitos de crescer (decisão do autor, 31/12/2026: a sugestão era sempre principal e Vitalidade): quanto vai ao principal, à segunda escolha e à Vitalidade
JEITOS = {"resistente": ("Resistente", 0.60, "", 0.40, "Mais vida, para aguentar lutas longas e vários bichos.", "Não apressa o golpe nem as habilidades."),
          "agil": ("Ágil", 0.60, "destreza", 0.15, "O golpe comum sai mais depressa: bom contra um bicho de cada vez.", "Menos vida que o Resistente."),
          "engenhoso": ("Engenhoso", 0.60, "inteligencia", 0.15, "As habilidades voltam bem mais cedo.", "Menos vida que o Resistente."),
          "feroz": ("Feroz", 0.80, "", 0.20, "Quase tudo no golpe: derruba mais depressa.", "Menos vida que o Resistente.")}
# só os que valem para cada classe, medidos por `estudos/atributos.py --jeitos`. O Feroz fica com o Mago, a quem o golpe comum mais rápido não serve:
# no Caçador do nível 8 ele venceria em quase tudo, e escolha que vence em tudo não é escolha
JEITOS_DE = {"aprendiz": ("resistente", "engenhoso"), "guardiao": ("resistente", "engenhoso"), "mago": ("resistente", "feroz"), "cacador": ("resistente", "engenhoso"),
             "sacerdotisa": ("resistente", "agil", "engenhoso")}
JEITOS_DOS_OUTROS = ("resistente", "agil")      # quem luta com lâmina
GOLPE, VIDA = 0.01, 3.0          # por ponto: no golpe (atributo principal) e na vida (Vitalidade)
GOLPE_DE = {"guardiao": 0.004}      # o Guardião do aço cresce em defesa, e menos em golpe (decisão do autor, 31/12/2026)
DEFESA_DE = {"guardiao": 0.008}     # por ponto do principal: o que ele apanha é dividido por 1 + isto x pontos
GUARDA, GUARDA_MAX = 0.002, 0.95      # por ponto de Força: quanto a mais do golpe a Guarda segura, e até onde
PASSO, CURA = 0.005, 0.01         # por ponto: o Passo para o Lado volta mais cedo (Destreza); o que se cura (Espírito)
RITMO, HABILIDADE = 0.008, 0.01  # por ponto: o golpe comum sai mais depressa (Destreza); as outras habilidades voltam mais cedo (Inteligência)
HABILIDADE_DO_PRINCIPAL = 0.003  # o efeito forte é de quem põe o atributo como segunda escolha: o principal já dá o golpe, e daria os dois
REFAZER = 1                      # moedas por ponto já posto, para a Mestra devolver tudo
FAZ = {"forca": "A Guarda segura mais.", "destreza": "O golpe comum sai mais depressa, e o Passo para o Lado volta mais cedo.", "inteligencia": "As habilidades voltam bem mais cedo.",
       "espirito": "O Fôlego devolve mais vida.", "vitalidade": "Aumenta a sua vida."}
FAZ_DO_PRINCIPAL = {**FAZ, "destreza": "O Passo para o Lado volta mais cedo.", "inteligencia": "As habilidades voltam um pouco mais cedo."}
GOLPE_COM = {"forca": "a espada", "destreza": "o arco", "inteligencia": "o cajado", "espirito": "o sino"}


class ErroDosAtributos(ValueError):
    """A mensagem é para quem joga."""


def novos() -> dict[str, Any]:
    return {"guardados": 0, "postos": {}}


def total(e: dict[str, Any]) -> int:
    """Todos os pontos que a pessoa já ganhou. Quem existia com um caminho pronto (estrada vazia) não tem nenhum."""
    if not e:
        return 0
    guardados, degrau = e["atributos"]["guardados"], e["degrau"]
    tem = guardados + POR_NIVEL[degrau] * (e["nivel"] - 1 if degrau == "aprendiz" else e["nivel"])       # o Aprendiz acorda no nível 1 sem ter vivido nada
    if hib := e.get("hibrido"):                      # uma árvore no lugar de duas: ganha como a rara, sem somar à rara que já se tinha
        tem = max(tem, (guardados if degrau == "rara" else tem) + POR_NIVEL["rara"] * hib["nivel"])
    return tem


def postos(e: dict[str, Any], qual: str) -> int:
    return e["atributos"]["postos"].get(qual, 0) if e else 0


def livres(e: dict[str, Any]) -> int:
    return total(e) - sum(e["atributos"]["postos"].values()) if e else 0


def guardar(e: dict[str, Any]) -> None:
    """Antes de o nível voltar a 1: o que já se ganhou fica."""
    e["atributos"]["guardados"] = total(e)


def devolver(e: dict[str, Any]) -> None:
    e["atributos"]["postos"] = {}


def conferir(e: dict[str, Any], tinha: bool) -> None:
    """Ao ler um personagem salvo. `tinha`: ele já é de depois dos atributos; senão, recebe os pontos do que já viveu."""
    if not e:
        return
    if not tinha:
        ate = list(POR_NIVEL).index(e["degrau"])
        e["atributos"] = novos()
        if ate:
            e["atributos"]["guardados"] = POR_NIVEL["aprendiz"] * 7 + sum(POR_NIVEL[d] * 8 for d in list(POR_NIVEL)[1:ate])
        return
    a = e["atributos"] = {**novos(), **e["atributos"]}
    a["postos"] = {k: int(n) for k, n in a["postos"].items() if k in NOMES and n > 0}
    if livres(e) < 0:                                # os números mudaram para menos desde a última vez: ela distribui de novo
        devolver(e)


def principal(e: dict[str, Any], caminho: str) -> str:
    """O que aumenta o golpe. Quem só prova um caminho ainda não pôs pontos nele: vale o maior que tiver, para a prova ser justa."""
    dela = PRINCIPAL.get(caminho, "forca")
    if e and e.get("prova"):
        return max(GOLPE_COM, key=lambda k: (postos(e, k), k == dela))
    return dela


def por(e: dict[str, Any], pontos: Any) -> int:
    """Põe os pontos onde a pessoa mandou. Tudo ou nada."""
    if not e:
        raise ErroDosAtributos("este personagem já veio pronto e não tem pontos para distribuir")
    if livres(e) < 1:
        raise ErroDosAtributos("você não tem pontos livres")
    if not isinstance(pontos, dict) or not pontos or any(k not in NOMES or isinstance(n, bool) or not isinstance(n, int) or n < 0 for k, n in pontos.items()):
        raise ErroDosAtributos("pontos inválidos")
    n = sum(pontos.values())
    if n < 1:
        raise ErroDosAtributos("escolha onde pôr os pontos")
    if n > livres(e):
        raise ErroDosAtributos("você não tem tantos pontos livres")
    p = e["atributos"]["postos"]
    for k, x in pontos.items():
        if x:
            p[k] = p.get(k, 0) + x
    return n


def _partes(e: dict[str, Any], caminho: str, jeito: str) -> dict[str, float]:
    _, no_principal, segundo, na_vida, _, _ = JEITOS[jeito]
    return {principal(e, caminho): no_principal, **({segundo: 1.0 - no_principal - na_vida} if segundo else {}), "vitalidade": na_vida}


def sugerir(e: dict[str, Any], caminho: str, jeito: str = "resistente") -> dict[str, int]:
    """Os pontos livres divididos por um jeito de crescer, contando o que já está posto nos atributos dele."""
    n = max(0, livres(e))
    if not n:
        return {}
    partes = _partes(e, caminho, jeito)
    todos = n + sum(postos(e, k) for k in partes)
    falta = {k: max(0.0, p * todos - postos(e, k)) for k, p in partes.items()}
    cabe = {k: n * f / sum(falta.values()) for k, f in falta.items()}
    dado = {k: int(x + 1e-9) for k, x in cabe.items()}
    for k in sorted(cabe, key=lambda k: dado[k] - cabe[k])[:n - sum(dado.values())]:      # o que sobra do arredondamento vai a quem mais perdeu com ele
        dado[k] += 1
    return {k: x for k, x in dado.items() if x}


def jeitos(e: dict[str, Any], caminho: str) -> list[dict[str, Any]]:
    """O que a janela oferece. `seu` é o mais parecido com o que a pessoa já fez, para quem só quer continuar."""
    quais = [j for j in JEITOS_DE.get(caminho, JEITOS_DOS_OUTROS) if JEITOS[j][2] != principal(e, caminho)]
    if len(quais) < 2:
        quais.append("feroz")                        # quem prova um caminho com o maior atributo igual à segunda escolha dele
    vistos: list[dict[str, int]] = []
    for j in list(quais):                            # com poucos pontos, dois jeitos podem dar no mesmo: fica o primeiro
        if (p := sugerir(e, caminho, j)) and p in vistos:
            quais.remove(j)
        vistos.append(p)
    tem = sum(e["atributos"]["postos"].values())
    longe = {j: sum(abs(postos(e, k) / tem - _partes(e, caminho, j).get(k, 0.0)) for k in NOMES) for j in quais} if tem else {}
    perto = min(longe, key=longe.get) if longe else ""
    return [{"id": j, "nome": JEITOS[j][0], "ganha": JEITOS[j][4], "perde": "Menos golpe que o Feroz." if j == "resistente" and "feroz" in quais else JEITOS[j][5], "pontos": sugerir(e, caminho, j), "seu": j == perto and longe[j] <= 0.3,
             "onde": ", ".join(NOMES[k] for k in _partes(e, caminho, j))} for j in quais]


def preco_de_refazer(e: dict[str, Any]) -> int:
    return REFAZER * sum(e["atributos"]["postos"].values()) if e else 0


def _ritmo(e: dict[str, Any], caminho: str) -> float:
    return 0.0 if principal(e, caminho) == "destreza" else RITMO


def _habilidade(e: dict[str, Any], caminho: str) -> float:
    return HABILIDADE_DO_PRINCIPAL if principal(e, caminho) == "inteligencia" else HABILIDADE


def dons(e: dict[str, Any], caminho: str, vida: float) -> dict[str, float]:
    """O que os pontos mudam na luta, já em multiplicadores. `vida`: a de quem não pôs nenhum ponto."""
    dela = postos(e, principal(e, caminho))
    return {"golpe": 1.0 + GOLPE_DE.get(caminho, GOLPE) * dela, "aguenta": 1.0 + DEFESA_DE.get(caminho, 0.0) * dela, "vida": vida + VIDA * postos(e, "vitalidade"), "guarda_mais": GUARDA * postos(e, "forca"),
            "passo": 1.0 + PASSO * postos(e, "destreza"), "mao": 1.0 + _ritmo(e, caminho) * postos(e, "destreza"), "artes": 1.0 + _habilidade(e, caminho) * postos(e, "inteligencia"), "cura": 1.0 + CURA * postos(e, "espirito")}


def do_principal(qual: str, caminho: str, arma: str = "") -> str:
    """O que o atributo principal faz por quem o tem."""
    if caminho in DEFESA_DE:
        return f"Você apanha menos, e o golpe com {arma or GOLPE_COM[qual]} aumenta um pouco. " + FAZ_DO_PRINCIPAL[qual]
    return ("Aumenta a cura e o golpe com o sino. " if qual == "espirito" else f"Aumenta o golpe com {arma or GOLPE_COM[qual]}. ") + FAZ_DO_PRINCIPAL[qual]


def para_ver(e: dict[str, Any], caminho: str, dano: float, arma: str, vida: float, guarda: float, passo: float, folego: float, proximo: int = 0, escala: float = 1.0) -> dict[str, Any]:
    """A janela da pessoa. `efeitos` diz como refazer cada número enquanto ela experimenta: de = o atributo, cheio x (1 + por x pontos) se
    `como` é "cresce", cheio / (1 + por x pontos) se é "volta", e a parte que se poupa, em %, se é "cedo". Até `ate`, quando há limite.
    `zero` é o que se escreve quando "cedo" ainda não poupa nada.
    `escala`: por quanto a tela multiplica vida e dano (previsao.NA_TELA).
    `proximo`: quantos pontos o próximo nível traz, zero no topo (estrada.pontos_do_proximo)."""
    if not e:
        return {"tem": False, "livres": 0, "principal": "", "lista": [], "efeitos": [], "sugerido": {}, "jeitos": [], "por_nivel": 0, "proximo": 0, "refazer": 0, "arma": arma}
    dela = principal(e, caminho)
    lista = [{"id": k, "nome": nome, "valor": INICIO + postos(e, k), "principal": k == dela,
              "faz": do_principal(k, caminho, "a arma emprestada" if e.get("prova") else "") if k == dela else FAZ[k]} for k, nome in NOMES.items()]
    ef = lambda nome, de, cheio, por_ponto, como="cresce", depois="", ate=0.0, zero="": {"nome": nome, "de": de, "postos": postos(e, de), "cheio": round(cheio, 4), "por": round(por_ponto, 6), "como": como, "depois": depois, "ate": ate, "zero": zero}
    return {"tem": True, "livres": livres(e), "principal": dela, "lista": lista, "sugerido": sugerir(e, caminho), "jeitos": jeitos(e, caminho), "por_nivel": POR_NIVEL["rara" if e.get("hibrido") else e["degrau"]], "proximo": proximo,
            "refazer": preco_de_refazer(e), "arma": arma,
            "efeitos": [ef("Golpe com a arma emprestada" if e.get("prova") else f"Golpe com {GOLPE_COM[dela]}", dela, dano * escala, GOLPE_DE.get(caminho, GOLPE), depois=" de dano"),
                        *([ef("De cada golpe, você apanha", dela, 100.0, DEFESA_DE[caminho], "cedo", "% menos", zero="tudo")] if caminho in DEFESA_DE else []), ef("Vida", "vitalidade", vida * escala, VIDA / vida),
                        ef("A Guarda segura", "forca", 100 * guarda, GUARDA / guarda, depois="%", ate=100 * GUARDA_MAX), *([ef("O golpe comum sai", "destreza", 100.0, _ritmo(e, caminho), "cedo", "% mais cedo", zero="no ritmo normal")] if _ritmo(e, caminho) else []), ef("O Passo para o Lado volta em", "destreza", passo, PASSO, "volta", " s"),
                        ef("As habilidades voltam", "inteligencia", 100.0, _habilidade(e, caminho), "cedo", "% mais cedo", zero="no tempo normal"), ef("O Fôlego devolve", "espirito", folego * escala, CURA, depois=" de vida")]}


def ganhos(antes: int, e: dict[str, Any]) -> Optional[dict[str, int]]:
    """Para o aviso de nível novo."""
    novo = total(e) - antes
    return {"ganhou": novo, "livres": livres(e)} if novo > 0 else None
