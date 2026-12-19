"""Ensaio do ferro, sem tela: bate num veio até secá-lo, espera os dias, faz uma faca ao vivo, põe um lote de facas na fila e retira.
Uso:  python3 -m estudos.ensaio_ferro
Roda no próprio computador, com um mundo de teste (não mexe no seu personagem nem no servidor ligado)."""
from cardinal import andar, minerio
from cardinal.servico import ErroDoServico
from testes.test_divida import Jogo
from testes.test_forja_ao_vivo import _ferreiro


def main():
    g = Jogo()
    t, zid, v = g.novo("ferreiro")
    s = g.s
    veio = next(x for x in andar.VEIOS if x.id == "vigia")
    print(f"1. Vou até o {veio.nome}. Ele está {minerio.nivel(s.ciclo.mundo.veios, veio.id, s.ciclo.dia)}.")
    g.por(v, veio.pos)
    golpes = 0
    while True:
        g.r.t += minerio.ESPERA_ENTRE_GOLPES + 0.1
        try:
            s.extrair_veio(t, zid)
        except ErroDoServico as e:
            print(f"   depois de {golpes} golpes: «{e}»")
            break
        golpes += 1
    ferro = [x for x in v.inventario if x[0] == "ferro_bruto"]
    print(f"   mochila: {len(ferro)} de ferro bruto ({sum(r != 'normal' for _, r in ferro)} melhores). O veio agora está {minerio.nivel(s.ciclo.mundo.veios, veio.id, s.ciclo.dia)}.")
    s.ciclo.dia += 2
    print(f"2. Dois dias do mundo depois, o veio está {minerio.nivel(s.ciclo.mundo.veios, veio.id, s.ciclo.dia)}: o ferro volta, devagar.")

    print("3. Faço uma faca à mão (a prova que abre o lote).")
    _ferreiro(s, g.r, t, receita="faca", material="aco")
    custo = minerio.custo("faca")
    pecas = len(ferro) // custo
    print(f"4. Cada faca gasta {custo} de ferro: com {len(ferro)} dá para {pecas}.")
    q = s.iniciar_lote(t, "faca", pecas)
    print(f"   lote posto: {q['fila'][0]['pecas']} peças, faltam {q['fila'][0]['falta_dias']} dia(s). Ferro na mochila: {sum(x[0] == 'ferro_bruto' for x in v.inventario)}")
    s.ciclo.dia += pecas
    antes = len(v.obras)
    r = s.retirar_lote(t, 0)
    print(f"5. Retirada: {r['retirados']} facas, raridades {r['raridades']}. Obras novas: {len(v.obras) - antes}.")


if __name__ == "__main__":
    main()
