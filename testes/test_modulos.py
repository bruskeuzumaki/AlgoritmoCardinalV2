"""As fronteiras entre módulos (docs/modulos/mapa.json) valem no código, não só no papel."""
import ast
import json
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MAPA = json.loads((RAIZ / "docs" / "modulos" / "mapa.json").read_text(encoding="utf-8"))
DONO = {a: m for m, d in MAPA.items() for a in d["arquivos"]}


def peca(p: Path) -> str:
    """cardinal/ferraria/sessao.py -> ferraria; cardinal/mundo.py -> mundo."""
    return p.relative_to(RAIZ / "cardinal").parts[0].removesuffix(".py")


def importados(p: Path) -> set[str]:
    pacote = ["cardinal", *p.relative_to(RAIZ / "cardinal").parent.parts]
    nomes: set[str] = set()
    for n in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
        if isinstance(n, ast.ImportFrom):
            base = pacote[: len(pacote) - n.level + 1] if n.level else []
            base = base + (n.module.split(".") if n.module else [])
            nomes |= {".".join(base)} if len(base) > 1 else {".".join(base + [a.name]) for a in n.names}
        elif isinstance(n, ast.Import):
            nomes |= {a.name for a in n.names}
    return {x.split(".")[1] for x in nomes if x.startswith("cardinal.")}


class TestModulos(unittest.TestCase):
    def test_todo_arquivo_tem_um_dono(self):
        existentes = {peca(p) for p in (RAIZ / "cardinal").rglob("*.py")}
        todos = [a for d in MAPA.values() for a in d["arquivos"]]
        self.assertEqual(sorted(todos), sorted(set(todos)), "arquivo em dois módulos")
        self.assertEqual(existentes, set(todos), "arquivo novo sem módulo, ou módulo com arquivo que não existe")

    def test_ninguem_importa_fora_da_fronteira(self):
        fora = []
        for p in (RAIZ / "cardinal").rglob("*.py"):
            meu = DONO[peca(p)]
            for outro in importados(p):
                dono = DONO.get(outro)
                if dono and dono != meu and dono not in MAPA[meu]["usa"]:
                    fora.append(f"{p.name} ({meu}) importa {outro} ({dono})")
        self.assertEqual(fora, [], "mude o código, ou discuta a fronteira e ajuste docs/modulos/mapa.json")

    def test_cada_modulo_tem_regras_e_skill(self):
        for m, d in MAPA.items():
            self.assertTrue((RAIZ / "docs" / "modulos" / d["doc"]).exists(), m)
        for s in (RAIZ / ".claude" / "skills").glob("*/SKILL.md"):
            texto = s.read_text(encoding="utf-8")
            if (s.parent / ".skill-meta.json").exists():            # skill instalada de fora: basta dizer o nome da pasta e para que serve
                cabeca = re.match(r"(?s)\A---\n(.+?)\n---\n", texto)
                self.assertIsNotNone(cabeca, s.parent.name)
                self.assertRegex(cabeca[1], rf"(?m)^name: {re.escape(s.parent.name)}$")
                self.assertRegex(cabeca[1], r"(?m)^description: .+")
                continue
            self.assertRegex(texto, rf"(?s)\A---\nname: {re.escape(s.parent.name)}\ndescription: .+?\n---\n")
            for alvo in re.findall(r"docs/[\w/]+\.(?:md|json)", texto):
                self.assertTrue((RAIZ / alvo).exists(), f"{s.parent.name} aponta para {alvo}")
        faltam = {m for m in MAPA if m not in ("base", "cardinal")} - {p.name for p in (RAIZ / ".claude" / "skills").iterdir()}
        self.assertEqual(faltam, set())


if __name__ == "__main__":
    unittest.main()
