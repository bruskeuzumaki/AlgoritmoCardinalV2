"""As artes: o que os caminhos que não são da espada fazem na zona viva. Quem decide alvo, tempo e recarga é zona_viva.py.

  MAGO DO CALOR. Ninguém cria fogo: ele junta o calor dos bichos e das fornalhas, e o gasta. Acima de certo ponto ele está EM BRASA:
  fere mais e se queima. Passou de cem, transborda. Depois da Última Fornalha, apaga, e por um tempo nada o aquece.
  CAÇADOR. Quase não se ouve. A primeira flecha, em quem não o viu, vale mais; a presa marcada apanha mais de todo mundo.
  SACERDOTISA. A voz acaba e volta. Cura quem mais precisa, do grupo primeiro, e chama de longe quem caiu. Curar quem luta é lutar:
  o bicho repara, e a recompensa vem.

Nada aqui atordoa, prende ou apressa um Guardião de Andar: ele tem as próprias regras (silencio.py).
"""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any, Optional

from .caminhos import CAMINHOS, Caminho
from .combate import bonus_da_habilidade
from .combate_classico import PRECISAO_CLASSICA, tecnica
from .combate_gestos import HP_DO_JOGADOR
from .constituicao import CONSTITUICAO
from .habilidades import Habilidade, Tecnica

if TYPE_CHECKING:                                       # só para ler: quem herda daqui é a zona
    from .zona_viva import Criatura, Jogador

SEM_ALVO = ("defesa", "passo", "recuo", "coro", "guarda", "folego", "reparo")         # não pedem bicho nenhum
DE_GENTE = ("cura", "repique", "chamar")                # o alvo é uma pessoa
PARADO_PARA_TOCAR = 0.35                                # s: quem toca de longe precisa parar
LUTANDO = 6.0                                           # s desde o último golpe dado ou levado
PERTO_DO_FOGO = 9.0
CALOR_DA_LUTA, CALOR_DO_FOGO, CALOR_DO_GOLPE = 80.0, 8.0, 2.5      # o calor da forja: até onde volta, por segundo junto do fogo, por golpe com a própria obra
LENTO = 0.5
NO_CHEFE = 0.25                                         # quanto dura num chefe o que prende ou atrasa
# --- combinações: uma classe prepara, a outra aproveita (quem prepara não ganha o bônus que deixou para os outros) ---
TONTO_FERE = 0.20                                       # Guerreiro: o bicho que a investida deixou tonto apanha mais de todo mundo
REUNIDO_FERE = 0.30                                     # Guardião: o bando que a couraça reuniu apanha mais da chuva de fogo do Mago
CALOR_DO_REPARO = 25.0                                 # Ferreiro: a lâmina que ele esquenta ao consertar devolve calor a quem junta calor (o Mago)
RAIO_DA_COURACA = 10.0                                  # m: quem a couraça chama para si
MAIS_AVISO = 0.7                                        # s a mais de aviso no golpe pesado da presa marcada
DEPOIS_DE_TRANSBORDAR = 60.0
DO_GRUPO_PRIMEIRO = 15.0                                # de vida: um do grupo com isto a mais ainda vem antes
ATENCAO_DA_CURA = 0.35
NENHUM = next(c for c in CAMINHOS.values() if c.toque is None and c.folego is None)


class Artes:
    """Metade de uma ZonaViva. Só usa o que ela já tem: t, jogadores, criaturas, terreno."""
    fogos: tuple[tuple[float, float], ...] = ()         # onde há fogo aceso na zona
    ao_reparar: Any = None                              # (pid, raio, quanto) -> quantas lâminas; com quanto 0, só olha
    paredes = False                                     # numa masmorra, o que fere de longe precisa enxergar

    # --- o que cada pessoa é ------------------------------------------------------------------------------
    @staticmethod
    def caminho(j: "Jogador") -> Caminho:
        return CAMINHOS.get(j.cb.caminho, NENHUM)

    def em_brasa(self, j: "Jogador") -> bool:
        f = self.caminho(j).folego
        return f is not None and j.reserva >= f.em_brasa

    def lutando(self, j: "Jogador") -> bool:
        return self.t - max(j.ultimo_dano, j.ultimo_golpe) < LUTANDO

    def _longe_ve(self, a: tuple[float, float], b: tuple[float, float]) -> bool:
        return not self.paredes or self.terreno is None or self.terreno.reta(a, b)

    def _pode_levar(self, j: "Jogador", para: tuple[float, float]) -> bool:
        """Uma sala que se fecha não se atravessa com um truque."""
        return True

    def _curou(self, j: "Jogador", o: "Jogador", quanto: float) -> None:
        """Para a zona que dá prêmio a quem participou."""

    # --- antes: dá para usar? ---------------------------------------------------------------------------------
    def _arte_recusada(self, j: "Jogador", h: Habilidade, tc: Tecnica, c: Optional["Criatura"], alvo_id: Optional[str]) -> Optional[str]:
        f = self.caminho(j).folego
        if tc.custa and f is not None and j.reserva + 1e-6 < tc.custa:
            return "você precisa juntar mais calor" if f.em_brasa <= 100 else "falta voz: espere um pouco"
        if tc.efeito in DE_GENTE and self._de_quem(j, tc, alvo_id) is None:
            return "ninguém caído por perto" if tc.efeito == "chamar" else "ninguém por perto está ferido"
        if tc.a_distancia and c is not None and not self._longe_ve(j.pos, c.pos):
            return "não dá para ver daqui"
        if tc.efeito == "reparo" and (self.ao_reparar is None or not self.ao_reparar(j.pid, tc.raio, 0.0)):
            return "nenhuma lâmina por perto precisa de você"
        if tc.efeito == "folego" and j.hp >= HP_DO_JOGADOR - 0.5:
            return "você não está ferido"
        if tc.efeito in ("passo", "recuo") and self._para_onde(j, tc.valor) is None:
            return "não há para onde ir"
        return None

    def _de_quem(self, j: "Jogador", tc: Tecnica, alvo_id: Optional[str]) -> Optional["Jogador"]:
        """Quem recebe: a pessoa escolhida, se puder; senão, quem mais precisa, do grupo primeiro."""
        caido = tc.efeito == "chamar"
        perto = [o for o in self.jogadores.values() if o.caido(self.t) == caido and math.dist(o.pos, j.pos) <= tc.alcance_max and (not caido or o is not j)]
        perto = [o for o in perto if caido or o.hp < HP_DO_JOGADOR - 0.5 and not (tc.efeito == "repique" and o.repique_ate > self.t)]
        escolhida = next((o for o in perto if o.pid == alvo_id), None)
        if escolhida is not None or not perto:
            return escolhida
        meus = {j.pid, *(o.pid for o in self._aliados(j.pid))}
        ordem = (lambda o: (o.pid not in meus, math.dist(o.pos, j.pos), o.pid)) if caido else (lambda o: (o.hp + (0.0 if o.pid in meus else DO_GRUPO_PRIMEIRO), o.pid))
        return min(perto, key=ordem)

    def _para_onde(self, j: "Jogador", metros: float) -> Optional[tuple[float, float]]:
        """Para longe de quem o persegue; sem ninguém, para onde ia. Nunca através de uma parede."""
        bravos = [c for c in self.criaturas if c.viva and c.monstro is not None and c.estado == "combate" and math.dist(c.pos, j.pos) < 14.0 and c.dono in (None, j.pid)]
        if bravos:
            c = min(bravos, key=lambda c: math.dist(c.pos, j.pos))
            a = math.atan2(j.pos[1] - c.pos[1], j.pos[0] - c.pos[0])
        else:
            a = j.rumo
        for giro in (0.0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5):
            for k in (1.0, 0.75, 0.5):
                p = (j.pos[0] + math.cos(a + giro) * metros * k, j.pos[1] + math.sin(a + giro) * metros * k)
                if (self.terreno is None or self.terreno.livre(p) and self.terreno.reta(j.pos, p)) and self._pode_levar(j, p):
                    return p
        return None

    # --- depois: o que acontece ------------------------------------------------------------------------------------
    def _multiplicador(self, j: "Jogador", h: Habilidade) -> float:
        teto = 1.0 + 3.0 * (CONSTITUICAO.habilidade_potencia_max - 1.0)
        m = min(teto, 1.0 + 3.0 * bonus_da_habilidade(h, j.cb.arma, PRECISAO_CLASSICA))
        return m * (1.0 + self.caminho(j).folego.brasa_forca) if self.em_brasa(j) else m

    def _ganhar(self, j: "Jogador", quanto: float) -> None:
        f = self.caminho(j).folego
        if f is None or quanto <= 0 or self.t < j.apagado_ate:
            return
        j.reserva += quanto
        if j.reserva > 100.0:
            if f.transborda:
                j.hp = max(1.0, j.hp - f.transborda)            # queima, e nunca derruba
                j.ultimo_dano = self.t
                j.reserva = DEPOIS_DE_TRANSBORDAR
                self._ev("transbordou", jogador=j.pid, valor=f.transborda)
            else:
                j.reserva = 100.0

    def _arte(self, j: "Jogador", h: Habilidade, c: Optional["Criatura"], conj: dict[str, Any]) -> bool:
        """Verdadeiro se a habilidade era uma arte, e já aconteceu (ou já falhou)."""
        tc = tecnica(h)
        if not h.no_mundo:
            return False
        f = self.caminho(j).folego
        o = self._de_quem(j, tc, conj.get("alvo")) if tc.efeito in DE_GENTE else None
        if tc.efeito in DE_GENTE and o is None:
            self._ev("falhou", para=j.pid, id=h.id, motivo="ninguém por perto precisa disso agora")
            return True
        if tc.custa and f is not None:
            if j.reserva + 1e-6 < tc.custa:
                self._ev("falhou", para=j.pid, id=h.id, motivo="falta " + f.nome.lower())
                return True
        mult = self._multiplicador(j, h)
        tinha = j.reserva
        j.reserva -= tc.custa
        if tc.efeito not in ("passo", "recuo", "guarda", "folego", "reparo"):
            j.ultimo_golpe = self.t
        onde = conj.get("pos") or (c.pos if c is not None else o.pos if o is not None else j.pos)
        k = {"id": h.id, "jogador": j.pid, "de": [round(x, 2) for x in j.pos], "pos": [round(x, 2) for x in onde], "raio": tc.raio}
        self._ev("arte", **k, **({"sobre": o.pid} if o is not None else {"sobre": c.id} if c is not None else {}))
        getattr(self, "_arte_" + tc.efeito)(j, h, tc, c, o, onde, mult, tinha, conj)
        self._ganhar(j, tc.ganha)
        return True

    def _em_volta(self, j: "Jogador", onde: tuple[float, float], raio: float) -> list["Criatura"]:
        return [c for c in self.criaturas if c.viva and c.monstro is not None and c.estado != "voltando" and c.dono in (None, j.pid) and math.dist(c.pos, onde) <= raio]

    def _segurar(self, c: "Criatura", duracao: float) -> float:
        return self.t + duracao * (NO_CHEFE if c.monstro.chefe else 1.0)

    def _calar(self, j: "Jogador", h: Habilidade, c: "Criatura") -> None:
        if c.pesado_ate > self.t:
            c.pesado_ate, c.recebido = -1.0, 0.0
            c.proximo_ataque = self.t + 1.5
            self._ev("interrompeu", criatura=c.id, id=h.id, jogador=j.pid)

    def _arte_dano(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        if tc.interrompe:
            self._calar(j, h, c)
        self._ferir(j, c, self._golpe(j, c) * mult * (tc.surpresa if conj.get("surpresa") else 1.0), h.id)

    def _arte_colher(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        c.lenta_ate = self._segurar(c, tc.duracao)
        self._ferir(j, c, self._golpe(j, c) * mult, h.id)

    def _reunido(self, j: "Jogador", c: "Criatura") -> float:
        """O bônus do bando que a couraça de outro reuniu: vale para a arte em área de quem não a usou."""
        if self.t < c.reunida_ate and c.estado == "combate" and c.reunida_de != j.pid:
            return 1.0 + REUNIDO_FERE
        return 1.0

    def _avisar_bando(self, j: "Jogador", alvos: list["Criatura"]) -> None:
        """Um aviso por arte, não um por bicho atingido."""
        de = sorted({x.reunida_de for x in alvos if self._reunido(j, x) > 1.0})
        for quem in de:
            self._ev("combinou", para=j.pid, jogador=j.pid, com=quem, id="bando")

    def reunir_o_bando(self, j: "Jogador", duracao: float) -> None:
        """A couraça do Guardião: quem já luta por perto passa a mirar nele, e o bando fica junto por um tempo. Chefe de Andar tem regras próprias."""
        for x in self._em_volta(j, j.pos, RAIO_DA_COURACA):
            if x.estado != "combate" or x.monstro.chefe:
                continue
            if x.ameaca and not any(p == j.pid or any(a.pid == p for a in self._aliados(j.pid)) for p in x.ameaca):
                continue                                          # o bicho de outro grupo não é nosso para puxar
            x.ameaca[j.pid] = max(x.ameaca.get(j.pid, 0.0), max(x.ameaca.values(), default=0.0)) + 1.0
            x.reunida_ate, x.reunida_de = self.t + duracao, j.pid
            self._escolher_alvo(x)

    def _arte_area(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        alvos = self._em_volta(j, onde, tc.raio)
        self._avisar_bando(j, alvos)
        for x in alvos:
            self._ferir(j, x, self._golpe(j, x) * mult * self._reunido(j, x), h.id)

    def _arte_fornalha(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        j.reserva, j.apagado_ate = 0.0, self.t + tc.duracao
        alvos = self._em_volta(j, onde, tc.raio)
        self._avisar_bando(j, alvos)
        for x in alvos:
            self._ferir(j, x, self._golpe(j, x) * mult * tinha / tc.custa * self._reunido(j, x), h.id)

    def _arte_marca(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        c.marcada_ate, c.marcada_em = self.t + tc.duracao, tc.valor

    def _arte_laco(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        c.presa_ate = self._segurar(c, tc.duracao)
        self._ferir(j, c, self._golpe(j, c) * mult, h.id)

    def _arte_passo(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        de, para = j.pos, self._para_onde(j, tc.valor) or j.pos
        self._levar(j, para, [de, para])
        for x in self._em_volta(j, de, tc.raio):
            x.lenta_ate = self._segurar(x, tc.duracao)

    def _arte_recuo(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        de, para = j.pos, self._para_onde(j, tc.valor) or j.pos
        self._levar(j, para, [de, para])
        if tc.duracao > 0:
            j.ligeiro_ate = self.t + tc.duracao

    def _arte_guarda(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        """Curta, para o instante do golpe: quem a usa à toa fica sem ela quando o pesado vem."""
        j.defesa_ate, j.defesa_vale = self.t + tc.duracao, tc.valor
        self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(j.defesa_ate, 3))

    def _arte_reparo(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        self.ao_reparar(j.pid, tc.raio, tc.valor)
        for x in self.jogadores.values():
            f = self.caminho(x).folego
            if x is j or x.caido(self.t) or f is None or not f.transborda or math.dist(x.pos, j.pos) > tc.raio or self.t < x.apagado_ate:
                continue                                          # só quem junta calor (o Mago), e nunca além do que cabe
            quanto = min(CALOR_DO_REPARO, 100.0 - x.reserva)
            if quanto > 0:
                self._ganhar(x, quanto)
                self._ev("combinou", para=x.pid, jogador=x.pid, com=j.pid, id="brasa")

    def _arte_folego(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        self._curar(j, j, tc.valor, h.id)

    def _curar(self, j: "Jogador", o: "Jogador", quanto: float, fonte: str, mostrar: bool = True) -> None:
        de_fato = min(quanto, HP_DO_JOGADOR - o.hp)
        if o.caido(self.t) or de_fato <= 0:
            return
        o.hp += de_fato
        self._curou(j, o, de_fato)
        if mostrar:
            self._ev("curou", jogador=o.pid, por=j.pid, fonte=fonte, valor=round(de_fato, 1))
        for c in self.criaturas:
            if c.estado == "combate" and o.pid in c.ameaca:
                c.participantes.add(j.pid)
                c.ameaca[j.pid] = c.ameaca.get(j.pid, 0.0) + ATENCAO_DA_CURA * self._golpe(j, c) * de_fato / 20.0

    def _arte_cura(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        self._curar(j, o, tc.valor, h.id)

    def _arte_repique(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        o.repique_ate, o.repique_de, o.repique_vale = self.t + tc.duracao, j.pid, tc.valor / tc.duracao
        o.repique_mostra = self.t + 1.0

    def _arte_coro(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        for x in list(self.jogadores.values()):
            if not x.caido(self.t) and math.dist(x.pos, j.pos) <= tc.raio:
                self._curar(j, x, tc.valor, h.id)

    def _arte_chamar(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        o.caido_ate, o.hp, o.ultimo_dano = -1.0, HP_DO_JOGADOR * tc.valor, self.t
        self._curou(j, o, o.hp)
        self._ev("reanimado", jogador=o.pid, por=j.pid)
        if self.ao_levantar is not None:
            self.ao_levantar(j.pid)

    # --- o tempo -------------------------------------------------------------------------------------------------------
    def _passar_as_artes(self, j: "Jogador", passo: float) -> None:
        t = self.t
        if j.repique_ate > 0:
            if t <= j.repique_ate and not j.caido(t):
                por = self.jogadores.get(j.repique_de)
                if por is not None:
                    mostra = t >= j.repique_mostra
                    j.repique_junta += min(j.repique_vale * passo, HP_DO_JOGADOR - j.hp)
                    self._curar(por, j, j.repique_vale * passo, "repique", False)
                    if mostra:
                        if j.repique_junta > 0.5:
                            self._ev("curou", jogador=j.pid, por=por.pid, fonte="repique", valor=round(j.repique_junta, 1))
                        j.repique_mostra, j.repique_junta = t + 1.0, 0.0
            else:
                j.repique_ate, j.repique_junta = -1.0, 0.0
        if j.calor < CALOR_DA_LUTA and any(h.custo_calor for h in j.cb.habilidades) and any(math.dist(j.pos, p) <= PERTO_DO_FOGO for p in self.fogos):
            j.calor = min(CALOR_DA_LUTA, j.calor + CALOR_DO_FOGO * passo)
        f = self.caminho(j).folego
        if f is None:
            return
        if j.reserva >= f.em_brasa:
            j.hp = max(1.0, j.hp - f.brasa_custa * passo)
        if f.do_fogo and t >= j.apagado_ate and j.reserva < f.ate_do_fogo and any(math.dist(j.pos, p) <= PERTO_DO_FOGO for p in self.fogos):
            j.reserva = min(f.ate_do_fogo, j.reserva + f.do_fogo * passo)
        elif self.lutando(j):
            j.reserva = min(100.0, j.reserva + f.na_luta * passo)
        elif t >= j.apagado_ate and j.reserva != f.repouso:
            falta = f.repouso - j.reserva
            j.reserva += math.copysign(min(abs(falta), f.volta * passo), falta)

    # --- o que se vê ------------------------------------------------------------------------------------------------------
    def _ver_reserva(self, j: "Jogador") -> Optional[dict[str, Any]]:
        f = self.caminho(j).folego
        if f is None:
            return None
        return {"nome": f.nome, "valor": round(j.reserva, 1), "brasa": self.em_brasa(j), "limite": f.em_brasa if f.em_brasa <= 100 else 0.0,
                "apagado": round(max(0.0, j.apagado_ate - self.t), 1)}

    def _ver_chama(self, j: "Jogador") -> float:
        """De 0 a 1, o calor que os outros enxergam num mago."""
        f = self.caminho(j).folego
        return round(min(1.0, j.reserva / 100.0), 2) if f is not None and f.em_brasa <= 100 else 0.0
