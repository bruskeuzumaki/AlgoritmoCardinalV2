"""O que as revisões acharam e não pode voltar, e a própria revisão automática."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from cardinal import zona_viva as zv
from cardinal.persistencia import Banco
from cardinal.servico import ErroDoServico, Servico
from testes.test_divida import cb_de, zona

RAIZ = Path(__file__).resolve().parents[1]


def revisor():
    spec = importlib.util.spec_from_file_location("revisar", RAIZ / "estudos" / "revisar.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class TestRevisor(unittest.TestCase):
    def test_nada_grave_no_codigo_de_hoje(self):
        graves = [a for a in revisor().revisar() if a["gravidade"] == "grave"]
        self.assertEqual(graves, [])

    def test_pedido_torto_nunca_derruba_a_conexao(self):
        self.assertEqual(revisor().pedido_torto(), [])

    def test_os_achados_escritos_sao_validos(self):
        dados = json.loads((RAIZ / "docs" / "revisoes" / "achados.json").read_text(encoding="utf-8"))
        ids = [a["id"] for a in dados]
        self.assertEqual(len(ids), len(set(ids)))
        for a in dados:
            self.assertEqual(set(a), {"id", "quando", "modulo", "gravidade", "situacao", "texto", "evidencia", "saida"}, a["id"])
            self.assertIn(a["gravidade"], revisor().GRAVIDADES)
            self.assertIn(a["situacao"], ("aberto", "corrigido", "aceito"))


class TestNaoVolta(unittest.TestCase):
    def test_apelido_de_quem_esta_fora_continua_dele(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            s = Servico(semente=3, dias=3, n_jogadores=6, banco=b)
            s.mudar_apelido(s.novo_visitante("guerreiro")["token"], "Élan")
            s.salvar(com_mundo=True)
            s2 = Servico(semente=3, dias=3, n_jogadores=6, banco=b)                 # o servidor reiniciou, e o dono não voltou ainda
            t = s2.novo_visitante("aprendiz")["token"]
            with self.assertRaises(ErroDoServico):
                s2.mudar_apelido(t, "élan")
            s2.mudar_apelido(t, "Outro")
            s2.salvar()
            s2.mudar_apelido(t, "Outro")                                           # o próprio dono pode repetir
            b.fechar()

    def test_salvamento_so_olha_quem_apareceu_e_nao_esquece_ninguem(self):
        with tempfile.TemporaryDirectory() as d:
            b = Banco(d + "/x.db")
            s = Servico(semente=3, dias=3, n_jogadores=6, banco=b)
            ts = [s.novo_visitante("guerreiro")["token"] for _ in range(3)]
            self.assertEqual(s.salvar()["personagens"], 3)
            self.assertEqual(s.salvar()["personagens"], 0)
            s.perfil(ts[0])
            s.visitantes[ts[0]].moedas += 5
            s.visitantes[ts[1]].moedas += 5                                        # mudou sem falar com o servidor
            self.assertEqual(s.salvar()["personagens"], 1)
            self.assertEqual(s.salvar(com_mundo=True)["personagens"], 1)
            b.fechar()

    def test_perfil_devolve_copias(self):
        s = Servico(semente=3, dias=3, n_jogadores=6)
        t = s.novo_visitante("guerreiro")["token"]
        self.assertIsNot(s.perfil(t)["conquistas"], s.visitantes[t].conquistas)

    def test_eventos_novos_mesmo_depois_de_muitos(self):
        v = zona()
        v.entrar("a", cb_de("guerreiro"))
        for i in range(zv.MAX_EVENTOS + 50):
            v._ev("teste", i=i)
        ultimo = v._prox_evento - 1
        self.assertEqual([e["n"] for e in v.retrato("a", ultimo - 2)["eventos"]], [ultimo - 1, ultimo])
        self.assertEqual(len(v.retrato("a", 0)["eventos"]), zv.MAX_EVENTOS)
        self.assertEqual(v.retrato("a", ultimo)["eventos"], [])


if __name__ == "__main__":
    unittest.main()
