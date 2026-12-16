"""Demo: o barão pede o tomo; o jogador entrega ou rouba; o mundo se ajusta, sem beco sem saída.
Uso: python3 demos/demo_missoes_secretas.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import random
from cardinal.catalogo import Catalogo
from cardinal.classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, RegistroDeClasses
from cardinal.conteudo import carregar_conteudo_secreto
from cardinal.desavencas import PlanejadorDeCaminhos, RegistroDeDesavencas
from cardinal.missoes_secretas import MISSOES_INICIAIS, RegistroDeMissoes

cat = Catalogo(); carregar_conteudo_secreto(cat)
classes = RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)
missoes = RegistroDeMissoes(MISSOES_INICIAIS, classes)
des = RegistroDeDesavencas(PlanejadorDeCaminhos(cat.somente_leitura(), random.Random(4)))

p = classes.criar_personagem("grid", "guerreiro_normal", profissao_inicial="ferreiro_normal")
for k, v in (("forjou_q_mestre", 45), ("forjou_r_rara", 4), ("forjou_q_boa", 80)):
    p.registrar(k, v)
(inst,) = [i for i in missoes.convites(p, 100) if i.missao_id == "o_tomo_do_barao"]
print("Convite:", missoes.definicao_publica(inst)["texto"])
missoes.aceitar(inst, 100)
while inst.estado == "ativa":
    missoes.passo(inst, lambda e, i: True, 101)
d = missoes.decidir(inst, "roubar", p, 140)
print(f"Decisão: roubar. Classe agora: {p.classes['profissao']} (teto de forja: {classes.teto_de_forja(p)})")
print("Alerta aos designers:", missoes.alertas)
caso = des.abrir("grid", inst.solicitante, "obra_tomada", d.desavenca_gravidade, 140)
print(f"Desavença com {caso.caso.parte}, gravidade {caso.caso.gravidade}. Cardinal vê: {vars(caso.caso)}")
c = des.propor(caso, saldo=0, dia=140)
print(f"Sem moedas, o plano é '{c.tipo}': {[e['texto'] for e in c.etapas]} (prazo {c.prazo_dias} dias)")
c = des.falhou(caso, "prazo_vencido", 0, 170)
print(f"Prazo vencido? Replaneja: '{c.tipo}', prazo {c.prazo_dias} dias, perigo {[e.get('perigo') for e in c.etapas]}")
