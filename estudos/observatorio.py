"""Mostra o que o observatório juntou.

Uso:  python3 estudos/observatorio.py [--banco dados/cardinal.db] [--teste] [--dias 30]
`--teste` mostra o que veio dos companheiros. Sem ele, o que veio de gente; contagem com menos de 5 pessoas diferentes é omitida.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cardinal import observatorio
from cardinal.persistencia import Banco

ap = argparse.ArgumentParser()
ap.add_argument("--banco", default="dados/cardinal.db")
ap.add_argument("--teste", action="store_true", help="o que veio dos companheiros de teste")
ap.add_argument("--dias", type=int, default=30)
a = ap.parse_args()
if not Path(a.banco).exists():
    ap.error(f"não existe {a.banco}")
banco = Banco(a.banco)
resumo, omitidas = observatorio.resumir(banco.observacoes(a.dias), observatorio.TESTE if a.teste else observatorio.GENTE)
banco.fechar()
print(f"Últimos {a.dias} dias, {'companheiros de teste' if a.teste else 'gente que aceitou ser contada'}")
for tema, coisas in resumo.items():
    print(f"\n{tema}")
    for oque, c in sorted(coisas.items(), key=lambda x: -x[1]["vezes"]):
        medida = f"{c['soma'] / 60:8.1f} min" if tema == "tempo" else f"nota média {c['soma'] / c['vezes']:.0f}" if tema == "forja" else ""
        print(f"  {oque:34s} {c['vezes']:7.0f} vezes  {c['pessoas']:3.0f} pessoas  {medida}")
if not resumo:
    print("\nNada para mostrar ainda.")
if omitidas:
    print(f"\n{omitidas} contagens omitidas: vieram de pouca gente, e mostrá-las seria falar de alguém.")
olhar = observatorio.sinais(resumo)
if olhar:
    print("\nPara onde olhar:\n  " + "\n  ".join(olhar))
