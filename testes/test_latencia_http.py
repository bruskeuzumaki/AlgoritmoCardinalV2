"""Toda ida ao servidor, mesmo local, tem de ser rápida: o cliente reaproveita a conexão, e uma resposta escrita em duas partes pequenas esperava 40 ms (Linux)
a 200 ms (Windows) pela confirmação da primeira. O número aqui é folgado de propósito: o defeito dava 40 ms ou mais, o certo dá 1 a 3."""

import http.client
import json
import statistics
import threading
import time
import unittest

from cardinal.servico import criar_servidor
from testes.test_divida import Jogo


class TestLatenciaHttp(unittest.TestCase):
    def test_pedido_numa_conexao_reaproveitada_nao_espera_confirmacao(self):
        g = Jogo()
        t, _, _ = g.novo()
        srv = criar_servidor(g.s, "127.0.0.1", 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1])
        self.addCleanup(c.close)
        tempos = []
        for _ in range(30):
            a = time.perf_counter()
            c.request("POST", "/api/mapa", json.dumps({"token": t}), {"Content-Type": "application/json"})
            r = c.getresponse()
            self.assertEqual(r.status, 200)
            r.read()
            tempos.append((time.perf_counter() - a) * 1000)
            time.sleep(0.02)
        self.assertLess(statistics.median(tempos), 15.0, tempos)

    def test_o_fluxo_de_eventos_continua_chegando_sem_esperar_o_fim(self):
        g = Jogo()
        srv = criar_servidor(g.s, "127.0.0.1", 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        self.addCleanup(c.close)
        c.request("GET", "/api/eventos")
        r = c.getresponse()                                      # guardar a resposta: sem isso o arquivo dela fecha
        self.assertEqual(r.fp.readline(), b": aberto\n")


if __name__ == "__main__":
    unittest.main()
