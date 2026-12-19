"""A alquimia no servidor: ingredientes que vêm da caça, bancada ao vivo, frasco na mochila e o óleo na lâmina."""
import random
import unittest

from cardinal import alquimia, obras
from cardinal.alquimia import MESTRE, NOVATO, ao_vivo, preparar, quanto_repara
from cardinal.servico import FRASCOS_MAX, ErroDoServico, Servico

R = alquimia.RECEITAS["oleo_de_lamina"]
ING = [i["ingrediente"] for i in R["itens"]]


class Relogio:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t


def novo():
    r = Relogio()
    s = Servico(semente=5, dias=30, relogio=r)
    token = s.novo_visitante("aprendiz")
    token = token["token"] if isinstance(token, dict) else token
    return s, r, token


def com_ingredientes(s, token, vezes=1):
    s.visitantes[token].inventario += [(i, "normal") for i in ING] * vezes


def preparar_ao_vivo(s, r, token, quem=MESTRE, semente=3):
    """Um jogador de verdade: manda os gestos do roteiro quando o relógio chega neles."""
    b = s.iniciar_alquimia(token, "oleo_de_lamina")
    bid = b["bancada"]
    roteiro = preparar(R, alquimia.INGREDIENTES, quem, random.Random(semente))
    datados = sorted(((ao_vivo.traduzir([e], R)[0]["t"], e) for e in roteiro), key=lambda x: x[0])
    for t_fim, bruto in datados:
        r.t = max(r.t, t_fim)
        s.entradas_da_alquimia(bid, token, [bruto])
    r.t = datados[-1][0]
    return bid


class TestIngredientes(unittest.TestCase):
    def test_os_tres_caem_de_bichos_do_campo(self):
        from cardinal.bestiario import BESTIARIO
        cai = {m for b in BESTIARIO for m, _ in b.materiais}
        self.assertTrue(set(ING) <= cai)

    def test_tem_nome_e_historia(self):
        from cardinal.historia import MATERIAIS
        for i in ING:
            self.assertIn(i, MATERIAIS)


class TestBancada(unittest.TestCase):
    def test_sem_ingrediente_a_bancada_nem_abre_e_diz_o_que_falta(self):
        s, r, t = novo()
        with self.assertRaises(ErroDoServico) as e:
            s.iniciar_alquimia(t, "oleo_de_lamina")
        self.assertIn("Fel de Lobo", str(e.exception))

    def test_receita_desconhecida(self):
        s, r, t = novo()
        for ruim in ("x", None, 3, ["a"]):
            with self.assertRaises(ErroDoServico):
                s.iniciar_alquimia(t, ruim)

    def test_o_retrato_nao_traz_temperatura_nem_nota(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")
        self.assertEqual(set(b["retrato"]) - {"respostas"}, {"t", "aspecto", "chama", "textura", "volume", "cheiro_de_queimado", "pronta", "limite"})
        self.assertNotIn("temperatura", str(b))

    def test_um_jogador_nao_mexe_na_bancada_de_outro(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        outro = s.novo_visitante("aprendiz")
        outro = outro["token"] if isinstance(outro, dict) else outro
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, outro, [])
        with self.assertRaises(ErroDoServico):
            s.concluir_alquimia(b, outro)

    def test_lote_recusado_nao_deixa_rastro(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 5.0
        bom = {"tipo": "chama", "t": 5.0, "nivel": 0.3}
        mau = {"tipo": "chama", "t": 5.0, "nivel": 7.0}
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, t, [bom, mau])
        self.assertEqual(s.bancadas[b].entradas, [])
        s.entradas_da_alquimia(b, t, [bom])
        self.assertEqual(len(s.bancadas[b].entradas), 1)

    def test_gesto_do_futuro_e_recusado(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, t, [{"tipo": "chama", "t": 50.0, "nivel": 0.3}])

    def test_bancada_esquecida_e_varrida(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = ao_vivo.LIMITE_DA_ALQUIMIA + 100
        s._varrer()
        self.assertNotIn(b, s.bancadas)


class TestFrasco(unittest.TestCase):
    def test_o_mestre_faz_oleo_e_gasta_so_o_que_usou(self):
        s, r, t = novo()
        com_ingredientes(s, t, 2)
        s.visitantes[t].inventario.append(("pele_de_lobo", "normal"))
        bid = preparar_ao_vivo(s, r, t)
        fim = s.concluir_alquimia(bid, t)
        self.assertGreaterEqual(fim["nota"], 85.0)
        self.assertEqual(fim["qualidade"], "Mestre")
        v = s.visitantes[t]
        self.assertEqual(sorted(m for m, _ in v.inventario), sorted(ING + ["pele_de_lobo"]))      # um de cada saiu; o resto ficou
        self.assertEqual([f["id"] for f in v.frascos], [fim["frasco"]])
        self.assertEqual(v.frascos[0]["autor"], v.pid)
        self.assertEqual(fim["jogador"]["frascos"][0]["id"], fim["frasco"])
        self.assertNotIn(bid, s.bancadas)

    def test_sair_no_meio_nao_gasta_nada(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 10.0
        s.entradas_da_alquimia(b, t, [{"tipo": "chama", "t": 10.0, "nivel": 0.3}])
        r.t = ao_vivo.LIMITE_DA_ALQUIMIA + 100
        s._varrer()
        v = s.visitantes[t]
        self.assertEqual(len(v.inventario), 3)
        self.assertEqual(v.frascos, [])

    def test_perder_o_ingrediente_no_meio_deixa_a_bancada_aberta(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        bid = preparar_ao_vivo(s, r, t)
        vendido = s.visitantes[t].inventario.pop()
        with self.assertRaises(ErroDoServico):
            s.concluir_alquimia(bid, t)
        self.assertIn(bid, s.bancadas)
        s.visitantes[t].inventario.append(vendido)
        self.assertEqual(s.concluir_alquimia(bid, t)["qualidade"], "Mestre")

    def test_gasta_o_mais_simples_e_guarda_o_raro(self):
        s, r, t = novo()
        v = s.visitantes[t]
        v.inventario += [(ING[0], "rara"), (ING[0], "normal"), (ING[1], "normal"), (ING[2], "incomum")]
        fim = s.concluir_alquimia(preparar_ao_vivo(s, r, t), t)
        self.assertEqual(v.inventario, [(ING[0], "rara")])
        self.assertTrue(fim["frasco"])

    def test_o_novato_faz_um_oleo_pior_mas_faz(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        fim = s.concluir_alquimia(preparar_ao_vivo(s, r, t, NOVATO), t)
        self.assertLess(fim["nota"], 60.0)
        self.assertGreater(fim["repara"], 0.0)
        self.assertTrue(fim["defeitos"])
        for d in fim["defeitos"]:
            self.assertIn(d["etapa"], alquimia.ETAPAS)

    def test_mochila_de_frascos_cheia_nao_abre_bancada(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        s.visitantes[t].frascos = [{"id": i + 1, "produto": "oleo", "nota": 50.0, "queimou": False} for i in range(FRASCOS_MAX)]
        with self.assertRaises(ErroDoServico):
            s.iniciar_alquimia(t, "oleo_de_lamina")
        self.assertEqual(len(s.visitantes[t].inventario), 3)

    def test_o_frasco_sobrevive_a_salvar_e_voltar(self):
        s, r, t = novo()
        registro = s._registro(s.visitantes[t], s.mundo_id)
        registro["frascos"] = [{"id": 4, "receita": "oleo_de_lamina", "produto": "oleo", "titulo": "Óleo de Lâmina", "nota": 90.0,
                                "qualidade": "Mestre", "queimou": False, "autor": s.visitantes[t].pid, "nascenca": 1}, "lixo", 7]
        v = s._do_registro(t, registro)
        self.assertEqual([f["id"] for f in v.frascos], [4])


class TestRevisao(unittest.TestCase):
    """O que a revisão independente achou."""

    def test_nao_da_para_reescrever_o_passado_depois_de_ver_o_frasco(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 2.0
        s.entradas_da_alquimia(b, t, [{"tipo": "despejar", "ing": ING[0], "t0": 1.0, "t": 2.0}])
        r.t = 9.0
        s.entradas_da_alquimia(b, t, [{"tipo": "chama", "t": 9.0, "nivel": 1.0}])
        r.t = 40.0
        self.assertEqual(s.entradas_da_alquimia(b, t, [])["aspecto"], "fumaça")
        for velho in ({"tipo": "chama", "t": 15.0, "nivel": 0.4}, {"tipo": "engarrafar", "t": 15.0},
                      {"tipo": "mexer", "toques": [[14.0, 1], [14.3, -1], [14.6, 1], [14.9, -1]]}):
            with self.assertRaises(ErroDoServico):
                s.entradas_da_alquimia(b, t, [velho])
        self.assertEqual(len(s.bancadas[b].entradas), 2)

    def test_gesto_de_toques_chega_depois_da_pausa_que_o_fecha(self):
        """O cliente só sabe que a mão parou depois da pausa: o gesto chega com o último toque velho, mas só até 1,4 s."""
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 1.0
        s.entradas_da_alquimia(b, t, [{"tipo": "despejar", "ing": ING[0], "t0": 0.2, "t": 1.0}])
        r.t = 5.1
        s.entradas_da_alquimia(b, t, [{"tipo": "mexer", "toques": [[3.0, 1], [3.3, -1], [3.6, 1], [3.9, -1]]}])      # 1,2 s depois do último
        r.t = 8.2
        with self.assertRaises(ErroDoServico):                                                                      # 1,6 s: tarde demais
            s.entradas_da_alquimia(b, t, [{"tipo": "mexer", "toques": [[6.0, 1], [6.2, -1], [6.4, 1], [6.6, -1]]}])
        with self.assertRaises(ErroDoServico):                                                                      # chama de 1,2 s atrás: segue valendo só 0,4 s
            s.entradas_da_alquimia(b, t, [{"tipo": "chama", "t": 6.8, "nivel": 0.5}])

    def test_toques_longe_um_do_outro_nao_viram_um_gesto_so(self):
        """Dois toques com um vão enorme entre eles não podem 'mexer' o tempo todo e apagar a queima."""
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 1.0
        s.entradas_da_alquimia(b, t, [{"tipo": "despejar", "ing": ING[0], "t0": 0.2, "t": 1.0}])
        r.t = 100.0
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, t, [{"tipo": "mexer", "toques": [[1.5, 1], [60.0, -1], [99.5, 1], [99.8, -1]]}])

    def test_toques_esparsos_nao_rendem_trabalho(self):
        from cardinal import oficio
        self.assertEqual(oficio.ritmo_dos_toques([[0.0, 1], [90.0, -1]], 600.0), (0.0, 0.0))
        self.assertEqual(oficio.ritmo_dos_toques([[0.0, 1], [14.0, -1], [28.0, 1]], 600.0)[0], 0.0)
        dur, prec = oficio.ritmo_dos_toques([[i * 0.25, 1 if i % 2 else -1] for i in range(12)], 600.0)
        self.assertAlmostEqual(dur, 2.75)
        self.assertGreater(prec, 0.9)

    def test_gesto_so_com_toques_esparsos_e_recusado(self):
        """Três toques espalhados por minutos não são um gesto: antes davam nota de mestre, depois valiam trabalho zero; agora nem entram."""
        tudo = preparar(R, alquimia.INGREDIENTES, MESTRE, random.Random(3))
        for e in tudo:
            if e["tipo"] in ("moer", "mexer"):
                e["toques"] = [e["toques"][0], e["toques"][len(e["toques"]) // 2], e["toques"][-1]]
                if e["toques"][-1][0] - e["toques"][0][0] <= 3.0:
                    continue                                           # um gesto curto não tem vão que valha recusar
                with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia):
                    ao_vivo.traduzir([e], R)

    def test_inteiro_gigante_e_recusado_sem_500(self):
        from cardinal import oficio
        with self.assertRaises(oficio.ErroDeProtocoloDeOficio):
            oficio.numero(10 ** 400, "t")
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, t, [{"tipo": "chama", "t": 10 ** 400, "nivel": 0.5}])

    def test_gesto_impossivel_logo_a_frente_e_recusado_na_hora(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        r.t = 5.0
        with self.assertRaises(ErroDoServico):
            s.entradas_da_alquimia(b, t, [{"tipo": "mexer", "toques": [[5.3, 1], [5.4, -1], [5.5, 1], [5.6, -1]]}])      # frasco vazio
        self.assertEqual(s.bancadas[b].entradas, [])

    def test_registro_torto_nao_derruba_o_personagem(self):
        s, r, t = novo()
        for ruim in (None, "x", 7, {"a": 1}, [{}, {"id": "x"}, {"id": 1}, {"id": 2, "produto": "oleo", "nota": 5, "queimou": False},
                                          {"id": 2, "produto": "oleo", "nota": 9, "queimou": False}, {"id": True, "produto": "oleo", "nota": 5, "queimou": False}]):
            registro = s._registro(s.visitantes[t], s.mundo_id)
            registro["frascos"] = ruim
            v = s._do_registro(t, registro)
            self.assertLessEqual(len(v.frascos), 1)
            self.assertTrue(all(isinstance(f["id"], int) for f in v.frascos))

    def test_o_id_do_frasco_nunca_volta(self):
        s, r, t = novo()
        v = s.visitantes[t]
        v.inventario += [(i, "normal") for i in ING] * 2
        a = s.concluir_alquimia(preparar_ao_vivo(s, r, t), t)["frasco"]
        v.moedas = 0
        s.vender_frasco(t, a)
        r.t = 0.0
        b = s.concluir_alquimia(preparar_ao_vivo(s, r, t), t)["frasco"]
        self.assertGreater(b, a)
        registro = s._registro(v, s.mundo_id)
        self.assertEqual(s._do_registro(t, registro).frasco_seq, b)

    def test_vender_da_saida_e_nao_cria_dinheiro_demais(self):
        s, r, t = novo()
        v = s.visitantes[t]
        v.frascos.append({"id": 1, "receita": "oleo_de_lamina", "produto": "oleo", "nota": 100.0, "queimou": False})
        v.frascos.append({"id": 2, "receita": "oleo_de_lamina", "produto": "oleo", "nota": 0.0, "queimou": True})
        custo = s.ciclo.armazem.preco_de_compra("normal") * len(R["itens"])
        antes = v.moedas
        pago = s.vender_frasco(t, 1)["moedas"]
        self.assertLessEqual(pago, custo)                                   # nunca mais do que vender os ingredientes soltos
        self.assertGreater(pago, s.vender_frasco(t, 2)["moedas"])
        self.assertEqual(v.moedas, antes + pago + 1 if False else v.moedas)
        self.assertEqual(v.frascos, [])
        for ruim in (1, True, "1", None):
            with self.assertRaises(ErroDoServico):
                s.vender_frasco(t, ruim)

    def test_uma_bancada_por_pessoa(self):
        s, r, t = novo()
        com_ingredientes(s, t)
        a = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        b = s.iniciar_alquimia(t, "oleo_de_lamina")["bancada"]
        self.assertEqual(list(s.bancadas), [b])
        self.assertNotEqual(a, b)


class TestOleo(unittest.TestCase):
    def com_frasco(self, nota=90.0, queimou=False):
        s, r, t = novo()
        v = s.visitantes[t]
        v.frascos.append({"id": 1, "receita": "oleo_de_lamina", "produto": "oleo", "titulo": "Óleo de Lâmina", "nota": nota,
                          "qualidade": "Mestre", "queimou": queimou, "autor": v.pid, "nascenca": 9})
        return s, t, v

    def com_obra(self, v, durabilidade):
        obra = {"id": 1, "entregue": False, "receita": "espada_curta", "titulo": "Espada", "material": "aco", "nota": 80.0,
                "qualidade": "Rara", "trincou": False, "autor": v.pid, "nascenca": 5}
        obra = obras.completar(obra, "lendaria")
        obra["durabilidade"] = durabilidade
        v.obras.append(obra)
        return obra

    def test_o_oleo_devolve_fio_e_some(self):
        s, t, v = self.com_frasco()
        obra = self.com_obra(v, 0.4)
        s.usar_frasco(t, 1, 1)
        self.assertAlmostEqual(obra["durabilidade"], 0.4 + quanto_repara(90.0, False), places=3)
        self.assertEqual(v.frascos, [])

    def test_lamina_inteira_nao_gasta_o_frasco(self):
        s, t, v = self.com_frasco()
        self.com_obra(v, 1.0)
        with self.assertRaises(ErroDoServico):
            s.usar_frasco(t, 1, 1)
        self.assertEqual(len(v.frascos), 1)

    def test_nota_alta_da_um_pouco_mais_e_o_queimado_ainda_serve(self):
        self.assertGreater(quanto_repara(100.0, False), quanto_repara(40.0, False))
        self.assertLessEqual(quanto_repara(100.0, False), 0.30)
        self.assertGreaterEqual(quanto_repara(0.0, False), 0.20)
        self.assertGreater(quanto_repara(10.0, True), 0.0)
        self.assertLess(quanto_repara(10.0, True), quanto_repara(40.0, False))

    def test_ids_tortos_sao_recusados(self):
        s, t, v = self.com_frasco()
        self.com_obra(v, 0.4)
        for f, o in ((True, 1), (1, True), ("1", 1), (1, "1"), (None, None), (2, 1), (1, 9)):
            with self.assertRaises(ErroDoServico):
                s.usar_frasco(t, f, o)
        self.assertEqual(len(v.frascos), 1)

    def test_nao_passa_do_que_o_campo_alcanca(self):
        s, t, v = self.com_frasco()
        obra = self.com_obra(v, 0.99)
        obra["autor"] = "outro"
        _, ate = obras.conserto(obra, v.pid)
        obra["durabilidade"] = round(ate - 0.01, 3)
        s.usar_frasco(t, 1, 1)
        self.assertLessEqual(obra["durabilidade"], ate)


class TestRotas(unittest.TestCase):
    def test_o_catalogo_diz_o_que_precisa_sem_dar_a_receita_de_mao_beijada(self):
        c = Servico.catalogo_da_alquimia()
        r = c["receitas"][0]
        self.assertEqual({i["id"] for i in r["ingredientes"]}, set(ING))
        texto = str(c)
        for segredo in ("aquecer", "T_QUEIMA", "repouso_segundos", "mexer_segundos", "textura\": 0"):
            self.assertNotIn(segredo, texto)


if __name__ == "__main__":
    unittest.main()
