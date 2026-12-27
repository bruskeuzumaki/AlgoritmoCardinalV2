"""A2.6: acrescentar um ladrilho ao Andar é só acrescentar dados, sem mexer em Python.

O jogo de verdade só tem o ladrilho (0, 0): abrir a borda hoje levaria a pessoa a um lugar sem chão desenhado no Unreal (isso é da A2.4/A2.5 no PC do autor).
Por isso a prova roda sobre uma CÓPIA do mundo, numa pasta temporária (CARDINAL_MUNDO aponta para ela), com o ladrilho (1, 0) escrito só nos arquivos de dados:
`ladrilhos.json` (a zona), `regioes.json` (um campo de caça e uma vila vazia). O servidor de verdade sobe sobre essa cópia, num processo à parte.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cardinal import acervo, ladrilhos

RAIZ = Path(__file__).resolve().parents[1]

ROTEIRO = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from cardinal import ladrilhos, mapa
from cardinal import zona_viva as zv
from testes.test_divida import Jogo

g = Jogo()
t, zid, v = g.novo()
leste = ladrilhos.retangulo((0, 0))[2]
j = g.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[v.pid]
j.pos = j.desejado = (leste + 3.0, -300.0)
g.passo(t, zid)
ses = g.s.zonas_vivas[zid]
viva = g.s.zonas_compartilhadas[ses["zona"]]["viva"]
vivos = [c for c in viva.criaturas if c.monstro is not None]
g.passo(t, zid, 0.1, {"tipo": "posicao", "x": 1200.0, "z": -300.0})          # antes do 1000 m fixo isto era "posição fora do mapa"
print(json.dumps({
    "zona": ses["zona"],
    "existem": [e.zona for e in ladrilhos.LADRILHOS],
    "campos": sorted(mapa.REGIOES),
    "limite": ladrilhos.limite_do_mapa(),
    "bichos": sorted({c.monstro.id for c in vivos}),
    "regioes": sorted({c.regiao for c in vivos}),
    "vila": [p[1] for p in mapa.LUGARES.get("campo_aberto:1,0", ())],
}))
'''


def _acrescentar_o_ladrilho(mundo: Path) -> None:
    a = mundo / "andar1"
    d = json.loads((a / "ladrilhos.json").read_text(encoding="utf-8"))
    d["ladrilhos"].append({"id": "campo_aberto:1,0", "t": [1, 0], "nome": "Ladrilho de ensaio"})
    (a / "ladrilhos.json").write_text(json.dumps(d), encoding="utf-8")
    r = json.loads((a / "regioes.json").read_text(encoding="utf-8"))
    r["regioes"]["campo_aberto:1,0"] = [{"id": "campina_de_ensaio", "nome": "Campina de Ensaio", "centro": [700.0, -300.0], "raio": 40.0, "nativo": "lobo_cinzento"}]
    r["lugares"]["campo_aberto:1,0"] = [{"icone": "mp_casa", "nome": "Vila Vazia de Ensaio", "onde": [700.0, -250.0]}]
    (a / "regioes.json").write_text(json.dumps(r), encoding="utf-8")


class TestLadrilhoSoDados(unittest.TestCase):
    def test_o_ladrilho_novo_funciona_sem_mexer_em_python(self):
        with tempfile.TemporaryDirectory() as d:
            mundo = Path(d) / "veldrava_com_ladrilho"
            shutil.copytree(RAIZ / "mundos" / "veldrava", mundo)
            _acrescentar_o_ladrilho(mundo)
            r = subprocess.run([sys.executable, "-c", ROTEIRO, str(RAIZ)], cwd=RAIZ, env={**os.environ, "CARDINAL_MUNDO": str(mundo)},
                               capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        o = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(o["existem"], ["campo_aberto", "campo_aberto:1,0"])
        self.assertEqual(o["zona"], "campo_aberto:1,0")                                    # a pessoa passou para o ladrilho novo, na mesma sessão
        self.assertIn("campo_aberto:1,0", o["campos"])
        self.assertEqual(o["bichos"], ["lobo_cinzento"])                                   # só o bicho do campo do ladrilho novo, e ele nasceu
        self.assertEqual(o["regioes"], ["campina_de_ensaio"])
        self.assertEqual(o["vila"], ["Vila Vazia de Ensaio"])
        self.assertGreater(o["limite"], 1500.0)                                            # o limite de posição cresceu com o ladrilho

    def test_o_mundo_de_verdade_continua_com_um_ladrilho_so_e_o_limite_de_sempre(self):
        self.assertEqual([e.zona for e in ladrilhos.LADRILHOS], ["campo_aberto"])
        self.assertEqual(ladrilhos.limite_do_mapa(), 1000.0)

    def test_o_limite_acompanha_os_ladrilhos_que_existem(self):
        longe = ladrilhos.Existente((5, 0), "campo_aberto:5,0", "Longe")
        with mock.patch.dict(ladrilhos._POR_T, {(5, 0): longe}):
            self.assertEqual(ladrilhos.limite_do_mapa(), ladrilhos.retangulo((5, 0))[2] + ladrilhos.FOLGA_DO_LIMITE)

    def test_campo_do_ladrilho_sem_o_bicho_dele_e_recusado_com_o_nome_do_arquivo(self):
        with tempfile.TemporaryDirectory() as d:
            mundo = Path(d) / "m"
            shutil.copytree(RAIZ / "mundos" / "veldrava", mundo)
            _acrescentar_o_ladrilho(mundo)
            r = json.loads((mundo / "andar1" / "regioes.json").read_text(encoding="utf-8"))
            del r["regioes"]["campo_aberto:1,0"][0]["nativo"]
            (mundo / "andar1" / "regioes.json").write_text(json.dumps(r), encoding="utf-8")
            p = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import cardinal.ladrilhos", str(RAIZ)], cwd=RAIZ,
                               env={**os.environ, "CARDINAL_MUNDO": str(mundo)}, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn("regioes.json", p.stderr)

    def _recusa(self, mexer, esperado):
        with tempfile.TemporaryDirectory() as d:
            mundo = Path(d) / "m"
            shutil.copytree(RAIZ / "mundos" / "veldrava", mundo)
            _acrescentar_o_ladrilho(mundo)
            r = json.loads((mundo / "andar1" / "regioes.json").read_text(encoding="utf-8"))
            mexer(r)
            (mundo / "andar1" / "regioes.json").write_text(json.dumps(r), encoding="utf-8")
            p = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import cardinal.ladrilhos", str(RAIZ)], cwd=RAIZ,
                               env={**os.environ, "CARDINAL_MUNDO": str(mundo)}, capture_output=True, text=True, timeout=60)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(esperado, p.stderr)

    def test_regiao_que_nao_cabe_no_ladrilho_e_recusada(self):
        self._recusa(lambda r: r["regioes"]["campo_aberto:1,0"][0].update(centro=[-300.0, -300.0]), "não cabe no ladrilho")
        self._recusa(lambda r: r["regioes"]["campo_aberto:1,0"][0].update(centro=[520.0, -300.0]), "não cabe no ladrilho")      # o disco passa da borda

    def test_lugar_fora_do_ladrilho_e_recusado(self):
        self._recusa(lambda r: r["lugares"]["campo_aberto:1,0"][0].update(onde=[0.0, 0.0]), "não está no ladrilho")


if __name__ == "__main__":
    unittest.main()
