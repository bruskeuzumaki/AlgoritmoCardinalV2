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
    herois: tuple[str, ...]   # nomes visíveis; "um aventureiro anônimo" para quem não consentiu

    def texto(self) -> str:
        quem = ", ".join(self.herois)
        return f"Primeiro a derrotar {self.chefe}: {quem}."


@dataclass
class RegistroDeFeitos:
    _feitos: dict[tuple[str, int], Feito] = field(default_factory=dict)

    def registrar(self, dia: int, zona: str, nivel: int, combatentes: list[tuple[str, bool]]) -> Feito | None:
        """`combatentes` = [(id, consentiu)] de quem lutou. Devolve o feito se for o primeiro."""
        if nivel <= 0 or not combatentes or (zona, nivel) in self._feitos:
            return None
        chefe = monstros_da_zona(zona, chefe=True)[0]
        herois = tuple(jid if consentiu else "um aventureiro anônimo" for jid, consentiu in combatentes)
        feito = Feito(dia, zona, nivel, nome_do_chefe(chefe, nivel), herois)
        self._feitos[(zona, nivel)] = feito
        return feito

    def todos(self) -> list[Feito]:
        return sorted(self._feitos.values(), key=lambda f: (f.dia, f.zona, f.nivel))
