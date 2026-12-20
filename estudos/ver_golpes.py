"""Desenha os golpes da espada num manequim, lendo as poses direto de BonecoAnim.cpp, sem abrir o Unreal.

Serve para ver se dois gestos se parecem e se a lâmina atravessa o corpo. Não mostra armadura, capa nem o peso do movimento: isso, só no jogo.
Uso: python3 -m estudos.ver_golpes saida.png      (precisa de cairocffi)
"""
import math
import re
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parents[1] / "cliente-unreal" / "Source" / "Cardinal"
NUM = r"-?\d+\.?\d*"
PASSO = re.compile(r"Passo_\((%s)f, (%s)f, " % (NUM, NUM) + ", ".join([r"FVector\((%s), (%s), (%s)\)" % (NUM, NUM, NUM)] * 4) + r"\)")
MOSTRAR = ("Descendente", "Reves", "Arco", "Estocada", "Firme", "Arremeter", "Ressoar", "Volta", "Acender", "Martelar", "Aparar", "Respirar", "Consertar", "Lancar", "Atirar", "Brasa", "Mirar", "Nota", "Lacar", "Acalmar", "Repicar", "Coralizar", "Chamar")


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def ler():
    """(nomes dos golpes, golpes, guardas, preparos): o que o jogo lê, lido do mesmo lugar."""
    c = (AQUI / "BonecoAnim.cpp").read_text(encoding="utf-8")
    h = (AQUI / "BonecoAnim.h").read_text(encoding="utf-8")
    nomes = re.search(r"enum class EGolpe : uint8 \{ Nenhum, (.*?) \}", h).group(1).split(", ")
    preparos = re.search(r"enum class EPreparo : uint8 \{ Nenhum, (.*?) \}", h).group(1).split(", ")

    def passos(t):
        saida = []
        for m in PASSO.finditer(t):
            n = [float(x) for x in m.groups()]
            saida.append({"giro": n[0], "inclina": n[1], "quadril": np.array(n[2:5]), "mao": np.array(n[5:8]), "lamina": unit(np.array(n[8:11])), "outra": np.array(n[11:14])})
        return saida

    def tabela(nome):
        a = c.index(f"{nome}[] = {{")
        return c[a:c.index("};", a)]
    t = tabela("Golpes")
    tempos = [[float(x) for x in m] for m in re.findall(r"\{\{(%s)f, (%s)f, (%s)f\}," % (NUM, NUM, NUM), t)]
    fins = [float(x) for x in re.findall(r"\)\)\}, (%s)f" % NUM, t)]
    p = passos(t)
    assert len(nomes) == len(tempos) == len(fins) and len(p) == 3 * len(nomes), (len(nomes), len(tempos), len(fins), len(p))
    golpes = {n: (tempos[i], p[3 * i:3 * i + 3], fins[i]) for i, n in enumerate(nomes)}
    q = passos(tabela("Preparos"))
    assert len(q) == len(preparos)
    return nomes, golpes, passos(tabela("Guardas")), dict(zip(preparos, q))


def entre(a, b, k):
    return {c: a[c] + (b[c] - a[c]) * k for c in a}


def por_fora(a, b, k):
    p = entre(a, b, k)
    oposto = max(0.0, .35 - float(unit(a["lamina"]) @ unit(b["lamina"])))
    desvio = 4 * k * (1 - k) * oposto
    p["lamina"] = unit(p["lamina"] + np.array([-.30, .40, .86]) * desvio)
    p["mao"] = p["mao"] + np.array([-12.0, 18.0, 0]) * desvio
    return p


def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def no_tempo(golpe, guarda, t, de=None):
    tt, c, fim = golpe
    if t < tt[0]: return por_fora(de or guarda, c[0], suave(t / tt[0]))
    if t < tt[1]: return entre(c[0], c[1], ((t - tt[0]) / (tt[1] - tt[0])) ** 2)
    if t < tt[2]: return entre(c[1], c[2], 1 - (1 - (t - tt[1]) / (tt[2] - tt[1])) ** 2.2)
    return por_fora(c[2], guarda, suave((t - tt[2]) / (fim - tt[2])))


def junta(s, alvo, a, b, polo):
    """Dois ossos até o alvo. Devolve (meio, fim, quanto faltou)."""
    vai = alvo - s
    d, falta = unit(vai), max(0.0, float(np.linalg.norm(vai)) - (a + b) * .985)
    l = min(max(float(np.linalg.norm(vai)), 18.0), (a + b) * .985)
    polo = unit(polo - d * (polo @ d))
    x = (a * a - b * b + l * l) / (2 * l)
    return s + d * x + polo * math.sqrt(max(0.0, a * a - x * x)), s + d * l, falta


def corpo(p):
    """As juntas de uma pessoa de 1,80 m nesta pose: frente +Y, lado direito -X."""
    g, i = math.radians(p["giro"]), math.radians(p["inclina"])
    rz = lambda a: np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    rx = np.array([[1, 0, 0], [0, math.cos(-i), -math.sin(-i)], [0, math.sin(-i), math.cos(-i)]])
    bacia = np.array([0, 0, 96.0]) + p["quadril"]
    tronco = rz(g) @ rx
    j = {"bacia": bacia, "peito": bacia + tronco @ [0, 0, 46.0], "cabeca": bacia + tronco @ [0, 0, 46.0] + rz(g * .2) @ [0, 3, 22.0]}
    faltas = []
    for lado, s in (("r", -1), ("l", 1)):
        ombro = bacia + tronco @ [s * 18.0, 0, 44.0]
        alvo = p["mao"] if s < 0 else p["outra"]
        cot, mao, f = junta(ombro, alvo, 28, 27, np.array([-.62, -.45, -.64]) if s < 0 else np.array([.30, -.25, -.92]))
        quadril = bacia + rz(g * .35) @ [s * 10.0, 0, -4]
        joelho, pe, _ = junta(quadril, np.array([s * 14.0, -18.0 if s < 0 else 20.0, 9]), 44, 43, np.array([s * .25, 1.0, 0]))
        j |= {"ombro_" + lado: ombro, "cotovelo_" + lado: cot, "mao_" + lado: mao, "coxa_" + lado: quadril, "joelho_" + lado: joelho, "pe_" + lado: pe}
        faltas.append(f)
    j["cabo"], j["ponta"] = j["mao_r"] - unit(p["lamina"]) * 12, j["mao_r"] + unit(p["lamina"]) * 88
    return j, faltas


def perto(j):
    """Quanto a lâmina chega perto do eixo do tronco e da cabeça, em cm: menos de 11 entra na armadura."""
    menor = 999.0
    for a, b in (("bacia", "peito"), ("peito", "cabeca")):
        for u in np.linspace(.18, 1, 28):
            x = j["mao_r"] + (j["ponta"] - j["mao_r"]) * u
            e = j[b] - j[a]
            k = min(1.0, max(0.0, float((x - j[a]) @ e / (e @ e))))
            menor = min(menor, float(np.linalg.norm(x - j[a] - e * k)))
    return menor


def desenhar(ctx, j, x0, y0, esc, rumo):
    a = math.radians(rumo)
    def tela(p):
        return x0 + esc * (p[0] * math.cos(a) + p[1] * math.sin(a)), y0 - esc * (p[2] + .18 * (p[1] * math.cos(a) - p[0] * math.sin(a)))
    def linha(nomes, cor, larg):
        ctx.set_source_rgb(*cor); ctx.set_line_width(larg * esc); ctx.set_line_cap(1); ctx.set_line_join(1)
        for k, n in enumerate(nomes): (ctx.line_to if k else ctx.move_to)(*tela(j[n]))
        ctx.stroke()
    esq, dir_, meio = (.42, .52, .68), (.86, .62, .38), (.66, .68, .72)
    linha(["coxa_l", "joelho_l", "pe_l"], esq, 11); linha(["ombro_l", "cotovelo_l", "mao_l"], esq, 8)
    linha(["bacia", "peito"], meio, 25); linha(["ombro_l", "ombro_r"], meio, 12)
    linha(["coxa_r", "joelho_r", "pe_r"], dir_, 11)
    ctx.set_source_rgb(*meio); ctx.arc(*tela(j["cabeca"]), 11 * esc, 0, 7); ctx.fill()
    linha(["cabo", "ponta"], (.97, .97, 1), 4.5); linha(["ombro_r", "cotovelo_r", "mao_r"], dir_, 8)


def main():
    import cairocffi as cairo
    nomes, golpes, guardas, preparos = ler()
    guarda = guardas[1]
    entrada = {"Ressoar": "Ressoar", "Martelar": "Martelar", "Consertar": "Consertar"}
    W, H, esc, colunas = 190, 215, .80, 6
    filas = [n for n in MOSTRAR if n in golpes]
    meia = (len(filas) + 1) // 2
    img = cairo.ImageSurface(cairo.FORMAT_RGB24, 2 * colunas * W, meia * H)
    ctx = cairo.Context(img); ctx.set_source_rgb(.11, .12, .15); ctx.paint()
    for i, n in enumerate(filas):
        g = golpes[n]; tt, _, fim = g
        de = preparos[entrada[n]] if n in entrada else golpes["Ressoar"][1][2] if n == "Volta" else None
        x, y = (i // meia) * colunas * W, (i % meia) * H
        pior, falta = 999.0, 0.0
        for t in np.linspace(0, fim, 90):
            j, f = corpo(no_tempo(g, guarda, t, de)); pior = min(pior, perto(j)); falta = max(falta, *f)
        print(f"{n:12s} contato {tt[1]:.2f}s fim {fim:.2f}s  lâmina a {pior:5.1f} cm do corpo  braço falta {falta:4.1f} cm")
        for k, t in enumerate((0, tt[0], (tt[0] + tt[1]) / 2 + .02, tt[1], tt[2], (tt[2] + fim) / 2)):
            j, _ = corpo(no_tempo(g, guarda, t, de))
            desenhar(ctx, j, x + (k + .45) * W, y + H - 22, esc, 35)
        ctx.set_source_rgb(1, .85, .5); ctx.select_font_face("sans"); ctx.set_font_size(17); ctx.move_to(x + 8, y + 20); ctx.show_text(n)
    img.write_to_png(sys.argv[1] if len(sys.argv) > 1 else "golpes.png")


if __name__ == "__main__":
    main()
