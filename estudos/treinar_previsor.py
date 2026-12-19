"""Treina o previsor do Cardinal (cardinal/previsor.py) nas lutas do motor e mede quanto ele erra em lutas que nunca viu.

Uso: python3 estudos/treinar_previsor.py [amostras] [--semente 1] [--redes 7] [--sem-gravar]
Cada amostra é um campo de mentira: uma gente (caminhos, mãos e bichos juntos variados), uma força de bicho e um passo de dificuldade.
O gabarito sai do MOTOR DE LUTA (as mesmas contas de estudos/prova_do_cardinal.py): a queda de quem luta sozinho antes e depois do passo.
A rede recebe só o que o Cardinal enxerga de verdade: o bicho, a queda de hoje (medida em um número finito de lutas, com ruído) e o passo.
Compara com duas réguas sem aprendizado: "nada muda" e uma regra de um número só, ajustada nos mesmos dados.
O treino usa numpy (é estudo); o jogo só faz a conta, em Python puro. Os pesos vão para mundos/veldrava/previsor.json.
O que isto NÃO prova: que gente de verdade cai como esta gente de mentira.
"""
import argparse
import datetime
import json
import math
import random
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal import acervo, conselho  # noqa: E402
from cardinal.caminhos import CAMINHOS  # noqa: E402
from cardinal.previsor import logit, sigmoide, tracos  # noqa: E402
from estudos.prova_do_cardinal import MAO, sozinho  # noqa: E402

BICHOS = sorted({r.nativo for r in conselho.CAMPOS.values()})
OCULTAS = 10
PASSO_COLUNA = len(BICHOS) + 1        # onde o passo (em log) mora nos traços; ver previsor.tracos
PASSO_MAX = 0.35                    # o passo vai de e^-0.35 a e^0.35 (de 0,70 a 1,42 vezes); o jogo anda de 0,1 em 0,1, entre 0,7 e 1,3
SAIDA = acervo.MUNDOS / acervo.MUNDO / "previsor.json"


def gente(rng):
    """Uma gente de mentira: os caminhos pesam diferente de campo para campo, e cada um tem a sua mão."""
    nomes = list(CAMINHOS)
    pesos = [rng.random() ** 2 + 0.05 for _ in nomes]
    n, abre = rng.randint(150, 300), rng.uniform(0.7, 1.4)
    return [(rng.choices(nomes, pesos)[0], rng.lognormvariate(0.0, MAO * abre)) for _ in range(n)]


def amostras(semente, quantas):
    """(x, alvo, queda de hoje da gente toda, queda de depois da gente toda, razão, lutas medidas, queda vista, bicho, pessoas que jogaram)."""
    rng, ruido, saida = random.Random(semente), np.random.default_rng(semente), []
    for _ in range(quantas):
        bicho, povo = rng.choice(BICHOS), gente(rng)
        forca, razao = math.exp(rng.uniform(math.log(0.4), math.log(4.0))), math.exp(rng.uniform(-PASSO_MAX, PASSO_MAX))
        antes = sum(sozinho(bicho, q, m, forca) for q, m in povo) / len(povo)
        depois = sum(sozinho(bicho, q, m, forca * razao) for q, m in povo) / len(povo)
        # quem de fato jogou é só uma parte da gente: poucas pessoas dão uma queda de hoje torta, além do ruído das lutas
        k = int(math.exp(rng.uniform(math.log(5), math.log(120))))
        foram = rng.sample(povo, k)
        dos_que_foram = sum(sozinho(bicho, q, m, forca) for q, m in foram) / k
        lutas = max(20, int(k * rng.uniform(5, 60)))
        visto = ruido.binomial(lutas, min(max(dos_que_foram, 0.0), 1.0)) / lutas
        saida.append((tracos(BICHOS, bicho, visto, razao), logit(depois) - logit(visto), antes, depois, razao, lutas, visto, bicho, k))
    return saida


def matrizes(xs):
    return np.array([x[0] for x in xs]), np.array([x[1] for x in xs])


def treinar_uma(x, y, vx, vy, rng, epocas=1500, taxa=0.01):
    """Uma rede de uma camada escondida, com Adam e parada pela validação. Devolve os pesos."""
    n_in = x.shape[1]
    p = {"w1": rng.normal(0, 0.5, (OCULTAS, n_in)), "b1": np.zeros(OCULTAS), "w2": rng.normal(0, 0.5, OCULTAS), "b2": np.zeros(())}
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v2 = {k: np.zeros_like(v) for k, v in p.items()}
    melhor, parou = (float("inf"), {k: v.copy() for k, v in p.items()}), 0

    def frente(q, a):
        h = np.tanh(a @ q["w1"].T + q["b1"])
        fora = h @ q["w2"] + q["b2"]
        return h, fora, a[:, PASSO_COLUNA] * np.logaddexp(0.0, fora)      # o passo vezes uma inclinação positiva (softplus)

    for e in range(1, epocas + 1):
        h, fora, saida = frente(p, x)
        erro = (saida - y) / len(y) * x[:, PASSO_COLUNA] / (1.0 + np.exp(-fora))       # dPerda/dfora
        g = {"w2": h.T @ erro * 2, "b2": erro.sum() * 2}
        dh = np.outer(erro, p["w2"]) * (1 - h * h) * 2
        g["w1"], g["b1"] = dh.T @ x, dh.sum(0)
        for k in p:
            m[k] = 0.9 * m[k] + 0.1 * g[k]
            v2[k] = 0.999 * v2[k] + 0.001 * g[k] ** 2
            p[k] = p[k] - taxa * (m[k] / (1 - 0.9 ** e)) / (np.sqrt(v2[k] / (1 - 0.999 ** e)) + 1e-8)
        if e % 10 == 0:
            perda = float(np.mean((frente(p, vx)[2] - vy) ** 2))
            if perda < melhor[0] - 1e-7:
                melhor, parou = (perda, {k: v.copy() for k, v in p.items()}), 0
            else:
                parou += 1
                if parou >= 15:
                    break
    return melhor[1]


def prever(redes, xs):
    """(média, desvio) do que as redes somam ao logit."""
    d = np.array([xs[:, PASSO_COLUNA] * np.logaddexp(0.0, np.tanh(xs @ r["w1"].T + r["b1"]) @ r["w2"] + r["b2"]) for r in redes])
    return d.mean(0), d.std(0)


LIMITES_DA_QUEDA, LIMITES_DAS_PESSOAS = (0.03, 0.08, 0.15, 0.30, 0.50), (15, 40)


def faixas(redes, valida):
    """Em cada canto (queda prevista, quantas pessoas jogaram num dia) o quanto a previsão errou, nos 2,5% e 97,5% dos campos de validação."""
    x, _ = matrizes(valida)
    m, _ = prever(redes, x)
    sobra = [[[] for _ in range(len(LIMITES_DA_QUEDA) + 1)] for _ in range(len(LIMITES_DAS_PESSOAS) + 1)]
    for t, d in zip(valida, m):
        p = sigmoide(logit(t[6]) + d)
        sobra[sum(t[8] >= e for e in LIMITES_DAS_PESSOAS)][sum(p >= e for e in LIMITES_DA_QUEDA)].append(t[3] - p)
    todos = [r for linha in sobra for c in linha for r in c]
    q = lambda c: [round(float(np.quantile(c if len(c) >= 30 else todos, f)), 4) for f in (0.025, 0.975)]
    return {"limites_da_queda": list(LIMITES_DA_QUEDA), "limites_das_pessoas": list(LIMITES_DAS_PESSOAS), "sobra": [[q(c) for c in linha] for linha in sobra]}


def ficha(redes, f, medidas, dados):
    arred = lambda a: np.round(np.asarray(a, dtype=float), 5).tolist()
    return {"versao": 1, "feito_em": datetime.date.today().isoformat(), "bichos": BICHOS, "faixas": f,
            "redes": [{"w1": arred(r["w1"]), "b1": arred(r["b1"]), "w2": arred(r["w2"]), "b2": float(np.round(r["b2"], 5))} for r in redes],
            "medidas": medidas, "dados": dados,
            "aviso": "Treinado em lutas simuladas; vale como mentira até o placar do mundo real dizer o contrário (docs/modulos/cardinal.md)."}


def medir(redes, f, teste):
    """Quanto erra em campos nunca vistos, em pontos de porcentagem na queda, contra as duas réguas sem aprendizado."""
    x, _ = matrizes(teste)
    m, s = prever(redes, x)
    visto = np.array([t[6] for t in teste])
    antes = np.array([t[2] for t in teste])
    depois = np.array([t[3] for t in teste])
    razao = np.array([t[4] for t in teste])
    lv = np.array([logit(v) for v in visto])
    modelo = np.array([sigmoide(a + b) for a, b in zip(lv, m)])
    # a régua de um número: o logit anda k vezes o log do passo
    k = float(np.sum(np.log(razao) * (np.array([logit(d) for d in depois]) - lv)) / np.sum(np.log(razao) ** 2))
    regua = np.array([sigmoide(a + k * math.log(r)) for a, r in zip(lv, razao)])
    gente_que_foi = np.array([t[8] for t in teste])
    dentro = 0.0
    for a, b, n, d in zip(lv, m, gente_que_foi, depois):
        p = sigmoide(a + b)
        lo, hi = f["sobra"][sum(n >= e for e in f["limites_das_pessoas"])][sum(p >= e for e in f["limites_da_queda"])]
        dentro += p + lo <= d <= p + hi
    dentro /= len(teste)
    mae = lambda previsto, alvo=depois: float(np.mean(np.abs(previsto - alvo)))
    pequeno = np.abs(np.log(razao)) <= 0.15              # os passos que o jogo dá de verdade: de 0,1 em 0,1
    return {"amostras_de_teste": len(teste), "erro_do_modelo": round(mae(modelo), 4), "erro_da_regua_de_um_numero": round(mae(regua), 4),
            "erro_de_nada_muda": round(mae(visto), 4), "k_da_regua": round(k, 3),
            "erro_do_modelo_nos_passos_do_jogo": round(float(np.mean(np.abs(modelo - depois)[pequeno])), 4),
            "erro_de_nada_muda_nos_passos_do_jogo": round(float(np.mean(np.abs(visto - depois)[pequeno])), 4),
            "faixa_cobre_na_pratica": round(float(dentro), 3), "erro_na_queda_de_hoje": round(float(np.mean(np.abs(visto - antes))), 4)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("amostras", nargs="?", type=int, default=6000)
    ap.add_argument("--semente", type=int, default=1)
    ap.add_argument("--redes", type=int, default=7)
    ap.add_argument("--sem-gravar", action="store_true")
    a = ap.parse_args()
    treino = amostras(a.semente * 1000, a.amostras)
    valida = amostras(a.semente * 1000 + 1, a.amostras // 5)
    teste = amostras(a.semente * 1000 + 2, a.amostras // 3)          # semente que ninguém usou para ajustar nada
    (x, y), (vx, vy), rng = matrizes(treino), matrizes(valida), np.random.default_rng(a.semente)
    redes = []
    for i in range(a.redes):
        sorteio = rng.integers(0, len(y), len(y))                    # cada rede vê um sorteio diferente dos mesmos dados
        redes.append(treinar_uma(x[sorteio], y[sorteio], vx, vy, rng))
        print(f"  rede {i + 1} de {a.redes} treinada", flush=True)
    f = faixas(redes, valida)
    medidas = medir(redes, f, teste)
    for k, v in medidas.items():
        print(f"  {k:42} {v}")
    dados = {"semente": a.semente, "treino": len(treino), "validacao": len(valida), "teste": len(teste), "passo_max_em_log": PASSO_MAX}
    if not a.sem_gravar:
        SAIDA.write_text(json.dumps(ficha(redes, f, medidas, dados), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"gravado em {SAIDA}")


if __name__ == "__main__":
    main()
