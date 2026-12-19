"""Revisão automática: confere no código as regras que este projeto já escreveu, e guarda o resultado para comparar depois.

Uso:  python3 estudos/revisar.py              mostra o que achou
      python3 estudos/revisar.py --anotar     também acrescenta uma linha em docs/revisoes/historico.jsonl
      python3 estudos/revisar.py --so REGRA   roda uma conferência só

Cada achado diz a regra, o lugar, a gravidade (grave, media, leve) e o que fazer. Isto não substitui ler o código: aponta para onde olhar.
As skills `revisao*` dizem como conduzir uma revisão inteira e onde anotar o que só uma pessoa, ou o Claude, percebe.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
CPP = RAIZ / "cliente-unreal" / "Source" / "Cardinal"
HISTORICO = RAIZ / "docs" / "revisoes" / "historico.jsonl"
GRAVIDADES = ("grave", "media", "leve")
PROIBIDAS = ("juramentado", "trinco", "porta da chama", "velkar", "faísca", "velandro")      # segredos que o jogo não diz em voz alta


def achado(regra: str, onde: str, gravidade: str, texto: str) -> dict[str, str]:
    return {"regra": regra, "onde": onde, "gravidade": gravidade, "texto": texto}


def _py() -> list[Path]:
    return sorted((RAIZ / "cardinal").rglob("*.py"))


def _rel(p: Path) -> str:
    return str(p.relative_to(RAIZ)).replace("\\", "/")


# ---------------------------------------------------------------- servidor
def sorteio_de_fora() -> list[dict]:
    """Regra geral 4: todo sorteio recebe o gerador de fora."""
    out = []
    for p in _py():
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name) \
                    and n.func.value.id == "random" and n.func.attr != "Random":
                out.append(achado("sorteio_de_fora", f"{_rel(p)}:{n.lineno}", "media", f"random.{n.func.attr} usa o gerador global: o mesmo começo não leva ao mesmo fim"))
    return out


def trava_no_servico() -> list[dict]:
    """Plataforma 3: todo acesso ao estado passa pela trava. Vale para os métodos que uma rota chama."""
    fonte = (RAIZ / "cardinal" / "servico.py").read_text(encoding="utf-8")
    rotas = set(re.findall(r"servico\.(\w+)\(", fonte))
    out = []
    for c in (n for n in ast.parse(fonte).body if isinstance(n, ast.ClassDef) and n.name == "Servico"):
        for f in (n for n in c.body if isinstance(n, ast.FunctionDef) and n.name in rotas):
            if any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in f.decorator_list):
                continue
            texto = ast.get_source_segment(fonte, f) or ""
            if "self.trava" not in texto and "self.mudou" not in texto:
                out.append(achado("trava_no_servico", f"cardinal/servico.py:{f.lineno}", "grave", f"{f.name} é chamado por uma rota e não passa pela trava"))
    return out


def erro_engolido() -> list[dict]:
    out = []
    for p in _py():
        for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(n, ast.ExceptHandler) and (n.type is None or (isinstance(n.type, ast.Name) and n.type.id in ("Exception", "BaseException"))) \
                    and all(isinstance(x, ast.Pass) for x in n.body):
                out.append(achado("erro_engolido", f"{_rel(p)}:{n.lineno}", "media", "captura qualquer erro e não faz nada: o problema some sem deixar rastro"))
    return out


def campo_guardado_e_lido() -> list[dict]:
    """Plataforma 4: o que se escreve no registro do personagem é lido de volta, e com valor padrão."""
    fonte = (RAIZ / "cardinal" / "servico.py").read_text(encoding="utf-8")
    a, b = fonte.index("def _registro("), fonte.index("def _do_registro(")
    fim = fonte.index("\n    def ", b + 10)
    escritos = set(re.findall(r'"(\w+)":', fonte[a:b]))
    lidos_com = set(re.findall(r'r\.get\("(\w+)"', fonte[b:fim]))
    lidos_sem = set(re.findall(r'r\["(\w+)"\]', fonte[b:fim]))
    out = [achado("campo_guardado_e_lido", "cardinal/servico.py:_registro", "grave", f"'{c}' é guardado e nunca lido: some quando o servidor reinicia")
           for c in sorted(escritos - lidos_com - lidos_sem - {"versao"})]
    out += [achado("campo_guardado_e_lido", "cardinal/servico.py:_do_registro", "grave", f"'{c}' é lido sem valor padrão: personagem antigo não abre")
            for c in sorted(lidos_sem - {"preset"})]
    return out


def rota_documentada() -> list[dict]:
    """Plataforma 6: rota nova entra em PROTOCOLO."""
    doc = (RAIZ / "docs" / "PROTOCOLO.md").read_text(encoding="utf-8")
    rotas = sorted(set(re.findall(r'r == "(/api/[\w/]+)"', (RAIZ / "cardinal" / "servico.py").read_text(encoding="utf-8"))))
    return [achado("rota_documentada", "docs/PROTOCOLO.md", "leve", f"a rota {r} não aparece no protocolo") for r in rotas if r not in doc and r.rsplit("/", 1)[-1] not in doc]


def arquivo_grande() -> list[dict]:
    out = []
    for p in [*_py(), *sorted(CPP.glob("*.cpp"))]:
        n = p.read_text(encoding="utf-8").count("\n")
        limite = 900 if p.suffix == ".py" else 1000
        if n > limite:
            out.append(achado("arquivo_grande", _rel(p), "leve", f"{n} linhas: difícil de revisar e de mexer sem quebrar outra coisa"))
    return out


# ---------------------------------------------------------------- pedidos malformados, por HTTP de verdade
def pedido_torto() -> list[dict]:
    """Plataforma 2: entrada malformada é recusada com motivo. Manda lixo para todas as rotas e vê quem cai."""
    import http.client
    import threading
    from cardinal.servico import Servico, criar_servidor
    s = Servico(semente=3, dias=3, n_jogadores=6)
    srv = criar_servidor(s, "127.0.0.1", 0)
    srv.handle_error = lambda *a: None                        # o que cai aparece no relatório, não na tela
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    fonte = (RAIZ / "cardinal" / "servico.py").read_text(encoding="utf-8")
    rotas = sorted(set(re.findall(r'r == "(/api/[\w/]+)"', fonte)) - {"/api/mundo", "/api/regras", "/api/eventos"})
    campos = sorted(set(re.findall(r'd\.get\("(\w+)"', fonte)) - {"token"})
    token = s.novo_visitante("guerreiro")["token"]
    zona = s.entrar_na_zona(token, "campo_aberto")["zona_viva"]
    lixos = [None, True, -1, 10 ** 30, 1.5, "", "x" * 5000, "nao_existe", [], [[]], {}, {"a": 1}, [None], [{"tipo": "posicao", "t": "x"}], [{"tipo": []}]]
    caiu: dict[tuple[str, str], str] = {}

    def mandar(rota: str, corpo: bytes, cabecalhos: dict | None = None) -> str:
        c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=4)
        try:
            c.request("POST", rota, corpo, cabecalhos or {})
            r = c.getresponse()
            r.read()
            return f"erro {r.status}" if r.status >= 500 else ""
        except (http.client.HTTPException, OSError) as e:
            return f"a conexão caiu ({type(e).__name__})"
        finally:
            c.close()

    try:
        for rota in rotas:
            for lixo in lixos:
                for campo in ("token", *campos):
                    if campo != "token" and f'"{campo}"' not in fonte[fonte.index(f'r == "{rota}"'):][:420]:
                        continue
                    d = {"token": token, "zona_viva": zona, campo: lixo}
                    ruim = mandar(rota, json.dumps(d).encode())
                    if ruim:
                        caiu.setdefault((rota, campo), f"{ruim} com {campo} = {json.dumps(lixo)[:40]}")
                        if token not in s.visitantes:
                            token = s.novo_visitante("guerreiro")["token"]
        for nome, corpo, cab in (("corpo que não é objeto", b"[1,2]", None), ("corpo que não é JSON", b"{", None), ("bytes soltos", b"\xff\xfe\x00", None), ("JSON muito fundo", b"[" * 100000, None),
                                 ("tamanho que não é número", b"{}", {"Content-Length": "abc"})):
            ruim = mandar("/api/perfil", corpo, cab)
            if ruim:
                caiu[("/api/perfil", nome)] = f"{ruim} com {nome}"
        vivo = mandar("/api/perfil", json.dumps({"token": token}).encode())
    finally:
        srv.shutdown()
        srv.server_close()
        s.parar()
    out = [achado("pedido_torto", r, "media", t) for (r, _), t in sorted(caiu.items())]
    if vivo:
        out.append(achado("pedido_torto", "servidor", "grave", f"depois dos pedidos tortos, um pedido bom também falha: {vivo}"))
    return out


# ---------------------------------------------------------------- cliente
def constantes_na_mesma_linha() -> list[dict]:
    out = []
    for p in sorted(CPP.glob("*.h")):
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.match(r"\s*static constexpr [^;(]*,[^;(]*=", l):
                out.append(achado("constantes_na_mesma_linha", f"{_rel(p)}:{i}", "grave", "o compilador da Microsoft recusa várias constantes exportadas na mesma linha (C2487)"))
    return out


def cabecalho_que_falta() -> list[dict]:
    """Cliente: Zona.h só declara as classes que guarda. Quem usa `Eu->` precisa do cabeçalho, ou não compila no Windows."""
    guarda = {nome: classe for classe, nome in re.findall(r"TObjectPtr<A(\w+)> (\w+);", (CPP / "Zona.h").read_text(encoding="utf-8"))}
    onde = {c: h.name for h in CPP.glob("*.h") for c in re.findall(r"^class CARDINAL_API A(\w+)", h.read_text(encoding="utf-8"), re.M)}
    out = []
    for p in sorted(CPP.glob("Zona*.cpp")):
        texto = p.read_text(encoding="utf-8")
        out += [achado("cabecalho_que_falta", _rel(p), "grave", f"usa {nome}-> sem incluir {onde[classe]}: não compila")
                for nome, classe in guarda.items() if classe in onde and re.search(rf"\b{nome}->", texto) and f'"{onde[classe]}"' not in texto]
    return out


def _corpo_da_classe(h: str) -> tuple[str, set[str], set[str]] | None:
    """(nome, campos, métodos) da classe do cabeçalho, sem o que é das estruturas de dentro."""
    m = re.search(r"^class CARDINAL_API (\w+)[^\n;]*\n\{\n(.*?)^\};", h, re.S | re.M)
    if not m:
        return None
    corpo = re.sub(r"//[^\n]*|/\*.*?\*/", "", m[2], flags=re.S)
    corpo = re.sub(r"\bstruct \w+\s*\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\};", "", corpo)
    campos, metodos = set(), set()
    for l in re.findall(r"^\t(?:UPROPERTY\([^\n]*?\) )?([A-Za-z][^\n]*);", corpo, re.M):
        if re.match(r"(?:virtual |static |explicit )?[\w:<>,*& ]*?\b\w+\(", l) and not re.match(r"[\w:<>, ]+ \w+ = ", l):
            metodos |= set(re.findall(r"(\w+)\(", l)[:1])
            continue
        sem = re.sub(r"<[^<>]*(?:<[^<>]*(?:<[^<>]*>)?[^<>]*>)?[^<>]*>|\([^()]*\)|\{[^{}]*\}", "", l)
        tipo = re.match(r"(?:mutable |class |const )*[\w:]+[*&]? ", sem)
        if tipo:
            campos |= {n for x in sem[tipo.end():].split(",") for n in re.findall(r"^\s*\*?(\w+)", x)}
    metodos |= set(re.findall(r"\b(\w+)\([^()\n]*\)(?: const)?(?: override)?\s*\{", corpo))
    return m[1], campos, metodos


def nome_que_esconde() -> list[dict]:
    """Nome local igual a um campo da classe é erro no Unreal (C4458); nome solto igual a um método dela nem é achado."""
    out = []
    classes = {c[0]: c[1:] for h in sorted(CPP.glob("*.h")) if (c := _corpo_da_classe(h.read_text(encoding="utf-8")))}
    tipo = r"(?:const |static |constexpr )*(?:auto|bool|float|double|u?int\d+|[FTUAE][A-Z]\w*(?:<[^;=\n]*?>)?)[*&]* "
    for p in sorted(CPP.glob("*.cpp")):
        t = re.sub(r"//[^\n]*", "", p.read_text(encoding="utf-8"))
        soltos = {n for bloco in re.findall(r"^namespace\n\{\n(.*?)^\}", t, re.S | re.M) for n in re.findall(r"^\t" + tipo + r"(\w+)(?:\[\])?(?:\(| =|\{)", bloco, re.M)}
        for m in re.finditer(r"^[\w<>*&:, ]*?\b(\w+)::~?\w+\(([^\n]*)\)[^\n;{]*\n\{\n(.*?)^\}", t, re.S | re.M):
            if m[1] not in classes:
                continue
            campos, metodos = classes[m[1]]
            locais = set(re.findall(r"\b(\w+)(?=,|$)", re.sub(r"<[^<>]*>| = [^,]*", "", m[2]))) | set(re.findall(r"(?:^|[(;\t ])" + tipo + r"(\w+)(?= = |;|\(|\{| : )", m[3], re.M))
            linha = t[:m.start()].count("\n") + 1
            out += [achado("nome_que_esconde", f"{_rel(p)}:{linha}", "grave", f"{n} já é campo de {m[1]}: não compila") for n in sorted(locais & campos)]
            out += [achado("nome_que_esconde", f"{_rel(p)}:{linha}", "grave", f"{n} já é método de {m[1]}: o nome solto não é achado") for n in sorted(soltos & metodos) if re.search(rf"\b{n}\b", m[3])]
    return out


def objeto_sem_dono() -> list[dict]:
    """Ponteiro para objeto do Unreal guardado sem UPROPERTY pode ser apagado pelo coletor de lixo com o jogo rodando."""
    out = []
    for p in sorted(CPP.glob("*.h")):
        linhas = p.read_text(encoding="utf-8").splitlines()
        for i, l in enumerate(linhas):
            m = re.match(r"\t(TObjectPtr<\w+>|TArray<TObjectPtr<\w+>>|TMap<[^;]*TObjectPtr<\w+>>|[UA][A-Z]\w+\*) (\w+)( = nullptr)?;", l)
            if m and "UPROPERTY" not in l and "UPROPERTY" not in (linhas[i - 1] if i else ""):
                out.append(achado("objeto_sem_dono", f"{_rel(p)}:{i + 1}", "grave", f"{m[2]} guarda um objeto do Unreal sem UPROPERTY"))
    return out


def carga_a_cada_quadro() -> list[dict]:
    """LoadObject dentro de algo que roda a cada quadro trava o jogo quando o arquivo falta."""
    out = []
    for p in sorted(CPP.glob("*.cpp")):
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"^\w[^\n;]*::(Tick\w*|DrawHUD)\([^)]*\)[^;{]*\n\{(.*?)^\}", t, re.S | re.M):
            if "LoadObject" in m[2] or "NewObject" in m[2]:
                out.append(achado("carga_a_cada_quadro", f"{_rel(p)}:{t[:m.start()].count(chr(10)) + 1}", "media", f"{m[1]} carrega ou cria objetos a cada quadro"))
    return out


def espera_no_nada() -> list[dict]:
    """Resposta de rede tardia não pode mexer num ator que já morreu."""
    out = []
    for p in sorted(CPP.glob("*.cpp")):
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if re.search(r"(BindLambda|CreateLambda)\(", l):
                out.append(achado("espera_no_nada", f"{_rel(p)}:{i}", "grave", "use BindWeakLambda ou CreateWeakLambda: quem pediu pode não existir mais"))
    return out


def tecla_documentada() -> list[dict]:
    doc = (RAIZ / "cliente-unreal" / "README.md").read_text(encoding="utf-8")
    teclas = set(re.findall(r"WasInputKeyJustPressed\(EKeys::([A-Z])\)", (CPP / "Zona.cpp").read_text(encoding="utf-8")))
    return [achado("tecla_documentada", "cliente-unreal/README.md", "leve", f"a tecla {t} funciona e não está na tabela") for t in sorted(teclas) if not re.search(rf"\| [^|\n]*\b{t}\b[^|\n]*\|", doc)]


# ---------------------------------------------------------------- história e segredos
def segredo_em_voz_alta() -> list[dict]:
    out = []
    for p in sorted(CPP.glob("*.cpp")):
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            for t in re.findall(r'TEXT\("([^"]+)"\)', l):
                for x in PROIBIDAS:
                    if re.search(rf"\b{x}s?\b", t.lower()) and " " in t:
                        out.append(achado("segredo_em_voz_alta", f"{_rel(p)}:{i}", "grave", f"o texto da tela diz '{x}'"))
    t = (RAIZ / "README.md").read_text(encoding="utf-8").lower()                     # a página que apresenta o jogo
    out += [achado("segredo_em_voz_alta", "README.md", "media", f"a página de apresentação diz '{x}'") for x in PROIBIDAS if re.search(rf"\b{x}s?\b", t)]
    return out


def chave_no_repositorio() -> list[dict]:
    """Segredo de verdade (chave, senha, banco) não vai para o Git."""
    import subprocess
    nomes = subprocess.run(["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8").stdout.splitlines()
    out = [achado("chave_no_repositorio", n, "grave", "banco, chave ou personagem salvo dentro do repositório")
           for n in nomes if re.search(r"\.(db|sqlite3?|pem|key|env)$|(^|/)(companheiros\.json|personagem_\w+\.txt)$", n)]
    padrao = re.compile(r"(api[_-]?key|secret|password|senha)\s*[:=]\s*['\"][^'\"]{8,}['\"]", re.I)
    for n in nomes:
        if n.endswith((".py", ".cpp", ".h", ".ini", ".json", ".cs")) and (RAIZ / n).stat().st_size < 400_000 and padrao.search((RAIZ / n).read_text(encoding="utf-8", errors="ignore")):
            out.append(achado("chave_no_repositorio", n, "grave", "parece haver uma chave ou senha escrita aqui"))
    return out


CONFERENCIAS = {f.__name__: f for f in (sorteio_de_fora, trava_no_servico, erro_engolido, campo_guardado_e_lido, rota_documentada, arquivo_grande, pedido_torto,
                                        constantes_na_mesma_linha, cabecalho_que_falta, nome_que_esconde, objeto_sem_dono, carga_a_cada_quadro, espera_no_nada, tecla_documentada, segredo_em_voz_alta, chave_no_repositorio)}


def revisar(so: str | None = None) -> list[dict]:
    return [a for n, f in CONFERENCIAS.items() if so in (None, n) for a in f()]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Confere no código as regras do projeto.")
    ap.add_argument("--anotar", action="store_true", help="acrescenta o resultado ao histórico")
    ap.add_argument("--so", choices=list(CONFERENCIAS), help="uma conferência só")
    a = ap.parse_args()
    achados = sorted(revisar(a.so), key=lambda x: GRAVIDADES.index(x["gravidade"]))
    for x in achados:
        print(f"[{x['gravidade']:5s}] {x['regra']:26s} {x['onde']}\n        {x['texto']}")
    conta = Counter(x["gravidade"] for x in achados)
    print(f"\n{len(achados)} achados: " + ", ".join(f"{conta[g]} {g}" for g in GRAVIDADES))
    if a.anotar and not a.so:
        HISTORICO.parent.mkdir(parents=True, exist_ok=True)
        with HISTORICO.open("a", encoding="utf-8") as f:
            f.write(json.dumps({"quando": time.strftime("%Y-%m-%d %H:%M"), "por_gravidade": {g: conta[g] for g in GRAVIDADES}, "por_regra": dict(sorted(Counter(x["regra"] for x in achados).items()))}, ensure_ascii=False) + "\n")
        print(f"anotado em {_rel(HISTORICO)}")
    sys.exit(1 if conta["grave"] else 0)
