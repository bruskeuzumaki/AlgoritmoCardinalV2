"""O vocabulário que o autor aprovou na revisão geral dos textos (01/01/2027): cada coisa tem um nome só para quem joga."""
import json
import pathlib
import re
import unittest

from cardinal import historia, servico
from cardinal.habilidades import HABILIDADES

RAIZ = pathlib.Path(__file__).resolve().parents[1]
UNREAL = RAIZ / "cliente-unreal" / "Source" / "Cardinal"


def na_tela() -> list[tuple[str, str]]:
    return [(a.name, s) for a in sorted(UNREAL.glob("*.cpp")) for s in re.findall(r'TEXT\("((?:[^"\\]|\\.)*)"\)', a.read_text(encoding="utf-8")) if " " in s]


class TestVocabulario(unittest.TestCase):
    def test_a_tela_nao_volta_aos_nomes_velhos(self):
        velhos = r"ao vivo|UM CHAMADO|CHAMADO CUMPRIDO|[Cc]hamar a jornada|seu caminho|todo caminho|Dungeon|reanimar |[Pp]render na sua arma"
        self.assertEqual([x for x in na_tela() if re.search(velhos, x[1])], [])

    def test_a_tarefa_fala_em_classe_e_em_deposito(self):
        for t in (*historia.FAZER, *historia.LA_DENTRO, *historia.FALTA_NIVEL.values()):
            self.assertNotRegex(t, r"caminho|[Mm]asmorra|Dungeon|capataz")
        self.assertEqual(servico.NOMES["dungeon"], "Depósito do Rei Golem")

    def test_o_ferreiro_velho_desceu_e_ninguem_o_ve_na_vila(self):
        for nome, valor in vars(historia).items():
            if nome.isupper():
                self.assertNotRegex(json.dumps(valor, ensure_ascii=False, default=str), r"[Ff]erreiro da vila|O ferreiro (faz|descarregou)|Aldric", nome)

    def test_o_desgaste_serve_a_toda_arma(self):
        for t in (*historia.LAMINA_GASTA.values(), historia.LAMINA_CAIU, historia.DANO_VEM["desgaste"]):
            self.assertNotRegex(t, r"\b[Ff]io\b|lâmina")

    def test_mundo_antigo_nao_mostra_o_nome_do_ferreiro(self):
        self.assertEqual(servico._sem_aldric("Ferreiro Aldric paga bem por ferro"), "Oficina da Vila paga bem por ferro")

    def test_o_jogo_reconhece_os_mesmos_motivos_tecnicos_que_o_servidor(self):
        zona = (UNREAL / "Zona.cpp").read_text(encoding="utf-8")
        trecho = zona[zona.index("::SemMotivoTecnico"):zona.index("::FraseDaJanela(const")]
        for marca in servico.MOTIVO_TECNICO.pattern.split("|"):
            self.assertIn(f'TEXT("{marca}")', trecho)

    def test_habilidade_nao_se_chama_arte_para_quem_joga(self):
        for h in HABILIDADES.values():
            self.assertNotRegex(h.texto or "", r"\b[Aa]rtes?\b")


if __name__ == "__main__":
    unittest.main()
