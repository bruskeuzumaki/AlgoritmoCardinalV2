"""Desavenças: o que o mundo faz quando o jogador contraria um NPC ou facção.

Exemplo: o jogador rouba o tomo que o barão lhe pediu. A decisão é livre, e a
consequência é real, mas NUNCA um beco sem saída:

  - a desavença só limita o trato com aquela PARTE (ela deixa de oferecer pedidos);
    não toca contadores, não faz perder classe, não trava forja, mercado nem caça;
  - o Cardinal recebe só um CASO ANÔNIMO (parte, motivo, gravidade, obstáculos): nunca
    quem é o jogador, sua classe ou seus contadores;
  - o Planejador monta CAMINHOS de reparação (restituir, indenizar, servir, mediar) a
    partir de modelos do catálogo; sempre existe um que serve a qualquer um (a mediação);
  - se o caminho não cabe (sem moedas, o bem se perdeu) ou falha, ele REPLANEJA com outros
    parâmetros: mais prazo, menos esforço, outra via;
  - sem reparação, o mundo esfria por conta própria (coexistência), e a missão que ficou
    sem o solicitante ganha um desvio por um rival.
Retaliação (multa limitada, nunca morte) é social: não conta nas limitações de classe.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Any, Optional

from .catalogo import LeitorCatalogo
from .constituicao import CONSTITUICAO, Constituicao

ABERTAS = ("aberta", "reparando")


@dataclass
class CasoAnonimo:
    """Tudo o que o Cardinal enxerga de uma desavença."""
    id: int
    parte: str
    motivo: str
    gravidade: float
    aberto_em: int
    obstaculos: list[str] = field(default_factory=list)
    tentados: list[str] = field(default_factory=list)
    replanejamentos: int = 0
    estado: str = "aberta"   # aberta | reparando | resolvida | coexistencia


@dataclass
class Caminho:
    tipo: str
    etapas: list[dict[str, Any]]
    prazo_dias: int
    custo_moedas: int = 0
    efeito: str = ""


class PlanejadorDeCaminhos:
    """Lado do Cardinal. Só lê o catálogo (modelos 'caminho:*') e o caso anônimo."""

    def __init__(self, catalogo: LeitorCatalogo, rng: random.Random,
                 constituicao: Constituicao = CONSTITUICAO) -> None:
        self.catalogo = catalogo
        self.rng = rng
        self.c = constituicao
        if not any(not self.catalogo.atual(k).get("exclui") for k in self.catalogo.chaves("caminho:")
                   if k != "caminho:desvio"):
            raise ValueError("falta um caminho sem restrição: sempre deve existir saída")

    def _candidatos(self, caso: CasoAnonimo) -> list[str]:
        return [k for k in self.catalogo.chaves("caminho:") if k != "caminho:desvio"
                and not set(self.catalogo.atual(k).get("exclui", [])) & set(caso.obstaculos)]

    def planejar(self, caso: CasoAnonimo) -> Caminho:
        cand = self._candidatos(caso)
        novos = [k for k in cand if k not in caso.tentados] or cand  # prefere o que ainda não tentou
        chave = self.rng.choice(sorted(novos))
        m = self.catalogo.atual(chave)
        suavizar = 0.85 ** caso.replanejamentos        # cada replanejamento alivia o esforço
        prazo = int(round(m["prazo_dias"] * (1.0 + 0.5 * caso.replanejamentos)))
        etapas = []
        for e in m["etapas"]:
            e = dict(e)
            if e["tipo"] == "combate":
                e["perigo"] = round(min(self.c.missao_perigo_max, (e["perigo_base"] + e["perigo_por_gravidade"] * caso.gravidade) * suavizar), 3)
            etapas.append({k: v for k, v in e.items() if k not in ("perigo_base", "perigo_por_gravidade")})
        custo = 0
        if m.get("custo_base"):
            custo = int(min(self.c.desavenca_indenizacao_max,
                            round(m["custo_base"] * (0.4 + 1.2 * caso.gravidade) * suavizar)))
        caso.tentados.append(chave)
        return Caminho(chave.split(":", 1)[1], etapas, prazo, custo, m.get("efeito", ""))

    def replanejar(self, caso: CasoAnonimo, obstaculo: str) -> Caminho:
        if obstaculo not in caso.obstaculos:
            caso.obstaculos.append(obstaculo)
        caso.replanejamentos += 1
        return self.planejar(caso)

    def desvio_de_missao(self, parte: str, raridade: str) -> dict[str, Any]:
        """Quando o solicitante deixou de servir, outro NPC oferece o mesmo desafio
        (um pouco mais duro e com mais prazo). Não diz qual classe está em jogo."""
        m = self.catalogo.atual("caminho:desvio")
        rival = m["rivais"].get(parte, m["rivais"]["*"])
        return {"solicitante": rival, "ajuste_perigo": m["ajuste_perigo"], "prazo_extra": m["prazo_extra"],
                "raridade": raridade}


@dataclass
class Desavenca:
    """Registro pessoal: liga o caso anônimo ao jogador. O Cardinal não vê isto."""
    caso: CasoAnonimo
    jogador: str
    bem_perdido: bool = True
    caminho: Optional[Caminho] = None
    etapa: int = 0
    prazo_ate: int = 0
    multas: int = 0


class RegistroDeDesavencas:
    def __init__(self, planejador: PlanejadorDeCaminhos, constituicao: Constituicao = CONSTITUICAO) -> None:
        self.planejador = planejador
        self.c = constituicao
        self.todas: list[Desavenca] = []
        self._prox = 1

    # --- abertura --------------------------------------------------------
    def abrir(self, jogador: str, parte: str, motivo: str, gravidade: float, dia: int,
              bem_perdido: bool = True) -> Desavenca:
        caso = CasoAnonimo(self._prox, parte, motivo, round(max(0.05, min(1.0, gravidade)), 2), dia,
                           ["bem_perdido"] if bem_perdido else [])
        self._prox += 1
        d = Desavenca(caso, jogador, bem_perdido)
        self.todas.append(d)
        return d

    def do_jogador(self, jogador: str, so_abertas: bool = True) -> list[Desavenca]:
        return [d for d in self.todas if d.jogador == jogador and (not so_abertas or d.caso.estado in ABERTAS)]

    def parte_recusa(self, jogador: str, parte: str) -> bool:
        """A parte não oferece pedidos a quem está em desavença aberta com ela."""
        return any(d.caso.parte == parte for d in self.do_jogador(jogador))

    def efeito_coletivo(self, caso: CasoAnonimo) -> float:
        """Tensão que o mundo ganha por UM caso: pequena, limitada, coletiva."""
        return round(min(self.c.desavenca_tensao_max, 3.0 * caso.gravidade), 2)

    # --- caminhos --------------------------------------------------------
    def propor(self, d: Desavenca, saldo: int, dia: int) -> Caminho:
        """Escolhe o caminho; se o jogador não tem como pagar, replaneja sem custo para ele."""
        if saldo < self.c.desavenca_indenizacao_max * 0.2 and "sem_moedas" not in d.caso.obstaculos:
            d.caso.obstaculos.append("sem_moedas")
        c = self.planejador.planejar(d.caso)
        while c.custo_moedas > saldo:       # o plano nunca exige o que o jogador não tem
            c = self.planejador.replanejar(d.caso, "sem_moedas")
        d.caminho, d.etapa, d.prazo_ate = c, 0, dia + c.prazo_dias
        d.caso.estado = "reparando"
        return c

    def falhou(self, d: Desavenca, obstaculo: str, saldo: int, dia: int) -> Caminho:
        """O caminho não coube ou venceu o prazo: outro caminho, outros parâmetros."""
        d.caso.obstaculos.append(obstaculo) if obstaculo not in d.caso.obstaculos else None
        d.caso.replanejamentos += 1
        c = self.planejador.planejar(d.caso)
        while c.custo_moedas > saldo:
            c = self.planejador.replanejar(d.caso, "sem_moedas")
        d.caminho, d.etapa, d.prazo_ate = c, 0, dia + c.prazo_dias
        return c

    def resolver(self, d: Desavenca, dia: int) -> None:
        d.caso.estado, d.caso.gravidade, d.caminho = "resolvida", 0.0, None

    def esfriar(self, dia: int) -> list[Desavenca]:
        """Sem reparação, o tempo esfria: coexistência (a parte volta a atender, sem festa)."""
        saida = []
        for d in self.todas:
            if d.caso.estado in ABERTAS and dia - d.caso.aberto_em >= self.c.desavenca_esquecimento_dias:
                d.caso.estado, d.caso.gravidade, d.caminho = "coexistencia", min(d.caso.gravidade, 0.15), None
                saida.append(d)
        return saida

    def retaliacao(self, d: Desavenca, saldo: int, rng: random.Random) -> int:
        """Multa limitada pela Constituição. Devolve as moedas cobradas (um sumidouro)."""
        teto = int(saldo * self.c.desavenca_multa_fracao_max)
        multa = min(teto, int(round(20 + 80 * d.caso.gravidade)))
        d.multas += multa
        return max(0, multa)
