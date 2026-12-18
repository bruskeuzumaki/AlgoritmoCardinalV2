"""O que cada caminho leva no corpo: cajado, arco, flecha, báculo e capuz. Tudo original, feito por código.

Uso:  python3 gerar_caminhos.py [--previa previa.png]
As armas nascem na mão (origem no meio do punho) e crescem em +Z; a frente delas é +X, para longe de quem segura.
O capuz segue as regras da armadura (gerar_cena.py): origem na junta da cabeça, -Y é a frente.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gerar_cena as G  # noqa: E402
from gerar_cena import Malha, bloco, bola, material, rot, tubo, vestido  # noqa: E402

LISAS = {"pau_queimado": (.060, .034, .020), "pau_claro": (.34, .23, .13), "ferro_negro": (.040, .040, .046), "latao": (.34, .21, .07), "corda": (.55, .48, .36), "pena": (.62, .58, .50), "escuro": (.008, .008, .010), "couro_do_punho": (.075, .032, .018)}


def torcido(m, z0, z1, raio, volta, n=30, mat=0, fino=.8):
    """Um pau que cresceu torcido: o eixo passeia e os nós engrossam."""
    z = np.linspace(z0, z1, n); t = np.linspace(0, 1, n)
    x, y = volta * np.sin(t * 7.1 + .4) * np.sin(t * math.pi), volta * np.cos(t * 5.3) * np.sin(t * math.pi)
    firme = 1 - np.exp(-(z / .20) ** 2); x, y = x * firme, y * firme                      # no punho ele é reto
    nos = 1 + .20 * np.exp(-((t * 5 % 1 - .5) / .12) ** 2)
    tubo(m, np.stack([x, y, z], 1), raio * (1 - (1 - fino) * t) * nos, 9, mat, .5)


def cajado(mats):
    """0 pau queimado, 1 ferro negro, 2 latão, 3 núcleo. Garras de ferro seguram uma brasa que o jogo acende conforme o calor."""
    m = Malha(); torcido(m, -.98, .66, .019, .016)
    for z in (-.10, .10): tubo(m, [(0, 0, z - .012), (0, 0, z), (0, 0, z + .012)], [.020, .027, .020], 12, 2)
    for z in np.linspace(-.075, .075, 9): tubo(m, [(0, 0, z - .008), (0, 0, z), (0, 0, z + .008)], [.0205, .0235, .0205], 10, 1)            # o punho enrolado
    tubo(m, [(0, 0, -1.02), (0, 0, -.99), (0, 0, -.90)], [.004, .022, .023], 10, 1)
    tubo(m, [(0, 0, .60), (0, 0, .64), (0, 0, .70), (0, 0, .73)], [.018, .034, .030, .016], 12, 1)
    c = np.array([0, 0, .845]); t = np.linspace(0, 1, 11)
    for k in range(5):                                                       # as garras sobem, abrem e se fecham em cima, uma mais alta que a outra
        a = k * math.tau / 5 + .3; alto = (.30, .24, .34, .22, .27)[k]; abre = .088 * np.sin(np.pi * np.clip(t * 1.02, 0, 1)) ** .75 + .018 * (1 - t)
        g = a + t * .55
        tubo(m, np.stack([abre * np.cos(g), abre * np.sin(g), .70 + alto * t], 1), .0135 * (1 - t ** 1.6) + .0022, 7, 1)
    v, f = G.ico(2); r = np.random.default_rng(3); p = v * (.050 * (1 + r.normal(0, .10, len(v))))[:, None] * (1, 1, 1.25)                  # a brasa: um caco, não uma bola
    m.add(p + c, f, G.uv_caixa(p, f, .1), 3)
    for k in range(3): a = k * 2.1 + .7; bloco(m, (.036 * math.cos(a), .036 * math.sin(a), .56 - k * .10), (.012, .012, .034), rot(a, .25), 3, chanfro=.003, torto=0)   # três lascas presas no pau
    return m.objeto("cajado", mats, suave=False)


def baculo(mats):
    """0 pau claro, 1 latão, 2 corda, 3 núcleo. Um arco de latão com sinos pendurados, e uma luz pequena no meio."""
    m = Malha(); z = np.linspace(-.95, .62, 12); tubo(m, np.stack([z * 0, z * 0, z], 1), np.linspace(.019, .015, 12), 10, 0, .5)
    for q in (-.95, -.30, .30, .62): tubo(m, [(0, 0, q - .016), (0, 0, q), (0, 0, q + .016)], [.018, .025, .018], 12, 1)
    for q in np.linspace(-.07, .07, 8): tubo(m, [(0, 0, q - .008), (0, 0, q), (0, 0, q + .008)], [.0195, .0225, .0195], 10, 2)
    a = np.linspace(-2.05, 2.05, 33) + math.pi / 2; R = .135; cz = .80                                   # o arco, aberto embaixo, com as pontas viradas para fora
    arco = np.stack([R * np.cos(a), a * 0, cz + R * np.sin(a)], 1); tubo(m, arco, .011 * (1 - .55 * np.abs(np.linspace(-1, 1, 33)) ** 3), 9, 1)
    for s in (0, -1): bola(m, arco[s], (.013, .013, .013), 1, sub=1)
    tubo(m, [(0, 0, .62), (0, 0, cz - .072)], [.013, .009], 9, 1); bola(m, (0, 0, cz - .030), (.030, .030, .038), 3, sub=3)
    def sino(x, zt, e):
        perfil = [(0, .0), (.010, -.002), (.014, -.016), (.016, -.034), (.022, -.048), (.027, -.054), (.025, -.056)]
        tubo(m, [(x, 0, zt + .030 * e), (x, 0, zt)], [.0022, .0022], 5, 2)
        tubo(m, [(x, 0, zt + q * e) for _, q in perfil], [max(.002, r * e) for r, _ in perfil], 14, 1); bola(m, (x, 0, zt - .058 * e), (.007 * e, .007 * e, .009 * e), 1, sub=1)
    for x, zt, e in ((-.098, .862, 1.0), (.098, .862, 1.0), (0, .905, 1.15)): sino(x, zt, e)
    return m.objeto("baculo", mats, suave=True)


def arco(mats):
    """0 pau claro, 1 ferro negro, 2 corda, 3 latão. Curvo, com as pontas viradas para a frente."""
    m = Malha(); t = np.linspace(-1, 1, 41); k = np.abs(t)
    x = .035 - .205 * k ** 1.9 + .16 * np.clip((k - .74) / .26, 0, 1) ** 1.7; z = .74 * np.sin(t * 1.32) / math.sin(1.32)
    tubo(m, np.stack([x, t * 0, z], 1), .0165 * (1 - .58 * k ** 1.5) + .003, 9, 0, .4)
    tubo(m, np.stack([x + .010 * (1 - k), t * 0, z], 1)[6:-6], (.0115 * (1 - .6 * k ** 1.5))[6:-6], 7, 1, .4)                     # o reforço escuro por fora
    for q in np.linspace(-.062, .062, 8): tubo(m, [(.035, 0, q - .009), (.036, 0, q), (.035, 0, q + .009)], [.0195, .0225, .0195], 10, 2)
    for q in (-.085, .085): tubo(m, [(.034, 0, q - .010), (.034, 0, q), (.034, 0, q + .010)], [.019, .025, .019], 10, 3)
    p0, p1 = np.array([x[1], 0, z[1]]), np.array([x[-2], 0, z[-2]]); tubo(m, [p0, (p0 + p1) / 2, p1], [.0016, .0024, .0016], 5, 2)
    return m.objeto("arco_de_cacador", mats, suave=True)


def flecha(mats):
    """0 pau claro, 1 ferro negro, 2 pena. Voa para +X."""
    m = Malha(); tubo(m, [(-.40, 0, 0), (0, 0, 0), (.34, 0, 0)], [.005, .0055, .005], 7, 0)
    tubo(m, [(.31, 0, 0), (.345, 0, 0), (.42, 0, 0)], [.004, .013, .001], 4, 1)
    for k in range(3):
        R = rot(0, 0, k * math.tau / 3); w = np.array([(-.39, 0, .004), (-.23, 0, .004), (-.27, 0, .030), (-.41, 0, .034)]) @ R.T; f = np.array([[0, 1, 2, 3], [3, 2, 1, 0]])
        m.add(np.concatenate([w, w + (0, .0008, 0)]), np.array([[0, 1, 2, 3], [7, 6, 5, 4]]), np.array([[(0, 0), (1, 0), (1, 1), (0, 1)]] * 2), 2)
    return m.objeto("flecha", mats, suave=False)


def capuz(mats):
    """0 pano (o jogo escolhe a cor), 1 escuro, 2 latão. Um capuz fundo, que cai em murça sobre os ombros."""
    m = Malha(); nu, nv = 33, 17
    def casca(inc, mat, vira):
        v = []
        for q in range(nv):
            s = q / (nv - 1)                                                   # 0 na testa e no alto, 1 na barra sobre os ombros
            for p_ in range(nu):
                u = p_ / (nu - 1) * 2 - 1; ang = u * 2.62 + math.pi / 2           # de um lado do rosto ao outro, por trás
                if s < .55:
                    k = s / .55; r = (.030 + .098 * math.sin(k * math.pi * .5) ** .8) - inc; alto = .262 - .200 * k ** 1.55 - inc * (1 - k)
                    frente = .050 * (1 - k) * (abs(u) < .5) * math.cos(u * math.pi)
                    x, y = r * .92 * math.cos(ang), r * 1.22 * math.sin(ang) - .016 - frente
                else:
                    k = (s - .55) / .45; r = .128 + .118 * k ** .85 - inc; alto = .062 - .205 * k
                    x, y = r * (1.0 + .18 * k) * math.cos(ang), r * (1.05 - .18 * k) * math.sin(ang) - .010 + .020 * k
                dobra = .006 * math.sin(p_ * 2.2 + s * 5) * s
                v.append((x + dobra * math.cos(ang), y + dobra * math.sin(ang), alto + .010 * math.sin(p_ * 1.3) * s))
        v = np.array(v); f = np.array([(q * nu + p_, q * nu + p_ + 1, (q + 1) * nu + p_ + 1, (q + 1) * nu + p_) for q in range(nv - 1) for p_ in range(nu - 1)])
        u_ = np.array([[(a % nu / 8, a // nu / 5) for a in g] for g in f])
        m.add(v, f[:, ::-1] if vira else f, u_[:, ::-1] if vira else u_, mat); return v
    v = casca(0, 0, False); casca(.006, 1, True)
    borda = np.concatenate([v[[q * nu for q in range(nv - 1, -1, -1)]], v[[q * nu + nu - 1 for q in range(nv)]]]); tubo(m, borda, np.full(len(borda), .0062), 7, 0)
    barra = v[(nv - 1) * nu:]; tubo(m, barra, np.full(nu, .0050), 6, 2)
    bola(m, (0, -.137, -.012), (.020, .011, .020), 2, sub=2)                                              # o broche
    return m.objeto("capuz", mats)


def _pregas(m, aneis, mat, lados=44, fundo=.0):
    """Pano em volta do corpo: (z, meia largura, meia profundidade, desvio para a frente, quanto prega)."""
    a = np.linspace(0, math.tau, lados + 1); v = []
    for z, rx, ry, dy, p_ in aneis:
        k = 1 + p_ * np.sin(a * 9 + z * 6) + .5 * p_ * np.sin(a * 5 + 1.3); v += list(np.stack([rx * k * np.cos(a), ry * k * np.sin(a) - dy, np.full(lados + 1, z)], 1))
    v, n = np.array(v), lados + 1; f = np.array([(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(aneis) - 1) for j in range(lados)])
    u = np.array([[(q % n / 6, q // n / 3) for q in g] for g in f]); m.add(v, f, u, mat); return v.reshape(len(aneis), n, 3)


def tunica(mats):
    """0 pano, 1 couro, 2 latão. No lugar da couraça: do quadril ao pescoço, com uma faixa que cruza o peito."""
    m = Malha(); v = _pregas(m, [(.06, .158, .126, .004, .012), (.12, .150, .120, .006, .010), (.20, .156, .124, .009, .006), (.29, .172, .138, .012, .004), (.37, .186, .150, .011, .003), (.43, .188, .148, .006, .002), (.485, .166, .128, .0, .0), (.53, .118, .100, .0, .0), (.56, .088, .084, .0, .0)], 0)
    for anel_, r, mat in ((v[0], .0055, 2), (v[-1], .0075, 2)): tubo(m, anel_, np.full(len(anel_), r), 6, mat)
    t = np.linspace(0, 1, 15); x = .150 - .290 * t; z = .47 - .33 * t; y = -(.172 - .05 * (2 * t - 1) ** 2) * np.sqrt(np.clip(1 - (x / .205) ** 2, .05, 1)) - .006                  # a faixa, do ombro esquerdo à cintura
    for d in (-.016, 0, .016): tubo(m, np.stack([x, y, z + d], 1), np.full(15, .011), 6, 1)
    bola(m, (x[7], y[7] - .010, z[7]), (.018, .010, .018), 2, sub=2)
    return m.objeto("tunica", mats)


def saiote(mats):
    """0 pano, 1 couro, 2 latão. No lugar do cinto: aberto o bastante para as pernas correrem dentro dele."""
    m = Malha(); v = _pregas(m, [(.13, .150, .120, .004, .0), (.07, .166, .136, .004, .012), (.0, .186, .158, .002, .020), (-.10, .212, .190, .0, .030), (-.20, .236, .222, .0, .038), (-.30, .258, .250, .0, .046)], 0)
    tubo(m, v[-1], np.full(v.shape[1], .006), 6, 2); m.add(v[1:].reshape(-1, 3) * (.985, .985, 1), np.array([(i * 45 + j, (i + 1) * 45 + j, (i + 1) * 45 + j + 1, i * 45 + j + 1) for i in range(4) for j in range(44)]), np.zeros((176, 4, 2)), 0)
    vestido(m, [(np.array([0, -.004, z]), rx, ry, np.array([1., 0, 0]), np.array([0, 1., 0])) for z, rx, ry in ((.088, .164, .134), (.092, .170, .140), (.122, .166, .136), (.126, .160, .130))], 1, 30)
    bloco(m, (0, -.146, .107), (.046, .014, .038), None, 2, chanfro=.006, torto=0); bloco(m, (.100, -.112, .050), (.062, .040, .080), rot(.75), 1, chanfro=.012, torto=0)
    for k in range(3): tubo(m, [(-.105 - k * .022, -.112 + k * .016, .088), (-.107 - k * .022, -.116 + k * .016, .030 - k * .012)], [.009, .010], 8, 2 if k == 1 else 1)                # frascos na cintura
    return m.objeto("saiote", mats)


def principal():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {n: material(n, (*c, 0)) for n, c in LISAS.items()}
    M["runa"], M["pano"] = material("runa", (1, .36, .06, 9)), material("pano", (.16, .03, .02, 0), .95)
    L = lambda *q: [M[n] for n in q]
    objs = [cajado(L("pau_queimado", "ferro_negro", "latao", "runa")), baculo(L("pau_claro", "latao", "corda", "runa")), arco(L("pau_claro", "ferro_negro", "corda", "latao")),
            flecha(L("pau_claro", "ferro_negro", "pena")), capuz(L("pano", "escuro", "latao")), tunica(L("pano", "couro_do_punho", "latao")), saiote(L("pano", "couro_do_punho", "latao"))]
    cena = json.loads((G.SAIDA / "cena.json").read_text(encoding="utf-8"))
    for o in objs:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.fbx(filepath=str(G.SAIDA / "Modelos" / f"{o.name}.fbx"), use_selection=True, object_types={"MESH"}, mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
        cena["pecas"][o.name] = {"triangulos": sum(len(p.vertices) - 2 for p in o.data.polygons), "materiais": [m.name for m in o.data.materials]}
    nomes = [o.name for o in objs]
    cena["soltos"] = [n for n in cena["soltos"] if n not in nomes and n not in cena.get("caminhos", [])] + nomes; cena["caminhos"] = nomes
    cena["lisas"].update({n: list(c) for n, c in LISAS.items() if n not in cena["lisas"]})
    (G.SAIDA / "cena.json").write_text(json.dumps(cena, indent=1, ensure_ascii=False), encoding="utf-8")
    print({n: cena["pecas"][n]["triangulos"] for n in nomes})
    if "--previa" in sys.argv:
        por = {o.name: o for o in objs}
        for n, x, z in (("cajado", 0, 1.02), ("baculo", .6, 1.0), ("arco_de_cacador", 1.2, 1.0)): por[n].location = (x, 0, z)
        por["flecha"].location = (1.25, -.15, .95); por["capuz"].location = (2.0, 0, 1.45)
        k = Malha(); bloco(k, (1, 1, -.1), (12, 8, .2), torto=0); k.objeto("chao", [material("chao", (.25, .22, .18, 0))])
        G.previa(sys.argv[sys.argv.index("--previa") + 1], dict(camera=[1.0, -3.5, 1.5], olhar=[1.0, 0, 1.05], fresta=[0, 0, -90], lampiao=[1, -2.5, 2.6], janela=[0, 0, -90]), nevoa=False)


if __name__ == "__main__":
    principal()
