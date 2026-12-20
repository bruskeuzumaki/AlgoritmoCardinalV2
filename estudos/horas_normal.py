"""A1.5, horas por nível: quanto tempo cada nível do degrau Normal leva, por classe, caçando um só tipo de bicho.

Uso: python3 estudos/horas_normal.py [lutas] [segundos_entre_lutas]
É uma ESTIMATIVA com bot: tempo de abate medido em `estudos/caminhos.lutar` (uma pessoa contra um bicho), XP de `progressao.xp_de_abate`
e um tempo fixo entre lutas (achar o bicho, andar, descansar; padrão 25 s). Não conta ofício, contrato nem conversa, que também dão experiência.
Meta do plano (a1-arvore.md, seção 2): 4 a 6 horas por nível. Quem joga por XP de abate puro deve ficar perto, ou acima, disso.
"""
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import caminhos                                            # noqa: E402
from cardinal import estrada, progressao                   # noqa: E402

LUTAS = int(sys.argv[1]) if len(sys.argv) > 1 else 12
ENTRE = float(sys.argv[2]) if len(sys.argv) > 2 else 25.0
BICHOS = ("lobo_cinzento", "javali_de_ferro", "golem_de_minerio")
NIVEIS = (1, 4, 7)


def main():
    print(f"Horas para SUBIR cada nível do Normal (meta 4 a 6 h). {LUTAS} lutas por célula; {ENTRE:.0f} s entre lutas.")
    for bicho in BICHOS:
        m = caminhos.BICHO[bicho]
        print(f"\n{bicho}")
        for classe in estrada.ESTRADAS:
            linha = []
            for n in NIVEIS:
                poder = estrada.poder({**estrada.nova(), "degrau": "normal", "nivel": n}, classe)
                xp = progressao.xp_de_abate(m.perigo, m.patamar, poder)
                tempos = [caminhos.lutar(classe, bicho, 11 + k, cb=caminhos.na_estrada(classe, "normal", n))[0] for k in range(LUTAS)]
                abate = st.mean(tempos)
                horas = estrada.CUSTO["normal"][n - 1] / xp * (abate + ENTRE) / 3600.0
                linha.append(f"nível {n}: {horas:5.1f} h (abate {abate:4.1f} s, {xp:.2f} xp)")
            print(f"  {classe:12s} " + "   ".join(linha))


main()
