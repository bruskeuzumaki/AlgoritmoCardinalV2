"""Ensaio da produção em série, sem tela: faz um óleo ao vivo, põe um lote na fila, passa os dias do mundo e retira.
Uso:  python3 -m estudos.ensaio_serie
Roda no próprio computador, com um mundo de teste (não mexe no seu personagem nem no servidor ligado)."""
from cardinal.servico import Servico
from testes.test_alquimia_servico import com_ingredientes, novo, preparar_ao_vivo


def main():
    s, relogio, token = novo()
    print("1. Um jogador novo ganha ingredientes e faz um óleo ao vivo (gestos simulados de um mestre).")
    com_ingredientes(s, token)
    fim = s.concluir_alquimia(preparar_ao_vivo(s, relogio, token), token)
    print(f"   frasco: {fim['qualidade']}, nota {fim['nota']}, raridade {fim['raridade']}; a Guilda pagaria {fim['venda']} moedas")
    fila = s.fila_de_producao(token)
    r = fila["receitas"][0]
    print(f"2. A receita abriu a fila: aberta={r['aberta']}, provada={r['provada']}, vagas={fila['vagas']}")

    s.visitantes[token].frascos.clear()
    com_ingredientes(s, token, 5)
    q = s.iniciar_lote(token, "oleo_de_lamina", 5)
    lote = q["fila"][0]
    print(f"3. Lote de 5 posto na fila: {lote['pecas']} peças, {lote['prontas']} prontas, faltam {lote['falta_dias']} dia(s)")
    print(f"   mochila de ingredientes agora: {len(s.visitantes[token].inventario)} (o material saiu)")

    for dia in range(1, 6):
        s.ciclo.dia += 1
        lote = s.fila_de_producao(token)["fila"][0]
        print(f"4. Dia {dia} depois: {lote['prontas']} prontas, faltam {lote['falta_dias']}")

    saida = s.retirar_lote(token, 0)
    print(f"5. Retirada: {saida['retirados']} frascos, raridades {saida['raridades']}")
    print(f"   frascos na mochila: {len(saida['jogador']['frascos'])}")


if __name__ == "__main__":
    main()
