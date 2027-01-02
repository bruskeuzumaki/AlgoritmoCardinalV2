"""A fundição e a forja que gasta metal: ferro bruto vira refinado e depois aço; sem metal, a peça não começa."""
import json
import unittest

from cardinal import jornada, minerio, obras
from cardinal.servico import ErroDoServico, Servico
from testes.test_forja_ao_vivo import _ferreiro, _Relogio

B, R, A = "ferro_bruto", "ferro_refinado", "aco"


class TestFundicaoPura(unittest.TestCase):
    def test_perde_metade_a_cada_passo_e_cobra_o_carvao(self):
        bolsa = [(B, "normal")] * 8
        self.assertEqual(minerio.fundir(bolsa, R, 3, 100), 12)
        self.assertEqual((minerio.quantos(bolsa, B), minerio.quantos(bolsa, R)), (2, 3))
        self.assertEqual(minerio.fundir(bolsa, A, 1, 100), 8)
        self.assertEqual((minerio.quantos(bolsa, R), minerio.quantos(bolsa, A)), (1, 1))

    def test_sem_metal_ou_sem_moedas_nada_muda(self):
        bolsa = [(B, "normal")] * 3
        for args in ((R, 2, 100), (R, 1, 3), (A, 1, 100), ("ouro", 1, 100), (R, 0, 100), (R, 11, 100), (R, True, 100), (R, 1.0, 100), ([], 1, 100)):
            with self.assertRaises(minerio.ErroDoVeio):
                minerio.fundir(bolsa, *args)
        self.assertEqual(bolsa, [(B, "normal")] * 3)

    def test_o_custo_em_metal(self):
        self.assertEqual([minerio.custo_no_metal("espada_curta", m) for m in (B, R, A)], [4, 2, 2])
        self.assertEqual([minerio.custo_no_metal("faca", m) for m in (B, R, A)], [2, 1, 1])


class TestForjaGastaMetal(unittest.TestCase):
    def setUp(self):
        self.relogio = _Relogio()
        self.s = Servico(semente=3, dias=3, relogio=self.relogio, n_jogadores=12)
        self.t = self.s.novo_visitante("ferreiro")["token"]
        self.v = self.s.visitantes[self.t]
        self.v.inventario = []

    def test_sem_metal_a_forja_nem_comeca_e_a_mensagem_aponta_o_veio(self):
        with self.assertRaises(ErroDoServico) as e:
            self.s.iniciar_forja(self.t, "faca", B)
        self.assertIn("veio", str(e.exception))
        with self.assertRaises(ErroDoServico) as e:
            self.s.iniciar_forja(self.t, "faca", A)
        self.assertIn("Fundição", str(e.exception))

    def test_a_peca_gasta_o_metal_escolhido_so_ao_concluir(self):
        self.v.inventario = [(B, "normal")] * 5
        ini = self.s.iniciar_forja(self.t, "faca", B)
        self.assertEqual(len(self.v.inventario), 5)                              # só começar não gasta
        self.s.visitantes[self.t].inventario = []
        with self.assertRaises(ErroDoServico):
            self.s.concluir_forja(ini["forja"], self.t)                          # vendeu ou fundiu no meio: a peça não sai
        self.assertEqual(self.v.obras, [])
        self.v.inventario = [(B, "normal")] * 5
        _ferreiro(self.s, self.relogio, self.t, receita="faca", material=B)
        self.assertEqual(minerio.quantos(self.v.inventario, B), 5)               # o roteiro trouxe os 2 dele e gastou os 2

    def test_fundir_pelo_servico_cobra_moedas_e_a_rota_recusa_o_torto(self):
        self.v.inventario, self.v.moedas = [(B, "normal")] * 4, 50
        with self.assertRaises(ErroDoServico) as e:
            self.s.fundir(self.t, R, 2)                                          # sem reputação: 3 peças suas antes do refinado
        self.assertIn("3 peças", str(e.exception))
        self.assertEqual(self.s.fundicao_ver(self.t)["pecas"], 0)
        molde = {"receita": "faca", "titulo": "Faca", "nota": 50.0, "trincou": False, "nascenca": 1, "entregue": False, "qualidade": "Rara", "material": "aco"}
        self.v.obras += [obras.completar({**molde, "id": 900 + i, "autor": self.v.pid}, "rara") for i in range(3)] + [obras.completar({**molde, "id": 950, "autor": self.v.pid, "em_serie": True}, "rara")]
        self.assertEqual(self.s.fundicao_ver(self.t)["pecas"], 3)                # as de lote não contam
        r = self.s.fundir(self.t, R, 2)
        self.assertEqual((r["carvao"], self.v.moedas, minerio.quantos(self.v.inventario, R)), (8, 42, 2))
        with self.assertRaises(ErroDoServico):
            self.s.fundir(self.t, "aco", 1)                                      # o aço pede 8
        for torto in (("aco", 5), (None, 1), (R, "1"), (R, -1)):
            with self.assertRaises(ErroDoServico):
                self.s.fundir(self.t, *torto)


class TestOVeioNaJornada(unittest.TestCase):
    def test_o_passo_do_veio_vem_antes_da_lamina_e_quem_ja_tem_ferro_ou_forjou_o_pula(self):
        self.assertLess(jornada.PASSOS.index("veio"), jornada.PASSOS.index("lamina"))
        vida = dict(abates=3, moedas=5, obras=[], pid="a", fornalhas=[], ouvido={"contou": False, "sabe": False})
        d = {**jornada.nova(), "passo": 3}
        jornada.andar_nela(d, **vida)
        self.assertEqual(d["passo"], 3)                                          # sem ferro, para no veio
        jornada.andar_nela(d, **vida, ferro=True)
        self.assertEqual(d["passo"], 4)
        d2 = {**jornada.nova(), "passo": 3}
        jornada.andar_nela(d2, **{**vida, "obras": [{"autor": "a", "receita": "faca", "trincou": False}]})
        self.assertEqual(d2["passo"], 5)                                         # já forjou: o veio e a lâmina estão feitos


if __name__ == "__main__":
    unittest.main()


class TestJornadaDeAntes(unittest.TestCase):
    def _volta(self, jornada_velha):
        s = Servico(semente=3, dias=3, relogio=_Relogio(), n_jogadores=12)
        t = s.novo_visitante("ferreiro")["token"]
        r = json.loads(json.dumps(s._registro(s.visitantes[t], s.mundo_id)))
        r["jornada"] = jornada_velha
        return s, s._do_registro(t, r)

    def test_quem_acabou_a_jornada_de_antes_fica_acabado_e_o_premio_ja_foi_pago(self):
        s, v = self._volta({"passo": 8, "fatos": ["oria"], "dispensada": False})
        self.assertEqual(v.jornada["passo"], len(jornada.TUTORIAL))
        self.assertIn("fim", v.jornada["fatos"])
        v.ouvido = {"contou": True, "sabe": True}
        self.assertEqual(jornada.andar_nela(v.jornada, abates=0, moedas=0, obras=[], pid="a", fornalhas=[], ouvido=v.ouvido), 0)

    def test_o_indice_de_antes_ganha_um_depois_do_veio_e_o_de_antes_dele_fica(self):
        _, v = self._volta({"passo": 5, "fatos": [], "dispensada": False})
        self.assertEqual(v.jornada["passo"], 6)
        _, v = self._volta({"passo": 2, "fatos": [], "dispensada": False})
        self.assertEqual(v.jornada["passo"], 2)
        _, v = self._volta({"passo": 5, "fatos": [], "dispensada": False, "v": jornada.VERSAO})
        self.assertEqual(v.jornada["passo"], 5)                                  # já migrada: não soma de novo

    def test_o_refinado_nunca_gasta_menos_ferro_cru_que_o_bruto(self):
        from cardinal.ferraria.receitas import RECEITAS
        for r in minerio.CUSTO_DA_PECA:
            self.assertGreaterEqual(minerio.custo_no_metal(r, "ferro_refinado") * 2, minerio.custo_no_metal(r, "ferro_bruto"))
            self.assertIn(r, RECEITAS)
