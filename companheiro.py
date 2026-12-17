"""Companheiros de teste: entram no Campo Aberto como jogadores de verdade, para ver o multijogador sem outra pessoa.

Uso (com o servidor rodando):  python3 companheiro.py [--quantos 2] [--preset guerreiro] [--servidor http://127.0.0.1:8765]

Cada um anda pelo campo, caça, usa habilidades, cai e renasce, só com o que a API pública permite a qualquer cliente.
Se há outro jogador lutando por perto, ajuda. Convidado para um grupo, aceita: segue quem lidera, luta ao lado e levanta
quem cair. Ctrl+C manda todos embora.
"""
import argparse
import json
import math
import random
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from cardinal import masmorra, terreno

NOMES = ["Lia", "Bento", "Iara", "Caio", "Nina", "Davi", "Rosa", "Otto"]
CAMINHOS = ["aprendiz", "guerreiro", "ferreiro", "guardiao"]
PASSO = 0.15
VELOCIDADE = 6.5
LONGE_DO_LIDER = 18.0     # m: mais que isso, larga a luta e volta para perto
ARQUIVO = Path(__file__).parent / "dados" / "companheiros.json"
TRAVA = threading.Lock()


def post(servidor, rota, dados):
    req = urllib.request.Request(servidor + rota, json.dumps(dados).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())


def motivo(e):
    if isinstance(e, urllib.error.HTTPError):
        try:
            return json.loads(e.read()).get("erro", str(e))
        except ValueError:
            pass
    return str(e)


def escolher_alvo(r, pos, atual, lider=None):
    """Continua no alvo; senão, quem o ataca; senão, a presa de outro jogador por perto; senão, a mais próxima.
    Em grupo, só entra em luta que já começou: quem escolhe a próxima briga é o líder."""
    vivas = [c for c in r["criaturas"] if c["estado"] not in ("morta", "voltando")]
    if any(c["id"] == atual for c in vivas):
        return next(c for c in vivas if c["id"] == atual)

    def nota(c):
        d = math.dist(pos, c["pos"])
        return (0 if c["contra_voce"] else 1 if c["alvo_de"] and d < 25 else 2, d)
    if lider is not None:
        do_grupo = {o["id"] for o in r["outros"] if o["grupo"]}
        vivas = [c for c in vivas if c["contra_voce"] or c["alvo_de"] in do_grupo]
    return min(vivas, key=nota) if vivas else None


def andar(chao, pos, ate, parar_a):
    """Um passo na direção de `ate`, contornando pedras e árvores, como quem joga pelo Unreal."""
    d = math.dist(pos, ate)
    rota = chao.caminho(tuple(pos), tuple(ate)) if chao else None
    rumo = rota[1] if rota and len(rota) > 1 else ate
    trecho = math.dist(pos, rumo)
    passo = min(VELOCIDADE * PASSO, d - parar_a if tuple(rumo) == tuple(ate) else trecho)
    return [pos[k] + (rumo[k] - pos[k]) * passo / trecho for k in (0, 1)] if trecho > 0.01 and passo > 0 else pos


def fugir(chao, pos, de):
    """Para longe do centro da pancada, por onde houver chão."""
    a = math.atan2(pos[1] - de[1], pos[0] - de[0])
    saidas = [[pos[0] + 6.0 * math.cos(a + k), pos[1] + 6.0 * math.sin(a + k)] for k in (0.0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2)]
    return next((s for s in saidas if not chao or chao.livre(tuple(s))), pos)


def personagem(servidor, nome, preset):
    """O mesmo companheiro volta a cada execução: a chave dele fica em dados/companheiros.json."""
    chave = f"{servidor}|{preset}|{nome}"
    with TRAVA:
        try:
            salvos = json.loads(ARQUIVO.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            salvos = {}
        if chave in salvos:
            try:
                post(servidor, "/api/perfil", {"token": salvos[chave]})
                return salvos[chave]
            except urllib.error.HTTPError:
                pass                                      # o servidor não conhece mais: cria outro
        token = post(servidor, "/api/jogador", {"preset": preset})["token"]
        try:
            post(servidor, "/api/apelido", {"token": token, "apelido": nome})
        except urllib.error.HTTPError as e:
            print(f"{nome}: ficou com o apelido padrão ({motivo(e)})")
        salvos[chave] = token
        ARQUIVO.parent.mkdir(exist_ok=True)
        ARQUIVO.write_text(json.dumps(salvos, indent=1), encoding="utf-8")
        return token


def jogar(servidor, nome, preset, parar, limite=None):
    rng = random.Random(nome)
    token = personagem(servidor, nome, preset)
    post(servidor, "/api/observatorio", {"token": token, "aceita": True, "teste": True})      # entra nas contagens, do lado dos testes
    z = post(servidor, "/api/zona/entrar", {"token": token, "zona": "campo_aberto"})
    inicio = time.monotonic()
    chao = terreno.da_zona("campo_aberto")
    barra, r, desde = z["barra"], z["retrato"], 0
    pos, alvo, descanso = list(r["jogador"]["pos"]), None, 0.0
    lider, ver_grupo = None, 0.0
    lado = NOMES.index(nome) * 2.4 + 0.6                  # cada um tem o seu lugar em volta do líder
    print(f"{z['apelido']} entrou no {z['nome']}.")
    try:
        while not parar.is_set() and (limite is None or time.monotonic() - inicio < limite):
            t = time.monotonic() - inicio
            j, entradas = r["jogador"], []
            if t >= ver_grupo:
                ver_grupo = t + 1.5
                g = post(servidor, "/api/grupo", {"token": token})
                if g["grupo"] is None and g["convites"]:
                    print(f"{nome} aceitou o convite de {g['convites'][0]['de']}.")
                    g = post(servidor, "/api/grupo/aceitar", {"token": token, "grupo": g["convites"][0]["grupo"]})
                quem = next((m for m in g["grupo"]["membros"] if m["lider"]), None) if g["grupo"] else None
                lider = quem["id"] if quem and quem["id"] != j["id"] else None
                if lider and quem["zona"] in ("campo_aberto", "dungeon") and quem["zona"] != z["zona"]:
                    try:                                  # o líder desceu à masmorra, ou voltou dela: vai atrás
                        z = post(servidor, "/api/zona/entrar", {"token": token, "zona": quem["zona"]})
                    except urllib.error.HTTPError as e:
                        print(f"{nome} não conseguiu acompanhar ({motivo(e)}).")
                    else:
                        print(f"{z['apelido']} foi para o {z['nome']}.")
                        inicio, chao = time.monotonic(), masmorra.terreno_da_planta() if z["zona"] == "dungeon" else terreno.da_zona(z["zona"])
                        limite = None if limite is None else max(0.0, limite - t)
                        r, desde, alvo, descanso, ver_grupo = z["retrato"], 0, None, 0.0, 1.5
                        pos = list(r["jogador"]["pos"])
                        continue
            if math.dist(pos, j["pos"]) > 1.5:
                pos = list(j["pos"])                      # o servidor manda: renasceu, investiu ou ficou para trás
            caido = min((o for o in r["outros"] if o["grupo"] and o["caido"]), key=lambda o: math.dist(pos, o["pos"]), default=None)
            chefe = next((o for o in r["outros"] if o["id"] == lider), None)
            perigo = next((p for p in r.get("masmorra", {}).get("pancadas", []) if math.dist(p["pos"], pos) < p["raio"] + 0.6), None)
            if not j["caido"] and perigo:
                pos = andar(chao, pos, fugir(chao, pos, perigo["pos"]), 0.0)
                entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
            elif not j["caido"] and caido is not None:
                alvo = None                               # ninguém do grupo fica no chão
                if math.dist(pos, caido["pos"]) > 2.5:
                    pos = andar(chao, pos, caido["pos"], 2.0)
                    entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                elif not j["conjurando"]["id"]:
                    entradas.append({"tipo": "reanimar", "t": t, "alvo": caido["id"]})
            elif not j["caido"]:
                c = None
                if (t >= descanso or lider) and (j["hp"] > 45 or j["em_combate"] or lider):
                    c = escolher_alvo(r, pos, alvo, lider)
                lugar = None
                if chefe:
                    lugar = [chefe["pos"][0] + 2.8 * math.cos(lado), chefe["pos"][1] + 2.8 * math.sin(lado)]
                    if chao and not chao.livre(tuple(lugar)):
                        lugar = chefe["pos"]
                if lugar and math.dist(pos, lugar) > (LONGE_DO_LIDER if c else 1.5):
                    c = None
                    pos = andar(chao, pos, lugar, 0.5)
                    entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                alvo = c["id"] if c else None
                if c:
                    d = math.dist(pos, c["pos"])
                    prontas = [] if j["conjurando"]["id"] or j["recarga_global"] > 0 else [
                        b for b in barra if b["id"] not in {x["id"] for x in j["recargas_lista"]}
                        and b["alcance_min"] <= d <= b["alcance_max"] - 0.3]
                    if not j["conjurando"]["id"] and d > 2.6:
                        pos = andar(chao, pos, c["pos"], 2.2)
                        entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                    if prontas:
                        entradas.append({"tipo": "habilidade", "t": t, "id": rng.choice(prontas)["id"], "alvo": c["id"]})
            r = post(servidor, "/api/zona/entradas", {"token": token, "zona_viva": z["zona_viva"], "entradas": entradas, "desde": desde})
            for e in r["eventos"]:
                desde = max(desde, e["n"])
                if e["tipo"] == "abateu":
                    print(f"{nome} abateu {e['nome']} (+{e.get('xp', 0)} XP)")
                    descanso = t + rng.uniform(1.0, 4.0)
                elif e["tipo"] == "derrota":
                    print(f"{nome} caiu.")
                elif e["tipo"] == "reanimado" and e["por"] == j["id"]:
                    print(f"{nome} levantou alguém do grupo.")
            parar.wait(PASSO)
    finally:
        try:
            post(servidor, "/api/grupo/sair", {"token": token})
            post(servidor, "/api/zona/sair", {"token": token, "zona_viva": z["zona_viva"]})
        except OSError:
            pass


def rodar(*args):
    try:
        jogar(*args)
    except OSError as e:
        print(f"{args[1]} saiu: {motivo(e)}. O servidor está rodando?")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Companheiros de teste para o multijogador.")
    ap.add_argument("--servidor", default="http://127.0.0.1:8765")
    ap.add_argument("--quantos", type=int, default=2, choices=range(1, len(NOMES) + 1), metavar=f"1 a {len(NOMES)}")
    ap.add_argument("--preset", default="guerreiro", choices=[*CAMINHOS, "misto"], help="misto: um de cada caminho")
    ap.add_argument("--segundos", type=float, default=None, help="sai sozinho depois deste tempo")
    a = ap.parse_args()
    parar = threading.Event()
    fios = [threading.Thread(target=rodar, args=(a.servidor.rstrip("/"), n, CAMINHOS[k % len(CAMINHOS)] if a.preset == "misto" else a.preset, parar, a.segundos))
            for k, n in enumerate(NOMES[: a.quantos])]
    for f in fios:
        f.start()
    try:
        while any(f.is_alive() for f in fios):
            time.sleep(0.3)
    except KeyboardInterrupt:
        parar.set()
    for f in fios:
        f.join()
