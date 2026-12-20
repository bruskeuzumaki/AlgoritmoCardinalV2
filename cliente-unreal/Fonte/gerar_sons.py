"""Sintetiza os sons do jogo (WAV mono, 16 bits) em Origem/Sons. Tudo original, feito por código.

Uso: python3 gerar_sons.py     (precisa de: pip install numpy)
"""
import wave
from pathlib import Path

import numpy as np

SAIDA = Path(__file__).resolve().parent.parent / "Origem" / "Sons"
TAXA = 44100
rng = np.random.default_rng(11)


def tempo(d):
    return np.arange(int(d * TAXA)) / TAXA


def seno(f, t):
    """Seno com frequência fixa ou variável no tempo."""
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / TAXA)


def ruido(t, baixo, alto):
    """Ruído só entre duas frequências."""
    s = np.fft.rfft(rng.normal(size=len(t)))
    f = np.fft.rfftfreq(len(t), 1 / TAXA)
    s *= np.exp(-((np.log(np.maximum(f, 1)) - np.log((baixo * alto) ** .5)) / np.log((alto / baixo) ** .5)) ** 4)
    r = np.fft.irfft(s, len(t))
    return r / np.abs(r).max()


def cai(t, v, ataque=.002):
    return np.minimum(1, t / ataque) * np.exp(-t * v)


def golpe():                     # pancada seca: couro e osso, com um baque grave
    t = tempo(.22)
    return ruido(t, 500, 5000) * cai(t, 48) * .6 + ruido(t, 120, 600) * cai(t, 26) * .5 + seno(125 * np.exp(-t * 9) + 45, t) * cai(t, 19) * .9


def forte():                     # habilidade: a pancada, mais o canto do aço
    t = tempo(.7)
    aco = sum(a * seno(f, t) * cai(t, v) for f, a, v in ((824, 1, 7), (1297, .7, 8.5), (2113, .45, 11), (3390, .3, 15), (5210, .16, 22)))
    return ruido(t, 900, 8000) * cai(t, 42) * .6 + seno(160 * np.exp(-t * 8) + 48, t) * cai(t, 12) * .95 + aco * .24


def ferido():                    # você apanhou: grave e abafado, com a placa da armadura
    t = tempo(.32)
    return seno(52 + 62 * np.exp(-t * 22), t) * cai(t, 11) + ruido(t, 150, 900) * cai(t, 30) * .5 + seno(510, t) * cai(t, 34) * .16


def corte():                     # a lâmina no ar, antes da pancada
    t = tempo(.24)
    v = np.sin(np.pi * np.clip(t / .22, 0, 1)) ** 2
    return (ruido(t, 900, 2600) * (1 - t / .24) + ruido(t, 2400, 7000) * (t / .24)) * v * .7


def abate():                     # três notas subindo, como sino pequeno
    t = tempo(.95); s = np.zeros_like(t)
    for i, f in enumerate((587.3, 740.0, 880.0)):
        d = np.maximum(0, t - i * .11); on = t >= i * .11
        s += on * (seno(f, t) + .35 * seno(f * 2.01, t) + .12 * seno(f * 3.9, t)) * cai(d, 5.5, .004)
    return s * .4


def aviso():                     # golpe pesado a caminho: rosnado que cresce
    t = tempo(.9); k = t / t[-1]
    return (np.tanh(3 * seno(58 + 46 * k, t)) * .55 + ruido(t, 120, 700) * (.6 + .4 * seno(27, t)) * .6 + seno(210 + 230 * k, t) * .22) * k ** .7 * np.minimum(1, (1 - k) * 12)


def interrompido():              # o golpe pesado quebrou: estalo e brilho
    t = tempo(.5)
    return ruido(t, 1500, 9000) * cai(t, 38) * .7 + (seno(1760, t) + .6 * seno(2637, t)) * cai(t, 9) * .25 + seno(240 - 160 * t / .5, t) * cai(t, 13) * .5


def bigorna():                   # martelo no ferro: parciais de sino, longas
    t = tempo(1.1)
    sino = sum(a * seno(f * (1 + .004 * np.exp(-t * 30)), t) * cai(t, v) for f, a, v in ((913, 1, 4.2), (1466, .75, 5.2), (2391, .5, 7.5), (3325, .34, 10), (4870, .2, 15)))
    return sino * .3 + ruido(t, 1200, 9000) * cai(t, 70) * .7 + seno(190 * np.exp(-t * 12) + 60, t) * cai(t, 22) * .5


def chiado():                    # ferro quente no balde
    t = tempo(1.5)
    return ruido(t, 1800, 9500) * cai(t, 2.3, .02) * (.7 + .3 * np.abs(ruido(t, 8, 40))) + ruido(t, 200, 900) * cai(t, 6, .03) * .4


def fole():                      # ar empurrado para a brasa
    t = tempo(.6); k = t / t[-1]
    return ruido(t, 180, 1500) * np.sin(np.pi * k) ** 1.4 + ruido(t, 60, 220) * np.sin(np.pi * k) * .5


def lixa():
    t = tempo(.3); k = t / t[-1]
    return ruido(t, 2200, 8000) * np.sin(np.pi * k) * (.75 + .25 * np.sign(seno(70, t)))


def batida():                    # alguém bate, do outro lado da pedra
    t = tempo(1.9)
    pedra = seno(38 + 34 * np.exp(-t * 16), t) * cai(t, 2.6, .004) + ruido(t, 60, 260) * cai(t, 9) * .7 + ruido(t, 400, 2200) * cai(t, 46) * .25
    eco = np.zeros_like(t); a = int(.31 * TAXA); eco[a:] = pedra[:-a] * .28
    return pedra + eco


def gongo():                     # bronze grande, devagar para calar
    t = tempo(3.4); f = 92
    return sum(a * seno(f * k * (1 + .004 * np.exp(-t * 3)), t) * cai(t, d, .006) for k, a, d in ((1, 1, .9), (1.48, .7, 1.3), (2.09, .6, 1.7), (2.83, .4, 2.6), (3.9, .25, 4), (5.3, .16, 6.5))) + ruido(t, 900, 5000) * cai(t, 38) * .18


def grito():                     # quem não ouve mais, gritando: duas vozes que não se acertam
    t = tempo(2.2); k = t / t[-1]; f = 150 + 260 * np.minimum(1, k * 5) - 120 * k ** 2
    voz = sum(a * np.tanh(2.2 * seno(f * n + 9 * seno(6.3 + n, t), t)) for n, a in ((1, .8), (1.06, .7), (2.02, .45), (3.1, .3)))
    return (voz * .4 + ruido(t, 500, 3800) * .7 + ruido(t, 40, 160) * .8) * np.minimum(1, t / .05) * (1 - k) ** .7


def desaba():                    # pedra que cede e cai
    t = tempo(1.7); r = np.random.default_rng(5); s = ruido(t, 40, 380) * cai(t, 2.4, .02)
    for _ in range(22):
        k = int(r.uniform(0, .95) * TAXA); n = len(t) - k; s[k:] += (ruido(t, 120, 1900) * cai(t, r.uniform(16, 44)))[:n] * r.uniform(.2, .7)
    return s


def pagina():                    # o diário
    t = tempo(.42); k = t / t[-1]
    return ruido(t, 1500, 8000) * (np.sin(np.pi * np.clip(k * 1.6, 0, 1)) ** 2 * .6 + np.exp(-((k - .78) / .06) ** 2) * .5)


def erro():
    t = tempo(.16)
    return np.tanh(4 * seno(185, t)) * .4 * np.minimum(1, (1 - t / .16) * 5) * np.minimum(1, t / .004)


def alvo():
    t = tempo(.07)
    return (seno(1480, t) + .4 * seno(2960, t)) * cai(t, 75) * .5


def dardo():                     # um estilhaço de fogo que sai da mão: sopro com um assobio dentro
    t = tempo(.42); k = t / t[-1]
    return ruido(t, 400, 5200) * np.sin(np.pi * k ** .55) ** 1.5 * .8 + seno(760 - 420 * k, t) * cai(t, 9, .01) * .16 + ruido(t, 60, 240) * cai(t, 12) * .6


def explosao():                  # a fornalha que se abre de uma vez
    t = tempo(1.7)
    return ruido(t, 45, 420) * cai(t, 3.0, .006) + ruido(t, 500, 6000) * cai(t, 8) * .55 + seno(64 * np.exp(-t * 3) + 30, t) * cai(t, 2.6, .004) * .9 + ruido(t, 2500, 9000) * cai(t, 2.4, .05) * .14


def corda():                     # o arco solta
    t = tempo(.34)
    return (seno(196 * np.exp(-t * .8), t) + .5 * seno(392, t) + .3 * seno(611, t)) * cai(t, 21) * .55 + ruido(t, 900, 6500) * cai(t, 60) * .6 + ruido(t, 1500, 5000) * np.sin(np.pi * np.minimum(1, t / .3)) ** 2 * .12


def canto():                     # uma voz que se aproxima, e a quinta por cima dela
    t = tempo(1.5); k = t / t[-1]; tremor = 1 + .006 * seno(5.4, t) * np.minimum(1, k * 3); env = np.sin(np.pi * k ** .6) ** 1.3
    voz = lambda f: sum(a * seno(f * n * tremor, t) for n, a in ((1, 1), (2, .42), (3, .20), (4, .07)))
    return (voz(392) + .62 * voz(587.3) * np.clip(k * 3 - .5, 0, 1) + .3 * voz(784) * np.clip(k * 3 - 1.2, 0, 1)) * env * .3 + ruido(t, 2500, 7000) * env * .025


def sininho():
    t = tempo(1.0)
    return sum(a * seno(f, t) * cai(t, v) for f, a, v in ((1568, 1, 5), (3140, .5, 7), (4390, .3, 10), (6270, .15, 14))) * .4


def passo(semente):              # bota na grama
    t = tempo(.17)
    return ruido(t, 300 + 60 * semente, 3200) * cai(t, 30, .012) * .5 + seno(78 + 8 * semente, t) * cai(t, 34) * .5


# --- o corpo de verdade: pesa mais que o boneco, e o ferro vem junto ---
def em(s, parte, quando, forca=1.0):
    k = int(quando * TAXA); n = min(len(parte), len(s) - k); s[k:k + n] += parte[:n] * forca


def pisada(semente):             # o calcanhar, a sola logo depois, e a relva que cede
    t = tempo(.28); s = np.zeros_like(t)
    em(s, seno(88 * np.exp(-t * 14) + 46 + 4 * semente, t) * cai(t, 30, .003) + ruido(t, 160, 1300 + 120 * semente) * cai(t, 46, .003) * .55, 0)
    em(s, seno(64, t) * cai(t, 38, .004) * .5 + ruido(t, 220, 1900) * cai(t, 36, .006) * .5, .045 + .006 * (semente % 3))
    return s + ruido(t, 1800, 6500) * np.sin(np.pi * np.clip(t / .16, 0, 1)) ** 2 * .10


def malha(semente):              # couro que range e malha que assenta. Nada de notas agudas soltas: soavam como vidro quebrando
    t = tempo(.24); s = ruido(t, 260, 1500) * np.sin(np.pi * np.clip(t / .2, 0, 1)) ** 2 * .8; r = np.random.default_rng(60 + semente)
    for i in range(2):
        em(s, seno(r.uniform(330, 520), t) * cai(t, 60, .004) * .5 + ruido(t, 300, 1400) * cai(t, 55, .004) * .5, .02 + i * .06 + r.uniform(0, .012), r.uniform(.4, .7))
    return s


def pouso():                     # os dois pés de volta ao chão
    t = tempo(.4); s = np.zeros_like(t)
    for quando, forca in ((0, 1), (.038, .7)):
        em(s, seno(96 * np.exp(-t * 11) + 40, t) * cai(t, 18, .003) + ruido(t, 120, 1500) * cai(t, 26, .003) * .6, quando, forca)
    em(s, malha(7), .02, .3)
    return s


def zunido(dura=.26, pico=.09, grave=1.0):       # a lâmina no ar: mais aguda quando passa mais rápido
    t = tempo(dura); s = np.zeros_like(t)
    for quando, largo, baixo, alto, forca in ((.5, .30, 350, 1100, .5), (1, .26, 900, 3200, 1), (1.05, .18, 2600, 7000, .4), (1.6, .34, 500, 1600, .45)):
        s += ruido(t, baixo * grave, alto * grave) * np.exp(-((t - pico * quando) / (pico * largo)) ** 2) * forca
    return s * np.minimum(1, t / .004) * np.minimum(1, (dura - t) / .02)


def zunido_grave():
    return zunido(.40, .14, .55)


def firmar():                    # a lâmina se atravessa e o corpo se fecha atrás dela: couro, ferro, e para
    t = tempo(.36)
    return sum(a * seno(f, t) * cai(t, v) for f, a, v in ((612, 1, 24), (1043, .7, 28), (1731, .5, 34), (2960, .25, 46))) * .4 + ruido(t, 300, 2600) * cai(t, 40, .003) * .6 + seno(120, t) * cai(t, 30) * .4


def toque():                     # batida curta no fio, ajoelhado
    t = tempo(.42)
    return sum(a * seno(f, t) * cai(t, v) for f, a, v in ((1480, 1, 13), (2391, .6, 17), (3870, .35, 24))) * .4 + ruido(t, 1500, 9000) * cai(t, 95) * .6


# --- o ofício do veio e da bancada: cada um com o som do que a mão faz ---
def picareta():                  # a ponta no veio: estalo seco, o corpo da pedra embaixo e o cabo que treme
    t = tempo(.5)
    estalo = ruido(t, 2000, 9000) * cai(t, 140, .001)
    corpo = sum(a * seno(f, t) * cai(t, v) for f, a, v in ((180, 1, 20), (310, .6, 26), (470, .4, 34))) * .5
    ferro = sum(a * seno(f, t) * cai(t, v) for f, a, v in ((2310, .5, 22), (3520, .3, 30))) * .3
    return estalo * .9 + corpo + ferro + seno(70, t) * cai(t, 18) * .5


def pedaco():                    # o ferro que se solta: três pedras pequenas rolando e um tilintar no fim
    t = tempo(.7); s = np.zeros_like(t); r = np.random.default_rng(90)
    for quando, forca in ((0, 1), (.11, .7), (.2, .5)):
        em(s, ruido(t, 500, 3500) * cai(t, 70, .002) * .7 + seno(r.uniform(260, 420), t) * cai(t, 45, .002) * .5, quando + r.uniform(0, .02), forca)
    em(s, sum(a * seno(f, t) * cai(t, v) for f, a, v in ((1760, 1, 14), (2640, .5, 18))) * .35, .26, .8)
    return s


def pilao():                     # o pilão no gral: o grão que range, e a batida surda de fim de volta
    t = tempo(.55)
    giro = ruido(t, 400, 3200) * np.sin(np.pi * np.clip(t / .5, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * t))
    return giro * .8 + seno(110, t) * cai(t, 22, .01) * .35


def frasco():                    # vidro fino que se fecha: dois tons agudos, o rolhar surdo e só
    t = tempo(.55); s = np.zeros_like(t)
    em(s, sum(a * seno(f, t) * cai(t, v) for f, a, v in ((2093, 1, 9), (3136, .6, 12), (4186, .3, 16))) * .5, 0)
    em(s, seno(150, t) * cai(t, 40, .003) * .5 + ruido(t, 200, 1500) * cai(t, 50, .003) * .4, .0)
    return s


def borbulha():                  # o líquido que ferve baixo: estouros pequenos em alturas variadas
    t = tempo(.8); s = np.zeros_like(t); r = np.random.default_rng(91)
    for i in range(9):
        f = r.uniform(380, 900)
        em(s, seno(f * (1 + .6 * np.exp(-t * 30)), t) * cai(t, 70, .002) * .5, i * .08 + r.uniform(0, .05), r.uniform(.4, .9))
    return s + ruido(t, 300, 1800) * .12 * np.sin(np.pi * np.clip(t / .8, 0, 1))


if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    sons = {f.__name__: f() for f in (golpe, forte, ferido, corte, abate, aviso, interrompido, bigorna, chiado, fole, lixa, batida, gongo, grito, desaba, pagina, erro, alvo, dardo, explosao, corda, canto, sininho)}
    sons.update({f"passo_{i + 1}": passo(i) for i in range(3)})
    sons.update({f"pisada_{i + 1}": pisada(i) for i in range(4)})          # no fim: som novo no meio mudaria o sorteio do ruído dos que vêm depois
    sons.update({f"malha_{i + 1}": malha(i) for i in range(3)})
    sons.update({f.__name__: f() for f in (pouso, zunido, zunido_grave, firmar, toque, picareta, pedaco, pilao, frasco, borbulha)})
    for nome, s in sons.items():
        s = s - s.mean()
        s = s / np.abs(s).max() * .89
        s[-220:] *= np.linspace(1, 0, 220)               # termina sem estalo
        with wave.open(str(SAIDA / f"{nome}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(TAXA)
            w.writeframes((s * 32767).astype("<i2").tobytes())
        print(f"{nome:13s} {len(s) / TAXA:.2f} s   volume médio {20 * np.log10(np.sqrt((s ** 2).mean())):.1f} dB   começo {abs(s[0]):.3f}  fim {abs(s[-1]):.3f}")
