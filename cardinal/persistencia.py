"""Persistência: personagens e mundo sobrevivem ao servidor reiniciar.

Um arquivo SQLite (biblioteca padrão) com duas tabelas:
  - personagens: um registro JSON por personagem (progresso, moedas, mochila, obras, pedidos aceitos).
    JSON de propósito: aguenta mudanças no código sem perder ninguém.
  - mundo: a foto mais recente do mundo simulado (pickle do ciclo), com a impressão digital do código que a gerou.
    Se o código mudou desde a foto (um `git pull`, por exemplo), a foto é descartada e o mundo é simulado de novo:
    objetos de uma versão antiga podem não ter os campos da nova. Os personagens continuam.

O pickle só é lido do arquivo do próprio servidor; nunca carregue um banco de origem desconhecida.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any, Optional

PASTA_DO_CODIGO = Path(__file__).resolve().parent


def impressao_do_codigo() -> str:
    """Hash dos arquivos .py do pacote `cardinal` (e da ferraria): muda quando o código muda."""
    h = hashlib.sha256()
    for p in sorted(PASTA_DO_CODIGO.rglob("*.py")):
        h.update(str(p.relative_to(PASTA_DO_CODIGO)).encode())
        h.update(p.read_bytes())
    return h.hexdigest()[:16]


class Banco:
    def __init__(self, caminho: str) -> None:
        pasta = os.path.dirname(os.path.abspath(caminho))
        os.makedirs(pasta, exist_ok=True)
        self.caminho = caminho
        self._trava = threading.Lock()
        self._con = sqlite3.connect(caminho, check_same_thread=False)
        with self._con:
            self._con.execute("CREATE TABLE IF NOT EXISTS personagens (token TEXT PRIMARY KEY, dados TEXT NOT NULL,"
                              " criado_em REAL NOT NULL, atualizado_em REAL NOT NULL)")
            self._con.execute("CREATE TABLE IF NOT EXISTS mundo (id INTEGER PRIMARY KEY CHECK (id = 1), foto BLOB NOT NULL,"
                              " dia INTEGER NOT NULL, codigo TEXT NOT NULL, salvo_em REAL NOT NULL)")

    # --- personagens --------------------------------------------------------------------------
    def salvar_personagens(self, registros: dict[str, dict[str, Any]]) -> None:
        if not registros:
            return
        agora = time.time()
        with self._trava, self._con:
            for token, dados in registros.items():
                self._con.execute(
                    "INSERT INTO personagens (token, dados, criado_em, atualizado_em) VALUES (?, ?, ?, ?)"
                    " ON CONFLICT(token) DO UPDATE SET dados = excluded.dados, atualizado_em = excluded.atualizado_em",
                    (token, json.dumps(dados, ensure_ascii=False), agora, agora))

    def carregar_personagem(self, token: str) -> Optional[dict[str, Any]]:
        with self._trava:
            linha = self._con.execute("SELECT dados FROM personagens WHERE token = ?", (token,)).fetchone()
        return json.loads(linha[0]) if linha else None

    def quantos_personagens(self) -> int:
        with self._trava:
            return self._con.execute("SELECT COUNT(*) FROM personagens").fetchone()[0]

    # --- mundo --------------------------------------------------------------------------------
    @staticmethod
    def empacotar(foto: dict[str, Any]) -> bytes:
        """Chame com o mundo parado (trava do serviço): o pickle percorre o mundo inteiro."""
        return pickle.dumps(foto, protocol=pickle.HIGHEST_PROTOCOL)

    def salvar_mundo(self, dados: bytes, dia: int) -> int:
        with self._trava, self._con:
            self._con.execute("INSERT INTO mundo (id, foto, dia, codigo, salvo_em) VALUES (1, ?, ?, ?, ?)"
                              " ON CONFLICT(id) DO UPDATE SET foto = excluded.foto, dia = excluded.dia,"
                              " codigo = excluded.codigo, salvo_em = excluded.salvo_em",
                              (dados, dia, impressao_do_codigo(), time.time()))
        return len(dados)

    def carregar_mundo(self) -> tuple[Optional[dict[str, Any]], str]:
        """(foto, motivo). foto None quando não há foto ou quando ela não serve mais (motivo diz por quê)."""
        with self._trava:
            linha = self._con.execute("SELECT foto, dia, codigo FROM mundo WHERE id = 1").fetchone()
        if linha is None:
            return None, "nenhuma foto do mundo ainda"
        foto, dia, codigo = linha
        if codigo != impressao_do_codigo():
            return None, f"o código mudou desde a foto do dia {dia}: o mundo será simulado de novo (os personagens continuam)"
        try:
            return pickle.loads(foto), f"mundo retomado no dia {dia}"
        except Exception as e:                      # foto corrompida ou de outra versão: começa de novo
            return None, f"a foto do mundo não abriu ({type(e).__name__}): o mundo será simulado de novo"

    def fechar(self) -> None:
        with self._trava:
            self._con.close()
