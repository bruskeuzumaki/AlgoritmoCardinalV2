"""O mundo salvo sobrevive às mudanças do código.

`testes/fotos/` guarda mundos salvos por versões antigas. Cada um precisa abrir e andar para sempre. Se uma mudança sua
quebrar este teste, NÃO troque a foto: dê valor padrão ao campo novo, use RENOMEADAS ou escreva uma conversão em
`cardinal/foto.py`. Mudou algo grande no mundo? Acrescente uma foto nova, sem tirar as antigas.
"""
import json
import unittest
import zlib
from pathlib import Path
from unittest import mock

from cardinal import foto, guilda
from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO

FOTOS = sorted((Path(__file__).parent / "fotos").glob("*.foto"))


def novo(n=14):
    return Ciclo(seed=11, n_jogadores=n, ferraria=True)


def mexer(dados, f):
    d = json.loads(zlib.decompress(dados))
    f(d)
    return zlib.compress(json.dumps(d).encode())


def objetos(d, classe):
    achados = []

    def anda(x):
        if isinstance(x, dict):
            if x.get("o") == classe:
                achados.append(x["c"])
            for v in x.values():
                anda(v)
        elif isinstance(x, list):
            for v in x:
                anda(v)
    anda(d)
    return achados


class TestFoto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ciclo = novo().rodar(40)
        cls.dados = foto.escrever({"ciclo": cls.ciclo})

    def ler(self, dados=None):
        c, feitos = foto.ler(self.dados if dados is None else dados, novo())
        return c["ciclo"], feitos

    def test_mundos_antigos_abrem_e_andam(self):
        self.assertTrue(FOTOS)
        for f in FOTOS:
            with self.subTest(f.name):
                conteudo, _ = foto.ler(f.read_bytes(), novo())
                c = conteudo["ciclo"]
                foto.conferir(c)
                dia, historia = c.dia, len(c.cronica)
                for _ in range(10):
                    c.passo()
                self.assertEqual(c.dia, dia + 10)
                self.assertGreater(len(c.cronica), historia)

    def test_volta_com_o_mesmo_futuro(self):
        a, _ = foto.ler(self.dados, novo())
        b, _ = foto.ler(self.dados, novo())
        a, b = a["ciclo"], b["ciclo"]
        vivo = novo().rodar(40)
        for _ in range(20):
            a.passo(), b.passo(), vivo.passo()
        self.assertEqual(a.cronica, b.cronica)
        self.assertEqual(a.cronica, vivo.cronica)
        self.assertIs(a.guilda.rng, a.rng)                    # o que era um só continua um só

    def test_campo_novo_recebe_padrao(self):
        def tirar(d):
            for x in objetos(d, "modelos.Necessidade"):
                x.pop("reemissoes")
            objetos(d, "ciclo.Ciclo")[0].pop("feitos")
            objetos(d, "ciclo.Ciclo")[0].pop("mercado")
        c, feitos = self.ler(mexer(self.dados, tirar))
        self.assertEqual(feitos, ["Ciclo.feitos", "Ciclo.mercado", "Necessidade.reemissoes"])
        self.assertIs(c.mercado.c, CONSTITUICAO)
        foto.conferir(c)

    def test_gestor_novo_se_liga_ao_mundo_salvo_e_nao_ao_molde(self):
        c, _ = self.ler(mexer(self.dados, lambda d: objetos(d, "ciclo.Ciclo")[0].pop("guilda")))
        leitores = [v for v in vars(c.guilda).values() if type(v).__name__ == "LeitorCatalogo"]
        self.assertTrue(leitores)
        self.assertTrue(all(l._c is c.catalogo for l in leitores))

    def test_campo_que_saiu_do_codigo_nao_atrapalha(self):
        def por(d):
            objetos(d, "modelos.Necessidade")[0]["campo_velho"] = 7
        c, _ = self.ler(mexer(self.dados, por))
        self.assertFalse(any(hasattr(n, "campo_velho") for n in c.mundo.necessidades))

    def test_classe_renomeada(self):
        def velho(d):
            t = json.dumps(d).replace('"guilda.Guilda"', '"guilda.CasaDosPedidos"')
            d.clear()
            d.update(json.loads(t))
        dados = mexer(self.dados, velho)
        with self.assertRaisesRegex(foto.ErroDaFoto, "RENOMEADAS"):
            self.ler(dados)
        with mock.patch.dict(foto.RENOMEADAS, {"guilda.CasaDosPedidos": "guilda.Guilda"}):
            self.assertIsInstance(self.ler(dados)[0].guilda, guilda.Guilda)

    def test_conversao_de_formato(self):
        with mock.patch.object(foto, "FORMATO", foto.FORMATO + 1):
            with self.assertRaisesRegex(foto.ErroDaFoto, "falta a conversão"):
                self.ler()
            visto = []
            with mock.patch.dict(foto.CONVERSOES, {foto.FORMATO - 1: lambda d: visto.append(1) or d}):
                self.ler()
            self.assertEqual(visto, [1])
        with self.assertRaisesRegex(foto.ErroDaFoto, "atualize o código"):
            self.ler(mexer(self.dados, lambda d: d.update(formato=99)))

    def test_regras_sao_as_de_hoje_e_criatura_nova_aparece(self):
        def mudar(d):
            objetos(d, "constituicao.Constituicao")[0]["recompensa_max"] = 99999
            atual = objetos(d, "cacada_livre.MundoAberto")[0]["atual"]
            pares = (d["tabela"][atual["@"]] if "@" in atual else atual)["d"]
            pares[:] = [p for p in pares if p[0] != "coelho_chifrudo"]
        c, _ = self.ler(mexer(self.dados, mudar))
        self.assertIs(c.c, CONSTITUICAO)
        self.assertIn("coelho_chifrudo", c.aberto.atual)
        foto.conferir(c)

    def test_foto_estragada_ou_maliciosa_e_recusada(self):
        for ruim in (b"", b"nada", zlib.compress(b"[]"), self.dados[:-40]):
            with self.assertRaises(foto.ErroDaFoto):
                self.ler(ruim)
        for alvo in ("os.system", "persistencia.os", "persistencia.pickle", "servico.Nada", "foto.ler"):
            with self.assertRaises(foto.ErroDaFoto):
                foto.ler(mexer(self.dados, lambda d: d.update(raiz={"d": [["ciclo", {"o": alvo, "c": {}}]]})), novo())
        with self.assertRaises(foto.ErroDaFoto):
            foto.escrever({"ciclo": lambda: 0})


if __name__ == "__main__":
    unittest.main()
