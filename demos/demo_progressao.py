"""Demo: árvore unificada, níveis e o híbrido que congela os pais. Uso: python3 demos/demo_progressao.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cardinal.arvore import ArvoreUnificada
from cardinal.classes import CLASSES_DE_MISSAO, CLASSES_INICIAIS, RegistroDeClasses
from cardinal.progressao import atributos, ganhar_xp, poder_de_classe, NIVEL_MAX, orcamento
from cardinal.raridade import RARIDADES

classes = RegistroDeClasses(CLASSES_INICIAIS + CLASSES_DE_MISSAO)
arv = ArvoreUnificada(classes)
print("Do tronco ao híbrido lendário:", " > ".join(arv.caminho("forjador_de_guerra_lendaria")))
print("\nOrçamento de atributos por raridade (nível 1 -> topo) e o que cada nível acrescenta:")
for r in RARIDADES:
    n = NIVEL_MAX[r]
    print(f"  {r:9s} níveis {n}: {orcamento(r, 1):6.1f} -> {orcamento(r, n):6.1f}  poder x{poder_de_classe(r, 1):.2f} -> x{poder_de_classe(r, n):.2f}")

p = classes.criar_personagem("grid", "guerreiro_normal", profissao_inicial="ferreiro_normal")
p.classes.update({"combate": "guerreiro_incomum", "profissao": "ferreiro_rara"})
print("\nEspecialista (guerreiro incomum + ferreiro raro):", atributos(classes, p))
p.registrar("abates_com_arma_propria", 40); p.registrar("habilidades_de_oficio_usadas", 20)
classes.avaliar(p, 1)
classes.aceitar_hibrido(p, classes.ofertas_de_hibrido(p)[0].id, 1, confirmou_sem_volta=True)       # nunca entra sozinho: é escolha do jogador
print("Entra no híbrido:", p.classes["legado"], "| atributos:", atributos(classes, p))
ganhar_xp(classes, p, "combate", 10_000)
print("Xp de combate depois do híbrido vai para o nó híbrido: níveis =", p.niveis)
