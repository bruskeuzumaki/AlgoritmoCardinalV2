"""O jogo em texto, para quem joga lendo: o Visitante de ensaio. Não muda o jogo: só mostra em palavras o que a tela do Unreal mostra, e faz com o corpo o que ele mandar.

    python3 -m estudos.visitante PASTA [PORTA]          # abre (ou continua) a partida guardada em PASTA
    python3 estudos/visitante.py --dizer PORTA olhar    # manda um comando e mostra a resposta

O relógio é de mentira: só anda quando o visitante faz alguma coisa (ou lê), e assim uma partida de horas cabe em minutos. Mécia e Soeiro são o programa deles
(companheiro.py), no mesmo relógio. Quem joga só fala com a porta: nunca vê o código, nem o que a tela não mostra. O que ele achou fica em PASTA/retorno.md."""
from __future__ import annotations
import json
import math
import os
import random
import sys
import threading
import time
import unicodedata
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--dizer":
    corpo = " ".join(sys.argv[3:]).encode()
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f"http://127.0.0.1:{sys.argv[2]}/", corpo), timeout=600) as resposta:
        print(resposta.read().decode())
    sys.exit()

import companheiro as corpo_  # noqa: E402
from cardinal import alquimia, andar, dupla, informante, jornada, masmorra, terreno  # noqa: E402
from cardinal.persistencia import Banco  # noqa: E402
from cardinal.ferraria import RECEITAS  # noqa: E402
from cardinal.ferraria import ao_vivo as forja_ao_vivo  # noqa: E402
from cardinal.raridade import NA_TELA as NA_TELA_DA_RARIDADE  # noqa: E402
from cardinal.servico import ErroDoServico, Servico, criar_servidor  # noqa: E402

PASSO, DIA_EM, PALAVRAS_POR_SEGUNDO = 0.15, 8.0, 3.5
BIGORNA, BANCADA = (7.5, 4.5), (14.0, 4.5)                    # Forja.cpp e Alquimia.cpp
ALCANCE, A_VISTA = 3.2, 40.0
NA_TELA = lambda x: int(round(x * 10))                         # noqa: E731  a tela mostra dez vezes o número do servidor
TIPOS = ("gostei", "estranhei", "nao_entendi", "chato", "ideia", "sobre_mudanca")


def simples(x: str) -> str:
    return unicodedata.normalize("NFD", x.casefold()).encode("ascii", "ignore").decode().strip()


def rumo(de, para) -> str:
    """Para que lado fica, como a tela diz. Norte é +z."""
    a = math.degrees(math.atan2(para[0] - de[0], para[1] - de[1])) % 360
    return ("ao norte", "a nordeste", "a leste", "a sudeste", "ao sul", "a sudoeste", "a oeste", "a noroeste")[int((a + 22.5) // 45) % 8]


class Relogio:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t


class Compasso:
    """Faz o programa da dupla andar no relógio de mentira: cada um só dá o próximo passo quando a hora dele chega."""

    def __init__(self, relogio: Relogio) -> None:
        self.relogio, self.cond, self.acorda, self.livre, self.fim, self.longe = relogio, threading.Condition(), {}, None, False, True

    def is_set(self) -> bool:
        return self.fim

    def wait(self, s: float) -> bool:
        eu = threading.get_ident()
        with self.cond:
            self.acorda[eu] = self.relogio.t + (max(s, 2.5) if self.longe else s)
            if self.livre == eu:
                self.livre = None
            self.cond.notify_all()
            self.cond.wait_for(lambda: self.fim or self.livre == eu)
        return self.fim

    def andar(self) -> None:
        for eu, quando in sorted(self.acorda.items(), key=lambda x: x[1]):
            if quando <= self.relogio.t:
                with self.cond:
                    self.livre = eu
                    self.cond.notify_all()
                    self.cond.wait_for(lambda: self.livre is None, timeout=5.0)
                    self.livre = None


class Jogo:
    def __init__(self, pasta: str, semente: int = 3, dias: int = 90, antes_de_acordar=None) -> None:
        self.pasta = pasta
        os.makedirs(pasta, exist_ok=True)
        self.relogio, self.rng = Relogio(), random.Random(semente)
        self.banco = Banco(os.path.join(pasta, "mundo.db"))
        self.s = Servico(semente=semente, dias=dias, banco=self.banco, relogio=self.relogio)
        if antes_de_acordar is not None:                           # para os testes: em que passo e nível ele acorda
            antes_de_acordar(self.s)
        self.novidades: list[str] = []
        self.janela, self.opcoes, self.ja_vistas, self.passou_por, self.avisado = "", [], set(), [], set()
        self.dia_em, self.desde, self.r, self.parou, self.comandos, self.ultima_missao, self.pediu = DIA_EM, 0, None, False, 0, "", ""
        self.perigo_em, self.fase, self.em_luta, self.caiu = 0.0, "", False, False
        quem = os.path.join(pasta, "quem.json")
        self.volta = os.path.exists(quem)
        if self.volta:
            with open(quem, encoding="utf-8") as f:
                guardado = json.load(f)
            self.token, self.antes = guardado["token"], guardado["jogou"]
        else:
            self.token, self.antes = self.s.novo_visitante("aprendiz")["token"], 0.0
        # a dupla, no compasso do relógio de mentira; ela chega à porta antes de o visitante acordar
        self.srv = criar_servidor(self.s, "127.0.0.1", 0)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.compasso = Compasso(self.relogio)
        corpo_.time = type("Tempo", (), {"monotonic": staticmethod(self.relogio)})
        self.dupla = [threading.Thread(target=corpo_.rodar, args=(f"http://127.0.0.1:{self.srv.server_address[1]}", nome, classe, self.compasso, None, 0, False, None, onde), daemon=True)
                      for classe, (nome, onde) in dupla.QUEM.items()]
        for f in self.dupla:
            f.start()
        time.sleep(1.5)
        self.compasso.longe = False
        for _ in range(150):
            self.relogio.t += PASSO
            self.compasso.andar()
        self.entrar("campo_aberto")
        self.guardar()

    # --- o mundo anda ------------------------------------------------------------------------------------------
    @property
    def eu(self):
        return self.s.visitantes[self.token]

    @property
    def pos(self):
        return self._pos

    def encerrar(self) -> None:
        """Guarda a partida e solta o que foi preso: a dupla, o servidor e o relógio do programa dela."""
        self.guardar()
        with self.compasso.cond:
            self.compasso.fim = True
            self.compasso.cond.notify_all()
        for f in self.dupla:
            f.join(timeout=5.0)
        corpo_.time = time
        self.srv.shutdown()
        self.srv.server_close()
        self.s.parar()
        self.banco.fechar()

    def guardar(self) -> None:
        self.s.salvar(com_mundo=True)
        with open(os.path.join(self.pasta, "quem.json"), "w", encoding="utf-8") as f:
            json.dump({"token": self.token, "jogou": self.antes + self.relogio.t}, f)

    def entrar(self, zona: str) -> None:
        self.z = self.s.entrar_na_zona(self.token, zona)
        self.inicio, self.desde, self.barra, self.r = self.relogio.t, 0, self.z["barra"], self.z["retrato"]
        self.chao = terreno.da_zona(zona) if zona == "campo_aberto" else masmorra.terreno_da_planta() if zona == "dungeon" else terreno.da_zona(zona)
        self.lendo = False
        self._pos, self.onde, self.regioes = list(self.r["jogador"]["pos"]), zona, self.z["regras"].get("regioes") or []
        self.contar(f"Você entrou em {self.z['nome']}.")

    def contar(self, texto: str) -> None:
        if texto and (not self.novidades or self.novidades[-1] != texto):
            self.novidades.append(texto)

    def passo(self, entradas=(), dt: float = PASSO, para=None) -> None:
        self.relogio.t += dt
        t = self.relogio.t - self.inicio
        self.compasso.longe = self.onde == "campo_aberto" and math.dist(self._pos, masmorra.DIANTE_DA_BOCA) > 60 and not self.r["jogador"]["grupo"]
        self.compasso.andar()
        if self.relogio.t >= self.dia_em:
            self.dia_em += DIA_EM
            self.s.avancar_dia()
        envia = [{**e, "t": t} for e in entradas]
        if para is not None:
            self._pos = list(para)
            envia.append({"tipo": "posicao", "t": t, "x": para[0], "z": para[1]})
        if self.onde == "dungeon":
            masmorra.por_colunas(self.chao, self.r["masmorra"]["colunas"])
        self.r = self.s.entradas_da_zona(self.z["zona_viva"], self.token, envia, self.desde)
        j = self.r["jogador"]
        if math.dist(self._pos, j["pos"]) > 1.5:
            self._pos = list(j["pos"])
        for e in self.r["eventos"]:
            if e["n"] > self.desde:
                self.desde = e["n"]
                self.evento(e)
        if (janela := self.r.get("janela")) and janela["id"] not in self.avisado:
            self.avisado.add(janela["id"])
            self.contar(f"[uma janela desce do alto da tela] NOVA MISSÃO: {janela['titulo']}. {janela['texto']} {janela['objetivo']} ({janela['moedas']} moedas, pagas ali mesmo). Y Aceitar / N Agora não (comandos: sim, nao)")
            self.parou = True
        if u := self.r.get("unico"):                               # HudRisca.cpp
            if u.get("perigo") and not u.get("luta") and self.relogio.t > self.perigo_em:
                self.perigo_em, self.parou = self.relogio.t + 60.0, True
                self.contar("[faixa vermelha] Lugar perigoso. O que vive aqui é muito mais forte que você.")
            fase = (u.get("risco") or {}).get("fase", "")
            if fase and fase != self.fase:
                self.contar("[faixa no meio da tela] O fogo vem na sua direção!" if u["risco"]["em_voce"] else "[faixa] Saia da linha de fogo")
                self.parou = self.parou or u["risco"]["em_voce"]
            if u.get("preso", 0) > 0 and self.fase != "preso":
                self.contar("[faixa] A lâmina cravou no chão. Bata agora!")
            self.fase = "preso" if u.get("preso", 0) > 0 else fase
        for c in self.coisas():
            if c["id"] not in self.ja_vistas and math.dist(self._pos, c["pos"]) < 22.0:
                self.ja_vistas.add(c["id"])
                self.passou_por.append(c["nome"])
        if j["caido"] and not self.caiu:
            self.contar(f"VOCÊ CAIU. {'Espere: alguém pode levantar você.' if j['grupo'] else ''} (comandos: esperar 5, ou renascer para voltar)")
            self.parou = True
        self.caiu = j["caido"]
        if j["em_combate"] and not self.em_luta:
            quem = ", ".join(c["nome"] for c in self.r["criaturas"] if c["contra_voce"])
            if quem:
                self.parou = True
        self.em_luta = j["em_combate"]

    def em_luta_perto(self) -> bool:
        """Há luta aqui: o visitante não fica lendo com calma, e o que acontecer devolve a vez a ele."""
        return self.r["jogador"]["em_combate"] or self.onde == "dungeon" and any(c["estado"] == "combate" and math.dist(c["pos"], self._pos) < 40 for c in self.r["criaturas"])

    def passar(self, segundos: float) -> None:
        ate = self.relogio.t + segundos
        while self.relogio.t < ate - 1e-6 and not (self.parou and self.em_luta_perto()):
            self.passo(dt=min(0.5, ate - self.relogio.t))

    def ler(self, sim: bool) -> None:
        """Como o Unreal: conta ao servidor se há uma janela aberta."""
        if sim != self.lendo:
            self.lendo = sim
            self.passo([{"tipo": "janela", "aberta": sim}])

    def evento(self, e) -> None:
        """As mesmas frases do registro e dos letreiros do Unreal (Zona.cpp, ZonaJornada.cpp, ZonaEstrada.cpp)."""
        tipo, eu = e["tipo"], self.eu.pid
        nome = next((c["nome"] for c in self.r["criaturas"] if c["id"] == e.get("criatura")), "A criatura")
        if tipo == "dano":
            if e.get("de") in ("", None, eu):
                self.soma["dei"] += e["valor"]
                self.soma["golpes"] += 1
        elif tipo == "ferido":
            self.soma["levei"] += e["valor"]
            if e.get("golpe") in ("golpe_pesado", "salto"):
                self.contar(f"{nome} acertou um golpe pesado: {NA_TELA(e['valor'])}.")
            elif e.get("golpe") in ("licao", "conta"):
                self.contar("O teto levou metade da sua vida. Da próxima vez, ele derruba." if e["golpe"] == "licao" else "O teto caiu em cima de você.")
            elif e.get("golpe") in ("risco", "risco_licao"):
                self.contar(f"{nome} passou por cima de você" + (" e levou metade da sua vida. Da próxima vez, ele derruba." if e["golpe"] == "risco_licao" else "."))
        elif tipo == "abateu":
            self.contar((e.get("dito") or f"{e['nome']} caiu.") + f" (+{e.get('xp', 0):.1f} XP)")
        elif tipo == "jornada":
            n = self.r.get("jornada")
            self.contar("*** Missão cumprida" + (f" · +{e['moedas']} moedas" if e.get("moedas") else "") + f": {e['tarefa'] or 'Mais um passo'}. {e['texto']}"
                        + (f" Você sabe: {e['sabe']}" if e.get("sabe") else "") + (f" Falta saber: {e['falta']}" if e.get("falta") else "")
                        + (f" [letreiro grande: {e['letreiro']}. {e.get('letreiro_menor', '')}]" if e.get("letreiro") else ""))
            if n and not n.get("quieta"):
                self.contar(f"*** Nova missão: {n['titulo']}. {n['fazer']}.")
            self.parou, self.pediu = True, "Uma parte acabou. Conte o que você achou dela (contar) antes de seguir."
        elif tipo == "estrada":
            self.barra = e["barra"]
            self.contar(f"*** {e['titulo']}. {e.get('texto', '')}" + (f" Você aprendeu: {', '.join(e['aprendeu'])}." if e.get("aprendeu") else ""))
            if (e.get("pontos") or {}).get("ganhou"):
                self.contar(f"Você ganhou {e['pontos']['ganhou']} pontos de atributo. Aperte C para distribuir.")
        elif tipo == "atributos":
            self.barra = e["barra"]
        elif tipo == "chamado_cumprido":
            self.contar(f"*** MISSÃO CUMPRIDA: {e['titulo']}. {e['texto']} +{e['moedas']} moedas")
        elif tipo == "monstro_conjurando":
            self.contar(f"{nome}: " + {"Salto": "Vai saltar!", "Cabeçada": "Cabeçada! Saia de perto"}.get(e.get("nome"), "Golpe pesado!"))
        elif tipo == "aggro":
            self.contar(e.get("dito") or f"{nome} avança contra você.")
        elif tipo == "desistiu" and nome != "A criatura":
            self.contar(f"{nome} desistiu e voltou para o seu canto.")
        elif tipo == "fugiu" and nome != "A criatura":
            self.contar(f"{nome} não quer mais lutar e foge, mancando.")
        elif tipo == "interrompeu":
            self.contar("Interrompido!")
        elif tipo == "falhou" and e["motivo"] != "nenhum alvo":        # este é do corpo, que bate em quem acabou de cair
            self.contar(f"[aviso vermelho] {e['motivo']}")
        elif tipo == "falhou":
            return
        elif tipo == "fala":
            self.contar(f"[conversa] {e.get('apelido') or e.get('nome') or 'Alguém'}: {e['texto']}")
        elif tipo == "lamina":
            self.contar(f"{e['nome']}: {e['texto']}")
        elif tipo == "grupo":
            self.contar(f"[grupo] {e.get('texto', '')}")
        elif tipo in ("jogador_caiu", "reanimado"):
            quem = "Você" if e["jogador"] == eu else next((o["apelido"] for o in self.r["outros"] if o["id"] == e["jogador"]), "Alguém")
            if tipo == "reanimado":
                self.contar("Uma martelada, muito longe. A chama pegou de novo." if quem == "Você" else f"{quem} está de pé.")
            elif quem != "Você":
                self.contar(f"{quem} caiu! Chegue perto e aperte E.")
                self.parou = True
        elif tipo in DO_DEPOSITO:
            self.contar(DO_DEPOSITO[tipo] if not (tipo == "placa" and e["certa"]) else "A placa acende.")
            if tipo in ("conta", "pancada"):
                self.parou = True
        elif e.get("texto"):
            self.contar((f"{e['titulo']}. " if e.get("titulo") else "") + str(e["texto"]) + (f" Falta saber: {e['falta']}" if e.get("falta") else ""))
        elif tipo not in MUDOS:
            self.anotar_falta(e)

    def anotar_falta(self, e) -> None:
        """Um acontecimento que a tela mostra e este programa ainda não sabe contar: fica para quem cuida dele, e não para o visitante."""
        with open(os.path.join(self.pasta, "sem_texto.log"), "a", encoding="utf-8") as f:
            f.write(json.dumps({k: v for k, v in e.items() if k != "barra"}, ensure_ascii=False) + "\n")

    soma = {"dei": 0.0, "levei": 0.0, "golpes": 0}

    # --- o que se vê --------------------------------------------------------------------------------------------
    def coisas(self):
        """O que se usa com E e está à vista, com a frase que a tela mostra de perto."""
        r, lista = self.r, []
        por = lambda i, nome, pos, dica, faz, alcance=ALCANCE: lista.append({"id": i, "nome": nome, "pos": tuple(pos), "dica": dica, "faz": faz, "alcance": alcance})      # noqa: E731
        for o in r["outros"]:
            if o["caido"] and o["levantavel"]:
                por("caido " + o["id"], o["apelido"] + " (no chão)", o["pos"], f"E   levantar {o['apelido']}", lambda o=o: self.levantar(o), 2.8)
        if self.onde == "campo_aberto":
            gasta = (arma := self.na_mao()) is not None and arma.get("desgaste", 0) >= 0.5
            por("mestra", "Mestra da Guilda, atrás do balcão", jornada.MESTRA, "E   falar com a Mestra da Guilda", self.ver_mestra, jornada.PERTO_DA_MESTRA)
            por("bigorna", "bigorna da oficina", BIGORNA, "E   usar a bigorna" + ("        K   consertar a sua arma" if gasta else ""), self.ver_oficina)
            por("bancada", "bancada do alquimista", BANCADA, "E   usar a bancada do alquimista", self.ver_alquimia)
            acesas = set(andar.acesas(self.eu.fornalhas))
            for f in andar.fornalhas_de(andar.ORIGEM):
                por(f.id, f.nome + (" (acesa)" if f.id in acesas else " (apagada)"), f.pos, "E   olhar para dentro do fogo" if f.id in acesas else f"E   acender a {f.nome}", self.na_fornalha)
            for v in self.s._veios():
                por("veio " + v["id"], "veio de ferro" if not v["nome"] else v["nome"], v["pos"], "E   tentar o veio (está seco, volta com os dias)" if v["nivel"] == "seco" else f"E   bater no veio ({v['nivel']})", self.no_veio, 3.4)
            por("casebre", "casebre", andar.SOLEIRA, "E   olhar o casebre à venda", lambda: self.contar("O casebre está à venda. (Neste ensaio a casa não abre.)"))
            por("oria", "Ória, a que escuta, ao lado do poço", informante.POSTO, "E   falar com Ória, a que escuta", self.ver_oria)
            c = r.get("cinzal")
            if c:
                for x in c["rastros"]:
                    if not x["visto"]:
                        por("rastro " + x["id"], x["nome"], x["pos"], "E   examinar", lambda x=x: self.usar_no_lugar(x["id"]))
                if c["pode"] == "decidir":
                    por("loba", "a loba que manca", self._pos, "E   decidir o que fazer com ela", self.ver_loba)
                elif c["avental"]:
                    por("avental", "alguma coisa no meio da cinza", self._pos if c["pode"] == "avental" else jornada.ONDE["cinzal"][0], "E   examinar", lambda: self.usar_no_lugar("avental"))
            por("boca", "O Depósito do Rei Golem (uma porta de pedra)", masmorra.BOCA, "E   descer ao Depósito do Rei Golem", self.descer)
            k = r.get("cavaleiro") or {}
            if k.get("pos") and k.get("pode"):
                por("cavaleiro", "um cavaleiro", k["pos"], {"golpear": "Segure E para erguer a arma. Quanto mais alto, mais forte. Ou vá embora", "ajoelhar": "E   ajoelhar diante dele", "desafiar": "E   cruzar espadas com ele"}.get(k["pode"], ""),
                    lambda k=k: [self.usar_no_lugar(x) for x in (("erguer", "golpear") if k["pode"] == "golpear" else (k["pode"],))], 6.0)
        elif self.onde == "dungeon":
            m = r["masmorra"]
            for p in m["placas"]:
                por("placa " + p["palavra"], f"placa de pedra com o sinal {p['palavra']}" + (" (acesa)" if p["acesa"] else ""), p["pos"], "E   pressionar a placa", lambda p=p: self.usar_no_lugar(p["palavra"]), 3.0)
            por("saida", "A saída", masmorra.CHEGADA, "E   sair do Depósito, de volta ao campo", self.subir)
        for v in r.get("vestigios", []):
            if not v["visto"]:
                por("vestigio " + v["id"], v["nome"] + " (brilha em azul)", v["pos"], f"E   examinar: {v['nome']}", lambda v=v: self.examinar(v["id"]))
        return lista

    def perto(self):
        c = [x for x in self.coisas() if math.dist(x["pos"], self._pos) <= x["alcance"]]
        return min(c, key=lambda x: math.dist(x["pos"], self._pos)) if c else None

    def na_mao(self):
        return next((o for o in self.eu.obras if o["id"] == self.eu.empunhada), None) if self.eu.empunhada else None

    def missao(self) -> str:
        n = self.r.get("jornada")
        if not n or n.get("quieta"):
            return ""
        onde = ""
        if n["marca"]:
            d = math.dist(self._pos, n["marca"]["pos"])
            onde = " | É aqui" if d <= max(3.0, n["marca"]["raio"]) else f" | {d:.0f} m, {rumo(self._pos, n['marca']['pos'])} (marca dourada)"
        quanto = f" | {n['feitos']} de {n['total_do_passo']}" if n["total_do_passo"] > 1 else ""
        return f"MISSÃO ({n['passo']}/{n['total']}) {n['titulo']}: {n['fazer']}{quanto}{onde}" + (f"\n  Falta saber: {n['pergunta']}" if n.get("pergunta") else "") + f"\n  {n['texto']}"

    def olhar(self) -> str:
        r, j, e = self.r, self.r["jogador"], self.r.get("estrada") or {}
        linhas = [f"{j['apelido']} · {e.get('degrau', '')} nível {e.get('nivel', '')} ({e.get('parte', 0):.0%} para o próximo) · vida {NA_TELA(j['hp'])}/{NA_TELA(j['hp_max'])} · {self.eu.moedas} moedas"
                  + (f" · {e['pontos']} pontos de atributo livres (C)" if e.get("pontos") else "") + (f" · em luta" if j["em_combate"] else "")]
        regiao = next((x["nome"] for x in self.regioes if math.dist(x["pos"], self._pos) <= x["raio"]), "")
        linhas.append(f"Lugar: {self.z['nome']}" + (f", {regiao}" if regiao else ""))
        if m := self.missao():
            linhas.append(m)
        for c in r.get("chamados") or []:
            linhas.append(f"MISSÃO EXTRA {c['titulo']}: {c['objetivo']} | {c['feitos']} de {c['total']}")
        proximo = e.get("proximo")
        linhas.append("Habilidades: " + ", ".join(f"{i + 1} {b['nome']}" for i, b in enumerate(self.barra)) + (f" (no nível {proximo['nivel']}: {proximo['nome']})" if proximo else ""))
        bichos = sorted((c for c in r["criaturas"] if c["estado"] not in ("morta",) and math.dist(c["pos"], self._pos) < A_VISTA), key=lambda c: math.dist(c["pos"], self._pos))
        if bichos:
            linhas.append("Criaturas: " + "; ".join(f"{'[caveira] ' if c.get('posto') in ('elite', 'chefe') else ''}{c['nome']}{' <' + c['legenda'] + '>' if c.get('legenda') else ''}{'' if c['vida'] > .99 else f' com {c['vida']:.0%}'}, {math.dist(c['pos'], self._pos):.0f} m {rumo(self._pos, c['pos'])}{' (contra você)' if c['contra_voce'] else ''}" for c in bichos[:6])
                          + (f"; e mais {len(bichos) - 6}" if len(bichos) > 6 else ""))
        gente = [o for o in r["outros"] if math.dist(o["pos"], self._pos) < A_VISTA]
        if gente:
            linhas.append("Pessoas: " + "; ".join(f"{o['apelido']}{' (no seu grupo)' if o['grupo'] else ''}{' (no chão)' if o['caido'] else ''}, {math.dist(o['pos'], self._pos):.0f} m {rumo(self._pos, o['pos'])}" for o in gente[:5]))
        vistas = sorted((c for c in self.coisas() if math.dist(c["pos"], self._pos) < A_VISTA), key=lambda c: math.dist(c["pos"], self._pos))
        if vistas:
            linhas.append("À vista: " + "; ".join(f"{c['nome']}, {math.dist(c['pos'], self._pos):.0f} m {rumo(self._pos, c['pos'])}" for c in vistas[:9]))
        k = r.get("caravana")
        if k and math.dist(k["pos"], self._pos) < 60:
            para = "para a vila" if k["destino"] == "vila" else "para o Pouso"
            linhas.append(f"Caravana {para}, {math.dist(k['pos'], self._pos):.0f} m {rumo(self._pos, k['pos'])}: " + ("Os lobos querem a carga. Tire-os de perto da carroça" if k["estado"] == "atacada" else
                          f"A carroça parte em {k['parte_em']:.0f} s, {para}. Para ir junto, é só andar ao lado" if k["estado"] == "parada" else "Você acompanha a caravana" if k["junto"] else "na estrada"))
        if self.onde == "dungeon":
            m = r["masmorra"]
            z = self._pos[1]
            if any(math.dist(p["pos"], self._pos) < 16 for p in m["placas"]):
                linhas.append(f"Gravado na porta: \"{m['inscricao']}\"")
            if m.get("martelo") and math.dist(m["martelo"], self._pos) > 15:
                linhas.append("No fundo do salão, contra a parede, há um martelo encostado.")
            linhas.append("Portas: " + ", ".join("aberta" if p["aberta"] else "fechada" for p in m["portas"]))
            if z > masmorra.SALAO - 4:
                linhas.append("Colunas do salão: " + "; ".join(f"coluna {i + 1} {'de pé' if ok else 'caída'}, {math.dist(c, self._pos):.0f} m {rumo(self._pos, c)}" for i, (c, ok) in enumerate(zip(masmorra.COLUNAS, m["colunas"]))))
            if m["rachada"] > 0:
                linhas.append(f"A couraça do Rei Golem está rachada ({m['rachada']:.0f} s).")
            for p in m["pancadas"]:
                linhas.append(f"Um círculo vermelho no chão, {math.dist(p['pos'], self._pos):.0f} m de você (raio {p['raio']:.0f} m): a pancada cai em {p['resta']:.1f} s")
            if m["conta"]:
                linhas.append(f"As tochas se apagam; restam {m['conta']['resta']:.0f} s. Há luz no chão atrás das colunas. " + ("Você está na luz." if m["conta"]["seguro"] else "Você está fora da luz."))
        if d := self.dica():
            linhas.append(f"[no pé da tela] {d}")
        return "\n".join(linhas)

    def dica(self) -> str:
        p = self.perto()
        if p:
            return p["dica"]
        if self.antes + self.relogio.t < 1500 and self.onde == "campo_aberto":
            if "andou" not in self.avisado:
                return "W A S D para andar"
            if any(math.dist(c["pos"], self._pos) < 26 for c in self.r["criaturas"]) and "bateu" not in self.avisado:
                return "Botão direito na criatura, ou F, começa o ataque. Os números do teclado usam as suas habilidades"
            if self.eu.obras and not self.eu.empunhada:
                return "Você tem uma arma que você mesmo forjou. K para empunhar"
            if "falou" not in self.avisado:
                return "A Mestra da Guilda, ao lado do quadro de avisos, tem trabalho para você"
        return ""

    # --- o corpo ------------------------------------------------------------------------------------------------
    def achar(self, nome: str):
        """Um lugar, a partir do que o visitante escreveu: (nome, posição, até onde chegar perto); nada, se não há nada assim à vista ou no mapa."""
        q = simples(nome)
        n = self.r.get("jornada")
        if q in ("marca", "marca dourada", "missao") and n and n["marca"]:
            return "a marca dourada", n["marca"]["pos"], max(1.5, n["marca"]["raio"] * 0.6)
        partes = q.split()
        lados = {"norte": (0, 1), "sul": (0, -1), "leste": (1, 0), "oeste": (-1, 0), "nordeste": (.7, .7), "noroeste": (-.7, .7), "sudeste": (.7, -.7), "sudoeste": (-.7, -.7)}
        if partes and partes[0] in lados:
            d = float(next((x for x in partes[1:] if x.replace(".", "").isdigit()), 30))
            dx, dz = lados[partes[0]]
            return f"{d:.0f} m {partes[0]}", (self._pos[0] + dx * d, self._pos[1] + dz * d), 0.5
        if partes and partes[0] == "coluna" and self.onde == "dungeon" and partes[-1].isdigit() and 1 <= int(partes[-1]) <= len(masmorra.COLUNAS):
            i = int(partes[-1]) - 1
            if "atras" in partes or "luz" in partes:
                conta = self.r["masmorra"]["conta"]
                luz = min(conta["abrigos"], key=lambda a: math.dist(a, masmorra.COLUNAS[i])) if conta and conta["abrigos"] else None
                return (f"a luz atrás da coluna {i + 1}", luz, 0.3) if luz else (f"coluna {i + 1}", masmorra.COLUNAS[i], 2.6)
            return f"coluna {i + 1}", masmorra.COLUNAS[i], 2.6
        if q in ("luz", "abrigo") and self.onde == "dungeon" and (conta := self.r["masmorra"]["conta"]) and conta["abrigos"]:
            return "a luz mais perto", min(conta["abrigos"], key=lambda a: math.dist(a, self._pos)), 0.3
        casa = lambda x: all(p in simples(x) for p in partes)                                                  # noqa: E731
        perto = sorted((c for c in self.coisas() if casa(c["nome"]) and (math.dist(c["pos"], self._pos) < A_VISTA + 20 or c["id"] in self.ja_vistas)), key=lambda c: math.dist(c["pos"], self._pos))
        if perto:
            return perto[0]["nome"], perto[0]["pos"], min(2.0, perto[0]["alcance"] - 0.6)
        if "caravana" in q or "carroca" in q:
            k = self.r.get("caravana")
            return ("a caravana", k["pos"], 4.0) if k and math.dist(k["pos"], self._pos) < 120 else None
        for o in self.r["outros"]:
            if casa(o["apelido"]):
                return o["apelido"], o["pos"], 2.5
        for c in sorted(self.r["criaturas"], key=lambda c: math.dist(c["pos"], self._pos)):
            if casa(c["nome"]) and c["estado"] != "morta":
                return c["nome"], c["pos"], 9.0
        for x in self.no_mapa():
            if casa(x["nome"]):
                return x["nome"], x["pos"], max(1.5, x.get("raio", 0) * 0.6)
        return None

    def no_mapa(self):
        """O que o mapa mostra: os lugares, e os campos de caça já vistos ou marcados por uma missão."""
        if self.onde != "campo_aberto":
            return []
        m = self.s.mapa(self.token)
        grade, lado = m["visto"], m["lado"] / max(1, len(m["visto"]))
        visto = lambda p: 0 <= (i := int((p[1] - m["canto"][1]) / lado)) < len(grade) and 0 <= (k := int((p[0] - m["canto"][0]) / lado)) < len(grade[i]) and grade[i][k] != "0"      # noqa: E731
        marcados = {x if isinstance(x, str) else x.get("id") for c in self.s.quadro_da_guilda(self.token)["meus"] for x in c["regioes"]} if self.eu.aceitos else set()
        return [*({**x, "raio": 2.5} for x in m["lugares"]), *({"nome": x["nome"], "pos": x["pos"], "raio": x["raio"], "contrato": x["id"] in marcados} for x in self.regioes if visto(x["pos"]) or x["id"] in marcados)]

    def ir(self, nome: str) -> str:
        alvo = self.achar(nome)
        if alvo is None:
            return f"Você não vê nem conhece nada chamado \"{nome}\". Use o que aparece na tela (olhar), no mapa (mapa), a palavra marca, ou um lado: norte 40."
        oque, destino, perto = alvo
        self.avisado.add("andou")
        self.parou, comecou, melhor, parado = False, self.relogio.t, math.inf, 0
        trajeto = corpo_.rota(self._pos, destino) if self.onde == "campo_aberto" and math.dist(self._pos, destino) > 60 else [tuple(destino)]
        perseguindo = nome if oque not in ("a marca dourada",) and not simples(nome).split()[0] in ("norte", "sul", "leste", "oeste", "nordeste", "noroeste", "sudeste", "sudoeste") else ""
        while math.dist(self._pos, destino) > perto + 0.15:
            if perseguindo == "" and oque == "a marca dourada" and len(trajeto) == 1 and (n := self.r.get("jornada")) and n["qual"] == "caravana" and n["marca"]:
                destino = trajeto[0] = tuple(n["marca"]["pos"])    # a marca anda com a carroça
            if perseguindo and len(trajeto) == 1 and (agora := self.achar(perseguindo)):
                destino = trajeto[0] = tuple(agora[1])
            if len(trajeto) > 1 and math.dist(self._pos, trajeto[0]) < 5.0:
                trajeto.pop(0)
            novo = corpo_.andar(self.chao, list(self._pos), list(trajeto[0]), perto if len(trajeto) == 1 else 0.5)
            self.passo(para=novo)
            d = math.dist(self._pos, trajeto[0]) + 1000 * len(trajeto)
            melhor, parado = (d, 0) if d < melhor - 0.3 else (melhor, parado + 1)
            if self.parou:
                return f"Você ia para {oque}; parou a {math.dist(self._pos, destino):.0f} m de lá ({self.relogio.t - comecou:.0f} s de caminhada)."
            if parado > 40 and math.dist(self._pos, destino) < perto + 1.6:
                break
            if parado > 40:
                return f"Você não achou por onde passar. Está a {math.dist(self._pos, destino):.0f} m de {oque}, que fica {rumo(self._pos, destino)}."
            if self.relogio.t - comecou > 240:
                return f"Você anda há quatro minutos. Ainda faltam {math.dist(self._pos, destino):.0f} m até {oque}."
        return f"Você chegou: {oque} ({self.relogio.t - comecou:.0f} s de caminhada)."

    def acompanhar(self, nome: str) -> str:
        """Andar ao lado de quem anda, por até um minuto."""
        self.parou, comecou = False, self.relogio.t
        while self.relogio.t - comecou < 60.0:
            a = self.achar(nome)
            if a is None:
                return f"Você perdeu de vista: {nome}."
            longe = math.dist(self._pos, a[1]) > 3.5
            self.passo(para=corpo_.andar(self.chao, list(self._pos), list(a[1]), 3.0) if longe else None)
            if self.parou:
                break
        return f"Você acompanhou {a[0]} por {self.relogio.t - comecou:.0f} s."

    def lutar(self, nome: str) -> str:
        q = [p for p in simples(nome).split() if p]
        junto = None
        if "coluna" in q:                                          # "rei golem perto da coluna 2": luta sem sair de lá
            junto = self.achar("coluna " + q[-1])
            q = q[:min(q.index(x) for x in ("perto", "junto", "coluna") if x in q)]
        vivas = [c for c in self.r["criaturas"] if c["estado"] not in ("morta", "voltando") and all(p in simples(c["nome"]) for p in q)]
        if not vivas:
            return f"Não há nenhum \"{nome}\" à vista."
        alvo = min(vivas, key=lambda c: (not c["contra_voce"], math.dist(c["pos"], self._pos)))
        self.avisado.add("bateu")
        self.parou, comecou, vida0 = False, self.relogio.t, self.r["jogador"]["hp"]
        self.soma.update(dei=0.0, levei=0.0, golpes=0)
        chefe, reage, baixa, usadas = alvo["id"] == "rei" or alvo.get("posto") in ("unico", "chefe"), {}, self.r["jogador"]["hp"] / self.r["jogador"]["hp_max"] < 0.35, {}
        longe, primeira = corpo_.de_longe(self.barra), True
        while True:
            j = self.r["jogador"]
            c = next((x for x in self.r["criaturas"] if x["id"] == alvo["id"]), None)
            if j["caido"] or c is None or c["estado"] in ("morta", "voltando"):
                break
            entradas, para = [], None
            perigo = next((p for p in (self.r.get("masmorra") or {}).get("pancadas", []) if math.dist(p["pos"], self._pos) < p["raio"] + 0.5), None)
            if perigo:                                             # vê o círculo no chão e sai de baixo, com a demora e os descuidos de gente
                quando = reage.setdefault(tuple(perigo["pos"]), self.relogio.t + self.rng.uniform(0.4, 1.0) if self.rng.random() > 0.2 else math.inf)
                if self.relogio.t >= quando:
                    para = corpo_.andar(self.chao, list(self._pos), corpo_.fugir(self.chao, self._pos, perigo["pos"]), 0.0)
            if para is None:
                d = math.dist(self._pos, c["pos"])
                fica = corpo_.DE_LONGE if longe else 2.2
                ve = self.chao is None or self.chao.reta(tuple(self._pos), tuple(c["pos"]))
                if primeira and d < (corpo_.DE_LONGE + 1 if longe else 3.4) or j["atacando"] != c["id"] and not primeira and self.rng.random() < 0.2:
                    entradas.append({"tipo": "atacar", "alvo": c["id"]})
                    primeira = False
                arte = corpo_.escolher_arte(self.r, self.barra, c, self._pos, self.rng) if ve else None
                if arte and self.rng.random() < 0.35:
                    entradas.append(arte)
                if junto is not None and math.dist(self._pos, junto[1]) > 3.4:
                    para = corpo_.andar(self.chao, list(self._pos), list(junto[1]), 2.8)
                elif junto is None and not j["conjurando"]["id"] and (d > fica + 0.4 or not ve):
                    para = corpo_.andar(self.chao, list(self._pos), list(c["pos"]), fica if ve else 1.0)
            self.passo(entradas, para=para)
            j = self.r["jogador"]
            if (feita := next((e["id"] for e in entradas if e["tipo"] == "habilidade"), None)) and (feita == j["conjurando"]["id"] or any(x["id"] == feita for x in j["recargas_lista"])):
                usadas[feita] = usadas.get(feita, 0) + 1
            if self.soma["golpes"] == 0 and self.relogio.t - comecou > 12:      # não adianta: a criatura se rendeu, ou não dá para chegar nela
                break
            if not baixa and j["hp"] / j["hp_max"] < 0.35 and not j["caido"]:
                self.contar("A sua vida está baixa.")
                break
            if self.parou and chefe and self.relogio.t - comecou > 0.5 or self.relogio.t - comecou > (9 if chefe else 40):
                break
        if not self.em_luta_perto():
            self.passar(1.2)                                       # o mundo confere a missão logo depois
        c = next((x for x in self.r["criaturas"] if x["id"] == alvo["id"]), None)
        fim = "" if c is None or c["estado"] == "morta" else f" Ele está com {c['vida']:.0%} da vida." if c["estado"] != "voltando" else " Ele voltou para o canto dele."
        j, nomes = self.r["jogador"], {b["id"]: b["nome"] for b in self.barra}
        return (f"Luta com {alvo['nome']}: {self.relogio.t - comecou:.0f} s, você tirou {NA_TELA(self.soma['dei'])} em {self.soma['golpes']} golpes e perdeu {NA_TELA(max(0, self.soma['levei']))}. Vida: {NA_TELA(j['hp'])}/{NA_TELA(j['hp_max'])}.{fim}"
                + (" Habilidades usadas: " + ", ".join(f"{nomes.get(k, k)} {n}x" for k, n in usadas.items()) + "." if usadas else "")
                + (" Ainda em luta com: " + ", ".join(x["nome"] for x in self.r["criaturas"] if x["contra_voce"]) + "." if j["em_combate"] and any(x["contra_voce"] for x in self.r["criaturas"]) else ""))

    def habilidade(self, nome: str) -> str:
        b = next((b for i, b in enumerate(self.barra) if simples(nome) in (str(i + 1), simples(b["nome"])) or simples(nome) in simples(b["nome"])), None)
        if b is None:
            return "Você não tem essa habilidade. As suas: " + "; ".join(f"{i + 1} {b['nome']}: {b['texto']} (volta em {b['recarga']:g} s)" for i, b in enumerate(self.barra))
        c = min((x for x in self.r["criaturas"] if x["estado"] not in ("morta", "voltando")), key=lambda x: (not x["contra_voce"], math.dist(x["pos"], self._pos)), default=None)
        antes = self.r["jogador"]["hp"]
        self.passo([{"tipo": "habilidade", "id": b["id"], "alvo": c["id"] if c and b["efeito"] == "dano" else None}])
        self.passar(max(0.6, b["conjuracao"] + 0.3))
        ganho = self.r["jogador"]["hp"] - antes
        return f"{b['nome']}." + (f" Você recupera {NA_TELA(ganho)}." if ganho > 1 else "")

    def usar_no_lugar(self, oque: str) -> str:
        self.passo([{"tipo": "usar", "id": oque}])
        self.passar(0.5)
        return ""

    def levantar(self, o) -> str:
        self.passo([{"tipo": "reanimar", "alvo": o["id"]}])
        for _ in range(12):
            self.passo(dt=0.5)
            if self.r["jogador"]["conjurando"]["id"] != "reanimar":
                break
        return ""

    def examinar(self, qual: str) -> str:
        a = self.s.examinar(self.z["zona_viva"], self.token, qual)
        return f"[janela] {a.get('nome', '')}\n{a.get('texto', '')}" + "".join(f"\n{r}: {a[k]}" for k, r in (("traducao", "Tradução"), ("sabe", "Você sabe"), ("falta", "Falta saber")) if a.get(k)) + (f"\nAnotado no diário: {a['nome']}." if a.get("novo") else "")

    def no_veio(self) -> str:
        a = self.s.extrair_veio(self.token, self.z["zona_viva"])
        self.passar(4.0)
        return f"{a['texto']} " + (f"Saiu: Ferro Bruto ×{len(a['pedacos'])}." if a["pedacos"] else "Nada saiu desta vez.") + f" O veio está {a['nivel']}."

    def na_fornalha(self) -> str:
        f = self.perto()
        if "apagada" in f["nome"]:
            a = self.s.acender_fornalha(self.token, self.z["zona_viva"])
            self.passar(1.0)
            return f"[janela] {a['nome']}\n{a['texto']}"
        return self.ver_fogo()

    def descer(self) -> str:
        self.entrar("dungeon")
        self.passar(1.0)
        return ""

    def subir(self) -> str:
        self.entrar("campo_aberto")
        self.passar(1.0)
        return ""

    # --- as janelas ---------------------------------------------------------------------------------------------
    def abrir(self, nome: str, texto: str, opcoes) -> str:
        self.janela, self.opcoes = nome, [*opcoes, ("Fechar", self.fechar)]
        return f"=== {nome} ===\n{texto}\n" + "\n".join(f"  {i + 1}. {r}" for i, (r, _) in enumerate(self.opcoes)) + "\n(escolher N)"

    def fechar(self) -> str:
        self.janela, self.opcoes = "", []
        return "A janela fechou."

    def oferta(self, quem: str):
        n = self.r.get("jornada") or {}
        o = n.get("oferta")
        return o if o and o["quem"] == quem else None

    def oferecer(self, quem: str, nome: str, depois) -> str:
        o = self.oferta(quem)

        def responder(sim):
            self.s.responder_oferta(self.token, o["parte"], sim)
            self.passar(0.5)
            n = self.r.get("jornada")
            return ("" if sim else o["recusou"] + "\n") + (f"Próxima missão: {n['titulo']}. {n['fazer']}.\n" if sim and n else "") + depois()
        return self.abrir(nome, f"{o['titulo']}\n{o['texto']}", [(o["aceitar"], lambda: responder(True)), (o["recusar"] + " (a oferta espera)", lambda: responder(False))])

    def ver_mestra(self, sem_oferta: bool = False) -> str:
        self.avisado.add("falou")
        q = self.s.quadro_da_guilda(self.token, True)
        self.passar(0.5)
        depois = lambda: self.ver_mestra(True)                     # noqa: E731
        if self.oferta("mestra") and not sem_oferta:
            return self.oferecer("mestra", "Mestra da Guilda", depois)
        ops, saque, na_venda = [], q["saque"], (self.r.get("jornada") or {}).get("qual") == "venda"
        if saque["itens"]:
            ops.append((f"{'Vender o que você caçou' if na_venda else 'Vender tudo o que há na mochila'} ({saque['itens']} {'item' if saque['itens'] == 1 else 'itens'}, {saque['valor']} moedas)", lambda: self._vendeu(self.s.vender_saque(self.token))))
            if not na_venda:
                ops.append(("Escolher o que vender (B)", self.ver_equipamento))
        prontos = sum(1 for m in q["meus"] if m["pronto"])
        ops.append((f"Ver os contratos ({f'{prontos} para entregar' if prontos else f'{len(q['contratos']) + len(q['pedidos'])} no quadro'})", self.ver_contratos))
        if self.oferta("mestra"):
            ops.append(("Sobre o ferreiro velho", lambda: self.oferecer("mestra", "Mestra da Guilda", depois)))
        if q["risca"]["ha"]:
            r = q["risca"]
            ops.append((f"Tirar a Marca do Risco ({'falta ' + r['falta'] if r['falta'] else 'gordura e fel'})" if r["marca"] else "Sobre o Risca-Chão", lambda: self._disse(self.s.na_mestra_o_risca(self.token, r["marca"]), depois)))
        if q["refazer"]:
            ops.append((f"Refazer os meus atributos ({q['refazer']} moedas)", lambda: self._disse(self.s.nos_atributos(self.token, "refazer"), depois)))
        ops += [("Fundição (ferro refinado e aço)", self.ver_fundicao), ("Leilão e encomendas", self.ver_comercio)]
        return self.abrir("Mestra da Guilda", f"{q['moedas']} moedas. \"{q['fala']}\"" + ("\nA mochila está vazia. A caça da Baixada Mansa serve." if not saque["itens"] and na_venda else ""), ops)

    def ver_comercio(self) -> str:
        return self.abrir("Leilão e encomendas", "Abas: Leilão, Encomendas, Fundição. (O leilão e as encomendas não abrem neste ensaio.)", [("Aba Fundição", self.ver_fundicao), ("Voltar", lambda: self.ver_mestra(True))])

    def ver_fundicao(self) -> str:
        f, tem = self.s.fundicao_ver(self.token), {}
        for m, _ in self.eu.inventario:
            tem[m] = tem.get(m, 0) + 1
        dito = {"ferro_bruto": "ferro bruto", "ferro_refinado": "ferro refinado", "aco": "aço"}
        linhas, ops = ["Na fornalha o ferro bruto vira ferro refinado, e o refinado vira aço. Perde-se metade a cada passo, e o carvão se paga em moedas.", "Na mochila: " + " · ".join(f"{n} {tem.get(k, 0)}" for k, n in dito.items()) + f". Você tem {self.eu.moedas} moedas."], []
        for x in f["fundicao"]:
            cabe = min(f["mais"], tem.get(x["de"], 0) // x["por"], self.eu.moedas // x["carvao"] if x["carvao"] else 99) if f["pecas"] >= x["pede"] else 0
            linhas.append(f"  {dito[x['produto']]}: {x['por']} de {dito[x['de']]} e {x['carvao']} moedas" + (f". Abre com {x['pede']} peças forjadas. Você tem {f['pecas']}." if f["pecas"] < x["pede"] else ""))
            for n in sorted({1, cabe}) if cabe else ():
                ops.append((f"Fundir {n}: {dito[x['produto']]}", lambda x=x, n=n: self._fundiu(x["produto"], n)))
        return self.abrir("Fundição", "\n".join(linhas), [*ops, ("Voltar", self.ver_comercio)])

    def _fundiu(self, produto: str, n: int) -> str:
        a = self.s.fundir(self.token, produto, n)
        self.passar(0.5)
        return f"Você fundiu {n}. O carvão custou {a['carvao']} moedas.\n" + self.ver_fundicao()

    def _vendeu(self, a) -> str:
        self.passar(0.6)
        return (a.get("texto") or f"Guilda: {a.get('mensagem') or 'você vendeu'} (agora você tem {self.eu.moedas} moedas).") + "\n" + self.ver_mestra(True)

    def _disse(self, a, depois) -> str:
        self.passar(0.5)
        return (a.get("texto") or a.get("dito") or a.get("fala") or "") + "\n" + depois()

    def ver_contratos(self) -> str:
        q, ops, linhas = self.s.quadro_da_guilda(self.token), [], ["Seus pedidos:"]
        for m in q["meus"]:
            linhas.append(f"  {m['titulo']}: " + (f"{m['feitos']} de {m['total']} abatidos" if m["tipo"] == "caca" else "obra pronta para entregar" if m["pronto"] else f"forje com nota {m['total']} ou mais") + f" · {m['recompensa']} moedas")
            if m["pronto"]:
                ops.append((f"Entregar: {m['titulo']}", lambda m=m: self._contrato(self.s.entregar_pedido, m["id"])))
            ops.append((f"Abandonar: {m['titulo']}", lambda m=m: self._contrato(self.s.abandonar_pedido, m["id"])))
        if not q["meus"]:
            linhas.append("  Nenhum ainda. Aceite um contrato abaixo.")
        meus = {m["id"] for m in q["meus"]}
        for titulo, quais in (("Contratos de caça:", q["contratos"]), ("Pedidos do mundo:", q["pedidos"])):
            linhas.append(titulo)
            for c in quais:
                nome = c.get("titulo") if quais is q["contratos"] else c["emissor"]
                linhas.append(f"  {nome} · {c['requisito']}. {(c['texto'] if c['disponivel'] else c['motivo'])[:110]} ({c['recompensa']} moedas)" + (" [aceito]" if c["id"] in meus else ""))
                if c["disponivel"] and c["id"] not in meus:
                    ops.append((f"Aceitar: {nome} · {c['requisito']}", lambda c=c: self._contrato(self.s.aceitar_pedido, c["id"])))
        return self.abrir("Contratos", "\n".join(linhas), [*ops, ("Voltar", lambda: self.ver_mestra(True))])

    def _contrato(self, faz, qual) -> str:
        a = faz(self.token, qual)
        self.passar(0.4)
        return (a.get("texto") or a.get("mensagem") or "Feito. O lugar fica marcado no mapa (M).") + f" Você tem {self.eu.moedas} moedas.\n" + self.ver_contratos()

    def ver_oria(self, acao: str = "ouvir", sobre=None, sem_oferta: bool = False) -> str:
        k = self.s.informante(self.token, self.z["zona_viva"], acao, sobre)
        self.passar(0.5)
        if self.oferta("oria") and not sem_oferta and acao == "ouvir":
            return self.oferecer("oria", "Ória, a que escuta", lambda: self.ver_oria(sem_oferta=True))
        linhas, ops = [f"\"{k['dito'] or k['fala']}\"", "O que se ouve hoje:", *(f"  {x if isinstance(x, str) else x.get('texto', x)}" for x in k["hoje"]), "Ela vende:"], []
        if self.oferta("oria"):
            ops.append(("Sobre o ferreiro velho", lambda: self.oferecer("oria", "Ória, a que escuta", lambda: self.ver_oria(sem_oferta=True))))
        if k["risca"]:
            ops.append(("Sobre o Risca-Chão", lambda: self.ver_oria("risca", None, True)))
        for x in k["vende"]:
            linhas.append(f"  {x['nome']}: " + ("Confirmado por quem esteve lá. A marca no mapa é exata" if x["certeza"] == "certo" else "Boato. A marca é larga, e pode estar do lado errado") + f" ({x['preco']} moedas)")
            if k["moedas"] >= x["preco"]:
                ops.append((f"Comprar: {x['nome']} ({x['preco']} moedas)", lambda x=x: self.ver_oria("comprar", x["id"], True)))
        linhas.append("Você pode contar:" + ("" if k["conte"] else " Nada de novo. Ande mais e volte."))
        for x in k["conte"][:5]:
            linhas.append(f"  {x['nome']}: " + ("Ela não promete nada por isto" if x["paga"] <= 0 else "Ninguém contou a ela ainda" if x["novidade"] else "Outros já falaram. A sua palavra ainda vale"))
            ops.append((f"Contar: {x['nome']}" + (f" (+{x['paga']})" if x["paga"] else ""), lambda x=x: self.ver_oria("contar", x["id"], True)))
        return self.abrir(k["nome"], "\n".join(linhas) + f"\nVocê tem {k['moedas']} moedas.", ops)

    def ver_fogo(self) -> str:
        aqui, lista = andar.ao_alcance(tuple(self._pos)), self.s._fornalhas(self.eu)
        ops = [(f"Partir para {f['nome']} ({math.dist(self._pos, f['pos']):.0f} m)", lambda f=f: self.viajar(f["id"])) for f in lista if f["acesa"] and f["id"] != aqui.id]
        frias = sum(not f["acesa"] for f in lista)
        return self.abrir(aqui.nome, ("" if ops else "O fogo não conhece outro caminho. Ainda.\n") + ("Há outras, frias, pelas estradas. Só leva a elas quem já as acendeu." if frias else "Todas as fornalhas deste Andar conhecem a sua mão."), ops)

    def viajar(self, para: str) -> str:
        a = self.s.viajar(self.token, self.z["zona_viva"], para)
        self.fechar()
        self.passo()
        self._pos = list(self.r["jogador"]["pos"])
        return f"O fogo leva você: {a['nome']}."

    def ver_loba(self) -> str:
        def decidir(como):
            self.fechar()
            return self.usar_no_lugar(como)
        return self.abrir("A loba manca", "...", [("Guardar a arma", lambda: decidir("poupar")), ("Terminar", lambda: decidir("terminar"))])

    def ver_oficina(self) -> str:
        c = self.s.oficina(self.token)
        self.passar(0.5)
        grupos = {"sua": "Para você", "simples": "Utilidades", "outra": "Para outros"}
        ops = [(f"{r['titulo']} [{grupos.get(r['grupo'], r['grupo'])}]" + ("" if r["da"] else " (falta metal)"), lambda r=r: self.ver_receita(r["id"])) for r in c["receitas"]]
        return self.abrir("A oficina da vila · Na bigorna", f"Equipada agora: {c['atual']['nome']} ({c['atual']['detalhe']}), dano {c['atual']['dano']}. Há também a aba \"Em lote\", que não abre neste ensaio.", ops)

    def ver_receita(self, qual: str) -> str:
        c = self.s.oficina(self.token)
        r = next(x for x in c["receitas"] if x["id"] == qual)
        linhas, ops = [r["titulo"] + ". " + r["texto"], *([r["de_quem"]] if r.get("fora") else []), "Metal principal:"], []
        for m in r["metais"]:
            linhas.append(f"  {m['nome']}: {m['dito']} Precisa de {m['pede']}, {'você tem' if not m['falta'] else 'só tem'} {m['tem']}. " + (f"Dano {m['dano_de']} a {m['dano_ate']} ({m['mais_de']:+d} a {m['mais_ate']:+d}). {m['veredito']} " if m.get("dano_ate") else "")
                          + (m["falta"] or f"Para sair boa: {r['cuidado']} {m['conselho']}"))
            if not m["falta"]:
                for banho, nome in (("agua", "mergulhar na água"), ("oleo", "mergulhar no óleo")) if RECEITAS[qual]["requer_tempera"] else (("", ""),):
                    ops.append((f"Forjar com {m['nome']}" + (f", e {nome}" if nome else ""), lambda m=m, banho=banho: self.forjar(qual, m["id"], banho)))
        cabos = c["complementos"]
        linhas.append("Complemento da arma (opcional): " + (", ".join(f"{x['nome']} ({x['faz']})" for x in cabos) if cabos else "você não tem nenhum na mochila"))
        for x in cabos:
            ops += [(f"{rotulo} e {x['nome']}", lambda m=m, b=b, x=x: self.forjar(qual, m, b, x["id"])) for m, dele in [(y["id"], y["nome"]) for y in r["metais"] if not y["falta"]] for b, rotulo in (("agua", f"Forjar com {dele}, na água"), ("oleo", f"Forjar com {dele}, no óleo"))]
        return self.abrir("Oficina: " + r["titulo"], "\n".join(linhas), [*ops, ("Voltar", self.ver_oficina)])

    def forjar(self, receita: str, material: str, banho: str, complemento: str = "") -> str:
        """A mão de quem joga pela primeira vez: aquece, bate onde está grosso, erra um pouco a mira e a força, mergulha no que ele escolheu, lixa."""
        rng, comecou = self.rng, self.relogio.t
        ini = self.s.iniciar_forja(self.token, receita, material, "teclado", complemento)
        f, alvo = ini["forja"], RECEITAS[receita]["perfil_alvo"]
        agora = lambda: self.relogio.t - comecou                   # noqa: E731
        mandar = lambda *e: self.s.entradas_da_forja(f, self.token, list(e))      # noqa: E731

        def aquecer(cores):
            mandar({"tipo": "peca", "t": agora(), "onde": "fogo"})
            for _ in range(400):
                self.passar(1.0)
                if mandar()["cor"] in cores:
                    break
            return mandar({"tipo": "peca", "t": agora(), "onde": "bigorna"})
        mandar({"tipo": "fole", "t": agora(), "nivel": 0.65})
        r = aquecer(("laranja", "amarelo"))
        for _ in range(260):
            folga = [e - a for e, a in zip(r["perfil"], alvo)]
            i = max(range(8), key=lambda k: folga[k])
            if folga[i] < 0.045:
                break
            if r["cor"] in ("fria", "vermelho escuro", "vermelho cereja"):
                r = aquecer(("laranja", "amarelo"))
            self.passar(0.9)
            forca = max(0.1, min(1.0, (folga[i] / 0.12 + 0.12) * rng.uniform(0.75, 1.25)))
            r = mandar({"tipo": "batida_carregada", "t0": agora() - forca * forja_ao_vivo.CARGA_PLENA, "t": agora(), "x": min(0.99, max(0.01, (i + 0.5) / 8 + rng.gauss(0, 0.03)))})
        self.passar(1.0)
        if RECEITAS[receita]["requer_tempera"]:
            aquecer(("vermelho claro", "laranja"))
            mandar({"tipo": "temperar", "t": agora(), "meio": banho})
            self.passar(12.0)
            mandar({"tipo": "revenir", "t0": agora() - rng.uniform(8.0, 11.5), "t": agora()})
        else:
            mandar({"tipo": "normalizar", "t": agora()})
        t0 = agora() + 0.3
        self.passar(8.0)
        mandar({"tipo": "lixa_tecla", "toques": [[t0 + i * 0.25 + rng.uniform(-0.03, 0.03), -1 if i % 2 else 1] for i in range(28)]})
        fim = self.s.concluir_forja(f, self.token)
        i = fim.get("item") or fim
        self.fechar()
        self.passar(1.0)
        o = self.eu.obras[-1] if self.eu.obras else {}
        return (f"[a forja foi feita com as mãos: aquecer, bater, mergulhar, lixar. {(self.relogio.t - comecou) / 60:.1f} min]\n{i.get('titulo') or o.get('titulo')}"
                + (", trincada." if i.get("trincou") else f", nota {i.get('nota', 0):.0f}.") + (f" {i['comentario']}" if i.get("comentario") else "") + ("\nEla está no seu equipamento (B, ou K)." if RECEITAS[receita]["requer_tempera"] else "\nEla fica entre as suas obras, no diário (J)."))

    def ver_alquimia(self) -> str:
        linhas, ops = ["Receitas:"], []
        for r in self.s.fila_de_producao(self.token)["receitas"]:
            if r["oficio"] != "alquimia":
                continue
            falta = [x for x in r["materiais"] if x["tem"] < x["pede"]]
            linhas.append(f"  {r['titulo']}: " + ", ".join(f"{x['nome']} {x['tem']}/{x['pede']} ({x['onde']})" for x in r["materiais"]))
            if not falta:
                ops.append((f"Preparar {r['titulo']}", lambda r=r: self.preparar(r["id"])))
        return self.abrir("Bancada do alquimista", "\n".join(linhas), ops)

    def preparar(self, qual: str) -> str:
        r = alquimia.RECEITAS[qual]
        comecou, b = self.relogio.t, self.s.iniciar_alquimia(self.token, qual)["bancada"]
        gestos = alquimia.preparar(r, alquimia.INGREDIENTES, alquimia.NOVATO, random.Random(self.rng.random()))
        for quando, bruto in sorted(((alquimia.ao_vivo.traduzir([e], r)[0]["t"], e) for e in gestos), key=lambda x: x[0]):
            self.passar(max(0.0, comecou + quando - self.relogio.t))
            self.s.entradas_da_alquimia(b, self.token, [bruto])
        fim = self.s.concluir_alquimia(b, self.token)
        i = fim.get("item") or fim
        return f"[o frasco foi feito com as mãos: {(self.relogio.t - comecou) / 60:.1f} min] {r['titulo']}" + (", queimado." if i.get("queimou") else f", nota {i.get('nota', 0):.0f}.") + "\n" + self.ver_alquimia()

    def ver_voce(self) -> str:
        p = self.s.perfil(self.token)
        a, e = p["atributos"], p["estrada"]
        linhas = [f"{p['apelido']}, {p['nome']}. Nível {e['nivel']}. Pontos livres: {a['livres']} (o próximo nível dá {a['por_nivel']})", *(f"  {x['nome']} {x['valor']}{' (principal)' if x['principal'] else ''}: {x['faz']}" for x in a["lista"])]
        ops, nomes = [], {x["id"]: x["nome"] for x in a["lista"]}
        if a["livres"]:
            linhas.append("Jeitos de distribuir: " + "; ".join(f"{x['nome']}: {x['ganha']} {x['perde']} ({x['onde']})" for x in a["jeitos"]))
            ops += [(f"Distribuir como {x['nome']}: " + ", ".join(f"+{n} {nomes[k]}" for k, n in x["pontos"].items()), lambda x=x: self._pontos(x["pontos"])) for x in a["jeitos"] if x["pontos"]]
            ops += [(f"Pôr todos em {x['nome']}", lambda x=x: self._pontos({x["id"]: a["livres"]})) for x in a["lista"]]
        return self.abrir("Você (C)", "\n".join(linhas), ops)

    def _pontos(self, pontos) -> str:
        self.s.nos_atributos(self.token, "por", pontos)
        self.passar(0.3)
        return self.ver_voce()

    def ver_equipamento(self) -> str:
        p = self.s.perfil(self.token)
        linhas, ops = ["Armas: " + (p["arma_comum"].get("nome", "Espada comum") if not p["empunhada"] else "")], []
        for a in p["armas"]:
            linhas.append(f"  {a['nome']}{' (equipada)' if a['na_mao'] else ''}: nota {a.get('nota', 0):.0f}" + (f", dano {a['dano']}" if a.get("dano") else "") + (f". {a['porque_nao']}" if a["porque_nao"] else "") + f". {a['como_esta']}" + (f" Complemento: {a['complemento']}. {a['complemento_faz']}" if a["complemento"] else "") + (f" {a['encanto']}." if a["encanto"] else "") + (f" Gravado nela: {' '.join(a['palavras'])} (ninguém gravou isto)." if a["palavras"] else "")
                          + (" De onde vem o dano: " + "; ".join(f"{x['de']} ({x['quanto']})" for x in a["conta"]) + "." if a["na_mao"] else ""))
            if not a["na_mao"] and not a["porque_nao"]:
                ops.append((f"Equipar {a['nome']}", lambda a=a: self._arma(self.s.empunhar, a["id"])))
            elif a["na_mao"] and math.dist(self._pos, BIGORNA) < 6:
                ops.append((f"Consertar {a['nome']}", lambda a=a: self._arma(self.s.consertar, a["id"])))
        conta: dict = {}
        for i in p["inventario"]:
            k = (i["material"], i["raridade"])
            conta[k] = [conta.get(k, [0])[0] + 1, i["valor"], i["texto"], i["nome"], i["serve"]]
        linhas.append(f"Bolsa ({len(p['inventario'])} de {p['cabe_na_bolsa']}):" + ("" if conta else " vazia"))
        for (m, rar), (k, v, t, n, serve) in conta.items():
            linhas.append(f"  {n}{'' if rar == 'normal' else ' ' + NA_TELA_DA_RARIDADE.get(rar, rar)} ×{k} (a Guilda paga {v} por um)" + (f". {serve}" if serve else "") + (f" {t}" if t else ""))
            if v and math.dist(self._pos, jornada.MESTRA) <= jornada.PERTO_DA_MESTRA * 1.5:
                ops += [(f"Vender {q}: {n} ({q * v} moedas)", lambda m=m, rar=rar, q=q: self._arma(lambda tk, _: self.s.vender_saque(tk, {"material": m, "raridade": rar, "quantos": q}), None)) for q in sorted({1, k})]
        mao = next((a for a in p["armas"] if a["na_mao"]), None)
        for m, rar, n, prende in sorted({(i["material"], i["raridade"], i["nome"], i["prende"]) for i in p["inventario"] if i["engasta"] or i["prende"]}):
            if mao:
                ops.append((f"{'Equipar complemento' if prende else 'Engastar'}: {n}, em {mao['nome']}", lambda m=m, rar=rar, prende=prende: self._arma((lambda t, o: self.s.prender(t, o, m)) if prende else (lambda t, o: self.s.engastar(t, o, m, rar)), mao["id"])))
        for f in p["frascos"]:
            linhas.append(f"  {f.get('titulo') or f.get('nome')}, nota {f.get('nota', 0):.0f}")
            if p["empunhada"]:
                ops.append((f"Passar {f.get('titulo') or f.get('nome')} na arma", lambda f=f: self._arma(lambda t, o: self.s.usar_frasco(t, f["id"], o), p["empunhada"])))
        return self.abrir("Equipamento (B)", "\n".join(linhas), ops)

    def _arma(self, faz, qual) -> str:
        faz(self.token, qual)
        self.passar(0.3)
        return "Feito." + "\n" + self.ver_equipamento()

    def ver_classes(self, qual: str = "") -> str:
        e = self.s.perfil(self.token)["estrada"]
        if not e["caminhos"]:
            linhas = [f"Classe: {self.eu.preset}. Nível {e['nivel']}."]
            for d in e["combate"]:
                linhas.append("  " + json.dumps(d, ensure_ascii=False)[:400])
            return self.abrir("As suas árvores (T)", "\n".join(linhas), [(f"Jeito: {x['nome']}. {x.get('texto', '')}", lambda x=x: self._trilhar("jeito", x["id"])) for x in e["jeitos"]])
        if not qual:
            recado = "Conheça as classes à vontade. No nível 6 você pode provar todas; no 8, escolhe a sua." if not e["pode_provar"] else "Em dúvida? Prove antes: não custa nada, e você pode provar todas." if e["pode_escolher"] else "Provar não custa nada, e você prova quantas quiser. No nível 8 você escolhe a sua."
            return self.abrir("As classes (T)", "\n".join(f"{k['nome']} · {k['papel']}{' (você está provando)' if e['prova'] == k['id'] else ''}: {k['dom']}" for k in e["caminhos"]) + "\n" + recado, [(f"Ver {k['nome']}", lambda k=k: self.ver_classes(k["id"])) for k in e["caminhos"]])
        k = next(x for x in e["caminhos"] if x["id"] == qual)
        texto = (f"{k['papel']}. {k['dom']}\n{k['luta']}\nSozinho: {k['so']}\nEm grupo: {k['grupo']}\nDe que distância você ataca: {'até %d metros' % k['alcance'] if k['alcance'] else 'colado no bicho'}\nO que você aprende:\n"
                 + "\n".join(f"  Nv. {a['nivel']} {a['nome']}: {a['faz']}" for a in k["aprende"]) + f"\nO que muda para você. A sua arma: {k['na_mao']}. {k['arma']} Atributo principal: {k['atributo']}. {k['atributo_faz']} O seu nível: volta ao 1, agora na classe. {k['nivel']} Continua com você: {k['fica']}\nAtenção: {k['atencao']}")
        ops = []
        if e["pode_provar"]:
            provando = e["prova"] == qual
            ops.append(("Parar de provar" if provando else "Provar", lambda: self._trilhar("provar", "aprendiz" if provando else qual)))
        if e["pode_escolher"]:
            ops.append((f"Escolher {k['nome']}", lambda: self.abrir(f"Escolher {k['nome']}?", "Não dá para trocar de classe depois. Você volta ao nível 1, agora na classe.", [(f"Escolher {k['nome']}", lambda: self._trilhar("escolher", qual)), ("Ainda não", self.ver_classes)])))
        return self.abrir(k["nome"], texto + ("" if ops else "\n(Provar no nível 6. Escolher no nível 8.)"), [*ops, ("Voltar", self.ver_classes)])

    def _trilhar(self, acao, qual) -> str:
        a = self.s.na_estrada(self.token, acao, qual)
        self.fechar()
        self.passar(0.5)
        return a["texto"]

    def ver_mapa(self) -> str:
        n, linhas = self.r.get("jornada"), []
        if self.onde != "campo_aberto":
            return "O mapa não mostra nada daqui."
        if n and n["marca"]:
            linhas.append(f"Missão: {n['fazer']}, {math.dist(n['marca']['pos'], self._pos):.0f} m {rumo(self._pos, n['marca']['pos'])}")
        linhas += [f"{x['nome']}{' [contrato]' if x.get('contrato') else ''}: {math.dist(x['pos'], self._pos):.0f} m {rumo(self._pos, x['pos'])}" for x in self.no_mapa()]
        return self.abrir("Mapa (M)", "\n".join(linhas) + "\nO resto do mapa está coberto: você ainda não andou por lá.", [])

    def ver_grupo(self) -> str:
        g, ops, linhas = self.s.grupo(self.token), [], []
        if g["grupo"]:
            linhas.append("Seu grupo: " + ", ".join(m["apelido"] for m in g["grupo"]["membros"]))
            minhas = [a for a in self.s.perfil(self.token)["armas"] if not a["na_mao"]]
            for m in g["grupo"]["membros"]:
                if dupla.e_da_dupla(m["apelido"]):
                    linhas.append(f"  {m['apelido']}: " + (f"arma: {m['arma']['nome']}, nota {m['arma']['nota']:.0f}" if m.get("arma") else "está com a espada da estrada"))
                    ops += [(f"Dar a {m['apelido']}: {a['nome']} (nota {a.get('nota', 0):.0f})", lambda m=m, a=a: self._grupo(lambda: self.s.armar(self.token, m["id"], a["id"]))) for a in minhas]
            ops.append(("Sair do grupo", lambda: self._grupo(lambda: self.s.sair_do_grupo(self.token))))
        no_grupo = {m["apelido"] for m in g["grupo"]["membros"]} if g["grupo"] else set()
        perto = [o for o in self.r["outros"] if o["apelido"] not in no_grupo and math.dist(o["pos"], self._pos) < 60]
        linhas.append("Por perto: " + (", ".join(o["apelido"] for o in perto) or "ninguém"))
        ops = [*((f"Convidar {o['apelido']}", lambda o=o: self._grupo(lambda: self.s.convidar(self.token, o["apelido"]))) for o in perto), *ops]
        return self.abrir("Grupo (G)", "\n".join(linhas), ops)

    def _grupo(self, faz) -> str:
        a = faz()
        self.passar(2.5)
        return (a.get("texto") or a.get("dito") or "Feito.") + "\n" + self.ver_grupo()

    def ver_diario(self) -> str:
        p = self.s.perfil(self.token)
        return self.abrir("Diário (J)", f"{p['vitorias']} vitórias, {p['derrotas']} quedas.\nObras: " + (", ".join(f"{o['titulo']} (nota {o['nota']:.0f})" for o in p["obras"]) or "nenhuma") + "\nExaminado: " + ("; ".join(v.get("nome", str(v)) for v in p["diario"]["vestigios"]) or "nada ainda"), [])

    # --- os comandos ----------------------------------------------------------------------------------------------
    def opiniao(self, resto: str) -> str:
        tipo, _, texto = resto.partition(" ")
        if simples(tipo) not in TIPOS or not texto.strip():
            return "Assim: contar TIPO o que você achou. Tipos: " + ", ".join(TIPOS)
        n = self.r.get("jornada") or {}
        with open(os.path.join(self.pasta, "retorno.md"), "a", encoding="utf-8") as f:
            f.write(f"- **{simples(tipo)}** · {(self.antes + self.relogio.t) / 60:.0f} min · {n.get('titulo', 'sem missão')} · {self.z['nome']} ({self._pos[0]:.0f}, {self._pos[1]:.0f}): {texto.strip()}\n")
        self.pediu = ""
        return "Anotado. Obrigado."

    def mandar(self, linha: str) -> str:
        """Um comando do visitante, e o que a tela mostra depois dele."""
        verbo, _, resto = linha.strip().partition(" ")
        verbo, resto = simples(verbo), resto.strip().strip('"')
        teclas = {"c": self.ver_voce, "voce": self.ver_voce, "b": self.ver_equipamento, "equipamento": self.ver_equipamento, "k": self.ver_equipamento, "t": self.ver_classes, "classes": self.ver_classes,
                  "m": self.ver_mapa, "mapa": self.ver_mapa, "g": self.ver_grupo, "grupo": self.ver_grupo, "j": self.ver_diario, "diario": self.ver_diario}
        self.parou, mostra = False, False                          # o que aconteceu enquanto ele lia aparece agora
        try:
            if verbo in ("contar",):
                return self.opiniao(resto)
            if verbo == "ajuda":
                return AJUDA
            self.comandos += 1
            self.passar(0.3 if self.em_luta_perto() else 1.0)
            self.parou = False
            if verbo in ("olhar", ""):
                saida, mostra = self.olhar(), True
            elif verbo in ("escolher",) and resto.split()[:1] and resto.split()[0].isdigit():
                i = int(resto.split()[0]) - 1
                saida = self.opcoes[i][1]() if 0 <= i < len(self.opcoes) else "Não há essa opção na janela aberta."
            elif verbo in teclas:
                saida = teclas[verbo]()
            elif verbo == "ir":
                self.fechar()
                saida = self.ir(resto)
            elif verbo == "acompanhar":
                self.fechar()
                saida = self.acompanhar(resto)
            elif verbo in ("usar", "e"):
                p = self.perto()
                saida = (p["faz"]() or "") if p else "Não há nada aqui ao alcance da mão."
            elif verbo in ("atacar", "lutar", "f"):
                self.fechar()
                saida = self.lutar(resto)
            elif verbo == "habilidade":
                saida = self.habilidade(resto)
            elif verbo == "esperar":
                self.passar(min(120.0, float(resto or 5)))
                saida = f"Você espera. Vida: {NA_TELA(self.r['jogador']['hp'])}/{NA_TELA(self.r['jogador']['hp_max'])}."
            elif verbo in ("sim", "nao", "y", "n") and (self.r.get("janela") or {}).get("id"):
                self.s.responder_chamado(self.token, self.r["janela"]["id"], verbo in ("sim", "y"))
                saida = "Você aceita." if verbo in ("sim", "y") else "Agora não."
            elif verbo in ("sim", "nao", "y", "n"):
                saida = "Não há nenhum convite na tela agora."
            elif verbo in ("renascer", "r"):
                self.passo([{"tipo": "renascer"}])
                self.passar(1.0)
                self._pos = list(self.r["jogador"]["pos"])
                saida = "Você está de pé outra vez." if not self.r["jogador"]["caido"] else "Ainda não."
            elif verbo == "guardar":
                self.passo([{"tipo": "arma", "guardada": not self.r["jogador"]["embainhada"]}])
                saida = "Você guarda a arma." if self.r["jogador"]["embainhada"] else "Você saca a arma."
            elif verbo == "dizer":
                self.s.dizer(self.token, "perto", resto)
                self.passar(4.0)
                saida = f"Você diz: {resto}"
            else:
                saida = "Esse comando não existe. (ajuda)"
        except ErroDoServico as e:
            saida = f"[aviso vermelho] {e}"
        except (ValueError, StopIteration) as e:
            self.anotar_falta({"erro": repr(e), "linha": linha})
            saida = "Não deu para entender o comando. (ajuda)"
        partes = [saida, *self.novidades]
        if self.passou_por:
            partes.append("No caminho você viu: " + "; ".join(self.passou_por))
        if not mostra:
            m = self.missao().split("\n  ")[0] if not self.janela else ""
            partes += [m if m != self.ultima_missao else ""]
            self.ultima_missao = m or self.ultima_missao
            if not self.janela and (d := self.dica()):
                partes.append(f"[no pé da tela] {d}")
        if self.pediu:
            partes.append(f"({self.pediu})")
            self.pediu = ""
        texto = "\n".join(p for p in partes if p)
        self.novidades, self.passou_por = [], []
        self.ler(bool(self.janela))
        if not self.em_luta_perto():                               # ler leva tempo, e o mundo não espera
            self.passar(min(6.0 if (self.r.get("janela") or {}).get("id") else 25.0, len(texto.split()) / PALAVRAS_POR_SEGUNDO))      # uma janela que fecha sozinha se lê depressa
        if self.comandos % 15 == 0:
            self.guardar()
        return texto


DO_DEPOSITO = {"porta": "Pedra arrasta em pedra. Uma porta se abriu.", "placa": "As placas se apagam. Alguma coisa quente acordou.", "coluna": "A coluna desabou sobre o Rei Golem. A couraça rachou!",
               "conta": "O Rei Golem ergue os dois braços, e as tochas começam a se apagar. Em poucos segundos só há luz no chão atrás das colunas.", "conta_caiu": "O teto desceu no salão inteiro.",
               "chamado": "O Rei Golem bate no peito, e um trabalhador larga a carga e vem.", "refez": "O Rei Golem ergue as colunas de volta, uma por uma, e retoma o trabalho.",
               "pancada": "Um círculo vermelho se abre no chão: o Rei Golem vai bater ali.", "pancada_caiu": "A pancada caiu.", "bracada": "O Rei Golem abre os braços: vai varrer quem está perto.", "empurrou": "A braçada empurra você para longe.",
               "gongo": "O gongo soa.", "masmorra_vencida": "O Rei Golem para. O Depósito fica em silêncio."}
MUDOS = {"acertou", "alvo_da_criatura", "apareceu", "chegou", "saiu", "hesitou", "habilidade", "conjurando", "cura", "curou", "automatico", "recarga", "escapou", "interrompida", "usou", "renasceu", "derrota", "conjurou", "inicio", "reanimando", "voltou", "cinzal", "abatida", "arte", "efeito", "segurou", "firmou", "desistiu", "fugiu"}
AJUDA = """O que dá para fazer:
  olhar                      a tela inteira: você, a missão, o que está à vista
  ir marca | ir NOME | ir norte 40     andar até a marca dourada da missão, até algo à vista ou no mapa, ou para um lado
  acompanhar NOME            andar ao lado de alguém ou da caravana
  usar                       a tecla E: faz o que está escrito no pé da tela
  escolher N                 clica numa opção da janela aberta
  atacar NOME                luta (o seu corpo bate, anda e usa habilidades; você volta a decidir quando acaba, ou se a coisa aperta)
  habilidade NOME            usa uma habilidade agora; sem nome, mostra as que você tem
  C você  B equipamento  T classes  M mapa  G grupo  J diário       abrem as janelas do jogo
  esperar S   dizer TEXTO   guardar   sim / nao   renascer
  contar TIPO TEXTO          diz ao autor do jogo o que você achou agora. Tipos: """ + ", ".join(TIPOS)


def servir(pasta: str, porta: int = 8790) -> None:
    jogo = Jogo(pasta)
    diario = open(os.path.join(pasta, "partida.log"), "a", encoding="utf-8")

    class Porta(BaseHTTPRequestHandler):
        def do_POST(self):
            linha = self.rfile.read(int(self.headers["Content-Length"])).decode()
            try:
                texto = jogo.mandar(linha)
            except Exception as e:                                 # um defeito deste programa: fica anotado, e a partida continua
                import traceback
                traceback.print_exc()
                texto = f"(o programa do ensaio tropeçou aqui, e não o jogo: {type(e).__name__}. Tente outra coisa.)"
            diario.write(f"\n>>> [{(jogo.antes + jogo.relogio.t) / 60:.1f} min] {linha}\n{texto}\n")
            diario.flush()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(texto.encode())

        def log_message(self, *a):
            pass
    print(f"Partida em {pasta}, porta {porta}.", flush=True)
    try:
        HTTPServer(("127.0.0.1", porta), Porta).serve_forever()
    finally:
        jogo.encerrar()


if __name__ == "__main__":
    servir(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 8790)
