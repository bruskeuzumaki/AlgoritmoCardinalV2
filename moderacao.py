"""As denúncias da conversa, para o autor julgar. Pode rodar com o servidor ligado.

  py moderacao.py                      mostra o que espera decisão
  py moderacao.py --calar 3 --dias 7   aceita a denúncia 3 e cala a pessoa por sete dias
  py moderacao.py --arquivar 3         não havia nada ali
  py moderacao.py --oficial            no mundo oficial (vale com os outros também)
"""
import argparse
import sys
import time
from pathlib import Path

from cardinal.persistencia import Banco

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Denúncias da conversa.")
    ap.add_argument("--banco", default="")
    ap.add_argument("--oficial", action="store_true")
    ap.add_argument("--calar", type=int, metavar="N")
    ap.add_argument("--dias", type=float, default=7.0)
    ap.add_argument("--arquivar", type=int, metavar="N")
    a = ap.parse_args()
    a.banco = a.banco or ("dados/veldrava.db" if a.oficial else "dados/cardinal.db")
    if not Path(a.banco).exists():
        sys.exit(f"Não achei o banco {a.banco}.")
    b = Banco(a.banco)
    if a.calar is not None or a.arquivar is not None:
        n = a.calar if a.calar is not None else a.arquivar
        feito = b.julgar(n, "calado" if a.calar is not None else "arquivada", a.dias if a.calar is not None else 0.0)
        print(f"Denúncia {n}: " + ("não existe." if not feito else f"a voz descansa por {a.dias:g} dias." if a.calar is not None else "arquivada."))
    xs = b.denuncias()
    print(f"{len(xs)} esperando decisão.")
    for x in xs:
        print(f"\n{x['id']}. {x['apelido']} ({x['contra']}), por {x['motivo']}, em {time.strftime('%d/%m/%Y %H:%M', time.localtime(x['quando']))}")
        for f in x["conversa"]:
            print(f"   {'>>' if f['de'] == x['contra'] else '  '} [{f['canal']}] {f['apelido']}: {f['texto']}")
    b.fechar()
