"""Gera os modelos (FBX) e as texturas (PNG) da cena de teste de Veldrava. Tudo original, feito por código.

Uso:  python3 gerar_cena.py            (precisa de: pip install bpy numpy pillow)
      python3 gerar_cena.py --previa previa.png   também renderiza uma prévia no Blender (não é o Unreal)

Todas as peças ficam nas coordenadas da cena: o Unreal só precisa colocá-las na origem. Metros, Z para cima, Y = norte.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from PIL import Image, ImageFilter

SAIDA = Path(__file__).resolve().parent.parent / "Origem"
rng = np.random.default_rng(7)
L = 160.0                                  # lado do terreno
RUINA = np.array([6.0, 38.0])
CASA = np.array([-13.5, -7.0])


# ---------------------------------------------------------------- ruído e terreno
_G = rng.random((64, 64))


def ruido(x, y, esc):
    x, y = np.asarray(x) / esc + 100, np.asarray(y) / esc + 100
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    g = lambda a, b: _G[a % 64, b % 64]
    return (g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v


def caminho_x(y):
    return 7 * np.sin((np.asarray(y) + 46) / 21.0) * np.clip((38 - np.asarray(y)) / 40, 0, 1) + 6 * np.clip((np.asarray(y) + 30) / 68, 0, 1)


def dist_caminho(x, y):
    return np.where(np.asarray(y) < 40, np.abs(np.asarray(x) - caminho_x(y)), 99.0)


def altura(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = 2.2 * (ruido(x, y, 26) - .5) + .7 * (ruido(x, y, 9) - .5)
    h = h + 15 * np.clip((np.abs(x - 2) - 26) / 46, 0, 1) ** 1.5 * (.6 + .8 * ruido(x, y, 18))      # encostas dos lados
    h = h + 20 * np.clip((y - 50) / 30, 0, 1) ** 1.3 * (.55 + .9 * ruido(x, y, 14))                  # serra ao fundo
    for c, r in ((RUINA, 13.0), (CASA, 7.0)):
        d = np.hypot(x - c[0], y - c[1])
        k = np.clip((r * 1.6 - d) / (r * .6), 0, 1)
        h = h * (1 - k) + (.9 if c is RUINA else .1) * k
    k = np.clip((3.4 - dist_caminho(x, y)) / 2.4, 0, 1)
    return h - .22 * k


# ---------------------------------------------------------------- malhas
class Malha:
    def __init__(self):
        self.v, self.f, self.uv, self.m, self.n = [], [], [], [], 0

    def add(self, v, f, uv, mat=0):
        """v: (N,3); f: (M,k) índices; uv: (M,k,2)."""
        v, f = np.asarray(v, float), np.asarray(f, int)
        self.v.append(v); self.f.append(f + self.n); self.uv.append(np.asarray(uv, float)); self.m.append(np.full(len(f), mat))
        self.n += len(v)

    def objeto(self, nome, materiais, suave=True, normais=None):
        v = np.concatenate(self.v)
        me = bpy.data.meshes.new(nome)
        faces = [tuple(int(i) for i in q) for f in self.f for q in f]
        me.from_pydata([tuple(p) for p in v], [], faces)
        uv = me.uv_layers.new(name="UVMap")
        uv.data.foreach_set("uv", np.concatenate([u.reshape(-1, 2) for u in self.uv]).ravel())
        me.polygons.foreach_set("material_index", np.concatenate(self.m).astype(int))
        me.polygons.foreach_set("use_smooth", np.full(len(faces), suave))
        for m in materiais:
            me.materials.append(m)
        me.update()
        if normais is not None:
            me.normals_split_custom_set_from_vertices([tuple(n) for n in normais])
        o = bpy.data.objects.new(nome, me)
        bpy.context.collection.objects.link(o)
        return o


def uv_caixa(v, f, esc):
    """Projeção por caixa: cada face usa o plano mais próximo."""
    p = v[f]
    n = np.abs(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]))
    eixo = n.argmax(1)
    pares = np.array([[1, 2], [0, 2], [0, 1]])[eixo]
    return np.stack([np.take_along_axis(p, pares[:, None, None, 0].repeat(p.shape[1], 1), 2)[..., 0],
                     np.take_along_axis(p, pares[:, None, None, 1].repeat(p.shape[1], 1), 2)[..., 0]], -1) / esc


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    return (np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
            @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))


def bloco(m, centro, tam, R=None, mat=0, chanfro=.07, esc=2.0, torto=.03):
    """Bloco talhado: cantos chanfrados e levemente tortos, como pedra trabalhada à mão."""
    a = np.array(tam) / 2
    c = min(chanfro, a.min() * .45)
    v, idx = [], {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                t = rng.normal(0, torto, 3) * np.minimum(a, .6)
                for e in range(3):
                    p = np.array([sx, sy, sz]) * (a - c)
                    p[e] = (sx, sy, sz)[e] * a[e]
                    idx[(sx, sy, sz, e)] = len(v)
                    v.append(p + t)
    f4, f3 = [], []
    for e in range(3):
        o1, o2 = [k for k in range(3) if k != e]
        for s in (-1, 1):
            q = []
            for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                k = [0, 0, 0]; k[e], k[o1], k[o2] = s, s1, s2
                q.append(idx[(*k, e)])
            f4.append(q)
        for s1 in (-1, 1):
            for s2 in (-1, 1):
                q = []
                for s, ee in ((-1, o1), (1, o1), (1, o2), (-1, o2)):
                    k = [0, 0, 0]; k[e], k[o1], k[o2] = s, s1, s2
                    q.append(idx[(*k, ee)])
                f4.append(q)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                f3.append([idx[(sx, sy, sz, e)] for e in range(3)])
    v = np.array(v)

    def fora(fs):                      # normais para fora
        out = []
        for q in fs:
            p = v[q]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), p.mean(0)) < 0:
                q = q[::-1]
            out.append(q)
        return np.array(out)
    f4, f3 = fora(f4), fora(f3)
    desl = rng.random(2) * 5
    u4, u3 = uv_caixa(v, f4, esc) + desl, uv_caixa(v, f3, esc) + desl
    w = v @ (np.eye(3) if R is None else R).T + np.array(centro)
    n0 = m.n
    m.add(w, f4, u4, mat)
    m.f.append(f3 + n0); m.uv.append(u3); m.m.append(np.full(len(f3), mat))


_ICO = {}


def ico(sub):
    if sub not in _ICO:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1)
        o = bpy.context.object
        _ICO[sub] = (np.array([tuple(p.co) for p in o.data.vertices]), np.array([tuple(p.vertices) for p in o.data.polygons]))
        bpy.data.objects.remove(o, do_unlink=True)
    return _ICO[sub]


def pedra(m, centro, tam, mat=0):
    v, f = ico(3)
    d = np.ones(len(v))
    for _ in range(11):                # talha com planos: facetas largas, cara de pintura
        n = rng.normal(size=3); n /= np.linalg.norm(n)
        k = rng.uniform(.55, .88)
        p = (v * d[:, None]) @ n
        d = np.where(p > k, d * k / np.maximum(p, 1e-6), d)
    w = v * d[:, None] * np.array(tam) @ rot(rng.uniform(0, 6.28)).T
    m.add(w + np.array(centro), f, uv_caixa(w, f, 2.2) + rng.random(2) * 4, mat)


def tubo(m, pontos, raios, lados=9, mat=0, esc=1.2):
    pontos, raios = np.asarray(pontos, float), np.asarray(raios, float)
    t = np.gradient(pontos, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True)
    ref = np.where(np.abs(t[:, 2:3]) > .9, np.array([[1., 0, 0]]), np.array([[0, 0, 1.]]))
    a = np.cross(t, ref); a /= np.linalg.norm(a, axis=1, keepdims=True)
    b = np.cross(t, a)
    ang = np.linspace(0, 2 * np.pi, lados, endpoint=False)
    v = (pontos[:, None] + raios[:, None, None] * (np.cos(ang)[None, :, None] * a[:, None] + np.sin(ang)[None, :, None] * b[:, None])).reshape(-1, 3)
    comp = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pontos, axis=0), axis=1))]) / esc
    f, uv = [], []
    for i in range(len(pontos) - 1):
        for j in range(lados):
            k = (j + 1) % lados
            f.append([i * lados + j, (i + 1) * lados + j, (i + 1) * lados + k, i * lados + k])
            uv.append([[j / lados, comp[i]], [j / lados, comp[i + 1]], [(j + 1) / lados, comp[i + 1]], [(j + 1) / lados, comp[i]]])
    m.add(v, f, uv, mat)


# ---------------------------------------------------------------- texturas pintadas
def pincel(n, esc, semente):
    """Manchas de pincel que se repetem sem emenda."""
    r = np.random.default_rng(semente)
    im = Image.fromarray((r.random((esc, esc)) * 255).astype("uint8")).resize((n, n), Image.BICUBIC)
    a = np.asarray(im, float) / 255
    lado = np.asarray(Image.fromarray((np.tile(a, (3, 3)) * 255).astype("uint8")).filter(ImageFilter.ModeFilter(9)).crop((n, n, 2 * n, 2 * n)), float) / 255
    return lado


def cor(t, *paradas):
    t = np.clip(t, 0, 1)[..., None]
    c = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in paradas], float)
    x = t * (len(c) - 1)
    i = np.clip(np.floor(x).astype(int), 0, len(c) - 2)
    return c[i[..., 0]] * (1 - (x - i)) + c[i[..., 0] + 1] * (x - i)


def arquivo_textura(nome):
    return SAIDA / "Texturas" / (nome + (".jpg" if nome == "terreno" else ".png"))


def salvar(nome, a):
    Image.fromarray(np.clip(a, 0, 255).astype("uint8")).save(arquivo_textura(nome), **({"quality": 92} if nome == "terreno" else {}))


def texturas():
    n = 512
    g, m_, p = pincel(n, 8, 1), pincel(n, 24, 2), pincel(n, 64, 3)
    mist = .34 * g + .34 * m_ + .32 * p
    y, x = np.mgrid[0:n, 0:n] / n
    # pedra: manchas frias com arestas claras e musgo
    pe = cor((mist - .5) * 1.7 + .5 + .25 * (p - .5), "4b4f5c", "6f7480", "9a9a98", "c2bba8")
    mg = np.clip((pincel(n, 12, 4) - .62) * 5, 0, 1)[..., None]
    salvar("pedra", pe * (1 - .55 * mg) + cor(m_, "4d6130", "7f9445") * .55 * mg)
    # madeira: veios ao longo de V
    v = .5 + .5 * np.sin((x * 9 + .5 * np.sin(y * 6.283 * 2) * .25 + (m_ - .5) * .8) * 6.283)
    salvar("madeira", cor(.55 * v + .45 * mist, "3a2417", "6b432a", "93653d", "b88a58"))
    salvar("casca", cor(.6 * v + .4 * mist, "33261f", "574132", "7d6247", "9c8260"))
    # telhado: fiadas de telhas tortas
    fi = 8; k = np.floor(y * fi); d = (y * fi) % 1; tx = (x * 8 + .5 * (k % 2)) % 1
    tom = np.random.default_rng(5).random((fi, 9))[k.astype(int), np.floor(x * 8 + .5 * (k % 2)).astype(int) % 8]
    borda = np.clip(np.minimum(tx, 1 - tx) * 14, 0, 1) * np.clip((1 - d) * 7, 0, 1)
    salvar("telhado", cor(.25 + .4 * tom + .25 * d + .2 * (mist - .5), "3b2a44", "5d3f63", "8a5674", "b97b80") * (.45 + .55 * borda)[..., None])
    salvar("reboco", cor(mist, "a8946f", "cdb98c", "e4d5ab", "efe3c0"))
    salvar("ferro", cor(mist, "1f2229", "383c47", "5a5f6c", "8a8d95"))
    # folhas e capim: U escolhe o tom de cada folha, V vai da base à ponta
    for nome, a, b in (("folhas", ("23441f", "2f5a25", "4b7a2a", "7d9a35"), ("5f8f2f", "86ac3c", "b4c44c", "e0cf60")),
                       ("capim", ("27491d", "35601f", "4f7d28", "7a9436"), ("6f9c34", "93b744", "bccb55", "e2d675"))):
        ba, po = cor(x, *a), cor(x, *b)
        salvar(nome, ba * (1 - y[::-1][..., None]) + po * y[::-1][..., None])
    salvar("flores", np.where((x < .34)[..., None], cor(y, "fff0c8", "f2c14e"), np.where((x < .67)[..., None], cor(y, "f4ddff", "9b6bd3"), cor(y, "ffffff", "d9e6f5"))))
    salvar("detalhe", np.repeat((150 + 105 * np.clip((.4 * m_ + .6 * p - .5) * 1.6 + .5, 0, 1))[..., None], 3, 2))
    # terreno: uma textura única para o mapa todo
    N = 4096
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    X, Y = (xx + .5) / N * L - L / 2, L / 2 - (yy + .5) / N * L
    ta = np.tile(mist, (8, 8)); tb = np.tile(m_, (8, 8))
    gr = cor(.38 * ruido(X, Y, 11) + .52 * ta + .1 * ruido(X, Y, .5), "35592a", "4c7a2e", "6f983a", "a3b24c")
    te = cor(.55 * ta + .25 * ruido(X, Y, 1.1) + .25 * ruido(X, Y, .22), "5f4530", "85633f", "ab8656", "cfae7a")
    d = dist_caminho(X, Y) + 1.3 * (ruido(X, Y, 2.3) - .5) + .9 * (tb - .5)
    k = np.clip((2.0 - d) / .7, 0, 1)
    dr = np.hypot(X - RUINA[0], Y - RUINA[1]) + 3 * (ruido(X, Y, 3) - .5)
    k = np.maximum(k, np.clip((9.5 - dr) / 3, 0, 1) * .8)
    gx = np.gradient(altura(X[::8, ::8], Y[::8, ::8]), L / N * 8)
    incl = np.kron(np.hypot(*gx), np.ones((8, 8)))
    r = np.clip((incl - .62) * 3, 0, 1)
    ro = cor(ta * 1.2 - .1, "4b4f5c", "6f7480", "9a9a98", "b8b09c")
    c = gr * (1 - k[..., None]) + te * k[..., None]
    salvar("terreno", c * (1 - r[..., None]) + ro * r[..., None])


# ---------------------------------------------------------------- peças da cena
def terreno(mat):
    n = 220
    g = np.linspace(-L / 2, L / 2, n + 1)
    X, Y = np.meshgrid(g, g)
    v = np.stack([X, Y, altura(X, Y)], -1).reshape(-1, 3)
    i = (np.arange(n)[:, None] * (n + 1) + np.arange(n)[None]).ravel()
    f = np.stack([i, i + 1, i + n + 2, i + n + 1], 1)
    m = Malha(); m.add(v, f, v[f][..., :2] / L + .5)
    return m.objeto("terreno", mat)


def folhas_em(centro, raio, n, tam):
    """Folhas soltas na casca de uma bola, com a normal da bola: a copa recebe luz como volume pintado."""
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    d[:, 2] = np.where(d[:, 2] < -.35, -d[:, 2], d[:, 2])
    p = centro + d * raio * rng.uniform(.72, 1.06, (n, 1))
    q = rng.normal(size=(n, 3)) * .55 + np.array([0, 0, -.35]) + d * .5
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    a = np.cross(q, d + rng.normal(size=(n, 3)) * .5); a /= np.linalg.norm(a, axis=1, keepdims=True)
    s = tam * rng.uniform(.7, 1.3, (n, 1))
    v = np.stack([p - q * s * .5, p + a * s * .32, p + q * s * .6, p - a * s * .32], 1).reshape(-1, 3)
    f = np.arange(4 * n).reshape(-1, 4)
    # tom: mais claro no alto da copa
    u = np.clip(.42 + .33 * d[:, 2] + rng.normal(0, .13, n), .03, .97)
    uv = np.stack([np.stack([u, np.full(n, t)], -1) for t in (.05, .5, .95, .5)], 1)
    return v, f, uv, np.repeat(d * .8 + np.array([0, 0, .35]), 4, 0)


def arvores(mat_tronco, mat_folha):
    tr, fo, nor = Malha(), Malha(), []
    lugares, tent = [], 0
    fixas = [(-20.5, -13, 1.25), (12.5, -15, 1.15), (-13, 16, 1.2), (19, 12, 1.3), (-24, -2, 1.2), (26, -8, 1.2), (-6, 47, 1.2), (21, 45, 1.3)]
    while len(lugares) < 46 and tent < 4000:
        tent += 1
        x, y = rng.uniform(-62, 62), rng.uniform(-50, 70)
        if abs(x) < 17 or dist_caminho(x, y) < 6 or np.hypot(x - RUINA[0], y - RUINA[1]) < 17 or np.hypot(x - CASA[0], y - CASA[1]) < 10:
            continue
        if all(np.hypot(x - a, y - b) > 6.5 for a, b, _ in lugares + fixas):
            lugares.append((x, y, rng.uniform(.9, 1.5)))
    for x, y, e in fixas + lugares:
        z = float(altura(x, y)) - .25
        h = rng.uniform(4.2, 5.6) * e
        t = np.linspace(0, 1, 9)
        ang, curva = rng.uniform(0, 6.28), rng.uniform(.5, 1.3) * e
        eixo = np.stack([x + curva * np.sin(t * 2.4) * np.cos(ang), y + curva * np.sin(t * 2.4) * np.sin(ang), z + h * t], 1)
        tubo(tr, eixo, e * (.36 * (1 - t) ** 1.3 + .1 + .34 * np.exp(-t * 14)), 10)
        for k in range(5):                                # raízes
            a = k * 1.257 + rng.uniform(-.3, .3); s = np.linspace(0, 1, 5); c = 1.25 * e
            rx, ry = x + c * s * np.cos(a), y + c * s * np.sin(a)
            tubo(tr, np.stack([rx, ry, altura(rx, ry) + .32 * e * (1 - s) ** 2 - .06], 1), .17 * e * (1 - .8 * s), 6)
        topo = eixo[-1]
        bolas = [(topo + np.array([0, 0, .9 * e]), 1.75 * e)]
        for k in range(6):
            a = k * 1.047 + rng.uniform(-.3, .3)
            r = rng.uniform(1.5, 2.4) * e
            c = topo + np.array([r * np.cos(a), r * np.sin(a), rng.uniform(-1.0, .5) * e])
            b0 = eixo[rng.integers(5, 8)]
            s = np.linspace(0, 1, 5)[:, None]
            tubo(tr, b0 * (1 - s) + c * s + np.array([0, 0, .3]) * np.sin(s * 3.14), .13 * e * (1 - .7 * s[:, 0]), 6)
            bolas.append((c, rng.uniform(1.15, 1.6) * e))
        perto = np.hypot(x, y + 20) < 34
        for c, r in bolas:
            v, f, uv, n = folhas_em(c, r, int((560 if perto else 190) * r), .38 if perto else .7)
            fo.add(v, f, uv); nor.append(n)
    n = np.concatenate(nor); n /= np.linalg.norm(n, axis=1, keepdims=True)
    return tr.objeto("troncos", mat_tronco), fo.objeto("copas", mat_folha, normais=n)


def capim(mat, mat_flor):
    m, nor, fl = Malha(), [], Malha()
    alvo = 30000
    x = rng.normal(2, 17, alvo * 3); y = rng.uniform(-46, 46, alvo * 3)
    dr = np.hypot(x - RUINA[0], y - RUINA[1])
    ok = (dist_caminho(x, y) > 1.9 + .8 * rng.random(len(x))) & (np.abs(x) < 46) & (np.hypot(x - CASA[0], y - CASA[1]) > 4.8)
    ok &= (dr > 8) | (rng.random(len(x)) < .12)
    ok &= rng.random(len(x)) < .35 + .75 * ruido(x, y, 4)
    x, y = x[ok][:alvo], y[ok][:alvo]; n = len(x)
    for _ in range(3):
        a = rng.uniform(0, 6.28, n); h = rng.uniform(.22, .55, n) * (.7 + .6 * ruido(x, y, 6)); w = rng.uniform(.022, .042, n)
        bx, by = x + rng.normal(0, .09, n), y + rng.normal(0, .09, n); z = altura(bx, by) - .03
        dx, dy = np.cos(a), np.sin(a); t = rng.uniform(.25, .7, n) * h
        v = np.stack([np.stack([bx - dy * w, by + dx * w, z], -1), np.stack([bx + dy * w, by - dx * w, z], -1),
                      np.stack([bx + dx * t * .35 + dy * w * .7, by + dy * t * .35 - dx * w * .7, z + h * .6], -1),
                      np.stack([bx + dx * t * .35 - dy * w * .7, by + dy * t * .35 + dx * w * .7, z + h * .6], -1),
                      np.stack([bx + dx * t, by + dy * t, z + h], -1)], 1).reshape(-1, 3)
        b = np.arange(n)[:, None] * 5
        u = np.clip(.25 + .5 * ruido(bx, by, 11) + rng.normal(0, .12, n), .03, .97)
        q = lambda *vs: np.stack([np.stack([u, np.full(n, k)], -1) for k in vs], 1)
        n0 = m.n
        m.add(v, b + np.array([[0, 1, 2, 3]]), q(.03, .03, .6, .6))
        m.f.append(b + np.array([[3, 2, 4]]) + n0); m.uv.append(q(.6, .6, .97)); m.m.append(np.zeros(n))
        nor.append(np.tile([0, 0, 1.], (len(v), 1)))
    k = rng.choice(n, 900, replace=False)
    k = k[ruido(x[k], y[k], 8) > .55]
    for i in k:
        h = rng.uniform(.28, .5); z = float(altura(x[i], y[i])); c = np.array([x[i], y[i], z + h]); tom = rng.integers(0, 3)
        pet = [c]
        for j in range(5):
            a = j * 1.257; pet += [c + np.array([.075 * np.cos(a - .5), .075 * np.sin(a - .5), .03]), c + np.array([.075 * np.cos(a + .5), .075 * np.sin(a + .5), .03])]
        f = [[0, 2 * j + 1, 2 * j + 2] for j in range(5)]; u = (tom + .5) / 3
        fl.add(pet, f, [[[u, .95], [u, .1], [u, .1]]] * 5)
    return m.objeto("capim", mat, normais=np.concatenate(nor)), fl.objeto("flores", mat_flor)


def ruina(mp, mf, mb):
    """A entrada das Ruínas: um arco de pedra do tamanho de uma porta de gigante, com a argola de ferro caída ao lado."""
    m, fe, br = Malha(), Malha(), Malha()
    cx, cy = RUINA; z = .9
    for i in range(4):                                                     # degraus
        for k in range(9):
            bloco(m, (cx - 4.9 + k * 1.23 + rng.normal(0, .03), cy - 4.6 + i * .95, z - .1 + i * .26), (1.18, 1.1, .5), rot(rng.normal(0, .02)))
    base = z + .95
    for k in range(10):                                                    # piso
        for j in range(6):
            if rng.random() < .93:
                bloco(m, (cx - 5.6 + k * 1.25, cy - .6 + j * 1.25, base - .25 + rng.normal(0, .025)), (1.2, 1.2, .5), rot(rng.normal(0, .02), rng.normal(0, .015)))
    for lado in (-1, 1):                                                   # ombreiras
        for i in range(6):
            t = 1.75 - .05 * i
            bloco(m, (cx + lado * 3.9 + rng.normal(0, .04), cy + .9, base + .5 + i * 1.0), (t, 2.0 - .06 * i, .98), rot(rng.normal(0, .03)))
        bloco(m, (cx + lado * 3.9, cy + .9, base + .18), (2.4, 2.6, .5))
    for i in range(15):                                                    # arco, com duas pedras faltando
        a = math.pi * (i + .5) / 15
        if i in (9, 10):
            continue
        r = 3.9
        bloco(m, (cx + r * math.cos(a), cy + .9, base + 6.0 + r * math.sin(a)), (1.7, 1.9, .84), rot(0, -a), torto=.02)
    bloco(m, (cx + .1, cy + .75, base + 10.1), (1.15, 2.2, 1.6), rot(0, .05))  # chave do arco
    for x, h in ((-9.5, 5), (-12.8, 2), (9.8, 3), (13.2, 6)):              # colunas quebradas
        zz = float(altura(cx + x, cy - 1.5))
        bloco(m, (cx + x, cy - 1.5, zz + .2), (1.9, 1.9, .7))
        for i in range(h):
            bloco(m, (cx + x + rng.normal(0, .05), cy - 1.5, zz + .9 + i * .95), (1.25, 1.25, .93), rot(.785 * (i % 2) + rng.normal(0, .06)), chanfro=.3)
    for lado in (-1, 1):                                                   # muros em ruína, entrando na encosta
        for k in range(9):
            alto = max(1, int(5.5 - .45 * k + rng.normal(0, 1)))
            for i in range(alto):
                bloco(m, (cx + lado * (5.9 + k * 1.3 + .3 * (i % 2)), cy + 1.6 + .25 * k, base - .3 + i * .82), (1.28, 1.15, .8), rot(rng.normal(0, .04) - lado * .15))
    for _ in range(34):                                                    # escombros
        a, r = rng.uniform(0, 6.28), rng.uniform(5, 13)
        x, y = cx + r * math.cos(a), cy - 3 + .7 * r * math.sin(a)
        if abs(x - cx) < 2.6 and y < cy: continue
        s = rng.uniform(.4, 1.2)
        bloco(m, (x, y, float(altura(x, y)) + s * .2), (s * 1.3, s, s * .8), rot(rng.uniform(0, 3), rng.uniform(-.5, .5), rng.uniform(-.4, .4)))
    # fundo escuro da passagem e as folhas de pedra da Porta, entreabertas
    for lado in (-1, 1):
        for i in range(5):
            bloco(m, (cx + lado * 1.75, cy + 2.6 - lado * .0, base + .85 + i * 1.75), (2.95, .55, 1.72), rot(lado * .16))
    # a argola (aldrava): ferro, presa à folha esquerda, e outra caída na grama
    a = np.linspace(0, 2 * np.pi, 30)
    tubo(fe, np.stack([cx - 1.7 + .95 * np.cos(a), np.full(30, cy + 2.02), base + 3.6 + .95 * np.sin(a)], 1), np.full(30, .13), 8)
    bloco(fe, (cx - 1.7, cy + 2.12, base + 4.6), (.7, .35, .7))
    zc = float(altura(cx - 7.2, cy - 6.4))
    tubo(fe, np.stack([cx - 7.2 + 1.5 * np.cos(a), cy - 6.4 + 1.5 * np.sin(a), zc + .25 + .35 * np.sin(a + 1)], 1), np.full(30, .2), 8)
    # a luz que vaza pela fresta e as brasas no ar
    v = np.array([[cx - .33, cy + 2.7, base], [cx + .33, cy + 2.7, base], [cx + .33, cy + 2.7, base + 8.7], [cx - .33, cy + 2.7, base + 8.7]])
    br.add(v, [[0, 1, 2, 3]], [[[0, 0], [1, 0], [1, 1], [0, 1]]])
    for _ in range(170):
        c = np.array([cx + rng.normal(0, 2.6), cy + rng.uniform(-7, 2.4), base + abs(rng.normal(0, 3.2)) + .2]); s = rng.uniform(.018, .05)
        pts = c + s * np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1.6], [0, 0, -1.6]])
        f = [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]]
        br.add(pts, f, np.zeros((8, 3, 2)))
    return m.objeto("ruina", mp, suave=False), fe.objeto("argolas", mf), br.objeto("brasas", mb, suave=False)


def casa(mats):
    """Chalé da vila: 0 pedra, 1 reboco, 2 madeira, 3 telhado, 4 janela acesa."""
    m = Malha(); cx, cy = CASA; z = .1; R0 = rot(-.45)
    P = lambda x, y, zz: np.array([cx, cy, z + zz]) + R0 @ np.array([x, y, 0])
    W, D, H = 5.2, 6.4, 2.7
    for lado in (-1, 1):
        for i in range(6):
            bloco(m, P(lado * W / 2, -D / 2 + (i + .5) * D / 6, .35), (.62, D / 6 * .97, .9), R0, 0)
        for i in range(5):
            bloco(m, P(-W / 2 + (i + .5) * W / 5, lado * D / 2, .35), (W / 5 * .97, .62, .9), R0, 0)
    bloco(m, P(0, 0, .8 + H / 2), (W, D, H), R0, 1, chanfro=.03)
    for s in (-1, 1):                                                       # vigas
        for t in (-1, 1):
            bloco(m, P(s * W / 2, t * D / 2, .8 + H / 2), (.36, .36, H + .1), R0, 2)
        bloco(m, P(s * W / 2, 0, .8 + H), (.34, D + 1.0, .34), R0, 2); bloco(m, P(0, s * D / 2, .8 + H), (W + .9, .34, .34), R0, 2)
        for t in (-1.5, 1.5):
            bloco(m, P(s * (W / 2 + .03), t, .8 + H / 2), (.2, .24, H), R0, 2)
        # empena
        a = np.array([P(-W / 2, s * D / 2, .8 + H), P(W / 2, s * D / 2, .8 + H), P(0, s * D / 2, .8 + H + 3.1)])
        f = [[0, 1, 2]] if s < 0 else [[1, 0, 2]]
        m.add(a, f, [[[0, 0], [2, 0], [1, 1.3]]], 1)
        bloco(m, P(0, s * (D / 2 + .05), .8 + H + 1.3), (.26, .2, 2.5), R0, 2)
    inc = math.atan2(3.1, W / 2)
    for s in (-1, 1):                                                       # águas do telhado, com leve curva
        n = 7
        xs = np.linspace(0, W / 2 + .95, n); zs = .8 + H + 3.25 - xs * math.tan(inc) + .5 * (xs / xs[-1]) ** 2
        ys = np.linspace(-D / 2 - .8, D / 2 + .8, 9)
        for esp in (0, -.22):
            v = np.array([P(s * x, y, zz + esp + .05 * math.sin(y * 1.7)) for x, zz in zip(xs, zs) for y in ys])
            f, uv = [], []
            for i in range(n - 1):
                for j in range(8):
                    q = [i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j]
                    u = [[j * .25, 1 - i * .33], [(j + 1) * .25, 1 - i * .33], [(j + 1) * .25, 1 - (i + 1) * .33], [j * .25, 1 - (i + 1) * .33]]
                    if (s > 0) == (esp < 0): q, u = q[::-1], u[::-1]
                    f.append(q); uv.append(u)
            m.add(v, f, uv, 3)
        for t in (-1, 1):
            meio = P(s * (W / 4 + .4), t * (D / 2 + .82), .8 + H + 3.2 - (W / 4 + .4) * math.tan(inc) + .12)
            bloco(m, meio, (math.hypot(W / 2 + .9, 3.4), .16, .34), R0 @ rot(0, s * inc * .97), 2)
    bloco(m, P(0, 0, .8 + H + 3.28), (.32, D + 1.9, .26), R0, 2)
    for i in range(7):                                                      # chaminé
        bloco(m, P(1.5, 1.6, .8 + H + .6 + i * .55), (.95 - .02 * i, .95 - .02 * i, .54), R0 @ rot(rng.normal(0, .05)), 0)
    # porta e janelas na frente (lado -Y) e no lado +X
    bloco(m, P(-1.0, -D / 2 - .08, 1.75), (1.25, .2, 2.2), R0, 2)
    for p, t in ((P(1.15, -D / 2 - .06, 2.2), (1.15, .12, 1.1)), (P(W / 2 + .06, 0, 2.2), (.12, 1.3, 1.1)), (P(0, -D / 2 - .12, .8 + H + 1.0), (.7, .12, .8))):
        bloco(m, p, t, R0, 4, chanfro=.01)
        lado = np.array(t); e = 1 if t[0] < .2 else 0
        for s in (-1, 1):
            q = np.zeros(3); q[e] = s * (lado[e] / 2 + .05); tt = np.array([.2, .2, lado[2] + .3]); bloco(m, p + R0 @ q, tt, R0, 2)
            q = np.zeros(3); q[2] = s * (lado[2] / 2 + .05); tt = np.full(3, .2); tt[e] = lado[e] + .3; bloco(m, p + R0 @ q, tt, R0, 2)
        tt = np.full(3, .16); tt[2] = lado[2]; bloco(m, p, tt, R0, 2, chanfro=.02)
    # cerca ao longo do caminho
    ys = np.arange(-34, -8, 2.1); ant = None
    for y in ys:
        x = float(caminho_x(y)) - 3.1; zz = float(altura(x, y)); p = np.array([x, y, zz])
        bloco(m, p + [0, 0, .55], (.2, .2, 1.4), rot(rng.uniform(-.3, .3), rng.normal(0, .06), rng.normal(0, .06)), 2)
        if ant is not None:
            for h in (.5, .95):
                d = p - ant; c = (p + ant) / 2 + [0, 0, h + rng.normal(0, .04)]
                bloco(m, c, (np.linalg.norm(d) + .2, .07, .16), rot(math.atan2(d[1], d[0]), -math.asin(d[2] / np.linalg.norm(d))), 2, chanfro=.02)
        ant = p
    # lampião na beira do caminho
    x, y = float(caminho_x(-14)) + 2.9, -14.0; zz = float(altura(x, y))
    bloco(m, (x, y, zz + 1.4), (.17, .17, 3.0), rot(.2, .04), 2); bloco(m, (x - .35, y, zz + 2.8), (.9, .12, .12), None, 2)
    bloco(m, (x - .7, y, zz + 2.45), (.26, .26, .38), None, 4, chanfro=.03); bloco(m, (x - .7, y, zz + 2.7), (.38, .38, .09), None, 2)
    return m.objeto("casa", mats, suave=False), [x - .7, y, zz + 2.45]


def pedras(mat):
    m = Malha()
    for _ in range(90):
        x, y = rng.uniform(-40, 42), rng.uniform(-45, 48)
        if dist_caminho(x, y) < 2.6 or np.hypot(x - CASA[0], y - CASA[1]) < 6 or np.hypot(x - RUINA[0], y - RUINA[1]) < 9: continue
        s = rng.gamma(2, .35) + .2
        pedra(m, (x, y, float(altura(x, y)) + s * .12), (s * rng.uniform(.9, 1.5), s, s * rng.uniform(.6, 1.1)))
    for x, y, s in ((9.5, -24, 1.7), (11.6, -22.2, 1.1), (-5.2, -20, .8), (15, 24, 2.6), (-11, 30, 2.4), (-26, 22, 4.2), (31, 18, 4.6), (34, 40, 5.5), (-27, 44, 5.2)):
        pedra(m, (x, y, float(altura(x, y)) + s * .15), (s * 1.25, s, s * 1.15))
    return m.objeto("pedras", mat, suave=False)


def bola(m, centro, tam, mat=0, R=None, sub=2):
    v, f = ico(sub)
    w = v * np.array(tam)
    if R is not None: w = w @ R.T
    m.add(w + np.array(centro), f, uv_caixa(w, f, 1.0), mat)


def cone(m, base, ponta, raio, mat=0):
    tubo(m, [base, (np.array(base) * .45 + np.array(ponta) * .55), ponta], [raio, raio * .55, .004], 8, mat)


def coelho(mats):
    """Coelho Chifrudo, de frente para -Y: 0 pelo, 1 claro, 2 chifre, 3 olho."""
    m = Malha()
    bola(m, (0, .08, .24), (.17, .24, .19)); bola(m, (0, -.17, .40), (.125, .14, .125)); bola(m, (0, -.27, .36), (.06, .06, .05), 1)
    bola(m, (0, .33, .27), (.075, .075, .075), 1)
    for s in (-1, 1):
        bola(m, (s * .06, -.10, .62), (.035, .03, .16), 0, rot(0, s * .18)); bola(m, (s * .062, -.125, .62), (.02, .015, .12), 1, rot(0, s * .18))
        bola(m, (s * .12, .16, .13), (.07, .14, .12)); bola(m, (s * .11, .06, .035), (.045, .13, .035), 1); bola(m, (s * .07, -.17, .09), (.04, .05, .10))
        bola(m, (s * .085, -.255, .43), (.022, .022, .028), 3)
    cone(m, (0, -.22, .50), (0, -.36, .76), .035, 2)
    return m.objeto("coelho", mats)


def javali(mats):
    """Javali de Ferro, de frente para -Y: 0 couro, 1 placa de ferro, 2 presa, 3 olho."""
    m = Malha()
    bola(m, (0, .10, .62), (.34, .62, .36), sub=3); bola(m, (0, -.48, .62), (.25, .30, .27)); bola(m, (0, -.78, .50), (.13, .16, .12)); bola(m, (0, -.92, .50), (.09, .035, .08), 1)
    for i in range(5):
        y = -.42 + i * .24
        bloco(m, (0, y, .98 - .035 * abs(i - 1.5)), (.30, .20, .10), rot(0, 0, -.25), 1, chanfro=.03)
        cone(m, (0, y, 1.0), (0, y + .10, 1.17), .045, 1)
    for s in (-1, 1):
        for y in (-.28, .46):
            tubo(m, [(s * .20, y, .50), (s * .21, y, .22), (s * .21, y - .02, .03)], [.12, .075, .065], 8); bola(m, (s * .21, y - .03, .035), (.07, .08, .04), 1)
        tubo(m, [(s * .10, -.80, .44), (s * .19, -.92, .46), (s * .20, -.97, .60)], [.035, .028, .004], 7, 2)
        cone(m, (s * .16, -.40, .84), (s * .24, -.42, 1.0), .06); bola(m, (s * .15, -.66, .68), (.026, .026, .026), 3)
        bloco(m, (s * .33, -.05, .74), (.08, .46, .30), rot(0, s * .35), 1, chanfro=.03)
    tubo(m, [(0, .70, .70), (0, .82, .72), (0, .86, .60)], [.03, .02, .012], 6)
    return m.objeto("javali", mats)


def quadro(mats):
    """Quadro de avisos da Guilda, de frente para -Y: 0 madeira, 1 papel, 2 ferro, 3 telhado."""
    m = Malha()
    for s in (-1, 1):
        bloco(m, (s * 1.05, 0, 1.15), (.18, .18, 2.5), rot(0, s * .02), 0); bloco(m, (s * 1.05, 0, .08), (.42, .42, .22), None, 2, chanfro=.05)
    for i in range(5):
        bloco(m, (rng.normal(0, .02), .02, .78 + i * .29), (2.2, .07, .275), rot(rng.normal(0, .006)), 0, chanfro=.02)
    for x, z, l, a in ((-.66, 1.62, .42, .52), (-.08, 1.70, .36, .44), (.58, 1.58, .46, .56), (-.52, 1.02, .50, .40), (.20, 1.08, .40, .50), (.76, .98, .30, .36)):
        bloco(m, (x, -.05, z), (l, .018, a), rot(0, rng.normal(0, .05)), 1, chanfro=.004, torto=.004); bola(m, (x, -.07, z + a * .42), (.026, .026, .026), 2, sub=1)
    for s in (-1, 1):
        bloco(m, (0, s * .20, 2.52), (2.7, .52, .07), rot(0, 0, -s * .55), 3, chanfro=.02)
    bloco(m, (0, 0, 2.66), (2.8, .12, .10), None, 0, chanfro=.03)
    return m.objeto("quadro", mats, suave=False)


def oficina(mats):
    """Fornalha, bigorna no cepo e balde, de frente para -Y: 0 pedra, 1 ferro, 2 madeira, 3 brasa, 4 telhado."""
    m = Malha()
    for i in range(3):                                  # fornalha à direita
        for x, l in ((1.05, .5), (2.35, .5)):
            bloco(m, (x, .5, .24 + i * .48), (l, 1.1, .47), rot(rng.normal(0, .02)), 0)
    for i in range(3):
        bloco(m, (1.7, .98, .24 + i * .48), (.9, .3, .47), None, 0)
    bloco(m, (1.7, .5, .24), (.86, 1.0, .46), None, 0); bloco(m, (1.7, .5, 1.6), (1.9, 1.2, .34), None, 0)
    for i in range(4):
        bloco(m, (1.7, .62, 1.96 + i * .42), (1.15 - i * .12, .85 - i * .07, .41), rot(rng.normal(0, .03)), 0)
    for _ in range(16):
        bola(m, (1.7 + rng.uniform(-.36, .36), .3 + rng.uniform(-.2, .4), .50 + rng.uniform(0, .05)), np.full(3, rng.uniform(.07, .12)), 3, sub=1)
    tubo(m, [(0, 0, 0), (0, 0, .30), (0, 0, .58)], [.33, .29, .31], 12, 2); bola(m, (0, 0, .57), (.31, .31, .03), 2)     # cepo e bigorna
    bloco(m, (0, 0, .66), (.52, .30, .14), None, 1); bloco(m, (0, 0, .78), (.26, .18, .16), None, 1); bloco(m, (.03, 0, .92), (.74, .25, .16), None, 1, chanfro=.03)
    tubo(m, [(-.32, 0, .93), (-.52, 0, .95), (-.72, 0, .985)], [.095, .065, .012], 10, 1)
    tubo(m, [(-1.15, .1, 0), (-1.15, .1, .25), (-1.15, .1, .52)], [.20, .235, .26], 14, 2); bola(m, (-1.15, .1, .46), (.24, .24, .02), 1)
    for z in (.12, .42): tubo(m, np.stack([-1.15 + (.225 + z * .08) * np.cos(np.linspace(0, 6.283, 20)), .1 + (.225 + z * .08) * np.sin(np.linspace(0, 6.283, 20)), np.full(20, z)], 1), np.full(20, .018), 5, 1)
    for x in (-1.9, 2.9):                               # cobertura
        for y in (-.5, 1.3): bloco(m, (x, y, 1.45), (.16, .16, 2.95), None, 2)
    for s in (-1, 1):
        bloco(m, (.5, .4 + s * .68, 3.12), (5.5, 1.55, .08), rot(0, 0, -s * .42), 4, chanfro=.02)
    bloco(m, (.5, .4, 3.46), (5.6, .16, .14), None, 2); bloco(m, (.5, -.5, 2.88), (5.0, .14, .16), None, 2); bloco(m, (.5, 1.3, 2.88), (5.0, .14, .16), None, 2)
    return m.objeto("oficina", mats, suave=False)


# ---------------------------------------------------------------- lâminas: peças que se combinam
# Lâmina ao longo de +Z, largura em X, origem na guarda. Medidas em metros, num traço largo como o do cavaleiro.
def fio(nome, mat, perfil, grossura=.036, dorso=0.0):
    """perfil: [(z, esquerda, direita)]. Seção em losango achatado, com sulco no meio; V da textura corre pelo comprimento."""
    m = Malha(); v, uv0 = [], []
    for z, e, d in perfil:
        c, larg = (e + d) / 2 + dorso, max(d - e, .004); g = grossura * min(1, larg / .09) / 2
        anel_ = [(e, 0), (c - larg * .22, -g), (c, -g * .62), (c + larg * .22, -g), (d, 0), (c + larg * .22, g), (c, g * .62), (c - larg * .22, g)]
        v += [(x, y, z) for x, y in anel_]; uv0 += [((x - e) / larg, z) for x, _ in anel_]
    f = [[i * 8 + j, i * 8 + (j + 1) % 8, (i + 1) * 8 + (j + 1) % 8, (i + 1) * 8 + j] for i in range(len(perfil) - 1) for j in range(8)]
    f += [[3 - k for k in range(4)], [0, 7, 4, 3], [7, 6, 5, 4]]
    f = np.array(f); m.add(np.array(v), f, np.array(uv0)[f], 0)
    return m.objeto(nome, [mat], suave=False)


def laminas(aco, couro, metal, runa):
    z = np.linspace(0, 1, 15)
    afina = lambda a, k: np.where(z > a, np.sqrt(np.maximum(0, 1 - ((z - a) / (1 - a)) ** k)), 1.0)
    pares = lambda L, e, d: [(float(a) * L, float(b), float(c)) for a, b, c in zip(z, e, d)]
    reta = .062 * (1 - .22 * z) * afina(.80, 1.25)
    folha = (.048 + .034 * np.sin(np.pi * np.clip(z * 1.15 - .12, 0, 1))) * afina(.70, 1.5)
    larga = (.078 + .012 * z) * afina(.86, 1.1)
    onda = .058 * (1 - .15 * z) * afina(.82, 1.3); s_ = .016 * np.sin(z * 4 * np.pi) * (1 - z * .4)
    curva = .115 * z ** 2.1; corte = .058 * (1 - .12 * z) * afina(.74, 1.6)
    saida = [fio("lamina_reta", aco, pares(.80, -reta, reta)), fio("lamina_folha", aco, pares(.78, -folha, folha)),
             fio("lamina_larga", aco, pares(.74, -larga, larga), .042), fio("lamina_onda", aco, pares(.82, -onda + s_, onda + s_)),
             fio("lamina_curva", aco, pares(.80, -corte - curva, corte - curva))]
    a = np.linspace(-1, 1, 9)
    def guarda(nome, f):
        m = Malha(); f(m); saida.append(m.objeto(nome, [metal], suave=False))
    guarda("guarda_reta", lambda m: (bloco(m, (0, 0, 0), (.30, .062, .048), None, 0, chanfro=.012, torto=0), [bola(m, (s * .155, 0, 0), (.032, .032, .032), 0, sub=1) for s in (-1, 1)]))
    guarda("guarda_lua", lambda m: tubo(m, np.stack([a * .17, a * 0, .085 * a ** 2 - .01], 1), .030 * (1 - .62 * np.abs(a)), 8))
    guarda("guarda_asas", lambda m: ([tubo(m, [(0, 0, 0), (s * .09, 0, -.012), (s * .16, 0, .03), (s * .19, 0, .10)], [.034, .03, .022, .004], 8) for s in (-1, 1)], bola(m, (0, 0, 0), (.05, .046, .036), 0, sub=1)))
    guarda("guarda_disco", lambda m: tubo(m, [(0, 0, -.018), (0, 0, -.014), (0, 0, .014), (0, 0, .018)], [.072, .092, .092, .072], 14))
    def punho(nome, fim):
        m = Malha(); t = np.linspace(0, 1, 12)
        tubo(m, np.stack([t * 0, t * 0, -.02 - .20 * t], 1), .024 + .0045 * (np.arange(12) % 2), 9, 0); fim(m); saida.append(m.objeto(nome, [couro, metal], suave=False))
    punho("punho_bola", lambda m: bola(m, (0, 0, -.245), (.042, .042, .042), 1, sub=2))
    punho("punho_gota", lambda m: tubo(m, [(0, 0, -.215), (0, 0, -.235), (0, 0, -.265), (0, 0, -.315)], [.026, .046, .036, .003], 8, 1))
    punho("punho_argola", lambda m: tubo(m, np.stack([.042 * np.cos(np.linspace(0, 6.283, 17)), np.zeros(17), -.262 + .042 * np.sin(np.linspace(0, 6.283, 17))], 1), np.full(17, .012), 6, 1))
    # as palavras: traços retos, dos dois lados da lâmina
    for nome, tracos in (("runa_vel", [(0, 0, 0, 1), (0, 1, .5, .55), (0, .45, -.5, 0)]), ("runa_kar", [(-.35, 0, -.35, 1), (.35, 0, .35, 1), (-.35, .5, .35, .5), (0, .5, 0, .1)]),
                         ("runa_andro", [(0, 0, 0, .62), (0, .62, -.5, 1), (0, .62, 0, 1.05), (0, .62, .5, 1)])):
        m = Malha()
        for lado in (-1, 1):
            for x0, z0, x1, z1 in tracos:
                c, d = np.array([(x0 + x1) / 2, (z0 + z1) / 2]) * .06, np.array([x1 - x0, z1 - z0]) * .06
                bloco(m, (c[0], lado * .0185, c[1]), (.009, .006, float(np.hypot(*d)) + .006), rot(0, math.atan2(d[0], d[1])), 0, chanfro=.001, torto=0)
        saida.append(m.objeto(nome, [runa], suave=False))
    return saida


# ---------------------------------------------------------------- o Depósito do Rei Golem
def planta():
    """A mesma planta que o servidor usa (cardinal/masmorra.py)."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from cardinal import masmorra
    return masmorra


def masmorra(mats, mats_teto):
    """Piso, paredes e enfeites; Y = para dentro. 0 pedra, 1 ferro, 2 madeira, 3 brasa, 4 minério. O teto vai à parte: a câmera o atravessa."""
    P = planta(); m, t = Malha(), Malha()
    dentro = lambda x, y: any(a < x < c and b < y < d for a, b, c, d in P.SALAS)
    alto = lambda y: 7.5 if y > 66 else 5.2
    for a, b, c, d in P.SALAS:
        nx, ny = max(1, round((c - a) / 2)), max(1, round((d - b) / 2))
        lx, ly = (c - a) / nx, (d - b) / ny
        for i in range(nx):
            for j in range(ny):
                bloco(m, (a + (i + .5) * lx, b + (j + .5) * ly, -.2 + rng.uniform(-.012, .012)), (lx - .03, ly - .03, .4), None, 0, chanfro=.04, torto=.006)
        for j in range(round((d - b) / 4)):              # vigas do teto
            y = b + (j + .5) * (d - b) / round((d - b) / 4)
            bloco(t, ((a + c) / 2, y, alto((b + d) / 2) - .35), (c - a, .5, .5), None, 1, chanfro=.05)
        bloco(m, ((a + c) / 2, (b + d) / 2, -.5), (c - a + 2, d - b + 2, .2), None, 0, chanfro=.005, torto=0)        # nenhuma fresta deixa passar o sol
        bloco(t, ((a + c) / 2, (b + d) / 2, alto((b + d) / 2) + .2), (c - a + 2, d - b + 2, .4), None, 0, chanfro=.005, torto=0)
    # paredes: onde uma célula de dentro encosta numa de fora
    passo = 2.0
    for a, b, c, d in P.SALAS:
        for eixo, fixo, ini, fim, sinal in (("x", a, b, d, -1), ("x", c, b, d, 1), ("y", b, a, c, -1), ("y", d, a, c, 1)):
            n = max(1, round((fim - ini) / passo)); l = (fim - ini) / n
            for i in range(n):
                q = ini + (i + .5) * l; fora = fixo + sinal * .3
                px, py = (fora, q) if eixo == "x" else (q, fora)
                h = alto((b + d) / 2)
                aberto = dentro(px, py)
                z0 = 4.2 if aberto else -.6; f2 = fixo + sinal * .72
                bloco(m, ((f2, q, (z0 + h + .4) / 2) if eixo == "x" else (q, f2, (z0 + h + .4) / 2)), ((.2, l + .3, h + .4 - z0) if eixo == "x" else (l + .3, .2, h + .4 - z0)), None, 0, chanfro=.005, torto=0)
                for k in range(int(h / 1.3) + 1):
                    z = .65 + k * 1.3
                    if aberto and z < 4.2: continue     # passagem: só o que fica acima do vão
                    desl = (k % 2) * .25 * l * (0 if aberto else 1)
                    tam = (.6 + rng.uniform(0, .12), l - .02, 1.28) if eixo == "x" else (l - .02, .6 + rng.uniform(0, .12), 1.28)
                    bloco(m, (px + (0 if eixo == "x" else desl * .0), py, z), tam, None, 0, chanfro=.07, torto=.02)
    for a, b, c, d in P.SALAS:                           # quinas: fecham a fresta entre duas paredes
        h = alto((b + d) / 2)
        for x, y in ((a - .5, b - .5), (a - .5, d + .5), (c + .5, b - .5), (c + .5, d + .5)):
            if not dentro(x, y): bloco(m, (x, y, h / 2 - .1), (.98, .98, h + 1), None, 0, chanfro=.04, torto=0)
    def braseiro(x, y):
        tubo(m, [(x, y, 0), (x, y, .9)], [.09, .07], 7, 1); tubo(m, [(x, y, .85), (x, y, 1.0), (x, y, 1.2)], [.12, .30, .38], 10, 1)
        for _ in range(6): bola(m, (x + rng.uniform(-.2, .2), y + rng.uniform(-.2, .2), 1.2), np.full(3, rng.uniform(.08, .13)), 3, sub=1)
    for x, y in P.LUZES: braseiro(x, y)
    for a, b, c, d in P.ENTULHO:                         # carrinhos tombados e montes de minério
        for _ in range(13):
            r = rng.uniform(.35, .75); pedra(m, (rng.uniform(a + r, c - r), rng.uniform(b + r, d - r), r * .55 + rng.uniform(0, .5)), (r, r, r * .85), 4 if rng.random() < .45 else 0)
    for i in range(12):                                  # trilhos até o fundo da sala do minério
        bloco(m, (0, 17 + i * 1.8, .03), (1.7, .22, .07), None, 2, chanfro=.01)
    for s in (-1, 1): bloco(m, (s * .6, 27, .08), (.08, 21, .07), None, 1, chanfro=.01)
    bloco(m, (6.9, 45, .42), (1.0, 3.2, .16), None, 0); bloco(m, (6.9, 44, .18), (.7, .4, .36), None, 0); bloco(m, (6.9, 46, .18), (.7, .4, .36), None, 0)     # a mesa do turno
    for i in range(6): tubo(m, [(6.6 + .5 * (i % 2), 43.8 + i * .38, .5), (6.6 + .5 * (i % 2), 43.8 + i * .38, .66)], [.08, .07], 8, 0)
    tubo(m, [(6.8, 46.35, .5), (6.8, 46.35, .9)], [.13, .16], 9, 0)
    for k, x in enumerate((-.7, 0, .7)):                 # a escala do turno, na parede da entrada
        bloco(m, (-4.92, 2 + x, 1.9), (.12, .55, 1.6), None, 4 if k == 2 else 0, chanfro=.02)
    return m.objeto("masmorra", mats, suave=False), t.objeto("masmorra_teto", mats_teto, suave=False)




def pecas_da_masmorra(pedra_, ferro, madeira, brasa, minerio):
    def peca(nome, mats, f, **k):
        m = Malha(); f(m); return m.objeto(nome, mats, suave=False, **k)
    def porta(m):
        for i in range(3):
            for k in range(3): bloco(m, (-1.35 + i * 1.35, 0, .68 + k * 1.36), (1.33, .55, 1.34), None, 0, torto=.015)
        for z in (.9, 3.2): bloco(m, (0, -.3, z), (4.0, .1, .28), None, 1, chanfro=.02)
    def coluna(m):
        for k in range(6): bloco(m, (0, 0, .62 + k * 1.22), (1.75 - .1 * (k % 2), 1.75 - .1 * (k % 2), 1.2), rot(k * .35 + rng.normal(0, .05)), 0, chanfro=.2)
        for _ in range(16):
            a, z = rng.uniform(0, 6.283), rng.uniform(.4, 6.6); pedra(m, (.85 * math.cos(a), .85 * math.sin(a), z), np.full(3, rng.uniform(.12, .28)), 1)
    def escombro(m):
        for _ in range(26):
            a, r, l = rng.uniform(0, 6.283), rng.uniform(0, 1.5), rng.uniform(.22, .6); pedra(m, (r * math.cos(a), r * math.sin(a), l * .5), (l, l, l * .8), int(rng.random() < .3))
    def placa(m):
        bloco(m, (0, 0, .22), (1.1, 1.1, .45), None, 0); bloco(m, (0, 0, .62), (.8, .8, .45), None, 0); bloco(m, (0, -.06, 1.0), (1.0, .9, .22), rot(0, 0, .45), 0, chanfro=.05)
    def gongo(m):
        for s in (-1, 1): bloco(m, (s * 1.45, 0, 1.6), (.28, .34, 3.2), None, 1); bloco(m, (s * 1.45, 0, .12), (.6, .8, .26), None, 2)
        bloco(m, (0, 0, 3.2), (3.5, .34, .3), None, 1); bola(m, (0, 0, 1.75), (1.05, .10, 1.05), 0, sub=3); bola(m, (0, -.1, 1.75), (.34, .09, .34), 0)
        tubo(m, np.stack([1.02 * np.cos(np.linspace(0, 6.283, 25)), np.zeros(25), 1.75 + 1.02 * np.sin(np.linspace(0, 6.283, 25))], 1), np.full(25, .09), 6, 0)
        for s in (-1, 1): tubo(m, [(s * .5, 0, 3.1), (s * .5, 0, 2.65)], [.03, .03], 5, 0)
    def boca(m):
        for s in (-1, 1):
            for k in range(3): bloco(m, (s * 2.5, .5, .55 + k * 1.2), (1.5, 1.6, 1.18), rot(rng.normal(0, .04)), 0)
        bloco(m, (0, .4, 4.0), (6.8, 1.7, 1.0), rot(0, .01), 0); bloco(m, (0, .1, 4.8), (3.4, 1.2, .7), None, 0)
        for _ in range(34):                              # o morro em volta
            a = rng.uniform(0, 3.1416); r = rng.uniform(2.2, 3.4); l = rng.uniform(.9, 1.7)
            pedra(m, (r * math.cos(a), 2.4 + 1.7 * math.sin(a), rng.uniform(.2, 3.6)), (l, l, l), 0)
        bloco(m, (0, 1.9, 1.6), (3.6, .2, 3.6), None, 4, torto=0)        # escuro lá dentro
        for s in (-1, 1): bloco(m, (s * 1.62, -.1, 1.8), (.22, .22, 3.6), None, 2)
        bloco(m, (0, -.1, 3.55), (3.7, .26, .26), None, 2)
        for s in (-1, 1):
            tubo(m, [(s * 1.62, -.25, 2.5), (s * 1.62, -.5, 2.7)], [.04, .04], 5, 1); bola(m, (s * 1.62, -.5, 2.82), (.13, .13, .17), 3, sub=1)
        for i in range(6): bloco(m, (0, -2.4 + i * .75, .0), (1.7, .22, .1), None, 2, chanfro=.01)
        for s in (-1, 1): bloco(m, (s * .6, -.6, .07), (.08, 4.6, .08), None, 1, chanfro=.01)
    def golem(m):
        pedra(m, (0, .05, 1.25), (.62, .48, .62)); pedra(m, (0, -.1, 1.98), (.28, .28, .24)); bola(m, (0, -.40, 1.32), (.15, .10, .15), 2)
        for s in (-1, 1):
            bola(m, (s * .10, -.36, 2.0), (.04, .03, .04), 2, sub=1); pedra(m, (s * .74, 0, 1.62), (.30, .30, .28)); pedra(m, (s * .86, -.08, 1.12), (.20, .20, .36)); pedra(m, (s * .88, -.2, .62), (.27, .27, .25), 1)
            pedra(m, (s * .30, .05, .62), (.24, .26, .34)); pedra(m, (s * .32, -.05, .18), (.27, .34, .18))
        for _ in range(5): pedra(m, (rng.uniform(-.35, .35), .42, rng.uniform(1.1, 1.8)), np.full(3, rng.uniform(.12, .2)), 1)
    def elemental(m):
        pedra(m, (0, 0, 1.2), (.40, .36, .42)); bola(m, (0, -.05, 1.2), (.36, .37, .37), 1)
        for i in range(9):
            a = i * .698; cone(m, (.26 * math.cos(a), .26 * math.sin(a), 1.35), (.42 * math.cos(a), .42 * math.sin(a) + .12, 2.0 + .25 * (i % 3)), .10, 1)
            pedra(m, (.62 * math.cos(a), .62 * math.sin(a), .95 + .3 * (i % 2)), np.full(3, .13))
        cone(m, (0, .05, .95), (0, .1, .25), .22, 1)
        for s in (-1, 1): bola(m, (s * .13, -.37, 1.30), (.05, .03, .06), 2, sub=1)
    def rei(couraca):
        def f(m):
            pedra(m, (0, .1, 2.55), (1.25, .95, 1.15)); pedra(m, (0, -.25, 3.95), (.50, .50, .46)); bola(m, (0, -.85, 2.6), (.34, .22, .34) if couraca else (.62, .36, .62), 2)
            for s in (-1, 1):
                bola(m, (s * .19, -.72, 4.0), (.075, .05, .06), 2, sub=1); pedra(m, (s * 1.5, 0, 3.3), (.58, .58, .52)); pedra(m, (s * 1.75, -.15, 2.3), (.38, .40, .70)); pedra(m, (s * 1.80, -.4, 1.25), (.56, .56, .52), 1)
                pedra(m, (s * .62, .1, 1.25), (.48, .52, .66)); pedra(m, (s * .66, -.1, .36), (.54, .70, .36))
            for i in range(7):
                a = -2.6 + i * .34 + .52; cone(m, (.42 * math.cos(a), -.22 + .42 * math.sin(a) * -1, 4.28), (.56 * math.cos(a), -.22 + .56 * math.sin(a) * -1, 4.85 + .16 * (i % 2)), .12, 1)
            for _ in range(14): pedra(m, (rng.uniform(-.75, .75), 1.0 + rng.uniform(0, .3), rng.uniform(2.1, 3.9)), np.full(3, rng.uniform(.2, .4)), 1 if rng.random() < .5 else 0)     # a carga que ele nunca largou
            if couraca:
                for s in (-1, 1):
                    bloco(m, (s * .52, -.92, 2.75), (.86, .16, 1.15), rot(s * -.25, 0, 0), 3, chanfro=.06); bloco(m, (s * 1.55, -.1, 3.72), (1.0, 1.0, .18), rot(0, s * .35), 3, chanfro=.05)
                bloco(m, (0, -.95, 1.85), (1.3, .16, .6), None, 3, chanfro=.06)
            else:
                for _ in range(9): bola(m, (rng.uniform(-.9, .9), -.75 + rng.uniform(-.1, .2), rng.uniform(1.8, 3.4)), (.05, .05, rng.uniform(.15, .34)), 2, rot(0, rng.uniform(-1, 1)), sub=1)
        return f
    return [peca("porta_de_pedra", [pedra_, ferro], porta), peca("coluna_de_minerio", [pedra_, minerio], coluna), peca("escombro", [pedra_, minerio], escombro), peca("placa", [pedra_], placa),
            peca("gongo", [ferro, madeira, pedra_], gongo), peca("boca", [pedra_, ferro, madeira, brasa, minerio], boca), peca("golem", [pedra_, minerio, brasa], golem), peca("elemental", [minerio, brasa, pedra_], elemental),
            peca("rei_golem", [pedra_, minerio, brasa, ferro], rei(True)), peca("rei_golem_rachado", [pedra_, minerio, brasa, ferro], rei(False))]


# ---------------------------------------------------------------- o fundo da pedreira e quem pediu silêncio
ALTO_DO_FUNDO = 11.0


def salao_do_fundo(mats, mats_teto):
    """O salão que a pedreira escondia (cardinal/silencio.py manda a planta). 0 pedra clara, 1 pedra escura, 2 ferro, 3 luz fria."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from cardinal import silencio as P
    m, t = Malha(), Malha()
    dentro = lambda x, y: any(a < x < c and b < y < d for a, b, c, d in P.SALAS)
    alto = lambda y: ALTO_DO_FUNDO if y > 14 else 5.0
    for a, b, c, d in P.SALAS:
        nx, ny = max(1, round((c - a) / 2.5)), max(1, round((d - b) / 2.5)); lx, ly = (c - a) / nx, (d - b) / ny
        for i in range(nx):
            for j in range(ny): bloco(m, (a + (i + .5) * lx, b + (j + .5) * ly, -.2 + rng.uniform(-.012, .012)), (lx - .02, ly - .02, .4), None, 0 if (i + j) % 5 else 1, chanfro=.03, torto=.006)
        h = alto((b + d) / 2)
        bloco(m, ((a + c) / 2, (b + d) / 2, -.5), (c - a + 2, d - b + 2, .2), None, 1, chanfro=.005, torto=0); bloco(t, ((a + c) / 2, (b + d) / 2, h + .2), (c - a + 2, d - b + 2, .4), None, 1, chanfro=.005, torto=0)
        for eixo, fixo, ini, fim, sinal in (("x", a, b, d, -1), ("x", c, b, d, 1), ("y", b, a, c, -1), ("y", d, a, c, 1)):
            n = max(1, round((fim - ini) / 2.5)); l = (fim - ini) / n
            for i in range(n):
                q = ini + (i + .5) * l; fora = fixo + sinal * .3; px, py = (fora, q) if eixo == "x" else (q, fora); aberto = dentro(px, py)
                z0 = 4.2 if aberto else -.6; f2 = fixo + sinal * .72
                bloco(m, ((f2, q, (z0 + h + .4) / 2) if eixo == "x" else (q, f2, (z0 + h + .4) / 2)), ((.2, l + .3, h + .4 - z0) if eixo == "x" else (l + .3, .2, h + .4 - z0)), None, 1, chanfro=.005, torto=0)
                for k in range(int(h / 1.5) + 1):              # fiadas cortadas, umas mais fundas que as outras: alguém parou no meio
                    z = .75 + k * 1.5
                    if aberto and z < 4.4: continue
                    f = .55 + rng.uniform(0, .35) * (k % 2); bloco(m, (px, py, z), (f, l - .02, 1.48) if eixo == "x" else (l - .02, f, 1.48), None, 0, chanfro=.05, torto=.015)
        for x, y in ((a - .5, b - .5), (a - .5, d + .5), (c + .5, b - .5), (c + .5, d + .5)):
            if not dentro(x, y): bloco(m, (x, y, h / 2 - .1), (.98, .98, h + 1), None, 1, chanfro=.04, torto=0)
    for s in (-1, 1):                                          # duas mãos enormes, talhadas na parede do fundo, tapando a passagem
        bloco(m, (s * 3.0, 53.75, 2.6), (3.0, .7, 3.4), rot(0, s * .12), 0, chanfro=.4)
        for k in range(4):
            z = 1.5 + k * .85; tubo(m, [(s * 3.6, 53.6, z), (s * 1.7, 53.35, z + .25), (s * .25, 53.45, z + .38)], [.42, .40, .30], 8, 0)
        tubo(m, [(s * 3.2, 53.6, 4.4), (s * 2.1, 53.3, 5.2), (s * 1.2, 53.4, 5.5)], [.46, .42, .3], 8, 0)
    for x, y in P.LUZES:                                       # lampiões de mineiro que alguém cobriu com pano
        tubo(m, [(x, y, 0), (x, y, 1.5)], [.07, .05], 6, 2); bola(m, (x, y, 1.75), (.2, .2, .26), 3, sub=1); bloco(m, (x, y, 2.05), (.5, .5, .06), rot(.4), 2, chanfro=.01)
    for _ in range(46):                                        # lascas pelo chão, perto das paredes
        s, r = rng.choice((-1, 1)), rng.uniform(.12, .4); pedra(m, (s * rng.uniform(17.5, 19.4), rng.uniform(15, 53), r * .5), (r, r, r * .7), int(rng.random() < .4))
    for _ in range(26):
        a, b = rng.uniform(-18, 18), rng.uniform(16, 52); r = rng.uniform(.3, .8); cone(t, (a, b, ALTO_DO_FUNDO + .1), (a + rng.uniform(-.2, .2), b, ALTO_DO_FUNDO - rng.uniform(1.0, 3.2)), r, 0)
    return m.objeto("salao_do_fundo", mats, suave=False), t.objeto("salao_do_fundo_teto", mats_teto, suave=False)


def pecas_do_fundo(clara, suja, escura, ferro, madeira, sangue):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from cardinal import silencio as P
    def peca(nome, mats, f):
        m = Malha(); f(m); return m.objeto(nome, mats, suave=False)
    mx, my = P.MEIO_ABRIGO
    def abrigo(m):                                             # blocos que ninguém terminou de cortar
        for k, (l, z) in enumerate(((1.0, .75), (.97, 2.2), (.9, 3.5))): bloco(m, (rng.uniform(-.06, .06), 0, z), (2 * mx * l, 2 * my * l, 1.42 if k < 2 else 1.2), rot(rng.normal(0, .02)), 0, chanfro=.09)
        for i in range(5): tubo(m, [(-mx * .7 + i * .6, -my * .95, 3.0), (-mx * .7 + i * .6, -my * .95, 3.5)], [.05, .05], 5, 1)
    def corrente(m):                                           # pende do teto até a altura da mão
        for k in range(27):
            z = 1.2 + k * .36; a = np.linspace(0, 6.283, 9); r = np.stack([.12 * np.cos(a), np.zeros(9), z + .2 * np.sin(a)], 1) if k % 2 else np.stack([np.zeros(9), .12 * np.cos(a), z + .2 * np.sin(a)], 1)
            tubo(m, r, np.full(9, .035), 5, 2)
        bola(m, (0, 0, 1.0), (.2, .2, .14), 2, sub=1)
    def descida(m):                                            # o buraco que o bloco tapava: boca de pedra e degraus gastos
        for s in (-1, 1): bloco(m, (s * 1.75, 0, .12), (.7, 4.4, .5), rot(rng.normal(0, .02)), 0); bloco(m, (0, s * 2.0, .12), (4.2, .6, .5), None, 0)
        for i in range(6): bloco(m, (0, 1.5 - i * .5, -.02 - i * .03), (2.7, .48, .1), None, 0 if i < 2 else 1, chanfro=.02)
        bloco(m, (0, -.75, .0), (2.7, 1.9, .06), None, 3, chanfro=.005, torto=0)
    def bloco_da_corda(m):
        bloco(m, (0, 0, .95), (3.0, 3.6, 1.7), rot(.06), 0, chanfro=.12)
        for s in (-1, 1): tubo(m, [(s * 1.52, -1.8, 1.0), (s * 1.52, 1.8, 1.0)], [.05, .05], 5, 2)
        tubo(m, [(0, 0, 1.7), (0, 0, 6.2)], [.06, .06], 6, 2)
    def ele(fase):
        """Alto e magro, de pedra clara, como quem foi talhado de dentro de um bloco. Os dedos são compridos demais."""
        def membro(m, pts, r):                                 # cada osso reto, com uma junta de pedra em cada ponta
            for (a, b), (ra, rb) in zip(zip(pts, pts[1:]), zip(r, r[1:])):
                a, b = np.array(a, float), np.array(b, float); meio = (a + b) / 2 + np.array([0, .02, 0]); tubo(m, [a, meio], [ra * .92, (ra + rb) * .56], 10, 0); tubo(m, [meio, b], [(ra + rb) * .56, rb * .92], 10, 0)
            for q, w in zip(pts, r):
                if w > .08: pedra(m, q, np.full(3, w * 1.28), 0)
                else: bola(m, q, np.full(3, w * 1.1), 0, sub=1)
        def mao(m, c, para, abre):
            c, d = np.array(c, float), np.array(para, float)
            pedra(m, c, (.24, .20, .26), 0)
            lado = np.cross(d, (0, 1, 0)) if abs(d[1]) < .9 else np.array([1.0, 0, 0]); lado = lado / (np.linalg.norm(lado) or 1)
            for k in range(4):
                o = lado * (k - 1.5) * .12 * abre; membro(m, [c + o, c + o * 1.3 + d * .38, c + o * 1.5 + d * .72 + np.array([0, -.06, 0])], [.075, .062, .04])
        def f(m):
            joelho = fase == 2
            q = 1.35 if joelho else 2.35                       # altura do quadril
            pedra(m, (0, .05, q + 1.05), (.62, .46, .95), 0); pedra(m, (0, .10, q + .15), (.48, .40, .40), 0); pedra(m, (0, -.02, q + 1.80), (1.0, .46, .42), 0); pedra(m, (0, .18, q + 1.35), (.74, .42, .80), 0)
            for k in range(4): tubo(m, [(-.44, -.30, q + .82 + k * .24), (0, -.425, q + .76 + k * .24), (.44, -.30, q + .82 + k * .24)], [.015, .028, .015], 5, 1)       # costelas
            membro(m, [(0, 0, q + 2.0), (0, -.14, q + 2.45)], [.17, .14])
            cab = np.array([0, -.28 if fase < 3 else -.10, q + 2.85])
            pedra(m, cab, (.36, .42, .52), 0)
            if fase < 3:                                       # olhos fechados, boca que mal é um risco
                for s in (-1, 1): tubo(m, [cab + (s * .24, -.33, .06), cab + (s * .14, -.40, .02), cab + (s * .05, -.39, .06)], [.02, .03, .02], 5, 1)
                bloco(m, cab + (0, -.40, -.22), (.16, .04, .025), None, 1, chanfro=.005, torto=0)
            else:
                bola(m, cab + (0, -.30, -.24), (.17, .16, .27), 2)
                for s in (-1, 1): bola(m, cab + (s * .15, -.36, .10), (.07, .05, .05), 3, sub=1); bola(m, cab + (s * .36, .0, .0), (.07, .13, .17), 2, sub=1); tubo(m, [cab + (s * .38, 0, -.12), cab + (s * .40, -.04, -.7), cab + (s * .34, -.1, -1.2)], [.035, .03, .012], 5, 3)
            for s in (-1, 1):
                om = np.array([s * .88, -.02, q + 1.82])
                if joelho:
                    membro(m, [(s * .36, .05, 1.3), (s * .50, -.85 if s < 0 else -.2, 1.05 if s < 0 else .35), (s * .50, -.80 if s < 0 else .95, .12)], [.27, .22, .15]); pedra(m, (s * .5, -1.0 if s < 0 else 1.1, .12), (.2, .36, .13), 0)
                else:
                    membro(m, [(s * .34, .05, 2.35), (s * .46, -.18, 1.25), (s * .50, .05, .16)], [.28, .22, .15]); pedra(m, (s * .5, -.16, .13), (.21, .40, .14), 0)
                if fase == 1:                                   # as mãos nos ouvidos
                    membro(m, [om, om + (s * .70, -.30, .10), cab + (s * .58, -.04, -.22)], [.25, .18, .12]); mao(m, cab + (s * .46, -.06, -.06), (-s * .10, -.30, .80), .8)
                elif fase == 2 and s > 0:                       # um dedo diante da boca
                    membro(m, [om, om + (.28, -.55, -.62), cab + (.10, -.72, -.55)], [.25, .18, .12]); pedra(m, cab + (.04, -.68, -.40), (.17, .15, .18), 0); membro(m, [cab + (.02, -.66, -.34), cab + (0, -.60, -.10), cab + (0, -.56, .14)], [.07, .06, .035])
                elif fase == 2:                                 # a outra apoiada no chão
                    membro(m, [om, om + (-.30, -.50, -.95), (-1.1, -1.25, .34)], [.25, .18, .12]); mao(m, (-1.1, -1.25, .26), (-.1, -.9, -.12), 1.4)
                else:                                           # braços abertos, e o que ele arrancou ainda na mão
                    membro(m, [om, om + (s * .75, -.1, -.45), om + (s * 1.35, -.55, .15)], [.25, .18, .12]); mao(m, om + (s * 1.45, -.62, .25), (s * .5, -.45, .6), 1.5)
            for _ in range(12): pedra(m, (rng.uniform(-.55, .55), rng.uniform(.42, .60), q + rng.uniform(.8, 1.9)), np.full(3, rng.uniform(.16, .30)), int(rng.random() < .3))       # as costas ainda são bloco
            if fase == 3:
                for _ in range(14): a, z = rng.uniform(0, 6.283), rng.uniform(.6, 2.0); bola(m, (.50 * math.cos(a), .05 + .40 * math.sin(a), q + z), (.04, .04, rng.uniform(.12, .3)), 3, rot(0, rng.uniform(-.8, .8)), sub=1)
        return f
    return [peca("abrigo", [suja, escura], abrigo), peca("corrente_do_teto", [clara, escura, ferro], corrente), peca("descida", [suja, escura, ferro, madeira], descida), peca("bloco_da_corda", [clara, escura, ferro], bloco_da_corda),
            *(peca(f"guardiao_{k}", [clara, escura, madeira, sangue], ele(k)) for k in (1, 2, 3))]


# ---------------------------------------------------------------- a capela sem porta e o cavaleiro
CAPELA = (-20.3, -26.0, .62)                             # centro em metros do servidor; altura do piso (o terreno ali é quase plano)


def capela(mats):
    """No próprio lugar: x = leste, y = norte, z absoluto. 0 pedra, 1 madeira, 2 telhado, 3 ferro, 4 brasa. A abertura dá para o leste."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from cardinal.divida import PAREDES
    m = Malha(); cx, cy, piso = CAPELA; caixas = [(a - cx, b - cy, c - cx, d - cy) for a, b, c, d in PAREDES]
    for i in range(8):                                   # lajes do piso, sobre um alicerce fundo
        for j in range(6): bloco(m, (-3.75 + i * 1.07, -2.75 + j * 1.1, piso - .2 + rng.uniform(-.012, .012)), (1.05, 1.08, .4), None, 0, chanfro=.04, torto=.006)
    bloco(m, (0, 0, piso - .75), (9.0, 7.4, .75), None, 0, torto=0)
    for k in range(2): bloco(m, (4.65 + k * .42, 0, piso - .22 - k * .2), (.5, 2.9, .42), None, 0)
    def parede(a, b, c, d, alto):
        eixo = 0 if c - a > d - b else 1; l = (c - a, d - b)[eixo]; n = max(1, round(l / 1.05))
        for k in range(int(math.ceil(alto / .62))):
            for i in range(n + (k % 2)):
                q0, q1 = (max(0, (i - .5 * (k % 2)) / n), min(1, (i + 1 - .5 * (k % 2)) / n))
                if k * .62 > alto - .7 and rng.random() < .12: continue       # o tempo levou umas pedras
                q, t = ((q0 + q1) / 2, (q1 - q0) * l - .015)
                p = ((a + (c - a) * q, (b + d) / 2) if eixo == 0 else ((a + c) / 2, b + (d - b) * q)); e = .62 + rng.uniform(0, .07)
                bloco(m, (*p, piso - .05 + (k + .5) * .62), (t, e, .61) if eixo == 0 else (e, t, .61), None, 0, chanfro=.05, torto=.014)
    parede(*caixas[0], 3.7)
    for c in caixas[1:3]: parede(*c, 3.1)
    for c in caixas[3:5]: parede(*c, 3.7)
    bloco(m, (4.0, 0, piso + 3.35), (.85, 3.5, .62), None, 0)                 # verga: nunca houve folha aqui
    for x in (-4.0, 4.0):                                # empenas
        for k in range(4): bloco(m, (x, 0, piso + 3.95 + k * .5), (.66, 5.6 - k * 1.6, .5), None, 0, chanfro=.06)
    tubo(m, [(-4.4, 0, piso + 5.75), (4.4, 0, piso + 5.75)], [.11, .11], 8, 1)
    for i in range(7):
        x = -3.6 + i * 1.2
        for s in (-1, 1): tubo(m, [(x, 0, piso + 5.7), (x, s * 3.75, piso + 3.0)], [.07, .07], 6, 1)
    for i in range(8):                                   # telhado de tábuas, com um rombo sobre o altar
        for s in (-1, 1):
            for k in range(6):
                if i in (1, 2) and s == 1 and k in (0, 1, 2) or rng.random() < .05: continue
                f = (k + .5) / 6; bloco(m, (-4.0 + i * 1.14, s * 3.95 * f, piso + 5.86 - 2.85 * f), (1.13, .86, .06), rot(0, 0, -s * .625), 2, chanfro=.015, torto=.01)
    bloco(m, (-2.65, 0, piso + .5), (.8, 1.7, 1.0), None, 0); bloco(m, (-2.65, 0, piso + 1.08), (1.02, 1.95, .2), None, 0)       # altar, sem santo
    for y, h in ((-.7, .16), (-.52, .10), (.6, .20), (.78, .12)):
        tubo(m, [(-2.65, y, piso + 1.17), (-2.65, y, piso + 1.17 + h)], [.035, .032], 7, 3); bola(m, (-2.65, y, piso + 1.2 + h), (.014, .014, .032), 4, sub=1)
    for y in (-1.9, 1.9):                                # bancos: um de pé, um caído
        bloco(m, (1.9, y, piso + (.45 if y < 0 else .22)), (.42, 1.7, .08), rot(0, 0 if y < 0 else 1.2), 1, chanfro=.02)
        if y < 0:
            for s in (-.65, .65): bloco(m, (1.9, y + s, piso + .2), (.34, .08, .42), None, 1, chanfro=.01)
    for s in (-1, 1): bola(m, (-1.1 + .12, s * .17, piso + .004), (.16, .09, .012), 3, sub=1)        # duas marcas de joelho
    for f in range(3):                                   # fileiras de riscos na parede norte
        for i in range(26):
            if rng.random() < .96: bloco(m, (.3 + i * .062, 2.86, piso + 1.25 + f * .22), (.012, .05, .13 if i < 25 else .2), rot(0, rng.normal(0, .05)), 3, chanfro=.002, torto=.001)
    return m.objeto("capela", mats, suave=False)


def vestido(m, aneis, mat, lados=18):
    """Anéis elípticos empilhados: (centro, raio para o lado, raio para a frente, vetor do lado, vetor da frente)."""
    a = np.linspace(0, 2 * np.pi, lados, endpoint=False); v = []
    for c, rx, ry, ex, ey in aneis: v.append(np.array(c) + np.cos(a)[:, None] * rx * np.array(ex) + np.sin(a)[:, None] * ry * np.array(ey))
    n = len(aneis); v = np.concatenate(v); f, uv = [], []
    for i in range(n - 1):
        for j in range(lados):
            k = (j + 1) % lados; f.append((i * lados + j, i * lados + k, (i + 1) * lados + k, (i + 1) * lados + j))
            uv.append([(j / 6, i / 3), ((j + 1) / 6, i / 3), ((j + 1) / 6, (i + 1) / 3), (j / 6, (i + 1) / 3)])
    m.add(v, f, uv, mat)


def cavaleiro_da_divida(mats):
    """Um homem de proporção real (sete cabeças e meia), de frente para -Y, em cinco poses da mesma armadura.
    0 aço, 1 manto, 2 pele, 3 couro, 4 cabelo, 5 fio da espada."""
    J = {
        "de_pe": dict(bacia=(0, 0, .98), peito=(0, 0, 1.36), pescoco=(0, -.01, 1.55), cabeca=(0, -.035, 1.69), ombro=(.205, .01, 1.46), cotovelo=((-.27, .04, 1.17), (.27, .04, 1.17)),
                      mao=((-.27, -.09, .93), (.27, -.09, .93)), quadril=(.10, 0, .93), joelho=((-.12, -.03, .50), (.12, -.03, .50)), pe=((-.13, .02, .08), (.14, .02, .08)), espada=((.27, -.09, .95), (.05, .42, -.9)), elmo=True),
        "espada": dict(bacia=(0, 0, .98), peito=(0, -.01, 1.36), pescoco=(0, -.03, 1.55), cabeca=(0, -.07, 1.68), ombro=(.20, -.01, 1.45), cotovelo=((-.30, -.08, 1.20), (.30, -.08, 1.20)),
                       mao=((-.035, -.33, 1.10), (.035, -.33, 1.05)), quadril=(.10, 0, .93), joelho=((-.15, -.03, .50), (.15, -.03, .50)), pe=((-.19, .02, .08), (.19, .02, .08)), espada=((0, -.34, 1.12), (0, -.01, -1)), elmo=True),
        "golpe": dict(bacia=(0, .02, .95), peito=(0, .05, 1.33), pescoco=(0, .02, 1.52), cabeca=(0, -.03, 1.66), ombro=(.20, .05, 1.47), cotovelo=((-.25, -.14, 1.70), (.25, -.10, 1.72)),
                      mao=((-.05, .06, 1.96), (.05, .10, 2.0)), quadril=(.10, .02, .91), joelho=((-.15, -.24, .50), (.16, .12, .49)), pe=((-.16, -.26, .08), (.19, .34, .08)), espada=((0, .06, 1.97), (0, .62, .55)), elmo=True),
        "luta": dict(bacia=(0, .03, .92), peito=(.02, -.02, 1.29), pescoco=(.02, -.07, 1.48), cabeca=(.02, -.12, 1.61), ombro=(.20, -.01, 1.40), cotovelo=((-.27, -.14, 1.13), (.29, -.06, 1.12)),
                     mao=((.04, -.37, 1.14), (.12, -.32, 1.06)), quadril=(.10, .03, .88), joelho=((-.16, -.27, .50), (.19, .10, .48)), pe=((-.17, -.28, .08), (.23, .36, .08)), espada=((.10, -.33, 1.09), (-.18, -.55, .82)), elmo=True),
        "ajoelhado": dict(bacia=(0, .13, .47), peito=(0, -.06, .80), pescoco=(0, -.18, .95), cabeca=(0, -.30, .99), ombro=(.20, -.09, .88), cotovelo=((-.27, -.13, .60), (.27, -.13, .60)),
                          mao=((-.15, -.26, .36), (.15, -.26, .36)), quadril=(.11, .10, .43), joelho=((-.16, -.28, .10), (.16, -.28, .10)), pe=((-.15, .20, .08), (.15, .20, .08)), espada=((-.52, -.66, .035), (1, .03, 0)), elmo=False)}
    U = lambda v: np.array(v, float) / max(1e-9, np.linalg.norm(v))
    def membro(m, a, b, perfil, mat=0, lados=14):
        a, b = np.array(a, float), np.array(b, float); tubo(m, [a + (b - a) * t for t, _ in perfil], [r for _, r in perfil], lados, mat)
    def corpo(nome, j):
        m = Malha(); B, P, N, C = (np.array(j[k], float) for k in ("bacia", "peito", "pescoco", "cabeca")); ex = np.array([1., 0, 0])
        def anel_(t, rx, ry, de=B, ate=N):
            c = de + (ate - de) * t; f = U(np.cross(U(ate - de), ex)); return (c, rx, ry, ex, f)
        vestido(m, [anel_(t, rx, ry) for t, rx, ry in ((-.12, .05, .04), (-.10, .165, .12), (.04, .168, .122), (.22, .142, .105), (.36, .150, .112), (.55, .185, .135), (.72, .196, .138), (.85, .165, .115), (.95, .085, .075), (1.0, .065, .065))], 0)       # couraça
        vestido(m, [anel_(t, rx, ry) for t, rx, ry in ((.17, .150, .113), (.20, .156, .118), (.25, .156, .118), (.28, .150, .113))], 3)        # cinto
        for k in range(3):                               # escarcela: três lâminas que se sobrepõem
            vestido(m, [anel_(t, rx, ry) for t, rx, ry in ((.10 - k * .07, .168 + k * .006, .124 + k * .006), (.03 - k * .07, .182 + k * .008, .136 + k * .008))], 0)
        vestido(m, [anel_(t, rx, ry) for t, rx, ry in ((.88, .12, .10), (.94, .115, .10), (1.04, .078, .078), (1.07, .080, .080))], 0)          # gorjal
        membro(m, P + (N - P) * .8, C, ((0, .052), (1, .050)), 2)
        up = U(C - N) * .5 + np.array([0, 0, .5]); up = U(up); fr = U(np.cross(up, ex)); fr = fr if fr[1] < 0 else -fr
        R = np.stack([ex, -fr, up], 1)
        if j["elmo"]:
            vestido(m, [(C + up * h, rx, ry, ex, fr) for h, rx, ry in ((-.125, .078, .095), (-.09, .088, .108), (0, .094, .115), (.06, .092, .112), (.11, .072, .088), (.14, .036, .044), (.15, .002, .002))], 0)
            bloco(m, C + fr * .114 + up * .022, (.135, .02, .014), R, 4, chanfro=.003, torto=0); bloco(m, C + fr * .117 - up * .05, (.014, .02, .10), R, 0, chanfro=.003, torto=0)
            for i in range(4):
                for s in (-1, 1): bloco(m, C + fr * .100 - up * (.04 + i * .02) + ex * s * .035, (.03, .02, .005), R, 4, chanfro=.001, torto=0)
        else:
            bola(m, C + up * .012, (.076, .094, .112), 2, R, sub=3); bola(m, C - up * .07 + fr * .030, (.052, .052, .048), 2, R); bola(m, C + fr * .096 - up * .008, (.012, .018, .026), 2, R, sub=1)
            bola(m, C + up * .040 - fr * .018, (.084, .094, .098), 4, R, sub=3); bola(m, C - up * .085 + fr * .040, (.050, .044, .040), 4, R)        # cabelo grisalho e barba curta; a nuca fica à mostra
            for s in (-1, 1): bola(m, C + ex * s * .077 - up * .005, (.010, .018, .028), 2, R, sub=1); bola(m, C + fr * .086 + up * .016 + ex * s * .030, (.010, .007, .006), 4, R, sub=1)
        for i, s in enumerate((-1, 1)):
            O = np.array(j["ombro"]) * (s, 1, 1); E_, M_ = np.array(j["cotovelo"][i]), np.array(j["mao"][i]); Q, G, F_ = np.array(j["quadril"]) * (s, 1, 1), np.array(j["joelho"][i]), np.array(j["pe"][i])
            for k in range(3):                           # ombreira em três lâminas
                c = O + (E_ - O) * (.02 + k * .13) + np.array([s * .012, 0, .022 - k * .006]); bola(m, c, (.088 - k * .008, .094 - k * .007, .060), 0, rot(0, s * .5), sub=3)
            membro(m, O, E_, ((0, .062), (.3, .060), (.7, .052), (1, .047))); bola(m, E_, (.058, .058, .058), 0)
            membro(m, E_, M_, ((0, .046), (.12, .056), (.4, .054), (.8, .040), (.86, .050), (1.0, .046))); d = U(M_ - E_); bola(m, M_ + d * .035, (.040, .046, .050), 3)
            membro(m, Q, G, ((0, .088), (.25, .090), (.7, .070), (1, .060))); bola(m, G, (.066, .070, .072), 0); fj = np.array([0, -1., 0]); cone(m, G + fj * .05, G + fj * .095, .035, 0)
            T = F_ + np.array([0, 0, .03]); membro(m, G, T, ((0, .058), (.15, .066), (.45, .064), (.85, .044), (1, .048)))
            if nome == "ajoelhado": membro(m, F_, F_ + (0, .17, -.02), ((0, .046), (.6, .042), (1, .018)), 0)
            else: membro(m, F_ + (0, .06, -.02), F_ + (s * .02, -.20, -.045), ((0, .040), (.3, .052), (.7, .046), (1, .014)), 0)
        # manto gasto, preso nos ombros
        O = np.array(j["ombro"]); chao = .04 if nome != "ajoelhado" else .03; nu, nv = 17, 12; v = []
        for q in range(nv):
            t = q / (nv - 1)
            for p_ in range(nu):
                u = p_ / (nu - 1) * 2 - 1; topo = np.array([u * .19, O[1] + .085 - .05 * u * u, O[2] + .02])
                cai = np.array([u * (.27 + .05 * math.sin(p_ * 2.1)), B[1] + (.24 if nome != "ajoelhado" else .52) - .10 * u * u + .035 * math.cos(p_ * 1.7), chao + (.06 * abs(math.sin(p_ * 3.3)))])
                k = t ** (1.15 if nome != "ajoelhado" else .8); b = topo * (1 - k) + cai * k; b[1] += .05 * math.sin(math.pi * t) + .018 * math.sin(p_ * 1.9 + t * 3) * t; v.append(b)
        v = np.array(v); f = [(q * nu + p_, q * nu + p_ + 1, (q + 1) * nu + p_ + 1, (q + 1) * nu + p_) for q in range(nv - 1) for p_ in range(nu - 1)]
        uv = [[(a % nu / 8, a // nu / 6) for a in g] for g in f]; m.add(v, f, uv, 1); m.add(v + (0, .012, 0), [g[::-1] for g in f], uv, 1)
        # espada de duas mãos, sem enfeite
        h, d = np.array(j["espada"][0], float), U(j["espada"][1]); lado = U(np.cross(d, (0, 1, 0) if abs(d[1]) < .8 else (1, 0, 0))); chato = U(np.cross(d, lado)); R = np.stack([lado, chato, d], 1)
        comp = min(1.02, (h[2] - .03) / -d[2] - .17) if d[2] < -.5 else 1.02
        tubo(m, [h - d * .14, h, h + d * .14], [.016, .018, .016], 9, 3); bola(m, h - d * .165, (.030, .030, .030), 0); bloco(m, h + d * .155, (.27, .032, .030), R, 0, chanfro=.008, torto=0)
        for (t0, l0), (t1, l1) in (((.17, .054), (.17 + comp * .9, .038)), ((.17 + comp * .9, .038), (.17 + comp, .002))):
            w = [h + d * t + lado * s * l / 2 for t, l in ((t0, l0), (t1, l1)) for s in (-1, 1)] + [h + d * t + chato * s * .007 * (1 if l > .01 else .1) for t, l in ((t0, l0), (t1, l1)) for s in (-1, 1)]
            f = [(0, 2, 6, 4), (4, 6, 3, 1), (1, 3, 7, 5), (5, 7, 2, 0)]; w = np.array(w); m.add(w, f, uv_caixa(w, np.array(f), 1.0), 5)
        return m.objeto("cavaleiro_" + nome, mats)
    return [corpo(n, j) for n, j in J.items()]


def armadura(mats):
    """Peças rígidas para o esqueleto humano do Unreal, uma por osso. Cada uma nasce no seu próprio eixo: +Z vai de uma junta à outra,
    -Y é a frente (nos braços, o lado de fora). O jogo mede o corpo e as encaixa. 0 aço, 1 manto, 2 malha, 3 couro, 4 escuro, 5 latão."""
    ex, ey = np.array([1., 0, 0]), np.array([0, 1., 0]); pecas = []
    def oco(m, aneis, mat=0, lados=26, cy=0.0):           # (z, meia largura, meia profundidade[, desvio para a frente])
        vestido(m, [(np.array([0, cy - (a[3] if len(a) > 3 else 0), a[0]]), a[1], a[2], ex, ey) for a in aneis], mat, lados)
    def friso(m, z, rx, ry, r=.0055, mat=5, cy=0.0, a0=0, a1=6.2832):
        a = np.linspace(a0, a1, 33); tubo(m, np.stack([rx * np.cos(a), cy + ry * np.sin(a), np.full(33, z)], 1), np.full(33, r), 6, mat)
    def rebites(m, z, rx, ry, n, cy=0.0):
        for i in range(n): a = i * 6.2832 / n; bola(m, (rx * math.cos(a), cy + ry * math.sin(a), z), (.0055, .0055, .0055), 5, sub=1)
    def peca(nome, f):
        m = Malha(); f(m); pecas.append(m.objeto(nome, mats))
    def couraca(m):
        oco(m, [(.10, .140, .108, .004), (.12, .152, .120, .006), (.20, .156, .126, .010), (.29, .178, .146, .014), (.36, .192, .158, .014), (.42, .192, .154, .009), (.475, .170, .132, .002), (.515, .128, .104), (.54, .092, .088)])
        tubo(m, [(0, -.128, .13), (0, -.146, .21), (0, -.169, .31), (0, -.176, .37), (0, -.163, .44), (0, -.128, .49)], [.004, .010, .012, .012, .009, .003], 8, 0)       # quilha do peito
        for s in (-1, 1): tubo(m, [(s * .05, -.152, .24), (s * .115, -.142, .33), (s * .152, -.102, .42)], [.003, .006, .003], 6, 0)
        oco(m, [(.50, .108, .100), (.535, .098, .096), (.585, .080, .084, .004), (.615, .076, .082, .006), (.62, .082, .088, .006), (.625, .076, .082, .006)]); friso(m, .62, .083, .089, .005, cy=-.006)
        oco(m, [(.585, .068, .072), (.67, .062, .066, .004)], 2)                  # malha no pescoço
        friso(m, .125, .154, .122, cy=-.006); rebites(m, .145, .155, .123, 16, -.007)
        for s in (-1, 1): tubo(m, [(s * .118, -.112, .455), (s * .128, -.02, .515), (s * .118, .085, .465)], [.013, .015, .013], 7, 3)     # correias dos ombros
    def cinto(m):
        oco(m, [(-.10, .150, .120), (-.02, .172, .138), (.06, .166, .134), (.12, .146, .114)], 2)
        for k in range(3): z = .088 - k * .050; oco(m, [(z + .030, .158 + k * .009, .126 + k * .009), (z, .172 + k * .010, .140 + k * .010), (z - .030, .180 + k * .010, .148 + k * .010)]); friso(m, z - .030, .180 + k * .010, .148 + k * .010, .0038)
        oco(m, [(.106, .158, .126), (.110, .164, .132), (.134, .162, .130), (.138, .156, .124)], 3); bloco(m, (0, -.136, .122), (.052, .016, .040), None, 5, chanfro=.006, torto=0); bloco(m, (0, -.144, .122), (.028, .012, .020), None, 4, chanfro=.003, torto=0)
        bloco(m, (.060, -.150, .02), (.060, .035, .085), rot(0, .1), 3, chanfro=.012, torto=0)
    def elmo(m):
        oco(m, [(-.045, .070, .082), (-.035, .084, .104), (.02, .094, .118), (.09, .100, .126), (.15, .095, .121), (.195, .076, .100), (.225, .046, .064), (.238, .016, .024), (.240, .001, .002)], 0, 30, -.022)
        tubo(m, [(0, -.135, .155), (0, -.100, .222), (0, -.022, .252), (0, .060, .222), (0, .098, .14)], [.004, .010, .013, .010, .004], 8, 0)        # crista
        for s in (-1, 1):
            a = np.linspace(.16, .98, 9) * s - 1.5708; tubo(m, np.stack([.1015 * np.cos(a), -.022 + .1275 * np.sin(a), .112 - .010 * np.abs(a + 1.5708)], 1), np.full(9, .0062), 6, 4)      # fenda dos olhos
            a = np.linspace(.10, 1.15, 9) * s - 1.5708
            for z, r in ((.128, .0062), (.094, .0055)): tubo(m, np.stack([.1035 * np.cos(a), -.022 + .1300 * np.sin(a), z - .010 * np.abs(a + 1.5708)], 1), np.full(9, r), 6, 0)
            for i in range(5):
                for j in range(2): q = s * (.22 + j * .20) - 1.5708; bola(m, (.0975 * math.cos(q), -.022 + .1225 * math.sin(q), .062 - i * .018), (.0060, .0060, .0040), 4, sub=1)       # respiros
            bola(m, (s * .101, -.018, .105), (.012, .017, .017), 5, sub=2)
        tubo(m, [(0, -.151, .128), (0, -.157, .085), (0, -.142, .02), (0, -.118, -.035)], [.008, .010, .008, .004], 8, 0); friso(m, -.036, .085, .105, .005, cy=-.022)
    def ombreira(m):                                       # frente = para fora e para cima
        for k in range(4):
            z, r = -.030 + k * .042, .094 - k * .0085; a = np.linspace(-2.75, -.39, 13); n_ = 5; v = []
            for i in range(n_):
                t = i / (n_ - 1); rr = r * (math.sin(.45 + t * 1.15) if k == 0 else .95 + .07 * t); zz = z + (t - .35) * (.085 if k == 0 else .056); v += [(rr * 1.02 * math.cos(q), rr * math.sin(q) - .004, zz) for q in a]
            v = np.array(v); f = np.array([(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(n_ - 1) for j in range(12)]); u = np.array([[(q % 13 / 6, q // 13 / 4) for q in g] for g in f])
            m.add(v, f, u, 0); m.add(v * (.955, .955, 1), f[:, ::-1], u[:, ::-1], 4); tubo(m, v[-13:], np.full(13, .0045), 6, 5 if k in (0, 3) else 0)
    def braco(m):
        oco(m, [(.04, .052, .052), (.278, .046, .046)], 2, 18); oco(m, [(.095, .060, .060), (.10, .064, .064), (.17, .063, .063), (.215, .056, .056), (.22, .052, .052)], 0, 20); friso(m, .100, .064, .064, .004); friso(m, .216, .056, .056, .004)
    def antebraco(m):
        bola(m, (0, 0, .0), (.054, .054, .054), 2); bola(m, (0, -.012, 0), (.060, .058, .058), 0, sub=3); cone(m, (0, -.060, 0), (0, -.092, -.006), .020, 0)
        oco(m, [(.02, .046, .046), (.26, .034, .034)], 2, 18); oco(m, [(.055, .052, .052), (.06, .057, .057), (.11, .058, .058), (.19, .047, .047), (.225, .043, .043), (.23, .039, .039)], 0, 20); friso(m, .060, .057, .057, .004); friso(m, .226, .043, .043, .004)
        for z in (.10, .18): friso(m, z, .058 - (z - .1) * .12, .058 - (z - .1) * .12, .006, 3)
    def manopla(m):
        oco(m, [(-.045, .060, .060), (-.02, .050, .050), (.012, .043, .038)], 0, 20); friso(m, -.045, .060, .060, .0042)
        for k in range(3): bloco(m, (0, -.022 - .001 * k, .022 + k * .026), (.082 - k * .003, .020, .030), rot(0, 0, .06), 0, chanfro=.008, torto=0)
        bloco(m, (0, -.004, .045), (.078, .026, .088), None, 3, chanfro=.012, torto=0)
    def coxa(m):
        oco(m, [(.0, .088, .092), (.12, .090, .094), (.30, .076, .080), (.43, .062, .066)], 2, 20)
        oco(m, [(.105, .098, .102), (.11, .103, .107), (.20, .098, .103), (.32, .082, .087), (.375, .075, .080), (.38, .070, .075)], 0, 22); friso(m, .110, .103, .107, .0045); friso(m, .376, .075, .080, .0045)
        for k in range(3): bloco(m, (0, -.112 + k * .003, -.005 + k * .045), (.150 - k * .012, .016, .060), rot(0, 0, -.06), 0, chanfro=.010, torto=0)     # escarcelas, presas à coxa
        tubo(m, [(-.06, -.085, .22), (0, -.108, .22), (.06, -.085, .22)], [.004, .008, .004], 6, 0)
    def greva(m):
        bola(m, (0, 0, 0), (.064, .066, .064), 2); bola(m, (0, -.016, -.002), (.070, .066, .072), 0, sub=3); cone(m, (0, -.074, 0), (0, -.104, .004), .022, 0)
        for s in (-1, 1): bola(m, (s * .066, .004, 0), (.014, .034, .040), 0, sub=2)
        for z, r in ((.062, .064), (-.058, .068)): oco(m, [(z - .018, r, r), (z, r + .005, r + .005), (z + .018, r, r)], 0, 20)
        oco(m, [(.05, .056, .058, -.006), (.41, .038, .040)], 2, 18); oco(m, [(.085, .060, .062, -.004), (.09, .065, .068, -.004), (.15, .068, .072, -.008), (.26, .055, .059, -.004), (.36, .046, .050), (.395, .049, .054), (.40, .045, .050)], 0, 22); friso(m, .090, .065, .068, .0042, cy=.004); friso(m, .396, .049, .054, .0042)
        tubo(m, [(0, -.066, .10), (0, -.068, .2), (0, -.056, .34)], [.003, .007, .003], 6, 0)
    def sapato(m):                                         # origem no tornozelo, z para cima, chão em -.082
        oco(m, [(-.04, .046, .050), (.0, .044, .048), (.05, .046, .050)], 0, 18)
        for k in range(6): t = k / 5; bola(m, (0, -.010 - t * .165, -.046 - t * .012), (.050 - .012 * t, .046, .034 - .012 * t), 0, sub=2)
        bola(m, (0, .035, -.050), (.040, .040, .032), 0, sub=2); bloco(m, (0, -.075, -.074), (.086, .265, .016), None, 3, chanfro=.007, torto=0)
    def capa(m):                                           # origem entre os ombros, z para cima; o jogo a balança pela gola
        nu, nv = 21, 15; v = []
        for q in range(nv):
            t = q / (nv - 1)
            for p_ in range(nu): u = p_ / (nu - 1) * 2 - 1; v.append((u * (.175 + .10 * t), .178 - .060 * u * u + .06 * t ** 1.2 + .020 * t * math.sin(p_ * 1.55 + t), .035 - .045 * u * u - 1.17 * t + .03 * t * abs(math.sin(p_ * 2.3))))
        v = np.array(v); f = np.array([(q * nu + p_, q * nu + p_ + 1, (q + 1) * nu + p_ + 1, (q + 1) * nu + p_) for q in range(nv - 1) for p_ in range(nu - 1)]); u = np.array([[(a % nu / 8, a // nu / 6) for a in g] for g in f])
        m.add(v, f, u, 1); m.add(v + (0, -.010, 0), f[:, ::-1], u[:, ::-1], 1)
        for s in (-1, 1): bola(m, (s * .150, .105, .010), (.020, .014, .020), 5, sub=2)
    for n, f in (("ar_couraca", couraca), ("ar_cinto", cinto), ("ar_elmo", elmo), ("ar_ombreira", ombreira), ("ar_braco", braco), ("ar_antebraco", antebraco), ("ar_manopla", manopla), ("ar_coxa", coxa), ("ar_greva", greva), ("ar_sapato", sapato), ("ar_capa", capa)): peca(n, f)
    return pecas


# junta de origem, junta de destino (ou eixo fixo) e comprimento com que a peça foi modelada. A mesma tabela está em Figura.cpp
ENCAIXES = (("ar_couraca", "pelvis", "neck_01", .570), ("ar_cinto", "pelvis", "neck_01", .570), ("ar_elmo", "head", "+Z", 1), ("ar_ombreira", "upperarm", "lowerarm", .278), ("ar_braco", "upperarm", "lowerarm", .278),
            ("ar_antebraco", "lowerarm", "hand", .272), ("ar_manopla", "hand", "middle_01", .095), ("ar_coxa", "thigh", "calf", .433), ("ar_greva", "calf", "foot", .423), ("ar_sapato", "foot", "+Z", 1), ("ar_capa", "spine_05", "+Z", 1))


def anel(mat):
    m = Malha(); a = np.linspace(0, 2 * np.pi, 49)
    tubo(m, np.stack([1.05 * np.cos(a), 1.05 * np.sin(a), np.full(49, .07)], 1), np.full(49, .035), 6)
    return m.objeto("anel", mat)


# ---------------------------------------------------------------- tudo junto
def material(nome, emissivo=None, rug=.85, translucido=False):
    m = bpy.data.materials.new(nome); m.use_nodes = True; nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rug; b.inputs["Specular IOR Level"].default_value = .25
    if emissivo:
        b.inputs["Base Color"].default_value = (*emissivo[:3], 1); b.inputs["Emission Color"].default_value = (*emissivo[:3], 1); b.inputs["Emission Strength"].default_value = emissivo[3]
    else:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(str(arquivo_textura(nome)))
        nt.links.new(t.outputs[0], b.inputs["Base Color"])
        if translucido:
            b.inputs["Subsurface Weight"].default_value = 0
            tr, mx = nt.nodes.new("ShaderNodeBsdfTranslucent"), nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = .4
            nt.links.new(t.outputs[0], tr.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


def principal():
    (SAIDA / "Texturas").mkdir(parents=True, exist_ok=True); (SAIDA / "Modelos").mkdir(exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "--sem-texturas" not in sys.argv:
        texturas()
    M = {n: material(n, translucido=n in ("folhas", "capim")) for n in ("terreno", "pedra", "madeira", "casca", "telhado", "reboco", "ferro", "folhas", "capim", "flores")}
    M["janela"] = material("janela", (1, .55, .18, 6)); M["brasa"] = material("brasa", (1, .28, .05, 14))
    objs = [terreno([M["terreno"]]), *arvores([M["casca"]], [M["folhas"]]), *capim([M["capim"]], [M["flores"]]),
            *ruina([M["pedra"]], [M["ferro"]], [M["brasa"]]), pedras([M["pedra"]])]
    c, lampiao = casa([M["pedra"], M["reboco"], M["madeira"], M["telhado"], M["janela"]]); objs.append(c)
    k = Malha(); bloco(k, (30, 7, 2), (1, 1, 1), torto=0); marca = k.objeto("marcador", [M["pedra"]]); objs.append(marca)
    cor_lisa = lambda n, *c: (M.setdefault(n, material(n, (*c, 0))), LISAS.__setitem__(n, list(c)))[0]
    LISAS, LUZES = {}, {}
    luz_lisa = lambda n, *c: (M.setdefault(n, material(n, c)), LUZES.__setitem__(n, list(c)))[0]
    soltos = [coelho([cor_lisa("pelo", .42, .30, .19), cor_lisa("pelo_claro", .80, .70, .56), cor_lisa("chifre", .85, .74, .48), cor_lisa("olho", .015, .012, .012)]),
              javali([cor_lisa("couro", .17, .10, .07), M["ferro"], M["chifre"], cor_lisa("olho_rubro", .8, .06, .02)]), anel([material("anel_de_alvo", (1, .7, .2, 8))]),
              quadro([M["madeira"], cor_lisa("papel", .86, .77, .58), M["ferro"], M["telhado"]]), oficina([M["pedra"], M["ferro"], M["madeira"], M["brasa"], M["telhado"]]),
              *laminas(material("lamina", (.55, .57, .62, 0), .3), cor_lisa("couro_do_punho", .075, .032, .018), material("guarnicao", (.5, .33, .1, 0), .35), material("runa", (.4, .7, 1, 9))),
              *masmorra([M["pedra"], M["ferro"], M["madeira"], M["brasa"], cor_lisa("minerio", .045, .11, .15)], [M["pedra"], M["madeira"]]),
              *pecas_da_masmorra(M["pedra"], M["ferro"], M["madeira"], luz_lisa("nucleo", 1, .30, .05, 3.5), M["minerio"]),
              capela([M["pedra"], M["madeira"], M["telhado"], M["ferro"], M["brasa"]]),
              *cavaleiro_da_divida([cor_lisa("aco_gasto", .115, .118, .125), cor_lisa("manto", .085, .020, .018), cor_lisa("pele", .42, .25, .18), M["couro_do_punho"] if "couro_do_punho" in M else cor_lisa("couro_do_punho", .075, .032, .018),
                                    cor_lisa("grisalho", .10, .092, .085), cor_lisa("fio", .42, .43, .45)]),
              *armadura([M["aco_gasto"], M["manto"], cor_lisa("malha_de_aco", .035, .035, .040), M["couro_do_punho"], cor_lisa("escuro", .008, .008, .010), cor_lisa("latao", .34, .21, .07)]),
              *salao_do_fundo([cor_lisa("calcario_sujo", .20, .195, .185), cor_lisa("pedra_funda", .075, .085, .10), M["ferro"], luz_lisa("luz_fria", .35, .65, 1, 4.0)], [M["calcario_sujo"], cor_lisa("pedra_funda", .075, .085, .10)]),
              *pecas_do_fundo(cor_lisa("calcario", .56, .55, .50), M["calcario_sujo"], M["pedra_funda"], M["ferro"], cor_lisa("breu", .006, .006, .008), luz_lisa("ferida", 1, .16, .05, 5.0))]
    objs += soltos
    info = {}
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(SAIDA / "Modelos" / f"{o.name}.fbx"), use_selection=True, object_types={"MESH"},
                                 mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        info[o.name] = {"triangulos": sum(len(p.vertices) - 2 for p in o.data.polygons), "materiais": [m.name for m in o.data.materials]}
    cena = {"soltos": [o.name for o in soltos], "lisas": LISAS, "luzes": LUZES, "pecas": info, "marcador": [30, 7, 2], "lampiao": lampiao, "janela": [float(CASA[0] + 2), float(CASA[1] - 4.2), 2.4],
            "fresta": [float(RUINA[0]), float(RUINA[1] + .6), 5.0], "camera": [2.2, -37.5, float(altura(2.2, -37.5)) + 2.3], "olhar": [2.6, 30, 5.2],
            "lobo": [6.8, -12.0, float(altura(6.8, -12.0))], "lobo_altura": 1.1,
            "cavaleiro": [float(caminho_x(-25)), -25.0, float(altura(caminho_x(-25), -25.0))], "cavaleiro_altura": 1.9}
    antes = json.loads((SAIDA / "cena.json").read_text(encoding="utf-8")) if (SAIDA / "cena.json").exists() else {}
    cena["terras"] = antes.get("terras", []); cena["soltos"] += cena["terras"]; info.update({n: antes["pecas"][n] for n in cena["terras"]})      # as peças de gerar_terras.py continuam na lista
    (SAIDA / "cena.json").write_text(json.dumps(cena, indent=1, ensure_ascii=False), encoding="utf-8")
    print({k: v["triangulos"] for k, v in info.items()}, "total", sum(v["triangulos"] for v in info.values()))
    bpy.data.objects.remove(marca, do_unlink=True)
    if "--caminhos" in sys.argv:
        i = sys.argv.index("--caminhos")
        caminhos(Path(__file__).resolve().parents[2] / "cardinal" / "mapas" / "vale_da_vila.json", sys.argv[i + 1] if len(sys.argv) > i + 1 else None)
    if "--mapa" in sys.argv:
        for o in soltos:
            o.hide_render = True
        mapa(str(SAIDA / "Icones" / "mapa.png"))
    if "--bichos" in sys.argv:
        for o in list(bpy.data.objects):
            if o not in soltos: bpy.data.objects.remove(o, do_unlink=True)
        soltos[1].location.x = 1.7; soltos[2].location.x = 1.7; soltos[3].location = (4.2, 1, 0); soltos[4].location = (8.5, 2, 0)
        cena.update(camera=[3.6, -8.6, 2.2], olhar=[4.6, 0, 1.2], fresta=[0, 0, -90], lampiao=[0, 0, -90], janela=[0, 0, -90])
    if "--masmorra" in sys.argv:                         # salão do capataz, ou as criaturas lado a lado
        P = planta(); nomes = {o.name: o for o in soltos}
        for o in list(bpy.data.objects): o.hide_render = True
        def por(nome, x, y, z=0.0, g=0.0):
            o = nomes[nome].copy(); bpy.context.collection.objects.link(o); o.hide_render = False; o.location = (x, y, z); o.rotation_euler = (0, 0, g)
        por("masmorra", 0, 0); por("masmorra_teto", 0, 0); por("gongo", *P.GONGO)
        for x, y in P.COLUNAS[1:]: por("coluna_de_minerio", x, y)
        por("escombro", *P.COLUNAS[0]); por("rei_golem", 0, 84); por("golem", -4.5, 79, 0, -.5); por("elemental", 4.5, 78, 0, .4); por("porta_de_pedra", 0, 62)
        for x, y in P.LUZES:
            l = bpy.data.lights.new("b", "POINT"); l.energy = 1500; l.color = (1, .45, .15); l.shadow_soft_size = .3; q = bpy.data.objects.new("b", l); q.location = (x, y, 1.9); bpy.context.collection.objects.link(q)
        por("boca", 60, 0); por("rei_golem_rachado", 66, 0); por("placa", 69, -1); por("golem", 71, 0)
        vista = sys.argv[sys.argv.index("--masmorra") + 1]
        cena.update(dict(salao=dict(camera=[2.5, 69.5, 3.2], olhar=[-.5, 86, 2.4]), minerio=dict(camera=[3, 17.5, 3.4], olhar=[-2, 32, 1.2]), fora=dict(camera=[65, -11, 3], olhar=[65, 0, 2]))[vista], fresta=[0, 0, -90], lampiao=[0, 0, -90], janela=[0, 0, -90])
    if "--fundo" in sys.argv:                            # as três formas, ou o salão
        from cardinal import silencio as P
        nomes = {o.name: o for o in soltos}; vista = sys.argv[sys.argv.index("--fundo") + 1]
        for o in list(bpy.data.objects): o.hide_render = True
        def por(nome, x, y, z=0.0, g=0.0):
            o = nomes[nome].copy(); bpy.context.collection.objects.link(o); o.hide_render = False; o.location = (x, y, z); o.rotation_euler = (0, 0, g)
        def luz(x, y, z, e, cor):
            l = bpy.data.lights.new("b", "POINT"); l.energy = e; l.color = cor; l.shadow_soft_size = .4; q = bpy.data.objects.new("b", l); q.location = (x, y, z); bpy.context.collection.objects.link(q)
        if vista == "formas":
            k = Malha(); bloco(k, (4, 1, -.1), (24, 12, .2), torto=0); k.objeto("chao", [M["pedra"]])
            for i in (1, 2, 3): por(f"guardiao_{i}", (i - 1) * 4.2, 0, 0, .25)
            por("abrigo", 12.6, .5, 0, .2)
            cena.update(camera=[5.4, -12.5, 2.6], olhar=[5.4, 0, 2.5], fresta=[0, 0, -90], lampiao=[2, -5, 5], janela=[0, 0, -90])
        else:
            por("salao_do_fundo", 0, 0); por("salao_do_fundo_teto", 0, 0); por("guardiao_" + vista, 0, 34)
            for x, y in P.ABRIGOS: por("abrigo", x, y)
            for x, y in P.CORRENTES.values(): por("corrente_do_teto", x, y)
            for x, y in P.LUZES: luz(x, y, 2.3, 1400, (.45, .7, 1))
            luz(0, 33, 9.5, 5200, (.75, .85, 1))
            cena.update(camera=[2.6, 15.6, 2.5], olhar=[-.4, 36, 3.0], fresta=[0, 0, -90], lampiao=[0, 0, -90], janela=[0, 0, -90])
    if "--armadura" in sys.argv:                         # vestida nas juntas do manequim do Unreal (json com as posições, em cm)
        from mathutils import Matrix, Vector
        J = {k: Vector((v[0], -v[1], v[2])) / 100 for k, v in json.loads(Path(sys.argv[sys.argv.index("--armadura") + 1]).read_text()).items()}; nomes = {o.name: o for o in soltos}
        for o in list(bpy.data.objects): o.hide_render = True
        def por(n, a, b, comp, s, g, dx):
            z = Vector((0, 0, 1)) if b == "+Z" else (J[b] - J[a]).normalized(); braco_ = n in ("ar_ombreira", "ar_braco", "ar_antebraco", "ar_manopla"); fr = Vector((s * 1, 0, 1)) if braco_ else Vector((0, -1, 0))
            y = -(fr - z * fr.dot(z)).normalized(); x = y.cross(z); e = 1 if b == "+Z" else (J[b] - J[a]).length / comp
            o = nomes[n].copy(); bpy.context.collection.objects.link(o); o.hide_render = False
            M4 = Matrix((x, y, z)).transposed().to_4x4(); M4.translation = J[a]; o.matrix_world = Matrix.Translation((dx, 0, 0)) @ Matrix.Rotation(g, 4, "Z") @ M4 @ Matrix.Diagonal((1, 1, e, 1))
        for g, dx in ((.45, 0), (math.pi - .6, 1.5)):
            for n, a, b, c in ENCAIXES:
                for s, l in ((1, "_l"), (-1, "_r")):
                    dois = a + l in J
                    if not dois and l == "_r": continue
                    por(n, a + l if dois else a, b if b == "+Z" else b + l if dois else b, c, s, g, dx)
        k = Malha(); bloco(k, (1, 1, -.1), (12, 8, .2), torto=0); k.objeto("chao", [M["pedra"]])
        cena.update(camera=[.75, -3.7, 1.45], olhar=[.75, 0, .98], fresta=[0, 0, -90], lampiao=[.75, -3, 2.6], janela=[0, 0, -90])
    if "--capela" in sys.argv:                           # as poses lado a lado, ou a capela por dentro e por fora
        nomes = {o.name: o for o in soltos}; vista = sys.argv[sys.argv.index("--capela") + 1]; cx, cy, piso = CAPELA
        for o in list(bpy.data.objects): o.hide_render = not (vista != "poses" and o.name in ("terreno", "capim", "flores", "troncos", "copas", "pedras"))
        def por(nome, x, y, z=0.0, g=0.0):
            o = nomes[nome].copy(); bpy.context.collection.objects.link(o); o.hide_render = False; o.location = (x, y, z); o.rotation_euler = (0, 0, g)
        if vista == "poses":
            k = Malha(); bloco(k, (2, 1, -.1), (12, 8, .2), torto=0); k.objeto("chao", [M["pedra"]])
            for i, n in enumerate(("de_pe", "espada", "golpe", "luta", "ajoelhado")): por("cavaleiro_" + n, i * 1.15, 0, 0, .35)
            cena.update(camera=[2.3, -4.6, 1.5], olhar=[2.3, 0, 1.0], fresta=[0, 0, -90], lampiao=[2.3, -3, 3], janela=[0, 0, -90])
        else:
            por("capela", cx, cy - 40); por("cavaleiro_ajoelhado" if vista == "dentro" else "cavaleiro_espada", cx - 1.1, cy - 40, piso, math.pi / 2)
            cena.update(camera=[cx + 2.9, cy - 41.2, piso + 1.75] if vista == "dentro" else [cx + 11, cy - 47, piso + 2.4], olhar=[cx - 1.6, cy - 40, piso + (.8 if vista == "dentro" else 1.9)], fresta=[0, 0, -90], lampiao=[cx - 2.4, cy - 40, piso + 1.6], janela=[0, 0, -90])
    if "--laminas" in sys.argv:                          # mostruário: 5 combinações lado a lado
        por_nome = {o.name: o for o in soltos}
        for o in list(bpy.data.objects): o.hide_render = True
        def por(nome, x, z=0.0):
            o = por_nome[nome].copy(); bpy.context.collection.objects.link(o); o.hide_render = False; o.location = (x, 0, 1.0 + z)
        for i, (l, g, p) in enumerate((("reta", "reta", "bola"), ("folha", "lua", "gota"), ("larga", "asas", "bola"), ("onda", "disco", "argola"), ("curva", "lua", "argola"))):
            por("lamina_" + l, i * .55); por("guarda_" + g, i * .55); por("punho_" + p, i * .55)
            for k, r_ in enumerate(("vel", "kar", "andro")[:i]): por("runa_" + r_, i * .55, .12 + k * .10)
        cena.update(camera=[1.1, -2.6, 1.35], olhar=[1.1, 0, 1.28], fresta=[0, 0, -90], lampiao=[0, 0, -90], janela=[0, 0, -90])
    if "--previa" in sys.argv:
        previa(sys.argv[sys.argv.index("--previa") + 1], cena)


OFICINA = ((8.0, 4.2, 10.4, 6.0), (6.1, 4.3, 8.0, 5.0),            # fornalha; bigorna e balde, em metros do servidor
           (22.8, -2.6, 28.0, 4.6))                                # a boca do depósito


def caminhos(arquivo, imagem=None):
    """Onde dá para pisar, para o servidor: uma célula a cada 0,5 m, 1 = livre. Sai da mesma geometria que o jogador vê."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    CEL, CORPO, RECUO = .5, .42, 40.0
    solidos, pontos = [], []
    v, f = [], []
    for nome in ("troncos", "pedras", "ruina", "casa"):
        me = bpy.data.objects[nome].data
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
        me.calc_loop_triangles(); tr = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", tr); tr = tr.reshape(-1, 3)
        f.append(tr + sum(map(len, v))); v.append(co)
    v, f = np.concatenate(v), np.concatenate(f)
    arvore = BVHTree.FromPolygons([tuple(p) for p in v], [tuple(map(int, t)) for t in f])
    n = int(L / CEL); eixo = (np.arange(n) + .5) * CEL - L / 2
    X, Y = np.meshgrid(eixo, eixo)                     # linha 0 = sul
    T = altura(X, Y); H = T.copy(); livre = np.ones((n, n), bool)
    baixo, perto = Vector((0, 0, -1)), np.zeros((n, n), bool)
    ij = ((np.concatenate([v, v[f].mean(1)])[:, [1, 0]] + L / 2) / CEL).astype(int)
    for i, j in ij:
        perto[max(0, i - 6):i + 7, max(0, j - 6):j + 7] = True
    for i, j in zip(*np.nonzero(perto)):
        x, y, z = X[i, j], Y[i, j], 60.0
        hits = []
        while True:                                    # tudo o que há nesta vertical, de cima para baixo
            p, nor, _, _ = arvore.ray_cast(Vector((x, y, z)), baixo)
            if p is None or p.z < T[i, j] - .5 or len(hits) > 40: break
            hits.append((p.z, nor.z)); z = p.z - .004
        h = T[i, j]
        for hz, nz in reversed(hits):                  # sobe até achar um piso com 1,8 m de vão livre
            if hz <= h + .02: continue
            if nz > 0: h = hz                          # o próximo plano olha para cima: o ponto está dentro da peça
            elif hz - h >= 1.8: break
            else: h = hz
        H[i, j] = h
    # paredes: qualquer ponto de uma peça na altura do corpo
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    q = np.repeat(np.arange(len(f)), np.ceil(area / .006).astype(int) + 3)
    r1, r2 = np.sqrt(rng.random(len(q))), rng.random(len(q))
    P = a[q] * (1 - r1)[:, None] + b[q] * (r1 * (1 - r2))[:, None] + c[q] * (r1 * r2)[:, None]
    i, j = np.clip(((P[:, 1] + L / 2) / CEL).astype(int), 0, n - 1), np.clip(((P[:, 0] + L / 2) / CEL).astype(int), 0, n - 1)
    P = P[(P[:, 2] > H[i, j] + .5) & (P[:, 2] < H[i, j] + 1.75)]
    FINO = .125; m = int(L / FINO); fino = np.zeros((m, m), bool)
    fino[np.clip(((P[:, 1] + L / 2) / FINO).astype(int), 0, m - 1), np.clip(((P[:, 0] + L / 2) / FINO).astype(int), 0, m - 1)] = True
    k = int(round(CORPO / FINO)); gordo = np.zeros_like(fino)
    for di in range(-k, k + 1):
        for dj in range(-k, k + 1):
            if di * di + dj * dj <= k * k: gordo |= np.roll(np.roll(fino, di, 0), dj, 1)
    livre &= ~gordo[2::4, 2::4]
    from cardinal.divida import PAREDES                  # capela() já pôs a raiz do repositório no caminho
    for x0, z0, x1, z1 in (*OFICINA, *PAREDES):         # a oficina é posta pelo jogo, não pela cena
        livre[(Y + RECUO > z0) & (Y + RECUO < z1) & (X > x0) & (X < x1)] = False
    for e in (0, 1):                                   # degrau alto demais ou encosta íngreme
        d = np.abs(np.diff(H, axis=e)) > .62
        z = np.zeros((1, n), bool) if e == 0 else np.zeros((n, 1), bool)
        livre &= ~(np.concatenate([d, z], e) | np.concatenate([z, d], e))
    livre[:3] = livre[-3:] = False; livre[:, :3] = livre[:, -3:] = False
    # só vale o que se alcança a pé saindo da vila
    ini = (int((-RECUO + L / 2) / CEL), int((0 + L / 2) / CEL)); assert livre[ini]
    visto, pilha = np.zeros_like(livre), [ini]; visto[ini] = True
    while pilha:
        i, j = pilha.pop()
        for a_, b_ in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a_ < n and 0 <= b_ < n and livre[a_, b_] and not visto[a_, b_]:
                visto[a_, b_] = True; pilha.append((a_, b_))
    linhas = ["%0*x" % (n // 4, int("".join("1" if z else "0" for z in l), 2)) for l in visto]
    Path(arquivo).write_text(json.dumps({"origem": [-L / 2, RECUO - L / 2], "celula": CEL, "colunas": n, "linhas": linhas}, indent=0) + "\n")
    print("livre", round(visto.mean() * 100, 1), "% de", n * n, "células")
    if imagem:
        fundo_ = np.asarray(Image.open(SAIDA / "Icones" / "mapa.png").convert("RGB"), float)
        M = np.asarray(Image.fromarray((visto[::-1] * 255).astype("uint8")).resize(fundo_.shape[1::-1], Image.NEAREST))[..., None] > 0
        Image.fromarray(np.where(M, fundo_, fundo_ * .45 + np.array([150, 20, 20.])).astype("uint8")).save(imagem)


def mapa(arquivo):
    """O terreno inteiro visto de cima, norte para cima: o fundo do minimapa."""
    from mathutils import Vector
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = 24; s.cycles.use_denoising = True
    s.cycles.max_bounces = 3; s.render.resolution_x = s.render.resolution_y = 1024; s.view_settings.view_transform = "Standard"; s.view_settings.exposure = -.35
    w = bpy.data.worlds.new("mapa"); s.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75
    sol = bpy.data.lights.new("sol_mapa", "SUN"); sol.energy = 2.6; sol.color = (1, .93, .8)
    o = bpy.data.objects.new("sol_mapa", sol); o.rotation_euler = Vector((.5, -.5, -.9)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
    cam = bpy.data.cameras.new("cima"); cam.type = "ORTHO"; cam.ortho_scale = L; cam.clip_end = 400
    c = bpy.data.objects.new("cima", cam); c.location = (0, 0, 150); s.collection.objects.link(c); s.camera = c
    s.render.filepath = arquivo
    bpy.ops.render.render(write_still=True)


def previa(arquivo, cena, nevoa=True):
    from mathutils import Vector
    s = bpy.context.scene; s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.cycles.samples = 40; s.cycles.use_denoising = True
    s.cycles.max_bounces = 5; s.render.resolution_x, s.render.resolution_y = 1280, 720; s.view_settings.view_transform = "AgX"; s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = .35
    w = bpy.data.worlds.new("ceu"); s.world = w; w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]
    tc, sp, rp = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ"), nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sp.inputs[0]); nt.links.new(sp.outputs[2], rp.inputs[0]); nt.links.new(rp.outputs[0], bg.inputs[0])
    e = rp.color_ramp.elements; e[0].position, e[0].color = 0, (1, .62, .34, 1); e[1].position, e[1].color = .55, (.16, .32, .68, 1)
    x = e.new(.16); x.color = (.72, .6, .62, 1); bg.inputs[1].default_value = .75
    sol = bpy.data.lights.new("sol", "SUN"); sol.energy = 5.5; sol.angle = .02; sol.color = (1, .74, .46)
    o = bpy.data.objects.new("sol", sol); o.rotation_euler = Vector((.80, -.42, -.42)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
    for p, en, c, r in ((cena["fresta"], 1500, (1, .3, .06), .6), (cena["lampiao"], 60, (1, .55, .2), .15), (cena["janela"], 110, (1, .55, .2), .3)):
        l = bpy.data.lights.new("p", "POINT"); l.energy = en; l.color = c; l.shadow_soft_size = r; q = bpy.data.objects.new("p", l); q.location = p; s.collection.objects.link(q)
    cam = bpy.data.cameras.new("cam"); cam.lens = 30; c = bpy.data.objects.new("cam", cam); c.location = cena["camera"]
    c.rotation_euler = (Vector(cena["olhar"]) - Vector(cena["camera"])).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(c); s.camera = c
    # névoa por distância, aplicada depois
    vl = s.view_layers[0]; vl.use_pass_mist = True; w.mist_settings.start, w.mist_settings.depth = 22, 130
    s.render.filepath = arquivo; s.render.use_persistent_data = False
    bpy.ops.render.render(write_still=True)
    if not nevoa: return                                 # com milhares de árvores, medir a distância ponto a ponto leva muitos minutos
    # névoa dourada ao longe: distância pela geometria da câmera (só para a prévia)
    im = np.asarray(Image.open(arquivo).convert("RGB"), float); dg = bpy.context.evaluated_depsgraph_get()
    h, w_ = 360, 640; z = np.full((h, w_), 170.0); q = [c.matrix_world @ p for p in cam.view_frame(scene=s)]; org = c.matrix_world.translation
    for i in range(h):
        for j in range(w_):
            a, b = (j + .5) / w_, (i + .5) / h
            p = (q[3] * (1 - a) + q[0] * a) * (1 - b) + (q[2] * (1 - a) + q[1] * a) * b
            ok, loc, *_ = s.ray_cast(dg, org, (p - org).normalized())
            if ok: z[i, j] = (loc - org).length
    z = np.asarray(Image.fromarray(z.astype("float32")).resize((im.shape[1], im.shape[0]), Image.NEAREST))
    k = np.where(z > 168, .12, .62 * (1 - np.exp(-np.maximum(z - 18, 0) / 70)))[..., None]
    gl = np.asarray(Image.fromarray(np.clip((im - 200) * 4, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(18)), float)
    Image.fromarray(np.clip(im * (1 - k) + np.array([238, 196, 160.]) * k + .45 * gl, 0, 255).astype("uint8")).save(arquivo)


if __name__ == "__main__":
    principal()
