# Profissão

A forja por gestos, as oficinas e a separação entre raridade e qualidade.

## Regras

1. A nota vem da técnica, calculada no servidor a partir dos gestos.
2. Raridade vem da classe e do material; qualidade, da mão. Uma não compra a outra.
3. O jogador vê a cor do metal, nunca a temperatura.
4. Todo defeito aponta a etapa em que nasceu.
5. Mouse, teclado e VR chegam a notas parecidas.
6. Repetição cansa: na mão do jogador cada golpe molda 1,6 vez e a lixa rende 3 vezes a conta dos artesãos simulados.
7. Sair no meio não perde a peça.
8. Cada obra é única: guarda quem fez, do que é feita e um número de nascença. A aparência nasce disso, no cliente.
9. **A peça forjada muda o golpe, e nunca a pessoa** (decisão do autor, 31/12/2026; antes, só a nota valia, e até 8%). `obras.fio`: ferro bruto +25%, ferro refinado +60%, aço +100%; a nota soma de 0 a 30%, e cada degrau de raridade acima da normal, 10%. Quem apanha continua apanhando igual. Três coisas são conferidas em teste: peça mal feita ainda é melhor que a arma da estrada; nenhum capricho faz de um metal o metal seguinte; desgastada, ela ainda ajuda.
    - Medido com `estudos/lamina.py` (Aprendiz, só o ataque comum). Lobo de nível 3: 10 golpes com a espada da estrada, 7 com ferro bruto mediano, 6 com refinado, 5 com aço. Golem de Minério no nível 8: só cai para refinado e aço.
    - Aparência e palavras não dão nada. O núcleo só conta se subir a raridade da peça.
    - A luta do Guardião da Pedreira e a do Cavaleiro da Dívida usam a regra velha (`ganho_da_nota`), porque a vida deles foi medida com ela.
    - Cada caminho tem a sua arma e a sua receita (`obras.ARMA_DE`): faca e espada curta, cajado (Mago), arco (Caçador), sino (Sacerdotisa). As armas são receitas irmãs: quem aprendeu uma não recomeça do zero na outra. Caminho novo com outra arma pede a sua receita, e um teste cobra.
    - Um complemento por arma (`obras.COMPLEMENTOS`): material que só vem uma vez, preso na peça, e que sai inteiro quando a pessoa quiser. O primeiro é o Couro da Loba, que faz a queda gastar metade. Arma com complemento não se vende, não se leiloa, não se entrega e não vira elo: tira-se antes.
10. Palavra aparece pelo que a lâmina viveu. O jogo não diz o motivo nem o sentido, e nunca a traduz.
11. A queda gasta a lâmina da mão, e o desgaste só encolhe o que ela soma ao golpe, até um piso: a peça nunca quebra nem deixa de servir. Quem a forjou a devolve inteira; a de outra mão volta só até certo ponto.

### Alquimia (a segunda profissão: `alquimia/`, núcleo comum em `oficio.py`)

12. O que as duas profissões repartem mora em `oficio.py` (faixas de qualidade, leitura de número e tempo vindos do cliente, ritmo dos toques, defeito). Cada profissão só tem o seu: a física, a sessão, a nota. Motivo: a forja e a bancada recusam o mesmo lixo do mesmo jeito, e uma regra corrigida vale nas duas.
13. Os gestos são moer, despejar, regular a chama, mexer e engarrafar. O servidor guarda os gestos e reproduz do zero, como na forja. O cliente nunca manda temperatura, dose pronta ou nota; o que ele vê é aspecto (parado, vapor, bolhas, fervura, fumaça), textura (grosso, areia, farinha, pó), volume e cheiro de queimado. Motivo: quem aprende olha o frasco, não um número.
14. Uma mão só: dois gestos não se sobrepõem no tempo, e a chama não muda no meio de um gesto. Motivo: no teclado e no mouse ninguém faz duas coisas ao mesmo tempo; quem o fizer é recusado, não premiado.
15. Todo defeito aponta a etapa onde nasceu (moer, dosar, aquecer, mexer, descansar). Fogo alto demais queima o lote (refugo, nota até 25); esquecer um ingrediente limita a 40. O frasco queimado ainda serve, fraco. Nada sai sem saída.
16. O mestre roteirizado passa de 85 nos dois dispositivos, o novato fica abaixo de 55, e a diferença entre mouse e teclado das mãos médias fica abaixo de 4 pontos.
17. Ingredientes vêm do que se caça (gordura do coelho, fel do lobo, cerda do javali) e entram na mochila com a raridade que caiu. Abrir a bancada exige um de cada; só ao fechar o frasco eles saem (o mais simples primeiro, o raro fica). Sair no meio não gasta nada; se o ingrediente sumiu no meio, a bancada fica aberta até voltar.
18. O Óleo de Lâmina devolve 20% do fio de uma obra no campo, e a nota dá até 10 pontos percentuais a mais, e cada degrau de raridade do frasco, mais 3 (como a regra 9: o ofício dá um pouco, nunca o essencial). Não passa do que o campo alcança (regra 11) e não gasta o frasco se a lâmina já está inteira. Cabem 12 frascos; cheia a mochila, a bancada nem abre, para que nada se perca no fim. A saída de quem não tem lâmina para untar é vender à Guilda (de 0,5 a 1 vez o que os ingredientes pagariam soltos, pela nota e pela raridade do frasco; nunca mais que isso, para o lote não virar máquina de moedas), então o frasco nunca fica sem destino.
19. Só conta trabalho contínuo: entre dois toques, mais de 1,5 s é parar, e o tempo parado não rende nem moagem nem mexida (vale na forja também, pela lixa). Gesto datado do passado só é aceito dentro de 0,4 s, para ninguém corrigir o frasco depois de vê-lo desandar; gesto de toques (moer, mexer, lixa) ganha mais 1,0 s (`ESPERA_DO_GESTO`), porque o cliente só sabe que a mão parou depois da pausa. Dentro de um gesto de toques nenhum vão passa de 1,5 s (senão a colher "mexeria" minutos com dois toques e apagaria a queima). Sem a folga extra o gesto de toques chegava velho e era recusado: o teste direto no serviço não via, e só a tela viu. Motivo: a revisão mostrou que dois toques distantes davam nota de Mestre, e que um `chama` datado 30 s atrás salvava o frasco queimado.

### Produção em série (`serie.py`)

20. O gesto ao vivo abre cada raridade (a prova) e faz a peça de assinatura. O lote só entrega a raridade que a pessoa já provou saber fazer, naquela receita, e só se ela fez a receita ao vivo ao menos uma vez. Lote queimado não prova nem ensina nada. Motivo: o momento de ver alguém fazer a peça de maestria não pode sumir, e a regra 2 continua valendo.
21. A maestria é por receita e conta um quarto da das receitas irmãs da mesma família. Cresce com a peça ao vivo (mais com nota alta) e bem mais devagar com a de lote. A prova não se herda: cada receita abre as suas.
22. Três degraus por raridade: aberta (provou), crescendo (a chance sobe com a maestria, com retorno decrescente e teto por raridade, para a lendária nunca ficar em 1% para sempre) e dominada (sai garantida). Só consumível domina. Arma e armadura em lote vão até a rara; épica e lendária só do gesto. Motivo: pedir mil flechas lendárias tem de dar certo para quem domina a receita, sem esvaziar o valor da peça de assinatura.
23. O material manda no teto de cada peça: nunca passa do que foi gasto nela nem do teto da classe, e material mais rico que a raridade sorteada aumenta a chance. O lote não vale menos que o ao vivo; o freio é o custo (material, e tempo de fila). A nota do lote é a média das últimas cinco peças ao vivo.
24. A fila anda com o relógio do mundo, com a pessoa dentro ou fora do jogo. O material sai da mochila ao começar e volta inteiro se ela cancelar (só o que ainda não começou). O que ficou pronto espera na saída, sem prazo, e a mochila cheia só adia a retirada. Começa com 1 vaga. Motivo: "nada sem saída" e conforto de quem sai no meio.
25. Cada peça do lote nasce de uma semente guardada no lote: abrir e fechar o jogo, ou olhar duas vezes, dá a mesma peça. Motivo: ninguém refaz a sorte de um lote reentrando.

### O ferro (`minerio.py`)

26. O ferro bruto é item de mochila. Cai do Javali de Ferro e do Golem de Minério, e sai dos veios do primeiro Andar (Encruzilhada, Vigia e Pedreira, esta a mais rica). Motivo: a forja em lote não tinha custo, e sem custo o lote de arma não tem freio (regra 23).
27. Os veios são do mundo, não de quem bate: cada um tem uma reserva que vive no mundo (`mundo.veios`) e volta com os dias dele. Uma mão só, a cada 3 s, tira de 1 a 2 pedaços, de perto (4,2 m). A pessoa vê só uma palavra (`seco`, `quase seco`, `pela metade`, `cheio`), nunca o número. Veio seco ou mochila cheia recusam sem gastar nada. Motivo: o que um tira o outro não acha, e o mundo precisa ter o que contar (história aplicada em tudo).
28. Cada peça de um lote de forja gasta ferro bruto da mochila (2 por ferradura ou faca, 4 por espada curta, números provisórios): o mais simples primeiro, o melhor fica. Cancelar devolve o ferro do que não começou. A forja ao vivo continua sem gastar nada, para a mão nunca ficar bloqueada por falta de material.
29. A forja ao vivo agora abre a prova e dá maestria (antes só a alquimia dava), então o lote de armas exige ao menos uma peça feita à mão da mesma receita. Peça de lote nasce como obra única (número de nascença próprio), com a raridade que o lote sorteou: nunca acima da classe, e de equipamento no máximo rara (regra 22). Faca e espada curta são irmãs na maestria; a ferradura é sozinha. O lote não conta para a estrada nem para a jornada, nem entra na observação (`forja`): só a peça feita à mão faz isso, para o lote não virar máquina de experiência. A pessoa guarda no máximo 60 obras de lote sem entregar (`OBRAS_DE_LOTE_MAX`); cheia a lista, o que está pronto espera na saída. Cancelar com a mochila sem lugar para o ferro de volta é recusado, e o lote continua na fila: nada se perde nem passa do limite da bolsa. Motivo: a revisão achou que o lote da forja sumia ao reler o personagem (a conferência só conhecia receitas da alquimia) e que a devolução passava de 40 itens.
30. A peça de lote tem destino além dos pedidos: a Guilda a compra (`vender_obra_de_lote`, `/api/obra/vender`) por de um quarto a uma vez o que o ferro dela custaria solto, pela nota e pelo desgaste, e nunca mais; recusa lâmina com núcleo ou palavras (história não se vende) (`minerio.preco_da_peca`; o ferro é contado pela raridade da peça, no máximo incomum). Só vale para peça de lote, fora da mão; obra de assinatura não se vende por aqui. A peça vendida fica marcada como entregue e libera lugar na lista. Motivo: o lote existe para dar peça a quem encomenda, e se pagasse mais que o ferro solto viraria máquina de moedas (o mesmo que a revisão mostrou nos frascos). Armaduras, quando existirem, seguem o mesmo caminho: o custo é o do material de cada peça e o preço usa a mesma função.
31. A forja ao vivo gasta o metal que o ferreiro escolheu, só ao concluir: ferro bruto, o custo cheio da receita (`minerio.CUSTO_DA_PECA`); ferro refinado e aço, metade (arredondada para cima). Sem metal na mochila a peça nem começa, e a mensagem aponta o veio (bruto) ou a fundição (refinado e aço). A fundição (`/api/fundicao`, `minerio.fundir`) faz 1 refinado de 2 brutos (4 moedas de carvão) e 1 aço de 2 refinados (8 moedas): cada passo perde metade, e o carvão sai do mundo. O lote de armas continua gastando só ferro bruto (as três ligas no lote ficam para depois). O primeiro ferro vem do veio: ele é o passo "O que a terra guarda" da jornada, antes da primeira lâmina, e quem já tem ferro ou já forjou o pula. Quem funde forja aço e refinado sem passar pela reputação da oficina (`oficinas.materiais`): decisão do autor pendente. A jornada guarda `v` (versão) e o prêmio do fim vira o fato `fim`: lista de passos que muda não paga duas vezes. Números provisórios.
32. A fornalha só dá ferro refinado a quem forjou 3 peças ao vivo e aço a quem forjou 8 (`minerio.PECAS_PARA_FUNDIR`; peça de lote não conta). É a reputação do ferreiro, por etapas, para o progresso não pular: decisão do autor em 19/12/2026. Quem já tem o metal na mochila o mantém.
33. Os chamados dos moradores abrem depois do passo do veio (`chamados.PRIMEIRO_PASSO = 4`): quem pede peça já sabe de onde sai o metal.

## Como acrescentar

- Receita nova: `ferraria/receitas.py`, com o ferreiro roteirizado tirando nota boa nos dois dispositivos.
- Profissão nova: siga o molde da forja. Gestos registrados, reprodução no servidor, nota por etapa, `Guia` que diz o próximo passo.

## O que falta

- A forja em série usa só ferro bruto. Ferro refinado e aço (que dão raridade ao metal e qualidade à peça ao vivo) ainda não são itens: falta a fundição. Os custos por peça (regra 28) e a reserva dos veios (regra 27) são números provisórios, para calibrar com gente jogando. A tela de bater no veio e de pôr lote de arma está escrita, mas não foi compilada. Falta o botão de vender a peça de lote à Guilda na lista de obras do cliente (a rota existe, regra 30).
- Ferraria e alquimia existem. Falta a tela da bancada no Unreal (moer, despejar, chama, mexer) e novas receitas de alquimia (poções de fôlego, antídotos), que devem seguir as regras 12 a 18.
- O registro e a reprodução ainda são escritos duas vezes (forja e alquimia): o núcleo comum cobre só o que é validação. Uma terceira profissão é a hora de subir o resto para `oficio.py`.
