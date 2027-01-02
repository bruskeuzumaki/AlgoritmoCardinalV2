"""Desenha os ícones da interface em Origem/Icones. Tudo original, feito por código.

Uso: python3 gerar_icones.py [--folha folha.png] [--so nome nome...]     (precisa de: pip install cairocffi)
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


# --- a bolsa: materiais, obras e as peças soltas que o jogo junta para desenhar cada lâmina ---------------------
def sombra(c, y=214, r=78):
    c.save(); c.translate(128, y); c.scale(1, .22); g = cairo.RadialGradient(0, 0, 0, 0, 0, r)
    g.add_color_stop_rgba(0, 0, 0, 0, .6); g.add_color_stop_rgba(1, 0, 0, 0, 0); c.set_source(g); c.arc(0, 0, r, 0, math.tau); c.fill(); c.restore()


def pele_de_lobo(c):
    sombra(c)
    c.new_path(); c.move_to(128, 34)
    for a, b, d in (((150, 30), (168, 44), (172, 66)), ((204, 52), (232, 54), (236, 78)), ((222, 92), (204, 98), (194, 108)), ((200, 136), (200, 152), (196, 168)),
                    ((220, 178), (230, 196), (222, 214)), ((200, 216), (178, 206), (164, 196)), ((152, 206), (142, 222), (128, 240)), ((114, 222), (104, 206), (92, 196)),
                    ((78, 206), (56, 216), (34, 214)), ((26, 196), (36, 178), (60, 168)), ((56, 152), (56, 136), (62, 108)), ((52, 98), (34, 92), (20, 78)),
                    ((24, 54), (52, 52), (84, 66)), ((88, 44), (106, 30), (128, 34))): c.curve_to(*a, *b, *d)
    c.close_path(); pintar(c, 34, 240, (.74, .76, .80), (.44, .46, .51), (.26, .27, .31), contorno=8)
    for i in range(46):                                # pelo, do meio para fora
        a = i * 2.4; r = 14 + (i * 37 % 62); x, y = 128 + r * .72 * math.cos(a), 128 + r * math.sin(a); c.move_to(x, y); c.line_to(x + 5 * math.cos(a), y + 15)
        c.set_line_width(4); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgba(*((.92, .94, .97, .45) if i % 2 else (.13, .13, .17, .42))); c.stroke()


def presa_afiada(c):
    sombra(c)
    c.new_path(); c.move_to(70, 62); c.curve_to(120, 34, 168, 54, 186, 100); c.curve_to(204, 150, 178, 204, 116, 232); c.curve_to(140, 184, 130, 142, 104, 120); c.curve_to(84, 104, 66, 92, 70, 62); c.close_path()
    pintar(c, 40, 232, (1, .98, .90), (.90, .82, .64), (.62, .50, .34), contorno=8)
    c.new_path(); c.move_to(64, 60); c.curve_to(112, 24, 176, 44, 192, 98); c.curve_to(172, 82, 118, 78, 92, 112); c.curve_to(74, 100, 60, 86, 64, 60); c.close_path(); pintar(c, 36, 112, (.72, .34, .28), (.40, .13, .13), contorno=7)
    c.move_to(168, 112); c.curve_to(180, 150, 162, 186, 134, 212); c.set_line_width(8); c.set_source_rgba(1, 1, 1, .6); c.stroke()


def nucleo(claro, meio, escuro, sinal):
    """Pedra partida com alguma coisa acesa dentro. O sinal é o que distingue uma da outra."""
    def d(c):
        sombra(c, 220, 84)
        g = cairo.RadialGradient(128, 128, 20, 128, 128, 126); g.add_color_stop_rgba(0, *meio, .55); g.add_color_stop_rgba(1, *meio, 0); c.set_source(g); c.paint()
        forma(c, [(128, 26), (186, 52), (222, 116), (204, 184), (146, 226), (80, 212), (36, 154), (44, 84), (84, 42)], (.46, .44, .48), (.25, .23, .28), (.13, .12, .16), contorno=8)
        for p, t in (([(128, 26), (186, 52), (150, 92), (104, 88)], .16), ([(36, 154), (44, 84), (88, 108), (80, 158)], .07), ([(222, 116), (204, 184), (170, 158), (176, 110)], -.18), ([(146, 226), (80, 212), (106, 176), (152, 180)], -.22)):
            c.move_to(*p[0]); [c.line_to(*q) for q in p[1:]]; c.close_path(); c.set_source_rgba(*((1, 1, 1, t) if t > 0 else (0, 0, 0, -t))); c.fill()
        forma(c, [(128, 70), (172, 98), (180, 146), (140, 188), (92, 172), (74, 122), (92, 84)], claro, meio, escuro, contorno=6)
        sinal(c)
    return d


def _risco(c, pontos, w=11, cor=(1, 1, .94, .95)):
    c.move_to(*pontos[0]); [c.line_to(*p) for p in pontos[1:]]; c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(*cor); c.stroke()


def _presas(c): [forma(c, [(x - 13, 98), (x + 13, 98), (x + s * 7, 160)], (1, .96, .86), (.80, .66, .48), contorno=4) for x, s in ((104, 1), (152, -1))]
def _cubo(c): forma(c, [(128, 92), (162, 110), (162, 148), (128, 168), (94, 148), (94, 110)], (1, .93, .60), (.64, .44, .14), contorno=4); _risco(c, [(94, 110), (128, 130), (162, 110)], 5, (.25, .15, .03, .8)); _risco(c, [(128, 130), (128, 168)], 5, (.25, .15, .03, .8))
def _runa(c): _risco(c, [(106, 170), (106, 92), (106, 92), (146, 128), (106, 150)]); _risco(c, [(150, 92), (150, 168)])
def _fenda(c): forma(c, [(128, 78), (144, 116), (132, 132), (146, 176), (118, 138), (128, 122), (114, 100)], (.04, .01, .08), contorno=3); [_risco(c, [(x, y), (x + 9, y - 4)], 4, (.9, .97, 1, .95)) for x, y in ((92, 108), (158, 104), (94, 146), (156, 150))]
def _sol(c): [_risco(c, [(128 + 24 * math.cos(a), 129 + 24 * math.sin(a)), (128 + 42 * math.cos(a), 129 + 42 * math.sin(a))], 8) for a in [i * math.tau / 8 for i in range(8)]]; c.arc(128, 129, 15, 0, math.tau); c.set_source_rgb(1, 1, .95); c.fill()
nucleo_de_ferro_selvagem = nucleo((1, .50, .36), (.80, .14, .08), (.30, .03, .03), _presas)
nucleo_de_minerio = nucleo((.95, .82, .42), (.62, .46, .12), (.25, .16, .04), _cubo)
nucleo_de_brasa = nucleo((1, .86, .36), (1, .42, .06), (.55, .08, .01), lambda c: chama(c, 128, 134, .42, (1, 1, .80), (1, .72, .2)))
nucleo_de_runa = nucleo((.62, 1, .88), (.10, .66, .54), (.02, .22, .22), _runa)
nucleo_do_abismo = nucleo((.76, .52, 1), (.36, .12, .80), (.09, .02, .28), _fenda)
nucleo_primordial = nucleo((1, 1, .92), (1, .86, .50), (.74, .50, .16), _sol)

lasca_do_silencio = nucleo((.97, .97, 1), (.66, .74, .86), (.22, .25, .33), lambda c: [_risco(c, [(128 - w, 130 + y), (128 + w, 130 + y)], 8) for w, y in ((34, 0),)])


def ferradura(c):
    sombra(c)
    c.new_path(); c.arc_negative(128, 118, 88, 2.35, .79); c.line_to(176, 206); c.line_to(150, 188); c.arc(128, 118, 48, 1.0, 2.14); c.line_to(106, 188); c.line_to(80, 206); c.close_path()
    c.new_path(); c.move_to(72, 210); c.curve_to(10, 130, 48, 30, 128, 30); c.curve_to(208, 30, 246, 130, 184, 210); c.line_to(146, 192); c.curve_to(190, 130, 168, 74, 128, 74); c.curve_to(88, 74, 66, 130, 110, 192); c.close_path()
    pintar(c, 30, 210, (.90, .92, .97), (.55, .58, .66), (.28, .30, .36), contorno=8)
    for x, y in ((58, 150), (54, 106), (84, 62), (172, 62), (202, 106), (198, 150)): c.arc(x, y, 7, 0, math.tau); c.set_source_rgb(.10, .09, .12); c.fill()


def caco(c):
    sombra(c)
    forma(c, [(54, 202), (44, 156), (106, 98), (122, 124), (146, 130), (84, 196)], (.66, .68, .74), (.34, .35, .41), contorno=7)
    forma(c, [(158, 110), (136, 104), (124, 80), (190, 34), (214, 34), (210, 62)], (.80, .82, .88), (.40, .42, .49), contorno=7)
    forma(c, [(170, 168), (204, 156), (196, 192)], (.60, .62, .68), (.32, .33, .38), contorno=6)


def na_diagonal(c):
    """As peças de lâmina se desenham em pé e o ícone as deita: cabo embaixo à esquerda, ponta em cima à direita."""
    c.translate(84, 172); c.rotate(math.pi / 4); c.scale(192, -192)


def perfil(qual):
    z = [i / 40 for i in range(41)]; af = lambda t, a, k: math.sqrt(max(0, 1 - ((t - a) / (1 - a)) ** k)) if t > a else 1.0
    f = {"reta": lambda t: (0, .062 * (1 - .22 * t) * af(t, .80, 1.25), .80), "folha": lambda t: (0, (.048 + .034 * math.sin(math.pi * min(1, max(0, t * 1.15 - .12)))) * af(t, .70, 1.5), .78),
         "larga": lambda t: (0, (.078 + .012 * t) * af(t, .86, 1.1), .74), "onda": lambda t: (.016 * math.sin(t * 4 * math.pi) * (1 - t * .4), .058 * (1 - .15 * t) * af(t, .82, 1.3), .82),
         "curva": lambda t: (-.115 * t ** 2.1, .058 * (1 - .12 * t) * af(t, .74, 1.6), .80)}[qual]
    return [(f(t)[0], f(t)[1] * 1.5, t * f(t)[2] * 1.12) for t in z]


def _cheio(c, y0, y1, *cores, w=.045):
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_width(w * 2); c.set_source_rgb(*ESCURO); c.stroke_preserve(); g = cairo.LinearGradient(-.1, 0, .1, 0)
    for i, q in enumerate(cores): g.add_color_stop_rgb(i / (len(cores) - 1), *q)
    c.set_source(g); c.fill()


def ic_lamina(qual, k):
    def d(c):
        na_diagonal(c); P = [(x, l, y * k) for x, l, y in perfil(qual)]; c.move_to(P[0][0] - P[0][1], 0)
        for x, l, y in P: c.line_to(x - l, y)
        for x, l, y in P[::-1]: c.line_to(x + l, y)
        c.close_path(); _cheio(c, 0, 1, (1, 1, 1), (.92, .92, .92), (.60, .60, .60), (.46, .46, .46))
        c.move_to(P[0][0], .03)
        for x, _, y in P[1:33]: c.line_to(x, y)
        c.set_line_width(.016); c.set_source_rgba(0, 0, 0, .35); c.stroke()
        c.move_to(P[1][0] - P[1][1] * .6, .03)
        for x, l, y in P[1:30]: c.line_to(x - l * .6, y)
        c.set_line_width(.012); c.set_source_rgba(1, 1, 1, .8); c.stroke()
    return d


def ic_cabo(c):
    na_diagonal(c); c.rectangle(-.038, -.30, .076, .30); _cheio(c, 0, 1, (.56, .32, .18), (.40, .21, .11), (.22, .10, .05))
    for i in range(6): c.move_to(-.036, -.04 - i * .045); c.line_to(.036, -.065 - i * .045); c.set_line_width(.013); c.set_source_rgba(0, 0, 0, .45); c.stroke()


BR = ((1, 1, 1), (.80, .80, .80), (.50, .50, .50))
def ic_guarda_reta(c): na_diagonal(c); c.rectangle(-.24, -.035, .48, .07); _cheio(c, 0, 1, *BR); [(c.arc(s * .24, 0, .05, 0, math.tau), _cheio(c, 0, 1, *BR)) for s in (-1, 1)]
def ic_guarda_lua(c): na_diagonal(c); c.move_to(-.25, .14); c.curve_to(-.16, -.02, .16, -.02, .25, .14); c.curve_to(.17, -.12, -.17, -.12, -.25, .14); c.close_path(); _cheio(c, 0, 1, *BR)
def ic_guarda_asas(c):
    na_diagonal(c)
    for s in (-1, 1): c.move_to(0, -.045); c.curve_to(s * .14, -.07, s * .26, -.02, s * .27, .17); c.curve_to(s * .20, .05, s * .10, .04, 0, .045); c.close_path(); _cheio(c, 0, 1, *BR)
    c.arc(0, 0, .058, 0, math.tau); _cheio(c, 0, 1, *BR)
def ic_guarda_disco(c): na_diagonal(c); c.save(); c.scale(1, .42); c.arc(0, 0, .17, 0, math.tau); c.restore(); _cheio(c, 0, 1, *BR)
def ic_punho_bola(c): na_diagonal(c); c.arc(0, -.335, .062, 0, math.tau); _cheio(c, 0, 1, *BR)
def ic_punho_gota(c): na_diagonal(c); c.move_to(0, -.46); c.curve_to(.03, -.40, .075, -.37, .062, -.315); c.curve_to(.04, -.28, -.04, -.28, -.062, -.315); c.curve_to(-.075, -.37, -.03, -.40, 0, -.46); c.close_path(); _cheio(c, 0, 1, *BR)
def ic_punho_argola(c): na_diagonal(c); c.arc(0, -.36, .055, 0, math.tau); c.set_line_width(.095); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(.042); c.set_source_rgb(.85, .85, .85); c.stroke()


def devolvida(c):
    """A espada do Cavaleiro: longa, sem enfeite, com um ano de riscos no aço e o fio novo de um lado só."""
    na_diagonal(c); c.scale(.98, .98)
    c.move_to(-.085, 0); c.line_to(-.058, .84); c.line_to(0, .97); c.line_to(.058, .84); c.line_to(.085, 0); c.close_path(); _cheio(c, 0, 1, (.97, .98, 1), (.66, .70, .80), (.30, .32, .40), (.20, .21, .28))
    c.move_to(0, .05); c.line_to(0, .80); c.set_line_width(.030); c.set_source_rgb(.14, .13, .19); c.stroke(); c.move_to(0, .07); c.line_to(0, .78); c.set_line_width(.011); c.set_source_rgb(.80, .45, 1); c.stroke()
    for i in range(11):                                # os dias, riscados
        y = .10 + i * .058; c.move_to(.024, y); c.line_to(.058 + (.01 if i == 10 else 0), y + .012); c.set_line_width(.010); c.set_source_rgba(.90, .86, 1, .9); c.stroke()
    c.rectangle(-.040, -.36, .080, .36); _cheio(c, 0, 1, (.36, .10, .12), (.24, .05, .07), (.12, .02, .03))
    for i in range(7): c.move_to(-.038, -.04 - i * .045); c.line_to(.038, -.065 - i * .045); c.set_line_width(.012); c.set_source_rgba(.75, .72, .80, .55); c.stroke()
    c.move_to(-.27, -.02); c.line_to(-.25, .045); c.line_to(.25, .045); c.line_to(.27, -.02); c.line_to(.06, -.045); c.line_to(-.06, -.045); c.close_path(); _cheio(c, 0, 1, (.86, .88, .94), (.46, .48, .56), (.24, .25, .31))
    c.arc(0, -.40, .066, 0, math.tau); _cheio(c, 0, 1, (.86, .88, .94), (.46, .48, .56), (.24, .25, .31)); c.arc(0, -.40, .028, 0, math.tau); c.set_source_rgb(.72, .36, 1); c.fill()


def espaco(c):
    """O lugar vazio da bolsa: couro costurado."""
    c.rectangle(6, 6, 244, 244); g = cairo.RadialGradient(128, 120, 10, 128, 128, 180); g.add_color_stop_rgb(0, .17, .13, .12); g.add_color_stop_rgb(1, .055, .042, .045); c.set_source(g); c.fill()
    c.rectangle(17, 17, 222, 222); c.set_dash([11, 9]); c.set_line_width(3); c.set_source_rgba(.75, .56, .36, .26); c.stroke(); c.set_dash([])
    c.rectangle(4, 4, 248, 248); c.set_line_width(7); c.set_source_rgb(.03, .025, .03); c.stroke()


def aro(c):
    """A borda da raridade, em branco: o jogo a pinta."""
    for w, a in ((26, .20), (16, .35), (9, 1)): c.rectangle(8, 8, 240, 240); c.set_line_width(w); c.set_source_rgba(1, 1, 1, a); c.stroke()


def aro_unico(c):
    """Só o que existe um no mundo tem esta moldura."""
    for w, a in ((34, .22), (20, .4), (11, 1)): c.rectangle(10, 10, 236, 236); c.set_line_width(w); c.set_source_rgba(1, 1, 1, a); c.stroke()
    for x, y in ((14, 14), (242, 14), (14, 242), (242, 242), (128, 8), (128, 248)):
        r = 22 if x != 128 else 14; forma(c, [(x, y - r), (x + r, y), (x, y + r), (x - r, y)], (1, 1, 1), (.75, .75, .75), contorno=4)


# --- o mapa: sinais de cartógrafo, à pena, e o pergaminho do que ainda não se viu
def _tinta(c, w=13):
    """Traço de pena com uma borda clara, para se ler sobre mato e sobre papel."""
    c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_line_width(w + 13); c.set_source_rgba(.98, .92, .76, .95); c.stroke_preserve(); c.set_line_width(w); c.set_source_rgb(.20, .10, .06); c.stroke()


def _sinal(c, pontos, cor=(.98, .92, .76)):
    c.move_to(*pontos[0]); [c.line_to(*p) for p in pontos[1:]]; c.close_path(); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_width(26); c.set_source_rgba(.98, .92, .76, .95); c.stroke_preserve(); c.set_line_width(13); c.set_source_rgb(.20, .10, .06); c.stroke_preserve(); c.set_source_rgb(*cor); c.fill()


def mp_guilda(c): _sinal(c, [(62, 44), (194, 44), (194, 150), (128, 214), (62, 150)], (.95, .72, .22)); _risco(c, [(128, 78), (128, 128)], 18, (.20, .10, .06, 1)); c.arc(128, 160, 11, 0, math.tau); c.set_source_rgb(.20, .10, .06); c.fill()
def mp_oficina(c): _sinal(c, [(34, 84), (222, 84), (206, 124), (158, 134), (158, 170), (190, 204), (66, 204), (98, 170), (98, 134), (60, 122)], (.86, .40, .16))
def mp_casa(c): _sinal(c, [(128, 42), (222, 124), (192, 124), (192, 208), (64, 208), (64, 124), (34, 124)], (.80, .48, .36)); c.rectangle(110, 150, 36, 58); c.set_source_rgb(.20, .10, .06); c.fill()
def mp_ruinas(c): _sinal(c, [(50, 212), (50, 110), (72, 62), (128, 40), (184, 62), (206, 110), (206, 212), (160, 212), (160, 122), (128, 92), (96, 122), (96, 212)], (.72, .72, .70))
def mp_masmorra(c): _sinal(c, [(28, 210), (62, 98), (128, 46), (194, 98), (228, 210)], (.50, .44, .44)); c.new_path(); c.arc(128, 168, 34, math.pi, 0); c.line_to(162, 210); c.line_to(94, 210); c.close_path(); c.set_source_rgb(.10, .04, .03); c.fill()
def mp_capela(c): _sinal(c, [(128, 28), (170, 92), (170, 124), (210, 150), (210, 216), (46, 216), (46, 150), (86, 124), (86, 92)], (.66, .68, .76)); c.rectangle(106, 156, 44, 60); c.set_source_rgb(.20, .10, .06); c.fill()
def mp_vestigio(c): c.new_path(); c.move_to(36, 128); c.curve_to(84, 62, 172, 62, 220, 128); c.curve_to(172, 194, 84, 194, 36, 128); c.close_path(); c.set_line_width(26); c.set_source_rgba(.98, .92, .76, .95); c.stroke_preserve(); c.set_line_width(13); c.set_source_rgb(.10, .20, .38); c.stroke_preserve(); c.set_source_rgb(.72, .86, 1); c.fill(); c.arc(128, 128, 27, 0, math.tau); c.set_source_rgb(.10, .20, .38); c.fill()
def _fogo(c, quente):
    _sinal(c, [(60, 216), (72, 128), (98, 104), (98, 52), (158, 52), (158, 104), (184, 128), (196, 216)], (.62, .60, .58) if quente else (.42, .42, .44))
    c.new_path(); c.arc(128, 176, 30, math.pi, 0); c.line_to(158, 210); c.line_to(98, 210); c.close_path(); c.set_source_rgb(*((1, .58, .12) if quente else (.07, .07, .09))); c.fill()
    if quente: c.new_path(); c.arc(128, 188, 14, 0, math.tau); c.set_source_rgb(1, .92, .55); c.fill()
def mp_fornalha(c): _fogo(c, True)
def mp_fornalha_fria(c): _fogo(c, False)
def mp_marca(c): _sinal(c, [(86, 232), (86, 30), (98, 30), (206, 72), (98, 118), (98, 232)], (.88, .16, .10))
def mp_certo(c): _sinal(c, [(128, 236), (62, 138), (54, 96), (78, 48), (128, 28), (178, 48), (202, 96), (194, 138)], (.30, .62, .86)); c.arc(128, 98, 27, 0, math.tau); c.set_source_rgb(.95, .97, 1); c.fill()
def mp_boato(c):
    c.arc(128, 128, 84, 0, math.tau); c.set_source_rgba(.16, .10, .30, .55); c.fill_preserve(); c.set_line_width(13); c.set_dash([30, 20]); c.set_source_rgb(.80, .70, 1); c.stroke(); c.set_dash([])
    c.new_path(); c.arc(128, 106, 28, math.pi * .95, math.pi * 2.28); c.line_to(128, 148); c.set_line_width(17); c.set_source_rgb(.95, .90, 1); c.stroke(); c.arc(128, 178, 11, 0, math.tau); c.fill()
def mp_ouvido(c): _sinal(c, [(50, 60), (206, 60), (206, 158), (142, 158), (100, 208), (104, 158), (50, 158)], (.62, .46, .84)); [_risco(c, [(80, y), (x, y)], 11, (.16, .08, .26, 1)) for y, x in ((90, 176), (124, 150))]
def mp_alvo(c): forma(c, [(128, 26), (214, 128), (128, 230), (42, 128)], (1, .92, .50), (.96, .66, .14), contorno=14)


def mp_area(c):
    """Em branco, para o jogo tingir: miolo quase transparente e borda tracejada."""
    g = cairo.RadialGradient(128, 128, 40, 128, 128, 122); g.add_color_stop_rgba(0, 1, 1, 1, .16); g.add_color_stop_rgba(1, 1, 1, 1, .34); c.set_source(g); c.arc(128, 128, 122, 0, math.tau); c.fill()
    c.arc(128, 128, 120, 0, math.tau); c.set_line_width(7); c.set_source_rgba(0, 0, 0, .55); c.stroke(); c.set_dash([17, 11]); c.arc(128, 128, 120, 0, math.tau); c.set_line_width(5); c.set_source_rgba(1, 1, 1, 1); c.stroke(); c.set_dash([])


def pergaminho(c, lado=1024):
    """Papel velho, com montes e matas que o cartógrafo só ouviu contar."""
    import random
    r = random.Random(11); c.set_source_rgb(.60, .49, .33); c.paint()
    for _ in range(900):
        x, y, q = r.random() * lado, r.random() * lado, r.uniform(20, 130); g = cairo.RadialGradient(x, y, 0, x, y, q); t = r.random() < .5
        g.add_color_stop_rgba(0, *((.74, .62, .43) if t else (.44, .33, .20)), r.uniform(.03, .10)); g.add_color_stop_rgba(1, .6, .5, .3, 0); c.set_source(g); c.arc(x, y, q, 0, math.tau); c.fill()
    c.set_line_width(1)
    for _ in range(2600): x, y, a, l = r.random() * lado, r.random() * lado, r.uniform(-.2, .2), r.uniform(6, 34); c.move_to(x, y); c.line_to(x + l * math.cos(a), y + l * math.sin(a)); c.set_source_rgba(.25, .16, .08, r.uniform(.05, .16)); c.stroke()
    c.set_line_width(2.4); c.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(95):
        x, y, e = r.random() * lado, r.random() * lado, r.uniform(9, 20); c.set_source_rgba(.28, .17, .09, .34)
        if r.random() < .45: c.move_to(x - e, y + e * .8); c.line_to(x, y - e); c.line_to(x + e, y + e * .8); c.move_to(x, y - e); c.line_to(x + e * .3, y + e * .2)
        else: c.arc(x, y, e * .6, 2.6, 6.8); c.move_to(x, y + e * .5); c.line_to(x, y + e * 1.1)
        c.stroke()


MAPA = {f.__name__: f for f in (mp_guilda, mp_oficina, mp_casa, mp_ruinas, mp_masmorra, mp_capela, mp_vestigio, mp_fornalha, mp_fornalha_fria, mp_marca, mp_certo, mp_boato, mp_ouvido, mp_alvo, mp_area)}
BOLSA = {f.__name__: f for f in (pele_de_lobo, presa_afiada, ferradura, caco, ic_cabo, ic_guarda_reta, ic_guarda_lua, ic_guarda_asas, ic_guarda_disco, ic_punho_bola, ic_punho_gota, ic_punho_argola, devolvida, espaco, aro, aro_unico)}
BOLSA.update({n: globals()[n] for n in ("nucleo_de_ferro_selvagem", "nucleo_de_minerio", "nucleo_de_brasa", "nucleo_de_runa", "nucleo_do_abismo", "nucleo_primordial", "lasca_do_silencio")})
for q in ("reta", "folha", "larga", "onda", "curva"): BOLSA[f"ic_lamina_{q}"], BOLSA[f"ic_faca_{q}"] = ic_lamina(q, 1), ic_lamina(q, .58)


# ---------------------------------------------------------------- mago, caçador e sacerdotisa
def _linha(c, pontos, larg, cor, contorno=12):
    c.new_path(); c.move_to(*pontos[0]); [c.line_to(*p) for p in pontos[1:]]; c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
    c.set_line_width(larg + contorno); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(larg); c.set_source_rgb(*cor); c.stroke()


def _flecha(c, x, y, ang, e=1.0, cor=(1, .95, .82)):
    c.save(); c.translate(x, y); c.rotate(ang); c.scale(e, e); _linha(c, [(-92, 0), (70, 0)], 9, (.72, .46, .24))
    forma(c, [(60, -20), (112, 0), (60, 20), (72, 0)], (1, 1, 1), ACO, (.50, .58, .70), contorno=7)
    for s in (-1, 1): forma(c, [(-96, 0), (-116, s * 24), (-74, s * 24), (-54, 0)], cor, contorno=6)
    c.restore()


def _sino(c, x, y, e, *cores):
    c.save(); c.translate(x, y); c.scale(e, e); c.new_path(); c.move_to(-12, -62); c.curve_to(-34, -50, -36, -6, -44, 24); c.line_to(-58, 44); c.line_to(58, 44); c.line_to(44, 24)
    c.curve_to(36, -6, 34, -50, 12, -62); c.close_path(); pintar(c, -62, 44, *cores, contorno=8); c.arc(0, 56, 13, 0, math.tau); pintar(c, 43, 69, (1, .90, .55), (.74, .44, .12), contorno=7); c.arc(0, -70, 12, 0, math.tau); pintar(c, -82, -58, (1, .90, .55), (.74, .44, .12), contorno=7); c.restore()


def _pessoa(c, x, y, e, *cores):
    c.save(); c.translate(x, y); c.scale(e, e); c.arc(0, -52, 24, 0, math.tau); pintar(c, -76, -28, *cores, contorno=8)
    c.new_path(); c.move_to(-46, 62); c.curve_to(-46, -10, -30, -22, 0, -22); c.curve_to(30, -22, 46, -10, 46, 62); c.close_path(); pintar(c, -22, 62, *cores, contorno=8); c.restore()


# ---------------------------------------------------------------- o que sai da forja e não é lâmina (tela da oficina, 31/12/2026)
MADEIRA = ((.80, .52, .28), (.42, .24, .11))


def ic_cajado(c):
    """A ponteira de ferro na ponta da madeira, com a brasa no meio dela."""
    _linha(c, [(46, 226), (158, 94)], 20, MADEIRA[0]); _linha(c, [(52, 219), (150, 103)], 5, MADEIRA[1], contorno=0)
    forma(c, [(132, 104), (124, 70), (150, 32), (206, 22), (232, 52), (222, 104), (186, 130), (152, 122)], (1, 1, 1), ACO, (.42, .48, .58), contorno=8)
    c.new_path(); c.arc(180, 76, 24, 0, math.tau); pintar(c, 52, 100, (1, .93, .55), (1, .50, .12), (.72, .16, .04), contorno=6)


def ic_arco(c):
    """Duas lâminas que vergam, a empunhadura e a corda."""
    c.new_path(); c.move_to(62, 28); c.line_to(228, 194); c.set_line_width(9); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(4); c.set_source_rgb(1, .96, .84); c.stroke()
    for larg, cor in ((38, ESCURO), (22, (.80, .86, .93))):
        c.new_path(); c.move_to(62, 28); c.curve_to(34, 116, 140, 222, 228, 194); c.set_line_width(larg); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*cor); c.stroke()
    _linha(c, [(82, 132), (124, 174)], 28, MADEIRA[0]); _linha(c, [(92, 142), (114, 164)], 6, MADEIRA[1], contorno=0)


def ic_sino(c): _sino(c, 128, 132, 1.36, (1, 1, 1), ACO, (.46, .52, .62))


def ic_barra(c):
    """Um lingote claro: o jogo o tinge com a cor de cada metal."""
    forma(c, [(66, 92), (196, 92), (236, 186), (24, 186)], (.88, .88, .88), (.52, .52, .52)); forma(c, [(76, 92), (188, 92), (176, 116), (90, 116)], (1, 1, 1), (.90, .90, .90), contorno=0)


def couro_da_loba(c):
    """A tira de couro com o nó de quem cuidou dela."""
    _linha(c, [(40, 196), (104, 138), (152, 118), (216, 60)], 34, (.70, .68, .66)); _linha(c, [(44, 192), (106, 136), (152, 116), (212, 64)], 5, (.42, .40, .40), contorno=0)
    _linha(c, [(128, 128), (96, 214)], 20, (.62, .60, .58)); _linha(c, [(128, 128), (176, 208)], 20, (.62, .60, .58))
    c.new_path(); c.arc(128, 128, 32, 0, math.tau); pintar(c, 96, 160, (.88, .86, .84), (.48, .46, .46))


def ic_coracao(c):
    """A Vitalidade. Claro, para o jogo tingir como os outros atributos."""
    c.new_path(); c.move_to(128, 226); c.curve_to(18, 150, 22, 44, 84, 40); c.curve_to(110, 40, 126, 62, 128, 80); c.curve_to(130, 62, 146, 40, 172, 40); c.curve_to(234, 44, 238, 150, 128, 226); c.close_path()
    pintar(c, 40, 226, (1, 1, 1), ACO, (.46, .52, .62)); c.new_path(); c.arc(84, 92, 24, math.pi, math.pi * 1.6); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(11); c.set_source_rgba(1, 1, 1, .9); c.stroke()


def ic_bicho(c):
    """Um bicho de perfil, claro, para tingir: o outro lado da régua de distância."""
    forma(c, [(20, 196), (34, 120), (58, 76), (112, 66), (160, 72), (182, 34), (196, 62), (212, 36), (216, 80), (246, 116), (238, 138), (200, 146), (190, 200), (164, 200), (158, 152), (86, 154), (74, 200), (46, 200), (46, 164)], (1, 1, 1), (.80, .80, .80), contorno=8)


def ic_jeito(c):
    """Um caminho que se abre em dois: a escolha do nível 7."""
    for larg, cor in ((40, ESCURO), (20, (1, .84, .42))):
        for s in (-1, 1):
            c.new_path(); c.move_to(128, 222); c.line_to(128, 150); c.curve_to(128, 100, 128 + s * 30, 84, 128 + s * 66, 72); c.set_line_width(larg); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_source_rgb(*cor); c.stroke()
    for s in (-1, 1): forma(c, [(128 + s * 54, 36), (128 + s * 106, 60), (128 + s * 68, 104)], (1, .94, .70), (1, .72, .26), contorno=7)


def lasca_da_lamina(c):
    """Um pedaço comprido de lâmina, quebrado nas duas pontas."""
    forma(c, [(52, 214), (40, 178), (150, 52), (196, 30), (222, 44), (206, 92), (92, 218), (76, 198)], (.92, .96, 1), (.50, .56, .66), contorno=9)
    forma(c, [(70, 186), (168, 74), (200, 48), (186, 84), (88, 196)], (1, 1, 1), (.78, .84, .92), contorno=0)
    _linha(c, [(96, 170), (118, 190)], 5, (.35, .30, .30), contorno=0); _linha(c, [(150, 108), (170, 126)], 5, (.35, .30, .30), contorno=0)


def pedra_da_conta(c):
    """Uma pedra redonda com os riscos da conta. O último ficou pela metade."""
    c.new_path(); c.arc(128, 130, 90, 0, math.tau); pintar(c, 40, 220, (.74, .71, .67), (.34, .31, .29))
    for i, alto in enumerate((46, 46, 46, 46, 20)): _linha(c, [(76 + i * 26, 108), (72 + i * 26, 108 + alto)], 9, (.13, .11, .10), contorno=0)
    _linha(c, [(62, 150), (166, 112)], 8, (.13, .11, .10), contorno=0)


def caveira(c):
    """A caveira de quem é elite ou chefe: osso claro com contorno escuro, para ler pequena por cima da criatura."""
    c.new_path(); c.move_to(128, 22); c.curve_to(192, 22, 226, 66, 222, 118); c.curve_to(220, 146, 204, 162, 186, 170); c.line_to(184, 214); c.curve_to(168, 232, 88, 232, 72, 214); c.line_to(70, 170)
    c.curve_to(52, 162, 36, 146, 34, 118); c.curve_to(30, 66, 64, 22, 128, 22); c.close_path(); pintar(c, 22, 230, (.99, .96, .88), (.74, .68, .56), contorno=14)
    for s in (-1, 1): c.save(); c.translate(128 + s * 44, 122); c.rotate(s * .22); c.scale(1, .92); c.arc(0, 0, 29, 0, math.tau); c.restore(); c.set_source_rgb(.10, .05, .05); c.fill()
    forma(c, [(128, 148), (143, 178), (113, 178)], (.10, .05, .05), contorno=0)
    for x in (100, 128, 156): _linha(c, [(x, 196), (x, 222)], 8, (.10, .05, .05), contorno=0)


BOLSA.update({f.__name__: f for f in (ic_cajado, ic_arco, ic_sino, ic_barra, ic_coracao, ic_bicho, ic_jeito, couro_da_loba, lasca_da_lamina, pedra_da_conta, caveira)})


def dardo_de_brasa(c):
    fundo(c, (.92, .42, .12), (.28, .05, .03)); c.save(); c.translate(148, 108); c.rotate(.78)
    for x, e, cor in ((0, 1.30, ((1, .50, .10), (.80, .12, .04))), (0, .82, ((1, .92, .55), (1, .55, .10)))): chama(c, x, 30, e, *cor)
    c.restore(); c.arc(112, 148, 20, 0, math.tau); c.set_source_rgba(1, 1, .92, .9); c.fill()


def colher_o_calor(c):
    fundo(c, (.20, .42, .60), (.04, .09, .18))
    for k in range(3): a = k * math.tau / 3 - .5; arco(c, 128, 128, 88, a, a + 1.35, 13, (1, .62, .22)); x, y = 128 + 88 * math.cos(a), 128 + 88 * math.sin(a); c.arc(x, y, 13, 0, math.tau); pintar(c, y - 13, y + 13, (1, .95, .7), contorno=6)
    chama(c, 128, 136, .62, (1, .95, .6), (1, .50, .08))


def chuva_de_forja(c):
    fundo(c, (.62, .20, .12), (.14, .03, .05)); c.save(); c.translate(128, 208); c.scale(1, .34); c.arc(0, 0, 98, 0, math.tau); c.set_line_width(26); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(13); c.set_source_rgb(1, .66, .2); c.stroke(); c.restore()
    for x, y, e in ((74, 104, .62), (134, 74, .86), (192, 118, .58), (112, 160, .46), (172, 172, .40)): c.save(); c.translate(x, y); c.rotate(math.pi + .22); chama(c, 0, 0, e, (1, .55, .12), (1, .90, .5)); c.restore()


def passo_de_cinza(c):
    fundo(c, (.46, .42, .46), (.10, .08, .11))
    for x, a in ((60, .28), (98, .52)): c.push_group(); _pessoa(c, x, 140, 1.02, (.80, .72, .70), (.46, .38, .40)); c.pop_group_to_source(); c.paint_with_alpha(a)
    _pessoa(c, 162, 136, 1.12, (1, .84, .52), (.90, .34, .10))
    for x, y, r in ((36, 206, 7), (62, 222, 5), (92, 214, 8), (28, 168, 5), (120, 226, 5)): c.arc(x, y, r, 0, math.tau); c.set_source_rgb(1, .55, .18); c.fill()


def ultima_fornalha(c):
    fundo(c, (1, .62, .18), (.46, .07, .03))
    for k in range(12): a = k * math.tau / 12; r = 112 if k % 2 else 84; forma(c, [(128 + 42 * math.cos(a - .20), 130 + 42 * math.sin(a - .20)), (128 + r * math.cos(a), 130 + r * math.sin(a)), (128 + 42 * math.cos(a + .20), 130 + 42 * math.sin(a + .20))], (1, .90, .5), (1, .42, .06), contorno=6)
    c.arc(128, 130, 52, 0, math.tau); pintar(c, 78, 182, (1, 1, .9), (1, .78, .28), contorno=8); chama(c, 128, 138, .42, (1, .60, .10), (.86, .14, .04))


def flecha_certeira(c): fundo(c, (.28, .50, .24), (.05, .13, .07)); [arco(c, 128, 128, r, 0, math.tau, 9, cor) for r, cor in ((92, (.95, .92, .78)), (56, (.95, .92, .78)))]; c.arc(128, 128, 20, 0, math.tau); pintar(c, 108, 148, (1, .50, .28), (.74, .12, .08), contorno=6); _flecha(c, 104, 152, -.785, .92)


def marcar_a_presa(c):
    fundo(c, (.56, .24, .20), (.15, .04, .05)); forma(c, [(70, 74), (96, 128), (160, 128), (186, 74), (190, 138), (166, 190), (128, 222), (90, 190), (66, 138)], (.62, .58, .60), (.28, .25, .29))
    for s in (-1, 1): forma(c, [(128 + s * 18, 148), (128 + s * 46, 136), (128 + s * 40, 158)], (1, .86, .3), contorno=4)
    for k in range(4): a = k * math.pi / 2 + .785; arco(c, 128, 134, 100, a - .42, a + .42, 11, (1, .84, .38))


def laco(c):
    fundo(c, (.48, .40, .20), (.13, .09, .04)); _linha(c, [(128, 18), (128, 96)], 14, (.86, .70, .42)); c.save(); c.translate(128, 156); c.scale(1, .62); c.arc(0, 0, 78, -1.2, 4.4); c.restore()
    c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(28); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(15); c.set_source_rgb(.92, .76, .46); c.stroke(); bola_ = (128, 102); c.arc(*bola_, 18, 0, math.tau); pintar(c, 84, 120, (1, .86, .55), (.66, .44, .20), contorno=7)
    for x, h in ((34, 54), (58, 80), (200, 76), (226, 50)): forma(c, [(x - 9, 240), (x + 4, 240 - h), (x + 11, 240)], (.60, .80, .36), (.22, .40, .14), contorno=5)


def salto_para_tras(c): fundo(c, (.24, .46, .56), (.05, .12, .18)); c.new_path(); c.arc_negative(140, 176, 92, -.35, -2.65); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(38); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(22); c.set_source_rgb(1, .95, .80); c.stroke(); forma(c, [(22, 112), (90, 104), (56, 170)], (1, .95, .80), (.96, .72, .28)); _flecha(c, 160, 196, -.10, .62)


def nota_aguda(c): fundo(c, (.42, .34, .66), (.10, .06, .20)); [arco(c, 74, 128, r, -.62, .62, 12, (.86, .80, 1), a) for r, a in ((76, 1), (112, .8), (148, .55))]; _sino(c, 72, 130, .92, (1, .92, .60), (.82, .50, .14))
def canto_morno(c): fundo(c, (.98, .70, .36), (.46, .18, .08)); c.new_path(); c.move_to(128, 216); c.curve_to(26, 150, 30, 58, 88, 54); c.curve_to(112, 54, 126, 74, 128, 88); c.curve_to(130, 74, 144, 54, 168, 54); c.curve_to(226, 58, 230, 150, 128, 216); c.close_path(); pintar(c, 54, 216, (1, .96, .84), (1, .62, .36), (.82, .24, .16)); chama(c, 128, 140, .46, (1, .95, .6), (1, .58, .16))


def repique(c):
    fundo(c, (.34, .58, .42), (.06, .17, .12))
    for x, y, e, a in ((62, 104, .66, -.22), (128, 138, .82, 0), (196, 104, .66, .22)): c.save(); c.translate(x, y); c.rotate(a); _sino(c, 0, 0, e, (1, .94, .66), (.80, .52, .16)); c.restore()


def coro(c):
    fundo(c, (.94, .78, .42), (.34, .20, .08)); [arco(c, 128, 150, r, math.pi * 1.08, math.pi * 1.92, 8, (1, .97, .82), a) for r, a in ((122, .7), (98, 1))]
    for x, e in ((58, .70), (198, .70), (128, .96)): _pessoa(c, x, 166, e, (1, .98, .90), (.86, .66, .40))


def chamar_de_volta(c):
    fundo(c, (.30, .52, .74), (.05, .12, .26)); forma(c, [(98, 20), (158, 20), (204, 236), (52, 236)], (1, .98, .84), (.98, .84, .50), contorno=2); _pessoa(c, 128, 128, .92, (1, 1, 1), (.62, .74, .90))
    for s in (-1, 1): _linha(c, [(128 + s * 34, 120), (128 + s * 74, 74)], 15, (.90, .94, 1))


def guarda(c):
    fundo(c, (.40, .50, .62), (.07, .10, .17)); espada(c, 96, 196, .62, 1.0); espada(c, 160, 196, -.62, 1.0); bola_ = (128, 120); c.new_path(); c.arc(*bola_, 24, 0, math.tau); pintar(c, 96, 144, (1, .97, .82), (1, .70, .28), contorno=8)
    for k in range(6): a = -math.pi / 2 + (k - 2.5) * .42; _linha(c, [(128 + 42 * math.cos(a), 120 + 42 * math.sin(a)), (128 + 66 * math.cos(a), 120 + 66 * math.sin(a))], 8, (1, .90, .60), 7)


def folego(c):
    fundo(c, (.40, .66, .58), (.06, .18, .17)); _pessoa(c, 92, 148, .98, (1, .98, .90), (.62, .80, .70))
    for y, x, r in ((92, 170, 22), (134, 196, 26), (178, 168, 18)): c.new_path(); c.move_to(128, y); c.line_to(x, y); c.arc_negative(x, y - r, r, math.pi / 2, -math.pi * .8); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_width(24); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_line_width(12); c.set_source_rgb(.92, 1, .94); c.stroke()


def passo_para_o_lado(c):
    fundo(c, (.60, .50, .30), (.16, .11, .05)); c.push_group(); _pessoa(c, 72, 138, .92, (1, .92, .74), (.80, .62, .36)); c.pop_group_to_source(); c.paint_with_alpha(.38); _pessoa(c, 184, 138, .98, (1, .99, .92), (.92, .72, .40))
    forma(c, [(92, 206), (150, 206), (150, 188), (190, 216), (150, 244), (150, 226), (92, 226)], (1, .95, .80), (.96, .72, .28), contorno=7)


def reparo_de_campo(c):
    fundo(c, (.72, .40, .20), (.20, .07, .04)); espada(c, 74, 204, .82, 1.0); c.save(); c.translate(158, 92); c.rotate(.5); forma(c, [(-12, 0), (12, 0), (12, 104), (-12, 104)], (.72, .48, .28), (.36, .20, .10), contorno=8); forma(c, [(-52, -34), (52, -34), (52, 14), (-52, 14)], (.98, .99, 1), ACO, (.42, .48, .58), contorno=9); c.restore()
    for a in (2.4, 2.9, 3.4): _linha(c, [(116 + 18 * math.cos(a), 158 + 18 * math.sin(a)), (116 + 46 * math.cos(a), 158 + 46 * math.sin(a))], 8, (1, .86, .42), 6)


DOS_CAMINHOS = (reparo_de_campo, guarda, folego, passo_para_o_lado, dardo_de_brasa, colher_o_calor, chuva_de_forja, passo_de_cinza, ultima_fornalha, flecha_certeira, marcar_a_presa, laco, salto_para_tras, nota_aguda, canto_morno, repique, coro, chamar_de_volta)
# --- as habilidades da árvore do Normal (A1.6b): ícone próprio para cada uma, na cor da classe ---
def _alvo(c, x, y, r, cor=(1, .86, .4)):
    for k, f in enumerate((1, .62, .28)): arco(c, x, y, r * f, 0, math.tau, 8, cor, 1 - .15 * k)


def golpe_de_abertura(c):
    fundo(c, (.80, .30, .18), (.22, .05, .05)); espada(c, 96, 190, .55, .95)
    forma(c, [(150, 50), (176, 96), (214, 70), (196, 126), (232, 150), (180, 156), (160, 206), (146, 150), (110, 130), (150, 118)], (1, .96, .70), (1, .66, .20), contorno=5)


def corte_baixo(c):
    fundo(c, (.74, .34, .16), (.20, .06, .04)); _linha(c, [(40, 188), (216, 188)], 10, (.62, .46, .30), 8)
    arco(c, 128, 104, 98, .35, 2.8, 20, (1, .93, .74)); _pessoa(c, 128, 120, .70, (1, .82, .56), (.80, .44, .20))
    for x in (60, 100, 140, 180): _linha(c, [(x, 214), (x + 18, 214)], 6, (1, .86, .42), 5)


def firmar_o_pe(c):
    fundo(c, (.62, .44, .22), (.16, .10, .05)); forma(c, [(60, 178), (196, 178), (212, 226), (44, 226)], (.50, .34, .20), (.24, .14, .08), contorno=6)
    forma(c, [(100, 52), (156, 52), (166, 132), (190, 172), (66, 172), (90, 132)], (1, .96, .84), (.80, .62, .40), contorno=7)
    for x in (62, 128, 194): _linha(c, [(x, 226), (x, 244)], 8, (1, .86, .42), 6)


def golpe_no_pesado(c):
    fundo(c, (.80, .50, .16), (.22, .10, .04)); espada(c, 128, 190, 0, 1.0)
    for a in (-2.4, -1.57, -.74): _linha(c, [(128 + 60 * math.cos(a), 74 + 60 * math.sin(a)), (128 + 96 * math.cos(a), 74 + 96 * math.sin(a))], 9, (1, .90, .50), 7)
    arco(c, 128, 218, 44, math.pi, math.tau, 12, (.78, 1, .82))


def brecha(c):
    fundo(c, (.78, .22, .20), (.20, .03, .06)); forma(c, [(40, 70), (110, 70), (128, 126), (146, 70), (216, 70), (216, 188), (150, 188), (128, 134), (106, 188), (40, 188)], (.64, .60, .62), (.26, .22, .26), contorno=7)
    forma(c, [(114, 70), (142, 70), (134, 128), (128, 150), (122, 128)], (1, .94, .62), (1, .50, .16), contorno=5)


def desafio(c):
    fundo(c, (.84, .40, .14), (.24, .07, .03)); _pessoa(c, 128, 150, 1.0, (1, .92, .72), (.88, .50, .24))
    _linha(c, [(176, 124), (210, 60)], 18, (1, .90, .64)); [arco(c, 128, 128, r, -1.2, -.2, 9, (1, .86, .4), a) for r, a in ((96, 1), (122, .65))]


def por_se_na_frente(c):
    fundo(c, (.26, .46, .74), (.05, .10, .26)); c.push_group(); _pessoa(c, 74, 150, .82, (.86, .90, 1), (.50, .60, .84)); c.pop_group_to_source(); c.paint_with_alpha(.5)
    forma(c, [(124, 46), (206, 66), (206, 140), (165, 214), (124, 140)], (1, .98, .86), (.62, .72, .92), contorno=8); _linha(c, [(165, 70), (165, 190)], 8, (1, .86, .46), 6)


def muralha(c):
    fundo(c, (.40, .46, .58), (.08, .10, .18))
    for y in (70, 118, 166):
        for k, x in enumerate((26, 100, 174) if (y // 48) % 2 else (-12, 62, 136, 210)): forma(c, [(x, y), (x + 68, y), (x + 68, y + 42), (x, y + 42)], (.86, .88, .94), (.46, .52, .64), contorno=5)
    forma(c, [(60, 40), (196, 40), (196, 100), (128, 150), (60, 100)], (1, .88, .48), (.74, .44, .12), contorno=7)


def pancada_no_escudo(c):
    fundo(c, (.30, .50, .78), (.06, .12, .28)); forma(c, [(58, 52), (170, 52), (170, 150), (114, 216), (58, 150)], (1, .98, .86), (.60, .72, .94), contorno=8)
    for a in (-.7, -.2, .3): _linha(c, [(186 + 20 * math.cos(a), 128 + 20 * math.sin(a)), (186 + 56 * math.cos(a), 128 + 56 * math.sin(a))], 10, (1, .92, .52), 7)


def ficar(c):
    fundo(c, (.80, .30, .24), (.20, .04, .06)); c.new_path(); c.move_to(128, 218); c.curve_to(34, 150, 38, 62, 92, 58); c.curve_to(114, 58, 126, 76, 128, 90); c.curve_to(130, 76, 142, 58, 164, 58); c.curve_to(218, 62, 222, 150, 128, 218); c.close_path()
    pintar(c, 58, 218, (.36, .30, .34), (.14, .10, .14)); c.save(); c.rectangle(0, 176, 256, 80); c.clip(); c.new_path(); c.move_to(128, 218); c.curve_to(34, 150, 38, 62, 92, 58); c.curve_to(114, 58, 126, 76, 128, 90); c.curve_to(130, 76, 142, 58, 164, 58); c.curve_to(218, 62, 222, 150, 128, 218); c.close_path(); pintar(c, 176, 218, (1, .60, .40), (.86, .18, .14)); c.restore()
    arco(c, 128, 134, 112, -.55, .55, 7, (1, .92, .62), .8); arco(c, 128, 134, 112, math.pi - .55, math.pi + .55, 7, (1, .92, .62), .8)


def brasa_lenta(c):
    fundo(c, (.84, .32, .10), (.22, .05, .03)); chama(c, 128, 126, .80, (1, .62, .14), (.84, .16, .04))
    for x, y in ((72, 214), (110, 226), (150, 218), (188, 224)): c.arc(x, y, 7, 0, math.tau); c.set_source_rgb(1, .72, .26); c.fill()
    _linha(c, [(44, 232), (212, 232)], 6, (1, .60, .20), 5)


def esfriar(c):
    fundo(c, (.30, .62, .80), (.05, .14, .26))
    for k in range(6):
        a = k * math.pi / 3; _linha(c, [(128, 128), (128 + 94 * math.cos(a), 128 + 94 * math.sin(a))], 11, (.88, .98, 1), 8)
        for s in (-1, 1): _linha(c, [(128 + 60 * math.cos(a), 128 + 60 * math.sin(a)), (128 + 80 * math.cos(a + s * .5), 128 + 80 * math.sin(a + s * .5))], 7, (.88, .98, 1), 6)
    c.arc(128, 128, 14, 0, math.tau); pintar(c, 114, 142, (1, 1, 1), (.70, .90, 1), contorno=5)


def muro_de_calor(c):
    fundo(c, (.84, .30, .10), (.22, .04, .03))
    for x, e in ((46, .46), (92, .60), (140, .66), (188, .50)): chama(c, x + 16, 176, e, (1, .66, .16), (.86, .16, .04))
    _linha(c, [(24, 214), (232, 214)], 14, (.50, .26, .14), 10)


def calor_emprestado(c):
    fundo(c, (.86, .44, .14), (.24, .08, .03)); chama(c, 78, 128, .62, (1, .64, .16), (.86, .16, .04)); _pessoa(c, 184, 150, .74, (1, .94, .78), (.86, .60, .36))
    forma(c, [(116, 112), (150, 112), (150, 98), (178, 128), (150, 158), (150, 144), (116, 144)], (1, .95, .80), (.96, .72, .28), contorno=6)


def armadilha(c):
    fundo(c, (.44, .42, .20), (.12, .10, .04)); forma(c, [(20, 170), (236, 170), (236, 214), (20, 214)], (.52, .36, .22), (.24, .15, .08), contorno=6)
    for k in range(7):
        x = 32 + k * 32; forma(c, [(x, 170), (x + 16, 170), (x + 8, 98)] if k % 2 else [(x, 170), (x + 16, 170), (x + 8, 122)], (1, .96, .86), (.60, .62, .70), contorno=4)
    arco(c, 128, 170, 96, math.pi, math.tau, 8, (.88, .72, .44), .8)


def flecha_que_atravessa(c):
    fundo(c, (.30, .56, .26), (.06, .14, .07)); _flecha(c, 128, 128, 0, 1.18)
    for x, e in ((60, .5), (198, .5)): c.push_group(); _flecha(c, x, 170, 0, e, (.8, .9, .7)); c.pop_group_to_source(); c.paint_with_alpha(.6)
    for x in (82, 128, 174): c.arc(x, 82, 15, 0, math.tau); c.set_source_rgb(*ESCURO); c.stroke_preserve(); c.set_source_rgb(.86, .30, .22); c.fill()


def ler_o_rastro(c):
    fundo(c, (.42, .52, .26), (.10, .14, .05))
    for x, y, a in ((60, 190, -.4), (110, 150, .2), (160, 112, -.3), (206, 70, .25)):
        c.save(); c.translate(x, y); c.rotate(a); c.new_path(); c.save(); c.scale(1, 1.4); c.arc(0, 0, 18, 0, math.tau); c.restore(); pintar(c, -26, 26, (1, .94, .78), (.56, .40, .22), contorno=5)
        [(c.arc(dx, -34, 7, 0, math.tau), pintar(c, -42, -26, (1, .94, .78), (.56, .40, .22), contorno=3)) for dx in (-13, 0, 13)]; c.restore()


def nota_grave(c):
    fundo(c, (.34, .26, .60), (.07, .04, .18)); [arco(c, 74, 140, r, -.7, .7, 15, (.74, .66, 1), a) for r, a in ((70, 1), (108, .85), (146, .6))]; _sino(c, 72, 144, 1.1, (1, .86, .46), (.72, .42, .12))
    forma(c, [(192, 92), (222, 92), (222, 140), (240, 140), (207, 184), (174, 140), (192, 140)], (1, .96, .76), (.96, .66, .22), contorno=5)


def sino_de_alerta(c):
    fundo(c, (.56, .40, .76), (.12, .07, .26)); _sino(c, 128, 134, 1.2, (1, .92, .60), (.80, .48, .14))
    arco(c, 128, 128, 110, -2.2, -.94, 9, (.86, .96, 1), .9); arco(c, 128, 128, 110, .94, 2.2, 9, (.86, .96, 1), .9)


def silencio_antes_da_cura(c):
    fundo(c, (.40, .54, .72), (.07, .12, .26)); _sino(c, 128, 128, 1.1, (.86, .90, 1), (.50, .56, .78)); _linha(c, [(52, 52), (204, 204)], 17, (1, .88, .52), 11)
    forma(c, [(184, 56), (200, 56), (200, 78), (222, 78), (222, 94), (200, 94), (200, 116), (184, 116), (184, 94), (162, 94), (162, 78), (184, 78)], (.78, 1, .82), (.30, .74, .44), contorno=4)


NORMAL = (golpe_de_abertura, corte_baixo, firmar_o_pe, golpe_no_pesado, brecha, desafio, por_se_na_frente, muralha, pancada_no_escudo, ficar, brasa_lenta, esfriar,
          muro_de_calor, calor_emprestado, armadilha, flecha_que_atravessa, ler_o_rastro, nota_grave, sino_de_alerta, silencio_antes_da_cura)


HABILIDADES = (golpe_firme, investida, lamina_ressoante, brasa_na_lamina, martelo_de_batalha, olhar_do_armeiro, couraca_de_ferro, *DOS_CAMINHOS, *NORMAL)
PECAS = (moldura_mapa, ponto, seta, moeda, brilho, martelo)

if __name__ == "__main__":
    SAIDA.mkdir(parents=True, exist_ok=True)
    if "--so" in sys.argv:                              # só estes, para um ícone novo não reescrever os outros cem
        for nome in sys.argv[sys.argv.index("--so") + 1:]:
            s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N); BOLSA[nome](cairo.Context(s)); s.write_to_png(str(SAIDA / f"{nome}.png"))
        sys.exit()
    folha = cairo.ImageSurface(cairo.FORMAT_ARGB32, (N + 16) * 6, (N + 16) * math.ceil((len(HABILIDADES) + len(PECAS)) / 6))
    f = cairo.Context(folha); f.set_source_rgb(.25, .32, .22); f.paint()
    for i, d in enumerate(HABILIDADES + PECAS):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N)
        c = cairo.Context(s)
        d(c)
        if d in HABILIDADES:
            acabar(c)
        s.write_to_png(str(SAIDA / f"{d.__name__}.png"))
        f.set_source_surface(s, (i % 6) * (N + 16) + 8, (i // 6) * (N + 16) + 8); f.paint()
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 1024, 1024); pergaminho(cairo.Context(s)); s.write_to_png(str(SAIDA / "pergaminho.png"))
    for nome, d in {**BOLSA, **MAPA}.items():
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N); d(cairo.Context(s)); s.write_to_png(str(SAIDA / f"{nome}.png"))
    if "--bolsa" in sys.argv:                           # como a bolsa fica no jogo: cor de raridade e lâminas montadas
        W = N + 12; m = cairo.ImageSurface(cairo.FORMAT_ARGB32, W * 7, W * 3); f = cairo.Context(m); f.set_source_rgb(.06, .05, .06); f.paint()
        def por(i, nome, cor=(1, 1, 1), a=1):
            s = cairo.ImageSurface.create_from_png(str(SAIDA / f"{nome}.png")); t = cairo.ImageSurface(cairo.FORMAT_ARGB32, N, N); c = cairo.Context(t)
            c.set_source_surface(s); c.paint(); c.set_operator(cairo.OPERATOR_MULTIPLY); c.set_source_rgb(*cor); c.paint(); c.set_operator(cairo.OPERATOR_DEST_IN); c.set_source_surface(s); c.paint()
            f.set_source_surface(t, i % 7 * W + 6, i // 7 * W + 6); f.paint_with_alpha(a)
        R = {"n": (.8, .78, .7), "i": (.4, .9, .5), "r": (.4, .7, 1), "e": (.8, .45, 1), "l": (1, .7, .25)}
        lam = lambda i, l, g, p, aco, metal, r, t="lamina": (por(i, "espaco"), por(i, "brilho", R[r], .45), por(i, f"ic_{t}_{l}", aco), por(i, "ic_cabo"), por(i, "ic_punho_" + p, metal), por(i, "ic_guarda_" + g, metal), por(i, "aro", R[r]))
        por(0, "espaco"); por(0, "brilho", R["e"], .6); por(0, "devolvida"); por(0, "aro_unico", R["e"])
        lam(1, "curva", "lua", "argola", (.85, .9, 1), (.9, .7, .35), "r"); lam(2, "onda", "asas", "gota", (.65, .62, .6), (.6, .4, .25), "i"); lam(3, "larga", "reta", "bola", (.72, .74, .78), (.85, .86, .9), "n"); lam(4, "folha", "disco", "argola", (.9, .95, 1), (.3, .3, .33), "l"); lam(5, "reta", "lua", "gota", (.8, .85, .9), (.9, .6, .35), "i", "faca")
        for i, (n, r) in enumerate((("pele_de_lobo", "n"), ("presa_afiada", "i"), ("nucleo_de_ferro_selvagem", "r"), ("nucleo_de_minerio", "i"), ("nucleo_de_brasa", "e"), ("nucleo_de_runa", "r"), ("nucleo_do_abismo", "e"), ("nucleo_primordial", "l"), ("ferradura", "n"), ("caco", "n"))):
            por(6 + i, "espaco"); por(6 + i, "brilho", R[r], .4); por(6 + i, n); por(6 + i, "aro", R[r])
        por(16, "espaco"); m.write_to_png(sys.argv[sys.argv.index("--bolsa") + 1])
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, BL, BA); bancada(cairo.Context(s)); s.write_to_png(str(SAIDA / "bancada.png"))
    if "--folha" in sys.argv:
        folha.write_to_png(sys.argv[sys.argv.index("--folha") + 1])
