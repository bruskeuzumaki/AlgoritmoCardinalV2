"""Demo: 240 dias com mercado entre jogadores. Uso: python3 demos/demo_mercado.py [seed]"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import sys
from collections import Counter
from cardinal.ciclo import Ciclo

seed = int(sys.argv[1]) if len(sys.argv) > 1 else 3
c = Ciclo(seed=seed, ferraria=True).rodar(240)
m = c.mercado
est = Counter(o.estado for o in m.ofertas.values())
print(f"Ofertas: {len(m.ofertas)} -> {dict(est)}")
print(f"Imposto retirado do mundo: {m.imposto_total} moedas | sucata paga pela Guilda: {m.sucata_paga}")
for r in ("normal", "incomum", "rara", "epica"):
    i = m.indice_de_precos(r)
    if i:
        print(f"  preço médio {r}: {i:.2f}x o valor de referência")
print("Armas dos aventureiros:", dict(Counter(p.arma.raridade for p in c.personagens.values() if p.arma)))
print("Classes de combate:", c.distribuicao_de_classes("combate"))
print("Classes de legado :", c.distribuicao_de_classes("legado"))
