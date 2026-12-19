"""O conselho: o que o Cardinal propõe sobre os campos de caça, e a sua decisão.

  python3 conselho.py                  o que espera a sua decisão e como foram as decisões passadas
  python3 conselho.py aprovar 3        passa a valer (com o servidor ligado, em poucos segundos)
  python3 conselho.py rejeitar 3
  python3 conselho.py desfazer 3       volta ao que era antes da proposta 3
  python3 conselho.py --treino         o que ele diria lendo só os companheiros de teste; não guarda nem muda nada

Com --oficial, fala do mundo oficial. Sem isso, do mundo de teste. Pode ser usado com o servidor ligado.
O Cardinal só opina sobre dificuldade e quantidade de criaturas, só lê gente que aceitou as contagens, e nunca aplica nada sozinho.
"""
import argparse
import datetime
import os
import sys

from cardinal import conselho as cs
from cardinal import estrada, observatorio
from cardinal.bestiario import PLURAL
from cardinal.caminhos import CAMINHOS
from cardinal.admin import ErroDeGovernanca
from cardinal.persistencia import Banco

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("acao", nargs="?", choices=("ver", "aprovar", "rejeitar", "desfazer"), default="ver")
ap.add_argument("numero", nargs="?", type=int)
ap.add_argument("nota", nargs="?", default="")
ap.add_argument("--treino", action="store_true")
ap.add_argument("--oficial", action="store_true")
ap.add_argument("--banco", default=None)
a = ap.parse_args()
caminho = a.banco or ("dados/veldrava.db" if a.oficial else "dados/cardinal.db")
if not os.path.exists(caminho):
    ap.error(f"não existe {caminho}: ligue o servidor uma vez antes")
if a.acao != "ver" and (a.numero is None or a.treino):
    ap.error("diga o número da proposta, sem --treino")
banco, hoje = Banco(caminho), datetime.date.today()
NOMES = {"dificuldade": "dificuldade", "criaturas": "criaturas"}


def por_cento(x):
    return f"{x:.0%}"


def mostrar(p):
    d = p.diffs[0]
    print(f"\n  nº {p.id}   {p.motivo}" if p.id else f"\n  {p.motivo}")
    print(f"        {NOMES[d['caminho'][0]]}: {d['de']} -> {d['para']}   (risco {p.risco})")
    if "taxa_de_queda" in p.simulacao:
        print(f"        hoje cai-se em {por_cento(p.evidencia['taxa_de_queda'])} das lutas; o palpite é {por_cento(p.simulacao['taxa_de_queda'])}, com pouca certeza")       # proposta de antes de 18/12/2026
    elif p.evidencia.get("taxa_de_queda") is not None:
        a, b = p.evidencia["ic95_queda"]
        if "queda_depois" in p.simulacao:
            x, y = p.simulacao["faixa"]
            print(f"        sozinho, cai-se em {por_cento(p.evidencia['taxa_de_queda'])} das lutas (entre {por_cento(a)} e {por_cento(b)}). Previsão dele: passar a {por_cento(p.simulacao['queda_depois'])}, entre {por_cento(x)} e {por_cento(y)}. Aprendeu em lutas de mentira: confira.")
        else:
            print(f"        sozinho, cai-se em {por_cento(p.evidencia['taxa_de_queda'])} das lutas (entre {por_cento(a)} e {por_cento(b)}). Espera-se {p.simulacao['metodo'].removeprefix('só a direção: ')}")


def avisar(c, origem=observatorio.GENTE):
    """Não é proposta: classe só o autor muda. É para ele saber."""
    achados = c.avisos(c._recentes(linhas, hoje), origem)
    if achados:
        print("\nSobre os caminhos, para você saber (quem muda classe é você)")
    for x in achados:
        qual, _, degrau = x["caminho"].partition(".")
        nome = (CAMINHOS[qual].nome if qual in CAMINHOS else qual) + (f" {estrada.NOME_DO_DEGRAU.get(degrau, degrau)}" if degrau else "")
        print(f"  {nome}, sozinho contra {PLURAL.get(x['bicho'], x['bicho'])}: cai em {por_cento(x['queda'])} de {x['lutas']} lutas. Os outros caminhos, em {por_cento(x['dos_outros'])}.")


def decidir(guardado):
    c = cs.Conselho(guardado)
    faz = {"aprovar": c.admin.aprovar, "rejeitar": c.admin.rejeitar, "desfazer": c.admin.reverter}[a.acao]
    p = faz(a.numero, cs.AUTOR, cs.dia_de(hoje), a.nota)
    print(f"Proposta {p.id}: {p.estado}. {p.nota}".rstrip())
    return c.para_guardar()


try:
    linhas = banco.observacoes(3 * cs.JANELA)
    if a.acao != "ver":
        banco.mudar_conselho(decidir)
    elif a.treino:
        ditas = cs.Conselho(banco.conselho()[1]).opinar(linhas, hoje, observatorio.TESTE)
        print("Ensaio: o que eu diria se os companheiros de teste fossem gente. Nada disto vira proposta.")
        for p in ditas:
            mostrar(p)
        if not ditas:
            print("\n  Nada a propor: falta amostra, ou está tudo dentro do esperado.")
        avisar(cs.Conselho(banco.conselho()[1]), observatorio.TESTE)
    else:
        def analisar(guardado):
            c = cs.Conselho(guardado)
            antes = len(c.julgadas)
            return c.para_guardar() if c.analisar(linhas, hoje) or len(c.julgadas) > antes else None
        banco.mudar_conselho(analisar)
        c = cs.Conselho(banco.conselho()[1])
        esperam = c.admin.pendentes()
        print(f"{len(esperam)} proposta(s) esperando você." if esperam else "Nenhuma proposta esperando. O Cardinal só fala quando os números sustentam.")
        for p in esperam:
            mostrar(p)
        avisar(c)
        feitas = [p for p in c.admin.propostas.values() if p.estado != "pendente"]
        if feitas:
            print("\nJá decididas")
        for p in feitas[-10:]:
            d = p.diffs[0]
            print(f"  nº {p.id}   {cs.CAMPOS[p.alvo_chave.split(':')[1]].nome}, {NOMES[d['caminho'][0]]} {d['de']} -> {d['para']}: {p.estado}")
            if p.versao_aplicada:
                m = c.medir_depois(p, linhas, hoje)
                print(f"        {m['medida']}: antes {m['antes'] if m['antes'] is not None else '?'}, depois {m['depois'] if m['depois'] is not None else '?'}. {m['veredito'].capitalize()}."
                      + (f" Ele previa {por_cento(m['previsto'])}: {'dentro' if m['dentro_da_faixa'] else 'fora'} da faixa." if "previsto" in m else ""))
        k = c.placar()
        print(f"\nO placar dele: {k['certas']} acerto(s) em {k['medidas']} mudança(s) medida(s) no mundo. O combinado é {cs.ACERTOS} em {cs.PROVA}."
              + (" Chegou lá: é hora de conversar sobre dar a ele mais confiança." if k["passou"] else ""))
        print("\nOs campos agora")
        for rid, r in cs.CAMPOS.items():
            x = c.campo(rid)
            print(f"  {r.nome:22s} dificuldade {x['dificuldade']:.2f}   {x['criaturas']} criaturas")
except KeyError:
    print(f"Não existe a proposta {a.numero}.")
    sys.exit(1)
except ErroDeGovernanca as e:
    print(f"Não deu: {e}.")
    sys.exit(1)
finally:
    banco.fechar()
