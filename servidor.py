"""Sobe o mundo do Algoritmo Cardinal com o cliente jogável.

Uso:  python3 servidor.py [--porta 8765] [--dias 90] [--semente 3] [--dia-em 8] [--banco dados/cardinal.db] [--sem-banco]
Depois abra http://127.0.0.1:8765 no navegador (Chrome ou Edge, para a voz).
`--dia-em S`: um dia do mundo a cada S segundos (0 = o mundo fica parado).
Personagens e mundo são salvos em `--banco` (SQLite) e retomados na próxima vez. `--sem-banco` não salva nada.
"""
import argparse

from cardinal.persistencia import Banco
from cardinal.servico import Servico, criar_servidor

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="127.0.0.1")
ap.add_argument("--porta", type=int, default=8765)
ap.add_argument("--dias", type=int, default=90, help="dias simulados antes de abrir o mundo")
ap.add_argument("--semente", type=int, default=3)
ap.add_argument("--dia-em", type=float, default=8.0)
ap.add_argument("--banco", default="dados/cardinal.db", help="arquivo SQLite onde personagens e mundo são salvos")
ap.add_argument("--sem-banco", action="store_true", help="não salvar nada (tudo some ao fechar)")
a = ap.parse_args()
banco = None if a.sem_banco else Banco(a.banco)
if banco:
    print(f"Banco: {a.banco} ({banco.quantos_personagens()} personagens salvos)")
s = Servico(semente=a.semente, dias=a.dias, banco=banco)
print(f"Mundo: {s.situacao_do_mundo}")
if a.dia_em > 0:
    s.iniciar_relogio(a.dia_em)
s.iniciar_salvamento()
srv = criar_servidor(s, a.host, a.porta)
print(f"Mundo no dia {s.ciclo.dia}. Abra http://{a.host}:{a.porta}  (Ctrl+C para sair)")
try:
    srv.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    s.parar()
    srv.server_close()
    if banco:
        r = s.salvar(com_mundo=True)
        print(f"Salvo: mundo no dia {s.ciclo.dia}, {r['personagens']} personagem(ns) atualizados.")
        banco.fechar()
