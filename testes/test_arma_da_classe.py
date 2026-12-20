"""A lâmina forjada é arma de quem luta com espada: o Mago segura o cajado, o Caçador o arco e a Sacerdotisa o sino."""
import unittest

from cardinal import obras
from cardinal.servico import ErroDoServico, Servico
from testes.test_obras import crua


class TestArmaDaClasse(unittest.TestCase):
    def setUp(self):
        self.s = Servico(semente=3, dias=3, n_jogadores=12, relogio=lambda: 0.0)

    def _com_lamina(self, preset):
        t = self.s.novo_visitante(preset)["token"]
        self.s.visitantes[t].obras.append(obras.completar(crua(), "rara"))
        return t, self.s.visitantes[t]

    def test_quem_luta_com_espada_empunha(self):
        for preset in ("guerreiro", "guardiao"):
            t, v = self._com_lamina(preset)
            p = self.s.empunhar(t, 1)
            self.assertTrue(p["armas"][0]["na_mao"], preset)
            self.assertEqual(p["armas"][0]["porque_nao"], "")
            self.assertGreater(p["armas"][0]["ganho"], 0.0)

    def test_quem_luta_com_outra_arma_recebe_o_motivo(self):
        for preset, arma in (("mago", "o cajado"), ("cacador", "o arco"), ("sacerdotisa", "o sino")):
            t, v = self._com_lamina(preset)
            with self.assertRaisesRegex(ErroDoServico, arma):
                self.s.empunhar(t, 1)
            self.assertEqual(v.empunhada, 0)

    def test_a_lista_diz_que_nao_serve_e_nao_da_poder(self):
        t, v = self._com_lamina("mago")
        arma = self.s.perfil(t)["armas"][0]
        self.assertIn("cajado", arma["porque_nao"])
        self.assertEqual(arma["ganho"], 0.0)
        self.assertFalse(arma["na_mao"])

    def test_lamina_ja_na_mao_de_um_mago_antigo_nao_conta(self):
        t, v = self._com_lamina("mago")
        antes = v.combatente.poder
        v.empunhada = 1                                              # salvo de antes da regra
        self.s._mostrar_arma(v)
        self.assertEqual(v.combatente.poder, antes)
        self.assertIsNone(self.s._na_mao(v))
        self.assertFalse(self.s.perfil(t)["armas"][0]["na_mao"])

    def test_guardar_continua_valendo_para_todos(self):
        t, v = self._com_lamina("mago")
        self.assertIsNotNone(self.s.empunhar(t, 0))


if __name__ == "__main__":
    unittest.main()
