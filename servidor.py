"""Sobe o mundo do Algoritmo Cardinal com o cliente jogável.

Uso:  python3 servidor.py [--porta 8765] [--dias 90] [--semente 3] [--dia-em 8] [--banco ARQUIVO] [--sem-banco]
Depois abra http://127.0.0.1:8765 no navegador (Chrome ou Edge, para a voz), ou dê Play no Unreal.

Há dois tipos de mundo:
  de teste (o normal)   em dados/cardinal.db. O tempo corre depressa e, se algo der errado, ele é simulado de novo.
  --oficial             em dados/veldrava.db. O histórico nunca é jogado fora: se o mundo não puder ser aberto, o
                        servidor não sobe e nada é alterado. Um dia do mundo dura uma hora, salvo se você disser outra coisa.

`--dia-em S`: um dia do mundo a cada S segundos (0 = o mundo fica parado).
`--copias`: lista as cópias de segurança. `--restaurar N`: volta o mundo para a cópia N (o atual também vira cópia).
`--sem-banco` não salva nada.
`--guardiao FASE` (1, 2 ou 3): no mundo de teste, acorda o Guardião da pedreira sem passar pela preparação.
`--gente N`: junto com o de cima, fixa a luta na medida de N pessoas, até menos de dez. Sem isso, ela segue quem descer, de 10 a 40.
"""
import argparse
import os
import subprocess
import sys
import time

from cardinal.jornada import PASSOS
from cardinal.persistencia import Banco, ErroDoMundo
from cardinal.servico import Servico, criar_servidor

ap = argparse.ArgumentParser()
ap.add_argument("--host", default="127.0.0.1")
ap.add_argument("--porta", type=int, default=8765)
ap.add_argument("--dias", type=int, default=90, help="dias simulados antes de abrir um mundo novo")
ap.add_argument("--semente", type=int, default=3)
ap.add_argument("--dia-em", type=float, default=None, help="segundos por dia do mundo (teste: 8; oficial: 3600)")
ap.add_argument("--divida-em", type=int, default=None, metavar="DIAS", help="só para testar a história: quantos dias do mundo dura um ano")
ap.add_argument("--guardiao", type=int, default=None, choices=(1, 2, 3), metavar="FASE", help="só para testar a luta da pedreira: acorda o Guardião já nesta fase")
ap.add_argument("--gente", type=int, default=0, metavar="N", help="com --guardiao: fixar a luta na medida de N pessoas (sem isto, ela segue quem descer, de 10 a 40)")
ap.add_argument("--aprendiz", type=int, default=1, choices=range(1, 9), metavar="NIVEL", help="só para testar: em que nível acorda quem é criado agora (no 8 já se escolhe a classe)")
ap.add_argument("--passo", default="", metavar="PASSO", help="só para testar: em que passo da jornada acorda quem é criado agora, ex.: cinzal")
ap.add_argument("--mochila", action="store_true", help="só para testar a forja: quem é criado agora acorda com os três metais e o Couro da Loba na mochila")
ap.add_argument("--normal", default=None, metavar="CLASSE:NIVEL", help="só para testar: quem é criado agora já acorda no degrau Normal desta classe, neste nível (1 a 8), ex.: guerreiro:7")
ap.add_argument("--leiloeiros", type=int, default=10, metavar="N", help="quantos aventureiros simulados vendem e compram na casa de leilões (0: nenhum). Só vale para mundo novo: um mundo já salvo mantém os leiloeiros que tem")
ap.add_argument("--deposito-facil", action="store_true", help="só para testar: os bichos do Depósito nascem com um décimo da vida, para ver o final sem depender da luta")
ap.add_argument("--risca-facil", action="store_true", help="só para testar: o Risca-Chão com pouca vida e mão leve, para ver a luta toda; o risco no chão continua letal")
ap.add_argument("--risca-muda", type=float, default=None, metavar="SEGUNDOS", help="só para testar: de quanto em quanto tempo o Risca-Chão muda de lugar")
ap.add_argument("--risca-perto", action="store_true", help="só para testar: quem entra no campo aparece a poucos passos do descampado do Risca-Chão")
ap.add_argument("--dupla", action="store_true", help="para testar: Mécia e Soeiro esperam na porta do Depósito, prontos para descer com quem já escolheu a classe")
ap.add_argument("--oficial", action="store_true", help="o mundo que não pode perder a história")
ap.add_argument("--banco", default=None, help="arquivo SQLite onde personagens e mundo são salvos")
ap.add_argument("--sem-banco", action="store_true", help="não salvar nada (tudo some ao fechar)")
ap.add_argument("--copias", action="store_true", help="listar as cópias de segurança e sair")
ap.add_argument("--restaurar", type=int, metavar="N", help="voltar o mundo para a cópia N e sair")
a = ap.parse_args()
if a.oficial and a.divida_em is not None:
    ap.error("no mundo oficial um ano é um ano")
if a.oficial and a.guardiao is not None:
    ap.error("no mundo oficial ninguém acorda o Guardião por comando")
if a.oficial and a.normal:
    ap.error("no mundo oficial todos começam do começo")
if a.oficial and a.aprendiz > 1:
    ap.error("no mundo oficial todos começam do começo")
if a.oficial and a.passo:
    ap.error("no mundo oficial todos começam do começo")
if a.oficial and a.dupla:
    ap.error("no mundo oficial não há companheiros simulados")
if a.oficial and (a.mochila or a.deposito_facil or a.risca_facil or a.risca_perto or a.risca_muda is not None):
    ap.error("no mundo oficial todos começam do começo")
if a.passo and a.passo not in PASSOS:
    ap.error("--passo pede um destes: " + ", ".join(PASSOS))
if a.oficial and a.sem_banco:
    ap.error("um mundo oficial precisa de banco")
caminho = a.banco or ("dados/veldrava.db" if a.oficial else "dados/cardinal.db")
if a.oficial and a.banco and os.path.exists(caminho) and not Banco(caminho).oficial:
    ap.error(f"{caminho} é um mundo de teste; use outro arquivo para o oficial")
if (a.copias or a.restaurar is not None) and not os.path.exists(caminho):
    ap.error(f"não existe {caminho}")
banco = None if a.sem_banco else Banco(caminho)
if banco and a.oficial:
    banco.tornar_oficial()
oficial = bool(banco and banco.oficial)
try:
    if banco and a.restaurar is not None:
        print(f"Mundo de volta ao dia {banco.restaurar(a.restaurar)}. O que estava no lugar virou cópia.")
        sys.exit(0)
    if banco and a.copias:
        for c in banco.copias():
            print(f"{c['id']:4d}  dia {c['dia']:<6d} {time.strftime('%d/%m/%Y %H:%M', time.localtime(c['salvo_em']))}  "
                  f"{c['motivo']:<12s} {c['tamanho'] // 1024} KB")
        sys.exit(0)
    if banco:
        print(f"Banco: {caminho} ({'OFICIAL' if oficial else 'teste'}, {banco.quantos_personagens()} personagens salvos)")
    s = Servico(semente=a.semente, dias=a.dias, banco=banco, leiloeiros=a.leiloeiros, **({"ano_da_divida": a.divida_em} if a.divida_em else {}))
except ErroDoMundo as e:
    print(f"\nO mundo oficial não abriu, e nada foi alterado.\nMotivo: {e}\n"
          "Volte à versão anterior do código, ou veja as cópias com --copias.")
    sys.exit(1)
print(f"Mundo: {s.situacao_do_mundo}")
s.nivel_de_teste, s.passo_de_teste, s.mochila_de_teste = a.aprendiz, a.passo, a.mochila
s.deposito_de_teste = a.deposito_facil
s.risca_facil, s.risca_perto = a.risca_facil, a.risca_perto
if a.risca_muda is not None and not (s.banco is not None and s.banco.oficial):
    s.paradeiro.cada, s.paradeiro.muda_em = a.risca_muda, s.relogio() + a.risca_muda
if a.normal:
    try:
        classe, nivel = a.normal.split(":")
        s.normal_de_teste = (classe, int(nivel))
        s.conferir_normal_de_teste()
    except (ValueError, KeyError):
        ap.error("--normal pede CLASSE:NIVEL, com a classe guerreiro, guardiao, mago, cacador ou sacerdotisa e o nível de 1 a 8")
if a.guardiao is not None:
    s.acordar_guardiao(a.guardiao, a.gente)
    print(f"Teste: o Guardião da pedreira está acordado, na fase {a.guardiao}, " + (f"na medida de {a.gente}." if a.gente else "na medida de quem descer, de 10 a 40."))
dia_em = a.dia_em if a.dia_em is not None else (3600.0 if oficial else 8.0)
if dia_em > 0:
    s.iniciar_relogio(dia_em)
s.iniciar_salvamento()
srv = criar_servidor(s, a.host, a.porta)
print(f"Mundo no dia {s.ciclo.dia}. Abra http://{a.host}:{a.porta}  (Ctrl+C para sair)")
da_porta = None
if a.dupla and not oficial:
    daqui = "127.0.0.1" if a.host in ("", "0.0.0.0", "::") else a.host
    da_porta = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "companheiro.py"), "--dupla", "--com-o-servidor",
                                 "--servidor", f"http://{daqui}:{srv.server_address[1]}"], stdin=subprocess.PIPE)
    print("Mécia e Soeiro estão a caminho da porta do Depósito.")
try:
    srv.serve_forever()
except KeyboardInterrupt:
    pass
finally:
    if da_porta is not None:
        da_porta.terminate()
    s.parar()
    srv.server_close()
    if banco:
        r = s.salvar(com_mundo=True)
        print(f"Salvo: mundo no dia {s.ciclo.dia}, {r['personagens']} personagem(ns) atualizados.")
        banco.fechar()
