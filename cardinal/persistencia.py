"""Persistência: personagens e mundo sobrevivem ao servidor reiniciar.

Um arquivo SQLite (biblioteca padrão):
  - personagens: um registro JSON por personagem (progresso, moedas, mochila, obras, pedidos aceitos).
  - mundo_atual: a foto mais recente do mundo, no formato de `foto.py`, que sobrevive às mudanças do código.
  - copias: fotos guardadas por segurança (antes de cada atualização do código e a cada 6 horas).
  - arquivo: o histórico que saiu da foto (arquivo.py), em maços encadeados. Só se acrescenta; nunca se apaga.
  - livro: os acontecimentos públicos do mundo. Só se acrescenta; nunca se apaga.
  - observacoes: as contagens do observatório, por dia e sem nome.
  - conselho: as propostas do Cardinal sobre os campos de caça e o que o autor decidiu.
  - denuncias: só a conversa que alguém denunciou, para o autor julgar (moderacao.py). Julgada, dura mais 90 dias.
  - calados: quem o autor calou, e até quando.
  - meta: se o banco é OFICIAL, e se o mundo já nasceu.

Banco de teste: se a foto não abrir, ela vai para `copias` e o mundo é simulado de novo.
Banco oficial: se a foto não abrir, o servidor NÃO sobe e nada é tocado. O histórico vale mais que estar no ar.

A tabela `mundo` (pickle) é de antes de 16/12/2026: lida uma última vez, convertida e deixada onde está. O pickle só é
lido do arquivo do próprio servidor; nunca carregue um banco de origem desconhecida.
"""

from __future__ import annotations

import hashlib
import json
import os
import pickle
import sqlite3
import sys
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

from . import foto
from .arquivo import Maco

PASTA_DO_CODIGO = Path(__file__).resolve().parent
HORAS_ENTRE_COPIAS = 6.0
GRANDE = 1_000_000              # bytes: daqui para cima a foto é escrita num processo à parte
COPIAS_POR_MOTIVO = {"atualização": 10, "rotina": 12, "não abriu": 5, "restauração": 5, "arquivo": 2}


class ErroDoMundo(Exception):
    """O mundo oficial não pôde ser aberto. Nada foi alterado."""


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
            for tabela in ("mundo_atual (id INTEGER PRIMARY KEY CHECK (id = 1), foto BLOB NOT NULL, dia INTEGER NOT NULL,"
                           " codigo TEXT NOT NULL, salvo_em REAL NOT NULL)",
                           "copias (id INTEGER PRIMARY KEY AUTOINCREMENT, foto BLOB NOT NULL, dia INTEGER NOT NULL,"
                           " codigo TEXT NOT NULL, salvo_em REAL NOT NULL, copiado_em REAL NOT NULL, motivo TEXT NOT NULL)",
                           "livro (mundo_id TEXT NOT NULL, n INTEGER NOT NULL, dia INTEGER NOT NULL, tipo TEXT NOT NULL,"
                           " texto TEXT NOT NULL, escrito_em REAL NOT NULL, PRIMARY KEY (mundo_id, n))",
                           "arquivo (id TEXT PRIMARY KEY, anterior TEXT NOT NULL, mundo_id TEXT NOT NULL, registro TEXT NOT NULL,"
                           " comeca INTEGER NOT NULL, quantos INTEGER NOT NULL, dia INTEGER NOT NULL, itens BLOB NOT NULL)",
                           "observacoes (dia TEXT NOT NULL, origem TEXT NOT NULL, tema TEXT NOT NULL, oque TEXT NOT NULL,"
                           " vezes INTEGER NOT NULL, soma REAL NOT NULL, pessoas INTEGER NOT NULL, PRIMARY KEY (dia, origem, tema, oque))",
                           "conselho (id INTEGER PRIMARY KEY CHECK (id = 1), revisao INTEGER NOT NULL, dados TEXT NOT NULL)",
                           "denuncias (id INTEGER PRIMARY KEY AUTOINCREMENT, quando REAL NOT NULL, de TEXT NOT NULL, contra TEXT NOT NULL, apelido TEXT NOT NULL,"
                           " motivo TEXT NOT NULL, conversa TEXT NOT NULL, decisao TEXT NOT NULL DEFAULT '', decidida_em REAL)",
                           "calados (pid TEXT PRIMARY KEY, ate REAL NOT NULL)",
                           "meta (chave TEXT PRIMARY KEY, valor TEXT NOT NULL)"):
                self._con.execute(f"CREATE TABLE IF NOT EXISTS {tabela}")

    # --- personagens --------------------------------------------------------------------------
    def salvar_personagens(self, registros: dict[str, Any]) -> None:
        if registros:
            with self._trava, self._con:
                self._por_personagens(registros)

    def _por_personagens(self, registros: dict[str, Any]) -> None:
        """Dentro de uma transação de quem chama. Cada registro é o dicionário, ou ele já em JSON."""
        agora = time.time()
        for token, dados in registros.items():
            self._con.execute(
                "INSERT INTO personagens (token, dados, criado_em, atualizado_em) VALUES (?, ?, ?, ?)"
                " ON CONFLICT(token) DO UPDATE SET dados = excluded.dados, atualizado_em = excluded.atualizado_em",
                (token, dados if isinstance(dados, str) else json.dumps(dados, ensure_ascii=False), agora, agora))

    def carregar_personagem(self, token: str) -> Optional[dict[str, Any]]:
        with self._trava:
            linha = self._con.execute("SELECT dados FROM personagens WHERE token = ?", (token,)).fetchone()
        return json.loads(linha[0]) if linha else None

    def dono_do_apelido(self, apelido: str) -> Optional[str]:
        """A chave de quem já usa este apelido, mesmo que não tenha aparecido desde que o servidor subiu."""
        alvo = apelido.casefold()
        with self._trava:
            linhas = self._con.execute("SELECT token, dados FROM personagens").fetchall()
        return next((t for t, d in linhas if str(json.loads(d).get("apelido", "")).casefold() == alvo), None)

    def companheiros(self) -> dict[str, dict[str, Any]]:
        """Os companheiros simulados guardados aqui: chave -> registro."""
        with self._trava:
            linhas = self._con.execute("SELECT token, dados FROM personagens WHERE dados LIKE '%\"companheiro\": true%'").fetchall()
        return {t: r for t, r in ((t, json.loads(d)) for t, d in linhas) if r.get("companheiro") is True}

    def quantos_jogaram(self, desde: float) -> int:
        """Personagens que mudaram desde então, sem os companheiros de teste."""
        with self._trava:
            return self._con.execute("SELECT COUNT(*) FROM personagens WHERE atualizado_em >= ? AND dados NOT LIKE '%\"observa\": \"teste\"%'", (desde,)).fetchone()[0]

    def quantos_personagens(self) -> int:
        with self._trava:
            return self._con.execute("SELECT COUNT(*) FROM personagens").fetchone()[0]

    # --- o observatório: contagens por dia, sem nome ------------------------------------------------
    def anotar_observacoes(self, linhas: list[tuple[Any, ...]]) -> None:
        if not linhas:
            return
        with self._trava, self._con:
            self._con.executemany("INSERT INTO observacoes (dia, origem, tema, oque, vezes, soma, pessoas) VALUES (?, ?, ?, ?, ?, ?, ?)"
                                  " ON CONFLICT(dia, origem, tema, oque) DO UPDATE SET vezes = vezes + excluded.vezes,"
                                  " soma = soma + excluded.soma, pessoas = MAX(pessoas, excluded.pessoas)", linhas)

    def observacoes(self, dias: int = 30) -> list[tuple[Any, ...]]:
        desde = time.strftime("%Y-%m-%d", time.localtime(time.time() - 86400 * dias))
        with self._trava:
            return self._con.execute("SELECT dia, origem, tema, oque, vezes, soma, pessoas FROM observacoes WHERE dia >= ? ORDER BY dia", (desde,)).fetchall()

    # --- o conselho: o servidor e o `conselho.py` mexem nele, cada um na sua vez ------------------------
    def conselho(self) -> tuple[int, Optional[dict[str, Any]]]:
        """(revisão, dados). A revisão muda a cada gravação: é só por ela que o servidor sabe que o autor decidiu."""
        with self._trava:
            linha = self._con.execute("SELECT revisao, dados FROM conselho WHERE id = 1").fetchone()
        return (linha[0], json.loads(linha[1])) if linha else (0, None)

    def mudar_conselho(self, mudar: Callable[[Optional[dict[str, Any]]], Optional[dict[str, Any]]]) -> int:
        """Lê, muda e grava de uma vez só, com o arquivo reservado. `mudar` devolve None para não gravar nada."""
        with self._trava, self._con:
            self._con.execute("BEGIN IMMEDIATE")
            linha = self._con.execute("SELECT revisao, dados FROM conselho WHERE id = 1").fetchone()
            novo = mudar(json.loads(linha[1]) if linha else None)
            if novo is None:
                return linha[0] if linha else 0
            revisao = (linha[0] if linha else 0) + 1
            self._con.execute("INSERT OR REPLACE INTO conselho (id, revisao, dados) VALUES (1, ?, ?)", (revisao, json.dumps(novo, ensure_ascii=False)))
            return revisao

    # --- a conversa denunciada -----------------------------------------------------------------------
    def anotar_denuncia(self, de: str, contra: str, apelido: str, motivo: str, conversa: list[dict[str, Any]]) -> None:
        agora = time.time()
        with self._trava, self._con:
            self._con.execute("DELETE FROM denuncias WHERE decidida_em IS NOT NULL AND decidida_em < ?", (agora - 90 * 86400,))
            self._con.execute("INSERT INTO denuncias (quando, de, contra, apelido, motivo, conversa) VALUES (?, ?, ?, ?, ?, ?)",
                              (agora, de, contra, apelido, motivo, json.dumps(conversa, ensure_ascii=False)))

    def denuncias(self, abertas: bool = True) -> list[dict[str, Any]]:
        with self._trava:
            linhas = self._con.execute("SELECT id, quando, de, contra, apelido, motivo, conversa, decisao FROM denuncias" + (" WHERE decidida_em IS NULL" if abertas else "") + " ORDER BY id").fetchall()
        return [dict(zip(("id", "quando", "de", "contra", "apelido", "motivo", "conversa", "decisao"), (*x[:6], json.loads(x[6]), x[7]))) for x in linhas]

    def julgar(self, denuncia: int, decisao: str, calar_dias: float = 0.0) -> bool:
        with self._trava, self._con:
            linha = self._con.execute("SELECT contra FROM denuncias WHERE id = ?", (denuncia,)).fetchone()
            if linha is None:
                return False
            self._con.execute("UPDATE denuncias SET decisao = ?, decidida_em = ? WHERE id = ?", (decisao, time.time(), denuncia))
            if calar_dias > 0:
                self._con.execute("INSERT OR REPLACE INTO calados (pid, ate) VALUES (?, ?)", (linha[0], time.time() + calar_dias * 86400))
            return True

    def calado_ate(self, pid: str) -> float:
        with self._trava:
            linha = self._con.execute("SELECT ate FROM calados WHERE pid = ?", (pid,)).fetchone()
        return linha[0] if linha else 0.0

    # --- o livro: o que aconteceu, para sempre ---------------------------------------------------
    def anotar_no_livro(self, mundo_id: str, eventos: list[dict[str, Any]]) -> None:
        with self._trava, self._con:
            self._con.executemany("INSERT OR IGNORE INTO livro (mundo_id, n, dia, tipo, texto, escrito_em) VALUES (?, ?, ?, ?, ?, ?)",
                                  [(mundo_id, e["id"], e["dia"], e["tipo"], e["texto"], time.time()) for e in eventos])

    def livro(self, mundo_id: str, ultimos: int = 50) -> list[dict[str, Any]]:
        with self._trava:
            linhas = self._con.execute("SELECT n, dia, tipo, texto FROM livro WHERE mundo_id = ? ORDER BY n DESC LIMIT ?",
                                       (mundo_id, ultimos)).fetchall()
        return [{"id": n, "dia": d, "tipo": t, "texto": x} for n, d, t, x in reversed(linhas)]

    def paginas_do_livro(self, mundo_id: str) -> int:
        """O número do próximo acontecimento a anotar."""
        with self._trava:
            return self._con.execute("SELECT COALESCE(MAX(n), -1) + 1 FROM livro WHERE mundo_id = ?", (mundo_id,)).fetchone()[0]

    # --- mundo --------------------------------------------------------------------------------
    @staticmethod
    def fotografar(conteudo: dict[str, Any]) -> bytes:
        """Cópia instantânea em memória. Chame com o mundo parado; `revelar` faz o resto sem segurar ninguém."""
        return pickle.dumps(conteudo, protocol=pickle.HIGHEST_PROTOCOL)

    @staticmethod
    def revelar(negativo: bytes) -> bytes:
        """Num mundo de muitos anos isto leva segundos. Num processo à parte, quem está jogando não sente."""
        if len(negativo) >= GRANDE:
            try:
                r = subprocess.run([sys.executable, "-m", "cardinal.persistencia"], input=negativo, capture_output=True, timeout=120,
                                   cwd=Path(__file__).resolve().parents[1], creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if r.returncode == 0 and r.stdout:
                    return r.stdout
            except (OSError, subprocess.SubprocessError):
                pass                                   # sem processo à parte, faz aqui mesmo: salvar vem antes do conforto
        return foto.escrever(pickle.loads(negativo))

    def _copiar(self, motivo: str) -> None:
        """Guarda a foto atual em `copias` (dentro de uma transação de quem chama)."""
        self._con.execute("INSERT INTO copias (foto, dia, codigo, salvo_em, copiado_em, motivo)"
                          " SELECT foto, dia, codigo, salvo_em, ?, ? FROM mundo_atual WHERE id = 1", (time.time(), motivo))
        self._con.execute("DELETE FROM copias WHERE motivo = ? AND id NOT IN"
                          " (SELECT id FROM copias WHERE motivo = ? ORDER BY id DESC LIMIT ?)", (motivo, motivo, COPIAS_POR_MOTIVO[motivo]))

    def salvar_mundo(self, dados: bytes, dia: int, mundo_id: str = "", macos: Sequence[Maco] = (), motivo: str = "",
                     personagens: Optional[dict[str, Any]] = None) -> int:
        """Grava a foto e, na MESMA transação, os maços que saíram dela e os personagens: ou entra tudo, ou nada.
        `motivo` guarda antes uma cópia do que está no banco."""
        codigo, agora = impressao_do_codigo(), time.time()
        linhas = [(m.id, m.anterior, mundo_id, m.registro, m.comeca, m.quantos, dia, self._embrulhar(m)) for m in macos]
        with self._trava, self._con:
            antes = self._con.execute("SELECT codigo FROM mundo_atual WHERE id = 1").fetchone()
            ultima = self._con.execute("SELECT MAX(copiado_em) FROM copias").fetchone()[0] or float(self._meta("nasceu") or agora)
            if antes and motivo:
                self._copiar(motivo)
            elif antes and antes[0] != codigo:
                self._copiar("atualização")
            elif antes and agora - ultima > HORAS_ENTRE_COPIAS * 3600:
                self._copiar("rotina")
            self._por_personagens(personagens or {})
            for linha in linhas:
                self._con.execute("INSERT INTO arquivo (id, anterior, mundo_id, registro, comeca, quantos, dia, itens) VALUES (?, ?, ?, ?, ?, ?, ?, ?)", linha)
                self._encaixa(*linha[:2], *linha[3:5])
            self._con.execute("INSERT INTO mundo_atual (id, foto, dia, codigo, salvo_em) VALUES (1, ?, ?, ?, ?)"
                              " ON CONFLICT(id) DO UPDATE SET foto = excluded.foto, dia = excluded.dia,"
                              " codigo = excluded.codigo, salvo_em = excluded.salvo_em", (dados, dia, codigo, agora))
            self._con.execute("INSERT OR IGNORE INTO meta (chave, valor) VALUES ('nasceu', ?)", (str(agora),))
        return len(dados)

    # --- o arquivo: o histórico que saiu da foto ------------------------------------------------------
    @staticmethod
    def _embrulhar(m: Maco) -> bytes:
        """O maço como vai para o banco, relido antes: depois de gravado, ele sai da memória e só existe lá."""
        dados = foto.escrever({"itens": pickle.loads(m.itens)})
        volta = foto.ler_itens(dados)
        if len(volta) != m.quantos or foto.escrever({"itens": volta}) != dados:
            raise ErroDoMundo(f"o maço {m.id} de {m.registro} não volta igual ao que foi escrito")
        return dados

    def _encaixa(self, id: str, anterior: str, registro: str, comeca: int) -> None:
        """O maço continua mesmo o anterior? Falhar aqui desfaz a transação inteira."""
        if not anterior and comeca and self._meta("oficial") != "sim":
            return                                             # banco de teste que perdeu um maço: recomeça dali (ver `carregar_mundo`)
        antes = self._con.execute("SELECT comeca + quantos FROM arquivo WHERE id = ? AND registro = ?", (anterior, registro)).fetchone() if anterior else (0,)
        if antes is None or antes[0] != comeca:
            raise ErroDoMundo(f"o maço {id} de {registro} não continua o anterior")

    def _corrente(self, registro: str, ponta: tuple[int, str]) -> list[str]:
        """Os maços, do primeiro ao último, de quem tem esta ponta (quantos itens, último maço)."""
        with self._trava:
            elos = {i: (a, c, q) for i, a, c, q in self._con.execute("SELECT id, anterior, comeca, quantos FROM arquivo WHERE registro = ?", (registro,))}
        falta, id = ponta
        corrente: list[str] = []
        while id:
            if id not in elos or elos[id][1] + elos[id][2] != falta or elos[id][2] <= 0:
                raise ErroDoMundo(f"o arquivo de {registro} está incompleto: falta o que vem antes do item {falta}")
            corrente.append(id)
            id, falta, _ = elos[id]
        if falta:
            raise ErroDoMundo(f"o arquivo de {registro} está incompleto: faltam os {falta} primeiros itens")
        return corrente[::-1]

    def ler_arquivo(self, registro: str, ponta: tuple[int, str]) -> Iterator[Any]:
        """Todos os itens arquivados deste registro, em ordem. `ponta` é `ciclo.arquivados[registro]`."""
        for id in self._corrente(registro, ponta):
            with self._trava:
                dados = self._con.execute("SELECT itens FROM arquivo WHERE id = ?", (id,)).fetchone()[0]
            yield from foto.ler_itens(dados)

    def carregar_mundo(self, molde: Callable[[], Any]) -> tuple[Optional[dict[str, Any]], str]:
        """(foto, motivo). foto None: não há mundo salvo, ou (só em banco de teste) ele não abriu.
        `molde()` cria um ciclo novo com o código de hoje, de onde vêm os campos que a foto ainda não tinha."""
        with self._trava:
            linha = self._con.execute("SELECT foto, dia, codigo FROM mundo_atual WHERE id = 1").fetchone()
        if linha is None:
            if self.oficial and self._meta("nasceu"):
                raise ErroDoMundo("o banco oficial já teve um mundo, e a foto dele não está mais aqui")
            return self._carregar_pickle(molde)
        dados, dia, codigo = linha
        try:
            conteudo, completados = foto.ler(dados, molde())
            foto.conferir(conteudo["ciclo"])
        except foto.ErroDaFoto as e:
            if self.oficial:
                raise ErroDoMundo(str(e)) from e
            with self._trava, self._con:
                self._copiar("não abriu")
            return None, f"{e}. O mundo de teste será simulado de novo (a foto foi guardada; os personagens continuam)"
        aviso = ""
        arquivados = conteudo["ciclo"].arquivados
        for registro, ponta in list(arquivados.items()):
            try:
                self._corrente(registro, ponta)
            except ErroDoMundo as e:
                if self.oficial:
                    raise
                arquivados[registro] = (ponta[0], "")          # a contagem continua, e os próximos maços começam uma corrente nova
                aviso += f". AVISO: {e}. O jogo não depende disso e segue"
        mudou = " com o código novo" if codigo != impressao_do_codigo() else ""
        return conteudo, f"mundo retomado no dia {dia}{mudou}" + (f" (completado: {', '.join(completados)})" if completados else "") + aviso

    def _carregar_pickle(self, molde: Callable[[], Any]) -> tuple[Optional[dict[str, Any]], str]:
        """Bancos de antes do formato próprio."""
        with self._trava:
            existe = self._con.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'mundo'").fetchone()
            linha = self._con.execute("SELECT foto, dia FROM mundo WHERE id = 1").fetchone() if existe else None
        if linha is None:
            return None, "nenhuma foto do mundo ainda"
        try:
            conteudo, _ = foto.ler(foto.escrever(pickle.loads(linha[0])), molde())
            foto.conferir(conteudo["ciclo"])
        except Exception as e:                      # formato antigo, sem promessa de durar
            if self.oficial:
                raise ErroDoMundo(f"a foto antiga não abriu ({type(e).__name__}: {e})") from e
            return None, f"a foto antiga não abriu ({type(e).__name__}): o mundo será simulado de novo"
        return conteudo, f"mundo retomado no dia {linha[1]} (convertido para o formato novo)"

    # --- cópias e meta ------------------------------------------------------------------------------
    def copias(self) -> list[dict[str, Any]]:
        with self._trava:
            linhas = self._con.execute("SELECT id, dia, salvo_em, motivo, LENGTH(foto) FROM copias ORDER BY id DESC").fetchall()
        return [{"id": i, "dia": d, "salvo_em": s, "motivo": m, "tamanho": t} for i, d, s, m, t in linhas]

    def restaurar(self, copia: int) -> int:
        """Põe uma cópia no lugar do mundo atual, que também vira cópia. Devolve o dia. Use com o servidor parado."""
        with self._trava, self._con:
            linha = self._con.execute("SELECT foto, dia, codigo, salvo_em FROM copias WHERE id = ?", (copia,)).fetchone()
            if linha is None:
                raise ErroDoMundo(f"não existe a cópia {copia}")
            self._copiar("restauração")
            self._con.execute("INSERT OR REPLACE INTO mundo_atual (id, foto, dia, codigo, salvo_em) VALUES (1, ?, ?, ?, ?)", linha)
            # o que aconteceu depois da cópia deixa de ser a história deste mundo, mas continua escrito
            self._con.execute("UPDATE livro SET mundo_id = mundo_id || ? WHERE dia > ? AND mundo_id NOT LIKE '% %'",
                              (f" (desfeito em {time.strftime('%Y-%m-%d %H:%M:%S')})", linha[1]))
        return linha[1]

    def _meta(self, chave: str) -> Optional[str]:
        linha = self._con.execute("SELECT valor FROM meta WHERE chave = ?", (chave,)).fetchone()
        return linha[0] if linha else None

    @property
    def oficial(self) -> bool:
        with self._trava:
            return self._meta("oficial") == "sim"

    def tornar_oficial(self) -> None:
        """Sem volta de propósito: um mundo oficial não vira teste por engano."""
        with self._trava, self._con:
            self._con.execute("INSERT OR REPLACE INTO meta (chave, valor) VALUES ('oficial', 'sim')")

    def fechar(self) -> None:
        with self._trava:
            self._con.close()


if __name__ == "__main__":                             # só o próprio servidor chama isto, com a cópia que ele acabou de fazer
    sys.stdout.buffer.write(foto.escrever(pickle.loads(sys.stdin.buffer.read())))
