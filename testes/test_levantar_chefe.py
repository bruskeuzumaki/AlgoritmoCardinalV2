"""A1.4: em luta de chefe cada pessoa aguenta três quedas, levantada ou voltando sozinha; a terceira a deixa de fora até a luta acabar."""
import unittest

from cardinal import masmorra as mm
from cardinal.combate_classico import tecnica
from cardinal.habilidades import HABILIDADES
from cardinal.zona_viva import QUEDAS_MAX, ZonaViva
from testes.test_combate_classico import cb_de
from testes.test_masmorra import nova, por, tipos


def em_luta(n=3):
    """Uma masmorra com o Rei Golem em combate e n pessoas de pé perto dele."""
    z = nova(n)
    rei = z.criatura(mm.REI)
    rei.estado, rei.atordoada_ate = "combate", 1e9               # parado: o que se testa é o levantar, não a luta
    rei.ameaca = {f"p{i}": 1.0 for i in range(n)}                  # com gente na ameaça ele segue em combate, como na luta de verdade
    rei.participantes = set(rei.ameaca)
    for i in range(n):
        por(z, f"p{i}", (float(i), 80.0))
    return z


def derrubar(z, pid):
    j = z.jogadores[pid]
    j.hp = 1.0
    z._acertar(z.criatura(mm.REI), j, 1e6, "teste")


def levantar_pela_mao(z, quem, pid):
    z.aplicar(quem, {"tipo": "reanimar", "alvo": pid})
    z.avancar(z.t + 6.0)


class TestMao(unittest.TestCase):
    def test_a_terceira_queda_nao_espera_ninguem(self):
        z = em_luta()
        for vez in (1, 2):
            derrubar(z, "p1")
            self.assertTrue(z.jogadores["p1"].caido(z.t))
            levantar_pela_mao(z, "p0", "p1")
            self.assertFalse(z.jogadores["p1"].caido(z.t), vez)
        self.assertEqual(z.jogadores["p1"].quedas, QUEDAS_MAX - 1)
        derrubar(z, "p1")
        self.assertTrue(z.jogadores["p1"].fora_da_luta)
        self.assertLessEqual(z.jogadores["p1"].caido_ate - z.t, 5.0 + 1e-6)          # não espera os 30 s de quem tem socorro
        z.aplicar("p0", {"tipo": "reanimar", "alvo": "p1"})
        self.assertTrue(any(e["tipo"] == "falhou" and e["id"] == "reanimar" for e in z.eventos))

    def test_o_evento_diz_quantas_restam(self):
        z = em_luta()
        derrubar(z, "p1")
        levantar_pela_mao(z, "p0", "p1")
        ev = [e for e in z.eventos if e["tipo"] == "reanimado"]
        self.assertEqual(ev[-1]["restam"], 1)
        r = z.retrato("p1")
        self.assertEqual(r["jogador"]["levantadas_restam"], 1)

    def test_a_conta_e_de_cada_pessoa(self):
        z = em_luta()
        derrubar(z, "p1")
        levantar_pela_mao(z, "p0", "p1")
        self.assertEqual((z.jogadores["p0"].quedas, z.jogadores["p2"].quedas), (0, 0))
        self.assertEqual(z.retrato("p0")["jogador"]["levantadas_restam"], QUEDAS_MAX - 1)


class TestChamarDeVolta(unittest.TestCase):
    def test_o_chamar_de_volta_conta_junto_com_a_mao(self):
        z = nova(2)
        z.criatura(mm.REI).estado = "combate"
        z.jogadores["p0"].cb = cb_de("sacerdotisa")
        z.jogadores["p0"].cb.habilidades = z.jogadores["p0"].cb.habilidades + (HABILIDADES["chamar_de_volta"],)
        for pid in ("p0", "p1"):
            por(z, pid, (0.0 if pid == "p0" else 1.0, 80.0))
        o = z.jogadores["p1"]
        o.quedas = 1
        derrubar(z, "p1")
        z._erguer(z.jogadores["p0"], o, 50.0)
        self.assertEqual((o.quedas, o.caido(z.t)), (2, False))
        derrubar(z, "p1")
        self.assertFalse(z._levantavel(o))
        tc = HABILIDADES["chamar_de_volta"]
        recusa = z._arte_recusada(z.jogadores["p0"], tc, tecnica(tc), None, "p1")
        self.assertIn("nesta luta", recusa)


class TestFimDaLuta(unittest.TestCase):
    def test_quando_o_chefe_cai_a_conta_zera(self):
        z = em_luta()
        z.jogadores["p1"].quedas = 2
        z.jogadores["p1"].fora_da_luta = True
        z.criatura(mm.REI).estado = "morta"
        z.avancar(z.t + 0.2)
        self.assertEqual((z.jogadores["p1"].quedas, z.jogadores["p1"].fora_da_luta), (0, False))
        self.assertIsNone(z.retrato("p1")["jogador"]["levantadas_restam"])

    def test_sair_e_voltar_no_meio_da_luta_nao_zera(self):
        z = em_luta()
        z.jogadores["p1"].quedas = 2
        z.sair("p1")
        j = z.entrar("p1", cb_de("guerreiro"))
        self.assertEqual(j.quedas, 2)

    def test_quem_ficou_de_fora_nao_entra_no_salao(self):
        z = em_luta()
        j = z.jogadores["p1"]
        j.quedas, j.fora_da_luta = QUEDAS_MAX, True
        j.desejado = (0.0, 80.0)
        z.avancar(z.t + 0.2)
        self.assertLessEqual(j.desejado[1], mm.PORTAS["medidas"])


class TestRenascerSozinho(unittest.TestCase):
    def test_cair_e_renascer_sozinho_tambem_gasta_a_conta(self):
        z = em_luta()
        j = z.jogadores["p1"]
        for vez in range(1, QUEDAS_MAX):
            derrubar(z, "p1")
            self.assertEqual((j.quedas, j.fora_da_luta), (vez, False))
            z._renascer(j)                                     # sem aliado: volta pela própria conta
            por(z, "p1", (1.0, 80.0))
        derrubar(z, "p1")
        self.assertEqual((j.quedas, j.fora_da_luta), (QUEDAS_MAX, True))
        self.assertFalse(z._levantavel(j))

    def test_quem_so_cai_e_volta_nao_fica_para_sempre(self):
        """A equipe que não tem força para vencer o chefe não o desgasta com quedas sem fim: são no máximo três por pessoa."""
        z = em_luta(3)
        total = 0
        for pid in ("p0", "p1", "p2"):
            j = z.jogadores[pid]
            for _ in range(10):
                if j.fora_da_luta:
                    break
                derrubar(z, pid)
                total += 1
                if not j.fora_da_luta:
                    z._renascer(j)
        self.assertEqual(total, 3 * QUEDAS_MAX)


class TestSoUmaQueda(unittest.TestCase):
    def test_dano_em_quem_ja_esta_no_chao_nao_conta_outra_queda(self):
        z = em_luta()
        j = z.jogadores["p1"]
        derrubar(z, "p1")
        caido_ate = j.caido_ate
        z.avancar(z.t + 1.0)
        z._acertar(z.criatura(mm.REI), j, 1e6, "teste")
        z._acertar(z.criatura(mm.REI), j, 1e6, "teste")
        self.assertEqual(j.quedas, 1)
        self.assertEqual(j.caido_ate, caido_ate)                # e a espera não recomeça

    def test_o_peso_do_guardiao_mal_segurado_conta_uma_queda_so(self):
        from testes.test_guardiao import salao, por as por_g
        z = salao(2)
        z.ele.estado, z.ele.atordoada_ate = "combate", 1e9
        from cardinal.silencio import PESOS
        j = por_g(z, "p1", PESOS[0])
        j.hp = 0.01
        z.t = 5.0
        z.peso_ate = 4.0
        z._pesar(z.no_salao())
        self.assertEqual(j.quedas, 1)
        self.assertEqual(len([e for e in z.eventos if e["tipo"] == "derrota" and e.get("para") == "p1"]), 1)


class TestFora(unittest.TestCase):
    def test_quem_ficou_de_fora_nao_entra_por_investida_passo_ou_recuo(self):
        z = em_luta()
        z.avancar(z.t + 0.1)
        j = por(z, "p1", (0.0, 60.0))
        j.quedas, j.fora_da_luta = QUEDAS_MAX, True
        self.assertFalse(z._pode_levar(j, (0.0, 70.0)))
        self.assertFalse(z._empurrar(j, (0.0, 70.0)))
        self.assertTrue(z._pode_levar(j, (0.0, 55.0)))
        self.assertTrue(z._pode_levar(z.jogadores["p0"], (0.0, 85.0)))

    def test_a_terceira_queda_de_verdade_no_salao_do_guardiao(self):
        from testes.test_guardiao import salao, por as por_g
        z = salao(2)
        z.ele.estado, z.ele.atordoada_ate = "combate", 1e9
        j = por_g(z, "p1", (0.0, 30.0))
        j.hp, j.quedas = 1.0, QUEDAS_MAX - 1
        z._acertar(z.ele, j, 1e6, "teste")
        self.assertTrue(j.fora_da_luta)
        self.assertLessEqual(j.caido_ate - z.t, 5.0 + 1e-6)
        ev = [e for e in z.eventos if e["tipo"] == "derrota"]
        self.assertTrue(ev[-1]["sem_levantar"])
        j.pos = j.desejado = (0.0, 1.0)
        self.assertFalse(z._pode_levar(j, (0.0, 30.0)))

    def test_o_limite_do_guardiao_segura_quem_ficou_de_fora(self):
        from testes.test_guardiao import salao
        z = salao(2)
        z.ele.estado, z.ele.atordoada_ate = "combate", 1e9
        j = z.jogadores["p1"]
        j.fora_da_luta = True
        j.desejado = (0.0, 30.0)
        z.avancar(z.t + 0.1)
        self.assertLessEqual(j.desejado[1], z._limite_da_luta())

    def test_a_conta_guardada_zera_quando_a_luta_acaba(self):
        z = em_luta()
        z._contas_da_luta["x"] = (2, True)
        z.criatura(mm.REI).estado = "morta"
        z.avancar(z.t + 0.2)
        self.assertEqual(z._contas_da_luta, {})


class TestSemChefe(unittest.TestCase):
    def test_campo_aberto_e_bicho_comum_nao_tem_limite(self):
        z = ZonaViva("campo_aberto", 3, lambda *a: None, lambda c, p: {})
        z.entrar("a", cb_de("guerreiro"))
        z.entrar("b", cb_de("guerreiro"))
        self.assertTrue(z._levantavel(z.jogadores["a"]))
        z.jogadores["a"].quedas = 9
        self.assertTrue(z._levantavel(z.jogadores["a"]))
        self.assertIsNone(z.retrato("a")["jogador"]["levantadas_restam"])

    def test_masmorra_fora_da_luta_com_o_rei_nao_conta(self):
        z = nova(2)                                            # o capataz ainda dorme
        por(z, "p1", (0.0, 20.0))
        derrubar(z, "p1")
        self.assertEqual((z.jogadores["p1"].quedas, z.jogadores["p1"].fora_da_luta), (0, False))


class TestGuardiao(unittest.TestCase):
    def test_no_salao_do_guardiao_vale_o_mesmo_limite(self):
        from testes.test_guardiao import salao
        z = salao(2)
        z.ele.estado = "combate"
        z.ele.atordoada_ate = 1e9
        self.assertTrue(z._luta_de_chefe())
        j = z.jogadores["p1"]
        for _ in range(QUEDAS_MAX):
            j.hp = 1.0
            z._acertar(z.ele, j, 1e6, "teste")
            if not j.fora_da_luta:
                z._erguer(z.jogadores["p0"], j, 50.0)
        self.assertFalse(z._levantavel(z.jogadores["p1"]))
        self.assertEqual(z.retrato("p1")["jogador"]["levantadas_restam"], 0)

    def test_quando_ele_se_recolhe_todos_voltam_a_ter_as_tres(self):
        from testes.test_guardiao import salao
        z = salao(2)
        z.ele.estado = "combate"
        z.jogadores["p1"].quedas = 2
        z.ele.estado = "ociosa"
        z.avancar(z.t + 0.2)
        self.assertEqual(z.jogadores["p1"].quedas, 0)


if __name__ == "__main__":
    unittest.main()
