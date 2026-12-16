"""Comparação: dois ramos puros (combate + ofício) contra o híbrido, por porta de entrada.
Uso: python3 estudos/comparacao_hibrido.py

Modelo (calibração provisória): o jogador gasta esforço nas duas atividades. Cada unidade de
esforço rende 1 xp ao ramo de combate e 1 xp ao ramo de ofício; no híbrido, as duas atividades
alimentam o mesmo nó (2 xp por unidade). Os pais entram no nível 1 do patamar da porta."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.progressao import ESPALHAMENTO, NIVEL_MAX, fatia_do_hibrido, orcamento, poder_de_classe, xp_para_subir


def nivel_com(raridade: str, xp: float) -> int:
    n = 1
    while n < NIVEL_MAX[raridade] and xp >= xp_para_subir(raridade, n):
        xp -= xp_para_subir(raridade, n)
        n += 1
    return n


def esforco_para_o_topo(raridade: str, xp_por_esforco: float) -> float:
    return sum(xp_para_subir(raridade, n) for n in range(1, NIVEL_MAX[raridade])) / xp_por_esforco


PORTAS = (  # (porta, raridade do pai de combate, raridade do pai de ofício, raridade do híbrido)
    ("rara", "incomum", "rara", "rara"),
    ("épica", "rara", "epica", "epica"),
    ("lendária", "epica", "lendaria", "lendaria"),
)

print(f"Fatia por área do híbrido: {ESPALHAMENTO:.0%} até a épica; no nó lendário, {fatia_do_hibrido('lendaria'):.0%} (fusão completa)\n")
print("1) NA PORTA (nível 1 dos dois lados)")
print(f"{'porta':9s} {'total pais':>10s} {'híbrido':>8s} {'dif.':>6s} | {'combate pai':>11s} {'híbrido':>8s} | {'ofício pai':>10s} {'híbrido':>8s}")
for nome, rc, ro, rh in PORTAS:
    pais = orcamento(rc, 1) + orcamento(ro, 1)
    hib = 2 * fatia_do_hibrido(rh) * orcamento(rh, 1)
    print(f"{nome:9s} {pais:10.0f} {hib:8.0f} {hib / pais - 1:+6.0%} | {orcamento(rc, 1):11.0f} {fatia_do_hibrido(rh) * orcamento(rh, 1):8.0f} | "
          f"{orcamento(ro, 1):10.0f} {fatia_do_hibrido(rh) * orcamento(rh, 1):8.0f}")

print("\n2) PODER DE COMBATE (x multiplicador), pai de combate contra híbrido, nível 1")
for nome, rc, ro, rh in PORTAS:
    print(f"  porta {nome:9s} pai {poder_de_classe(rc, 1):.2f}  híbrido {poder_de_classe(rh, 1, fatia_do_hibrido(rh)):.2f}")

print("\n3) AO LONGO DO ESFORÇO (total de atributos; pais sobem juntos, híbrido recebe xp das duas atividades)")
for nome, rc, ro, rh in PORTAS:
    print(f"  porta {nome}:")
    print(f"    {'esforço':>8s} {'pais':>7s} {'híbrido':>8s}")
    topo = max(esforco_para_o_topo(ro, 1.0), esforco_para_o_topo(rh, 2.0))
    for e in [0, topo * 0.25, topo * 0.5, topo * 0.75, topo, topo * 1.25]:
        pais = orcamento(rc, nivel_com(rc, e)) + orcamento(ro, nivel_com(ro, e))
        hib = 2 * fatia_do_hibrido(rh) * orcamento(rh, nivel_com(rh, 2 * e))
        print(f"    {e:8.0f} {pais:7.0f} {hib:8.0f}")

print("\n4) O TETO DE CADA CAMINHO (nível máximo)")
topo_l = orcamento("lendaria", NIVEL_MAX["lendaria"])
hib_max = 2 * fatia_do_hibrido('lendaria') * topo_l
for rotulo, total in (("ferreiro lendário + guerreiro épico", topo_l + orcamento("epica", NIVEL_MAX["epica"])),
                      ("ferreiro lendário + guerreiro lendário", 2 * topo_l)):
    print(f"  pais no topo ({rotulo}): {total:.0f}  | híbrido lendário: {hib_max:.0f} ({hib_max / total - 1:+.0%})")
print("  Com a fusão completa, o híbrido lendário se equipara a quem tem as duas lendárias em paralelo")
print("  (e ainda traz as habilidades que só ele tem). Nos patamares abaixo, ele é a opção mais versátil e que satura mais cedo.")
