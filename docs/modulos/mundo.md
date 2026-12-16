# Mundo

A vila, as facções, os territórios, as criaturas e os eventos grandes.

## Regras

1. Monstro é recurso finito: caçar demais esvazia a região.
2. Há aviso antes de todo efeito ruim: rumor primeiro, mudança depois.
3. Nenhuma falha de uma pessoa só muda o mundo; contam falhas coletivas.
4. Toda espiral tem contrapeso, e os estados ruins terminam sozinhos.
5. Quem está começando não encontra o que não pode vencer.
6. Maré, estouro e mutação só enxergam contagens, nunca jogadores.

7. Juramento desfeito muda o mundo uma vez, para sempre (`mundo.juramentos_desfeitos`). Quem chega depois vive a lembrança, sem mudar nada.
8. Encontro secreto fecha sempre a conta: nenhum fim deixa o personagem preso ou marcado para sempre.

## Como acrescentar

- Criatura nova: `bestiario.py`, nome e história do material em `historia.py`, modelo no cliente.
- Zona nova: território, mapa de terreno gerado da cena (`gerar_cena.py --caminhos`) e pontos de origem livres.
- Encontro de uma pessoa só: `divida.py` é o modelo; criatura com `dono` não existe para os outros.
- Evento novo: rode um estudo de 360 dias em duas sementes antes e depois.

## O que falta

- Só o Campo Aberto e a masmorra do Rei Golem existem como lugar; as outras zonas são simulação.
