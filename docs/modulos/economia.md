# Economia

A Guilda, o mercado entre jogadores e os imóveis.

## Regras

1. Pedido nasce de necessidade real do mundo.
2. Toda fonte de moeda nova vem com um lugar para gastar.
3. Preço no mercado fica entre 0,5 e 4 vezes a referência, com 5% de imposto que sai do mundo.
4. Ninguém compra a própria obra.
5. Imóvel dá conforto, nunca poder, e não é tomado por atraso.
6. Aceitar um pedido do mundo o reserva; abandonar devolve.
7. Quem joga gasta nos mesmos lugares, e pelas mesmas contas, que os aventureiros simulados: conserto (`obras.conserto`) e casebre (`casebre.py`). Preço novo entra na Constituição, para valer nos dois lados.
8. A manutenção da casa só é cobrada de quem está no mundo quando o dia vira. Ninguém volta de férias devendo.
10. A casa de leilões (`leilao.py`) é onde as peças dos jogadores e o lote da Guilda trocam de mão. O lance mínimo é o valor de referência da peça (receita, nota, raridade, desgaste); quem vende não escolhe preço, só a duração (2, 6 ou 14 dias do mundo) e se aceita "compre já". O preço fixo é o valor mais um ágio de 15% (normal) a 35% (lendária) e é o teto de todo lote, com ou sem "compre já": nenhum lance chega a ele (com compre já ligado, o lance a partir dele vira compra), então ninguém paga 600 milhões por uma faca. Cada lance sobe no mínimo 5%; quem é coberto recebe as moedas na hora. O imposto de 5% sai de quem vende e sai do mundo. Sem lance, a peça volta inteira ao dono. Quem está fora recebe moedas e peças numa caixa guardada no mundo, ao voltar. Só o autor leiloa a peça de assinatura; lâmina com núcleo ou palavras é decisão do dono; a lembrança do Cavaleiro e a peça de lote nunca se leiloam entre jogadores (a de lote só vai à Guilda: sem isso, quem a comprasse da Guilda por pouco a releiloaria pelo valor cheio). A Guilda revende o lote só no preço fixo (o custo do ferro mais a margem da Guilda), sem imposto e sem prazo, não revende peça trincada, e com 80 peças em estoque a mais velha sai para dar lugar à nova (a venda do lote nunca trava). Lance, compra, cancelamento e liquidação gravam personagens e mundo juntos; peça que o mundo não conhece mais (mundo refeito, foto mais velha) volta a quem a pôs, e lote torto lido do disco devolve a peça e o lance. A aparência mostrada no lote não traz a nascença da peça. Motivo: o lote dá quantidade e o jogador dá assinatura, e os dois se encontram no mesmo lugar sem que o lote derrube o valor da peça feita à mão; o teto no preço fixo impede inflar e lavar moedas entre contas. Todos os números são provisórios. O mercado simulado (`mercado.py`) segue como é para o mundo simulado e ainda não foi unificado ao leilão. Preço de tabela para lâmina com história fica para depois.
9. Bolsa cheia nunca some com o que já estava nela. A presa nova fica no chão ou toma o lugar da mais comum.

## Como acrescentar

- Mexeu em preço ou recompensa? Rode `estudos/estudo_economia.py` antes e depois e anote os números em [SIMULACAO](../SIMULACAO.md).

## O que falta

- Para quem joga, só o casebre está à venda (`casebre.ABERTOS`). Casa, mansão e solar esperam ter um lugar no mundo.
- A concentração de moedas segue alta nas simulações longas.
