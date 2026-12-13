"""Sobe o mundo do Algoritmo Cardinal com o cliente jogável.

Uso:  python3 servidor.py [--porta 8765] [--dias 90] [--semente 3] [--dia-em 8]
Depois abra http://127.0.0.1:8765 no navegador (Chrome ou Edge, para a voz).
`--dia-em S`: um dia do mundo a cada S segundos (0 = o mundo fica parado).
"""
import argparse

from cardinal.servico import Servico, criar_servidor

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="127.0.0.1")
ap.add_argument("--porta", type=int, default=8765)
ap.add_argument("--dias", type=int, default=90, help="dias simulados antes de abrir o mundo")
ap.add_argument("--semente", type=int, default=3)
ap.add_argument("--dia-em", type=float, default=8.0)
a = ap.parse_args()
print(f"Simulando {a.dias} dias de mundo...")
s = Servico(semente=a.semente, dias=a.dias)
if a.dia_em > 0:
    s.iniciar_relogio(a.dia_em)
srv = criar_servidor(s, a.host, a.porta)
print(f"Mundo no dia {s.ciclo.dia}. Abra http://{a.host}:{a.porta}  (Ctrl+C para sair)")
try:
    srv.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    s.parar()
    srv.server_close()
