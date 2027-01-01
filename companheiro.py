"""Companheiros de teste: entram no Campo Aberto como jogadores de verdade, para ver o multijogador sem outra pessoa.

Uso (com o servidor rodando):  python3 companheiro.py [--quantos 2] [--preset guerreiro] [--servidor http://127.0.0.1:8765]
  --quantos 8 --preset misto --sozinhos    cada um caça por si: dá ao Cardinal lutas de quem joga só (py conselho.py --treino)
  --quantos 39 --vida                       cada um com a sua vida: uns caçam sós, uns em grupo, uns seguem a caravana, espalhados pelos nove campos
  --dupla                       Mécia e Soeiro, os dois que esperam na porta do Depósito (o servidor com --dupla já os chama sozinho)
  --quantos 39 --assalto       enche o salão do Guardião: quatro esperam o seu convite, e os outros descem em grupos e aguardam você na entrada

Cada um anda pelo campo, caça, usa habilidades, cai e renasce, só com o que a API pública permite a qualquer cliente.
Se há outro jogador lutando por perto, ajuda. Convidado para um grupo, aceita: segue quem lidera, luta ao lado e levanta
quem cair. Ctrl+C manda todos embora.
"""
import argparse
import json
import math
import random
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from cardinal import andar as o_andar
from cardinal import dupla as a_dupla
from cardinal import mapa, masmorra, silencio, terreno
from cardinal.estrada import ESTRADAS
from cardinal.habilidades import HABILIDADES

NOMES = ["Lia", "Bento", "Iara", "Caio", "Nina", "Davi", "Rosa", "Otto", "Abel", "Alba", "Breno", "Cora", "Dara", "Elias", "Enzo", "Flora", "Gael", "Gilda", "Heitor",
         "Ines", "Ivo", "Jonas", "Julia", "Laura", "Lino", "Malu", "Mauro", "Noa", "Olga", "Pedro", "Quina", "Raul", "Sara", "Tadeu", "Teca", "Ugo", "Vera", "Yara", "Zeca"]
SEUS = 4                    # num assalto, os primeiros esperam o seu convite; os outros formam grupos entre eles e descem sozinhos
CAMINHOS = ["guerreiro", "sacerdotisa", "guardiao", "mago", "cacador", "ferreiro", "aprendiz"]
DE_LONGE = 13.0           # m: onde fica quem fere de longe
PASSO = 0.15
POR_PROGRAMA = 10
FOGO_DA_VILA, PEDREIRA = (-3.5, -8.5), (318.5, -560.0)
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


def escolher_alvo(r, pos, atual, lider=None, so=False):
    """Continua no alvo; senão, quem o ataca; senão, a presa de outro jogador por perto; senão, a mais próxima.
    Em grupo, só entra em luta que já começou: quem escolhe a próxima briga é o líder."""
    vivas = [c for c in r["criaturas"] if c["estado"] not in ("morta", "voltando")]
    if so:                                                # cada um por si: não encosta na presa de outra pessoa
        vivas = [c for c in vivas if c["contra_voce"] or not c["alvo_de"]]
    if any(c["id"] == atual for c in vivas):
        return next(c for c in vivas if c["id"] == atual)

    def nota(c):
        d = math.dist(pos, c["pos"])
        return (0 if c["contra_voce"] else 1 if c["alvo_de"] and d < 25 else 2, d)
    if lider is not None:
        do_grupo = {o["id"] for o in r["outros"] if o["grupo"]}
        vivas = [c for c in vivas if c["contra_voce"] or c["alvo_de"] in do_grupo]
    return min(vivas, key=nota) if vivas else None


RESPOSTAS = {"oi": ("Oi! Também acabei de chegar.", "Salve! Cuidado com a mata."), "ajuda": ("Estou indo.", "Segura aí!"), "obrigad": ("De nada!", "Você faria o mesmo."),
             "tchau": ("Até a próxima fornalha.", "Boa estrada!")}
CONVERSA_FIADA = ("Ouvi dizer que tem gente parando a caravana.", "Esse lugar tem um barulho, não tem? Uma batida.", "Vai para o sul? Leve água.", "Minha lâmina já viu dias melhores.", "Boa pergunta.")
DITAS = {x for xs in RESPOSTAS.values() for x in xs} | set(CONVERSA_FIADA)


def responder(e, eu, rng):
    """O que dizer a quem falou, se algo. Companheiro não responde a companheiro: nunca acabaria."""
    if e["de"] == eu or e["texto"] in DITAS or e["canal"] in ("perto", "grito") and rng.random() > 0.35:
        return None
    dito = e["texto"].casefold()
    return rng.choice(next((xs for k, xs in RESPOSTAS.items() if k in dito), CONVERSA_FIADA))


# --- a vida de cada um (--vida) -----------------------------------------------------------------------------
CAMPOS = {x.id: x for x in mapa.REGIOES["campo_aberto"]}
ORDEM = ("baixada", "mata", "lombada", "charneca", "barranco", "bosque", "dentes", "campina", "cinzal")
TROCA = (240.0, 420.0)                                    # s num campo até procurar outro
FORA_DA_ESTRADA = 3.0                                     # quanto custa a mais andar pelo mato: assim ninguém atravessa o rio


def papel(k, quantos):
    """O que o companheiro `k` veio fazer. De cada dez: quatro caçam sós, quatro formam um grupo, dois acompanham a caravana."""
    dezena, d = k // 10, k % 10
    if d < 4:
        return {"faz": "so", "campo": ORDEM[(dezena * 4 + d) % 9], "grupo": []}
    if d < 8:
        return {"faz": "grupo", "campo": ORDEM[(3 + dezena * 2) % 9], "grupo": [x for x in range(dezena * 10 + 4, dezena * 10 + 8) if x < quantos]}
    return {"faz": "estrada", "campo": "", "grupo": []}


def rota(de, para):
    """Pelas estradas, que são onde há ponte. Devolve os pontos até `para`."""
    de, para = tuple(de), tuple(para)
    if math.dist(de, para) < 40.0:
        return [para]
    liga = {}
    for c in o_andar.CAMINHOS:
        for a, b in zip(c, c[1:]):
            liga.setdefault(a, set()).add(b)
            liga.setdefault(b, set()).add(a)
    custo = {n: math.dist(de, n) * FORA_DA_ESTRADA for n in liga}
    veio, abertos = {}, set(liga)
    while abertos:
        n = min(abertos, key=custo.get)
        abertos.remove(n)
        for m in liga[n] & abertos:
            if custo[n] + math.dist(n, m) < custo[m]:
                custo[m], veio[m] = custo[n] + math.dist(n, m), n
    n = min(liga, key=lambda n: custo[n] + math.dist(n, para) * FORA_DA_ESTRADA)
    pontos = [para, n]
    while n in veio:
        n = veio[n]
        pontos.append(n)
    return pontos[::-1]


def de_longe(barra):
    return any(b["id"] in ("dardo_de_brasa", "flecha_certeira", "nota_aguda") for b in barra)


def _arvore_nova(r, j, prontas, alcanca, usar, contra, c, d, tem, rng, tenho):
    """A1.5: o que um jogador razoável faz com as artes novas do degrau Normal. Só entra quem as tem, e só quando a hora é boa."""
    if c is None:
        return None
    vida = 100.0 * j["hp"] / j["hp_max"]
    pesado = any(0.0 < x["golpe_pesado"] < 1.2 for x in contra)
    tonto = c.get("atordoada", 0.0) > 0.0
    if "investida" in tenho or "olhar_do_armeiro" in tenho:                          # Guerreiro e Guardião
        if "muralha" in prontas and pesado:
            return usar("muralha")
        if "ficar" in prontas and vida < 30 and contra:
            return usar("ficar")
        if "golpe_no_pesado" in prontas and pesado and alcanca("golpe_no_pesado"):
            return usar("golpe_no_pesado", c["id"])
        if "pancada_no_escudo" in prontas and pesado and alcanca("pancada_no_escudo"):
            return usar("pancada_no_escudo", c["id"])
        if "brecha" in prontas and tonto and alcanca("brecha"):
            return usar("brecha", c["id"])
        if "golpe_de_abertura" in prontas and c["estado"] == "combate" and not c.get("marcada") and alcanca("golpe_de_abertura"):
            return usar("golpe_de_abertura", c["id"])
        if "corte_baixo" in prontas and contra and not c.get("lenta") and alcanca("corte_baixo"):
            return usar("corte_baixo", c["id"])
        return None
    if "dardo_de_brasa" in tenho:                                                        # Mago
        if "brasa_lenta" in prontas and c["estado"] == "combate" and not c.get("queimando") and alcanca("brasa_lenta"):
            return usar("brasa_lenta", c["id"])
        if "esfriar" in prontas and contra and d < 8.0 and not c.get("lenta") and alcanca("esfriar"):
            return usar("esfriar", c["id"])
        if "muro_de_calor" in prontas and tem >= 55 and alcanca("muro_de_calor"):
            return usar("muro_de_calor", c["id"])
        return None
    if "flecha_certeira" in tenho:                                                       # Caçador
        if "flecha_que_atravessa" in prontas and c["estado"] == "combate" and alcanca("flecha_que_atravessa"):
            return usar("flecha_que_atravessa", c["id"])
        return None
    if "canto_morno" in tenho:                                                           # Sacerdotisa
        if "nota_grave" in prontas and pesado and alcanca("nota_grave"):
            return usar("nota_grave", c["id"])
        if "sino_de_alerta" in prontas and vida < 70 and contra:
            return usar("sino_de_alerta")
        return None
    return None


def escolher_arte(r, barra, c, pos, rng):
    """O que usar agora, se algo. Quem não é da espada pensa um pouco: cura quem precisa, junta calor, prende quem chega perto."""
    j, d = r["jogador"], math.dist(pos, c["pos"]) if c else 999.0
    if j["conjurando"]["id"] or j["recarga_global"] > 0:
        return None
    em_recarga, tem = {x["id"] for x in j["recargas_lista"]}, (j.get("reserva") or {}).get("valor", 0.0)
    prontas = {b["id"]: b for b in barra if b["id"] not in em_recarga and b.get("custa", 0.0) <= tem}
    alcanca = lambda i: i in prontas and c is not None and prontas[i]["alcance_min"] <= d <= prontas[i]["alcance_max"] - 0.3
    usar = lambda i, alvo=None: {"tipo": "habilidade", "id": i, "alvo": alvo}
    contra, vida = [x for x in r["criaturas"] if x["contra_voce"]], 100.0 * j["hp"] / j["hp_max"]
    if contra:                                            # as ferramentas do Aprendiz, que ninguém perde: cada uma tem a sua hora
        if "guarda" in prontas and (any(0.0 < x["golpe_pesado"] < 1.0 for x in contra) or len(contra) > 1 and vida < 80) and rng.random() < 0.8:
            return usar("guarda")
        if "folego" in prontas and vida < 55:
            return usar("folego")
        if "passo_para_o_lado" in prontas and len(contra) > 2 and vida < 45 and "folego" not in prontas:
            return usar("passo_para_o_lado")
    nova = _arvore_nova(r, j, prontas, alcanca, usar, contra, c, d, tem, rng, {b["id"] for b in barra})
    if nova:
        return nova
    if "canto_morno" in {b["id"] for b in barra}:
        perto = [o for o in r["outros"] if math.dist(pos, o["pos"]) < 20.0]
        if "chamar_de_volta" in prontas and any(o["caido"] for o in perto):
            return usar("chamar_de_volta")
        vidas = sorted([j["hp"] / j["hp_max"], *(o["vida"] for o in perto if not o["caido"])])
        if "coro" in prontas and sum(v < 0.72 for v in vidas) >= 3:
            return usar("coro")
        if vidas[0] < 0.6 and "canto_morno" in prontas:
            return usar("canto_morno")
        if vidas[0] < 0.88 and "repique" in prontas:
            return usar("repique")
        return usar("nota_aguda", c["id"]) if alcanca("nota_aguda") else None
    if "dardo_de_brasa" in {b["id"] for b in barra}:
        if c is None:
            return None
        if c["contra_voce"] and d < 4.5 and "passo_de_cinza" in prontas:
            return usar("passo_de_cinza")
        ordem = ["ultima_fornalha"] * (tem >= 82) + ["chuva_de_forja"] * (tem >= 58) + ["colher_o_calor"] * (tem < 55) + ["dardo_de_brasa"] * (tem < 84)
        return next((usar(i, c["id"]) for i in ordem if alcanca(i)), None)
    if "flecha_certeira" in {b["id"] for b in barra}:
        if c is None:
            return None
        if c["contra_voce"] and d < 5.0:
            if alcanca("laco") and not c.get("presa"):
                return usar("laco", c["id"])
            if "salto_para_tras" in prontas:
                return usar("salto_para_tras")
        ordem = ["marcar_a_presa"] * (not c.get("marcada") and c["estado"] == "combate") + ["flecha_certeira"]
        return next((usar(i, c["id"]) for i in ordem if alcanca(i)), None)
    sem_dano = {i for i in prontas if HABILIDADES[i].potencia <= 0.0}                 # as artes novas de ajuda têm a hora delas, em _arvore_nova
    servem = [i for i in prontas if alcanca(i) and i not in ("guarda", "folego", "passo_para_o_lado") and i not in sem_dano]
    return usar(rng.choice(servem), c["id"]) if servem else None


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


class NoFundo:
    """Como um companheiro luta no fundo da pedreira. `atencao` (0 a 1): com que frequência ele lembra das regras do lugar."""
    LEVE, CORRE = 3.0, 6.5

    def __init__(self, rng, barra, atencao=0.85, espera=False):
        self.rng, self.barra, self.atencao, self.espera = rng, barra, atencao, espera
        self.lado, self.pronto_em, self.chegou = rng.uniform(-1.0, 1.0), math.inf, math.inf
        self.chao = silencio.terreno_da_planta()
        self.lembra, self.assunto, self.reage_em = True, "", 0.0
        self.do_peso = None                                 # (lembrou?, quando reage): à parte, para um golpe no caminho não fazê-lo esquecer o bloco

    def _ir(self, pos, ate, parar_a, v):
        d = math.dist(pos, ate)
        rota = self.chao.caminho(tuple(pos), tuple(ate)) if d > 0.05 else None
        rumo = rota[1] if rota and len(rota) > 1 else ate
        trecho = math.dist(pos, rumo)
        passo = min(v * PASSO, d - parar_a if tuple(rumo) == tuple(ate) else trecho)
        return [pos[k] + (rumo[k] - pos[k]) * passo / trecho for k in (0, 1)] if trecho > 0.01 and passo > 0 else list(pos)

    def _longe(self, pos, de, quanto):
        a = math.atan2(pos[1] - de[1], pos[0] - de[0])
        s = [[pos[0] + quanto * math.cos(a + k), pos[1] + quanto * math.sin(a + k)] for k in (0.0, 0.7, -0.7, 1.4, -1.4, 2.2, -2.2)]
        return next((x for x in s if self.chao.livre(tuple(x)) and x[1] > silencio.DO_SALAO + 1), pos)

    def _lembrou(self, t, assunto):
        """Cada aviso é uma chance de se distrair, e ninguém reage na hora."""
        if assunto != self.assunto:
            self.assunto, self.lembra, self.reage_em = assunto, self.rng.random() < self.atencao, t + self.rng.uniform(0.25, 0.7)
        return self.lembra and t >= self.reage_em

    def decidir(self, r, pos, t):
        """(nova posição, entradas sem a posição)."""
        g, j = r["guardiao"], r["jogador"]
        ele = next(c for c in r["criaturas"] if c["id"] == silencio.ELE)
        if j["caido"] or g["vencido"]:
            return pos, []
        if pos[1] < silencio.DO_SALAO:
            # o assalto espera na entrada até alguém ir na frente, e entra sem barulho: assim cabe todo mundo antes de a passagem fechar
            self.chegou = min(self.chegou, t)
            if g["fechada"] or self.espera and t < self.chegou + 90.0 and not any(o["pos"][1] > silencio.DO_SALAO for o in r["outros"]):
                return pos, []
            return self._ir(pos, [pos[0] * 0.4, 18.0], 0.2, self.CORRE if g["luta"] else self.LEVE), []
        if self.espera and not g["luta"] and (pos[1] < 19.5 or t < self.pronto_em):
            if pos[1] >= 19.5 - 2.0 and self.pronto_em == math.inf:
                self.pronto_em = t + 8.0
            return self._ir(pos, [self.lado * 12.0, 20.0], 0.5, self.LEVE), []
        d, sou_eu, aberto = math.dist(pos, ele["pos"]), ele["contra_voce"], g["tapando"] > 0 or g["exausto"] > 0
        if g["peso"]["resta"] <= 0:
            self.do_peso = None
        elif self.do_peso is None:
            self.do_peso = (self.rng.random() < self.atencao, t + self.rng.uniform(0.25, 0.7))
        if self.do_peso is not None and self.do_peso[0] and t >= self.do_peso[1]:
            aqui = sorted([j["id"], *(o["id"] for o in r["outros"] if not o["caido"])])
            lugar = g["peso"]["lugares"][aqui.index(j["id"]) % len(g["peso"]["lugares"])]["pos"]
            folga = math.dist(pos, lugar) < self.LEVE * (g["peso"]["resta"] - 1.0)
            return self._ir(pos, lugar, 1.2 + self.rng.random() * 1.2, self.LEVE if g["fase"] < 3 and folga else self.CORRE), []
        guardar = [] if j["embainhada"] else [{"tipo": "arma", "guardada": True}]
        if g["pedido"]["resta"] > 0 and self._lembrou(t, "pedido"):
            return pos, guardar
        cai = min((p for p in g["pancadas"] if math.dist(p["pos"], pos) < p["raio"] + 0.5), key=lambda p: p["resta"], default=None)
        if cai is not None and self._lembrou(t, f"pancada {cai['pos']}"):
            falta = cai["raio"] + 0.6 - math.dist(cai["pos"], pos)
            return self._ir(pos, self._longe(pos, cai["pos"], 5.0), 0.0, self.LEVE if g["fase"] < 3 and falta < self.LEVE * (cai["resta"] - 0.3) else self.CORRE), []
        if g["grito"]["resta"] > 0 and self._lembrou(t, "grito"):
            pedras = [a for a, de_pe in zip(silencio.ABRIGOS, g["abrigos"]) if de_pe]
            lugares = []
            for a in pedras:
                k = math.dist(a, ele["pos"]) or 1.0
                x = (a[0] + (a[0] - ele["pos"][0]) / k * 2.7, a[1] + (a[1] - ele["pos"][1]) / k * 2.7)
                if (x := self.chao.livre_perto(x)) and silencio.atras_da_pedra(tuple(ele["pos"]), x, a):
                    lugares.append(x)
            return (self._ir(pos, min(lugares, key=lambda x: math.dist(pos, x)), 0.0, self.CORRE) if lugares else pos), []
        if not g["pedido"]["resta"] and not g["grito"]["resta"] and not g["peso"]["resta"] and cai is None:
            self.assunto = ""
        caido = min((o for o in r["outros"] if o["grupo"] and o["caido"]), key=lambda o: math.dist(pos, o["pos"]), default=None)
        if caido is not None and not sou_eu and not aberto:
            if j["conjurando"]["id"] == "reanimar":
                return pos, []
            if math.dist(pos, caido["pos"]) > 2.5:
                return self._ir(pos, caido["pos"], 2.0, self.LEVE if g["fase"] < 3 else self.CORRE), []
            return pos, [{"tipo": "reanimar", "alvo": caido["id"]}]
        if sou_eu and not aberto and d < 9.0:
            if g["fase"] < 3:                               # some do ouvido dele, sem correr
                return self._ir(pos, self._longe(pos, ele["pos"], 4.0), 0.0, self.LEVE), guardar
            a = math.atan2(pos[1] - ele["pos"][1], pos[0] - ele["pos"][0]) + 0.5
            volta = self.chao.livre_perto((ele["pos"][0] + 8.0 * math.cos(a), ele["pos"][1] + 8.0 * math.sin(a)))
            return (self._ir(pos, volta, 0.0, self.CORRE) if volta else pos), []
        saida = []
        arte, longe = escolher_arte(r, self.barra, ele, pos, self.rng), de_longe(self.barra)
        cura = arte is not None and arte["alvo"] is None and arte["id"] not in ("passo_de_cinza", "salto_para_tras")
        if arte and (cura or aberto or g["fase"] == 3 or not ele["alvo_de"] or self.rng.random() < (0.12 if longe else 0.04)):
            saida.append(arte)
        fica = DE_LONGE if longe else 2.4
        if not j["conjurando"]["id"] and d > fica + 0.4 and not (longe and saida):
            pos = self._ir(pos, ele["pos"], fica, self.CORRE if aberto or g["fase"] == 3 else self.LEVE)
        return pos, saida


def personagem(servidor, nome, preset, da_porta=False):
    """O mesmo companheiro volta a cada execução: a chave dele fica em dados/companheiros.json. A da dupla, o próprio servidor guarda."""
    if da_porta:
        return post(servidor, "/api/jogador", {"preset": preset, "nivel": a_dupla.NIVEL})["token"]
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


LONGE_DO_REI, JUNTO_DA_COLUNA = 7.5, 3.0
MEIO_DO_SALAO = (0.0, 82.5)


def no_salao_do_rei(r, chao, pos, eu):
    """Onde ficar enquanto a couraça do Rei Golem está inteira e há coluna de pé; nada, se é hora de lutar como sempre.

    Bater na couraça inteira quase não serve, e segura o alvo dele. Por isso a dupla não bate: se ele mira num deles, esse o leva até uma coluna e
    sai de baixo da pancada; se mira em outra pessoa, eles abrem espaço, e quem decide onde a pancada cai é ela. Rachou, todos batem."""
    m = r.get("masmorra")
    rei = next((c for c in r["criaturas"] if c["id"] == "rei" and c["estado"] == "combate"), None)
    de_pe = [k for k, inteira in zip(masmorra.COLUNAS, m["colunas"]) if inteira] if m else []
    if rei is None or not de_pe or m["rachada"] > 0.0:
        return None
    if m.get("pancadas"):
        return list(pos)                                  # com uma no ar, quem saiu de baixo espera fora: voltar à coluna seria entrar nela
    if rei["alvo_de"] == eu:
        k = min(de_pe, key=lambda k: math.dist(pos, k))
        d = math.dist(k, MEIO_DO_SALAO)
        return [k[i] + (MEIO_DO_SALAO[i] - k[i]) * JUNTO_DA_COLUNA / d for i in (0, 1)]
    if math.dist(pos, rei["pos"]) >= LONGE_DO_REI:
        return list(pos)
    a = math.atan2(pos[1] - rei["pos"][1], pos[0] - rei["pos"][0])
    saidas = [[rei["pos"][0] + (LONGE_DO_REI + 0.5) * math.cos(a + k), rei["pos"][1] + (LONGE_DO_REI + 0.5) * math.sin(a + k)] for k in (0.0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6)]
    return next((s for s in saidas if chao.livre(tuple(s))), list(pos))


PERTO_DO_ABRIGO = 6.0        # m: se a pessoa já está a esta distância de um abrigo, é para trás da mesma coluna que eles vão


def onde_se_abrigar(r, pos, lider):
    """O teto vai descer: para trás de qual coluna correr; nada, se ele não está fechando a conta. Vão para a da pessoa, ou para a mais perto."""
    conta = (r.get("masmorra") or {}).get("conta")
    if not conta or not conta["abrigos"] or pos[1] < masmorra.SALAO:      # fora do salão o teto não o pega
        return None
    dela = next((o["pos"] for o in r["outros"] if o["id"] == lider and not o["caido"]), None)
    if dela is not None:
        a = min(conta["abrigos"], key=lambda a: math.dist(a, dela))
        if math.dist(a, dela) <= PERTO_DO_ABRIGO and math.dist(a, pos) <= VELOCIDADE * 0.8 * conta["resta"]:
            return a
    return min(conta["abrigos"], key=lambda a: math.dist(a, pos))


def espera_por_quem_sumiu(lider, zona, desde, t):
    """Da dupla: (fica parada aqui?, desde quando espera). `lider`: quem a chamou, como o grupo mostra; nada, se ninguém a chamou.

    Quem sumiu (o jogo caiu, ou fechou) é esperada no mesmo lugar por `dupla.ESPERA`. Quem saiu andando é seguida, como sempre."""
    sumiu = lider is not None and (not lider["zona"] or lider.get("sumiu_la") and lider["zona"] != zona)
    if not sumiu:
        return False, None
    desde = t if desde is None else desde
    return t - desde < a_dupla.ESPERA, desde


def jogar(servidor, nome, preset, parar, limite=None, assalto=0, so=False, vida=None, posto=None):
    """`posto`: onde espera quem é da dupla da porta. Ela não caça por conta própria: só se defende, e luta ao lado de quem a chamou."""
    rng = random.Random(nome)
    token = personagem(servidor, nome, preset, posto is not None)
    post(servidor, "/api/observatorio", {"token": token, "aceita": True, "teste": True})      # entra nas contagens, do lado dos testes
    z = post(servidor, "/api/zona/entrar", {"token": token, "zona": "campo_aberto"})
    inicio = time.monotonic()
    chao, de_pe = terreno.da_zona("campo_aberto"), None
    barra, r, desde = z["barra"], z["retrato"], 0
    pos, alvo, descanso = list(r["jogador"]["pos"]), None, 0.0
    lider, ver_grupo, fundo = None, 0.0, None
    falar = None                           # (quando, canal, o quê)
    sumiu_em, espera_aqui = None, False    # da dupla: desde quando espera quem sumiu
    k = NOMES.index(nome) if posto is None else a_dupla.NOMES.index(nome)
    meu_grupo = NOMES[SEUS + (k - SEUS) // 5 * 5:][:5][: max(0, assalto - SEUS - (k - SEUS) // 5 * 5)] if assalto and k >= SEUS else []
    if vida is not None:
        meu_grupo, so = [NOMES[x] for x in vida["grupo"]], vida["faz"] == "so"
    abre_caminho = bool(meu_grupo) and meu_grupo[0] == nome
    trajeto, troca = [], rng.uniform(*TROCA)
    lado = k * 2.4 + 0.6                  # cada um tem o seu lugar em volta do líder
    print(f"{z['apelido']} entrou no {z['nome']}.")
    try:
        while not parar.is_set() and (limite is None or time.monotonic() - inicio < limite):
            t = time.monotonic() - inicio
            j, entradas = r["jogador"], []
            if t >= ver_grupo:
                ver_grupo = t + 1.5
                g = post(servidor, "/api/grupo", {"token": token})
                if g["grupo"] is None and g["convites"]:
                    de = g["convites"][0]
                    try:
                        g = post(servidor, "/api/grupo/aceitar", {"token": token, "grupo": de["grupo"]})
                        print(f"{nome} aceitou o convite de {de['de']}.")
                    except urllib.error.HTTPError as e:   # o grupo encheu, ou se desfez: o convite fica para trás
                        print(f"{nome} não entrou no grupo de {de['de']} ({motivo(e)}).")
                if vida is not None and (r.get("janela") or {}).get("id"):
                    try:
                        post(servidor, "/api/chamado", {"token": token, "id": r["janela"]["id"], "aceitar": rng.random() < 0.7})
                    except urllib.error.HTTPError:
                        pass                              # a janela já tinha fechado
                dela = r.get("estrada") or {}
                if dela.get("pontos") and not j["em_combate"] and not j["caido"]:
                    try:
                        post(servidor, "/api/atributos", {"token": token, "acao": "sugerido"})
                    except urllib.error.HTTPError:
                        pass                              # uma luta começou: tenta depois
                if dela.get("degrau") == "Aprendiz" and dela["nivel"] >= 8 and not j["em_combate"] and not j["caido"] and z["zona"] == "campo_aberto":
                    try:
                        p = post(servidor, "/api/estrada", {"token": token, "acao": "escolher", "caminho": rng.choice(sorted(ESTRADAS))})
                        print(f"{nome} escolheu: {p['nome']}.")
                    except urllib.error.HTTPError:
                        pass                              # uma luta começou: tenta depois
                if abre_caminho:
                    ja = {m["apelido"] for m in g["grupo"]["membros"]} if g["grupo"] else {nome}
                    for outro in [x for x in meu_grupo if x not in ja][:1]:
                        try:
                            post(servidor, "/api/grupo/convidar", {"token": token, "apelido": outro})
                        except urllib.error.HTTPError:
                            pass                          # ainda não chegou
                    if assalto and z["zona"] == "campo_aberto" and math.dist(pos, PEDREIRA) < 5.0 and (len(ja) == len(meu_grupo) or t > 40):
                        try:
                            z = post(servidor, "/api/zona/entrar", {"token": token, "zona": "fundo"})
                        except urllib.error.HTTPError as e:
                            print(f"{nome} não conseguiu descer ({motivo(e)}).")
                            ver_grupo = t + 15.0
                        else:
                            print(f"{nome} desceu com o grupo dele.")
                            fundo, inicio = NoFundo(rng, z["barra"], espera=True), time.monotonic()
                            chao, limite = fundo.chao, None if limite is None else max(0.0, limite - t)
                            r, desde, alvo, descanso, ver_grupo = z["retrato"], 0, None, 0.0, 1.5
                            pos = list(r["jogador"]["pos"])
                            continue
                quem = next((m for m in g["grupo"]["membros"] if m["lider"]), None) if g["grupo"] else None
                lider = quem["id"] if quem and quem["id"] != j["id"] else None
                if posto is not None:
                    espera_aqui, sumiu_em = espera_por_quem_sumiu(quem if lider else None, z["zona"], sumiu_em, t)
                    if sumiu_em is not None and not espera_aqui or quem is not None and lider is None:      # esperou o bastante; ou quem chamou foi embora, e sobrou a dupla
                        post(servidor, "/api/grupo/sair", {"token": token})
                        lider, quem, sumiu_em, ver_grupo = None, None, None, t
                    if lider is None and z["zona"] != "campo_aberto":
                        quem, lider = {"zona": "campo_aberto"}, j["id"]                          # volta para a porta pelo mesmo caminho de quem acompanha
                if lider and not espera_aqui and quem["zona"] in ("campo_aberto", "dungeon", "fundo") and quem["zona"] != z["zona"]:
                    try:                                  # o líder desceu à masmorra, ou voltou dela: vai atrás
                        z = post(servidor, "/api/zona/entrar", {"token": token, "zona": quem["zona"]})
                    except urllib.error.HTTPError as e:
                        print(f"{nome} não conseguiu acompanhar ({motivo(e)}).")
                    else:
                        print(f"{z['apelido']} foi para o {z['nome']}.")
                        fundo = NoFundo(rng, z["barra"], espera=True) if z["zona"] == "fundo" else None
                        de_pe = [True] * len(masmorra.COLUNAS)
                        inicio, chao = time.monotonic(), fundo.chao if fundo else masmorra.terreno_da_planta() if z["zona"] == "dungeon" else terreno.da_zona(z["zona"])
                        limite = None if limite is None else max(0.0, limite - t)
                        r, desde, alvo, descanso, ver_grupo = z["retrato"], 0, None, 0.0, 1.5
                        sumiu_em = None if sumiu_em is None else sumiu_em - t      # o relógio recomeçou
                        pos = list(r["jogador"]["pos"])
                        continue
            if math.dist(pos, j["pos"]) > 1.5:
                pos = list(j["pos"])                      # o servidor manda: renasceu, investiu ou ficou para trás
            caido = min((o for o in r["outros"] if o["grupo"] and o["caido"]), key=lambda o: math.dist(pos, o["pos"]), default=None)
            chefe = next((o for o in r["outros"] if o["id"] == lider), None)
            if chao and z["zona"] == "dungeon" and (colunas := r.get("masmorra", {}).get("colunas")) not in (None, de_pe):
                masmorra.por_colunas(chao, colunas)               # por onde a coluna caiu já se passa
                de_pe = list(colunas)
            perigo = next((p for p in r.get("masmorra", {}).get("pancadas", []) if math.dist(p["pos"], pos) < p["raio"] + 0.6), None)
            if fundo is not None and "guardiao" in r:
                pos, feitas = fundo.decidir(r, pos, t)
                entradas += [{**e, "t": t} for e in feitas] + [{"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]}]
            elif assalto and abre_caminho and z["zona"] == "campo_aberto" and not j["caido"]:
                if math.dist(pos, FOGO_DA_VILA) < 400 and math.dist(pos, PEDREIRA) > 150:
                    pos = andar(chao, pos, FOGO_DA_VILA, 2.5)
                    if math.dist(pos, FOGO_DA_VILA) < 3.2:
                        try:
                            post(servidor, "/api/fornalha/viajar", {"token": token, "zona_viva": z["zona_viva"], "para": "pedreira"})
                        except urllib.error.HTTPError:
                            pass
                else:
                    pos = andar(chao, pos, PEDREIRA, 3.5)
                entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
            elif not j["caido"] and (abrigo := onde_se_abrigar(r, pos, lider)) is not None:
                pos = andar(chao, pos, abrigo, 0.3)
                entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
            elif not j["caido"] and perigo:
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
                if posto is not None and lider is None:
                    c = escolher_alvo({**r, "criaturas": [x for x in r["criaturas"] if x["contra_voce"]]}, pos, alvo)
                elif (t >= descanso or lider) and (100 * j["hp"] / j["hp_max"] > 45 or j["em_combate"] or lider):
                    c = escolher_alvo(r, pos, alvo, lider, so and lider is None)
                lugar = None
                if chefe:
                    lugar = [chefe["pos"][0] + 2.8 * math.cos(lado), chefe["pos"][1] + 2.8 * math.sin(lado)]
                    if chao and not chao.livre(tuple(lugar)):
                        lugar = chefe["pos"]
                if posto is not None and lider is None and c is None:
                    lugar = posto
                onde = no_salao_do_rei(r, chao, pos, j["id"]) if posto is not None and z["zona"] == "dungeon" else None
                if onde is not None:
                    lugar = None                          # no salão quem manda é o Rei: os dois passos se anulariam
                if lugar and math.dist(pos, lugar) > (LONGE_DO_LIDER if c else 0.6 if lugar is posto else 1.5):
                    c = None
                    pos = andar(chao, pos, lugar, 0.3)
                    entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                elif vida is not None and lider is None and z["zona"] == "campo_aberto":
                    if vida["campo"] and t > troca:       # cansou do lugar: vai ver outro
                        vida["campo"], troca, trajeto = rng.choice([x for x in ORDEM if x != vida["campo"]]), t + rng.uniform(*TROCA), []
                    carroca = r.get("caravana")
                    centro, perto = (CAMPOS[vida["campo"]].centro, CAMPOS[vida["campo"]].raio) if vida["campo"] else (tuple(carroca["pos"]), 7.0) if carroca else (o_andar.ESTRADA[0], 7.0)
                    if math.dist(pos, centro) > perto:
                        if c is None or not c["contra_voce"]:
                            c = None                      # no caminho, só luta quem é atacado
                            if carroca and not vida["campo"] or not trajeto:
                                trajeto = rota(pos, centro)
                            if math.dist(pos, trajeto[0]) < 5.0 and len(trajeto) > 1:
                                trajeto.pop(0)
                            pos = andar(chao, pos, trajeto[0], 0.5)
                            entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                    else:
                        trajeto = []
                if onde is not None:
                    ajudante = next((x for x in r["criaturas"] if x["id"] != "rei" and x["estado"] == "combate"), None)
                    mira_nele = any(x["id"] == "rei" and x["contra_voce"] for x in r["criaturas"])
                    c = ajudante if not mira_nele else None       # o trabalhador que ele chamou apanha; ele, não
                    if c is None and math.dist(pos, onde) > 0.4:
                        pos = andar(chao, pos, onde, 0.2)
                        entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                    if c is None and j["atacando"]:
                        entradas += [{"tipo": "arma", "t": t, "guardada": g_} for g_ in (True, False)]      # guardar larga o alvo; sacar de novo só põe a espada na mão
                alvo = c["id"] if c else None
                if c:
                    d = math.dist(pos, c["pos"])
                    fica = DE_LONGE if de_longe(barra) else 2.2
                    arte = escolher_arte(r, barra, c, pos, rng)
                    if not j["conjurando"]["id"] and d > fica + 0.4 and not (arte and fica > 3.0):
                        pos = andar(chao, pos, c["pos"], fica)
                        entradas.append({"tipo": "posicao", "t": t, "x": pos[0], "z": pos[1]})
                    if arte:
                        entradas.append({**arte, "t": t})
                elif (arte := escolher_arte(r, barra, None, pos, rng)) is not None:
                    entradas.append({**arte, "t": t})                    # entre uma luta e outra, quem cura cura
            r = post(servidor, "/api/zona/entradas", {"token": token, "zona_viva": z["zona_viva"], "entradas": entradas, "desde": desde})
            for e in r["eventos"]:
                desde = max(desde, e["n"])
                if e["tipo"] == "abateu":
                    print(f"{nome} abateu {e['nome']} (+{e.get('xp', 0)} XP)")
                    descanso = t + rng.uniform(1.0, 4.0)
                elif e["tipo"] == "fala" and posto is None and falar is None and (resposta := responder(e, j["id"], rng)):
                    falar = (time.monotonic() + rng.uniform(1.2, 3.5), "perto" if e["canal"] == "grito" else e["canal"], resposta, e["de"])
                elif e["tipo"] == "derrota":
                    print(f"{nome} caiu.")
                    trajeto = []
                elif e["tipo"] == "estrada":
                    barra = e["barra"]
                    print(f"{nome}: {e['titulo']}")
                elif e["tipo"] == "reanimado" and e["por"] == j["id"]:
                    print(f"{nome} levantou alguém do grupo.")
            if falar is not None and time.monotonic() >= falar[0]:
                try:
                    post(servidor, "/api/conversa", {"token": token, "canal": falar[1], "texto": falar[2], **({"para": falar[3]} if falar[1] == "sussurro" else {})})
                except urllib.error.HTTPError:
                    pass                                  # falou demais, ou saiu do grupo
                falar = None
            parar.wait(PASSO)
    finally:
        try:
            if posto is None or parar.is_set() or limite is not None:      # senão foi um tropeço da rede: volta já, e continua no grupo de quem a chamou
                post(servidor, "/api/grupo/sair", {"token": token})
                post(servidor, "/api/zona/sair", {"token": token, "zona_viva": z["zona_viva"]})
        except OSError:
            pass


def rodar(*args):
    da_porta, parar, tomada = len(args) > 8, args[3], 0
    while True:
        comecou = time.monotonic()
        try:
            jogar(*args)
        except OSError as e:
            print(f"{args[1]} saiu: {motivo(e)}. O servidor está rodando?")
            if not da_porta:
                return
            codigo = e.code if isinstance(e, urllib.error.HTTPError) else 0
            tomada = tomada + 1 if codigo == 404 and time.monotonic() - comecou < 30.0 else 0
            if tomada >= 3:
                print(f"Outro programa já move {args[1]}. Este para aqui.")
                return
            if not parar.wait(60.0 if codigo == 400 else 2.0):
                continue                                  # quem espera na porta não desiste por causa de um tropeço do servidor
        return


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Companheiros de teste para o multijogador.")
    ap.add_argument("--servidor", default="http://127.0.0.1:8765")
    ap.add_argument("--quantos", type=int, default=2, choices=range(1, len(NOMES) + 1), metavar=f"1 a {len(NOMES)}")
    ap.add_argument("--preset", default="guerreiro", choices=[*CAMINHOS, "misto"], help="misto: um de cada caminho")
    ap.add_argument("--assalto", action="store_true", help="quem não for do seu grupo forma o próprio e desce à pedreira, para enfrentar o Guardião com você")
    ap.add_argument("--sozinhos", action="store_true", help="cada um caça por si, sem ajudar os outros: é disso que o Cardinal precisa para falar de quem joga só")
    ap.add_argument("--dupla", action="store_true", help="Mécia e Soeiro, que esperam na porta do Depósito por quem já escolheu a classe")
    ap.add_argument("--vida", action="store_true", help="cada um com o seu objetivo, sozinho ou em grupo, espalhados pelo Andar")
    ap.add_argument("--com-o-servidor", action="store_true", help=argparse.SUPPRESS)      # quem chamou foi o servidor: quando ele fecha, por qualquer motivo, a entrada acaba
    ap.add_argument("--de", type=int, default=0, help=argparse.SUPPRESS)
    ap.add_argument("--segundos", type=float, default=None, help="sai sozinho depois deste tempo")
    a = ap.parse_args()
    if a.vida and a.assalto:
        ap.error("ou cada um tem a sua vida, ou todos descem juntos")
    if a.dupla and (a.vida or a.assalto or a.sozinhos):
        ap.error("a dupla da porta só espera na porta")
    if a.vida and not any(x.startswith("--preset") for x in sys.argv):
        a.preset = "misto"
    if a.de:
        ARQUIVO = ARQUIVO.with_name(f"companheiros_{a.de}.json")      # cada programa guarda os seus
    parar = threading.Event()
    if a.com_o_servidor:
        threading.Thread(target=lambda: (sys.stdin.read(), parar.set()), daemon=True).start()
    if a.dupla:
        a.quantos = len(a_dupla.NOMES)
    fios = [threading.Thread(target=rodar, args=(a.servidor.rstrip("/"), nome, classe, parar, a.segundos, 0, False, None, onde)) for classe, (nome, onde) in a_dupla.QUEM.items()] if a.dupla else [
            threading.Thread(target=rodar, args=(a.servidor.rstrip("/"), n, CAMINHOS[k % len(CAMINHOS)] if a.preset == "misto" else a.preset, parar, a.segundos, a.quantos if a.assalto else 0, a.sozinhos, papel(k, a.quantos) if a.vida else None))
            for k, n in list(enumerate(NOMES[: a.quantos]))[a.de: a.de + POR_PROGRAMA]]
    # muita gente num programa só se atropela: cada dez companheiros ganham o seu
    outros = [subprocess.Popen([sys.executable, __file__, *sys.argv[1:], "--de", str(k)]) for k in range(POR_PROGRAMA, a.quantos, POR_PROGRAMA)] if a.de == 0 else []
    for f in fios:
        f.start()
    try:
        while any(f.is_alive() for f in fios):
            time.sleep(0.3)
    except KeyboardInterrupt:
        parar.set()
    for f in fios:
        f.join()
    for p in outros:
        p.wait()
