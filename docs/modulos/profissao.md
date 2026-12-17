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

## Como acrescentar

- Receita nova: `ferraria/receitas.py`, com o ferreiro roteirizado tirando nota boa nos dois dispositivos.
- Profissão nova: siga o molde da forja. Gestos registrados, reprodução no servidor, nota por etapa, `Guia` que diz o próximo passo.

## O que falta

- Só a ferraria existe. Antes da segunda profissão, separe o que é comum (registro, reprodução, avaliação) do que é ferro.
