# Simulações do mundo: números e leituras

> Diário das simulações longas, em ordem: as primeiras seções são mais antigas, e as atualizações mais abaixo valem
> sobre elas. Os jogadores são sintéticos. Regras em [NUCLEO](NUCLEO.md).

Números de 3 mundos simulados (sementes 3, 7 e 11), 360 dias, 60 jogadores sintéticos. Rodar: `python3 estudos/revisao.py 3 7 11`.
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

## Atualização: decisões e simulações longas
- **Derrota custa durabilidade da arma** (15% por derrota, bônus da arma nunca abaixo de 40%, conserto com moedas que saem do mundo).
- **Convite da Guilda igual para todos;** título só cosmético e reação de NPC.
- **10 anos, 3 mundos** (`python3 estudos/revisao_longa.py 10 <sementes>`): nível médio de 2 para ~4,4–5; mortes no campo de ~40% para <10% no fim; híbridos 8 a 10 por mundo a partir do 2º/3º ano; épica chega a 40–50 dos 60 jogadores no 3º ano; lendária quase nunca (0, 0 e 2 em 10 anos). Gasto acumulado em conserto sobe até ~80 mil no mundo mais ativo.
- **Problema novo:** a épica virou o patamar de quase todos e a lendária fica longe demais.

## Estudo: e se muitos jogadores tiverem a lendária de combate?
`python3 estudos/estudo_lendarios.py 720 <semente> 0 0.05 0.15 0.30` (2 sementes, 2 anos, 60 jogadores; a coorte lendária não perde a classe por morte, para medir o efeito no mundo).
| Fração lendária | Mortes em zonas de elite | Estouros (sementes 7 / 11) | Mutações de chefe | Chefes abatidos | Concentração de moedas (Gini) |
|---|---|---|---|---|---|
| 0% | 8% / 6% | 5 / 6 | 6 / 6 | 76 / 77 | 0,69 / 0,68 |
| 5% | 6% / 4% | 0 / 0 | 3 / 3 | 91 / 103 | 0,69 / 0,68 |
| 15% | 4% / 3% | 0 / 0 | 0 / 1 | 99 / 98 | 0,64 / 0,65 |
| 30% | 3% / 3% | 0 / 0 | 0 / 0 | 102 / 100 | 0,67 / 0,73 |

Leitura: o risco principal não é poder nem riqueza (o Gini quase não muda e a razão entre o topo e a mediana fica em 1,5 a 2,1), e sim **esgotar o conteúdo**: com 5% de lendários o Estouro e a mutação praticamente somem, e com 15% as zonas de elite deixam de ser perigosas. Os chefes abatidos estabilizam em ~100 (limitados pelo renascimento) enquanto as saídas à elite sobem 2,3 vezes: sobra gente para pouco chefe.
Limites: 2 sementes, 2 anos, população de 60, lendários imortais por premissa, e as zonas de elite não têm degrau acima do épico.

## Decisões em aberto
- Limite de portadores lendários: o estudo não sustenta um teto numérico agora (a taxa natural é de 0 a 2 em 60 em 10 anos). Alternativa: escalar o conteúdo para o topo e alertar o Admin quando a fração lendária passar de ~5%.
- Tornar a épica menos comum (condições mais duras) e a lendária alcançável.

## Atualização: resposta ao estudo dos lendários (implementada)
- **Zona de topo "Coração da Forja"** (poder mínimo 6,0, patamar 2,6): 5ª zona, com chefe próprio, faixa de poder 4 e escala de estouro própria. Entre os anos 6 e 10 recebe de 480 a 990 saídas por ano.
- **Adaptação da masmorra** (`adaptacao.py`): incursões de grupos 2 ou mais faixas acima da zona fazem os monstros dela ganharem +10% de patamar por nível (máx. 3); desfaz sozinha se os fortes saem. Nunca pune quem caça na faixa certa.
- **Alerta ao Admin** quando 5% ou mais dos aventureiros têm classe lendária (agregado, sem nomes, com histerese de 4%).
- **Épica e lendária de combate mais exigentes:** épica pede 18 chefes e 15 masmorras (antes 5 chefes); lendária pede 35 chefes, 30 masmorras e no máximo 20 mortes (antes 25, 20 e 10).

Resultado (mesmos estudos, `estudos/estudo_lendarios.py` e `estudos/revisao_longa.py`):
- Com lendários, as mutações dos chefes voltaram a acontecer (3 a 6 em 2 anos, antes 0 a 3); as mortes nas zonas de elite ficaram em 6 a 12% (antes ~3%).
- O Estouro da Dungeon continua quase sumindo com 5% ou mais de lendários (10 sem lendários contra 1 com eles em 2 anos): a adaptação não resolveu esse ponto.
- Em 10 anos: classe de combate épica em 30 a 38 dos 60 jogadores (antes 45 a 52); lendária em 0 a 1 jogador de 60. A épica ainda é comum e a lendária ainda é muito rara.
- Os mundos de 10 anos tiveram de 20 a 23 estouros e de 15 a 17 mutações, e os chefes mutantes foram derrotados 10 vezes.

Limites: 2 a 3 sementes, 60 jogadores sintéticos; as mudanças de condição de classe são calibração provisória.

## Atualização: reabastecimento adaptativo e decisão sobre a épica
- **Decisão do usuário:** a épica fica como o patamar normal de um jogador dedicado (sem endurecer mais) e a lendária como o prestígio.
- **Implementado:** masmorra adaptada reabastece os monstros comuns 50% mais rápido por nível (chefe e outras zonas não mudam), para manter o Estouro da Dungeon possível quando há muitos fortes. **Removido depois** (ver decisão abaixo).
- **Resultado (2 sementes, 2 anos):** o efeito sobre o estouro foi pequeno. Com 5% de lendários, os estouros seguem em 1 por mundo (sem lendários: 10); os alertas subiram (4 a 6, antes 2 a 3). Com 15%, 1 estouro por mundo. Os grupos fortes limpam a masmorra mais depressa do que ela enche, então a lotação quase nunca chega a 85% por tempo suficiente.

## Decisão: o Estouro da Dungeon é desafio da classe épica para baixo
O estouro existe para estimular as classes de nível épico para baixo a fazer tratativas. Se os lendários o evitam limpando as masmorras, é o comportamento esperado, e não é preciso fazer o evento sobreviver a eles. Fica registrado, sem mudar código. O reabastecimento adaptativo foi removido do código a pedido do usuário (efeito pequeno e sem função depois desta decisão). A adaptação continua só com o aumento de patamar dos monstros.

## Atualização: conserto nas oficinas de jogadores
O conserto de armas agora é um serviço das oficinas de jogadores (alguém da oficina presente e que não seja o próprio cliente; até 5 por dia por oficina; a taxa vai ao cofre e o resto aos que trabalharam). Sem oficina disponível, o ferreiro do mundo conserta qualquer arma (nunca bloqueia), mas cobra mais quanto mais valiosa ela for (1,25x a 2x) e o dinheiro sai do mundo. Divisão por valor pedida pelo usuário para atrair jogadores às oficinas de players; sem filtro por nível de ofício. O nível de ofício de quem conserta só melhora o resultado e o preço, nunca bloqueia: o conserto devolve a durabilidade a 0,85 no ferreiro do mundo e a 0,90 / 0,93 / 0,96 / 0,98 / 1,0 numa oficina cujo melhor ofício presente é normal / incomum / rara / épica / lendária (+5% de preço por degrau, sempre abaixo do NPC). Qualquer ferreiro conserta qualquer raridade de arma; a oficina com o melhor ofício presente é preferida. Em 360 dias (sementes 3 e 7): de 348 a 390 consertos em oficinas (7 a 8 mil moedas, que ficam com jogadores) contra 7 a 9 no ferreiro do mundo (230 a 260 moedas). O dinheiro do conserto deixou de ser um sumidouro, então vale acompanhar a inflação.

## Atualização: mochila de saque
- **Mochila de saque:** o que a Guilda não compra no dia (orçamento esgotado) fica com o jogador (até 30 itens) e é comprado nos dias seguintes com a sobra do orçamento, o de maior valor primeiro. Em 360 dias (sementes 3 e 7): 64 e 73 itens adiados, 0 perdidos e mochilas vazias no fim (antes, 92 a 94 itens por mundo se perdiam).

## Atualização: proteção do iniciante
- **Proteção do iniciante no campo:** o campo não sorteia às cegas. Só aparecem monstros que o jogador vence entre 75% e 95% das vezes (se nada sobra, vale a lista inteira). Quem começa encontra o Coelho Chifrudo (novo, só solta o comum) e o lobo; os fortes deixam de perder tempo com o trivial. Quem tem poder abaixo de 1,3 faz saídas mais curtas (2 encontros em vez de 5). Em 360 dias a mortalidade nas saídas ao campo caiu de 34% / 39% para 22% / 24% (sementes 3 e 7); no primeiro trimestre ainda é de 32% / 40% (era 52% / 56%). Os jogadores simulados de pouca habilidade continuam perdendo cerca de 1 em cada 4 lutas (derrota por luta ≈ 21%, contra ≈ 5% a 10% dos mais hábeis): é o desafio que sobra para o iniciante. Calibração provisória (`protecao_vitoria_min/max`).

## Revisão de 10 anos com todas as mudanças do dia

**10 anos com tudo junto** (sementes 3 e 7, 60 jogadores sintéticos; `python3 estudos/revisao_longa.py 10 3 7`):
- Nível médio de 2,3 / 2,1 no ano 1 para 4,6 / 5,2 no ano 10 (máximo 8).
- Classe de combate épica: 41 / 37 de 60 no ano 10 (mais 9 / 10 com a épica de legado); lendária: 0 / 1. A lendária continua sendo prestígio e a épica o patamar do jogador dedicado, como você decidiu.
- Mortalidade no campo: 22% / 24% no ano 1, menos de 8% a partir do ano 2 e 0% no fim, porque os fortes saem do campo. Abismo e Coração da Forja ficam entre 1% e 23%.
- Ruínas Antigas: a mortalidade sobe nos anos finais (25% e 41% no ano 10). Não é efeito da adaptação (ela ficou em 0 nas Ruínas); é composição: os fortes migram para o Abismo e o Coração, e ficam nas Ruínas os jogadores logo acima do poder mínimo (2,9 a 3,5), que morrem 36% das saídas; entre 3,5 e 4,2 morrem 10%, e acima de 4,2 nenhum.
- Estouros: 23 e 13 em 10 anos; mutações de chefe 17 e 15, com 11 derrotadas; 5 feitos registrados; 9 e 10 híbridos.
- Conserto: as moedas pagas a oficinas de jogadores somam 56 mil e 116 mil em 10 anos; o ferreiro do mundo (sumidouro) recebeu só 104 e 97 moedas em todo o período. Ou seja, quase nenhum dinheiro de conserto sai do mundo; falta medir a inflação.
- Saque guardado na mochila: 811 e 779 itens adiados no total, nenhum perdido.
Limites: 2 sementes, 60 jogadores sintéticos; não medi a concentração de moedas (Gini) nem a inflação desta rodada.

## Atualização: Maré de Monstros
- **Maré de Monstros** (`mare.py`): evento mundial nas zonas comuns de nivelamento (campo, masmorra, Ruínas). Quando uma zona tem 30% ou mais de derrotas numa janela de 14 dias (mínimo 15 saídas), a Guilda convoca a maré: 7 dias, no máximo uma por zona a cada 21 dias, com reabastecimento dos monstros comuns ao dobro da velocidade. Em grupo há **reanimação**: ao perder uma luta, um aliado de pé levanta o caído (chance de 35% por aliado, até 90%): o grupo recua sem derrota e sem desgaste da arma; sozinho não há reanimação. O XP de todos cai para 60% (sem power-leveling); missões e contadores contam normalmente. A Guilda chama veteranos (faixa acima da zona, chance igual para todos de 40%) a formar grupo com os novatos (70%); só os veteranos que lutaram ao lado de um novato que também lutou recebem bônus de moedas (10 por abate, teto de 250 por dia). Os novatos ficam só com o saque. O mecanismo só vê contagens agregadas por zona, nunca jogadores. Em 360 dias (sementes 3 e 7): 9 e 8 marés, 31 e 13 reanimações, 1260 e 960 moedas pagas; mortalidade no campo de 22% / 24% para 18% / 20% e, no primeiro quartil do ano, de 32% / 40% para 24% / 29%.

## Atualização: economia (inflação e concentração)
**Economia: o que a simulação mostrou e o que mudou** (`python3 estudos/estudo_economia.py <anos> <sementes>`, 10 anos, sementes 3 e 7)
- A massa de moedas cresce quase em linha reta: de 67 mil / 61 mil no ano 1 para 674 mil / 578 mil no ano 10 (cerca de 60 a 70 mil por ano). Os sumidouros eram só ~4% do que entrava (cerca de 1 mil por ano). A mediana por jogador sobe até ~1.000–1.500 e cai no fim; a concentração sobe: Gini de 0,6 para 0,8 e os 10% mais ricos de 51% para 70% do total. Os preços fixos da Guilda não sobem, então a perda é de poder de compra: sobra moeda e falta no que gastar.
- De onde vem a moeda (anos 1–2, semente 3): caça 39%, encomendas de equipamento da Guilda 25%, sucata de ofertas vencidas 23% (era a fonte de crescimento mais rápida: quem produz demais e não vende recebe 40% do valor da Guilda), pedidos 6%, missões secretas 5%.
- Mudanças: a sucata paga 10% do valor em vez de 40% (a massa em 3 anos caiu de 213 mil para 173 mil, sem prejudicar a mediana) e as oficinas pagam manutenção de 0,05% do cofre por dia (sumidouro pequeno: o dinheiro está nas carteiras, não nos cofres).
- Testado e descartado: a Guilda pagar menos pelo saque quando o estoque dela enche. Cortou pela metade o ganho dos caçadores (a renda da maioria): a mediana caiu de ~1.000 para ~420 e o Gini subiu para 0,77, sem atingir quem mais acumula.
- Conclusão: o que falta são **coisas para gastar**, não cortar a renda. Ver propostas ao usuário.

## Atualização: imóveis e taxa de treino
**Economia, parte 2: imóveis e taxa de treino** (opções 2 e 4 escolhidas pelo usuário)
- **Imóveis** (`imoveis.py`): casebre (300 moedas, manutenção de 0,3 por dia, depósito +20 itens na mochila de saque), casa (1.500, 1,2 por dia, +50) e mansão (6.000, 4,5 por dia, +100). Um por jogador, com melhoria em ordem. Não dá atributo, poder nem saque melhor; só conforto. A compra sai do mundo e a manutenção também. Se a manutenção atrasa, o conforto é suspenso, mas o imóvel nunca é tomado. Jogadores simulados compram quando têm 2,5 vezes o preço.
- **Taxa de treino:** ao receber uma classe nova paga-se 0 (normal), 40 (incomum), 150 (rara), 500 (épica) ou 1.500 (lendária), no máximo metade do saldo. Nunca impede a classe nem deixa o jogador sem moedas.
- **Resultado em 10 anos (sementes 3 e 7):** a massa de moedas no ano 10 caiu de 674 mil / 578 mil para 280 mil / 256 mil, e o crescimento de ~65 mil por ano para ~20 mil. Os sumidouros subiram de ~1 mil por ano para 20–30 mil, perto do que entra pela caça. Cerca de 60 jogadores (todos) chegam a ter imóvel; 6 a 7 têm mansão no fim. A taxa de treino soma ~18 mil em 10 anos, menos que os imóveis.
- **Mediana por jogador:** 700–800 no meio do período e 450 / 710 no ano 10 (antes 1.000 a 1.500 no auge), porque parte da renda vira conforto.
- **Não resolvido:** a concentração continua alta (Gini 0,8 e 70–74% das moedas nos 10% mais ricos no ano 10). Imóveis e treino pesam sobre todos, não só sobre quem mais acumula, porque o topo do imóvel (mansão) tem preço fixo e poucos chegam a ele.
Limites: 2 sementes, 60 jogadores sintéticos; preços e manutenções são calibração provisória.

## Atualização: entrada das Ruínas
- **Entrada das Ruínas Antigas:** novo monstro de entrada, o Aprendiz de Pedra (perigo 0,3, mesmo patamar da Sentinela), e a seleção de monstros ao alcance (a mesma do campo) passa a valer nas Ruínas. Quem chega com poder até 0,6 acima do mínimo da zona faz saídas de 2 encontros e não enfrenta o chefe nelas. Sete anos na semente 7: a mortalidade de quem entra (poder 2,9 a 3,5) caiu de 36% para 21%, e a das Ruínas no geral de 19% para 14%; acima de 4,2 de poder quase ninguém morre (1%). Fica um desafio de entrada em torno de 1 derrota a cada 5 saídas.

## Atualização: o Solar (quarto nível de imóvel)
**Quarto nível de imóvel: o Solar** (escolhido pelo usuário em vez de manutenção ligada à riqueza)
- **Solar:** compra de 25.000 moedas (basta ter 1,4 vez o preço), manutenção de 25 por dia e mais 1 por dia por título exposto, depósito +200 na mochila de saque. Salão de troféus (mostra os títulos do dono só se o nome dele é público; quem nunca consentiu ou ocultou o nome aparece vazio), marco no mapa (nome escolhido pelo dono, ou "Solar nº" e um número, nunca o id; some do mapa se a manutenção atrasa, mas o solar continua do dono) e **mecenato**: o dono financia 1.000 moedas de recompensa pelo chefe de uma masmorra; a Guilda retém 10% (sai do mundo), o resto é dividido entre quem lutou na conquista e, sem conquista em 30 dias, volta ao mecenas. Sem poder, atributo ou saque melhor. A sede do grupo ficou para depois.
- **Resultado em 10 anos (sementes 3 e 7):** o primeiro solar aparece no ano 5 (semente 3) e só no ano 10 (semente 7, com 2). Na semente 3 o Gini no ano 10 ficou em 0,74 (era 0,82 antes dos imóveis e do solar); na semente 7, 0,75 contra 0,79 no ano 9. Os 10% mais ricos ficam com 65% e 71% (antes 74% e 73%). O mecenato pagou 11.700 e 10.800 moedas em 10 anos e a taxa da Guilda reteve 2.300 e 2.200. Com a folga de 2,5 vezes (versão anterior), só um solar aparecia em dois mundos e o efeito era pequeno.
- **Limite:** o efeito sobre a concentração é moderado e tardio, porque poucos jogadores chegam a 35 mil moedas. Mansões e solares juntos puxam o topo para baixo, mas o Gini continua entre 0,74 e 0,75. Duas sementes e jogadores sintéticos.

## Revisão de 10 anos (depois de imóveis, Solar e sede)
**Revisão de 10 anos com tudo junto, depois do Solar e da sede do grupo** (sementes 3 e 7; `python3 estudos/revisao_longa.py 10 3 7`)
- Nível médio de 2,3 / 2,0 no ano 1 para 4,5 / 4,3 no ano 10 (máximo 8 e 6).
- Classe épica de combate: 44 / 30 de 60 no ano 10 (mais 9 / 10 de épica de legado). **Lendária: 1 / 5**, crescendo (na semente 7: 1, 2, 2, 2, 3, 5 do ano 5 ao 10). Com 5 de 60 (8%) o alerta ao Admin de 5% já dispara. Antes das mudanças do dia eram 0 e 1; a mortalidade menor deixa mais jogadores abaixo do limite de 20 mortes da lendária.
- Mortalidade: campo 20% no ano 1 e menos de 6% depois; Ruínas 19% a 24% nos anos finais (era 25% a 41%); Abismo 1% a 7% e Coração da Forja 3% a 8% (primeiros anos do Coração: 29% a 41%).
- Estouros: 21 e 16 em 10 anos. Híbridos: 10 e 10.
- **Ponto de atenção: as mutações de chefe pararam.** Em cada mundo houve 8 no primeiro ano e nenhuma depois, apesar de 4 chefes mutantes derrotados (antes eram 17 e 15 mutações em 10 anos). Hipótese: com menos mortes e masmorras limpas por jogadores fortes, as condições secretas (2 de 3: mortes, dias sem conquista, dias lotada) quase não se cumprem mais. A investigar.
- Saque guardado na mochila: 896 e 1.064 itens adiados no total. Conserto em oficinas: 59 mil e 77 mil moedas acumuladas em 10 anos; ferreiro do mundo: 704 e 50.

## Atualização: o chefe aprende
**Mutação: o chefe aprende com conquistas fáceis** (teste pedido pelo usuário)
- Diagnóstico (semente 7, 4 anos): cada masmorra chegava ao nível 2 de mutação nos primeiros 150 dias e, depois que o chefe era derrotado, nunca mais mutava, porque ele caía a cada 1 a 7 dias e nunca passavam os 60 dias sem conquista. O chefe do Coração da Forja ficou 4 anos mutante e sem ser derrotado.
- Mudança (`mutacao.py`): quarto sinal secreto. Se o chefe cai 8 vezes em 60 dias sem baixas na zona, ele aprende e volta um degrau acima (até o teto de 2). Se o chefe evoluído fizer vítimas, ele esquece um degrau e a sequência recomeça: o ciclo se equilibra sozinho. Respeita o intervalo mínimo de 45 dias.
- Resultado (4 anos, semente 7): a masmorra comum voltou a mutar de ~55 em ~55 dias e o chefe é derrotado em 1 a 2 semanas (11 mutações e 11 derrotas só nela); as Ruínas voltaram a mutar uma vez no ano 4; o Abismo não voltou a mutar depois do ano 1; o Coração segue mutante e sem ser derrotado. Em 10 anos (antes): 8 mutações no ano 1 e nenhuma depois.
- Pendente: medir quantos grupos chegam ao chefe do Coração e com que taxa vencem.

## Atualização: chefe do Coração
**Medição do chefe do Coração da Forja (semente 7, 7 anos)**
- 1.154 saídas ao Coração: 1.119 sozinhas (97%), 1 em dupla e 34 em trio. Só 7 saídas chegaram ao chefe e as 7 venceram (6 contra a forma normal e 1 contra a forma de nível 2). Mortalidade geral na zona: 7%.
- Conclusão: o chefe não é forte demais; ele quase não é desafiado porque o jogador sintético de elite caça sozinho (o chefe só aparece para grupos de 2 ou mais) e os trios se formam por sorteio, quase nunca de três jogadores do mesmo nível. Não é um problema da regra do jogo e sim da simulação. Não suavizei o patamar do chefe.
- Possível melhoria da simulação: formar os grupos por poder (vizinhos de nível) em vez de por sorteio.

## Atualização: grupos por poder
**Grupos por poder parecido na simulação** (melhoria da simulação, não da regra do jogo)
- Os trios agora se formam com os três jogadores mais fortes entre os que saem para caçar, em vez de por sorteio. O chefe do Coração passa a ser desafiado: 900 a 970 saídas por ano ao Coração no fim (antes cerca de 800 e quase todas solo), mortalidade de 2% e 5 a 7 feitos registrados em 10 anos.
- 10 anos (sementes 3 e 7): nível médio 4,9 e 4,4; classe épica de combate 34 e 30 de 60 (mais 6 e 9 de legado); **lendária 2 e 3 (3% e 5%)**, antes 1 e 5; híbridos 9 e 12. As mutações de chefe ficaram em 17 e 15 em 10 anos (com 13 e 10 derrotadas) e os estouros em 16 e 12.
- Não apertei mais a lendária: com os grupos por poder ela fica em 3% a 5%, perto do prestígio desejado; o alerta ao Admin (5%) segue como proteção.

## Protótipo jogável (cliente + servidor)

Para rodar: `python3 servidor.py` e abrir http://127.0.0.1:8765 (Chrome ou Edge). Só biblioteca padrão.

- **Servidor** (`cardinal/servico.py`): o mundo simulado atrás de uma API JSON, eventos ao vivo (SSE) e o cliente web. O mundo avança sozinho (um dia a cada 8 s por padrão) e o abate de um visitante tira um monstro do território.
- **Protocolo** (`cardinal/protocolo.py`, [PROTOCOLO](PROTOCOLO.md)): o cliente manda o que a mão fez; o servidor traduz, valida e reproduz a luta do zero a cada retrato. O ponto fraco do monstro e a mira são calculados no servidor.
- **Cliente** (`cliente/index.html`, um arquivo só): mapa vivo com marés, estouros e mutações; arena de combate em canvas com o aviso do ataque por faixa, ponto fraco, gestos de habilidade, vida/fôlego/calor.
- **Entradas**: mouse/toque (arrastar golpeia, arrastar do chão esquiva, tocar apara), teclado (A S D esquiva; Q W E apara; 1 a 4 habilidades), voz em português ("esquiva esquerda") e **câmera (experimental)**, em que o movimento do braço no ar vira o traço.
- **Som posicional**: o aviso do ataque soa do lado de onde ele vem (fone estéreo ou 7.1).
- **Limites**: um jogador por luta; a câmera foi testada só com câmera falsa e a voz depende do reconhecimento do navegador; o headset de áudio não rastreia movimento. Não há VR de verdade ainda.

### Treino guiado
- Cinco lições (golpear, esquivar, aparar, desenhar uma habilidade, primeira luta guiada) num ritmo lento (`Ritmo` em `combate_gestos.py`), sem XP, drops ou efeito no mundo. O servidor só dá a lição por cumprida quando viu, na reprodução da luta, o que ela pede.
- As instruções mudam entre mouse/toque e teclado; dicas visuais (faixas seguras, "toque aqui") somem depois de dois acertos.
- As primeiras 5 lutas reais têm aviso mais longo (aprendiz); depois o ritmo é o normal. Voz e câmera ainda não têm lições.

### Forja ao vivo com mouse e teclado
- **Bancada da forja** no cliente (botão ⚒ Forja no mapa): ferradura, faca ou espada curta, em ferro bruto, ferro refinado ou aço. A peça esquenta no fogo conforme o fole e esfria de verdade na bigorna (relógio real); o jogador vê a cor, não a temperatura.
- **Mouse:** segurar o botão, levantar o martelo e descer; o golpe acontece quando o martelo encosta na peça. A força vem da velocidade de descida medida pelo servidor e limitada pelo curso do braço (`balanco.py`): um peteleco curto não vale golpe cheio. É a mesma conta que o VR vai usar com a posição do controle.
- **Teclado:** ← → escolhem o ponto, segurar Espaço carrega a força (cheia em 1 s), soltar bate. Fogo F, fole 1 2 3, banho Z X C, normalizar N, revenir segurando R, lixar alternando ← →.
- Revenimento pela cor da película (segurar e soltar na cor) e lixa por passadas (cobertura, firmeza, ritmo).
- Ferreiro roteirizado (testes): ferradura nota 83 no mouse e 78 no teclado; faca 80 / 77; espada curta 72 / 71. Os dois dispositivos chegam à mesma força máxima e a notas parecidas.
- A mesma regra de curso passou a valer para o golpe de espada (traço de mouse curto demais não vira golpe cheio). A simulação do mundo não usa o protocolo, então os números das revisões não mudam.
- Bancada de prática: a peça vai para as obras do jogador, sem XP, economia nem efeito no mundo.
- Limites: a nota é generosa com peça quase sem trabalho (15 golpes deram "Comum 48"), e a escala de pixels para metros do mouse é um palpite a calibrar com jogadores reais.

### Cliente Unity e combate clássico (alvo selecionado)
- **Decisões do usuário:** interface estilo World of Warcraft antes do VR, com alvo selecionado clássico no início; visual estilizado e colorido (realista e sombrio pode vir depois, trocando arte e pipeline, não regra); motor Unity (6.7 LTS, modelo Universal 3D). Máquina de teste: Windows com RTX 5070 Ti.
- **Servidor:** novo modo `combate_classico.py` com ataque automático, recarga global de 1,5 s, recarga, conjuração e alcance por habilidade, conjuração interrompida ao andar, Investida (corre e atordoa) e Couraça de Ferro (−40% de dano). Movimento do cliente com velocidade limitada pelo servidor. Mesmas regras de poder do gesto; sem gesto, toda habilidade vale como precisão 0,8.
- **Calibração** (jogador roteirizado com rotação ótima, 4 sementes, todos os monstros comuns): aprendiz vence coelho, lobo e javali e perde do resto; guerreiro vence até a Sentinela e perde da Salamandra e do Guardião do Núcleo; guardião vence até a Sentinela. A fronteira fica perto de onde o modelo abstrato dá 50% de vitória. Como a luta clássica é determinística, o resultado é vitória ou derrota, sem a variação da mão do jogador.
- **Cliente Unity** (`cliente-unity/`): scripts C# e um menu que monta a cena do Campo Aberto por código (formas simples), câmera em terceira pessoa, WASD, Tab/clique para alvo, barra 1 a 0, HUD em uGUI (retratos, conjuração, recargas, registro, números flutuantes) e fim de luta com XP e saque. Ainda não foi aberto num Unity de verdade: precisa do primeiro teste na máquina do usuário.
- **Design:** artboard "Algoritmo Cardinal: HUD estilo WoW" (retratos, alvo, minimapa, rastreador da Guilda, chat com rumores, barra de ações e menu vivo estilo SAO).
- **HUD do cliente Unity (2ª versão):** minimapa, zona e dia do mundo com selos de maré, estouro e chefe mutante, quadro da Guilda (pedidos abertos reais, `GET /api/mundo` agora traz `pedidos`), registro que mistura combate e notícias do mundo, e o menu vivo estilo SAO na tecla M (classe, poder, vitórias, mochila e obras, via `POST /api/perfil`).
- **Arte:** ficha de arte (`VisualDoMundo`) para trocar as formas simples por modelos de pacotes CC0 (KayKit, Quaternius) sem mexer em código; o menu de montar a cena ajusta o tamanho e cria o controlador de animação (parado, correndo, atacando) a partir dos clipes do modelo.
- **Zona vazia:** quando os caçadores simulados esvaziam uma zona, aparece um monstro errante só para o jogador real; o abate dele não mexe no território.

### Zona viva
- **Decisão do usuário:** seguir a ordem recomendada: zona viva com vários monstros, depois a vila com a Guilda e a forja no Unity, depois persistência.
- **Implementado** (`zona_viva.py`, rotas `/api/zona/*`, `ZonaVivaCliente` no Unity): 9 criaturas do território ao mesmo tempo no Campo Aberto (sem ultrapassar o que o território tem; zona vazia vira errantes que não contam), vagar perto do ponto, aggro por proximidade (perigo 0 é pacífico), perseguição, coleira de 35 m com volta e cura, golpe pesado com aviso de 1,5 s a cada terceiro ataque (Investida ou Martelo de Batalha interrompem), reaparecimento em 30 s escolhido de novo no território, queda do jogador com renascimento na vila e cura fora de combate. Cada abate dá XP e saque e tira um monstro do território.
- No Unity: uma cópia do molde por criatura, placas de nome e vida (cor por estado), Tab entre os mais próximos, retrato do alvo com a barra do golpe pesado, minimapa com todas as criaturas.
- Calibração provisória; o cliente Unity ainda precisa do teste na máquina do usuário.

### A vila: Guilda e forja no Unity
- **Guilda do jogador real** (servidor, `/api/guilda*`): moedas, contratos de caça permanentes (lobos, javalis, coelhos), pedidos do mundo cumpríveis de verdade (caçadas no Campo Aberto contadas pela zona viva; encomendas de equipamento entregando uma obra da forja com a nota pedida), reserva do pedido aceito (os simulados não o veem; abandonar devolve; vencer falha), entrega com efeito no mundo (rendimento e necessidade atendida, como um aventureiro qualquer) e venda do saque ao armazém. Caçada de chefe e missões de escolta ficam só para os simulados por enquanto.
- **Unity:** Mestra da Guilda e bigorna na vila (tecla E); painel da Guilda com botões clicáveis (EventSystem); bancada da forja em uGUI com o mesmo protocolo do navegador (martelo pelo mouse com a trajetória medida no servidor, carga pelo teclado, fogo, fole, banhos, revenir segurando R, lixa).

### Persistência
- **Implementado:** SQLite (`dados/cardinal.db`, biblioteca padrão). Personagens em JSON a cada 5 s (só o que mudou): progresso, moedas, mochila, obras, pedidos aceitos e calor. Foto do mundo inteiro (~300 KB no dia 90) a cada minuto e ao fechar; o servidor retoma do mesmo dia. Se o código mudou desde a foto, o mundo é simulado de novo e os personagens continuam (pedidos do mundo antigo saem; contratos ficam). Navegador e Unity guardam só a chave do personagem e retomam sozinhos.
- Testado de ponta a ponta: servidor fechado com Ctrl+C e reaberto, personagem e contrato aceito de volta, mundo no mesmo dia.

### Acabamento visual do cliente Unity
- **Decisão do usuário:** melhorar a experiência antes do multijogador.
- **Feito por código, sem arquivos de arte:** ícones de habilidade desenhados (formas com anti-serrilhado, fundo pela cor do tipo), molduras arredondadas fatiadas, minimapa redondo com aro dourado, recarga radial e dica ao passar o mouse na barra de ações, tela de abertura, números de dano que estalam; clarão e faíscas no acerto, criatura que tomba ao morrer, anel do alvo pulsando; sons sintetizados (golpe, crítico, dano recebido, aviso de golpe pesado, abate, erro, clique, martelo na bigorna, chiado da têmpera), os de combate posicionais; câmera com zoom e seguimento suaves; pulo visual; sol quente, luz ambiente em três cores e neblina.

### Base do multijogador (servidor)
- **Decisão do usuário:** enquanto o cliente Unity espera teste, preparar o multijogador só no servidor, onde tudo é testável.
- **Implementado:** a zona viva virou **compartilhada**: uma simulação por zona com até 40 jogadores, cada um com o próprio relógio de sessão. Criaturas guardam a **ameaça** de cada jogador e perseguem a maior; **recompensa só para quem feriu** (XP e saque de cada um, contratos contam; o território perde um monstro por abate). Eventos públicos e privados; id público e apelido por personagem (o token nunca vaza). **Grupos** de até 5 por apelido (convite de 2 min). **Queda e reanimação:** sozinho renasce em 5 s; com aliado de grupo de pé espera até 30 s, um aliado reanima em 3 s a até 4 m (interrompe se andar ou apanhar), volta com 40% da vida; o caído pode pedir para renascer na vila. Quem some sem sair deixa a zona em 60 s.
- O cliente Unity atual continua funcionando sozinho, sem mudanças. Falta, no cliente: desenhar os outros jogadores, separar o dano deles do seu, painel de grupo e a ação de reanimar.
- 651 testes passando (14 novos, com dois jogadores, grupos e reanimação); rotas testadas por HTTP real.

### Medição de base da economia (19/12/2026, commit ece0c96 + encomendas), antes de mexer em número
- `python3 estudos/estudo_economia.py 1 3 7` (um ano de 360 dias, sementes 3 e 7). Os aventureiros simulados **não** usam o leilão nem a encomenda: esses números medem o mundo de antes deles.
- Semente 3: massa 65.780 moedas, mediana 646, Gini 0,47, 10% mais ricos com 43%, fontes 49.646, sumidouros 16.461 (razão 0,33).
- Semente 7: massa 61.838, mediana 636, Gini 0,45, 10% mais ricos com 36%, fontes 48.738, sumidouros 19.191 (razão 0,39).
- A caça é a fonte quase única (47.772 e 46.656 de ~49.000); os sumidouros são imóvel (10.500 e 12.900), reparo em oficinas (5.703 e 4.711) e treino (3.440 e 3.777). O imposto do mercado quase não pesa.
- Leitura: só um terço do que entra sai; a massa cresce ~63.000 por ano para ~60 aventureiros. O leilão e a encomenda acrescentam um sumidouro (5% de imposto) mas ainda não movem a simulação. **Antes de calibrar veio, ágio ou estoque da Guilda, a próxima medição deve pôr os simulados no leilão** (ver a pergunta ao autor sobre unificar `mercado.py`).


### Simulados no leilão (19/12/2026): 0, 10 e 30 leiloeiros, um ano, sementes 3 e 7
`python3 estudos/estudo_economia.py 1 3 7 --leiloeiros N`. Leiloeiros são aventureiros simulados que vendem e compram na casa de leilões (metade ferreiros); os demais seguem no mercado antigo.

| leiloeiros | semente | massa | mediana | Gini | fontes/ano | sumidouros/ano | razão | vendas no leilão | imposto do leilão | vendas no mercado antigo |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 3 | 65.780 | 646 | 0,47 | 49.646 | 16.461 | 0,33 | 0 | 0 | 66 |
| 0 | 7 | 61.838 | 636 | 0,45 | 48.738 | 19.191 | 0,39 | 0 | 0 | 62 |
| 10 | 3 | 61.368 | 616 | 0,47 | 45.802 | 16.826 | 0,37 | 16 | 353 | 23 |
| 10 | 7 | 65.617 | 704 | 0,43 | 48.856 | 17.614 | 0,36 | 14 | 309 | 19 |
| 30 | 3 | 64.733 | 696 | 0,37 | 49.896 | 18.134 | 0,36 | 31 | 581 | 0 |
| 30 | 7 | 61.313 | 633 | 0,45 | 45.256 | 16.149 | 0,36 | 37 | 612 | 0 |

- Leitura: o comércio de armas entre simulados é pequeno (60 a 70 vendas por ano em 60 aventureiros, contra 45 a 50 mil moedas de caça). Passar o comércio para o leilão não mexe na massa, na mediana nem na concentração dentro do que a variação entre sementes explica; o imposto do leilão é de 310 a 610 moedas por ano, perto de 2% a 4% dos sumidouros.
- O número de vendas cai um pouco quando os simulados vão ao leilão (66 para 39 com 10, e 31 a 37 com 30 leiloeiros): o preço fixo do leilão (valor mais ágio de 15% a 35%) é mais alto que o do mercado antigo (0,8 a 1,3 vezes o valor), e eles só compram se o ganho de poder por moeda compensa.
- Conclusão: **não há razão para calibrar veio, ágio ou estoque da Guilda por causa do leilão**. A economia continua sendo a caça contra o imóvel; as moedas que sobram (razão de 0,33 a 0,39) são a pergunta de fundo, que o leilão sozinho não resolve.
