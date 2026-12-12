"""Motor de Propostas: a automelhoria do Cardinal.

Ele LÊ telemetria agregada (k-anonimato) e o catálogo, e SUGERE mudanças.
Nunca escreve no catálogo: cada proposta carrega o diff, o motivo, a evidência
e uma estimativa de impacto, e segue para o Admin. A estimativa é uma hipótese
declarada como tal; a validação real vem da telemetria por versão depois da
aprovação (ver avaliar_aplicacao).
"""

from __future__ import annotations

from typing import Any, Optional

from .catalogo import LeitorCatalogo
from .constituicao import CONSTITUICAO, Constituicao
from .guilda import Guilda
from .modelos import Proposta
from .mundo import Mundo
from .telemetria import Telemetria

RUIDO_BASE_ABANDONO = 0.05  # hipótese: parte do abandono não depende da distância


def intervalo_wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de confiança de Wilson (95%) para uma proporção k/n.

    Com amostras pequenas (o normal num piloto) uma taxa bruta engana; só
    propomos mudanças quando o LIMITE INFERIOR já indica um problema real.
    """
    if n == 0:
        return 0.0, 1.0
    p = k / n
    denom = 1 + z * z / n
    centro = (p + z * z / (2 * n)) / denom
    meia = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / denom
    return max(0.0, centro - meia), min(1.0, centro + meia)


def estimar_abandono_com_nova_distancia(taxa: float, dist_antiga: float, dist_nova: float) -> float:
    """Hipótese de proporcionalidade: o abandono acima do ruído escala com a distância."""
    componente = max(taxa - RUIDO_BASE_ABANDONO, 0.0)
    return RUIDO_BASE_ABANDONO + componente * (dist_nova / dist_antiga)


def conclusao_do_funil(funil: dict[str, dict], etapas: list[str], sobrescrever: Optional[dict[str, float]] = None) -> float:
    """Probabilidade de concluir = produto da taxa de sucesso de cada etapa."""
    p = 1.0
    for e in etapas:
        linha = funil.get(e)
        if linha is None:
            continue
        sucesso = 1.0 - linha["taxa_abandono"] - linha["taxa_falha"]
        if sobrescrever and e in sobrescrever:
            sucesso = sobrescrever[e]
        p *= max(sucesso, 0.0)
    return p


class MotorDePropostas:
    def __init__(self, catalogo: LeitorCatalogo, telemetria: Telemetria, guilda: Guilda,
                 constituicao: Constituicao = CONSTITUICAO, n_min_etapa: int = 12,
                 limiar_abandono: float = 0.20, limiar_falha: float = 0.50,
                 n_min_vistas: int = 40, limiar_recusa: float = 0.08,
                 dias_carencia: int = 14, piso_ic_abandono: float = 0.10,
                 piso_ic_falha: float = 0.35, n_min_encomenda: int = 15,
                 teto_ic_conclusao: float = 0.35) -> None:
        self.n_min_encomenda = n_min_encomenda
        self.teto_ic_conclusao = teto_ic_conclusao
        self.piso_ic_abandono = piso_ic_abandono
        self.piso_ic_falha = piso_ic_falha
        self.catalogo = catalogo
        self.tele = telemetria
        self.guilda = guilda
        self.c = constituicao
        self.n_min_etapa = n_min_etapa
        self.limiar_abandono = limiar_abandono
        self.limiar_falha = limiar_falha
        self.ignoradas_por_faixa: list[dict] = []   # falhas que só atingem parte das faixas: nada a facilitar para todos
        self.n_min_vistas = n_min_vistas
        self.limiar_recusa = limiar_recusa
        self.dias_carencia = dias_carencia
        self._prox_id = 1
        self._ultima_tentativa: dict[tuple, int] = {}

    def _livre(self, chave: str, caminho: tuple, dia: int) -> bool:
        ultimo = self._ultima_tentativa.get((chave, caminho))
        return ultimo is None or dia - ultimo >= self.dias_carencia

    def _nova(self, dia: int, alvo_tipo: str, chave: str, diffs: list[dict], motivo: str,
              evidencia: dict, simulacao: dict, risco: str = "baixo") -> Proposta:
        for d in diffs:
            self._ultima_tentativa[(chave, tuple(d["caminho"]))] = dia
        p = Proposta(id=self._prox_id, criada_em=dia, alvo_tipo=alvo_tipo, alvo_chave=chave,
                     versao_base=self.catalogo.versao(chave), diffs=diffs, motivo=motivo,
                     evidencia=evidencia, simulacao=simulacao, risco_declarado=risco, risco=risco)
        self._prox_id += 1
        return p

    def _analisar_encomenda(self, dia: int, chave: str, modelo: dict, versao: int,
                            funil: dict[str, dict]) -> list[Proposta]:
        """Encomenda de equipamento: se quase ninguém consegue entregar, sugere baixar o mínimo.

        Só olha o limite superior do intervalo de confiança: o pior caso ainda precisa
        ser ruim. O piso da Constituição impede que a qualidade seja diluída sem fim, e
        a evidência mostra em que etapa as peças falham: se for sempre a têmpera, o
        problema é técnica, e o Admin decide se baixar o mínimo é a resposta.
        """
        caminho = ("exigencia", "qualidade_minima")
        concl = self.tele.conclusao_do_modelo(chave, versao)
        if concl is None or concl["tentativas"] < self.n_min_encomenda or not self._livre(chave, caminho, dia):
            return []
        ic = intervalo_wilson(concl["concluidas"], concl["tentativas"])
        atual = modelo["exigencia"]["qualidade_minima"]
        nova = max(self.c.qualidade_minima_piso, int(round(atual * 0.9)))
        if ic[1] > self.teto_ic_conclusao or nova >= atual:
            return []
        falhas = {e: l["falharam"] for e, l in funil.items() if l["falharam"] > 0}
        pior = max(falhas, key=falhas.get) if falhas else None
        return [self._nova(
            dia, "modelo", chave, [{"caminho": list(caminho), "de": atual, "para": nova}],
            f"só {concl['taxa_conclusao']:.0%} das {concl['tentativas']} tentativas atingem a nota "
            f"{atual}; baixar o mínimo para {nova} (piso da Constituição: {self.c.qualidade_minima_piso})",
            {"modelo": chave, "versao": versao, "tentativas": concl["tentativas"],
             "concluidas": concl["concluidas"], "ic95_conclusao": [round(ic[0], 2), round(ic[1], 2)],
             "etapa_que_mais_falha": pior, "falhas_por_etapa": falhas},
            {"metodo": "sem estimativa confiável", "confianca": "baixa"}, risco="medio")]

    def _falha_por_faixa(self, chave: str, versao: int, etapa: str) -> dict[int, float]:
        """Taxa de falha da etapa em cada faixa de poder com dados suficientes (k-anonimato por faixa)."""
        saida: dict[int, float] = {}
        for faixa in range(4):
            linha = self.tele.funil(chave, versao, faixa).get(etapa)
            if linha and linha["chegaram"] >= self.n_min_etapa:
                saida[faixa] = linha["taxa_falha"]
        return saida

    def _ajustar_faixas(self, dia: int, chave: str, versao: int, nome: str, etapa: dict, ev: dict,
                        por_faixa: dict[int, float]) -> list[Proposta]:
        saida: list[Proposta] = []
        ajustes = etapa.get("ajuste_por_faixa", {})
        for faixa, taxa in sorted(por_faixa.items()):
            linha = self.tele.funil(chave, versao, faixa).get(nome)
            atual = ajustes.get(str(faixa), 1.0)
            caminho = ("etapas", nome, "ajuste_por_faixa", str(faixa))
            if (taxa < self.limiar_falha or linha is None or atual <= self.c.ajuste_por_faixa_min
                    or intervalo_wilson(linha["falharam"], linha["chegaram"])[0] < self.piso_ic_falha
                    or not self._livre(chave, caminho, dia)):
                continue
            novo = round(max(self.c.ajuste_por_faixa_min, atual * 0.85), 2)
            saida.append(self._nova(
                dia, "modelo", chave, [{"caminho": list(caminho), "de": atual, "para": novo}],
                f"{taxa:.0%} falham na etapa '{nome}' só na faixa {faixa} (as outras estão bem); "
                f"facilitar apenas essa faixa: ajuste {atual} -> {novo}",
                {**ev, "faixa": faixa, "falha_por_faixa": {f: round(v, 2) for f, v in por_faixa.items()}},
                {"metodo": "sem estimativa confiável", "confianca": "baixa"}))
        return saida

    def _so_algumas_faixas_falham(self, chave: str, etapa: str, por_faixa: dict[int, float], dia: int) -> bool:
        """Se só parte das faixas falha, facilitar para todos puniria quem não tem problema: não propõe
        (fica registrado para o Admin enxergar). Com uma faixa só, não há como comparar."""
        if len(por_faixa) < 2:
            return False
        if all(v >= self.limiar_falha for v in por_faixa.values()):
            return False
        self.ignoradas_por_faixa.append({"dia": dia, "modelo": chave, "etapa": etapa,
                                         "falha_por_faixa": {f: round(v, 2) for f, v in por_faixa.items()}})
        return True

    def analisar(self, dia: int, mundo: Mundo) -> list[Proposta]:
        propostas: list[Proposta] = []
        for chave in self.catalogo.chaves("modelo:"):
            modelo = self.catalogo.atual(chave)
            versao = self.catalogo.versao(chave)
            funil = self.tele.funil(chave, versao)
            etapas = list(modelo["etapas"])
            if "receita" in modelo.get("exigencia", {}):
                propostas.extend(self._analisar_encomenda(dia, chave, modelo, versao, funil))
            for nome, linha in funil.items():
                if linha["chegaram"] < self.n_min_etapa or nome not in modelo["etapas"]:
                    continue
                e = modelo["etapas"][nome]
                ic_ab = intervalo_wilson(linha["abandonaram"], linha["chegaram"])
                ic_fa = intervalo_wilson(linha["falharam"], linha["chegaram"])
                ev = {"modelo": chave, "versao": versao, "etapa": nome,
                      "chegaram": linha["chegaram"], "jogadores_distintos": linha["jogadores"],
                      "taxa_abandono": round(linha["taxa_abandono"], 2),
                      "ic95_abandono": [round(ic_ab[0], 2), round(ic_ab[1], 2)],
                      "taxa_falha": round(linha["taxa_falha"], 2),
                      "ic95_falha": [round(ic_fa[0], 2), round(ic_fa[1], 2)]}
                caminho_dist = ("etapas", nome, "distancia")
                if (linha["taxa_abandono"] >= self.limiar_abandono and ic_ab[0] >= self.piso_ic_abandono
                        and e["distancia"] > 0.25 and self._livre(chave, caminho_dist, dia)):
                    nova = round(max(0.2, e["distancia"] * 0.7), 2)
                    ab_prev = estimar_abandono_com_nova_distancia(
                        linha["taxa_abandono"], e["distancia"], nova)
                    sim = {
                        "metodo": "proporcionalidade (hipótese)", "confianca": "baixa",
                        "abandono_atual": round(linha["taxa_abandono"], 2),
                        "abandono_previsto": round(ab_prev, 2),
                        "conclusao_atual": round(conclusao_do_funil(funil, etapas), 2),
                        "conclusao_prevista": round(conclusao_do_funil(
                            funil, etapas, {nome: 1 - ab_prev - linha["taxa_falha"]}), 2),
                    }
                    propostas.append(self._nova(
                        dia, "modelo", chave,
                        [{"caminho": list(caminho_dist), "de": e["distancia"], "para": nova}],
                        f"{linha['taxa_abandono']:.0%} abandonam na etapa '{nome}'; "
                        f"encurtar a distância de {e['distancia']} para {nova}",
                        ev, sim))
                caminho_dif = ("etapas", nome, "dificuldade")
                por_faixa = self._falha_por_faixa(chave, versao, nome)
                falha_geral = (linha["taxa_falha"] >= self.limiar_falha and ic_fa[0] >= self.piso_ic_falha
                               and e["dificuldade"] > 0.3 and self._livre(chave, caminho_dif, dia))
                parcial = (e["dificuldade"] > 0.3 and any(v >= self.limiar_falha for v in por_faixa.values())
                           and self._so_algumas_faixas_falham(chave, nome, por_faixa, dia))
                if parcial:   # só algumas faixas falham: facilita SÓ essas, sem punir as outras
                    propostas.extend(self._ajustar_faixas(dia, chave, versao, nome, e, ev, por_faixa))
                if falha_geral and not parcial:
                    ev["falha_por_faixa"] = {f: round(v, 2) for f, v in por_faixa.items()}
                    nova = round(e["dificuldade"] * 0.8, 2)
                    propostas.append(self._nova(
                        dia, "modelo", chave,
                        [{"caminho": list(caminho_dif), "de": e["dificuldade"], "para": nova}],
                        f"{linha['taxa_falha']:.0%} falham na etapa '{nome}'; reduzir a dificuldade",
                        ev, {"metodo": "sem estimativa confiável", "confianca": "baixa"}))
            # recusa: muitos viram o pedido e quase ninguém aceita
            ac = self.guilda.taxa_aceite(chave, versao)
            caminho_rec = ("recompensa_base",)
            if (ac and ac["vistos"] >= self.n_min_vistas and ac["taxa"] <= self.limiar_recusa
                    and self._livre(chave, caminho_rec, dia)):
                nova = int(round(modelo["recompensa_base"] * 1.15))
                propostas.append(self._nova(
                    dia, "modelo", chave,
                    [{"caminho": list(caminho_rec), "de": modelo["recompensa_base"], "para": nova}],
                    f"só {ac['taxa']:.0%} dos {ac['vistos']} que viram o pedido aceitam; +15% de recompensa",
                    {"modelo": chave, "versao": versao, "vistos": ac["vistos"], "aceitos": ac["aceitos"]},
                    {"metodo": "elasticidade 1 (hipótese)", "confianca": "baixa",
                     "aceite_atual": round(ac["taxa"], 3),
                     "aceite_previsto": round(min(1.0, ac["taxa"] * 1.15), 3)}))
        # facção encostada no teto por muitos dias: contrapeso mais forte
        for chave in self.catalogo.chaves("consequencia:"):
            regra = self.catalogo.atual(chave)
            cp = regra["contrapeso"]
            dias = mundo.dias_no_teto.get(cp["faccao"], 0)
            caminho = ("contrapeso", "delta_por_dia")
            if dias >= 5 and cp["delta_por_dia"] > -5 and self._livre(chave, caminho, dia):
                novo = cp["delta_por_dia"] - 1
                propostas.append(self._nova(
                    dia, "consequencia", chave,
                    [{"caminho": list(caminho), "de": cp["delta_por_dia"], "para": novo}],
                    f"a facção ficou {dias} dias perto do teto de influência; reforçar o contrapeso",
                    {"faccao": cp["faccao"], "dias_no_teto": dias},
                    {"metodo": "sem estimativa confiável", "confianca": "baixa"}, risco="medio"))
        return propostas


def avaliar_aplicacao(tele: Telemetria, proposta: Proposta) -> Optional[dict[str, Any]]:
    """Compara o abandono da etapa alterada antes e depois da versão aprovada."""
    if proposta.versao_aplicada is None or proposta.alvo_tipo != "modelo":
        return None
    caminho = proposta.diffs[0]["caminho"]
    if caminho[0] == "exigencia":
        antes = tele.conclusao_do_modelo(proposta.alvo_chave, proposta.versao_anterior)
        depois = tele.conclusao_do_modelo(proposta.alvo_chave, proposta.versao_aplicada)
        if not antes or not depois:
            return {"proposta": proposta.id, "veredito": "dados insuficientes"}
        delta = depois["taxa_conclusao"] - antes["taxa_conclusao"]
        return {"proposta": proposta.id, "campo": "qualidade_minima",
                "conclusao_antes": round(antes["taxa_conclusao"], 2),
                "conclusao_depois": round(depois["taxa_conclusao"], 2),
                "veredito": "melhorou" if delta > 0.02 else ("piorou" if delta < -0.02 else "sem mudança")}
    if caminho[0] != "etapas":
        return None
    etapa = caminho[1]
    antes = tele.funil(proposta.alvo_chave, proposta.versao_anterior).get(etapa)
    depois = tele.funil(proposta.alvo_chave, proposta.versao_aplicada).get(etapa)
    if not antes or not depois:
        return {"proposta": proposta.id, "veredito": "dados insuficientes"}
    delta = depois["taxa_abandono"] - antes["taxa_abandono"]
    return {
        "proposta": proposta.id, "etapa": etapa,
        "abandono_antes": round(antes["taxa_abandono"], 2),
        "abandono_depois": round(depois["taxa_abandono"], 2),
        "previsto": proposta.simulacao.get("abandono_previsto"),
        "veredito": "melhorou" if delta < -0.02 else ("piorou" if delta > 0.02 else "sem mudança"),
    }
