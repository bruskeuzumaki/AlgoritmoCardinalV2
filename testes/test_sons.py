"""Todo som que o jogo pede tem arquivo e volume; e o zunido da espada é mais forte quando o código pensa que é."""
import re
import struct
import unittest
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "cliente-unreal"
CODIGO = {p.name: p.read_text(encoding="utf-8") for p in (RAIZ / "Source" / "Cardinal").glob("*.cpp")}
ARQUIVOS = {p.stem for p in (RAIZ / "Origem" / "Sons").glob("*.wav")}


class Sons(unittest.TestCase):
    def test_todo_som_pedido_existe(self):
        e = CODIGO["Efeitos.cpp"]
        receitas = set(re.findall(r'\{TEXT\("(\w+)"\), [\d.]+f\}', e[e.index("Receitas[] ="):e.index("float VolumeDe")]))
        self.assertEqual(set(), receitas - ARQUIVOS)
        pedidos = set()
        for texto in CODIGO.values():
            for linha in texto.splitlines():
                for m in re.finditer(r"(?:Som|SomDaTela)\((.*)", linha):
                    primeiro = re.split(r", (?!TEXT)", m.group(1))[0]
                    primeiro = re.sub(r'\b(?:Int|Num|Txt|Sim)\(\w+, TEXT\("\w+"\)\)', "", primeiro)
                    primeiro = re.sub(r'==\s*TEXT\("\w+"\)', "", primeiro)          # comparação não é pedido
                    pedidos |= set(re.findall(r'TEXT\("(\w+)"\)', primeiro))
        self.assertGreater(len(pedidos), 15)
        self.assertEqual(set(), pedidos - receitas)
        for familia, n in (("pisada", 4), ("placa", 3), ("passo", 3)):
            self.assertLessEqual({f"{familia}_{i + 1}" for i in range(n)}, receitas)

    def test_o_zunido_e_mais_forte_na_hora_certa(self):
        pesado, leve = map(float, re.search(r"Pico = bPesado \? ([\d.]+)f : ([\d.]+)f", CODIGO["Zona.cpp"]).groups())
        for nome, quando in (("zunido", leve), ("zunido_grave", pesado)):
            with wave.open(str(RAIZ / "Origem" / "Sons" / f"{nome}.wav")) as w:
                taxa, n = w.getframerate(), w.getnframes()
                x = struct.unpack(f"<{n}h", w.readframes(n))
            passo = taxa // 100                                                     # energia a cada centésimo
            força = [sum(v * v for v in x[i:i + 3 * passo]) for i in range(0, n - 3 * passo, passo)]
            self.assertAlmostEqual(quando, (força.index(max(força)) + 1.5) / 100, delta=.03, msg=nome)


if __name__ == "__main__":
    unittest.main()
