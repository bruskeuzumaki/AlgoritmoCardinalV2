"""A3.1: fornalhas, veios e estradas são de um ladrilho, e o vale continua exatamente o que era.

O jogo de verdade só tem o ladrilho (0, 0). A prova dos outros roda sobre uma CÓPIA do mundo, numa pasta temporária (CARDINAL_MUNDO), com o ladrilho (-1, 0)
escrito só em dados: a ficha em `ladrilhos.json`, um campo em `regioes.json` e `andar1/campo_aberto_-1_0.json` com uma fornalha, um veio e uma estrada.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from cardinal import acervo, andar, jornada, ladrilhos, mapa, minerio

RAIZ = Path(__file__).resolve().parents[1]
ZONA = "campo_aberto:-1,0"
ARQUIVO = "campo_aberto_-1_0.json"
FORNALHA = {"id": "fogueira_do_brejo", "nome": "Fogueira do Brejo", "pos": [-900.0, -300.0], "texto": "Uma fogueira que a água não apaga."}
VEIO = {"id": "veio_do_brejo", "nome": "Veio do Brejo", "pos": [-1000.0, -320.0], "texto": "Pedra molhada, escura.", "reserva": 30.0, "volta": 4.0, "rico": 0.05}
ESTRADA = [[-512.0, -318.0], [-700.0, -310.0], [-900.0, -300.0]]
DADOS = {"fornalhas": [FORNALHA], "veios": [VEIO], "caminhos": {"do_rio": ESTRADA}}

ROTEIRO = r'''
import json, sys
sys.path.insert(0, sys.argv[1])
from cardinal import andar, informante as inf, ladrilhos, mapa, minerio
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo

g = Jogo()
t, zid, v = g.novo()
ids = lambda xs: [x["id"] for x in xs]
nomes = lambda m: [p["nome"] for p in m["lugares"]]
fogos_do_vale = [list(p) for p in g.s.zonas_compartilhadas["campo_aberto"]["viva"].fogos]
g.por(v, andar.chegada(andar._de("vila")))
g.s.acender_fornalha(t, zid)
antigo = {x: dict(e) for x, e in g.s.ciclo.mundo.veios.items() if x != "veio_do_brejo"}
antigo["encruzilhada"] = {"reserva": 1.0, "dia": 0}
ferro_ok = minerio.conferir(antigo)["encruzilhada"]["reserva"] == 1.0 and minerio.conferir(antigo)["veio_do_brejo"]["reserva"] == 30.0 and "veio_do_brejo" not in antigo
v.fornalhas.append("fogueira_do_brejo")
try:
    g.s.viajar(t, zid, "fogueira_do_brejo")
    longe = "viajou"
except ErroDoServico as e:
    longe = str(e)
a_mao = mapa.desenhar("campo_aberto", "", [], ["fogueira_do_brejo"], (), (0, 0))
no_brejo = mapa.desenhar("campo_aberto:-1,0", "", [], ["fogueira_do_brejo"], (), (-1, 0))
oeste = ladrilhos.retangulo((0, 0))[0]
j = g.s.zonas_compartilhadas["campo_aberto"]["viva"].jogadores[v.pid]
j.pos = j.desejado = (oeste - 3.0, -300.0)
v.fornalhas.remove("fogueira_do_brejo")
v.ouvido["sabe"]["fornalha:fogueira_do_brejo"] = "boato"
mapa_no_vale = g.s.mapa(t)
cruzou = [e for e in g.passo(t, zid)["eventos"] if e["tipo"] == "ladrilho"]
ses = g.s.zonas_vivas[zid]
viva = g.s.zonas_compartilhadas[ses["zona"]]["viva"]
jb = viva.jogadores[v.pid]
jb.pos = jb.desejado = (-900.0, -297.0)
mapa_brejo_boato = g.s.mapa(t)
acendeu = g.s.acender_fornalha(t, zid)
mapa_no_brejo = g.s.mapa(t)
v.fornalhas.append("vila")
try:
    g.s.viajar(t, zid, "vila"); viagem_volta = "viajou"
except ErroDoServico as e:
    viagem_volta = str(e)
jb.pos = jb.desejado = (-1000.0, -318.0)
tirou = g.s.extrair_veio(t, zid)
print(json.dumps({
    "acendeu_no_brejo": [acendeu["id"], ids(acendeu["fornalhas"])], "extraiu_no_brejo": [tirou["id"], ids(tirou["veios"])],
    "aviso_ao_cruzar": [[e["zona"], e["nome"], [r["id"] for r in e["regioes"]], ids(e["fornalhas"]), ids(e["veios"])] for e in cruzou],
    "mapa_vale": [m["ladrilho"], m["zona"], m["nome"], m["canto"], sorted(m["fartura"]), len(m["visto"]), "Fogueira do Brejo" in nomes(m)] if (m := mapa_no_vale) else 0,
    "mapa_brejo": [m["ladrilho"], m["zona"], m["nome"], m["canto"], sorted(m["fartura"]), len(m["visto"]), "Fogueira do Brejo" in nomes(m), sum(l.count("1") > 0 for l in m["visto"])] if (m := mapa_no_brejo) else 0,
    "saberes_de_fora": [s.id for s in inf.SABERES if s.id == "fornalha:fogueira_do_brejo"], "saberes_do_vale": len([s for s in inf.SABERES if s.id != "fornalha:fogueira_do_brejo"]),
    "dizem_no_vale": [n for n in nomes(mapa_no_vale) if n.startswith("Dizem")], "dizem_no_brejo": [(p["nome"], andar.ladrilho_de(tuple(p["pos"]))) for p in mapa_brejo_boato["lugares"] if p["nome"].startswith("Dizem")],
    "boato_no_brejo": list(inf.onde_dizem(inf._DE["fornalha:fogueira_do_brejo"], "qualquer")), "mapa_brejo_depois": [n for n in nomes(mapa_no_brejo) if n.startswith("Dizem")],
    "fogos_do_vale": fogos_do_vale, "viagem_volta": viagem_volta, "ferro_do_vale_intacto": ferro_ok,
    "vale": [f.id for f in andar.FORNALHAS], "vale_veios": [x.id for x in andar.VEIOS], "partes": sorted(andar.PARTES),
    "todas": [f.id for f in andar.TODAS_AS_FORNALHAS], "todos_veios": [x.id for x in andar.TODOS_OS_VEIOS], "estradas": len(andar.TODOS_OS_CAMINHOS), "caminhos_do_vale": len(andar.CAMINHOS),
    "ferro_do_mundo": sorted(minerio.novo()),
    "lista_do_vale": ids(g.s._fornalhas(v)), "lista_do_brejo": ids(g.s._fornalhas(v, (-1, 0))),
    "veios_do_vale": ids(g.s._veios()), "veios_do_brejo": ids(g.s._veios((-1, 0))),
    "perto_da_fogueira": getattr(andar.ao_alcance((-900.0, -297.0)), "id", None), "perto_do_veio": getattr(andar.veio_ao_alcance((-1000.0, -318.0)), "id", None),
    "viagem_longa": longe,
    "mapa_do_vale": [n for n in nomes(a_mao) if "Brejo" in n], "mapa_do_brejo": [n for n in nomes(no_brejo) if "Brejo" in n],
    "onde_na_estrada": mapa.onde((-700.0, -310.0)), "onde_no_campo": mapa.onde((-1000.0, -200.0)), "onde_no_vale": mapa.onde((0.0, -100.0)),
    "zona": ses["zona"], "fogos": [list(p) for p in viva.fogos],
}))
'''


def _mundo(destino: Path, dados=DADOS, arquivo=ARQUIVO) -> Path:
    mundo = destino / "veldrava_com_brejo"
    shutil.copytree(RAIZ / "mundos" / "veldrava", mundo)
    a = mundo / "andar1"
    d = json.loads((a / "ladrilhos.json").read_text(encoding="utf-8"))
    d["ladrilhos"].append({"id": ZONA, "t": [-1, 0], "nome": "O Brejo de ensaio"})
    (a / "ladrilhos.json").write_text(json.dumps(d), encoding="utf-8")
    r = json.loads((a / "regioes.json").read_text(encoding="utf-8"))
    r["regioes"][ZONA] = [{"id": "brejo_de_ensaio", "nome": "Brejo de Ensaio", "centro": [-1000.0, -200.0], "raio": 40.0, "nativo": "lobo_cinzento"}]
    (a / "regioes.json").write_text(json.dumps(r), encoding="utf-8")
    if dados is not None:
        (a / arquivo).write_text(json.dumps(dados), encoding="utf-8")
    return mundo


def _rodar(mundo: Path, codigo: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-c", codigo, str(RAIZ)], cwd=RAIZ, env={**os.environ, "CARDINAL_MUNDO": str(mundo)}, capture_output=True, text=True, timeout=120)


class TestOValeContinuaOMesmo(unittest.TestCase):
    """No mundo de verdade só existe o ladrilho (0, 0): tudo o que é do Andar inteiro é exatamente o do vale (`test_andar_dados` compara o vale com a cópia de antes)."""

    def test_so_o_vale_tem_parte_e_o_andar_inteiro_e_o_vale(self):
        self.assertEqual(list(andar.PARTES), [(0, 0)])
        self.assertEqual(andar.TODAS_AS_FORNALHAS, andar.FORNALHAS)
        self.assertEqual(andar.TODOS_OS_VEIOS, andar.VEIOS)
        self.assertEqual(andar.TODOS_OS_CAMINHOS, andar.CAMINHOS)
        self.assertEqual(andar.fornalhas_de((0, 0)), andar.FORNALHAS)
        self.assertEqual(andar.veios_de((0, 0)), andar.VEIOS)
        self.assertEqual(sorted(minerio.novo()), sorted(v.id for v in andar.VEIOS))

    def test_ladrilho_sem_nada_nao_tem_nada(self):
        for t in ((1, 0), (-1, 0), (7, -3)):
            self.assertEqual((andar.fornalhas_de(t), andar.veios_de(t)), ((), ()))

    def test_o_ladrilho_de_um_ponto_e_o_mesmo_do_mapa(self):
        x0, z0, x1, z1 = ladrilhos.retangulo((0, 0))
        pontos = [(0.0, -300.0), (x0, z0), (x1, z1), (x0 - 0.001, z0 + 5), (x1 + 0.001, z1 - 5), (x0 + 5, z0 - 0.001), (x0 + 5, z1 + 0.001),
                  (x0 - 1024.0, -300.0), (x1 + 2048.0, z1 + 1024.0), (-1536.0, -904.0), (-1535.999, -903.999)]
        for p in pontos:
            self.assertEqual(andar.ladrilho_de(p), mapa.ladrilho(p), p)

    def test_ficha_de_veio_ou_fornalha_fora_da_area_firme_e_recusada(self):
        longe = andar.Fornalha("longe", "Longe", (0.0, 118.0), "x")              # a 2 m da borda norte, que não tem vizinho: dentro do recuo
        with self.assertRaises(acervo.ErroNoAcervo) as e:
            ladrilhos.conferir_andar({(0, 0): andar.Parte((longe,))})
        self.assertIn("área firme", str(e.exception))
        with self.assertRaises(acervo.ErroNoAcervo) as e:
            ladrilhos.conferir_andar({(4, 4): andar.Parte()})
        self.assertIn("ladrilhos.json", str(e.exception))


class TestUmLadrilhoNovoSoEmDados(unittest.TestCase):
    def test_o_ladrilho_ganha_o_seu_e_o_vale_nao_muda(self):
        with tempfile.TemporaryDirectory() as d:
            r = _rodar(_mundo(Path(d)), ROTEIRO)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        o = json.loads(r.stdout.strip().splitlines()[-1])
        # o vale de sempre
        self.assertEqual(o["vale"], [f.id for f in andar.FORNALHAS])
        self.assertEqual(o["vale_veios"], [x.id for x in andar.VEIOS])
        self.assertEqual(o["caminhos_do_vale"], len(andar.CAMINHOS))
        self.assertEqual(o["lista_do_vale"], [f.id for f in andar.FORNALHAS])                # a lista que a pessoa do vale recebe não ganha a do brejo
        self.assertEqual(o["veios_do_vale"], [x.id for x in andar.VEIOS])
        self.assertEqual(o["mapa_do_vale"], [])
        # o ladrilho novo
        self.assertEqual(o["partes"], [[-1, 0], [0, 0]])
        self.assertEqual(o["todas"], o["vale"] + ["fogueira_do_brejo"])
        self.assertEqual(o["todos_veios"], o["vale_veios"] + ["veio_do_brejo"])
        self.assertEqual(o["estradas"], o["caminhos_do_vale"] + 1)
        self.assertIn("veio_do_brejo", o["ferro_do_mundo"])                                  # o ferro novo nasce cheio no mundo
        self.assertEqual(o["lista_do_brejo"], ["fogueira_do_brejo"])
        self.assertEqual(o["veios_do_brejo"], ["veio_do_brejo"])
        self.assertEqual(o["perto_da_fogueira"], "fogueira_do_brejo")                        # achar por posição serve em qualquer ladrilho
        self.assertEqual(o["perto_do_veio"], "veio_do_brejo")
        self.assertEqual(o["mapa_do_brejo"], ["Fogueira do Brejo"])
        self.assertEqual((o["onde_na_estrada"], o["onde_no_campo"]), ("estrada", "brejo_de_ensaio"))
        self.assertEqual(o["onde_no_vale"], mapa.onde((0.0, -100.0)))

    def test_a_viagem_rapida_nao_cruza_de_ladrilho_e_a_zona_nova_so_acende_o_que_e_dela(self):
        with tempfile.TemporaryDirectory() as d:
            r = _rodar(_mundo(Path(d)), ROTEIRO)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        o = json.loads(r.stdout.strip().splitlines()[-1])
        self.assertEqual(o["viagem_longa"], "o fogo daqui não leva tão longe")
        self.assertEqual(o["zona"], ZONA)                                                    # a pessoa passou para o brejo
        self.assertEqual(o["aviso_ao_cruzar"], [[ZONA, "O Brejo de ensaio", ["brejo_de_ensaio"], ["fogueira_do_brejo"], ["veio_do_brejo"]]])       # o cliente recebe o que o brejo tem
        self.assertEqual(o["viagem_volta"], "o fogo daqui não leva tão longe")                           # no outro sentido também
        self.assertEqual(o["fogos_do_vale"], [list(f.pos) for f in andar.FORNALHAS] + [list(jornada.OFICINA)])      # o calor do vale segue com a oficina
        self.assertTrue(o["ferro_do_vale_intacto"])                                                      # veio novo nasce cheio e o estado do vale não muda
        self.assertEqual(o["acendeu_no_brejo"], ["fogueira_do_brejo", ["fogueira_do_brejo"]])           # acender e picar lá devolvem a lista do brejo, não a do vale
        self.assertEqual(o["extraiu_no_brejo"], ["veio_do_brejo", ["veio_do_brejo"]])
        self.assertEqual(o["fogos"], [[-900.0, -300.0]])                                     # de onde um mago tira calor: a fogueira do brejo, e a oficina do vale não

    def test_o_mapa_e_do_ladrilho_em_que_a_pessoa_esta(self):
        with tempfile.TemporaryDirectory() as d:
            o = json.loads(_rodar(_mundo(Path(d)), ROTEIRO).stdout)
        vale, brejo = o["mapa_vale"], o["mapa_brejo"]
        self.assertEqual(vale[:3], [[0, 0], "campo_aberto", "Campo Aberto"])
        self.assertEqual(vale[3], list(mapa.canto_do((0, 0))))
        self.assertEqual(vale[4:], [sorted(r.id for r in mapa.REGIOES["campo_aberto"]), 128, False])      # a fogueira do brejo não aparece no mapa do vale
        self.assertEqual(brejo[:3], [[-1, 0], ZONA, "O Brejo de ensaio"])
        self.assertEqual(brejo[3], list(mapa.canto_do((-1, 0))))
        self.assertEqual(brejo[3][0], mapa.canto_do((0, 0))[0] - mapa.LADO)
        self.assertEqual(brejo[4:7], [["brejo_de_ensaio"], 128, True])                                  # os campos e as fornalhas são os do brejo
        self.assertGreater(brejo[7], 0)                                                                 # e o que ela viu lá fica no desenho do brejo

    def test_a_informante_conhece_as_fornalhas_dos_outros_ladrilhos_e_o_boato_fica_no_ladrilho_do_lugar(self):
        with tempfile.TemporaryDirectory() as d:
            o = json.loads(_rodar(_mundo(Path(d)), ROTEIRO).stdout)
        self.assertEqual(o["saberes_de_fora"], ["fornalha:fogueira_do_brejo"])
        self.assertEqual(o["saberes_do_vale"], 8)                                        # o que ela já sabia do vale não muda
        self.assertEqual(o["dizem_no_vale"], [])                                        # o boato do brejo não aparece no mapa do vale
        self.assertEqual([(n, tuple(t)) for n, t in o["dizem_no_brejo"]], [("Dizem: uma fornalha que ninguém alimenta", (-1, 0))])      # e aparece no do brejo, dentro dele
        self.assertEqual(andar.ladrilho_de(tuple(o["boato_no_brejo"])), (-1, 0))
        self.assertEqual(o["mapa_brejo_depois"], [])                                    # depois de acesa, deixa de ser boato

    def test_sem_arquivo_o_ladrilho_novo_fica_sem_fornalha_veio_e_estrada(self):
        with tempfile.TemporaryDirectory() as d:
            p = _rodar(_mundo(Path(d), dados=None), "import sys; sys.path.insert(0, sys.argv[1]); from cardinal import andar; print(sorted(andar.PARTES), len(andar.TODOS_OS_VEIOS))")
        self.assertEqual(p.returncode, 0, p.stderr[-800:])
        self.assertEqual(p.stdout.split(), ["[(0,", "0)]", "3"])

    def _recusa(self, mexer, esperado, arquivo=ARQUIVO):
        with tempfile.TemporaryDirectory() as d:
            dados = json.loads(json.dumps(DADOS))
            mexer(dados)
            p = _rodar(_mundo(Path(d), dados, arquivo), "import sys; sys.path.insert(0, sys.argv[1]); import cardinal.ladrilhos")
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(esperado, p.stderr)

    def test_dado_torto_e_recusado_com_o_nome_do_arquivo(self):
        self._recusa(lambda d: d["fornalhas"][0].update(pos=[0.0, -300.0]), "fora do ladrilho")                      # é do vale, não do brejo
        self._recusa(lambda d: d["veios"][0].update(pos=[-1000.0, 118.0]), "fora da área firme")                      # na faixa de recuo da borda norte
        self._recusa(lambda d: d["fornalhas"][0].update(pos=[-1534.0, -300.0]), "fora da área firme")                 # na faixa de recuo da borda oeste, sem vizinho
        self._recusa(lambda d: d["fornalhas"][0].update(id="vila"), "mesmo id")
        self._recusa(lambda d: d["veios"][0].update(id="encruzilhada"), "mesmo id")
        self._recusa(lambda d: d.update(rio=[[0, 0]]), "só pode ter")
        self._recusa(lambda d: d.update(caminhos=[ESTRADA]), "só pode ter")
        self._recusa(lambda d: d["veios"][0].pop("reserva"), ARQUIVO[:-5])
        self._recusa(lambda d: d["veios"][0].update(reserva=0.0), "reserva acima de 0")
        self._recusa(lambda d: d["veios"][0].update(rico=2.0), "rico entre 0 e 1")
        self._recusa(lambda d: d["fornalhas"][0].update(pos=[float("inf"), 0.0]), "número de verdade")
        self._recusa(lambda d: d["fornalhas"].append(dict(FORNALHA, pos=[-910.0, -300.0])), "mesmo id")      # repetido dentro do próprio arquivo

    def test_arquivo_de_ladrilho_com_nome_errado_nao_passa_em_silencio(self):
        self._recusa(lambda d: None, "arquivo sem ladrilho", arquivo="campo_aberto_-2_0.json")


if __name__ == "__main__":
    unittest.main()
