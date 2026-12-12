"""Durabilidade da arma: a derrota desgasta, o reparo custa moedas, e nunca se fica sem caminho."""

from __future__ import annotations

import math
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.combate import Arma, bonus_da_arma, custo_do_reparo, desgastar, poder_base
from cardinal.constituicao import CONSTITUICAO as C


class TestDurabilidade(unittest.TestCase):
    def test_arma_nova_nao_muda_o_poder_de_antes(self):
        a = Arma("rara", 80.0)
        self.assertEqual(1.0, a.durabilidade)
        self.assertAlmostEqual(1.0 + 0.25 * 2 + 0.30 * 0.8, bonus_da_arma(a))

    def test_desgaste_reduz_o_bonus_ate_o_piso_e_nunca_abaixo(self):
        a = Arma("epica", 90.0)
        cheio = bonus_da_arma(a) - 1.0
        zero = bonus_da_arma(replace(a, durabilidade=0.0)) - 1.0
        self.assertAlmostEqual(C.durabilidade_piso * cheio, zero)
        self.assertGreater(zero, 0.0)   # nunca fica sem caminho: a arma sempre dá algo

    def test_derrota_desgasta_e_a_durabilidade_nao_fica_negativa(self):
        a = Arma("rara", 70.0)
        for _ in range(20):
            a = desgastar(a, C)
        self.assertEqual(0.0, a.durabilidade)
        self.assertAlmostEqual(0.85, desgastar(Arma("rara", 70.0), C).durabilidade)

    def test_sem_arma_a_derrota_desgasta_a_arma_padrao(self):
        self.assertLess(desgastar(None, C).durabilidade, 1.0)

    def test_poder_cai_com_o_desgaste(self):
        a = Arma("rara", 70.0)
        self.assertGreater(poder_base("rara", a), poder_base("rara", replace(a, durabilidade=0.2)))

    def test_o_reparo_custa_mais_para_raridade_alta_e_mais_desgaste(self):
        base = replace(Arma("normal", 50.0), durabilidade=0.5)
        self.assertEqual(0, custo_do_reparo(Arma("normal", 50.0)))
        self.assertGreater(custo_do_reparo(replace(base, raridade="rara")), custo_do_reparo(base))
        self.assertGreater(custo_do_reparo(replace(base, durabilidade=0.1)), custo_do_reparo(base))


class TestNoCiclo(unittest.TestCase):
    def test_derrotas_geram_desgaste_e_reparo_tira_moedas_do_mundo(self):
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=7, ferraria=True).rodar(180)
        self.assertGreater(c.desgastes, 0)
        self.assertGreater(c.moedas_de_reparo + c.moedas_de_reparo_em_oficinas, 0)   # o conserto gasta moedas (o do NPC sai do mundo: testado à parte)
        for p in c.personagens.values():
            if p.arma is not None:
                self.assertTrue(0.0 <= p.arma.durabilidade <= 1.0)


class TestReparoEmOficinas(unittest.TestCase):
    def _mundo(self):
        from cardinal.ciclo import Ciclo
        c = Ciclo(seed=3, ferraria=True)
        ids = [j.id for j in c.jogadores]
        dono, ajudante, cliente, cliente2 = ids[:4]
        c.registro.creditar(dono, 1000)
        of = c.registro.criar(dono, "Martelo Fiel", 1)
        c.registro.entrar(ajudante, of.id, 1)
        for jid in (cliente, cliente2):
            c.personagens[jid].arma = replace(Arma("rara", 70.0), durabilidade=0.2)
            c.registro.carteiras[jid] = 5000
        por_id = {j.id: j for j in c.jogadores}
        return c, of, dono, ajudante, [por_id[cliente], por_id[cliente2]], por_id

    def test_o_conserto_paga_a_oficina_e_quem_trabalhou_e_o_dinheiro_fica_no_mundo(self):
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        antes = c.registro.saldo(dono) + c.registro.saldo(ajudante)
        c._reparar_armas([por_id[dono], por_id[ajudante], clientes[0]])
        custo = custo_do_reparo(replace(Arma("rara", 70.0), durabilidade=0.2))
        self.assertEqual(0.90, c.personagens[clientes[0].id].arma.durabilidade)   # ofício normal
        self.assertEqual(custo, c.moedas_de_reparo_em_oficinas)
        self.assertEqual(0, c.moedas_de_reparo)
        ganho = c.registro.saldo(dono) + c.registro.saldo(ajudante) - antes
        self.assertEqual(custo, ganho + of.cofre)   # tudo ficou com os jogadores e o cofre da oficina
        self.assertGreater(of.cofre, 0)             # a taxa da oficina

    def test_sem_ninguem_da_oficina_presente_o_ferreiro_do_mundo_cobra_mais_caro_e_o_dinheiro_sai(self):
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        saldo = c.registro.saldo(clientes[0].id)
        c._reparar_armas([clientes[0]])
        custo = custo_do_reparo(replace(Arma("rara", 70.0), durabilidade=0.2))
        self.assertEqual(int(math.ceil(custo * 1.5)), c.moedas_de_reparo)   # arma rara: 1,5x
        self.assertEqual(0.85, c.personagens[clientes[0].id].arma.durabilidade)   # conserta, mas pior que um ofício
        self.assertEqual(saldo - c.moedas_de_reparo, c.registro.saldo(clientes[0].id))
        self.assertEqual(0, c.moedas_de_reparo_em_oficinas)

    def test_o_oficio_de_quem_conserta_so_melhora_o_resultado_e_nunca_bloqueia(self):
        res = dict(C.reparo_restaura_por_oficio)
        ordem = [res[r] for r in ("normal", "incomum", "rara", "epica", "lendaria")]
        self.assertEqual(sorted(ordem), ordem)                   # mais ofício, melhor conserto
        self.assertGreater(min(ordem), C.reparo_restaura_npc)    # qualquer oficina supera o NPC
        self.assertEqual(1.0, ordem[-1])
        premio_max = 1.0 + C.reparo_premio_por_nivel_de_oficio * 4
        self.assertLess(premio_max, min(dict(C.reparo_npc_fator_por_raridade).values()))   # oficina sempre mais barata
        # um ferreiro de ofício normal conserta uma arma lendária: ninguém depende de ferreiro avançado
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        c.personagens[clientes[0].id].arma = replace(Arma("lendaria", 200.0), durabilidade=0.2)
        c._reparar_armas([por_id[dono], por_id[ajudante], clientes[0]])
        self.assertGreater(c.personagens[clientes[0].id].arma.durabilidade, 0.2)

    def test_a_oficina_com_melhor_oficio_presente_e_a_escolhida_e_cobra_o_premio(self):
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        import cardinal.ciclo as ciclo
        original = ciclo.perfil_de_oficio
        ciclo.perfil_de_oficio = lambda reg, p: ("rara", 1, 1.0) if p is c.personagens[dono] else original(reg, p)
        try:
            c._reparar_armas([por_id[dono], clientes[0]])
        finally:
            ciclo.perfil_de_oficio = original
        custo = custo_do_reparo(replace(Arma("rara", 70.0), durabilidade=0.2))
        self.assertEqual(0.96, c.personagens[clientes[0].id].arma.durabilidade)
        self.assertEqual(int(math.ceil(custo * 1.10)), c.moedas_de_reparo_em_oficinas)

    def test_o_npc_fica_mais_caro_quanto_mais_valiosa_a_arma_e_nunca_bloqueia(self):
        fatores = dict(C.reparo_npc_fator_por_raridade)
        self.assertEqual(sorted(fatores.values()), [fatores[r] for r in ("normal", "incomum", "rara", "epica", "lendaria")])
        self.assertTrue(all(f > 1.0 for f in fatores.values()))   # sempre mais caro que a oficina de jogadores
        self.assertLessEqual(max(fatores.values()), 2.0)           # mas nunca proibitivo

    def test_o_membro_nao_conserta_a_propria_arma_na_propria_oficina_sozinho(self):
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        c.personagens[dono].arma = replace(Arma("rara", 70.0), durabilidade=0.2)
        c.registro.carteiras[dono] = 5000
        c._reparar_armas([por_id[dono]])   # só o dono presente: não pode ser o próprio trabalhador
        self.assertEqual(0, c.moedas_de_reparo_em_oficinas)
        self.assertGreater(c.moedas_de_reparo, 0)

    def test_a_oficina_tem_capacidade_diaria(self):
        c, of, dono, ajudante, clientes, por_id = self._mundo()
        ids = [j.id for j in c.jogadores][4:14]
        for jid in ids:
            c.personagens[jid].arma = replace(Arma("rara", 70.0), durabilidade=0.2)
            c.registro.carteiras[jid] = 5000
        c._reparar_armas([por_id[dono]] + [por_id[i] for i in ids])
        self.assertEqual(C.reparo_capacidade_por_oficina_dia, c.reparos_em_oficinas)
        self.assertEqual(len(ids) - C.reparo_capacidade_por_oficina_dia, c.reparos_no_mundo)


if __name__ == "__main__":
    unittest.main()
