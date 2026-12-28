"""O que mais pesa na foto do mundo. Só lê: o banco não é alterado, e pode rodar com o servidor fechado ou aberto.

Uso:  python3 pesar.py [--banco dados/cardinal.db]      (o mundo oficial: --banco dados/veldrava.db)
"""
import argparse
import os
import pickle
import sqlite3
import sys
from pathlib import Path

from cardinal import foto
from cardinal.ciclo import Ciclo


def peso(o) -> int:
    return len(pickle.dumps(o, protocol=pickle.HIGHEST_PROTOCOL))


def quantos(o) -> str:
    return f"{len(o)} itens" if isinstance(o, (list, dict, set, tuple)) else type(o).__name__


def partes(o, donos, raiz=False) -> list[tuple[int, str, str]]:
    """Cada campo pesado sozinho. O que é campo do mundo (`donos`) e aparece dentro de outro conta só uma vez, no lugar dele."""
    dos_donos = {id(d) for d in donos if hasattr(d, "__dict__")}

    def proprio(v):
        if not hasattr(v, "__dict__"):
            return v
        return {k: x for k, x in vars(v).items() if id(x) not in dos_donos}
    return sorted(((peso(proprio(v)), k, quantos(v)) for k, v in vars(o).items() if raiz or id(v) not in dos_donos), reverse=True)


def pesar(caminho: str) -> list[str]:
    con = sqlite3.connect(f"{Path(caminho).resolve().as_uri()}?mode=ro", uri=True)
    try:
        linha = con.execute("SELECT foto, dia FROM mundo_atual WHERE id = 1").fetchone()
    finally:
        con.close()
    if linha is None:
        return ["Este banco ainda não tem mundo."]
    conteudo, _ = foto.ler(linha[0], Ciclo(seed=3, ferraria=True))          # o molde só completa campo que falta: qualquer semente serve
    c, total = conteudo["ciclo"], peso(conteudo)
    donos = list(vars(c).values())
    mb = lambda n: f"{n / 1e6:7.2f} MB"
    saida = [f"Mundo no dia {linha[1]}: {mb(total).strip()} na foto", "", f"{mb(peso(conteudo['eventos']))}  acontecimentos públicos ({quantos(conteudo['eventos'])})"]
    for n, nome, q in partes(c, donos, raiz=True)[:10]:
        saida.append(f"{mb(n)}  {nome} ({q})")
        dentro = getattr(c, nome)
        if n > total * 0.03 and hasattr(dentro, "__dict__"):
            saida += [f"            {mb(m)}  .{k} ({qk})" for m, k, qk in partes(dentro, donos)[:3] if m > total * 0.01]
    return saida


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--banco", default="dados/cardinal.db")
    a = ap.parse_args()
    if not os.path.exists(a.banco):
        ap.error(f"não existe {a.banco}")
    try:
        print("\n".join(pesar(a.banco)))
    except foto.ErroDaFoto as e:
        sys.exit(f"A foto não abriu: {e}")
    except sqlite3.OperationalError as e:
        sys.exit(f"O banco está ocupado ou não é do jogo ({e}). Se o servidor está gravando, tente de novo daqui a pouco.")
