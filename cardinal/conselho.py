"""O conselho: o Cardinal lê o observatório, opina sobre os campos de caça, e o autor decide.

Ele só fala de duas coisas, e de nada mais (decisão do autor, 17/12/2026): a DIFICULDADE de um campo e quantas CRIATURAS vivem nele.
  - Nunca aplica nada. Cada proposta espera um sim, que só se dá na máquina do servidor (`conselho.py`), nunca pela rede.
  - Só lê gente que aceitou as contagens, somada e sem nome. Companheiro de teste nunca vira proposta.
  - Compara só dias com a mesma regra: depois de uma mudança, a conta do campo recomeça no dia seguinte.
  - Mudança aprovada é medida depois, e qualquer uma tem volta.
Os limites moram na Constituição. Os dias aqui são de verdade, não do mundo: quem joga vive no nosso calendário.
"""

from __future__ import annotations

import datetime
import statistics
from dataclasses import asdict
from typing import Any, Iterable, Optional

from . import mapa, observatorio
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
PADRAO = {"dificuldade": 1.0, "criaturas": mapa.PONTOS_POR_REGIAO}
CAMPOS = {r.id: r for r in mapa.REGIOES["campo_aberto"]}
Linhas = list[tuple[Any, ...]]


def dia_de(d: datetime.date) -> int:
    return d.toordinal()


def _dia_da_linha(linha: tuple[Any, ...]) -> int:
    return datetime.date.fromisoformat(linha[0]).toordinal()


class Conselho:
    def __init__(self, guardado: Optional[dict[str, Any]] = None, c: Constituicao = CONSTITUICAO) -> None:
        g = guardado or {}
        self.c = c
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

    def para_guardar(self) -> dict[str, Any]:
        return {"catalogo": self.catalogo._v, "auditoria": self.auditoria.registros(), "contado": self.contado,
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
        abates, quedas, horas = pega("abate", "vezes"), pega("queda", "vezes"), pega("tempo", "soma") / 3600.0
        return {"abates": abates, "quedas": quedas, "lutas": abates + quedas, "horas": horas, "pessoas": max(pega("abate", "pessoas"), pega("tempo", "pessoas"))}

    def opinar(self, linhas: Linhas, hoje: datetime.date, origem: str = observatorio.GENTE) -> list[Proposta]:
        """O que ele diria. Não guarda nem aplica: devolve propostas com id 0."""
        dia = dia_de(hoje)
        linhas = [x for x in linhas if x[2] in ("abate", "queda", "tempo")]
        medidas = {rid: self._medir(linhas, rid, max(dia - JANELA, self._desde(rid)), dia, origem) for rid in CAMPOS}
        por_hora = {rid: m["abates"] / m["horas"] for rid, m in medidas.items() if m["horas"] >= HORAS_MINIMAS}
        meio = statistics.median(por_hora.values()) if len(por_hora) >= 3 else 0.0
        return [p for rid, m in medidas.items() if (p := self._do_campo(rid, m, por_hora.get(rid), meio, dia)) is not None]

    def _do_campo(self, rid: str, m: dict[str, float], por_hora: Optional[float], meio: float, dia: int) -> Optional[Proposta]:
        agora, nome = self.campo(rid), CAMPOS[rid].nome
        n, q = int(m["lutas"]), int(m["quedas"])
        baixo, alto = intervalo_wilson(q, n)
        ev = {"campo": rid, "lutas": n, "quedas": q, "abates": int(m["abates"]), "horas": round(m["horas"], 1), "pessoas_num_dia": int(m["pessoas"]),
              "taxa_de_queda": round(q / n, 3) if n else None, "ic95_queda": [round(baixo, 3), round(alto, 3)]}
        dif = agora["dificuldade"]
        if n >= AMOSTRA and baixo > CAI_DEMAIS:
            nova = round(max(self.c.campo_dificuldade_min, dif - 0.1), 2)
            return self._nova(rid, "dificuldade", dif, nova, f"Em {nome} se cai demais: {q} quedas em {n} lutas. Aliviar um pouco.", ev, dia)
        if n >= AMOSTRA_PARA_APERTAR and alto < CAI_DE_MENOS:
            nova = round(min(self.c.teto_do_campo(rid), dif + 0.1), 2)
            return self._nova(rid, "dificuldade", dif, nova, f"Em {nome} quase ninguém cai: {q} quedas em {n} lutas. O bicho pode morder um pouco mais, e render mais.", ev, dia)
        if por_hora is not None and meio > 0 and por_hora < POUCA_CACA * meio:
            ev.update(abates_por_hora=round(por_hora, 1), nos_outros_campos=round(meio, 1))
            ha = agora["criaturas"]
            return self._nova(rid, "criaturas", ha, min(self.c.campo_criaturas_max, ha + 1),
                              f"Em {nome} anda-se muito e caça-se pouco: {por_hora:.0f} abates por hora, contra {meio:.0f} nos outros campos. Pôr mais uma criatura.", ev, dia)
        return None

    def _nova(self, rid: str, oque: str, de: float, para: float, motivo: str, ev: dict[str, Any], dia: int) -> Optional[Proposta]:
        chave = f"campo:{rid}"
        do_campo = [p for p in self.admin.propostas.values() if p.alvo_chave == chave]
        if para == de or any(p.estado == "pendente" or (p.diffs[0]["caminho"] == [oque] and dia - max(p.criada_em, p.decidida_em or 0) < CARENCIA) for p in do_campo):
            return None
        diffs = [{"caminho": [oque], "de": de, "para": para}]
        previsto = {"metodo": "hipótese: cai-se na proporção da força do bicho ao quadrado", "confianca": "baixa",
                    "taxa_de_queda": round(ev["taxa_de_queda"] * (para / de) ** 2, 3)} if oque == "dificuldade" else {"metodo": "sem estimativa", "confianca": "baixa"}
        return Proposta(0, dia, "campo", chave, self.catalogo.versao(chave), diffs, motivo, ev, previsto, "baixo", self.c.classificar_risco("campo", diffs))

    # --- propor e decidir ------------------------------------------------------------------------------
    def analisar(self, linhas: Linhas, hoje: datetime.date) -> list[Proposta]:
        """Leva ao autor o que os números sustentam. Só contagem de gente."""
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
        (ab, aa), (db, da) = (intervalo_wilson(int(m["quedas"]), int(m["lutas"])) for m in (antes, depois))
        taxa = lambda m: round(m["quedas"] / m["lutas"], 3) if m["lutas"] >= AMOSTRA else None
        quis_aliviar = p.diffs[0]["para"] < p.diffs[0]["de"]
        mudou = "caiu" if da < ab else "subiu" if db > aa else ""
        veredito = "cedo para dizer" if taxa(antes) is None or taxa(depois) is None or not mudou else "funcionou" if (mudou == "caiu") == quis_aliviar else "fez o contrário"
        return {"medida": "quedas por luta", "antes": taxa(antes), "depois": taxa(depois), "veredito": veredito}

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
