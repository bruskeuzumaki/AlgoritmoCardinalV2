"""Registro de feitos da Guilda: quem foi o primeiro a derrotar cada forma evoluída de um chefe.

- Um feito por (masmorra, nível de mutação); só o primeiro conta.
- Só entra quem lutou de fato (XP > 0 na saída): carregado não é herói.
- Privacidade: o nome só aparece se o jogador consentiu; senão o registro diz "um aventureiro anônimo".
  Nenhuma estatística, classe ou atributo é gravado. O Cardinal não lê este registro.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .bestiario import monstros_da_zona, nome_do_chefe


@dataclass(frozen=True)
class Feito:
    dia: int
    zona: str
    nivel: int
    chefe: str
    herois: tuple[str, ...]   # ids internos; o que é PÚBLICO sai de RegistroDeFeitos.nomes_publicos()

    @property
    def titulo(self) -> str:
        return f"Matador de {self.chefe}"


ANONIMO = "um aventureiro anônimo"


@dataclass
class RegistroDeFeitos:
    """Feitos e títulos. Títulos são puramente cosméticos (nenhum atributo, nenhum bônus) e o nome só é
    público se o jogador consentiu e não o ocultou depois."""
    _feitos: dict[tuple[str, int], Feito] = field(default_factory=dict)
    _sem_consentimento: set[str] = field(default_factory=set)
    _ocultos: set[str] = field(default_factory=set)
    _titulos: dict[str, list[str]] = field(default_factory=dict)
    _equipado: dict[str, str] = field(default_factory=dict)

    def registrar(self, dia: int, zona: str, nivel: int, combatentes: list[tuple[str, bool]]) -> Feito | None:
        """`combatentes` = [(id, consentiu)] de quem lutou. Devolve o feito se for o primeiro."""
        if nivel <= 0 or not combatentes or (zona, nivel) in self._feitos:
            return None
        chefe = monstros_da_zona(zona, chefe=True)[0]
        feito = Feito(dia, zona, nivel, nome_do_chefe(chefe, nivel), tuple(j for j, _ in combatentes))
        self._feitos[(zona, nivel)] = feito
        for jid, consentiu in combatentes:
            if not consentiu:
                self._sem_consentimento.add(jid)
            self._titulos.setdefault(jid, []).append(feito.titulo)
            self._equipado.setdefault(jid, feito.titulo)
        return feito

    # --- privacidade ---------------------------------------------------
    def _publico(self, jid: str) -> bool:
        return jid not in self._sem_consentimento and jid not in self._ocultos

    def ocultar_nome(self, jid: str) -> None:
        self._ocultos.add(jid)

    def mostrar_nome(self, jid: str) -> bool:
        """Só desfaz o que o próprio jogador ocultou; quem nunca consentiu continua anônimo."""
        self._ocultos.discard(jid)
        return self._publico(jid)

    def nomes_publicos(self, feito: Feito) -> tuple[str, ...]:
        return tuple(j if self._publico(j) else ANONIMO for j in feito.herois)

    def texto(self, feito: Feito) -> str:
        return f"Primeiro a derrotar {feito.chefe}: {', '.join(self.nomes_publicos(feito))}."

    # --- títulos (cosméticos) -------------------------------------------
    def titulos_de(self, jid: str) -> list[str]:
        return list(self._titulos.get(jid, []))

    def equipar(self, jid: str, titulo: str) -> None:
        if titulo not in self._titulos.get(jid, []):
            raise ValueError("título que o personagem não tem")
        self._equipado[jid] = titulo

    def titulo_publico(self, jid: str) -> str | None:
        """O que os outros veem ao lado do nome: o título equipado, se o nome é público."""
        return self._equipado.get(jid) if self._publico(jid) else None

    def salao_de_trofeus(self, jid: str) -> list[str]:
        """O que um visitante vê no salão de troféus do solar: os títulos do dono, só se o nome dele é público."""
        return self.titulos_de(jid) if self._publico(jid) else []

    def reconhecido(self, jid: str) -> bool:
        """Reconhecimento no mundo (NPCs reagem): vale para quem tem título, público ou não.
        Não dá convite nem acesso a nada na Guilda: convites são iguais para todos."""
        return bool(self._titulos.get(jid))

    def saudacao_do_npc(self, jid: str) -> str | None:
        titulo = self.titulo_publico(jid)
        return f"Salve, {titulo}! A Guilda se lembra do seu feito." if titulo else None

    def todos(self) -> list[Feito]:
        return sorted(self._feitos.values(), key=lambda f: (f.dia, f.zona, f.nivel))
