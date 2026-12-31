"""Quanto a lâmina forjada muda a luta: a regra de antes de 31/12/2026 e a de agora (obras.fio). Não muda o jogo: só mede.

    python3 -m estudos.lamina            # a tabela, com o ataque comum
    python3 -m estudos.lamina 40         # mais lutas por caso
"""
from __future__ import annotations

import statistics as st
import sys

from cardinal import obras
from cardinal.bestiario import BESTIARIO
from cardinal.zona_viva import Criatura
from testes.test_divida import Jogo
from testes.test_obras import crua

BICHO = {m.id: m for m in BESTIARIO}
LAMINAS = [("espada da estrada", None, 0), ("ferro bruto, mal feita (20)", "ferro_bruto", 20), ("ferro bruto, mediana (55)", "ferro_bruto", 55),
           ("ferro bruto, ótima (95)", "ferro_bruto", 95), ("ferro refinado (70)", "ferro_refinado", 70), ("aço (70)", "aco", 70), ("aço, ótima (95)", "aco", 95)]
LUTAS = [("coelho_chifrudo", 1), ("lobo_cinzento", 3), ("javali_de_ferro", 4), ("golem_de_minerio", 8)]


def lutar(g: Jogo, bicho: str, nivel: int, metal, nota: int, agora: bool) -> tuple[int, float, float, float]:
    """(golpes até cair, segundos, vida que sobrou a ela, parte da vida que o bicho perdeu). Zero golpes: ela caiu antes."""
    s = g.s
    s.nivel_de_teste = nivel
    t, zid, v = g.novo("aprendiz")
    if metal:
        v.obras.append(obras.completar({**crua(nota=nota), "id": 1, "autor": v.pid, "material": metal}, "normal"))
        v.empunhada = 1
        s._pesar_a_arma(v)
    if not agora:
        v.combatente.poder *= 1.0 + v.combatente.tecnica
        v.combatente.fio = 1.0
    viva = s.zonas_compartilhadas["campo_aberto"]["viva"]
    for c in viva.criaturas:
        c.estado, c.renasce_em = "morta", 1e9
    j = g.j(v)
    g.por(v, (-124.0, -724.0))
    c = Criatura("alvo", (-122.5, -724.0), dono=v.pid)
    viva.criaturas.append(c)
    viva._vestir_criatura(c, BICHO[bicho], 1.0, True)
    c.foge = False                                # bicho que foge volta inteiro, e aqui ninguém corre atrás
    golpes, comecou = 0, viva.t
    for k in range(3000):
        r = g.passo(t, zid, 0.1, *([{"tipo": "atacar", "alvo": "alvo"}] if k == 0 else []))
        golpes += sum(e["tipo"] == "dano" for e in r["eventos"])
        if not c.viva or j.caido(viva.t):
            break
    fim = (golpes if not c.viva else 0, viva.t - comecou, max(0.0, j.hp), 1.0 if not c.viva else 1.0 - c.vida / c.vida_total)
    viva.criaturas = [x for x in viva.criaturas if x is not c]
    s.sair_da_zona(zid, t)
    return fim


def main() -> None:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    g = Jogo()
    for agora in (False, True):
        print("\nAGORA" if agora else "\nANTES")
        print(f"{'lâmina':32}" + "".join(f"{b.split('_')[0]} nv{nv}".rjust(26) for b, nv in LUTAS))
        for nome, metal, nota in LAMINAS:
            linha = f"{nome:32}"
            for bicho, nivel in LUTAS:
                x = [lutar(g, bicho, nivel, metal, nota, agora) for _ in range(n)]
                ok = [a for a in x if a[0]]
                linha += (f"{st.mean(a[0] for a in ok):4.1f} golpes, sobra {st.mean(a[2] for a in ok):3.0f}" if len(ok) * 2 > n
                          else f"cai; tirou {100 * st.mean(a[3] for a in x):.0f}%").rjust(26)
            print(linha)


if __name__ == "__main__":
    main()
