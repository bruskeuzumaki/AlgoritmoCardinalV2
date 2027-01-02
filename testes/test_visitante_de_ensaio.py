"""O jogo em texto do visitante de ensaio (estudos/visitante.py): acorda, anda, conversa, luta, conta o que achou, e volta no dia seguinte como a mesma pessoa."""
import contextlib
import io
import os
import tempfile
import unittest

from estudos.visitante import Jogo


def abrir(pasta):
    return Jogo(pasta, dias=3)


class TestVisitante(unittest.TestCase):
    def test_a_primeira_noite_e_a_volta(self):
        with tempfile.TemporaryDirectory() as pasta, contextlib.redirect_stdout(io.StringIO()):
            g = abrir(pasta)
            try:
                tela = g.mandar("olhar")
                self.assertIn("MISSÃO (1/9)", tela)
                self.assertIn("Mestra da Guilda", tela)
                self.assertIn("Mécia", tela)                            # a dupla está na porta, no mesmo relógio
                g.mandar("ir mestra")
                self.assertIn("=== Mestra da Guilda ===", g.mandar("usar"))
                self.assertIn("=== Contratos ===", g.mandar("escolher 1"))
                g.mandar("ir marca")
                self.assertIn("Luta com Coelho Chifrudo", g.mandar("atacar coelho"))
                self.assertIn("não vê nem conhece", g.mandar("ir castelo de vidro"))
                self.assertIn("Anotado", g.mandar("contar gostei o coelho tem chifre"))
                self.assertIn("Tipos", g.mandar("contar qualquer coisa"))
                nome, vitorias = g.eu.apelido, g.eu.vitorias
                self.assertGreater(vitorias, 0)
                self.assertFalse(os.path.exists(os.path.join(pasta, "sem_texto.log")))      # tudo o que aconteceu tinha palavra
            finally:
                g.encerrar()
            with open(os.path.join(pasta, "retorno.md"), encoding="utf-8") as f:
                self.assertIn("o coelho tem chifre", f.read())
            g = abrir(pasta)
            try:
                self.assertEqual((g.eu.apelido, g.eu.vitorias), (nome, vitorias))
                self.assertGreater(g.antes, 60.0)
            finally:
                g.encerrar()


if __name__ == "__main__":
    unittest.main()
