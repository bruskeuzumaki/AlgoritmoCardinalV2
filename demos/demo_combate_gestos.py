"""Demo: uma luta por gestos, com reprodução no servidor e tentativa de trapaça.
Uso: python3 demos/demo_combate_gestos.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random
from cardinal.combate import Arma, poder_do_monstro
from cardinal.combate_gestos import Combatente, ErroDeLuta, jogar, reproduzir
from cardinal.habilidades import HABILIDADES

perigo, semente = 0.5, 42
M = poder_do_monstro(perigo)
hab = (HABILIDADES["golpe_de_forja"], HABILIDADES["brasa_na_lamina"])
arma = Arma("rara", 78.0, True)
for nome, s in (("novato", 0.25), ("veterano", 0.6), ("mestre", 0.95)):
    cb = [Combatente(nome, 1.1 * M, hab, arma, 80.0)]
    log = jogar(cb, [s], perigo, semente, random.Random(1))
    r = reproduzir(cb, perigo, semente, log)
    gestos = ", ".join(f"{h} {p:.0%}" for _, h, p in r.habilidades_usadas) or "nenhuma"
    print(f"{nome:9s} {'VENCEU' if r.venceu else 'perdeu':6s} em {r.tempo:5.1f}s | ações no log: {len(log):3d} | habilidades: {gestos}")

print("\nTrapaça: o cliente manda um golpe a 80 m/s...")
try:
    reproduzir([Combatente("x", 1.0)], perigo, semente,
               [{"t": 1.0, "quem": 0, "acao": "golpear", "vel": 80.0, "mira": 0.0}])
except ErroDeLuta as e:
    print("  recusado pelo servidor:", e)
