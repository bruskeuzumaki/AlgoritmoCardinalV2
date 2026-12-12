# Algoritmo Cardinal: resumo do mundo (revisão de 12/12/2026)

Números de 3 mundos simulados (sementes 3, 7 e 11), 360 dias, 60 jogadores sintéticos. Rodar: `python3 revisao.py 3 7 11`.
Tudo é calibração provisória: não existe cliente de VR e os jogadores são simulados.

## O que existe
- **Cardinal:** só SUGERE regras; o Admin aprova. Só enxerga o catálogo e telemetria pseudonimizada, sem estatísticas de jogadores. Uma Constituição imutável limita o que ele pode propor (6 propostas aprovadas na semente 7).
- **Guilda:** missões nascem de necessidades do mundo. Chamado emergencial para o Estouro da Dungeon.
- **Classes:** normal, incomum, rara, épica e lendária, desbloqueadas por condições secretas ou por missões secretas solo (barão e livro lendário, entregar ou roubar). Roubar gera desavença e o Cardinal sempre constrói um caminho de reparação.
- **Níveis e atributos:** orçamento por raridade, topo de cada raridade abaixo do nível 1 da seguinte; teto de 450. Sorte fica fora dos atributos e só ela define a qualidade do saque.
- **Híbrido:** escolha explícita e sem volta; fusão total no nó lendário (680 contra 680 de duas lendárias em paralelo).
- **Forja e mercado:** forja por gestos validada no servidor, oficinas, mercado entre jogadores (imposto 5%, 14 dias).
- **Combate por gestos:** registro de ações reproduzido no servidor, com limites anti-trapaça.
- **Anti power-leveling:** XP cai contra monstros fracos, só participa quem causou dano, saque só para quem participou.
- **Zonas:** campo aberto, masmorra, Ruínas Antigas (patamar 1,5), Abismo da Forja (patamar 2,0).
- **Estouro da Dungeon:** masmorra lotada e sem conquista transborda sobre os campos; contido por chefe abatido ou horda abaixo de 50%.
- **Mutação dos chefes:** condições secretas, até nível 2, desfeita ao derrotar o chefe.
- **Rumores sem números, registro de feitos e títulos cosméticos** (sem bônus; nome público só com consentimento; dá para ocultar depois).
- **Dificuldade por faixa de poder:** o motor facilita só a faixa que falha.

## Números da revisão
| Medida | Semente 3 | Semente 7 | Semente 11 |
|---|---|---|---|
| Expedições campo / masmorra / ruínas / abismo | 2659 / 277 / 21 / 14 | 2568 / 218 / 55 / 57 | 2541 / 237 / 40 / 11 |
| Mortes por expedição, campo | 30% | 38% | 35% |
| Mortes por expedição, masmorra | 56% | 37% | 35% |
| Classes (normal/incomum/rara/épica/lendária) | 10/54/6/1/0 | 20/34/9/9/0 | 20/34/8/7/0 |
| Nível médio / máximo | 2,1 / 4 | 2,0 / 4 | 2,1 / 4 |
| Missões secretas concluídas (entregar/roubar) | 6 (5/1) | 17 (13/4) | 10 (5/5) |
| Estouros / mutações / feitos | 6 / 6 / 2 | 3 / 4 / 0 | 4 / 5 / 2 |
| Híbridos aceitos | 0 | 0 | 0 |

## Problemas que a revisão achou (em ordem de importância)
1. **Mortalidade alta na caça comum:** 30 a 38% das saídas ao campo terminam em derrota. Falta definir o que a derrota custa; hoje só conta como morte.
2. **Progressão lenta:** nível médio 2 e ninguém chega à lendária em 360 dias; híbrido, nunca. O topo do jogo quase não é exercitado, então não foi testado de verdade.
3. **Zonas de elite vazias:** poucos jogadores chegam lá, então chefes mutam sem desafio e os estouros se dissipam sozinhos (poucos chamados são atendidos).
4. **Saque não vendido:** 41 a 79 itens por mundo ficam sem venda por limite de orçamento diário da Guilda.
5. Dependências de semente: dois testes de missões dependem da trajetória da semente 11.

## Decisões em aberto
- Custo da derrota (perda de moedas, durabilidade ou tempo de recuperação).
- Acelerar a curva de XP ou ampliar o tempo simulado para exercitar épica e lendária.
- Convite da Guilda a reconhecidos primeiro: manter ou igualar para todos.
- Teto de portadores de cada classe lendária por projeção de 10 anos.
