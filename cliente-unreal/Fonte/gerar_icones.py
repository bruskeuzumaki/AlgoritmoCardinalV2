"""Desenha os ícones da interface em Origem/Icones. Tudo original, feito por código.

Uso: python3 gerar_icones.py [--folha folha.png]     (precisa de: pip install cairocffi)
"""
import math
import sys
from pathlib import Path

import cairocffi as cairo

SAIDA = Path(__file__).resolve().parent.parent / "Origem" / "Icones"
N = 256
CREME, ACO, OURO, ESCURO = (1, .94, .80), (.80, .86, .93), (.96, .72, .28), (.05, .04, .06)


def grad(c, a, b, *cores):
    g = cairo.LinearGradient(*a, *b)
    for i, q in enumerate(cores):
        g.add_color_stop_rgb(i / (len(cores) - 1), *q)
    c.set_source(g)


def forma(c, pontos, *cores, contorno=9, fecha=True):
    """Preenche com degradê de cima para baixo, com contorno escuro grosso."""
    ys = [p[1] for p in pontos]
    c.new_path()
    c.move_to(*pontos[0])
    for p in pontos[1:]:
        c.line_to(*p)
    c.close_path()
    pintar(c, min(ys), max(ys), *cores, contorno=contorno)


def pintar(c, y0, y1, *cores, contorno=9):
    c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_width(contorno * 2)
    c.set_source_rgb(*ESCURO)
    c.stroke_preserve()
    grad(c, (0, y0), (0, y1), *cores) if len(cores) > 1 else c.set_source_rgb(*cores[0])
    c.fill()


def fundo(c, claro, escuro):
    g = cairo.RadialGradient(N * .5, N * .42, 10, N * .5, N * .5, N * .78)
    g.add_color_stop_rgb(0, *claro)
    g.add_color_stop_rgb(1, *escuro)
    c.set_source(g)
    c.paint()
    for i in range(14):                                # raios suaves atrás do desenho
        a = i * math.tau / 14
        c.move_to(128, 118)
        c.line_to(128 + 260 * math.cos(a), 118 + 260 * math.sin(a))
        c.line_to(128 + 260 * math.cos(a + .2), 118 + 260 * math.sin(a + .2))
        c.close_path()
        c.set_source_rgba(1, 1, 1, .045)
        c.fill()


def acabar(c):
    g = cairo.LinearGradient(0, 0, 0, N)
    g.add_color_stop_rgba(0, 1, 1, 1, .20)
    g.add_color_stop_rgba(.42, 1, 1, 1, .02)
    g.add_color_stop_rgba(1, 0, 0, 0, .28)
    c.set_source(g)
    c.paint()
    for w, cor in ((22, (*ESCURO, 1)), (10, (*OURO, .9)), (3, (1, .93, .7, .8))):
        c.rectangle(4, 4, N - 8, N - 8)
        c.set_line_width(w)
        c.set_source_rgba(*cor)
        c.stroke()


def espada(c, x, y, ang, e=1.0):
    """Ponta para cima, com o centro da guarda em (x, y)."""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(e, e)
    forma(c, [(-15, -6), (-15, -112), (0, -142), (15, -112), (15, -6)], (1, 1, 1), ACO, (.52, .60, .72), contorno=7)
    c.move_to(0, -132); c.line_to(0, -10); c.set_line_width(4); c.set_source_rgba(.25, .32, .45, .55); c.stroke()
    forma(c, [(-8, 4), (8, 4), (8, 46), (-8, 46)], (.62, .34, .18), (.33, .16, .09), contorno=7)
    forma(c, [(-40, -8), (40, -8), (34, 8), (-34, 8)], (1, .86, .48), (.78, .48, .14), contorno=7)
    c.arc(0, 54, 12, 0, math.tau); pintar(c, 42, 66, (1, .86, .48), (.72, .42, .12), contorno=7)
    c.restore()


def arco(c, x, y, r, a0, a1, larg, cor, alfa=1.0):
    c.new_path()
    c.arc(x, y, r, a0, a1)
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(larg + 12); c.set_source_rgba(*ESCURO, alfa); c.stroke_preserve()
    c.set_line_width(larg); c.set_source_rgba(*cor, alfa); c.stroke()


def golpe_firme(c):
    fundo(c, (.78, .26, .16), (.23, .04, .05))
    c.new_path(); c.arc(92, 168, 138, -1.45, .12); c.arc_negative(66, 190, 138, .02, -1.28); c.close_path()
    pintar(c, 40, 190, (1, .95, .8), (1, .62, .25), contorno=6)
    espada(c, 92, 178, .80, 1.02)


def investida(c):
    fundo(c, (.80, .52, .16), (.26, .11, .03))
    for y, x0, x1 in ((74, 22, 104), (128, 12, 84), (182, 22, 104)):
        c.move_to(x0, y); c.line_to(x1, y); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.set_line_width(24); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(11); c.set_source_rgb(1, .86, .55); c.stroke()
    forma(c, [(92, 44), (160, 44), (236, 128), (160, 212), (92, 212), (150, 128)], (1, .98, .88), ACO, (.50, .56, .68), contorno=9)
    forma(c, [(134, 74), (156, 74), (204, 128), (156, 182), (134, 182), (180, 128)], OURO, (.72, .40, .10), contorno=3)


def lamina_ressoante(c):
    fundo(c, (.16, .56, .66), (.03, .12, .22))
    for r, a in ((54, 1), (82, .8), (108, .5)):
        for lado in (0, math.pi):
            arco(c, 128, 108, r, lado - .62, lado + .62, 11, (.66, .95, 1), a)
    espada(c, 128, 178, 0, 1.04)


def chama(c, x, y, e, *cores):
    c.save(); c.translate(x, y); c.scale(e, e); c.new_path()
    c.move_to(0, -100)
    c.curve_to(8, -58, 62, -42, 58, 22); c.curve_to(56, 66, 24, 84, 0, 84); c.curve_to(-30, 84, -58, 62, -56, 20)
    c.curve_to(-54, -10, -34, -20, -34, -50); c.curve_to(-16, -38, -8, -66, 0, -100); c.close_path()
    pintar(c, -100, 84, *cores, contorno=8); c.restore()


def brasa_na_lamina(c):
    fundo(c, (.86, .34, .08), (.24, .04, .02))
    chama(c, 128, 138, 1.16, (1, .62, .14), (.90, .20, .05))
    chama(c, 130, 164, .72, (1, .95, .55), (1, .62, .12))
    espada(c, 128, 182, 0, .98)


def martelo_de_batalha(c):
    fundo(c, (.46, .48, .58), (.10, .10, .16))
    c.save(); c.translate(128, 128); c.rotate(.62)
    forma(c, [(-11, -40), (11, -40), (13, 112), (-13, 112)], (.68, .40, .22), (.34, .18, .10))
    forma(c, [(-72, -92), (58, -92), (72, -80), (72, -36), (58, -24), (-72, -24), (-84, -40), (-84, -76)], (1, 1, 1), ACO, (.42, .48, .60))
    forma(c, [(-20, -98), (20, -98), (20, -18), (-20, -18)], (1, .86, .48), (.74, .44, .12), contorno=5)
    c.restore()
    for a in (-2.9, -2.55, -2.2):
        x, y = 70 + 62 * math.cos(a), 92 + 62 * math.sin(a)
        c.move_to(x, y); c.line_to(x + 24 * math.cos(a), y + 24 * math.sin(a)); c.set_line_width(9); c.set_source_rgb(1, .85, .4); c.stroke()


def olhar_do_armeiro(c):
    fundo(c, (.46, .30, .68), (.11, .05, .20))
    c.new_path(); c.move_to(18, 128); c.curve_to(72, 44, 184, 44, 238, 128); c.curve_to(184, 212, 72, 212, 18, 128); c.close_path()
    pintar(c, 60, 196, (1, 1, .96), (.86, .82, .80))
    c.arc(128, 128, 50, 0, math.tau); pintar(c, 78, 178, (1, .78, .30), (.80, .32, .06), contorno=6)
    c.arc(128, 128, 22, 0, math.tau); c.set_source_rgb(*ESCURO); c.fill()
    c.arc(112, 110, 11, 0, math.tau); c.set_source_rgb(1, 1, 1); c.fill()
    for a in range(4):
        c.save(); c.translate(128, 128); c.rotate(a * math.pi / 2)
        forma(c, [(-5, -104), (5, -104), (3, -62), (-3, -62)], OURO, contorno=4); c.restore()


def couraca_de_ferro(c):
    fundo(c, (.22, .44, .72), (.04, .10, .24))
    def escudo(e):
        c.save(); c.translate(128, 122); c.scale(e, e); c.new_path(); c.move_to(0, -96); c.curve_to(30, -74, 58, -70, 80, -72)
        c.curve_to(84, 10, 54, 68, 0, 104); c.curve_to(-54, 68, -84, 10, -80, -72); c.curve_to(-58, -70, -30, -74, 0, -96); c.close_path(); c.restore()
    escudo(1.04); pintar(c, 22, 230, (1, .88, .52), (.70, .42, .12))
    escudo(.82); pintar(c, 44, 208, (.96, .98, 1), ACO, (.40, .48, .62), contorno=4)
    chama(c, 128, 130, .68, (.98, .52, .20), (.66, .10, .06))


# --- peças do minimapa e da interface: fundo transparente
def moldura_mapa(c):
    for r, w, cor in ((116, 18, ESCURO), (116, 11, (.70, .45, .16)), (119, 3, (1, .88, .55)), (110, 2.5, (.28, .15, .05))):
        c.arc(128, 128, r, 0, math.tau); c.set_line_width(w); c.set_source_rgb(*cor); c.stroke()
    for a in range(4):
        c.save(); c.translate(128, 128); c.rotate(a * math.pi / 2)
        forma(c, [(0, -127), (11, -114), (0, -101), (-11, -114)], (1, .93, .66), (.82, .52, .16), contorno=3); c.restore()


def ponto(c):
    c.arc(128, 128, 92, 0, math.tau); c.set_source_rgba(0, 0, 0, .75); c.fill()
    c.arc(128, 128, 66, 0, math.tau); c.set_source_rgb(1, 1, 1); c.fill()


def seta(c):
    forma(c, [(128, 26), (204, 214), (128, 170), (52, 214)], (1, 1, 1), (.72, .88, 1), contorno=12)


def moeda(c):
    c.arc(128, 128, 98, 0, math.tau); pintar(c, 30, 226, (1, .92, .56), (.84, .52, .14), contorno=10)
    c.arc(128, 128, 72, 0, math.tau); c.set_line_width(8); c.set_source_rgb(.66, .36, .08); c.stroke()
    chama(c, 128, 132, .56, (1, .97, .78), (.98, .70, .26))


def brilho(c):
    g = cairo.RadialGradient(128, 128, 0, 128, 128, 127)
    for k, a in ((0, 1), (.25, .62), (.55, .2), (1, 0)):
        g.add_color_stop_rgba(k, 1, 1, 1, a)
    c.set_source(g); c.paint()


def martelo(c):
    """De lado, com a face de bater embaixo, no centro da borda inferior."""
    c.save(); c.translate(128, 190); c.rotate(-.10)
    forma(c, [(30, -44), (34, -66), (126, -152), (138, -136)], (.66, .40, .22), (.36, .20, .11), contorno=6)
    forma(c, [(-46, -84), (46, -84), (52, -74), (52, 46), (42, 58), (-42, 58), (-52, 46), (-52, -74)], (.96, .97, 1), ACO, (.36, .41, .50), contorno=7)
    forma(c, [(-56, 30), (56, 30), (50, 60), (-50, 60)], (.80, .84, .90), (.46, .51, .60), contorno=5)
    c.restore()


BL, BA = 1400, 600


def bancada(c):
    """O fundo da forja: parede, fornalha à esquerda, bigorna no centro e três baldes à direita. 1400 x 600."""
    import random
    r = random.Random(4)
    c.set_source_rgb(.07, .045, .035); c.paint()
    for l in range(13):                                 # tijolos
        y = l * 40
        for k in range(-1, 16):
            x = k * 98 + (49 if l % 2 else 0); t = r.uniform(.75, 1.15)
            c.rectangle(x + 2, y + 2, 94, 36); c.set_source_rgb(.155 * t, .095 * t, .072 * t); c.fill()
            c.rectangle(x + 2, y + 2, 94, 5); c.set_source_rgba(1, .8, .6, .05); c.fill()
    c.rectangle(0, 500, BL, 100); grad(c, (0, 500), (0, 600), (.17, .11, .075), (.06, .04, .03)); c.fill()      # chão
    for k in range(9):
        c.move_to(700 + (k - 4) * 120, 500); c.line_to(700 + (k - 4) * 220, 600); c.set_source_rgba(0, 0, 0, .35); c.set_line_width(3); c.stroke()
    # ferramentas na parede
    for x in range(430, 980, 110):
        c.rectangle(x, 44, 10, 26); c.set_source_rgb(.30, .30, .33); c.fill()
        forma(c, [(x - 3, 68), (x + 13, 68), (x + 11, 168 + (x * 7) % 46), (x - 1, 168 + (x * 7) % 46)], (.40, .25, .15), (.20, .12, .08), contorno=3)
        forma(c, [(x - 16, 160 + (x * 7) % 46), (x + 26, 160 + (x * 7) % 46), (x + 20, 186 + (x * 7) % 46), (x - 10, 186 + (x * 7) % 46)], (.50, .53, .60), (.25, .27, .32), contorno=3)
    c.rectangle(400, 52, 580, 12); c.set_source_rgb(.26, .16, .10); c.fill()
    # fornalha: centro em (140, 450)
    forma(c, [(18, 560), (18, 250), (62, 200), (218, 200), (262, 250), (262, 560)], (.40, .38, .40), (.19, .18, .20), contorno=8)
    for l in range(9):
        for k in range(3):
            c.rectangle(24 + k * 80 + (l % 2) * 18, 222 + l * 37, 66, 30); t = r.uniform(.8, 1.2); c.set_source_rgba(.5 * t, .47 * t, .48 * t, .28); c.fill()
    c.new_path(); c.arc(140, 430, 84, math.pi, 0); c.line_to(224, 530); c.line_to(56, 530); c.close_path(); pintar(c, 340, 530, (.05, .02, .02), (.26, .07, .02), contorno=10)
    for k in range(26):
        x, y = 66 + r.random() * 148, 500 + r.random() * 26; c.arc(x, y, r.uniform(6, 13), 0, math.tau); c.set_source_rgb(.45 + r.random() * .5, .12 + r.random() * .2, .03); c.fill()
    forma(c, [(70, 200), (90, 0), (190, 0), (210, 200)], (.22, .21, .23), (.34, .32, .34), contorno=8)
    # bigorna: tampo de x 360 a 1040, em y 430
    forma(c, [(560, 520), (840, 520), (876, 600), (524, 600)], (.42, .27, .16), (.20, .12, .07), contorno=8)
    forma(c, [(330, 430), (1060, 430), (1120, 444), (1030, 478), (840, 486), (800, 522), (600, 522), (560, 486), (372, 480)], (.62, .65, .72), (.34, .36, .42), (.17, .18, .22), contorno=8)
    c.move_to(338, 435); c.line_to(1056, 435); c.set_line_width(4); c.set_source_rgba(1, 1, 1, .35); c.stroke()
    # baldes: centros em x 1150, 1235, 1320
    for x, a, b in ((1150, (.34, .36, .40), (.22, .23, .27)), (1235, (.42, .33, .14), (.20, .15, .06)), (1320, (.24, .48, .66), (.10, .24, .38))):
        forma(c, [(x - 34, 440), (x + 34, 440), (x + 27, 540), (x - 27, 540)], (.46, .30, .18), (.24, .15, .09), contorno=5)
        for y in (462, 516):
            c.rectangle(x - 33, y, 66, 6); c.set_source_rgb(.30, .31, .35); c.fill()
        c.save(); c.translate(x, 441); c.scale(1, .3); c.arc(0, 0, 33, 0, math.tau); c.restore(); pintar(c, 431, 451, a, b, contorno=4)
    g = cairo.RadialGradient(700, 330, 200, 700, 330, 820); g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0, .62); c.set_source(g); c.paint()


HABILIDADES = (golpe_firme, investida, lamina_ressoante, brasa_na_lamina, martelo_de_batalha, olhar_do_armeiro, couraca_de_ferro)
PECAS = (moldura_mapa, ponto, seta, moeda, brilho, martelo)

if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    folha = cairo.ImageSurface(cairo.FORMAT_ARGB32, (N + 16) * 6, (N + 16) * 3)
    f = cairo.Context(folha); f.set_source_rgb(.25, .32, .22); f.paint()
    for i, d in enumerate(HABILIDADES + PECAS):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N)
        c = cairo.Context(s)
        d(c)
        if d in HABILIDADES:
            acabar(c)
        s.write_to_png(str(SAIDA / f"{d.__name__}.png"))
        f.set_source_surface(s, (i % 6) * (N + 16) + 8, (i // 6) * (N + 16) + 8); f.paint()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BL, BA); bancada(cairo.Context(s)); s.write_to_png(str(SAIDA / "bancada.png"))
    if "--folha" in sys.argv:
        folha.write_to_png(sys.argv[sys.argv.index("--folha") + 1])
