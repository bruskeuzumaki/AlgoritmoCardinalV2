"""Persistência: personagens e mundo sobrevivem ao servidor reiniciar."""

import os
import tempfile
import unittest
from unittest import mock

from cardinal import persistencia
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico


class TestPersistencia(unittest.TestCase):
    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.caminho = os.path.join(self.pasta, "sub", "cardinal.db")

    def servico(self, banco, dias=5):
        return Servico(semente=3, dias=dias, n_jogadores=12, banco=banco)

    def test_personagem_e_mundo_voltam(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        tk = s.novo_visitante("guerreiro")["token"]
        v = s.visitantes[tk]
        v.moedas, v.xp = 77, 12.5
        v.inventario.append(("pele_de_lobo", "rara"))
        v.obras.append({"id": 1, "entregue": False, "receita": "faca", "titulo": "Faca", "material": "aco",
                        "nota": 70.0, "qualidade": "Boa", "trincou": False})
        s.aceitar_pedido(tk, "contrato:lobo_cinzento")
        s.avancar_dia()
        dia, mundo = s.ciclo.dia, s.mundo_id
        r = s.salvar(com_mundo=True)
        self.assertEqual(r["personagens"], 1)
        self.assertGreater(r["mundo"], 1000)
        self.assertEqual(s.salvar()["personagens"], 0)          # nada mudou: nada a gravar
        b.fechar()

        b2 = Banco(self.caminho)
        s2 = self.servico(b2, dias=40)                            # dias ignorados: o mundo é retomado
        self.assertEqual(s2.ciclo.dia, dia)
        self.assertEqual(s2.mundo_id, mundo)
        self.assertIn("retomado", s2.situacao_do_mundo)
        p = s2.perfil(tk)
        self.assertEqual((p["moedas"], p["xp"]), (77, 12.5))
        self.assertEqual([(i["material"], i["raridade"]) for i in p["inventario"]], [("pele_de_lobo", "rara")])
        self.assertTrue(p["inventario"][0]["nome"] and p["inventario"][0]["texto"])
        self.assertEqual(p["obras"][0]["nota"], 70.0)
        self.assertIn("contrato:lobo_cinzento", s2.visitantes[tk].aceitos)
        s2.avancar_dia()                                          # o mundo retomado continua andando
        self.assertEqual(s2.ciclo.dia, dia + 1)
        b2.fechar()

    def test_codigo_mudou_refaz_o_mundo_mas_guarda_personagens(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        tk = s.novo_visitante("aprendiz")["token"]
        s.visitantes[tk].moedas = 5
        s.visitantes[tk].aceitos["pedido:1"] = {"tipo": "caca", "zona": "campo_aberto", "monstro": "", "feitos": 0,
                                                "total": 2, "titulo": "x", "recompensa": 9}
        s.salvar(com_mundo=True)
        b.fechar()
        with mock.patch.object(persistencia, "impressao_do_codigo", return_value="outro"):
            b2 = Banco(self.caminho)
            s2 = self.servico(b2)
        self.assertIn("código mudou", s2.situacao_do_mundo)
        self.assertNotEqual(s2.mundo_id, s.mundo_id)
        self.assertEqual(s2.perfil(tk)["moedas"], 5)
        self.assertNotIn("pedido:1", s2.visitantes[tk].aceitos)   # pedido do mundo antigo some
        b2.fechar()

    def test_token_desconhecido_continua_desconhecido(self):
        b = Banco(self.caminho)
        s = self.servico(b)
        with self.assertRaises(ErroDoServico):
            s.perfil("nao-existe")
        b.fechar()

    def test_sem_banco_nao_salva(self):
        s = self.servico(None)
        s.novo_visitante("guerreiro")
        self.assertEqual(s.salvar(com_mundo=True), {"personagens": 0, "mundo": 0})


if __name__ == "__main__":
    unittest.main()
