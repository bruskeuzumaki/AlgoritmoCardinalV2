"""O conselho: o Cardinal lê o observatório, opina sobre os campos de caça, e o autor decide.

Ele só fala de duas coisas, e de nada mais (decisão do autor, 17/12/2026): a DIFICULDADE de um campo e quantas CRIATURAS vivem nele.
  - Nunca aplica nada. Cada proposta espera um sim, que só se dá na máquina do servidor (`conselho.py`), nunca pela rede.
  - Só lê gente que aceitou as contagens, somada e sem nome. Companheiro de teste nunca vira proposta.
  - Dificuldade se julga por quem luta SOZINHO (decisão do autor, 18/12/2026: fora os chefes, o jogo tem de caber em um). Luta de grupo não entra.
  - Contagem omitida por ter pouca gente é silêncio, nunca zero.
  - Compara só dias com a mesma regra: depois de uma mudança, a conta do campo recomeça no dia seguinte.
  - Mudança aprovada é medida depois, e qualquer uma tem volta.
Os limites moram na Constituição. Os dias aqui são de verdade, não do mundo: quem joga vive no nosso calendário.
"""

from __future__ import annotations

import datetime
import math
import statistics
from dataclasses import asdict
from typing import Any, Iterable, Optional

from . import mapa, observatorio, previsor
from .admin import Admin
from .auditoria import Auditoria
from .catalogo import Catalogo
from .constituicao import CONSTITUICAO, Constituicao
from .historia import campo_mudou
from .modelos import Proposta
from .propostas import intervalo_wilson

AUTOR = "autor"
JANELA = 30                    # dias de contagem que entram numa opinião
CARENCIA = 14                  # dias até voltar ao mesmo assunto no mesmo campo
AMOSTRA = observatorio.AMOSTRA_MINIMA
AMOSTRA_PARA_APERTAR = 200     # tornar mais difícil pede muito mais certeza do que aliviar
CAI_DEMAIS, CAI_DE_MENOS = 0.25, 0.04
HORAS_MINIMAS = 2.0            # de gente num campo, para falar da caça dele
POUCA_CACA = 0.4               # da caça por hora que os outros campos dão
PARECIDO = 0.10                # quanto as lutas de uma mesma pessoa se parecem: trinta lutas de uma só não valem trinta pessoas
QUEDA_PARA_POVOAR = 0.15       # acima disto, pouca caça é campo duro, e mais bicho só pioraria
PROVA, ACERTOS = 10, 8         # o combinado com o autor: oito acertos nas últimas dez propostas medidas
BOM, RUIM = ("funcionou", "melhorou"), ("fez o contrário", "piorou")       # "sem mudança clara" não conta para nenhum lado: um passo é pequeno, e pede muita gente para aparecer
PADRAO = {"dificuldade": 1.0, "criaturas": mapa.PONTOS_POR_REGIAO}
CAMPOS = {r.id: r for r in mapa.REGIOES["campo_aberto"]}
Linhas = list[tuple[Any, ...]]


def dia_de(d: datetime.date) -> int:
    return d.toordinal()


def _dia_da_linha(linha: tuple[Any, ...]) -> int:
    return datetime.date.fromisoformat(linha[0]).toordinal()


def peso(n: float, pessoas: float) -> float:
    """Quantas lutas independentes há em `n` lutas de `pessoas` pessoas."""
    return n / (1.0 + max(0.0, n / max(1.0, pessoas) - 1.0) * PARECIDO)


class Conselho:
    def __init__(self, guardado: Optional[dict[str, Any]] = None, c: Constituicao = CONSTITUICAO) -> None:
        g = guardado or {}
        self.c = c
        self.previsor = previsor.carregar()           # quanto se cai depois do passo; sem ele, só a direção
        self.duros: set[tuple[str, str]] = set()      # (caminho, bicho) que a última leitura achou desigual
        self.catalogo, self.auditoria = Catalogo(), Auditoria()
        self.catalogo._v = {k: list(v) for k, v in g.get("catalogo", {}).items()}
        self.auditoria._reg = list(g.get("auditoria", []))
        for rid in CAMPOS:
            if f"campo:{rid}" not in self.catalogo._v:
                self.catalogo.publicar(f"campo:{rid}", PADRAO, "autor", "como o mundo nasceu")
        self.admin = Admin(self.catalogo, self.auditoria, c)
        self.admin.propostas = {p["id"]: Proposta(**p) for p in g.get("propostas", [])}
        # campo -> a versão de que o mundo já ouviu falar: a mudança vira boato uma vez só
        self.contado: dict[str, int] = dict(g.get("contado", {}))
        # proposta -> veredito. Fica escrito, porque as contagens antigas saem da janela
        self.julgadas: dict[str, str] = dict(g.get("julgadas", {}))

    def para_guardar(self) -> dict[str, Any]:
        return {"catalogo": self.catalogo._v, "auditoria": self.auditoria.registros(), "contado": self.contado, "julgadas": self.julgadas,
                "propostas": [asdict(p) for p in self.admin.propostas.values()]}

    def campo(self, rid: str) -> dict[str, Any]:
        return self.catalogo.atual(f"campo:{rid}") if rid in CAMPOS else dict(PADRAO)

    # --- ler -----------------------------------------------------------------------------------------
    def _desde(self, rid: str) -> int:
        """O primeiro dia inteiro sob a regra de agora."""
        return self.catalogo.historico(f"campo:{rid}")[-1]["dia"] + 1

    def _medir(self, linhas: Iterable[tuple[Any, ...]], rid: str, de: int, ate: int, origem: str) -> dict[str, float]:
        r, _ = observatorio.resumir((x for x in linhas if x[3] == rid and de <= _dia_da_linha(x) <= ate), origem, self.c.k_anonimato)
        pega = lambda tema, oque: r.get(tema, {}).get(rid, {}).get(oque, 0)
        abates, horas = pega("abate", "vezes"), pega("tempo", "soma") / 3600.0
        return {"abates": abates, "horas": horas, "cacadores": pega("abate", "pessoas"),
                "lutas": pega("sozinho", "vezes"), "quedas": pega("sozinho", "soma"), "pessoas": pega("sozinho", "pessoas")}

    @staticmethod
    def _margem(m: dict[str, Any]) -> tuple[float, float]:
        """Entre quanto e quanto deve estar a queda de quem luta sozinho."""
        if not m["lutas"]:
            return 0.0, 1.0
        n = peso(m["lutas"], m["pessoas"])
        return intervalo_wilson(m["quedas"] / m["lutas"] * n, n)

    def opinar(self, linhas: Linhas, hoje: datetime.date, origem: str = observatorio.GENTE) -> list[Proposta]:
        """O que ele diria. Não guarda nem aplica: devolve propostas com id 0."""
        dia = dia_de(hoje)
        linhas_de_caminho = self._recentes(linhas, hoje)
        linhas = [x for x in linhas if x[2] in ("abate", "tempo", "sozinho")]
        medidas = {rid: self._medir(linhas, rid, max(dia - JANELA, self._desde(rid)), dia, origem) for rid in CAMPOS}
        por_hora = {rid: m["abates"] / m["horas"] for rid, m in medidas.items() if m["horas"] >= HORAS_MINIMAS}
        meio = statistics.median(por_hora.values()) if len(por_hora) >= 3 else 0.0
        self.duros = {(a["caminho"], a["bicho"]) for a in self.avisos(linhas_de_caminho, origem)}
        return [p for rid, m in medidas.items() if (p := self._do_campo(rid, m, por_hora.get(rid), meio, dia)) is not None]

    @staticmethod
    def _recentes(linhas: Linhas, hoje: datetime.date) -> Linhas:
        return [x for x in linhas if x[2] == "caminho" and dia_de(hoje) - JANELA <= _dia_da_linha(x) <= dia_de(hoje)]

    def avisos(self, linhas: Linhas, origem: str = observatorio.GENTE) -> list[dict[str, Any]]:
        """O caminho que, sozinho, sofre contra um bicho muito mais do que os outros. É aviso para o autor: classe não é assunto de proposta."""
        out = []
        for bicho, deles in observatorio.por_caminho(linhas, origem, self.c.k_anonimato).items():
            m = {x: {"lutas": c["vezes"], "quedas": c["soma"], "pessoas": c["pessoas"]} for x, c in deles.items()}
            for x, dele in m.items():
                resto = {k: sum(o[k] for y, o in m.items() if y != x) for k in dele}
                if dele["lutas"] < AMOSTRA or resto["lutas"] < AMOSTRA:
                    continue
                if (baixo := self._margem(dele)[0]) > CAI_DEMAIS / 2 and baixo > self._margem(resto)[1]:
                    out.append({"caminho": x, "bicho": bicho, "lutas": int(dele["lutas"]), "queda": round(dele["quedas"] / dele["lutas"], 3), "dos_outros": round(resto["quedas"] / resto["lutas"], 3)})
        return sorted(out, key=lambda a: -a["queda"])

    def _do_campo(self, rid: str, m: dict[str, float], por_hora: Optional[float], meio: float, dia: int) -> Optional[Proposta]:
        agora, nome = self.campo(rid), CAMPOS[rid].nome
        n, q = int(m["lutas"]), int(m["quedas"])
        baixo, alto = self._margem(m)
        ev = {"campo": rid, "lutas": n, "quedas": q, "abates": int(m["abates"]), "horas": round(m["horas"], 1), "pessoas_num_dia": int(m["pessoas"]), "sozinho": True,
              "taxa_de_queda": round(q / n, 3) if n else None, "ic95_queda": [round(baixo, 3), round(alto, 3)]}
        dif = agora["dificuldade"]
        if n >= AMOSTRA and baixo > CAI_DEMAIS:
            nova = round(max(self.c.campo_dificuldade_min, dif - 0.1), 2)
            return self._nova(rid, "dificuldade", dif, nova, f"Em {nome}, quem vai sozinho cai demais: {q} quedas em {n} lutas. Aliviar um pouco.", ev, dia, self._prever(rid, q, n, int(m["pessoas"]), dif, nova))
        sofre = any(b == CAMPOS[rid].nativo for _, b in self.duros)       # a média diz que está fácil, e há um caminho que cai muito ali
        if n >= AMOSTRA_PARA_APERTAR and alto < CAI_DE_MENOS and not sofre:
            nova = round(min(self.c.teto_do_campo(rid), dif + 0.1), 2)
            vai = self._prever(rid, q, n, int(m["pessoas"]), dif, nova)
            if vai and vai["faixa"][1] > CAI_DEMAIS:        # endurecer não pode jogar o campo no outro erro: se pode passar a cair demais, não propõe
                return None
            return self._nova(rid, "dificuldade", dif, nova, f"Em {nome}, quem vai sozinho quase nunca cai: {q} quedas em {n} lutas. O bicho pode morder um pouco mais, e render mais.", ev, dia, vai)
        certeza = por_hora is not None and por_hora + 1.96 * math.sqrt(m["abates"] * max(1.0, m["abates"] / max(1.0, peso(m["abates"], m["cacadores"])))) / m["horas"]
        if por_hora is not None and meio > 0 and certeza < POUCA_CACA * meio and n >= AMOSTRA and q / n < QUEDA_PARA_POVOAR:
            ev.update(abates_por_hora=round(por_hora, 1), nos_outros_campos=round(meio, 1))
            ha = agora["criaturas"]
            return self._nova(rid, "criaturas", ha, min(self.c.campo_criaturas_max, ha + 1),
                              f"Em {nome} anda-se muito e caça-se pouco: {por_hora:.0f} abates por hora, contra {meio:.0f} nos outros campos. Pôr mais uma criatura.", ev, dia)
        return None

    def _prever(self, rid: str, quedas: int, lutas: int, pessoas: int, de: float, para: float) -> Optional[dict[str, Any]]:
        if not self.previsor or para == de or not lutas:
            return None
        try:
            return self.previsor.prever(CAMPOS[rid].nativo, quedas / lutas, de, para, pessoas)
        except (ArithmeticError, LookupError, TypeError, ValueError):       # o previsor é conselheiro: se falhar, a proposta sai só com a direção
            return None

    def _nova(self, rid: str, oque: str, de: float, para: float, motivo: str, ev: dict[str, Any], dia: int, vai: Optional[dict[str, Any]] = None) -> Optional[Proposta]:
        chave = f"campo:{rid}"
        do_campo = [p for p in self.admin.propostas.values() if p.alvo_chave == chave]
        if para == de or any(p.estado == "pendente" or (p.diffs[0]["caminho"] == [oque] and dia - max(p.criada_em, p.decidida_em or 0) < CARENCIA) for p in do_campo):
            return None
        diffs = [{"caminho": [oque], "de": de, "para": para}]
        # sem número: no motor de luta a queda é um degrau, que muda de lugar com a classe e com quantos bichos vêm (estudos/prova_do_cardinal.py)
        previsto = {"metodo": "só a direção: " + ("cair menos" if oque == "dificuldade" and para < de else "cair mais" if oque == "dificuldade" else "caçar mais por hora"), "confianca": "baixa"}
        if vai:
            previsto = {**vai, "metodo": "rede treinada em lutas simuladas (cardinal/previsor.py); vale como mentira até o placar do mundo real dizer", "confianca": "baixa"}
        return Proposta(0, dia, "campo", chave, self.catalogo.versao(chave), diffs, motivo, ev, previsto, "baixo", self.c.classificar_risco("campo", diffs))

    # --- propor e decidir ------------------------------------------------------------------------------
    def analisar(self, linhas: Linhas, hoje: datetime.date) -> list[Proposta]:
        """Leva ao autor o que os números sustentam. Só contagem de gente."""
        self.julgar(linhas, hoje)
        novas = self.opinar(linhas, hoje)
        for p in novas:
            p.id = max(self.admin.propostas, default=0) + 1
            self.admin.submeter(p)
        return novas

    def medir_depois(self, p: Proposta, linhas: Linhas, hoje: datetime.date) -> dict[str, Any]:
        """O mesmo campo, antes e depois do sim. Enquanto as duas margens se tocam, ninguém sabe."""
        rid, sim = p.alvo_chave.split(":", 1)[1], p.decidida_em or 0
        historico = self.catalogo.historico(p.alvo_chave)
        fim = next((h["dia"] - 1 for h in historico if h["versao"] == (p.versao_aplicada or 0) + 1), dia_de(hoje))
        anterior = next((h["dia"] + 1 for h in historico if h["versao"] == p.versao_anterior), 0)
        antes = self._medir(linhas, rid, max(sim - JANELA, anterior), sim - 1, observatorio.GENTE)
        depois = self._medir(linhas, rid, sim + 1, fim, observatorio.GENTE)
        if p.diffs[0]["caminho"] == ["criaturas"]:
            a, b = (m["abates"] / m["horas"] if m["horas"] >= HORAS_MINIMAS else None for m in (antes, depois))
            veredito = "cedo para dizer" if a is None or b is None else "melhorou" if b > 1.2 * a else "piorou" if b < 0.8 * a else "sem mudança clara"
            return {"medida": "abates por hora", "antes": a and round(a, 1), "depois": b and round(b, 1), "veredito": veredito}
        (ab, aa), (db, da) = self._margem(antes), self._margem(depois)
        taxa = lambda m: round(m["quedas"] / m["lutas"], 3) if m["lutas"] >= AMOSTRA else None
        quis_aliviar = p.diffs[0]["para"] < p.diffs[0]["de"]
        previu = p.simulacao.get("queda_depois")
        mudou = "caiu" if da < ab else "subiu" if db > aa else ""
        novo = fim - sim < CARENCIA
        veredito = "cedo para dizer" if taxa(antes) is None or taxa(depois) is None or not mudou and novo else "sem mudança clara" if not mudou else "funcionou" if (mudou == "caiu") == quis_aliviar else "fez o contrário"
        saida = {"medida": "quedas por luta", "antes": taxa(antes), "depois": taxa(depois), "veredito": veredito}
        if previu is not None and taxa(depois) is not None:
            faixa = p.simulacao.get("faixa", [previu, previu])
            saida.update(previsto=previu, erro_da_previsao=round(taxa(depois) - previu, 3), dentro_da_faixa=faixa[0] <= taxa(depois) <= faixa[1])
        return saida

    # --- prestar contas ------------------------------------------------------------------------------
    def julgar(self, linhas: Linhas, hoje: datetime.date) -> bool:
        """Escreve o veredito das mudanças que já têm duas semanas. Verdadeiro se julgou alguma."""
        antes = len(self.julgadas)
        for p in self.admin.propostas.values():
            if p.versao_aplicada and str(p.id) not in self.julgadas and dia_de(hoje) - (p.decidida_em or 0) >= CARENCIA:
                v = self.medir_depois(p, linhas, hoje)["veredito"]
                if v in BOM + RUIM:
                    self.julgadas[str(p.id)] = v
        return len(self.julgadas) > antes

    def placar(self) -> dict[str, Any]:
        """As últimas dez propostas medidas no mundo. `passou` não dá poder nenhum: diz que a conversa com o autor pode acontecer."""
        ultimas = [self.julgadas[k] for k in sorted(self.julgadas, key=int)][-PROVA:]
        certas = sum(v in BOM for v in ultimas)
        return {"medidas": len(ultimas), "certas": certas, "passou": len(ultimas) == PROVA and certas >= ACERTOS}

    # --- o mundo fica sabendo -----------------------------------------------------------------------
    def por_contar(self) -> list[str]:
        """Os boatos das mudanças que o mundo ainda não ouviu. Ouvidos uma vez, não voltam."""
        boatos = []
        for rid, r in CAMPOS.items():
            chave, versao = f"campo:{rid}", self.catalogo.versao(f"campo:{rid}")
            ouvida = self.contado.get(rid, 1)
            if ouvida != versao:
                antes, agora = self.catalogo.dados_da_versao(chave, ouvida), self.campo(rid)
                boatos += [campo_mudou(k, agora[k] > antes[k], r.nome) for k in ("dificuldade", "criaturas") if agora[k] != antes[k]]
                self.contado[rid] = versao
        return boatos
