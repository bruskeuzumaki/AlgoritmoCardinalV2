"""Companheiros de teste: entram no Campo Aberto como jogadores de verdade, para ver o multijogador sem outra pessoa.

Uso (com o servidor rodando):  python3 companheiro.py [--quantos 2] [--preset guerreiro] [--servidor http://127.0.0.1:8765]

Cada um anda pelo campo, caça, usa habilidades, cai e renasce, só com o que a API pública permite a qualquer cliente.
Se há outro jogador lutando por perto, ajuda. Ctrl+C manda todos embora.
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

from cardinal import terreno

NOMES = ["Lia", "Bento", "Iara", "Caio", "Nina", "Davi", "Rosa", "Otto"]
PASSO = 0.15
VELOCIDADE = 6.5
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


def escolher_alvo(r, pos, atual):
    """Continua no alvo; senão, quem o ataca; senão, a presa de outro jogador por perto; senão, a mais próxima."""
    vivas = [c for c in r["criaturas"] if c["estado"] not in ("morta", "voltando")]
    if any(c["id"] == atual for c in vivas):
        return next(c for c in vivas if c["id"] == atual)

    def nota(c):
        d = math.dist(pos, c["pos"])
        return (0 if c["contra_voce"] else 1 if c["alvo_de"] and d < 25 else 2, d)
    return min(vivas, key=nota) if vivas else None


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
    z = post(servidor, "/api/zona/entrar", {"token": token, "zona": "campo_aberto"})
    inicio = time.monotonic()
    chao = terreno.da_zona("campo_aberto")
    barra, r, desde = z["barra"], z["retrato"], 0
    pos, alvo, descanso = list(r["jogador"]["pos"]), None, 0.0
    print(f"{z['apelido']} entrou no {z['nome']}.")
    try:
        while not parar.is_set() and (limite is None or time.monotonic() - inicio < limite):
            t = time.monotonic() - inicio
            j, entradas = r["jogador"], []
            if math.dist(pos, j["pos"]) > 1.5:
                pos = list(j["pos"])                      # o servidor manda: renasceu, investiu ou ficou para trás
            if not j["caido"]:
                c = None
                if t >= descanso and (j["hp"] > 45 or j["em_combate"]):
                    c = escolher_alvo(r, pos, alvo)
                alvo = c["id"] if c else None
                if c:
                    d = math.dist(pos, c["pos"])
                    prontas = [] if j["conjurando"]["id"] or j["recarga_global"] > 0 else [
                        b for b in barra if b["id"] not in {x["id"] for x in j["recargas_lista"]}
                        and b["alcance_min"] <= d <= b["alcance_max"] - 0.3]
                    if not j["conjurando"]["id"] and d > 2.6:
                        # contorna pedras e árvores, como quem joga pelo Unreal
                        rota = chao.caminho(tuple(pos), tuple(c["pos"])) if chao else None
                        rumo = rota[1] if rota and len(rota) > 1 else c["pos"]
                        ate = math.dist(pos, rumo)
                        passo = min(VELOCIDADE * PASSO, d - 2.2 if rumo == c["pos"] else ate)
                        if ate > 0.01:
                            pos = [pos[k] + (rumo[k] - pos[k]) * passo / ate for k in (0, 1)]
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
            parar.wait(PASSO)
    finally:
        try:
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
    ap.add_argument("--preset", default="guerreiro", choices=["aprendiz", "guerreiro", "ferreiro", "guardiao"])
    ap.add_argument("--segundos", type=float, default=None, help="sai sozinho depois deste tempo")
    a = ap.parse_args()
    parar = threading.Event()
    fios = [threading.Thread(target=rodar, args=(a.servidor.rstrip("/"), n, a.preset, parar, a.segundos)) for n in NOMES[: a.quantos]]
    for f in fios:
        f.start()
    try:
        while any(f.is_alive() for f in fios):
            time.sleep(0.3)
    except KeyboardInterrupt:
        parar.set()
    for f in fios:
        f.join()
