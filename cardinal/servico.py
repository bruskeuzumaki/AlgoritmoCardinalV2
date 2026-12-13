"""Serviço do mundo: o simulador atrás de uma API, pronto para um cliente com gráficos.

- `Servico` é a lógica (testável sem rede): mundo vivo, jogadores de visita, lutas ao vivo.
- `criar_servidor` põe isto atrás de HTTP (só biblioteca padrão): JSON + eventos (SSE) + o cliente web.

Princípios (os mesmos do resto do projeto):
  - o servidor decide TUDO: o cliente manda o que a mão fez (ver `protocolo.py`) e recebe um retrato
    reproduzido do zero, a cada vez;
  - nada privado sai daqui: o mundo público mostra zonas, monstros, marés, estouros e rumores, nunca
    atributos, sorte ou histórico de ninguém;
  - o Cardinal continua isolado: o serviço lê o mundo, não o altera por fora das regras (um abate de
    um visitante tira UM monstro do território, como qualquer caçador).
"""

from __future__ import annotations

import json
import math
import mimetypes
import random
import secrets
import threading
import time
from dataclasses import dataclass, field
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import urlparse

from .bestiario import BESTIARIO, ZONAS, Monstro, monstros_da_zona, rolar_drops
from .cacada_livre import PODER_MINIMO_DA_ZONA
from .ciclo import Ciclo
from .combate import Arma, poder_base, poder_do_monstro
from .combate_gestos import (HP_DO_JOGADOR, LIMITE_DE_LUTA, VIDA_DO_MONSTRO, Combatente, ErroDeLuta, agenda,
                             reproduzir)
from .constituicao import CONSTITUICAO
from .habilidades import HABILIDADES
from .progressao import xp_de_abate
from .protocolo import (ErroDeProtocolo, parametros_do_ponto_fraco, ponto_fraco, regras_publicas, traduzir,
                        MAX_ENTRADAS)

TOLERANCIA_FUTURO = 0.6      # s: o cliente não age no futuro do servidor (além do atraso da rede)
TOLERANCIA_ATRASO = 0.4      # s: nem manda, depois de ver o resultado, uma ação datada do passado
VALIDADE_DA_LUTA = 600.0
TIPOS_PUBLICOS = ("rumor", "estouro", "mare", "mutacao", "feito")

NOMES = {"campo_aberto": "Campo Aberto", "dungeon": "Dungeon do Rei Golem", "ruinas_antigas": "Ruínas Antigas",
         "abismo_da_forja": "Abismo da Forja", "coracao_da_forja": "Coração da Forja"}

PRESETS: dict[str, dict[str, Any]] = {
    "aprendiz": {"nome": "Aprendiz", "classe": "normal", "nivel": 1, "arma": Arma("normal", 50.0),
                 "habilidades": ("golpe_firme",), "calor": 0.0,
                 "texto": "Começando agora. O Campo Aberto é o seu lugar."},
    "guerreiro": {"nome": "Guerreiro", "classe": "rara", "nivel": 3, "arma": Arma("incomum", 65.0),
                  "habilidades": ("golpe_firme", "investida", "lamina_ressoante"), "calor": 0.0,
                  "texto": "Especialista em combate. Três gestos desenhados no ar."},
    "ferreiro": {"nome": "Ferreiro de batalha", "classe": "normal", "nivel": 4, "arma": Arma("rara", 80.0, True),
                 "habilidades": ("brasa_na_lamina", "martelo_de_batalha"), "calor": 80.0,
                 "texto": "Luta com a própria obra e o calor da forja."},
    "guardiao": {"nome": "Guardião do aço", "classe": "epica", "nivel": 3, "arma": Arma("rara", 75.0),
                 "habilidades": ("olhar_do_armeiro", "couraca_de_ferro"), "calor": 0.0,
                 "texto": "O combatente que entende de equipamento. Para as zonas altas."},
}


class ErroDoServico(Exception):
    def __init__(self, mensagem: str, status: int = 400) -> None:
        super().__init__(mensagem)
        self.status = status


@dataclass
class Visitante:
    token: str
    preset: str
    combatente: Combatente
    xp: float = 0.0
    inventario: list[tuple[str, str]] = field(default_factory=list)
    vitorias: int = 0
    derrotas: int = 0


@dataclass
class Luta:
    id: str
    token: str
    monstro: Monstro
    perigo: float
    patamar: float
    semente: int
    inicio: float
    zona: str
    chefe: bool
    entradas: list[dict[str, Any]] = field(default_factory=list)
    concluida: bool = False


class Servico:
    def __init__(self, semente: int = 3, dias: int = 90, relogio: Callable[[], float] = time.monotonic,
                 n_jogadores: int = 60) -> None:
        self.relogio = relogio
        self.trava = threading.RLock()
        self.mudou = threading.Condition(self.trava)
        self.ciclo = Ciclo(seed=semente, n_jogadores=n_jogadores, ferraria=True).rodar(dias)
        self.rng = random.Random(semente * 7919 + 1)
        self.visitantes: dict[str, Visitante] = {}
        self.lutas: dict[str, Luta] = {}
        self.eventos: list[dict[str, Any]] = []
        self._cronica_vista = len(self.ciclo.cronica)
        self._parar = threading.Event()
        self._fio: Optional[threading.Thread] = None

    # --- o mundo -------------------------------------------------------------------
    def avancar_dia(self) -> list[dict[str, Any]]:
        with self.trava:
            self.ciclo.passo()
            novos = []
            for e in self.ciclo.cronica[self._cronica_vista:]:
                if e["tipo"] in TIPOS_PUBLICOS:
                    novos.append({"id": len(self.eventos) + len(novos), "dia": e["dia"], "tipo": e["tipo"],
                                  "texto": e["texto"]})
            self._cronica_vista = len(self.ciclo.cronica)
            self.eventos += novos
            self.mudou.notify_all()
            return novos

    def iniciar_relogio(self, segundos_por_dia: float) -> None:
        def laco() -> None:
            while not self._parar.wait(segundos_por_dia):
                self.avancar_dia()
        self._fio = threading.Thread(target=laco, daemon=True)
        self._fio.start()

    def parar(self) -> None:
        self._parar.set()
        with self.trava:
            self.mudou.notify_all()

    def mundo_publico(self) -> dict[str, Any]:
        with self.trava:
            ab, c = self.ciclo.aberto, self.ciclo
            zonas = []
            for z in ZONAS:
                monstros = [{"id": m.id, "nome": m.nome, "chefe": m.chefe, "disponivel": ab.disponivel(m.id)}
                            for m in BESTIARIO if m.zona == z]
                zonas.append({"id": z, "nome": NOMES[z], "poder_minimo": PODER_MINIMO_DA_ZONA[z],
                              "mare": z in ab.mare, "estouro": z in ab.transbordando,
                              "mutacao": ab.mutacao.get(z, 0), "monstros": monstros})
            return {"dia": c.dia, "zonas": zonas, "marcos": c.imoveis.marcos_no_mapa(),
                    "eventos": self.eventos[-12:]}

    def eventos_apos(self, ultimo: int, espera: float) -> list[dict[str, Any]]:
        with self.mudou:
            if not any(e["id"] > ultimo for e in self.eventos) and not self._parar.is_set():
                self.mudou.wait(espera)
            return [e for e in self.eventos if e["id"] > ultimo]

    # --- visitantes --------------------------------------------------------------------
    def novo_visitante(self, preset: str) -> dict[str, Any]:
        if preset not in PRESETS:
            raise ErroDoServico("preset desconhecido")
        p = PRESETS[preset]
        token = secrets.token_hex(8)
        cb = Combatente(token, poder_base(p["classe"], p["arma"], p["nivel"]),
                        tuple(HABILIDADES[h] for h in p["habilidades"]), p["arma"], p["calor"])
        with self.trava:
            self.visitantes[token] = Visitante(token, preset, cb)
        return {"token": token, **self.perfil(token)}

    def _visitante(self, token: Any) -> Visitante:
        v = self.visitantes.get(token) if isinstance(token, str) else None
        if v is None:
            raise ErroDoServico("jogador desconhecido", HTTPStatus.UNAUTHORIZED)
        return v

    def perfil(self, token: str) -> dict[str, Any]:
        v = self._visitante(token)
        p = PRESETS[v.preset]
        return {"preset": v.preset, "nome": p["nome"], "texto": p["texto"], "poder": round(v.combatente.poder, 2),
                "calor": v.combatente.calor, "xp": round(v.xp, 1), "vitorias": v.vitorias, "derrotas": v.derrotas,
                "inventario": [{"material": m, "raridade": r} for m, r in v.inventario],
                "habilidades": [{"id": h.id, "nome": h.nome, "gesto": h.gesto, "custo_calor": h.custo_calor}
                                for h in v.combatente.habilidades if h.gesto]}

    # --- a luta ao vivo -----------------------------------------------------------------
    def iniciar_luta(self, token: str, zona: str, chefe: bool = False) -> dict[str, Any]:
        with self.trava:
            v = self._visitante(token)
            if zona not in ZONAS:
                raise ErroDoServico("zona desconhecida")
            ab = self.ciclo.aberto
            alvos = [m for m in monstros_da_zona(zona, chefe) if ab.disponivel(m.id) >= 1]
            if not alvos:
                raise ErroDoServico("não há ninguém para enfrentar por aqui agora")
            m = self.rng.choice(alvos)
            pat = m.patamar
            nivel_mut = ab.mutacao.get(zona, 0)
            if nivel_mut:
                c = CONSTITUICAO
                pat *= 1.0 + nivel_mut * (c.mutacao_fator_chefe if m.chefe else c.mutacao_fator_comuns)
            semente = self.rng.randrange(1, 2 ** 31)
            luta = Luta(secrets.token_hex(6), token, m, m.perigo, pat, semente, self.relogio(), zona, m.chefe)
            self.lutas[luta.id] = luta
            self._varrer()
            return {"luta": luta.id, "semente": semente,
                    "monstro": {"id": m.id, "nome": m.nome, "chefe": m.chefe, "mutacao": nivel_mut if m.chefe else 0},
                    "ponto_fraco": parametros_do_ponto_fraco(semente),
                    "regras": regras_publicas(), "limite": LIMITE_DE_LUTA,
                    "jogador": self.perfil(token)}

    def _varrer(self) -> None:
        agora = self.relogio()
        for k in [k for k, l in self.lutas.items() if agora - l.inicio > VALIDADE_DA_LUTA]:
            del self.lutas[k]

    def _luta(self, luta_id: Any, token: Any) -> Luta:
        l = self.lutas.get(luta_id) if isinstance(luta_id, str) else None
        if l is None or l.token != token:
            raise ErroDoServico("luta desconhecida", HTTPStatus.NOT_FOUND)
        return l

    def _retrato(self, l: Luta, ate: float) -> tuple[Any, list[dict[str, Any]]]:
        cb = self.visitantes[l.token].combatente
        log = traduzir(l.entradas, [cb], l.semente)
        res = reproduzir([cb], l.perigo, l.semente, log, patamar=l.patamar, ate=ate)
        return res, log

    def entradas(self, luta_id: str, token: str, novas: list[dict[str, Any]]) -> dict[str, Any]:
        with self.trava:
            l = self._luta(luta_id, token)
            if l.concluida:
                raise ErroDoServico("luta já concluída", HTTPStatus.CONFLICT)
            agora = min(LIMITE_DE_LUTA, self.relogio() - l.inicio)
            if not isinstance(novas, list):
                raise ErroDoServico("entradas malformadas")
            if len(l.entradas) + len(novas) > MAX_ENTRADAS:
                raise ErroDoServico("entradas demais")
            cb = self.visitantes[token].combatente
            anteriores = len(l.entradas)
            try:
                traduzidas = traduzir(novas, [cb], l.semente)          # recusa o que é impossível
                for a in traduzidas:
                    if a["t"] > agora + TOLERANCIA_FUTURO:
                        raise ErroDeProtocolo("ação do futuro")
                    if a["t"] < agora - TOLERANCIA_ATRASO:
                        raise ErroDeProtocolo("ação antiga demais")
                antes, _ = self._retrato(l, agora)
                l.entradas += novas
                res, log = self._retrato(l, agora)
            except (ErroDeProtocolo, ErroDeLuta) as e:
                del l.entradas[anteriores:]                            # nada do lote recusado fica
                raise ErroDoServico(str(e), HTTPStatus.UNPROCESSABLE_ENTITY)
            return self._snapshot(l, res, agora, traduzidas, sum(res.dano) - sum(antes.dano))

    def _snapshot(self, l: Luta, res: Any, agora: float, traduzidas: list[dict[str, Any]], dano_do_lote: float) -> dict[str, Any]:
        vida_total = VIDA_DO_MONSTRO * poder_do_monstro(l.perigo, l.patamar)
        ataques = [{"t_impacto": a.t_impacto, "aviso": a.aviso, "lado": a.lado}
                   for a in agenda(l.perigo, l.semente, 1) if agora - 0.6 <= a.t_impacto <= agora + 2.0]
        recarga = {k.split(":", 1)[1]: round(max(0.0, v - agora), 2) for k, v in res.recarga.items() if v > agora}
        tr = [{k: v for k, v in a.items() if k != "tracado"} for a in traduzidas]
        return {"t": round(agora, 3), "encerrada": bool(res.encerrada or res.venceu),
                "venceu": res.venceu, "monstro": {"vida": round(res.vida_do_monstro / vida_total, 4)},
                "jogador": {"hp": round(res.hp[0], 1), "hp_max": HP_DO_JOGADOR, "folego": round(res.folego[0], 1),
                            "calor": round(res.calor_restante[0], 1), "recarga": recarga,
                            "caido": 0 in res.derrubados},
                "ataques": ataques, "fraco_x": round(ponto_fraco(agora, l.semente), 4),
                "dano": round(sum(res.dano), 1), "dano_do_lote": round(dano_do_lote, 1),
                "falhas_de_gesto": res.falhas_de_gesto, "traduzidas": tr}

    def concluir(self, luta_id: str, token: str) -> dict[str, Any]:
        with self.trava:
            l = self._luta(luta_id, token)
            if l.concluida:
                raise ErroDoServico("luta já concluída", HTTPStatus.CONFLICT)
            agora = min(LIMITE_DE_LUTA, self.relogio() - l.inicio)
            res, log = self._retrato(l, agora)
            if not (res.encerrada or res.venceu):
                raise ErroDoServico("a luta ainda não terminou", HTTPStatus.CONFLICT)
            l.concluida = True
            v = self.visitantes[token]
            v.combatente.calor = max(0.0, res.calor_restante[0])
            out: dict[str, Any] = {"venceu": res.venceu, "tempo": round(res.tempo, 2), "dano": round(sum(res.dano), 1),
                                   "habilidades_usadas": [{"id": h, "precisao": round(p, 2)} for _, h, p in res.habilidades_usadas],
                                   "falhas_de_gesto": res.falhas_de_gesto, "acoes": len(log)}
            if res.venceu:
                rng = random.Random(l.semente ^ 0x5EED)
                drops = rolar_drops(l.monstro, 10.0, rng)
                xp = xp_de_abate(l.perigo, l.patamar, v.combatente.poder, l.chefe)
                v.xp += xp
                v.vitorias += 1
                v.inventario += drops
                try:
                    self.ciclo.aberto.abater(l.monstro.id)      # o mundo sente: um monstro a menos
                except ValueError:
                    pass
                out.update({"drops": [{"material": m, "raridade": r} for m, r in drops], "xp": round(xp, 1)})
            else:
                v.derrotas += 1
                out.update({"drops": [], "xp": 0.0})
            out["jogador"] = self.perfil(token)
            del self.lutas[l.id]
            return out


# --- HTTP ------------------------------------------------------------------------------
RAIZ_DO_CLIENTE = Path(__file__).resolve().parent.parent / "cliente"


def _manipulador(servico: Servico) -> type[BaseHTTPRequestHandler]:
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a: Any) -> None:     # silencioso; erros vão na resposta
            pass

        def _json(self, dados: Any, status: int = 200) -> None:
            corpo = json.dumps(dados, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _arquivo(self, caminho: str) -> None:
            rel = "index.html" if caminho in ("", "/") else caminho.lstrip("/").removeprefix("cliente/")
            alvo = (RAIZ_DO_CLIENTE / rel).resolve()
            if RAIZ_DO_CLIENTE.resolve() not in alvo.parents or not alvo.is_file():
                return self._json({"erro": "não encontrado"}, 404)
            corpo = alvo.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", (mimetypes.guess_type(alvo.name)[0] or "application/octet-stream") + "; charset=utf-8"
                             if alvo.suffix in (".html", ".js", ".css") else (mimetypes.guess_type(alvo.name)[0] or "application/octet-stream"))
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _eventos(self) -> None:
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "close")
            self.end_headers()
            ultimo = servico.eventos[-1]["id"] if servico.eventos else -1
            try:
                self.wfile.write(b": aberto\n\n")
                self.wfile.flush()
                while not servico._parar.is_set():
                    novos = servico.eventos_apos(ultimo, 10.0)
                    if novos:
                        ultimo = novos[-1]["id"]
                        for e in novos:
                            self.wfile.write(f"data: {json.dumps(e, ensure_ascii=False)}\n\n".encode())
                    else:
                        self.wfile.write(f"event: dia\ndata: {servico.ciclo.dia}\n\n".encode())
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            self.close_connection = True

        def do_GET(self) -> None:
            r = urlparse(self.path).path
            try:
                if r == "/api/mundo":
                    return self._json(servico.mundo_publico())
                if r == "/api/regras":
                    return self._json({"regras": regras_publicas(),
                                       "presets": {k: {"nome": p["nome"], "texto": p["texto"]} for k, p in PRESETS.items()}})
                if r == "/api/eventos":
                    return self._eventos()
                if r.startswith("/api/"):
                    return self._json({"erro": "não encontrado"}, 404)
                return self._arquivo(r)
            except ErroDoServico as e:
                return self._json({"erro": str(e)}, e.status)

        def do_POST(self) -> None:
            r = urlparse(self.path).path
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 2_000_000:
                    raise ErroDoServico("corpo grande demais", HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
                try:
                    d = json.loads(self.rfile.read(n) or b"{}")
                except ValueError:
                    raise ErroDoServico("JSON inválido")
                if not isinstance(d, dict):
                    raise ErroDoServico("JSON inválido")
                if r == "/api/jogador":
                    return self._json(servico.novo_visitante(d.get("preset", "aprendiz")))
                if r == "/api/luta/iniciar":
                    return self._json(servico.iniciar_luta(d.get("token"), d.get("zona"), bool(d.get("chefe"))))
                if r == "/api/luta/entradas":
                    return self._json(servico.entradas(d.get("luta"), d.get("token"), d.get("entradas", [])))
                if r == "/api/luta/concluir":
                    return self._json(servico.concluir(d.get("luta"), d.get("token")))
                return self._json({"erro": "não encontrado"}, 404)
            except ErroDoServico as e:
                return self._json({"erro": str(e)}, int(e.status))

    return H


class _Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def criar_servidor(servico: Servico, host: str = "127.0.0.1", porta: int = 8765) -> ThreadingHTTPServer:
    return _Servidor((host, porta), _manipulador(servico))
