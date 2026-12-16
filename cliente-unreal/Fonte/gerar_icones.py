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


HABILIDADES = (golpe_firme, investida, lamina_ressoante, brasa_na_lamina, martelo_de_batalha, olhar_do_armeiro, couraca_de_ferro)
PECAS = (moldura_mapa, ponto, seta, moeda)

if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    folha = cairo.ImageSurface(cairo.FORMAT_ARGB32, (N + 16) * 6, (N + 16) * 2)
    f = cairo.Context(folha); f.set_source_rgb(.25, .32, .22); f.paint()
    for i, d in enumerate(HABILIDADES + PECAS):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N)
        c = cairo.Context(s)
        d(c)
        if d in HABILIDADES:
            acabar(c)
        s.write_to_png(str(SAIDA / f"{d.__name__}.png"))
        f.set_source_surface(s, (i % 6) * (N + 16) + 8, (i // 6) * (N + 16) + 8); f.paint()
    if "--folha" in sys.argv:
        folha.write_to_png(sys.argv[sys.argv.index("--folha") + 1])
