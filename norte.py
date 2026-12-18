"""O norte: o Cardinal olha o jogo como quem joga, à luz das nossas inspirações, e diz o que falta primeiro.

  python3 norte.py             como cada tipo de jogador está servido, e os cinco próximos passos
  python3 norte.py --tudo      todas as perguntas, uma por uma

Tudo o que ele conta sai do código do jogo, na hora. O que existe só na simulação, e ninguém encontra jogando, vale zero: é de propósito.
As metas são palpites para a primeira temporada, em cardinal/norte.py. Ele não muda nada: quem decide o rumo é o autor.
"""
import argparse
import re
from pathlib import Path

from cardinal import andar, bestiario, chamados, divida, guardiao, historia, informante, mapa, norte, servico, vestigios
from cardinal.caminhos import CAMINHOS
from cardinal.ferraria import RECEITAS
from cardinal.habilidades import HABILIDADES

NO_JOGO = ("campo_aberto", "dungeon")                       # onde se entra de verdade; as outras zonas só a simulação vê


def contar() -> dict[str, int]:
    rotas = set(re.findall(r'"/api/([\w/]+)"', Path(servico.__file__).read_text(encoding="utf-8")))
    tem = lambda r: any(x == r or x.startswith(r + "/") for x in rotas)
    bichos = {r.nativo for r in mapa.REGIOES["campo_aberto"]} | {m.id for z in NO_JOGO[1:] for m in bestiario.BESTIARIO if m.zona == z}
    achados = sum(v.zona in NO_JOGO for v in vestigios.VESTIGIOS) + len(informante.SABERES)
    return {
        "passos_da_jornada": len(historia.JORNADA),
        "bichos_em_jogo": len(bichos) + 2,                  # e os dois que não são bicho: o Cavaleiro e o Guardião
        "masmorras_em_jogo": sum(z in NO_JOGO for z in bestiario.ZONAS_DE_MASMORRA),
        "masmorras_para_um": sum(z in NO_JOGO for z in bestiario.ZONAS_DE_MASMORRA),      # hoje toda masmorra aceita uma pessoa só; se uma deixar de aceitar, sai daqui
        "caminhos": len(CAMINHOS),
        # curar e ferir juntos é ajudar, não combinar: aqui só vale a arte que muda o golpe de outra pessoa
        "combinacoes": sum(h.tecnica is not None and h.tecnica.efeito == "marca" for h in HABILIDADES.values()),
        "pessoas_no_assalto": guardiao.ASSALTO_MAX,
        "receitas": len(RECEITAS),
        "mercado_entre_pessoas": int(tem("mercado")),
        "oficios": 1,
        "coisas_a_descobrir": achados,
        "seres_unicos": int(hasattr(divida, "Encontro")),
        "canais_de_conversa": 3 if tem("conversa") else 0,
        "companhias": int(tem("companhia")),
        "gente_que_fala": 3,                                # a Mestra, Ória e a caravana
        "escolhas_com_preco": 3,                            # o golpe na capela, o bicho que foge, e a peça dada à corrente
        "pedidos_de_hoje": len(servico.CONTRATOS) + 1 + len(chamados.CHAMADOS),      # os contratos fixos, o que a vila pede e os chamados do campo
        "acontecimentos": 1,                                # a caravana; a maré e o estouro ainda só existem na simulação
        "mudancas_para_sempre": 2,                          # a dívida paga, e o Guardião
        "lugares_com_nome": len(mapa.REGIOES["campo_aberto"]) + len(mapa.LUGARES["campo_aberto"]) + len(andar.FORNALHAS),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tudo", action="store_true")
    a = ap.parse_args()
    respostas = norte.olhar(contar())
    notas = norte.por_pessoa(respostas)
    print("Como cada um está servido hoje (do que pergunta, quanto já tem resposta):\n")
    for p in sorted(norte.PESSOAS, key=lambda p: notas[p.id]):
        print(f"  {notas[p.id]:4.0%}  {'█' * round(20 * notas[p.id]):<20}  {p.quem}: {p.busca}")
    print("\nPor onde eu começaria:\n")
    for i, d in enumerate(norte.a_fazer(respostas), 1):
        print(f"  {i}. {d['faria'][0].upper() + d['faria'][1:]}.   (há {d['ha']}, bastariam {d['basta']})\n"
              f"     Para: {', '.join(d['quem'])}.\n     {d['inspiracao'].de_onde}: {d['inspiracao'].principio}")
    if a.tudo:
        print("\nTudo o que perguntei:\n")
        for r in respostas:
            print(f"  {r.parte:4.0%}  {r.pergunta.momento:<16} {r.pergunta.pergunta}   (há {r.ha}, bastariam {r.pergunta.basta})")


if __name__ == "__main__":
    main()
