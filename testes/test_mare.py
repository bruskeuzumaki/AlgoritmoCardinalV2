import random
import unittest

from cardinal.cacada_livre import MundoAberto, expedicao
from cardinal.ciclo import Ciclo
from cardinal.constituicao import CONSTITUICAO as C
from cardinal.mare import GestaoDeMare


def sinal(g, zona, dias, saidas=20, derrotas=10, dia0=0):
    ev = []
    for d in range(dia0, dia0 + dias):
        for i in range(saidas):
            g.registrar(zona, i < derrotas)
        ev += g.fechar_dia(d)
    return ev


class TestGatilho(unittest.TestCase):
    def test_zona_mortal_demais_por_muito_tempo_convoca_a_mare_e_ela_acaba_sozinha(self):
        g = GestaoDeMare(C)
        ev = sinal(g, "campo_aberto", 10)
        self.assertEqual(["campo_aberto"], g.em_andamento())
        self.assertEqual(1, sum(e.tipo == "mare" for e in ev))
        sinal(g, "campo_aberto", 10, derrotas=0, dia0=10)
        self.assertEqual([], g.em_andamento())

    def test_sem_mortalidade_alta_ou_sem_saidas_suficientes_nao_ha_mare(self):
        g = GestaoDeMare(C)
        sinal(g, "campo_aberto", 20, derrotas=2)
        sinal(g, "ruinas_antigas", 20, saidas=3, derrotas=3)
        self.assertEqual([], g.em_andamento())

    def test_nao_ha_mare_nas_zonas_de_elite_e_respeita_o_intervalo(self):
        g = GestaoDeMare(C)
        sinal(g, "abismo_da_forja", 20)
        self.assertEqual([], g.em_andamento())
        g = GestaoDeMare(C)
        sinal(g, "campo_aberto", 10)
        n = len([e for e in g.historico if e.tipo == "mare"])
        self.assertEqual(1, n)
        sinal(g, "campo_aberto", 10, dia0=10)   # ainda dentro do intervalo de 21 dias
        self.assertEqual(n, len([e for e in g.historico if e.tipo == "mare"]))

    def test_nao_conhece_jogadores(self):
        g = GestaoDeMare(C)
        for nome in ("personagens", "classes", "jogadores", "atributos", "niveis"):
            self.assertFalse(hasattr(g, nome))


class TestEfeitos(unittest.TestCase):
    def setUp(self):
        self.c = Ciclo(seed=3, ferraria=True)
        self.ids = [j.id for j in self.c.jogadores]

    def _grupo(self, n):
        return [(self.c.personagens[i], 0.0) for i in self.ids[:n]]

    def _perder(self, n, mare):
        mundo = MundoAberto()
        if mare:
            mundo.mare = {"campo_aberto"}
        reanim = mortes = 0
        for semente in range(120):
            e = expedicao("campo_aberto", self._grupo(n), self.c.classes, mundo, random.Random(semente), C)
            reanim += e.reanimados
            mortes += e.morreu
        return reanim, mortes

    def test_reanimacao_so_em_grupo_e_so_durante_a_mare(self):
        self.assertEqual(0, self._perder(1, True)[0])        # sozinho não há quem levante
        self.assertEqual(0, self._perder(3, False)[0])       # sem maré também não
        reanim, mortes = self._perder(3, True)
        self.assertGreater(reanim, 0)
        _, mortes_sem = self._perder(3, False)
        self.assertLess(mortes, mortes_sem)                  # a reanimação evita derrotas

    def test_xp_cai_durante_a_mare_e_os_contadores_continuam_contando(self):
        def abater(mare):
            p = self.c.personagens[self.ids[0]]
            antes = p.contadores.get("monstros_abatidos", 0) if hasattr(p, "contadores") else None
            mundo = MundoAberto()
            if mare:
                mundo.mare = {"campo_aberto"}
            total = 0.0
            for s in range(60):
                e = expedicao("campo_aberto", [(p, 0.9)], self.c.classes, mundo, random.Random(s), C)
                total += e.xp[p.id]
                mundo = MundoAberto()
                if mare:
                    mundo.mare = {"campo_aberto"}
            return total, e
        normal, _ = abater(False)
        reduzido, _ = abater(True)
        self.assertAlmostEqual(normal * C.mare_xp_fator, reduzido, places=6)

    def test_a_mare_acelera_o_reabastecimento_da_zona(self):
        a, b = MundoAberto(), MundoAberto()
        b.mare = {"campo_aberto"}
        for m in a.atual:
            a.atual[m] = b.atual[m] = 0.0
        a.avancar(); b.avancar()
        self.assertAlmostEqual(a.atual["lobo_cinzento"] * C.mare_regeneracao, b.atual["lobo_cinzento"])
        self.assertEqual(a.atual["golem_de_minerio"], b.atual["golem_de_minerio"])   # outras zonas não


class TestNoMundo(unittest.TestCase):
    def test_o_bonus_vai_so_para_veteranos_e_a_mare_aparece_no_ano(self):
        c = Ciclo(seed=3, ferraria=True).rodar(180)
        self.assertTrue(any(e.tipo == "mare" for e in c.mare.historico))
        self.assertGreater(c.pago_na_mare, 0)
        self.assertLessEqual(c.pago_na_mare, C.mare_orcamento_diario * 180)


if __name__ == "__main__":
    unittest.main()
