"""A prova do Cardinal: mundos de mentira em que a resposta certa é conhecida, e ele não.

Uso: python3 estudos/prova_do_cardinal.py [mundos] [--semente 1000] [--conselho outro_conselho.py]
Cada mundo tem nove campos. O gabarito de cada um sai do MOTOR DE LUTA do jogo: a chance de cair de quem luta sozinho, na média dos
caminhos, da mão de cada pessoa e de quantos bichos vêm juntos. Trinta dias de gente jogam nele, e o Cardinal só recebe as contagens.
  aliviar    está certo se, sozinho, se cai de verdade em mais de 25% das lutas
  endurecer  está certo se se cai de verdade em menos de 4%
  povoar     está certo se o campo tem mesmo poucos bichos e não está duro demais
O que isto NÃO prova: que gente se comporta como esta gente de mentira. Quem diz isso é o placar (python3 conselho.py), com mudanças medidas no mundo.
"""
import argparse
import bisect
import dataclasses
import datetime
import importlib.util
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal import conselho, observatorio  # noqa: E402
from cardinal.caminhos import CAMINHOS  # noqa: E402
from estudos import caminhos as luta  # noqa: E402

FORCAS = (0.4, 0.55, 0.7, 0.85, 1.0, 1.2, 1.45, 1.75, 2.1, 2.6, 3.2, 4.0, 5.0)
LUTAS = 6
VEM_JUNTOS = ((1, 0.60), (2, 0.25), (3, 0.15))
MAO = 0.35                         # o quanto uma pessoa difere da outra
HOJE = datetime.date(2026, 12, 18)
_BICHOS, _curva = dict(luta.BICHO), {}


def cair(quem, bicho, juntos, forca):
    """A chance de cair, pelo motor de luta, entre as forças medidas."""
    def medir(g):
        k = (quem, bicho, juntos, g)
        if k not in _curva:
            luta.BICHO = {**_BICHOS, bicho: dataclasses.replace(_BICHOS[bicho], patamar=_BICHOS[bicho].patamar * g)}
            _curva[k] = sum(luta.lutar(quem, bicho, 100 + s, quantos=juntos)[2] for s in range(LUTAS)) / LUTAS
        return _curva[k]
    if forca <= FORCAS[0] or forca >= FORCAS[-1]:
        return medir(FORCAS[0] if forca <= FORCAS[0] else FORCAS[-1])
    i = bisect.bisect(FORCAS, forca)
    a, b = FORCAS[i - 1], FORCAS[i]
    return medir(a) + (medir(b) - medir(a)) * (forca - a) / (b - a)


def sozinho(bicho, quem, mao, forca):
    return sum(p * cair(quem, bicho, n, forca * mao) for n, p in VEM_JUNTOS)


def pessoa(rng):
    return {"quem": rng.choice(list(CAMINHOS)), "mao": rng.lognormvariate(0.0, MAO), "joga": rng.lognormvariate(0.0, 0.8), "grupo": rng.random() < 0.4}


GENTE_TODA = (lambda r: [pessoa(r) for _ in range(300)])(random.Random(9))        # a mesma gente toda em todos os campos


def mundo(semente, igual=False, gente=(6, 12, 25, 60)):
    """(linhas do observatório, gabarito por campo)."""
    rng = random.Random(semente)
    todos, linhas, gabarito = [pessoa(rng) for _ in range(rng.choice(gente))], [], {}
    contas = {}
    for r in conselho.CAMPOS.values():
        forca, poucos = rng.choice((0.4, 0.6, 1.0, 1.5, 2.2, 3.0)) * rng.uniform(0.9, 1.1), rng.random() < 0.2
        forca = 1.0 if igual else forca
        real = sum(sozinho(r.nativo, p["quem"], p["mao"], forca) for p in GENTE_TODA) / 300         # o gabarito é da gente toda que poderia ir, não de quem foi
        gabarito[r.id] = {"queda": real, "poucos": poucos,
                          "depois": {x: sum(sozinho(r.nativo, p["quem"], p["mao"], forca * x) for p in GENTE_TODA) / 300 for x in (0.9, 1.1)}}
        vao = [p for p in todos if rng.random() < 0.6]
        chance = [sozinho(r.nativo, p["quem"], p["mao"], forca) for p in vao]
        for d in range(1, 31):
            dia = (HOJE - datetime.timedelta(days=d)).isoformat()
            abates = quedas = lutas = caidas = 0
            tempo, quem_abate, quem_cai, quem_so, quem_esta = 0.0, 0, 0, 0, 0
            for p, c in zip(vao, chance):
                if rng.random() > 0.35:
                    continue
                n = max(1, round(rng.expovariate(1 / (8 * p["joga"]))))
                # em grupo cai-se bem menos, e cada um dos quatro conta o mesmo bicho
                k = c * 0.35 if p["grupo"] else c
                q = sum(rng.random() < k for _ in range(n))
                abates, quedas, quem_esta = abates + n - q, quedas + q, quem_esta + 1
                quem_abate, quem_cai = quem_abate + (n > q), quem_cai + (q > 0)
                tempo += n * (200.0 if poucos else 50.0) * rng.uniform(0.8, 1.25) / (1.6 if p["grupo"] else 1.0)
                if not p["grupo"]:
                    m = min(n, observatorio.LUTAS_POR_PESSOA)
                    lutas, quem_so = lutas + m, quem_so + 1
                    destas = q if m == n else sum(rng.random() < k for _ in range(m))
                    caidas += destas
                    x = contas.setdefault((dia, f"{p['quem']}:{r.nativo}"), [0, 0.0, set()])
                    x[0], x[1] = x[0] + m, x[1] + destas
                    x[2].add(id(p))
            for tema, v, s, quantos in (("abate", abates, abates, quem_abate), ("queda", quedas, quedas, quem_cai), ("tempo", quem_esta * 6, tempo, quem_esta), ("sozinho", lutas, caidas, quem_so)):
                if v:
                    linhas.append((dia, "gente", tema, r.id, v, float(s), quantos))
    linhas += [(dia, "gente", "caminho", oque, n, float(q), len(quem)) for (dia, oque), (n, q, quem) in contas.items()]
    return linhas, gabarito


def previsao_errou(p, gab):
    """Quanto a previsão da proposta errou a queda de depois, contra o motor, e quanto errava quem dissesse que nada muda."""
    g, x = gab[p.alvo_chave.split(":")[1]], p.diffs[0]["para"] / p.diffs[0]["de"]
    if p.diffs[0]["caminho"] != ["dificuldade"] or "queda_depois" not in p.simulacao:
        return None
    real = g["depois"][round(x, 1)]
    return abs(p.simulacao["queda_depois"] - real), abs(p.simulacao["queda_agora"] - real), p.simulacao["faixa"][0] <= real <= p.simulacao["faixa"][1]


def certo(p, gab):
    d, g = p.diffs[0], gab[p.alvo_chave.split(":")[1]]
    if d["caminho"] == ["criaturas"]:
        return "povoar", g["poucos"] and g["queda"] <= 0.25
    return ("aliviar", g["queda"] > 0.25) if d["para"] < d["de"] else ("endurecer", g["queda"] < 0.04)


def provar_avisos(mundos, semente):
    """Os campos como são hoje, e gente bastante: ele aponta o caminho certo?"""
    mao = random.Random(9)
    maos = [mao.lognormvariate(0.0, MAO) for _ in range(300)]
    real = {(q, b): sum(sozinho(b, q, m, 1.0) for m in maos) / 300 for q in CAMINHOS for b in {r.nativo for r in conselho.CAMPOS.values()}}
    ditos = []
    for k in range(mundos):
        linhas, _ = mundo(semente + k, True, (60, 120, 200))
        ditos += [(a["caminho"], a["bicho"]) for a in conselho.Conselho().avisos(linhas)]
    certos = sum(real[x] > conselho.CAI_DEMAIS / 2 for x in ditos)
    print(f"\navisos sobre caminhos: {certos} de {len(ditos)} certos, em {mundos} mundos")
    for x in sorted(set(ditos), key=lambda x: -ditos.count(x)):
        print(f"  {x[0]:12} {x[1]:18} dito em {ditos.count(x)} mundos; de verdade cai em {real[x]:.0%}")


def provar(cs, mundos, semente):
    ditas, falta, havia, previsoes = [], 0, 0, []
    for k in range(mundos):
        linhas, gab = mundo(semente + k)
        ps = cs.Conselho().opinar(linhas, HOJE)
        ditas += [certo(p, gab) for p in ps]
        previsoes += [v for p in ps if (v := previsao_errou(p, gab))]
        duros = {r for r, g in gab.items() if g["queda"] > 0.25}
        havia += len(duros)
        falta += len(duros - {p.alvo_chave.split(":")[1] for p in ps if p.diffs[0]["caminho"] == ["dificuldade"] and p.diffs[0]["para"] < p.diffs[0]["de"]})
    return ditas, havia, falta, previsoes


def contar(cs, mundos, semente):
    ditas, havia, falta, previsoes = provar(cs, mundos, semente)
    print(f"{mundos} mundos, {len(ditas)} propostas, {sum(b for _, b in ditas) / max(1, len(ditas)):.0%} certas")
    for tipo in ("aliviar", "endurecer", "povoar"):
        x = [b for t, b in ditas if t == tipo]
        print(f"  {tipo:10} {sum(x):4} de {len(x):4}" + (f"   {sum(x) / len(x):.0%}" if x else ""))
    provas = [sum(b for _, b in ditas[i:i + 10]) for i in range(0, len(ditas) - 9, 10)]
    if provas:
        print(f"  em {len(provas)} provas de dez propostas, passou (8 ou mais) em {sum(x >= 8 for x in provas)}; a pior teve {min(provas)}")
    print(f"  de {havia} campos duros demais, ele deixou passar {falta}")
    if previsoes:
        n = len(previsoes)
        print(f"  previsão da queda de depois, em {n} propostas: errou {sum(a for a, _, _ in previsoes) / n * 100:.1f} pontos em média; quem dissesse que nada muda, {sum(b for _, b, _ in previsoes) / n * 100:.1f}; "
              f"o real ficou dentro da faixa em {sum(c for _, _, c in previsoes) / n:.0%}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mundos", nargs="?", type=int, default=100)
    ap.add_argument("--semente", type=int, default=1000)
    ap.add_argument("--conselho", default=None, help="outro arquivo de conselho, para comparar com uma versão antiga")
    a = ap.parse_args()
    cs = conselho
    if a.conselho:
        spec = importlib.util.spec_from_file_location("cardinal._outro_conselho", a.conselho)
        cs = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cs
        spec.loader.exec_module(cs)
    contar(cs, a.mundos, a.semente)
    if cs is conselho:
        provar_avisos(max(10, a.mundos // 5), a.semente)
