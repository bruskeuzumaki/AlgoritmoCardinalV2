"""Alquimia: a física do frasco, o protocolo ao vivo, a nota e o diagnóstico. E o núcleo que ela divide com a forja."""
import copy
import math
import random
import unittest

from cardinal import acervo, oficio
from cardinal.alquimia import APRENDIZ, INGREDIENTES, MESTRE, NOVATO, RECEITAS, ErroDeAlquimia, avaliar, preparar
from cardinal.alquimia import ao_vivo, fisica as F, receitas
from cardinal.alquimia.sessao import ETAPAS
from cardinal.ferraria import ao_vivo as forja_ao_vivo

R = RECEITAS["oleo_de_lamina"]


def rodar(entradas, ate=1e9):
    return ao_vivo.reproduzir(R, INGREDIENTES, ao_vivo.traduzir(entradas, R), ate)


def feito(quem, semente=1, disp="mouse"):
    return avaliar(rodar(preparar(R, INGREDIENTES, quem, random.Random(semente), disp))[0])


def com(entradas, tirar=(), trocar=None):
    """O roteiro do mestre, sem alguns gestos ou com um gesto trocado."""
    return [trocar(e) if trocar else e for e in entradas if e["tipo"] not in tirar]


class TestNucleoComum(unittest.TestCase):
    def test_o_ritmo_da_lixa_da_forja_e_o_do_nucleo(self):
        toques = [[0.0, 1], [0.25, -1], [0.5, 1], [0.76, -1], [1.0, 1]]
        self.assertEqual(forja_ao_vivo.medir_lixa_tecla(toques), oficio.ritmo_dos_toques(toques, forja_ao_vivo.LIMITE_DA_FORJA))

    def test_a_qualidade_tem_o_mesmo_nome_em_todo_oficio(self):
        from cardinal.ferraria import avaliacao
        self.assertIs(avaliacao.TIERS, oficio.TIERS)
        self.assertEqual([oficio.qualidade_da_nota(n) for n in (0, 35, 55, 72, 85, 100)], ["Refugo", "Simples", "Boa", "Ótima", "Mestre", "Mestre"])

    def test_erro_de_cada_oficio_e_filho_do_comum(self):
        self.assertTrue(issubclass(forja_ao_vivo.ErroDeProtocoloDaForja, oficio.ErroDeProtocoloDeOficio))
        self.assertTrue(issubclass(ao_vivo.ErroDeProtocoloDaAlquimia, oficio.ErroDeProtocoloDeOficio))

    def test_toque_torto_e_recusado(self):
        for ruim in ("x", [], [[0.0, 1]], [[0.0, 2], [1.0, 1]], [[1.0, 1], [0.5, -1]], [[True, 1], [1.0, -1]], [[0.0, 1], [float("nan"), -1]]):
            with self.assertRaises(oficio.ErroDeProtocoloDeOficio):
                oficio.ritmo_dos_toques(ruim, 600.0)


class TestFisica(unittest.TestCase):
    def test_o_frasco_tende_a_chama_e_esfria_sem_ela(self):
        T = F.T_AMBIENTE
        for _ in range(200):
            T = F.temperatura(T, 1.0, 0.5)
        self.assertAlmostEqual(T, F.T_AMBIENTE + 0.5 * (F.T_CHAMA_MAX - F.T_AMBIENTE), places=1)
        for _ in range(400):
            T = F.temperatura(T, 1.0, 0.0)
        self.assertAlmostEqual(T, F.T_AMBIENTE, places=1)

    def test_passo_pequeno_ou_grande_da_o_mesmo(self):
        a = F.temperatura(F.temperatura(30.0, 5.0, 0.4), 5.0, 0.4)
        self.assertAlmostEqual(a, F.temperatura(30.0, 10.0, 0.4), places=6)

    def test_os_aspectos_sobem_com_o_calor(self):
        nomes = [F.aspecto(T) for T in (20, 50, 80, 100, 150)]
        self.assertEqual(nomes, ["parado", "vapor", "bolhas", "fervura", "fumaça"])

    def test_o_duro_leva_mais_tempo_para_moer(self):
        self.assertLess(F.moagem(5.0, INGREDIENTES["cerda_de_ferro"]["dureza"]), F.moagem(5.0, INGREDIENTES["gordura_de_coelho"]["dureza"]))
        self.assertLess(F.moagem(2.0, 6.0), F.moagem(8.0, 6.0))
        self.assertEqual(F.moagem(0.0, 6.0), 0.0)
        self.assertLess(F.moagem(1e9, 6.0), 1.0 + 1e-12)

    def test_a_janela_da_receita_cabe_no_aspecto_das_bolhas(self):
        a = R["aquecer"]
        self.assertEqual((F.aspecto(a["de"] + 1), F.aspecto(a["ate"] - 1)), ("bolhas", "bolhas"))
        self.assertLess(a["ate"], F.T_QUEIMA)


class TestAcervo(unittest.TestCase):
    def ficha(self):
        return copy.deepcopy(acervo.ler("alquimia"))

    def test_o_mundo_traz_uma_receita_inteira(self):
        self.assertIn("oleo_de_lamina", RECEITAS)
        for r in RECEITAS.values():
            for i in r["itens"]:
                self.assertIn(i["ingrediente"], INGREDIENTES)

    def test_os_ingredientes_caem_da_caca(self):
        from cardinal.bestiario import MATERIAIS_DE_MONSTRO
        for k in INGREDIENTES:
            self.assertIn(k, MATERIAIS_DE_MONSTRO, f"{k} precisa cair de algum bicho")

    def test_receita_torta_nao_passa(self):
        tortas = [lambda f: f["receitas"][0]["itens"].append({"ingrediente": "dragao", "quantidade": 1, "textura": 0.5}),
                  lambda f: f["receitas"][0]["itens"][0].update(quantidade=0),
                  lambda f: f["receitas"][0]["aquecer"].update(de=95, ate=60),
                  lambda f: f["receitas"][0]["aquecer"].update(ate=140),
                  lambda f: f["receitas"][0].update(produto="bomba"),
                  lambda f: f["ingredientes"][0].update(dureza=0),
                  lambda f: f["receitas"][0].update(mexer_segundos=0),
                  lambda f: f.update(extra=1),
                  lambda f: f["receitas"][0]["itens"][1].update(ingrediente="gordura_de_coelho")]
        for mexer in tortas:
            f = self.ficha()
            mexer(f)
            with self.assertRaises(acervo.ErroNoAcervo):
                receitas.conferir(f)


class TestProtocolo(unittest.TestCase):
    def test_o_roteiro_passa_e_nada_do_cliente_decide_o_resultado(self):
        ent = preparar(R, INGREDIENTES, MESTRE, random.Random(3))
        com_mentira = [{**e, "nota": 100, "quantidade": 99, "temperatura": 999, "fino": 1.0} for e in ent]
        a, b = avaliar(rodar(ent)[0]), avaliar(rodar(com_mentira)[0])
        self.assertEqual((a.nota, a.defeitos), (b.nota, b.defeitos))

    def test_o_que_e_impossivel_e_recusado(self):
        toques = [[1.0, 1], [1.3, -1], [1.6, 1]]
        ruins = [{"tipo": "voar"}, {"tipo": "moer", "ing": "dragao", "toques": toques}, {"tipo": "moer", "toques": toques},
                 {"tipo": "despejar", "ing": "fel_de_lobo", "t0": 1.0, "t": 1.05}, {"tipo": "despejar", "ing": "fel_de_lobo", "t0": 1.0, "t": 30.0},
                 {"tipo": "despejar", "ing": "fel_de_lobo", "t0": 5.0, "t": 1.0}, {"tipo": "chama", "t": 1.0, "nivel": 1.5},
                 {"tipo": "chama", "t": 1.0, "nivel": True}, {"tipo": "chama", "t": -1.0, "nivel": 0.5}, {"tipo": "chama", "t": 9999.0, "nivel": 0.5},
                 {"tipo": "chama", "t": float("inf"), "nivel": 0.5}, "x", 7]
        for e in ruins:
            with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia, msg=str(e)):
                ao_vivo.traduzir([e], R)
        for lote in (None, "x", [{}] * (ao_vivo.MAX_ENTRADAS + 1)):
            with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia):
                ao_vivo.traduzir(lote, R)

    def test_toques_longe_um_do_outro_nao_entram(self):
        """Antes davam trabalho zero; agora o vão nem passa: o tempo parado não é um gesto só."""
        with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia):
            ao_vivo.traduzir([{"tipo": "mexer", "toques": [[0.0, 1], [200.0, -1]]}], R)
        e = ao_vivo.traduzir([{"tipo": "mexer", "toques": [[0.0, 1], [1.4, -1]]}], R)[0]
        self.assertEqual((e["segundos"], e["precisao"]), (0.0, 0.0))                    # passa, mas dois toques ainda não são trabalho

    def test_uma_mao_so(self):
        moer = {"tipo": "moer", "ing": "fel_de_lobo", "toques": [[1.0, 1], [1.3, -1], [1.6, 1], [1.9, -1]]}
        junto = {"tipo": "despejar", "ing": "gordura_de_coelho", "t0": 1.5, "t": 3.0}
        with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia):
            ao_vivo.traduzir([moer, junto], R)
        chama_no_meio = {"tipo": "chama", "t": 1.6, "nivel": 0.5}
        with self.assertRaises(ao_vivo.ErroDeProtocoloDaAlquimia):
            ao_vivo.traduzir([moer, chama_no_meio], R)
        depois = {"tipo": "despejar", "ing": "gordura_de_coelho", "t0": 2.0, "t": 3.0}
        self.assertEqual(len(ao_vivo.traduzir([depois, moer], R)), 2)             # a ordem de chegada não importa

    def test_a_ordem_da_chegada_nao_muda_o_frasco(self):
        ent = preparar(R, INGREDIENTES, APRENDIZ, random.Random(5))
        misturada = list(reversed(ent))
        self.assertEqual(avaliar(rodar(ent)[0]).nota, avaliar(rodar(misturada)[0]).nota)

    def test_gesto_fora_de_hora_e_recusado(self):
        ent = preparar(R, INGREDIENTES, MESTRE, random.Random(3))
        moer_fel = next(e for e in ent if e["tipo"] == "moer" and e["ing"] == "fel_de_lobo")
        depois = {**moer_fel, "toques": [[round(t + 300.0, 3), l] for t, l in moer_fel["toques"]]}
        with self.assertRaises(ErroDeAlquimia):
            rodar(ent + [depois])                                                        # já foi para o frasco
        with self.assertRaises(ErroDeAlquimia):
            rodar(ent + [{"tipo": "chama", "t": 590.0, "nivel": 0.2}])                   # o frasco já foi fechado
        with self.assertRaises(ErroDeAlquimia):
            rodar([{"tipo": "mexer", "toques": [[1.0, 1], [1.3, -1], [1.6, 1]]}])        # frasco vazio
        mais = [{"tipo": "despejar", "ing": "fel_de_lobo", "t0": 1.0 + 10.0 * i, "t": 10.0 + 10.0 * i} for i in range(2)]
        with self.assertRaises(ErroDeAlquimia):
            rodar(mais)                                                                  # 2,25 porções por vez, duas vezes: não cabe

    def test_o_relogio_e_o_do_jogador_e_da_para_olhar_no_meio(self):
        ent = preparar(R, INGREDIENTES, MESTRE, random.Random(3))
        s0, b0, _ = rodar(ent, ate=0.5)
        self.assertEqual((b0["volume"], b0["aspecto"], b0["pronta"]), (0.0, "parado", False))
        fim = max(e["t"] for e in ent if e["tipo"] == "engarrafar")
        s1, b1, resp = rodar(ent, ate=fim / 2)
        self.assertFalse(b1["pronta"])
        self.assertTrue(0 < len(resp) < len(ent) + 1)
        self.assertTrue(rodar(ent)[1]["pronta"])

    def test_o_cliente_ve_o_aspecto_e_a_textura_nunca_a_temperatura(self):
        _, b, _ = rodar(preparar(R, INGREDIENTES, MESTRE, random.Random(3)), ate=40.0)
        self.assertEqual(set(b), {"aspecto", "chama", "textura", "volume", "cheiro_de_queimado", "pronta"})
        self.assertIn(b["aspecto"], [n for _, n in F.ASPECTOS])
        self.assertTrue(all(t in [n for _, n in F.TEXTURAS] for t in b["textura"].values()))
        self.assertFalse({"T", "temperatura", "nota", "queima"} & set(ao_vivo.regras_publicas()))


class TestNota(unittest.TestCase):
    def test_a_mao_faz_diferenca_nos_dois_dispositivos(self):
        for disp in ("mouse", "teclado"):
            m, a, n = (sorted(feito(q, s, disp).nota for s in range(20)) for q in (MESTRE, APRENDIZ, NOVATO))
            self.assertGreaterEqual(m[0], 85.0, disp)                       # o mestre sempre faz um frasco de Mestre
            self.assertGreater(m[10], a[10] + 5, disp)
            self.assertGreater(a[10], n[10] + 20, disp)
            self.assertLess(n[19], 55.0, disp)                              # o novato não passa de Comum

    def test_mouse_e_teclado_chegam_a_notas_parecidas(self):
        for q in (MESTRE, APRENDIZ):
            mouse = sum(feito(q, s, "mouse").nota for s in range(20)) / 20
            teclado = sum(feito(q, s, "teclado").nota for s in range(20)) / 20
            self.assertLess(abs(mouse - teclado), 4.0, q.nome)

    def test_o_mesmo_roteiro_da_sempre_a_mesma_nota(self):
        self.assertEqual(feito(APRENDIZ, 7).nota, feito(APRENDIZ, 7).nota)

    def test_toda_nota_tem_qualidade_e_valor(self):
        for q in (MESTRE, APRENDIZ, NOVATO):
            f = feito(q, 2)
            self.assertEqual(f.qualidade, oficio.qualidade_da_nota(f.nota))
            self.assertGreater(f.valor, 0)
        self.assertGreater(feito(MESTRE).valor, feito(NOVATO).valor)

    def _defeitos(self, entradas):
        f = avaliar(rodar(entradas)[0])
        for d in f.defeitos:
            self.assertIn(d["etapa"], ETAPAS)                                # todo defeito aponta a etapa onde nasceu
        return f

    def base(self):
        return preparar(R, INGREDIENTES, MESTRE, random.Random(3))

    def test_o_mestre_sai_limpo(self):
        f = self._defeitos(self.base())
        self.assertEqual((f.defeitos, f.queimou, f.etapa_critica()), ([], False, None))

    def test_fogo_alto_queima_e_aponta_o_calor(self):
        f = self._defeitos(com(self.base(), trocar=lambda e: {**e, "nivel": 1.0} if e["tipo"] == "chama" and e["nivel"] > 0 else e))
        self.assertTrue(f.queimou)
        self.assertLessEqual(f.nota, 25.0)
        self.assertEqual(f.qualidade, "Refugo")
        self.assertIn("passou_do_ponto", f.codigos)
        self.assertEqual(f.etapa_critica(), "aquecer")

    def test_sem_mexer_o_fundo_gruda(self):
        f = self._defeitos(com(self.base(), tirar=("mexer",)))
        self.assertIn("grudou", f.codigos)
        self.assertLess(f.nota, 70.0)
        self.assertIn(f.etapa_critica(), ("mexer", "aquecer"))

    def test_ingrediente_esquecido_aponta_o_dosar(self):
        ent = self.base()
        sem_fel = [e for e in ent if not (e.get("ing") == "fel_de_lobo")]
        f = self._defeitos(sem_fel)
        self.assertIn("faltou", f.codigos)
        self.assertEqual(f.etapa_critica(), "dosar")
        self.assertLessEqual(f.nota, 40.0)

    def test_ordem_trocada_se_diz(self):
        un, dois = R["itens"][0]["ingrediente"], R["itens"][1]["ingrediente"]
        ent = [{**e, "ing": dois if e.get("ing") == un else un if e.get("ing") == dois else e.get("ing")} if "ing" in e else e for e in self.base()]
        self.assertIn("ordem_trocada", self._defeitos(ent).codigos)

    def test_engarrafar_na_pressa_e_turvo(self):
        ent = self.base()
        ate = next(e for e in ent if e["tipo"] == "chama" and e["nivel"] == 0.0)
        cedo = [{**e, "t": round(ate["t"] + 0.5, 3)} if e["tipo"] == "engarrafar" else e for e in ent]
        f = self._defeitos(cedo)
        self.assertIn("sem_repouso", f.codigos)
        self.assertEqual(f.etapa_critica(), "descansar")

    def test_grosso_demais_aponta_o_moer(self):
        def curto(e):
            return {**e, "toques": e["toques"][:3]} if e["tipo"] == "moer" else e
        f = self._defeitos(com(self.base(), trocar=curto))
        self.assertIn("grosso", f.codigos)
        self.assertIn("moer", [d["etapa"] for d in f.defeitos])

    def test_dose_curta_ou_longa_aponta_o_dosar(self):
        def pela_metade(e):
            return {**e, "t": round(e["t0"] + (e["t"] - e["t0"]) / 2, 3)} if e["tipo"] == "despejar" and e["ing"] == "gordura_de_coelho" else e
        self.assertIn("dose_curta", self._defeitos(com(self.base(), trocar=pela_metade)).codigos)

    def test_nenhuma_nota_sai_de_zero_a_cem(self):
        rng = random.Random(11)
        for _ in range(40):
            q = type(MESTRE)("x", rng.uniform(0.15, 0.6), rng.uniform(0, 0.5), rng.random(), rng.random(), rng.random())
            f = avaliar(rodar(preparar(R, INGREDIENTES, q, random.Random(rng.random())))[0])
            self.assertTrue(0.0 <= f.nota <= 100.0 and all(0.0 <= v <= 1.0 for v in f.partes.values()))
            self.assertTrue(math.isfinite(f.valor))


if __name__ == "__main__":
    unittest.main()
