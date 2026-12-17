"""As terras do primeiro Andar: um quilômetro de vales, rio, bosques e estradas em volta do vale da vila.

Uso:  python3 gerar_terras.py                 (precisa de: pip install bpy numpy pillow)
      --sem-textura   não refaz a pintura do chão       --sem-mapa   não refaz a imagem do mapa
      --previa x.png VISTA   renderiza uma vista (estrada, pouso, casebre, ponte, lago, pedreira, torre) no Blender; não é o Unreal

O desenho (estradas, rio, fornalhas, lugares) vem de cardinal/andar.py. Daqui saem: o chão (terras), as peças que se repetem (árvores,
capim, rochas, casas), onde cada uma fica (Origem/terras.json), as alturas (Origem/terras.r16) e onde se pode pisar, para o servidor.
Coordenadas da cena: metros, Z para cima, Y = norte; a vila do servidor fica em y = -40.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ)); sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_cena as gc
from gerar_cena import Malha, altura, bloco, bola, cor, folhas_em, material, pedra, rot, ruido, tubo
from cardinal import andar, mapa

rng = np.random.default_rng(1012)
RECUO = 40.0
LADO = andar.LADO
X0, Y0 = andar.CANTO[0], andar.CANTO[1] - RECUO          # canto sudoeste na cena
N = 400
PASSO = LADO / N
AGUA = -1.15
cena_ = lambda p: np.array([p[0], p[1] - RECUO])
S = lambda t: (lambda u: u * u * (3 - 2 * u))(np.clip(t, 0, 1))


def dist_linha(x, y, pontos):
    d = np.full(np.shape(x), 1e9)
    P = [cena_(p) for p in pontos]
    for a, b in zip(P, P[1:]):
        ab = b - a; k = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - k * ab[0], y - a[1] - k * ab[1]))
    return d


def macia(pontos, voltas=2):
    """Arredonda os cantos de uma linha (Chaikin)."""
    p = [tuple(q) for q in pontos]
    for _ in range(voltas):
        p = [p[0]] + [tuple(np.array(a) * (1 - k) + np.array(b) * k) for a, b in zip(p, p[1:]) for k in (.25, .75)] + [p[-1]]
    return tuple(p)


CAMINHOS = [macia(c) for c in andar.CAMINHOS]
RIO = macia(andar.RIO)
PLANOS = [(andar.PONTE, 24, 1.0), ((20.0, -742.0), 62, 1.4), *[(f.pos, 13, None) for f in andar.FORNALHAS[1:]]]      # onde o chão é aplainado; None = na altura que já tem
VIGIA, CAVA = cena_((-284.0, -244.0)), cena_((340.0, -572.0))


def dist_estrada(x, y):
    return np.minimum.reduce([dist_linha(x, y, c) for c in CAMINHOS])


def _vale(x, y):
    h = 1.6 + 11 * (ruido(x, y, 170) - .5) + 5 * (ruido(x, y, 71) - .5)
    h = h + 19 * np.exp(-((x - VIGIA[0]) ** 2 + (y - VIGIA[1]) ** 2) / (2 * 42 ** 2))                       # o morro da torre
    de = dist_estrada(x, y)
    h = h + (1.7 * (ruido(x, y, 24) - .5) + .5 * (ruido(x, y, 8) - .5)) * (.15 + .85 * S((de - 3) / 10))
    dr = dist_linha(x, y, RIO)
    h = h * S((dr - 10) / 46) + (.75 + .5 * (ruido(x, y, 30) - .5)) * (1 - S((dr - 10) / 46))
    (lx, lz), r = andar.OLHO_DAGUA; c = cena_((lx, lz)); dl = np.hypot(x - c[0], y - c[1]) - r * (.86 + .28 * ruido(x, y, 26))
    h = h * S((dl - 4) / 40) + .7 * (1 - S((dl - 4) / 40))
    return h, de, dr, dl


_PLANO = {}


def altura_das_terras(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    h, de, dr, dl = _vale(x, y)
    for k, (p, r, z) in enumerate(PLANOS):
        c = cena_(p)
        if z is None:
            if k not in _PLANO: _PLANO[k] = float(_vale(np.array([c[0]]), np.array([c[1]]))[0][0])
            z = _PLANO[k]
        w = S((r * 1.7 - np.hypot(x - c[0], y - c[1])) / (r * .7)); h = h * (1 - w) + z * w
    cava = np.hypot(x - CAVA[0], (y - CAVA[1]) * 1.15) + 7 * (ruido(x, y, 17) - .5)
    fundo = 8.5 * S((44 - cava) / 13) ; degrau = np.round(fundo / 2.1) * 2.1; h = h - (.45 * fundo + .55 * degrau)      # a pedreira, em patamares
    h = np.where(dr < 13, np.minimum(h, -1.95 + (h + 1.95) * S((dr - 5.0) / 7.5)), h)
    h = np.where(dl < 7, np.minimum(h, -2.3 + (h + 2.3) * S((dl + 6) / 12)), h)
    h = h - .16 * S((2.9 - de) / 1.6)
    # o vale da vila continua como é; daqui para o sul as duas paisagens se misturam
    k = S((-82 - y) / 46); h = altura(x, y) * (1 - k) + h * k
    # paredes: em volta de tudo, e o maciço dos dois lados do vale da vila
    R_ = 46.0; borda = -R_ * np.log(np.exp(-(x - X0) / R_) + np.exp(-(X0 + LADO - x) / R_) + np.exp(-(y - Y0) / R_))      # cantos redondos: montanha não tem quina
    serra = 44 * S((46 + 92 * ruido(x, y, 138) * S((np.abs(x) + np.abs(y + 432) - 300) / 200) + 26 * (ruido(x, y, 52) - .5) - borda) / 17)
    macico = np.minimum(np.abs(x) - 89 - 26 * ruido(x, y, 47), (y + 104 + 74 * (ruido(x, y, 96) - .5) + 14 * (ruido(x, y, 31) - .5)))
    serra = np.maximum(serra, 40 * S(macico / 15))
    return h + serra * (.72 + .5 * ruido(x, y, 33)) + np.where(serra > 1, 5 * (ruido(x, y, 13) - .5) * S(serra / 20), 0), de, dr, dl


# ---------------------------------------------------------------- o chão
class Chao:
    def __init__(self):
        g = X0 + np.arange(N + 1) * PASSO; self.gx, self.gy = np.meshgrid(g, Y0 + np.arange(N + 1) * PASSO)
        self.h, self.de, self.dr, self.dl = altura_das_terras(self.gx, self.gy)

    def em(self, x, y, campo="h"):
        """A altura da malha que se vê (os mesmos triângulos), não a da fórmula."""
        a = getattr(self, campo); u, v = (np.asarray(x, float) - X0) / PASSO, (np.asarray(y, float) - Y0) / PASSO
        j, i = np.clip(u.astype(int), 0, N - 1), np.clip(v.astype(int), 0, N - 1); u, v = u - j, v - i
        p, q, r, s = a[i, j], a[i, j + 1], a[i + 1, j + 1], a[i + 1, j]
        return np.where(u >= v, p + (q - p) * u + (r - q) * v, p + (r - s) * u + (s - p) * v)

    def malha(self, mat):
        x, y, h = self.gx, self.gy, self.h.copy()
        dentro = np.minimum.reduce([x + 80, 80 - x, y + 80, 200 - y])      # some por baixo do terreno do vale
        h = np.where(dentro > 3, h - 5, np.where(dentro > 0, h - .10, h))
        i = (np.arange(N)[:, None] * (N + 1) + np.arange(N)[None]).ravel()
        f = np.concatenate([np.stack([i, i + 1, i + N + 2], 1), np.stack([i, i + N + 2, i + N + 1], 1)])
        miolo = (dentro > 12).ravel(); f = f[~miolo[f].all(1)]
        v = np.stack([x, y, h], -1).reshape(-1, 3); m = Malha(); m.add(v, f, (v[f][..., :2] - [X0, Y0]) / LADO)
        return m.objeto("terras", mat)


def pintar(chao):
    """Uma pintura só para o Andar inteiro, na mesma paleta do vale: 4 pontos por metro, e o grão repetido do material devolve a nitidez."""
    T = 4096; n = 512; fim = np.zeros((T, T, 3), "uint8")
    g, m_, p = gc.pincel(n, 8, 1), gc.pincel(n, 24, 2), gc.pincel(n, 64, 3); mist = .34 * g + .34 * m_ + .32 * p
    cinza = cena_((-130.0, -730.0)); barro = cena_((166.0, -214.0))
    for a in range(0, T, 512):
        yy, xx = np.mgrid[a:a + 512, 0:T].astype(np.float32); X, Y = X0 + (xx + .5) / T * LADO, Y0 + LADO - (yy + .5) / T * LADO
        ta, tb = np.tile(mist, (1, 8)), np.tile(m_, (1, 8))
        gr = cor(.34 * ruido(X, Y, 11) + .26 * ruido(X, Y, 90) + .34 * ta + .1 * ruido(X, Y, 1.2), "35592a", "4c7a2e", "6f983a", "a3b24c")
        te = cor(.55 * ta + .25 * ruido(X, Y, 1.6) + .25 * ruido(X, Y, .6), "5f4530", "85633f", "ab8656", "cfae7a")
        ro = cor(ta * .8 + .4 * ruido(X, Y, 7) - .1, "4b4f5c", "6f7480", "9a9a98", "b8b09c")
        c = gr
        k = S((46 - np.hypot(X - cinza[0], Y - cinza[1]) + 16 * (ruido(X, Y, 14) - .5)) / 22)[..., None]; c = c * (1 - .72 * k) + cor(ta, "3c3a3a", "5c5856", "8b857c") * .72 * k
        k = S((44 - np.hypot(X - barro[0], Y - barro[1]) + 20 * (ruido(X, Y, 12) - .5)) / 20)[..., None]; c = c * (1 - .66 * k) + cor(ta, "6b3422", "934c2c", "b9683c", "d28f5c") * .66 * k
        k = S((47 - np.hypot(X - CAVA[0], (Y - CAVA[1]) * 1.15) + 12 * (ruido(X, Y, 10) - .5)) / 12)[..., None]; c = c * (1 - .85 * k) + cor(ta * .8 + .3 * ruido(X, Y, 5), "57534f", "807b72", "a9a294", "cbc3ae") * .85 * k
        # perto do vale da vila a trilha é a de lá; mais ao sul, a das estradas
        d = chao.em(X, Y, "de"); d = np.where(Y > -84, np.minimum(d, gc.dist_caminho(X, Y)), d) + 1.3 * (ruido(X, Y, 2.3) - .5) + .9 * (tb - .5)
        praca = cena_((20.0, -738.0)); d = np.minimum(d, (np.hypot(X - praca[0], Y - praca[1]) - 13 + 5 * (ruido(X, Y, 5) - .5)))
        for f in andar.FORNALHAS[1:]: q = cena_(f.pos); d = np.minimum(d, np.hypot(X - q[0], Y - q[1]) - 2.4 + 2 * (ruido(X, Y, 2) - .5))
        margem = np.minimum(chao.em(X, Y, "dr") - 9.5, chao.em(X, Y, "dl") - 1.5) + 4 * (ruido(X, Y, 6) - .5)
        k = np.maximum(np.clip((2.3 - d) / .8, 0, 1), .85 * np.clip((1.5 - margem) / 2.5, 0, 1))[..., None]; c = c * (1 - k) + te * k
        e = 1.3; incl = np.hypot(chao.em(np.clip(X + e, X0, X0 + LADO - .01), Y) - chao.em(np.clip(X - e, X0, None), Y), chao.em(X, np.clip(Y + e, None, Y0 + LADO - .01)) - chao.em(X, np.clip(Y - e, Y0, None))) / (2 * e)
        r = np.clip((incl - .66) * 2.6, 0, 1)[..., None]; c = c * (1 - r) + ro * r
        fim[a:a + 512] = np.clip(c, 0, 255)
    Image.fromarray(fim).save(gc.SAIDA / "Texturas" / "terras.jpg", quality=90)


def agua(chao, mat):
    """Só onde há água: placas na altura dela, com a margem escondida pelo chão."""
    c = np.minimum.reduce([chao.h[:-1, :-1], chao.h[1:, :-1], chao.h[:-1, 1:], chao.h[1:, 1:]]) < AGUA + .05
    perto = (np.minimum(chao.dr[:-1, :-1], chao.dl[:-1, :-1]) < 18) & c
    i, j = np.nonzero(perto); x, y = X0 + j * PASSO, Y0 + i * PASSO; k = len(i); m = Malha()
    v = np.stack([np.stack([x + a * PASSO, y + b * PASSO, np.full(k, AGUA)], -1) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))], 1).reshape(-1, 3)
    f = np.arange(4 * k).reshape(-1, 4); m.add(v, f, v[f][..., :2] / 8)
    return m.objeto("agua", mat)


# ---------------------------------------------------------------- peças que se repetem (origem no pé)
def tronco_e_copa(k, altura_, curva, bolas_, folhas, tam):
    tr, fo, nor = Malha(), Malha(), []; t = np.linspace(0, 1, 8); a = k * 2.1
    eixo = np.stack([curva * np.sin(t * 2.4) * np.cos(a), curva * np.sin(t * 2.4) * np.sin(a), -.35 + altura_ * t], 1)
    tubo(tr, eixo, .36 * (1 - t) ** 1.3 + .1 + .32 * np.exp(-t * 14), 8)
    for q in range(4): b = q * 1.571 + a; s = np.linspace(0, 1, 4); tubo(tr, np.stack([1.2 * s * np.cos(b), 1.2 * s * np.sin(b), .3 * (1 - s) ** 2 - .12], 1), .17 * (1 - .8 * s), 5)
    topo = eixo[-1]; lista = [(topo + np.array([0, 0, .9]), 1.9)]
    for q in range(bolas_):
        b = q * 6.283 / bolas_ + rng.uniform(-.3, .3); r = rng.uniform(1.6, 2.5); c = topo + np.array([r * np.cos(b), r * np.sin(b), rng.uniform(-1.1, .5)]); s = np.linspace(0, 1, 4)[:, None]
        tubo(tr, eixo[5] * (1 - s) + c * s + np.array([0, 0, .3]) * np.sin(s * 3.14), .13 * (1 - .7 * s[:, 0]), 5); lista.append((c, rng.uniform(1.25, 1.75)))
    for c, r in lista: v, f, uv, n = folhas_em(c, r, int(folhas * r), tam); fo.add(v, f, uv); nor.append(n)
    n = np.concatenate(nor); return tr, fo, n / np.linalg.norm(n, axis=1, keepdims=True)


def pinheiro():
    tr, fo, nor = Malha(), Malha(), []; t = np.linspace(0, 1, 7); tubo(tr, np.stack([.1 * np.sin(t * 3), 0 * t, -.35 + 9.2 * t], 1), .30 * (1 - t) + .05 + .2 * np.exp(-t * 16), 8)
    for q in range(8):
        z, r = 1.9 + q * .98, 2.25 * (1 - q / 8.6); n = int(46 * r) + 14; a = rng.uniform(0, 6.283, n); k = np.sqrt(rng.random(n)); e = np.stack([np.cos(a), np.sin(a)], 1)
        p = np.stack([e[:, 0] * r * k, e[:, 1] * r * k, z + .75 * (1 - k) - .25 * k + rng.normal(0, .06, n)], 1); d = np.stack([e[:, 0], e[:, 1], np.full(n, -.42)], 1); d /= np.linalg.norm(d, axis=1, keepdims=True)
        l = np.stack([-e[:, 1], e[:, 0], np.zeros(n)], 1); s = rng.uniform(.55, .95, (n, 1)); v = np.stack([p - d * s * .5, p + l * s * .24, p + d * s * .62, p - l * s * .24], 1).reshape(-1, 3); f = np.arange(4 * n).reshape(-1, 4)
        u = np.clip(.16 + .34 * k + rng.normal(0, .07, n), .03, .75); fo.add(v, f, np.stack([np.stack([u, np.full(n, w)], -1) for w in (.25, .6, .95, .6)], 1)); m = np.stack([e[:, 0] * .8, e[:, 1] * .8, np.full(n, .6)], 1); nor.append(np.repeat(m, 4, 0))
    n = np.concatenate(nor); return tr, fo, n / np.linalg.norm(n, axis=1, keepdims=True)


def moita(mat):
    """Um tufo de capim de 1,1 m de lado: o jogo espalha milhares em volta de quem anda."""
    m, nor = Malha(), []; n = 17
    x, y, a = rng.uniform(-.55, .55, n), rng.uniform(-.55, .55, n), rng.uniform(0, 6.28, n); h, w, t = rng.uniform(.24, .56, n), rng.uniform(.026, .046, n), rng.uniform(.06, .3, n); dx, dy = np.cos(a), np.sin(a)
    v = np.stack([np.stack([x - dy * w, y + dx * w, 0 * x - .05], -1), np.stack([x + dy * w, y - dx * w, 0 * x - .05], -1), np.stack([x + dx * t * .35 + dy * w * .7, y + dy * t * .35 - dx * w * .7, h * .6], -1),
                  np.stack([x + dx * t * .35 - dy * w * .7, y + dy * t * .35 + dx * w * .7, h * .6], -1), np.stack([x + dx * t, y + dy * t, h], -1)], 1).reshape(-1, 3)
    b = np.arange(n)[:, None] * 5; u = np.clip(rng.normal(.5, .2, n), .03, .97); q = lambda *vs: np.stack([np.stack([u, np.full(n, k)], -1) for k in vs], 1)
    m.add(v, b + np.array([[0, 1, 2, 3]]), q(.03, .03, .6, .6)); m.f.append(b + np.array([[3, 2, 4]])); m.uv.append(q(.6, .6, .97)); m.m.append(np.zeros(n))
    return m.objeto("moita", mat, normais=np.tile([0, 0, 1.], (len(v), 1)))


def casa_de_gente(nome, mats, L, P_, H, andares, sul=True):
    """Casa na medida das pessoas: porta de 2,1 m, pé-direito de 2,5 m. Porta no lado -Y. 0 pedra, 1 reboco, 2 madeira, 3 telhado, 4 janela acesa."""
    m = Malha(); base = .45; alto = H * andares; topo = base + alto; inc = math.radians(47); sob = (P_ / 2) * math.tan(inc)
    for s in (-1, 1):
        n = max(3, round(L / 1.1)); [bloco(m, (-L / 2 + (i + .5) * L / n, s * P_ / 2, base / 2 - .25), (L / n * .97, .46, base + .55), rot(rng.normal(0, .01)), 0) for i in range(n)]
        n = max(3, round(P_ / 1.1)); [bloco(m, (s * L / 2, -P_ / 2 + (i + .5) * P_ / n, base / 2 - .25), (.46, P_ / n * .97, base + .55), rot(rng.normal(0, .01)), 0) for i in range(n)]
    bloco(m, (0, 0, base + alto / 2), (L, P_, alto), None, 1, chanfro=.02, torto=0)
    col = [-L / 2 + i * L / max(2, round(L / 1.9)) for i in range(max(2, round(L / 1.9)) + 1)]
    for s in (-1, 1):
        for x in col: bloco(m, (x, s * (P_ / 2 + .02), base + alto / 2), (.19, .14, alto), None, 2, chanfro=.02, torto=.008)
        for y in np.linspace(-P_ / 2, P_ / 2, max(2, round(P_ / 1.9)) + 1): bloco(m, (s * (L / 2 + .02), y, base + alto / 2), (.14, .19, alto), None, 2, chanfro=.02, torto=.008)
        for k in range(andares + 1):
            z = base + .09 + k * (alto - .18) / andares; bloco(m, (0, s * (P_ / 2 + .03), z), (L + .2, .16, .20), None, 2, chanfro=.02); bloco(m, (s * (L / 2 + .03), 0, z), (.16, P_ + .2, .20), None, 2, chanfro=.02)
        # empenas nos lados curtos (±X) e as águas do telhado
        a = np.array([(s * L / 2, -P_ / 2, topo), (s * L / 2, P_ / 2, topo), (s * L / 2, 0, topo + sob)]); m.add(a, [[0, 1, 2]] if s > 0 else [[1, 0, 2]], [[[0, 0], [2.4, 0], [1.2, 1.4]]], 1)
        bloco(m, (s * (L / 2 + .03), 0, topo + sob / 2), (.12, .18, sob), None, 2, chanfro=.02); bloco(m, (s * (L / 2 + .03), 0, topo + sob * .42), (.12, P_ * .56, .16), None, 2, chanfro=.02)
        ny, nx = 7, 9; ys = np.linspace(0, P_ / 2 + .62, ny); zs = topo + sob + .16 - ys * math.tan(inc) + .34 * (ys / ys[-1]) ** 2; xs = np.linspace(-L / 2 - .55, L / 2 + .55, nx)
        for e in (0, -.16):
            v = np.array([(x, s * y, z + e + .035 * math.sin(x * 1.9 + s)) for y, z in zip(ys, zs) for x in xs]); f, uv = [], []
            for i in range(ny - 1):
                for j in range(nx - 1):
                    q = [i * nx + j, i * nx + j + 1, (i + 1) * nx + j + 1, (i + 1) * nx + j]; k = (xs[1] - xs[0]) / 3.2; w = [[j * k, 1 - i * .3], [(j + 1) * k, 1 - i * .3], [(j + 1) * k, 1 - (i + 1) * .3], [j * k, 1 - (i + 1) * .3]]
                    if (s > 0) != (e < 0): q, w = q[::-1], w[::-1]
                    f.append(q); uv.append(w)
            m.add(v, f, uv, 3)
        for t in (-1, 1):
            d = math.hypot(P_ / 2 + .6, sob + .3); bloco(m, (t * (L / 2 + .56), s * (P_ / 4 + .3), topo + sob / 2 - .12), (.12, d, .22), rot(0, 0, -s * inc * .965), 2, chanfro=.02)
    bloco(m, (0, 0, topo + sob + .17), (L + 1.25, .22, .18), None, 2, chanfro=.03)
    for i in range(round((sob + 1.5) / .5)): bloco(m, (L * .27, P_ * .20, topo + .3 + i * .5), (.74 - .012 * i, .74 - .012 * i, .49), rot(rng.normal(0, .03)), 0)
    px = -L * .20; bloco(m, (px, -P_ / 2 - .05, base + 1.05), (1.02, .12, 2.10), None, 2, chanfro=.02, torto=0); bloco(m, (px, -P_ / 2 - .07, base + 2.2), (1.34, .16, .16), None, 2)
    for s in (-1, 1): bloco(m, (px + s * .60, -P_ / 2 - .07, base + 1.08), (.14, .16, 2.2), None, 2)
    bloco(m, (px, -P_ / 2 - .50, .14), (1.5, .8, .62), None, 0); bloco(m, (px, -P_ / 2 - .95, -.05), (1.7, .6, .56), None, 0)
    def janela(x, y, z, lado):
        t = (.82, .07, .96) if lado == "y" else (.07, .82, .96); bloco(m, (x, y, z), t, None, 4, chanfro=.005, torto=0); e = 0 if lado == "y" else 1
        for s in (-1, 1):
            q = np.array([x, y, z], float); q[e] += s * .47; tt = [.15, .15, 1.16]; tt[1 - e] = .13; bloco(m, q, tt, None, 2, chanfro=.015); q = np.array([x, y, z + s * .54]); tt = [.13, .13, .13]; tt[e] = 1.12; bloco(m, q, tt, None, 2, chanfro=.015)
        tt = [.06, .06, .96]; tt[1 - e] = .11; bloco(m, (x, y, z), tt, None, 2, chanfro=.01)
    for k in range(andares):
        z = base + 1.42 + k * H
        janela(L * .24, -P_ / 2 - .03, z, "y"); janela(L / 2 + .03, 0, z, "x"); janela(-L / 2 - .03, P_ * .12, z, "x")
        if k: janela(-L * .24, -P_ / 2 - .03, z, "y")
    return m.objeto(nome, mats, suave=False)


def torre(mats):
    """A Torre do Vigia Cego: cilindro de pedra com o alto desfeito. 0 pedra, 1 madeira."""
    m = Malha()
    for k in range(17):
        n = 15; r = 3.1 - .035 * k
        for i in range(n):
            a = (i + .5 * (k % 2)) * 6.283 / n
            if k > 11 and math.cos(a - .7) > 1.25 - (k - 11) * .24: continue
            if k < 5 and abs(math.atan2(math.sin(a + 1.571), math.cos(a + 1.571))) < .26: continue      # a entrada, ao sul
            if k in (8, 9) and abs(math.sin(a * 1.5)) < .12: continue
            bloco(m, (r * math.cos(a), r * math.sin(a), k * .74 + .2), (.74, 6.283 * r / n * .97, .73), rot(a + rng.normal(0, .015)), 0)
    bloco(m, (0, -3.1, 4.0), (2.0, .9, .6), None, 0)
    for a in (2.2, 2.9, 4.4, 5.6, .4): r = rng.uniform(4.6, 7.5); bloco(m, (r * math.cos(a), r * math.sin(a), .12), (1.1, .75, .7), rot(rng.uniform(0, 3), rng.uniform(-.4, .4)), 0)
    return m.objeto("torre", mats, suave=False)


def ponte(mats):
    """Vão de 27 m ao longo de Y, 3,4 m entre as muretas; o tabuleiro sobe 60 cm no meio. 0 pedra."""
    m = Malha(); n = 27; tab = lambda y: .70 * math.cos(y / 13.5 * 1.5708) ** 2
    for i in range(n):
        y = -13.5 + i + .5; z = tab(y); inc = math.atan2(tab(y + .5) - tab(y - .5), 1)
        for x in (-1.2, 0, 1.2): bloco(m, (x, y, z - .20), (1.19, 1.0, .42), rot(0, 0, inc), 0, torto=.008)
        for s in (-1, 1): bloco(m, (s * 1.98, y, z + .22), (.42, .99, 1.25), rot(0, 0, inc), 0)
    for s in (-1, 1):
        for y in (-13.6, 13.6): bloco(m, (s * 2.0, y, .55), (.8, .8, 2.1), None, 0); bloco(m, (s * 2.0, y, 1.72), (1.0, 1.0, .26), None, 0)
    for y in (-4.6, 4.6): bloco(m, (0, y, -1.5), (4.3, 1.5, 2.9), None, 0); bloco(m, (-2.5, y, -1.6), (1.1, 1.1, 2.4), rot(.785), 0); bloco(m, (2.5, y, -1.6), (1.1, 1.1, 2.4), rot(.785), 0)
    return m.objeto("ponte", mats, suave=False)


def fornalha(mats):
    """A fornalha das estradas: dois metros e meio de pedra, boca ao sul. 0 pedra, 1 ferro, 2 madeira. O fogo é o jogo que acende."""
    m = Malha(); tubo(m, [(0, 0, -.3), (0, 0, .16), (0, 0, .24)], [1.75, 1.7, 1.55], 14, 0, 2)
    for k in range(6):
        r = 1.18 - (.02 * k * k); n = 11
        for i in range(n):
            a = (i + .5 * (k % 2)) * 6.283 / n
            if k in (1, 2) and abs(math.atan2(math.sin(a + 1.571), math.cos(a + 1.571))) < .42: continue
            bloco(m, (r * math.cos(a), r * math.sin(a), .42 + k * .36), (.50, 6.283 * r / n * .98, .355), rot(a), 0)
    for k in range(4): bloco(m, (0, 0, 2.45 + k * .34), (.80 - .07 * k, .80 - .07 * k, .34), rot(.2 * k), 0)
    bloco(m, (0, -1.12, 1.42), (1.35, .5, .30), None, 0); tubo(m, [(0, 0, .34), (0, 0, .40)], [.95, .95], 12, 1)
    tubo(m, [(-.62, -1.33, 1.05), (0, -1.42, 1.12), (.62, -1.33, 1.05)], [.03, .035, .03], 6, 1)
    for i in range(7): bloco(m, (1.75 + .02 * i, .3 + (i % 3) * .24, .12 + (i // 3) * .2), (.2, 1.0, .2), rot(1.571 + rng.normal(0, .06)), 2, chanfro=.05)
    return m.objeto("fornalha_da_estrada", mats, suave=False)


def brasas_da_fornalha(mat):
    m = Malha()
    for _ in range(26): a, r = rng.uniform(0, 6.283), .8 * math.sqrt(rng.random()); bola(m, (r * math.cos(a), r * math.sin(a), .46 + rng.uniform(0, .12)), np.full(3, rng.uniform(.10, .19)), 0, sub=1)
    for i in range(5): bloco(m, (rng.uniform(-.3, .3), rng.uniform(-.3, .3), .62), (.13, .8, .13), rot(i * 1.3, 0, .3), 0, chanfro=.04)
    return m.objeto("brasas_da_fornalha", mat)


def guindaste(mats):
    """O guindaste parado da pedreira, com o bloco ainda na corda. 0 madeira, 1 ferro, 2 pedra."""
    m = Malha()
    for s in (-1, 1): bloco(m, (s * 1.3, 0, 2.7), (.28, .28, 6.1), rot(0, -s * .22), 0); bloco(m, (s * 1.5, 1.6, 1.4), (.2, .2, 4.2), rot(0, -s * .1, .75), 0)
    bloco(m, (0, 0, 5.4), (1.1, .34, .34), None, 0); bloco(m, (0, -2.0, 6.0), (.30, 6.4, .34), rot(0, 0, -.28), 0); tubo(m, [(-.8, .4, 1.3), (.8, .4, 1.3)], [.26, .26], 12, 0)
    tubo(m, [(0, -4.9, 6.75), (0, -4.95, 4.2), (.02, -5.0, 1.9)], [.03, .03, .03], 5, 1); tubo(m, [(0, -4.9, 6.75), (0, -1, 4.6), (0, .4, 1.5)], [.03, .03, .03], 5, 1); bloco(m, (0, -5.0, 1.2), (1.5, 1.1, 1.2), rot(.3, .05), 2)
    return m.objeto("guindaste", mats, suave=False)


def miudezas(mats):
    """Poço, placa de estrada, cerca e carroça. 0 madeira, 1 pedra, 2 ferro, 3 telhado."""
    saida = []
    def peca(nome, f): m = Malha(); f(m); saida.append(m.objeto(nome, mats, suave=False))
    def poco(m):
        for k in range(3):
            for i in range(11): a = (i + .5 * (k % 2)) * 6.283 / 11; bloco(m, (.95 * math.cos(a), .95 * math.sin(a), .12 + k * .33), (.32, .55, .325), rot(a), 1)
        for s in (-1, 1): bloco(m, (s * 1.0, 0, 1.35), (.15, .15, 2.4), None, 0)
        tubo(m, [(-1.0, 0, 1.9), (1.0, 0, 1.9)], [.09, .09], 8, 0); tubo(m, [(.1, 0, 1.9), (.1, 0, 1.15)], [.02, .02], 5, 2); tubo(m, [(.1, 0, .85), (.1, 0, 1.15)], [.15, .18], 10, 0)
        for s in (-1, 1): bloco(m, (0, s * .46, 2.66), (2.6, 1.15, .07), rot(0, 0, -s * .62), 3, chanfro=.02)
    def placa(m):
        bloco(m, (0, 0, 1.2), (.15, .15, 2.9), rot(0, .03), 0)
        for z, g in ((2.35, .25), (1.95, 2.6)): bloco(m, (.45 * math.cos(g), .45 * math.sin(g), z), (1.15, .06, .28), rot(g, .03), 0, chanfro=.02)
    def cerca(m):
        for x in (-1.1, 1.1): bloco(m, (x, 0, .5), (.16, .16, 1.5), rot(rng.uniform(-.2, .2), rng.normal(0, .04)), 0)
        for z in (.5, .95): bloco(m, (0, rng.normal(0, .02), z), (2.5, .07, .15), rot(0, rng.normal(0, .02)), 0, chanfro=.02)
    def carroca(m):
        bloco(m, (0, 0, .95), (1.5, 2.9, .12), None, 0)
        for s in (-1, 1):
            bloco(m, (s * .74, 0, 1.28), (.07, 2.9, .56), rot(0, s * .12), 0, chanfro=.02); bloco(m, (s * .42, -2.4, .80), (.10, 2.3, .10), rot(0, 0, .10), 0, chanfro=.02)
            t = np.linspace(0, 6.283, 19); tubo(m, np.stack([np.full(19, s * .92), .25 + .62 * np.cos(t), .62 + .62 * np.sin(t)], 1), np.full(19, .05), 6, 0); tubo(m, [(s * .80, .25, .62), (s * 1.04, .25, .62)], [.10, .10], 8, 2)
            for k in range(4): bloco(m, (s * .92, .25, .62), (.05, 1.2, .06), rot(0, 0, k * .785), 0, chanfro=.01)
        bloco(m, (0, 1.42, 1.28), (1.5, .07, .56), None, 0, chanfro=.02)
        for x, y, z, t in ((-.3, .7, 1.3, .62), (.35, .5, 1.28, .55), (.1, -.5, 1.25, .5), (-.35, -.3, 1.24, .46)): bloco(m, (x, y, z), (t, t, t), rot(rng.uniform(0, 1)), 0, chanfro=.03)
    for n, f in (("poco", poco), ("placa_de_estrada", placa), ("cerca", cerca), ("carroca", carroca)): peca(n, f)
    return saida


# ---------------------------------------------------------------- onde fica cada coisa: [x, y, z, giro em graus, escala]
def posicoes(chao):
    out = {}
    livre_de = lambda x, y, f: all(math.hypot(x - cena_(p)[0], y - cena_(p)[1]) > r + f for p, r in LIMPO)
    LIMPO = [((20.0, -742.0), 50), ((-284.0, -244.0), 13), ((340.0, -572.0), 46), (andar.PONTE, 14), *[(f.pos, 9) for f in andar.FORNALHAS]]
    # construções: nome, posição no servidor, giro (0 = porta ao sul)
    centro = (20.0, -738.0)
    fixos = [("casa_alta", 2, -756, 160), ("casa_baixa", 38, -756, 205), ("casa_alta", 44, -734, 268), ("casa_baixa", -6, -734, 92), ("casa_baixa", 22, -768, 180), ("casa_alta", 40, -714, 318), ("casa_baixa", -14, -756, 128), ("casa_baixa", 56, -756, 232),
             ("poco", 18, -736, 0), ("carroca", 29, -744, 40), ("torre", -284, -244, 0), ("ponte", *andar.PONTE, None), ("guindaste", 330, -566, 120), ("placa_de_estrada", 24.5, -163, 20), ("placa_de_estrada", 35.5, -369, 100), ("placa_de_estrada", -62.5, -514, 200),
             ("casa_baixa", -298, -624, 30), ("carroca", 318, -548, 200),
             ("casa_baixa", *andar.CASEBRE[0], andar.CASEBRE[1])]
    for n, x, z, g in fixos:
        p = cena_((x, z))
        if n == "ponte": g = math.degrees(math.atan2(30 - 46, 362 - 312)) ; h = .98                     # alinhada com a estrada
        elif n.startswith("casa"): h = min(float(chao.em(p[0] + a, p[1] + b)) for a in (-3, 3) for b in (-3, 3)) + .06
        else: h = float(chao.em(*p))
        out.setdefault(n, []).append([p[0], p[1], h, g, 1])
    for f in andar.FORNALHAS:
        p = cena_(f.pos); z = float(gc.altura(*p)) if f.id == "vila" else float(chao.em(*p)); out.setdefault("fornalha_da_estrada", []).append([p[0], p[1], z, 0, 1])
    for k in range(15):                                                                                   # cercado do povoado, com a entrada da estrada aberta
        a = math.radians(200 + k * 10.2); p = cena_((centro[0] + 43 * math.cos(a), centro[1] - 8 + 33 * math.sin(a))); out.setdefault("cerca", []).append([p[0], p[1], float(chao.em(*p)), math.degrees(a) + 90, 1])
    # árvores: bosques onde o ruído diz, sem tampar estrada, água ou lugar
    bosque, cinzal = cena_((-176.0, -446.0)), cena_((-130.0, -730.0)); regs = [(cena_(r.centro), r.raio, r.id) for r in mapa.REGIOES["campo_aberto"] if r.centro[1] < -50]
    grade, postas = {}, 0
    for _ in range(42000):
        x, y = rng.uniform(X0 + 6, X0 + LADO - 6), rng.uniform(Y0 + 6, Y0 + LADO - 6)
        if -84 < x < 84 and y > -84: continue
        de, dr, dl, h = (float(chao.em(x, y, c)) for c in ("de", "dr", "dl", "h"))
        if de < 6.5 or dr < 13 or dl < 5 or not livre_de(x, y, 0): continue
        incl = max(abs(float(chao.em(min(x + 2, X0 + LADO - 1), y)) - h), abs(float(chao.em(x, min(y + 2, Y0 + LADO - 1))) - h)) / 2
        if incl > .75: continue
        no_bosque, no_cinzal = math.hypot(x - bosque[0], y - bosque[1]) < 52, math.hypot(x - cinzal[0], y - cinzal[1]) < 48
        aberto = any(math.hypot(x - c[0], y - c[1]) < r and i not in ("bosque", "cinzal") for c, r, i in regs)
        dens = .95 if no_bosque else .30 if no_cinzal else .05 if aberto else float(S((float(ruido(x, y, 62)) - .50) / .16)) * .85 + .05
        if rng.random() > dens: continue
        esp = 4.6 if no_bosque else 6.2; c = (int(x // 6), int(y // 6))
        if any(math.hypot(x - a, y - b) < esp for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grade.get((c[0] + i, c[1] + j), ())): continue
        grade.setdefault(c, []).append((x, y)); alto = h > 9 or no_cinzal
        n = "pinheiro" if rng.random() < (.85 if alto else .14 + .5 * (float(ruido(x, y, 130)) > .6)) else f"arvore_{rng.integers(1, 4)}"; e = rng.uniform(.85, 1.5) * (1.12 if no_bosque else 1)
        out.setdefault(n, []).append([x, y, h - .1, rng.uniform(0, 360), e]); postas += 1
    dentes = cena_((170.0, -560.0)); barro = cena_((166.0, -214.0))
    for k in range(6600):
        x, y = rng.uniform(X0 + 8, X0 + LADO - 8), rng.uniform(Y0 + 8, Y0 + LADO - 8)
        if k >= 5200: c = (dentes, barro)[k % 2]; a, r = rng.uniform(0, 6.283), 44 * math.sqrt(rng.random()); x, y = c[0] + r * math.cos(a), c[1] + r * math.sin(a)
        if -86 < x < 86 and y > -88: continue
        de, dr, dl, h = (float(chao.em(x, y, c)) for c in ("de", "dr", "dl", "h")); nd = math.hypot(x - dentes[0], y - dentes[1]) < 44; nb = math.hypot(x - barro[0], y - barro[1]) < 46; nc = math.hypot(x - CAVA[0], y - CAVA[1]) < 48
        if de < 7 or dr < 8 or dl < 2 or rng.random() > (.75 if nd else .35 if nb or nc else .075): continue
        if not nc and not livre_de(x, y, 2): continue
        if max(abs(float(chao.em(min(x + a, X0 + LADO - 1), y + b)) - h) for a, b in ((2, 0), (-2, 0), (0, 2), (0, -2))) > 1.7: continue      # nada de rocha pendurada no paredão
        if nc and math.hypot(x - cena_((330, -566))[0], y - cena_((330, -566))[1]) < 9: continue
        e = rng.uniform(1.9, 3.4) if not nd else rng.uniform(1.9, 4.6); c = (int(x // 6), int(y // 6))
        if any(math.hypot(x - a, y - b) < e * 1.5 + 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for a, b in grade.get((c[0] + i, c[1] + j), ())): continue
        grade.setdefault(c, []).append((x, y)); out.setdefault("rocha_3" if nd and rng.random() < .7 else f"rocha_{rng.integers(1, 3)}", []).append([x, y, h + .1 * e, rng.uniform(0, 360), e])
    return {n: [[round(float(v), 2) for v in q] for q in l] for n, l in sorted(out.items())}


CAIXAS = {"casa_alta": (3.9, 3.0), "casa_baixa": (3.4, 2.75), "poco": (1.15, 1.15), "carroca": (.95, 1.5), "cerca": (1.2, .12), "fornalha_da_estrada": (1.35, 1.35), "placa_de_estrada": (.1, .1)}      # meia largura e meio fundo


def caminhos(chao, pos):
    """Uma célula a cada 0,5 m, 1 = livre. O vale da vila é copiado do mapa dele (gerar_cena.py --caminhos); o resto sai das peças."""
    C, CORPO = .5, .40; n = int(LADO / C); eixo = np.arange(n) * C + C / 2; X, Y = np.meshgrid(X0 + eixo, Y0 + eixo); H = chao.em(X, Y); livre = np.ones((n, n), bool)
    def celulas(x, y, r): i, j = int((y - Y0) / C), int((x - X0) / C); k = int(r / C) + 2; return slice(max(0, i - k), i + k + 1), slice(max(0, j - k), j + k + 1)
    def caixa(x, y, g, a, b, v=False):
        s = celulas(x, y, math.hypot(a, b)); c, q = math.cos(math.radians(g)), math.sin(math.radians(g)); dx, dy = X[s] - x, Y[s] - y; livre[s] = np.where((np.abs(dx * c + dy * q) < a) & (np.abs(-dx * q + dy * c) < b), v, livre[s])
    for e in (0, 1):
        d = np.abs(np.diff(H, axis=e)) > .62; z = np.zeros((1, n), bool) if e == 0 else np.zeros((n, 1), bool); livre &= ~(np.concatenate([d, z], e) | np.concatenate([z, d], e))
    for nome, l in pos.items():
        for x, y, _, g, e in l:
            if nome.startswith(("arvore", "pinheiro")): r = .42 * e + CORPO; s = celulas(x, y, r); livre[s] &= np.hypot(X[s] - x, Y[s] - y) > r
            elif nome.startswith("rocha"): r = .74 * e + CORPO; s = celulas(x, y, r); livre[s] &= np.hypot(X[s] - x, Y[s] - y) > r
            elif nome == "torre":
                s = celulas(x, y, 5); d = np.hypot(X[s] - x, Y[s] - y); porta = (np.abs(X[s] - x) < .45) & (Y[s] < y); livre[s] &= ~((d > 2.75 - CORPO) & (d < 3.45 + CORPO) & ~porta)
            elif nome == "guindaste":
                for a, b in ((-1.9, -.1), (1.9, -.1), (0, -5.0)): c, q = math.cos(math.radians(g)), math.sin(math.radians(g)); caixa(x + a * c - b * q, y + a * q + b * c, g, .4 + CORPO, .4 + CORPO)
            elif nome == "ponte":
                caixa(x, y, g, 2.2 + CORPO, 14.1); caixa(x, y, g, 1.75 - CORPO + .15, 16.0, True)
            elif nome in CAIXAS: a, b = CAIXAS[nome]; caixa(x, y, g, a + CORPO, b + CORPO)
    livre[:6] = livre[-6:] = False; livre[:, :6] = livre[:, -6:] = False
    arq = RAIZ / "cardinal" / "mapas" / "campo_aberto.json"; vale = RAIZ / "cardinal" / "mapas" / "vale_da_vila.json"
    d = json.loads(vale.read_text()); V = np.array([[b == "1" for b in format(int(l, 16), f"0{d['colunas']}b")] for l in d["linhas"]])
    f = pos["fornalha_da_estrada"][0]; gx, gy = np.meshgrid(-80 + np.arange(320) * C + C / 2, -80 + np.arange(320) * C + C / 2); V &= ~((np.abs(gx - f[0]) < 1.35 + CORPO) & (np.abs(gy - f[1]) < 1.35 + CORPO))
    V[:3] = V[3]                                      # a borda sul do vale deixou de ser o fim do mundo
    i, j = int((-80 - Y0) / C), int((-80 - X0) / C); livre[i:i + 320, j:j + 320] = V
    from collections import deque
    ini = (int((-RECUO - Y0) / C), int((0 - X0) / C)); assert livre[ini]; visto = np.zeros_like(livre); visto[ini] = True; fila = deque([ini])
    while fila:
        a, b = fila.popleft()
        for p, q in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if 0 <= p < n and 0 <= q < n and livre[p, q] and not visto[p, q]: visto[p, q] = True; fila.append((p, q))
    arq.write_text(json.dumps({"origem": list(andar.CANTO), "celula": C, "colunas": n, "linhas": ["%0*x" % (n // 4, int("".join("1" if z else "0" for z in l), 2)) for l in visto]}, indent=0) + "\n")
    print("chão livre:", round(visto.mean() * 100, 1), "%"); return visto


# ---------------------------------------------------------------- tudo junto
def principal():
    bpy.ops.wm.read_factory_settings(use_empty=True); gc.rng = np.random.default_rng(77)
    chao = Chao(); pos = posicoes(chao); print({n: len(l) for n, l in pos.items()}, "alturas", round(float(chao.h.min()), 1), round(float(chao.h.max()), 1))
    if "--sem-textura" not in sys.argv: pintar(chao)
    M = {n: material(n, translucido=n in ("folhas", "capim")) for n in ("pedra", "madeira", "casca", "telhado", "reboco", "ferro", "folhas", "capim")}
    M["terras"] = bpy.data.materials.new("terras"); M["janela"] = material("janela", (1, .55, .18, 6)); M["brasa"] = material("brasa", (1, .28, .05, 14)); M["agua"] = material("agua", (.02, .10, .12, 0), .08)
    pecas = [chao.malha([M["terras"]]), agua(chao, [M["agua"]]), moita([M["capim"]])]
    for k, (a, c, b) in enumerate(((5.0, .8, 5), (6.2, 1.1, 6), (4.4, .6, 5)), 1):
        tr, fo, n = tronco_e_copa(k, a, c, b, 98, .72); pecas += [tr.objeto(f"arvore_{k}_tronco", [M["casca"]]), fo.objeto(f"arvore_{k}_copa", [M["folhas"]], normais=n)]
    tr, fo, n = pinheiro(); pecas += [tr.objeto("pinheiro_tronco", [M["casca"]]), fo.objeto("pinheiro_copa", [M["folhas"]], normais=n)]
    for k, t in enumerate(((1.25, 1.0, .95), (1.0, 1.1, 1.2), (.72, .78, 2.1)), 1): m = Malha(); pedra(m, (0, 0, 0), t); pecas.append(m.objeto(f"rocha_{k}", [M["pedra"]], suave=False))
    casas = [M["pedra"], M["reboco"], M["madeira"], M["telhado"], M["janela"]]
    pecas += [casa_de_gente("casa_alta", casas, 7.2, 5.4, 2.6, 2), casa_de_gente("casa_baixa", casas, 6.2, 4.9, 2.6, 1), torre([M["pedra"], M["madeira"]]), ponte([M["pedra"]]), fornalha([M["pedra"], M["ferro"], M["madeira"]]), brasas_da_fornalha([M["brasa"]]),
              guindaste([M["madeira"], M["ferro"], M["pedra"]]), *miudezas([M["madeira"], M["pedra"], M["ferro"], M["telhado"]])]
    info = {}
    for o in pecas:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(gc.SAIDA / "Modelos" / f"{o.name}.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        info[o.name] = {"triangulos": sum(len(p.vertices) - 2 for p in o.data.polygons), "materiais": [m.name for m in o.data.materials]}
    print({k: v["triangulos"] for k, v in info.items()})
    arq = gc.SAIDA / "cena.json"; cena = json.loads(arq.read_text(encoding="utf-8")); velhas = set(cena.get("terras", []))
    cena["pecas"] = {k: v for k, v in cena["pecas"].items() if k not in velhas} | info; cena["soltos"] = [n for n in cena["soltos"] if n not in velhas] + list(info); cena["terras"] = list(info)
    arq.write_text(json.dumps(cena, indent=1, ensure_ascii=False), encoding="utf-8")
    # alturas (centímetros + 10000, 16 bits, do sul para o norte) e quanto capim nasce em cada ponto (0 a 255)
    np.clip(chao.h * 100 + 10000, 0, 65535).round().astype("<u2").tofile(gc.SAIDA / "terras.r16")
    x, y = chao.gx, chao.gy; gy, gx = np.gradient(chao.h, PASSO); verde = S((chao.de - 2.2) / 2.5) * S((chao.dr - 8.5) / 4) * S((chao.dl - 1) / 4) * np.clip(1.6 - 1.7 * np.hypot(gx, gy), 0, 1) * (.45 + .75 * ruido(x, y, 19))
    for c, r, k in (((20.0, -738.0), 24, .15), ((-130.0, -730.0), 46, .25), ((166.0, -214.0), 40, .30), ((340.0, -572.0), 44, .10)): q = cena_(c); verde = verde * (1 - (1 - k) * S((r * 1.2 - np.hypot(x - q[0], y - q[1])) / (r * .4)))
    verde = np.where((np.abs(x) < 47) & (y > -47), 0, verde); verde = np.where((np.abs(x) < 80) & (y > -80), verde * S((gc.dist_caminho(x, y) - 2.2) / 2), verde)
    (np.clip(verde, 0, 1) * 255).round().astype("uint8").tofile(gc.SAIDA / "terras.r8")
    (gc.SAIDA / "terras.json").write_text(json.dumps({"lado": N, "passo": PASSO, "canto": [X0, Y0], "agua": AGUA, "pecas": [{"nome": n, "lugares": l} for n, l in pos.items()]}, separators=(",", ":")))
    caminhos(chao, pos)
    if "--sem-mapa" not in sys.argv or "--previa" in sys.argv: vestir(chao, pos, M)


def vestir(chao, pos, M):
    """Põe tudo na cena do Blender, para a imagem do mapa e para as prévias."""
    from mathutils import Euler, Matrix, Vector
    dentro = {o.name: o for o in bpy.data.objects}
    M["terras"].use_nodes = True; nt = M["terras"].node_tree; im = nt.nodes.new("ShaderNodeTexImage"); im.image = bpy.data.images.load(str(gc.SAIDA / "Texturas" / "terras.jpg")); nt.links.new(im.outputs[0], nt.nodes["Principled BSDF"].inputs["Base Color"]); nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = .95
    for n, o in dentro.items(): o.hide_render = n not in ("terras", "agua")
    col = bpy.context.collection
    def por(n, x, y, z, g, e): o = dentro[n].copy(); o.hide_render = False; o.location = (x, y, z); o.rotation_euler = (0, 0, math.radians(g)); o.scale = (e, e, e); col.objects.link(o)
    for n, l in pos.items():
        for q in l:
            for k in ([n + "_tronco", n + "_copa"] if n.startswith(("arvore", "pinheiro")) else [n, "brasas_da_fornalha"] if n == "fornalha_da_estrada" else [n]): por(k, *q)
    mt = material("terreno"); gc.rng = np.random.default_rng(7); gc.terreno([mt]); gc.arvores([M["casca"]], [M["folhas"]]); gc.pedras([M["pedra"]]); gc.ruina([M["pedra"]], [M["ferro"]], [M["brasa"]]); gc.casa([M["pedra"], M["reboco"], M["madeira"], M["telhado"], M["janela"]])
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.use_denoising = True
    if "--previa" in sys.argv:
        k = sys.argv.index("--previa"); V = {"estrada": ((-12, -98), 3.0, (40, -170), 2), "pouso": ((6, -694), 3.4, (22, -742), 3), "ponte": ((62, -330), 4.5, (28, -358), 0), "lago": ((-262, -628), 4, (-330, -684), 0), "pedreira": ((318, -534), 7, (344, -580), -3), "torre": ((-240, -226), 3, (-290, -246), 6),
                                             "casebre": ((22, -171), 2.3, (36.5, -151), 2.6), "longe": ((-292, -262), 13, (-40, -520), 0), "ceu": ((0, -1150), 420, (0, -480), 0)}
        for arq, v in zip(sys.argv[k + 1::2], sys.argv[k + 2::2]):
            a, ha, b, hb = V[v]; a, b = cena_(a), cena_(b); za = float(chao.em(*a)) if v != "ceu" else 0
            # capim só perto da câmera
            for o in [o for o in bpy.data.objects if o.name.startswith("relva")]: bpy.data.objects.remove(o)
            if v != "ceu":
                chao.verde = np.fromfile(gc.SAIDA / "terras.r8", "uint8").reshape(N + 1, N + 1) / 255; q = 16000
                d = (b - a) / np.linalg.norm(b - a); r, w = 48 * np.sqrt(rng.random(q)) + 1, rng.normal(0, .5, q); x, y = a[0] + r * (d[0] * np.cos(w) - d[1] * np.sin(w)), a[1] + r * (d[0] * np.sin(w) + d[1] * np.cos(w))
                k = rng.random(q) < chao.em(x, y, "verde"); x, y = x[k], y[k]; me = dentro["moita"].data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); g = rng.uniform(0, 6.28, len(x)); c_, s_ = np.cos(g)[:, None], np.sin(g)[:, None]
                V_ = np.stack([x[:, None] + co[:, 0] * c_ - co[:, 1] * s_, y[:, None] + co[:, 0] * s_ + co[:, 1] * c_, chao.em(x, y)[:, None] + co[:, 2]], -1); lim = [list(p.vertices) for p in me.polygons]; uv = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
                m = Malha(); base = np.arange(len(x))[:, None] * len(co)
                for tam in (4, 3):
                    ps = [p for p in me.polygons if len(p.vertices) == tam]; f = np.array([list(p.vertices) for p in ps]); u = np.array([uv[list(p.loop_indices)] for p in ps])
                    ff = (base[:, :, None] + f[None]).reshape(-1, tam); uu = np.tile(u, (len(x), 1, 1)); n0 = m.n
                    if tam == 4: m.add(V_.reshape(-1, 3), ff, uu)
                    else: m.f.append(ff); m.uv.append(uu); m.m.append(np.zeros(len(ff)))
                m.objeto("relva", [M["capim"]], normais=np.tile([0, 0, 1.], (V_.shape[0] * V_.shape[1], 1)))
            cena = {"camera": [a[0], a[1], za + ha], "olhar": [b[0], b[1], (float(chao.em(*b)) if v != "ceu" else 0) + hb], "fresta": [0, 0, -90], "lampiao": [0, 0, -90], "janela": [0, 0, -90]}
            s.cycles.samples = 24; gc.previa(arq, cena, False)
            for o in [o for o in bpy.data.objects if o.type in ("LIGHT", "CAMERA")]: bpy.data.objects.remove(o)
        return
    s.cycles.samples = 16; s.cycles.max_bounces = 2; s.render.resolution_x = s.render.resolution_y = 1536; s.view_settings.view_transform = "Standard"; s.view_settings.exposure = -.35
    w = bpy.data.worlds.new("mapa"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    sol = bpy.data.lights.new("sol_mapa", "SUN"); sol.energy = 2.6; sol.color = (1, .93, .8); o = bpy.data.objects.new("sol_mapa", sol); o.rotation_euler = Vector((.5, -.5, -.9)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
    cam = bpy.data.cameras.new("cima"); cam.type = "ORTHO"; cam.ortho_scale = LADO; cam.clip_end = 900; c = bpy.data.objects.new("cima", cam); c.location = (X0 + LADO / 2, Y0 + LADO / 2, 400); s.collection.objects.link(c); s.camera = c
    s.render.filepath = str(gc.SAIDA / "Icones" / "mapa_terras.png"); s.render.image_settings.color_mode = "RGB"; bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    principal()
