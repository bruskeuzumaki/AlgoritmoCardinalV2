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
from .combate import _aplicavel, bonus_da_habilidade
from .combate_classico import PRECISAO_CLASSICA, tecnica
from .atributos import GUARDA_MAX
from .constituicao import CONSTITUICAO
from .habilidades import Habilidade, Tecnica

if TYPE_CHECKING:                                       # só para ler: quem herda daqui é a zona
    from .zona_viva import Criatura, Jogador

SEM_ALVO = ("defesa", "passo", "recuo", "coro", "guarda", "folego", "reparo", "firme", "ficar", "armadilha", "rastro")         # não pedem bicho nenhum
DE_GENTE = ("cura", "repique", "chamar", "proteger", "escudo")                # o alvo é uma pessoa
SILENCIOSAS = ("armadilha", "rastro")                   # ninguém vê a pessoa fazer: o que se esconde não anuncia
PASSIVAS = ("represa", "jeito")                         # não se usam: valem o tempo todo (a represa em `_arte_cura`/`_arte_coro`, o jeito em `_refazer_jeito`)
TIQUE = 1.0                                             # s entre um ferimento e outro do que queima ou do chão que queima
ARMADILHAS_MAX = 2                                      # por pessoa: a terceira leva embora a mais antiga
MAX_RASTRO = 60                                         # quantos bichos o rastro mostra, dos mais perto aos mais longe
VISTA_DO_CHAO = 130.0                                   # m: o chão que queima se vê de longe
PARADO_PARA_TOCAR = 0.35                                # s: quem toca de longe precisa parar
LUTANDO = 6.0                                           # s desde o último golpe dado ou levado
PERTO_DO_FOGO = 9.0
CALOR_DA_LUTA, CALOR_DO_FOGO, CALOR_DO_GOLPE = 80.0, 8.0, 2.5      # o calor da forja: até onde volta, por segundo junto do fogo, por golpe com a própria obra
LENTO = 0.5
LASCA_MAIS, LASCA_DURA = 0.6, 5.0                       # a Lasca da Lâmina: quanto pesa a mais o golpe depois do Passo, e por quantos s espera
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


def de_gente(tc: Tecnica) -> bool:
    """O alvo é uma pessoa: as curas, a proteção, o escudo e o calor emprestado."""
    return tc.efeito in DE_GENTE or tc.para_gente


class Artes:
    """Metade de uma ZonaViva. Só usa o que ela já tem: t, jogadores, criaturas, terreno."""
    fogos: tuple[tuple[float, float], ...] = ()         # onde há fogo aceso na zona
    ao_reparar: Any = None                              # (pid, raio, quanto) -> quantas lâminas; com quanto 0, só olha
    paredes = False                                     # numa masmorra, o que fere de longe precisa enxergar

    # --- o que cada pessoa é ------------------------------------------------------------------------------
    @staticmethod
    def _refazer_jeito(j: "Jogador") -> None:
        """Soma os jeitos que a pessoa tem (na prática um por classe: a escolha do nível 7) em multiplicadores prontos."""
        m: dict[str, float] = {}
        for h in j.cb.habilidades:
            if h.jeito and _aplicavel(h, j.cb.arma, j.cb.calor):
                for k, v in h.jeito.items():
                    m[k] = m.get(k, 1.0) * (1.0 + v)
        j.jeito = m

    @staticmethod
    def _alcance_de(j: "Jogador", tc: Tecnica) -> float:
        return tc.alcance_max * j.jeito.get("alcance", 1.0) if tc.a_distancia else tc.alcance_max

    @staticmethod
    def _raio_de(j: "Jogador", tc: Tecnica) -> float:
        return tc.raio * j.jeito.get("area", 1.0) if tc.efeito in ("area", "fornalha", "coro") else tc.raio

    def _sob_golpe(self, j: "Jogador") -> bool:
        """Há um golpe pesado a caminho desta pessoa?"""
        return any(x.viva and x.pesado_ate > self.t and x.alvo == j.pid for x in self.criaturas) or self.unico is not None and self.unico.mira(j.pid)

    def _pode_empurrar(self, j: "Jogador") -> bool:
        return self.t >= j.firme_ate

    def _empurrar(self, j: "Jogador", para: tuple[float, float], trajeto: Optional[list[tuple[float, float]]] = None) -> bool:
        """A única porta para o que empurra uma pessoa (o Rei Golem e o Risca-Chão): quem firmou o pé não sai do lugar, e a Pedra da Conta segura um por luta."""
        if not self._pode_empurrar(j):
            self._ev("firmou", para=j.pid, jogador=j.pid)
            return False
        if not self._pode_levar(j, para):
            return False
        if j.cb.prende == "pedra_da_conta" and not j.pedra_gasta:
            j.pedra_gasta = True
            self._ev("firmou", para=j.pid, jogador=j.pid, pedra=True)
            return False
        self._levar(j, para, trajeto)
        return True

    def _protetor_de(self, j: "Jogador") -> Optional["Jogador"]:
        """Quem está tomando para si parte do que esta pessoa apanha: de pé, por perto, e não ela mesma."""
        if self.t >= j.protegido_ate or not j.protegido_por:
            return None
        p = self.jogadores.get(j.protegido_por)
        if p is None or p is j or p.caido(self.t) or math.dist(p.pos, j.pos) > j.protegido_raio:
            return None
        return p

    def _represa(self, j: "Jogador") -> float:
        """Quanto a próxima cura vale a mais, de 1 em diante: quem não cura por um tempo guarda a voz."""
        for h in j.cb.habilidades:
            if h.tecnica is not None and h.tecnica.efeito == "represa":
                return 1.0 + h.tecnica.valor * min(1.0, max(0.0, self.t - j.cura_em) / h.tecnica.duracao)
        return 1.0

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
        return not self._fora_do_limite(j, para)

    def _curou(self, j: "Jogador", o: "Jogador", quanto: float) -> None:
        """Para a zona que dá prêmio a quem participou."""
        if self.unico is not None:
            self.unico.curou(j.pid, o.pid, quanto)

    # --- antes: dá para usar? ---------------------------------------------------------------------------------
    def _arte_recusada(self, j: "Jogador", h: Habilidade, tc: Tecnica, c: Optional["Criatura"], alvo_id: Optional[str]) -> Optional[str]:
        f = self.caminho(j).folego
        if tc.custa and f is not None and j.reserva + 1e-6 < tc.custa:
            return "você precisa juntar mais calor" if f.em_brasa <= 100 else "falta voz: espere um pouco"
        if de_gente(tc) and self._de_quem(j, tc, alvo_id) is None:
            if tc.efeito == "chamar" and any(o.caido(self.t) and o is not j and math.dist(o.pos, j.pos) <= tc.alcance_max for o in self.jogadores.values()):
                return "não dá mais para levantar ninguém por perto nesta luta"
            return {"chamar": "ninguém caído por perto", "proteger": "ninguém do seu grupo por perto", "escudo": "ninguém por perto precisa de escudo",
                    "colher": "ninguém do seu grupo junta calor por perto"}.get(tc.efeito, "ninguém por perto está ferido")
        if tc.efeito == "provocar" and c is not None:
            if c.monstro.chefe:
                return "isto não se provoca"
            if c.ameaca and not any(p == j.pid or any(a.pid == p for a in self._aliados(j.pid)) for p in c.ameaca):
                return "esse bicho luta com outro grupo"
        if tc.a_distancia and c is not None and not self._longe_ve(j.pos, c.pos):
            return "não dá para ver daqui"
        if tc.efeito == "reparo" and (self.ao_reparar is None or not self.ao_reparar(j.pid, tc.raio, 0.0)):
            return "nenhuma lâmina por perto precisa de você"
        if tc.efeito == "folego" and j.hp >= j.vida - 0.5:
            return "você não está ferido"
        if tc.efeito in ("passo", "recuo") and self._para_onde(j, tc.valor) is None:
            return "não há para onde ir"
        return None

    def _de_quem(self, j: "Jogador", tc: Tecnica, alvo_id: Optional[str]) -> Optional["Jogador"]:
        """Quem recebe: a pessoa escolhida, se puder; senão, quem mais precisa, do grupo primeiro."""
        if tc.efeito == "proteger" or tc.para_gente:
            return self._de_aliado(j, tc, alvo_id)
        caido = tc.efeito == "chamar"
        perto = [o for o in self.jogadores.values() if o.caido(self.t) == caido and math.dist(o.pos, j.pos) <= tc.alcance_max and (not caido or o is not j)]
        if tc.efeito == "escudo":
            perto = [o for o in perto if o.escudo_ate <= self.t]                   # quem já tem um escudo não ganha outro
        elif caido:
            perto = [o for o in perto if self._levantavel(o)]                       # em luta de chefe, quem já está fora da luta não é levantado
        else:
            perto = [o for o in perto if caido or o.hp < o.vida - 0.5 and not (tc.efeito == "repique" and o.repique_ate > self.t)]
        escolhida = next((o for o in perto if o.pid == alvo_id), None)
        if escolhida is not None or not perto:
            return escolhida
        meus = {j.pid, *(o.pid for o in self._aliados(j.pid))}
        ordem = (lambda o: (o.pid not in meus, math.dist(o.pos, j.pos), o.pid)) if caido else (lambda o: (100.0 * o.hp / o.vida + (0.0 if o.pid in meus else DO_GRUPO_PRIMEIRO), o.pid))
        return min(perto, key=ordem)

    def _falta_calor(self, o: "Jogador") -> float:
        """Quanto de calor cabe em quem junta calor (o Mago, o Ferreiro); zero para quem não junta."""
        f = self.caminho(o).folego
        if f is not None and f.transborda:
            return 0.0 if self.t < o.apagado_ate else 100.0 - o.reserva
        return 100.0 - o.calor if any(h.custo_calor for h in o.cb.habilidades) else 0.0

    def _de_aliado(self, j: "Jogador", tc: Tecnica, alvo_id: Optional[str]) -> Optional["Jogador"]:
        """Só do grupo: quem toma o golpe de outro, ou lhe dá calor, precisa ser de confiança."""
        perto = [o for o in self._aliados(j.pid) if not o.caido(self.t) and math.dist(o.pos, j.pos) <= tc.alcance_max]
        if tc.efeito == "proteger":
            perto = [o for o in perto if not (o.protegido_por == j.pid and o.protegido_ate > self.t)]
            ordem = lambda o: (o.hp / o.vida, o.pid)                                        # quem está mais por um fio
        else:
            perto = [o for o in perto if self._falta_calor(o) > 0.5]
            ordem = lambda o: (-self._falta_calor(o), o.pid)                       # quem mais precisa
        escolhida = next((o for o in perto if o.pid == alvo_id), None)
        return escolhida or (min(perto, key=ordem) if perto else None)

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
                j.hp = max(1.0, j.hp - f.transborda * self._medida(j, self._regra_velha(j)))            # queima, e nunca derruba
                j.ultimo_dano = self.t
                j.reserva = DEPOIS_DE_TRANSBORDAR
                self._ev("transbordou", jogador=j.pid, valor=round(f.transborda * self._medida(j, self._regra_velha(j)), 1))
            else:
                j.reserva = 100.0

    def _arte(self, j: "Jogador", h: Habilidade, c: Optional["Criatura"], conj: dict[str, Any]) -> bool:
        """Verdadeiro se a habilidade era uma arte, e já aconteceu (ou já falhou)."""
        tc = tecnica(h)
        if not h.no_mundo:
            return False
        f = self.caminho(j).folego
        o = self._de_quem(j, tc, conj.get("alvo")) if de_gente(tc) else None
        if de_gente(tc) and o is None:
            self._ev("falhou", para=j.pid, id=h.id, motivo="ninguém por perto precisa disso agora")
            return True
        if tc.custa and f is not None:
            if j.reserva + 1e-6 < tc.custa:
                self._ev("falhou", para=j.pid, id=h.id, motivo="falta " + f.nome.lower())
                return True
        mult = self._multiplicador(j, h)
        tinha = j.reserva
        j.reserva -= tc.custa
        if tc.efeito not in ("passo", "recuo", "guarda", "folego", "reparo", "firme", "ficar", "armadilha", "rastro"):
            j.ultimo_golpe = self.t
        onde = conj.get("pos") or (c.pos if c is not None else o.pos if o is not None else j.pos)
        k = {"id": h.id, "jogador": j.pid, "de": [round(x, 2) for x in j.pos], "pos": [round(x, 2) for x in onde], "raio": round(self._raio_de(j, tc), 2)}
        if tc.linha:
            k["linha"] = True
            k["comprimento"] = round(self._alcance_de(j, tc), 2)
        if tc.efeito not in SILENCIOSAS:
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
        if tc.duracao > 0 and not c.monstro.chefe:
            c.atordoada_ate = max(c.atordoada_ate, self.t + tc.duracao)         # a pancada que deixa tonto (um chefe não fica)
        self._ferir(j, c, self._golpe(j, c) * mult * (tc.surpresa if conj.get("surpresa") else 1.0) * j.jeito.get("dano_um", 1.0), h.id)

    def _arte_colher(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        if tc.para_gente:
            return self._emprestar(j, h, tc, o)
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

    def _emprestar(self, j: "Jogador", h: Habilidade, tc: Tecnica, o: "Jogador") -> None:
        """O colher de ponta-cabeça: o calor que o Mago junta vai para um aliado (Mago ou Ferreiro), e sempre chega menos do que saiu."""
        f = self.caminho(o).folego
        if f is not None and f.transborda:
            quanto = min(tc.valor, 100.0 - o.reserva)
            self._ganhar(o, quanto)                                       # nunca além do que cabe: o calor emprestado não queima ninguém
        else:
            quanto = min(tc.valor, 100.0 - o.calor)
            o.calor += quanto
        if quanto > 0:
            self._ev("combinou", para=o.pid, jogador=o.pid, com=j.pid, id="brasa")

    def _na_linha(self, j: "Jogador", onde: tuple[float, float], tc: Tecnica, largura: float) -> list["Criatura"]:
        """Os bichos numa faixa que sai do corpo na direção de `onde`, até o alcance, com `largura` de cada lado."""
        alcance = self._alcance_de(j, tc)
        d = math.dist(j.pos, onde)
        ux, uz = ((onde[0] - j.pos[0]) / d, (onde[1] - j.pos[1]) / d) if d > 1e-6 else (math.cos(j.rumo), math.sin(j.rumo))
        out = []
        for x in self._em_volta(j, j.pos, alcance + largura):
            px, pz = x.pos[0] - j.pos[0], x.pos[1] - j.pos[1]
            s = max(0.0, min(alcance, px * ux + pz * uz))
            if math.hypot(px - ux * s, pz - uz * s) <= largura and self._longe_ve(j.pos, x.pos):
                out.append(x)
        return out

    def _arte_area(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        raio = self._raio_de(j, tc)
        if tc.duracao > 0:                                            # o chão que queima por um tempo
            ate = self.t + tc.duracao
            self.chaos.append({"dono": j.pid, "pos": onde, "raio": raio, "ate": ate, "prox": self.t + TIQUE, "valor": tc.valor, "mult": mult, "id": h.id})
            self._ev("chao", id=h.id, jogador=j.pid, pos=[round(x, 2) for x in onde], raio=round(raio, 2), ate=round(ate, 3))
            return
        alvos = self._na_linha(j, onde, tc, raio) if tc.linha else self._em_volta(j, onde, raio)
        self._avisar_bando(j, alvos)
        for x in alvos:
            self._ferir(j, x, self._golpe(j, x) * mult * self._reunido(j, x), h.id)

    def _arte_fornalha(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        j.reserva, j.apagado_ate = 0.0, self.t + tc.duracao
        alvos = self._em_volta(j, onde, self._raio_de(j, tc))
        self._avisar_bando(j, alvos)
        for x in alvos:
            self._ferir(j, x, self._golpe(j, x) * mult * tinha / tc.custa * self._reunido(j, x), h.id)

    def _arte_marca(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        if self.t < c.marcada_ate and c.marcada_em > tc.valor:
            return                                                        # uma marca fraca não apaga uma forte que ainda vale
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
        if h.id == "passo_para_o_lado" and j.cb.prende == "lasca_da_lamina" and self._sob_golpe(j):
            j.lasca_ate = self.t + LASCA_DURA                             # saiu de debaixo de um golpe pesado: o próximo golpe dela pesa mais
        self._levar(j, para, [de, para])
        if tc.duracao > 0:
            j.ligeiro_ate = self.t + tc.duracao

    def _arte_guarda(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        """Curta, para o instante do golpe: quem a usa à toa fica sem ela quando o pesado vem."""
        vale = min(GUARDA_MAX, tc.valor + j.cb.guarda_mais) if h.id == "guarda" and not self._regra_velha(j) else tc.valor
        self._defender(j, self.t + tc.duracao, vale)
        self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(self.t + tc.duracao, 3))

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

    def _curar(self, j: "Jogador", o: "Jogador", quanto: float, fonte: str, mostrar: bool = True) -> float:
        quanto *= 1.0 if self._regra_velha(j) else j.cb.cura
        de_fato = min(quanto * self._medida(o, self._regra_velha(o)), o.vida - o.hp)
        if o.caido(self.t) or de_fato <= 0:
            return 0.0
        o.hp += de_fato
        self._curou(j, o, de_fato)
        if mostrar:
            self._ev("curou", jogador=o.pid, por=j.pid, fonte=fonte, valor=round(de_fato, 1))
        for c in self.criaturas:
            if c.estado == "combate" and o.pid in c.ameaca and c.dono in (None, j.pid):      # a que é só dela não repara em mais ninguém
                c.participantes.add(j.pid)
                c.ameaca[j.pid] = c.ameaca.get(j.pid, 0.0) + ATENCAO_DA_CURA * self._golpe(j, c) * de_fato / 20.0
        return de_fato

    def _arte_cura(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        self._curar(j, o, tc.valor * self._represa(j) * j.jeito.get("cura_um", 1.0), h.id)
        j.cura_em = self.t

    def _arte_repique(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        o.repique_ate, o.repique_de, o.repique_vale = self.t + tc.duracao, j.pid, tc.valor / tc.duracao * j.jeito.get("cura_um", 1.0)
        o.repique_mostra = self.t + 1.0

    def _arte_coro(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        valor, raio = tc.valor * self._represa(j) * j.jeito.get("cura_area", 1.0), self._raio_de(j, tc)
        for x in list(self.jogadores.values()):
            if not x.caido(self.t) and math.dist(x.pos, j.pos) <= raio:
                self._curar(j, x, valor, h.id)
        j.cura_em = self.t

    def _arte_chamar(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        self._erguer(j, o, o.vida * tc.valor)
        self._curou(j, o, o.hp)

    # --- a árvore nova do degrau Normal (A1.2) --------------------------------------------------------------------------
    def _arte_lento(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        """O bicho anda devagar e, se `valor` diz, bate menos. Com potência, também fere (o Corte Baixo); sem ela, só esfria."""
        ate = self._segurar(c, tc.duracao)
        c.lenta_ate = ate
        if tc.valor > 0:
            c.fraca_ate, c.fraca_em = ate, tc.valor * (NO_CHEFE if c.monstro.chefe else 1.0)
        if h.potencia > 0:
            self._ferir(j, c, self._golpe(j, c) * mult, h.id)

    def _arte_firme(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        j.firme_ate = self.t + tc.duracao
        self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(j.firme_ate, 3))

    def _arte_ficar(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        j.ficar_ate = self.t + tc.duracao
        self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(j.ficar_ate, 3))

    def _arte_devolve(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        """Interrompe o golpe pesado e, se interrompeu mesmo, as outras recargas andam `valor` segundos."""
        cortou = c.pesado_ate > self.t
        if tc.interrompe:
            self._calar(j, h, c)
        if cortou:
            for k, v in list(j.recargas.items()):
                if k != h.id and v > self.t:
                    j.recargas[k] = max(self.t, v - tc.valor)
            self._ev("devolveu", para=j.pid, jogador=j.pid, id=h.id, valor=tc.valor)
        self._ferir(j, c, self._golpe(j, c) * mult * j.jeito.get("dano_um", 1.0), h.id)

    def _arte_provocar(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        """O bicho larga quem estava atacando e vem na pessoa: a ameaça dela passa a de quem mais tem, e um pouco mais."""
        c.ameaca[j.pid] = max(c.ameaca.get(j.pid, 0.0), max(c.ameaca.values(), default=0.0)) + max(tc.valor, 1.0)
        self._provocar(c, j.pid, 0.0)
        self._ev("provocou", jogador=j.pid, criatura=c.id, id=h.id)

    def _arte_proteger(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        o.protegido_por, o.protegido_ate, o.protegido_parte, o.protegido_raio = j.pid, self.t + tc.duracao, tc.valor, tc.raio or 12.0
        for quem in (o, j):
            self._ev("efeito", para=quem.pid, jogador=quem.pid, id=h.id, ate=round(o.protegido_ate, 3))

    def _arte_escudo(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        o.escudo_ate, o.escudo_resta, o.escudo_de = self.t + tc.duracao, tc.valor, j.pid
        self._ev("efeito", para=o.pid, jogador=o.pid, id=h.id, ate=round(o.escudo_ate, 3))

    def _arte_queima(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        c.queima_ate, c.queima_de, c.queima_prox = self.t + tc.duracao, j.pid, self.t + TIQUE
        c.queima_valor = self._golpe(j, c) * mult * tc.valor

    def _arte_armadilha(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        minhas = [a for a in self.armadilhas if a["dono"] == j.pid]
        if len(minhas) >= ARMADILHAS_MAX:
            self.armadilhas.remove(minhas[0])
        self.armadilhas.append({"dono": j.pid, "pos": j.pos, "raio": tc.raio, "ate": self.t + tc.valor, "prende": tc.duracao})

    def _arte_rastro(self, j, h, tc, c, o, onde, mult, tinha, conj) -> None:
        j.rastro_ate, j.rastro_raio = self.t + tc.duracao, tc.raio
        self._ev("efeito", para=j.pid, jogador=j.pid, id=h.id, ate=round(j.rastro_ate, 3))

    def _queimar(self, c: "Criatura") -> None:
        """O que a Brasa Lenta deixou: um ferimento por tique, até acabar, em nome de quem a acendeu."""
        if not c.queima_de:
            return
        if self.t > c.queima_ate + 1e-9:
            c.queima_de = ""
            return
        if self.t + 1e-9 < c.queima_prox:
            return
        c.queima_prox += TIQUE
        if c.estado == "voltando":
            return                                                        # o tique passa, sem ferir quem volta para casa
        j = self.jogadores.get(c.queima_de)
        if j is None:
            c.queima_de = ""
            return
        self._ferir(j, c, c.queima_valor, "brasa_lenta", em_tique=True)

    def _passar_o_que_fica(self) -> None:
        """As armadilhas no chão e o chão que queima."""
        t = self.t
        for a in list(self.armadilhas):
            dono = self.jogadores.get(a["dono"])
            if dono is None or t >= a["ate"]:
                self.armadilhas.remove(a)
                continue
            pegos = [x for x in self._em_volta(dono, a["pos"], a["raio"]) if x.estado in ("ociosa", "combate") and x.monstro.perigo > 0 and not x.monstro.chefe]
            if pegos:
                x = min(pegos, key=lambda x: (math.dist(x.pos, a["pos"]), x.id))
                self.armadilhas.remove(a)
                x.presa_ate = self._segurar(x, a["prende"])
                self._provocar(x, dono.pid, 0.0)
                self._ev("armadilha_pegou", criatura=x.id, jogador=dono.pid, pos=[round(v, 2) for v in a["pos"]])
        for a in list(self.chaos):
            dono = self.jogadores.get(a["dono"])
            if dono is None or t > a["ate"] + 1e-9:
                self.chaos.remove(a)
                continue
            if t + 1e-9 >= a["prox"]:
                a["prox"] += TIQUE
                if dono.caido(t):
                    continue                                              # quem caiu não mantém o fogo aceso
                for x in self._em_volta(dono, a["pos"], a["raio"]):
                    self._ferir(dono, x, self._golpe(dono, x) * a["mult"] * a["valor"], a["id"], em_tique=True)

    # --- o tempo -------------------------------------------------------------------------------------------------------
    def _passar_as_artes(self, j: "Jogador", passo: float) -> None:
        t = self.t
        if j.pedra_gasta and not self.lutando(j) and not any(c.estado == "combate" and j.pid in c.ameaca for c in self.criaturas):
            j.pedra_gasta = False                                         # a luta acabou: a Pedra volta a segurar
        if j.repique_ate > 0:
            if t <= j.repique_ate and not j.caido(t):
                por = self.jogadores.get(j.repique_de)
                if por is not None:
                    mostra = t >= j.repique_mostra
                    j.repique_junta += self._curar(por, j, j.repique_vale * passo, "repique", False)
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
            j.hp = max(1.0, j.hp - f.brasa_custa * self._medida(j, self._regra_velha(j)) * passo)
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

    def _ver_estados(self, j: "Jogador") -> dict[str, Any]:
        t = self.t
        resta = lambda ate: round(max(0.0, ate - t), 2)
        represa = next((h.tecnica for h in j.cb.habilidades if h.tecnica is not None and h.tecnica.efeito == "represa"), None)
        return {"firme": resta(j.firme_ate), "ficar": resta(j.ficar_ate), "escudo": resta(j.escudo_ate) if j.escudo_resta > 0 else 0.0,
                "protegido_por": j.protegido_por if t < j.protegido_ate else "", "rastro": resta(j.rastro_ate), "corre": round(j.jeito.get("corre", 1.0), 3),
                "represa": None if represa is None else round(min(1.0, max(0.0, t - j.cura_em) / represa.duracao), 2)}

    def _ver_rastro(self, j: "Jogador") -> list[dict[str, Any]]:
        """O que o Caçador lê no chão: os bichos por perto, mais longe do que a vista comum, e quais são únicos."""
        if self.t >= j.rastro_ate:
            return []
        perto = sorted((math.dist(c.pos, j.pos), c.id, c) for c in self.criaturas
                       if c.viva and c.monstro is not None and c.estado != "voltando" and c.dono in (None, j.pid) and math.dist(c.pos, j.pos) <= j.rastro_raio)
        return [{"id": c.id, "monstro": c.monstro.id, "nome": c.monstro.nome, "pos": [round(c.pos[0], 1), round(c.pos[1], 1)],
                 "unico": bool(c.errante or c.monstro.chefe)} for _, _, c in perto[:MAX_RASTRO]]

    def _ver_armadilhas(self, j: "Jogador") -> list[dict[str, Any]]:
        """Só quem a deixou sabe onde está."""
        return [{"pos": [round(a["pos"][0], 2), round(a["pos"][1], 2)], "raio": a["raio"], "resta": round(max(0.0, a["ate"] - self.t), 1)}
                for a in self.armadilhas if a["dono"] == j.pid]

    def _ver_chao(self, j: "Jogador") -> list[dict[str, Any]]:
        return [{"id": a["id"], "pos": [round(a["pos"][0], 2), round(a["pos"][1], 2)], "raio": round(a["raio"], 2), "resta": round(max(0.0, a["ate"] - self.t), 1)}
                for a in self.chaos if math.dist(a["pos"], j.pos) <= VISTA_DO_CHAO]

    def _ver_chama(self, j: "Jogador") -> float:
        """De 0 a 1, o calor que os outros enxergam num mago."""
        f = self.caminho(j).folego
        return round(min(1.0, j.reserva / 100.0), 2) if f is not None and f.em_brasa <= 100 else 0.0
