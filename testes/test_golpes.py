"""Os golpes da espada, lidos do C++: cada habilidade tem o seu gesto, e a lâmina não atravessa quem a segura."""
import re
import unittest

from cardinal.combate_classico import tecnica
from cardinal.habilidades import HABILIDADES

try:
    import numpy as np
    from estudos import ver_golpes as V
except ImportError:                                  # o numpy só serve para estudar: o mundo roda sem ele
    np = None


ESPADA = ("golpe_firme", "investida", "lamina_ressoante", "juramento_de_aco", "olho_de_ferreiro", "brasa_na_lamina", "martelo_de_batalha", "forja_de_campo",
          "tempera_em_batalha", "golpe_de_forja", "heranca_da_forja_primordial", "olhar_do_armeiro", "couraca_de_ferro", "lamina_eterna")


@unittest.skipIf(np is None, "sem numpy")
class Golpes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.nomes, cls.golpes, cls.guardas, cls.preparos = V.ler()          # ler() já confere que a tabela e os nomes têm o mesmo tamanho
        cls.figura = (V.AQUI / "Figura.cpp").read_text(encoding="utf-8")

    def gestos(self):
        return dict(re.findall(r'\{TEXT\("(\w+)"\), EGolpe::(\w+)\}', self.figura))

    def test_toda_habilidade_com_gesto_existe(self):
        g = self.gestos()
        self.assertGreater(len(g), 8)
        self.assertEqual(set(), set(g) - set(HABILIDADES))
        self.assertEqual(set(), set(g.values()) - set(self.nomes))

    def test_golpes_de_espada_nao_se_repetem_nem_sao_os_comuns(self):
        g = self.gestos()
        deles = [g[h] for h in ("golpe_firme", "investida", "lamina_ressoante", "brasa_na_lamina", "martelo_de_batalha")]
        self.assertEqual(len(deles), len(set(deles)))
        comuns = set(re.findall(r"EGolpe::(\w+), EGolpe::\w+\}[,}]", (V.AQUI / "BonecoAnim.cpp").read_text(encoding="utf-8")))
        comuns |= set(re.findall(r", EGolpe::\w+, EGolpe::(\w+)\}", (V.AQUI / "BonecoAnim.cpp").read_text(encoding="utf-8")))
        self.assertIn("Descendente", comuns)
        self.assertEqual(set(), comuns & set(deles))

    def test_toda_habilidade_da_espada_tem_gesto(self):
        g = self.gestos()
        for h in ESPADA:
            self.assertIn(h, g)
            if tecnica(HABILIDADES[h]).conjuracao > 0:
                self.assertIn('{TEXT("%s"), EPreparo::' % h, self.figura)

    def test_a_lamina_nao_entra_no_corpo(self):
        """Com a guarda de cada caminho da espada: a volta do golpe depende de onde a pessoa segura a arma."""
        g, c = self.gestos(), (V.AQUI / "BonecoAnim.cpp").read_text(encoding="utf-8")
        comuns = re.findall(r"EGolpe::(\w+), EGolpe::(\w+)\}[,}]", c)[:4]
        for quem, guarda in enumerate(self.guardas[:4]):
            for nome in sorted({g[h] for h in ESPADA} | {"Aparar", "Respirar", "Volta"} | set(comuns[quem])):
                golpe = self.golpes[nome]
                ate = golpe[0][2] if nome == "Ressoar" else golpe[2]              # a Volta vem emendada e começa de onde ele parou
                de = self.golpes["Ressoar"][1][2] if nome == "Volta" else None
                for t in np.linspace(0, ate, 60):
                    self.assertGreater(V.perto(V.corpo(V.no_tempo(golpe, guarda, t, de))[0]), 12, f"{nome}, guarda {quem}, em {t:.2f}s")


if __name__ == "__main__":
    unittest.main()
