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
9. Aparência, núcleo, raridade da peça e palavras não dão poder nenhum. Só a nota dá, e pouco: até 8%, porque técnica tem de valer alguma coisa (decisão do autor).
10. Palavra aparece pelo que a lâmina viveu. O jogo não diz o motivo nem o sentido, e nunca a traduz.
11. A queda gasta a lâmina da mão, e o desgaste só encolhe o pequeno ganho da nota: a peça nunca quebra nem deixa de servir. Quem a forjou a devolve inteira; a de outra mão volta só até certo ponto.

### Alquimia (a segunda profissão: `alquimia/`, núcleo comum em `oficio.py`)

12. O que as duas profissões repartem mora em `oficio.py` (faixas de qualidade, leitura de número e tempo vindos do cliente, ritmo dos toques, defeito). Cada profissão só tem o seu: a física, a sessão, a nota. Motivo: a forja e a bancada recusam o mesmo lixo do mesmo jeito, e uma regra corrigida vale nas duas.
13. Os gestos são moer, despejar, regular a chama, mexer e engarrafar. O servidor guarda os gestos e reproduz do zero, como na forja. O cliente nunca manda temperatura, dose pronta ou nota; o que ele vê é aspecto (parado, vapor, bolhas, fervura, fumaça), textura (grosso, areia, farinha, pó), volume e cheiro de queimado. Motivo: quem aprende olha o frasco, não um número.
14. Uma mão só: dois gestos não se sobrepõem no tempo, e a chama não muda no meio de um gesto. Motivo: no teclado e no mouse ninguém faz duas coisas ao mesmo tempo; quem o fizer é recusado, não premiado.
15. Todo defeito aponta a etapa onde nasceu (moer, dosar, aquecer, mexer, descansar). Fogo alto demais queima o lote (refugo, nota até 25); esquecer um ingrediente limita a 40. O frasco queimado ainda serve, fraco. Nada sai sem saída.
16. O mestre roteirizado passa de 85 nos dois dispositivos, o novato fica abaixo de 55, e a diferença entre mouse e teclado das mãos médias fica abaixo de 4 pontos.
17. Ingredientes vêm do que se caça (gordura do coelho, fel do lobo, cerda do javali) e entram na mochila com a raridade que caiu. Abrir a bancada exige um de cada; só ao fechar o frasco eles saem (o mais simples primeiro, o raro fica). Sair no meio não gasta nada; se o ingrediente sumiu no meio, a bancada fica aberta até voltar.
18. O Óleo de Lâmina devolve 20% do fio de uma obra no campo, e a nota dá até 10 pontos percentuais a mais (como a regra 9: o ofício dá um pouco, nunca o essencial). Não passa do que o campo alcança (regra 11) e não gasta o frasco se a lâmina já está inteira. Cabem 12 frascos; cheia a mochila, a bancada nem abre, para que nada se perca no fim. A saída de quem não tem lâmina para untar é vender à Guilda (custo dos ingredientes, de 0,5 a 1,5 vez pela nota), então o frasco nunca fica sem destino.
19. Só conta trabalho contínuo: entre dois toques, mais de 1,5 s é parar, e o tempo parado não rende nem moagem nem mexida (vale na forja também, pela lixa). Gesto datado do passado só é aceito dentro de 0,4 s, para ninguém corrigir o frasco depois de vê-lo desandar. Motivo: a revisão mostrou que dois toques distantes davam nota de Mestre, e que um `chama` datado 30 s atrás salvava o frasco queimado.

## Como acrescentar

- Receita nova: `ferraria/receitas.py`, com o ferreiro roteirizado tirando nota boa nos dois dispositivos.
- Profissão nova: siga o molde da forja. Gestos registrados, reprodução no servidor, nota por etapa, `Guia` que diz o próximo passo.

## O que falta

- Ferraria e alquimia existem. Falta a tela da bancada no Unreal (moer, despejar, chama, mexer) e novas receitas de alquimia (poções de fôlego, antídotos), que devem seguir as regras 12 a 18.
- O registro e a reprodução ainda são escritos duas vezes (forja e alquimia): o núcleo comum cobre só o que é validação. Uma terceira profissão é a hora de subir o resto para `oficio.py`.
