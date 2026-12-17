"""O norte: o Cardinal olha o jogo como quem joga. Conta de verdade, não inventa, e põe em ordem o que falta."""
import unittest
from pathlib import Path

import norte as contador
from cardinal import norte


class TestNorte(unittest.TestCase):
    def test_tudo_o_que_ele_pergunta_tem_quem_conte(self):
        self.assertEqual({p.conta for p in norte.PERGUNTAS}, set(contador.contar()))
        for p in norte.PERGUNTAS:
            self.assertIn(p.pessoa, {x.id for x in norte.PESSOAS})
            self.assertIn(p.inspiracao, {x.id for x in norte.INSPIRACOES})
            self.assertIn(p.momento, norte.MOMENTOS)
            self.assertGreater(p.basta, 0)

    def test_cada_pessoa_e_cada_inspiracao_servem_para_alguma_coisa(self):
        self.assertEqual({p.pessoa for p in norte.PERGUNTAS}, {x.id for x in norte.PESSOAS})
        self.assertEqual({p.inspiracao for p in norte.PERGUNTAS}, {x.id for x in norte.INSPIRACOES})

    def test_o_que_falta_cedo_vem_antes(self):
        cheio = {p.conta: 1000 for p in norte.PERGUNTAS}
        self.assertEqual(norte.a_fazer(norte.olhar(cheio)), [])
        self.assertTrue(all(n == 1.0 for n in norte.por_pessoa(norte.olhar(cheio)).values()))
        r = norte.a_fazer(norte.olhar({**cheio, "canais_de_conversa": 0, "seres_unicos": 0}))
        self.assertEqual([d["conta"] for d in r], ["canais_de_conversa", "seres_unicos"])

    def test_conta_que_nao_veio_e_erro(self):
        with self.assertRaises(KeyError):
            norte.olhar({})

    def test_ele_nao_le_dado_de_ninguem(self):
        fonte = (Path(norte.__file__)).read_text(encoding="utf-8")
        self.assertNotIn("import observatorio", fonte)
        self.assertNotIn("from .", fonte)


if __name__ == "__main__":
    unittest.main()
