"""A2.1: o desenho do Andar mora em mundos/<mundo>/andar1/*.json, e lê-lo dá exatamente o que o código antigo dava.

`andar_antes.json` é a cópia congelada dos valores de antes da migração. Mudar o Andar de propósito é mudar os dados e esta cópia
juntos, no mesmo commit; mudar só um dos dois é erro.
"""

import dataclasses
import json
import unittest
from pathlib import Path

from cardinal import acervo, andar, mapa


def _t(x):
    if isinstance(x, dict):
        return {k: _t(v) for k, v in x.items()}
    return [_t(i) for i in x] if isinstance(x, (tuple, list)) else x


ANTES = json.loads((Path(__file__).parent / "andar_antes.json").read_text(encoding="utf-8"))


class TestAndarEmDados(unittest.TestCase):
    def test_constantes_iguais_as_de_antes(self):
        for nome, v in ANTES["andar"].items():
            self.assertEqual(_t(getattr(andar, nome)), v, nome)

    def test_fornalhas_e_veios_iguais(self):
        self.assertEqual([dict(dataclasses.asdict(f), pos=list(f.pos)) for f in andar.FORNALHAS], ANTES["fornalhas"])
        self.assertEqual([dict(dataclasses.asdict(v), pos=list(v.pos)) for v in andar.VEIOS], ANTES["veios"])

    def test_regioes_e_lugares_iguais(self):
        for z, rs in ANTES["regioes"].items():
            self.assertEqual([{k: x for k, x in dict(dataclasses.asdict(r), centro=list(r.centro)).items() if k != "vida"} for r in mapa.REGIOES[z]], rs)      # a vida veio depois
        self.assertEqual(_t(mapa.DA_VILA), ANTES["da_vila"])
        self.assertEqual(_t(mapa.LUGARES), ANTES["lugares"])

    def test_lugares_apontam_para_quem_os_possui(self):
        by = {n: o for _, n, o in andar.LUGARES}
        self.assertEqual(by["Ponte do Meio"], andar.PONTE)
        self.assertEqual(by["Casebre da Encruzilhada"], andar.CASEBRE[0])
        self.assertIn(("mp_masmorra", "Depósito do Rei Golem", mapa.BOCA), mapa.LUGARES["campo_aberto"])

    def test_nada_a_mais_nos_dados(self):
        self.assertEqual(set(mapa.REGIOES), set(ANTES["regioes"]))
        self.assertEqual(set(mapa.LUGARES), set(ANTES["lugares"]))
        self.assertEqual(set(acervo.ler("andar1/andar")), {"canto", "lado", "vale", "caminhos", "rio", "ponte", "casebre", "soleira", "olho_dagua", "alcance", "vista", "fornalhas", "veios", "lugares"})
        self.assertEqual(andar.A_DA_VILA, "vila")
        self.assertIn(andar.A_DA_VILA, [f.id for f in andar.FORNALHAS])

    def test_campo_que_falta_diz_o_arquivo(self):
        with self.assertRaises(acervo.ErroNoAcervo) as e:
            with acervo.conferindo("andar1/andar"):
                {}["ponte"]
        self.assertIn("andar1/andar.json", str(e.exception))
        self.assertIn("ponte", str(e.exception))

    def test_ref_desconhecida_diz_qual(self):
        with self.assertRaises(acervo.ErroNoAcervo) as e:
            mapa._lugares([{"ref": "lua", "nome": "Lua"}])
        self.assertIn("lua", str(e.exception))

    def test_arquivo_ausente_diz_qual(self):
        with self.assertRaises(acervo.ErroNoAcervo) as e:
            acervo.ler("andar1/nao_existe")
        self.assertIn("nao_existe", str(e.exception))


if __name__ == "__main__":
    unittest.main()
