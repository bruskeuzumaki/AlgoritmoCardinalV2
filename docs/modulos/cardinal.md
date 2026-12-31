# Cardinal

O motor que observa o mundo e propõe mudanças, e o Admin que decide.

## Regras

1. O Cardinal propõe; só uma pessoa publica.
2. O risco é calculado pela Constituição, não pelo próprio Cardinal.
3. Ele só enxerga dados agregados, com consentimento e grupos grandes o bastante.
3a. A telemetria guarda somas prontas (`Telemetria._somas`), e os eventos crus vão para o arquivo do mundo. Cada soma leva os pseudônimos de quem entrou nela, porque a conta é de jogadores distintos. Pergunta nova que as somas não respondem pede uma soma nova, não a leitura dos eventos. A resposta tem de ser idêntica à conta evento por evento, inclusive na ordem das etapas, que desempata: `testes/test_arquivo.py` guarda a conta antiga como gabarito.
4. Não lê condição de classe secreta, sorte, mercado nem o registro de feitos. O caminho que a pessoa escolheu ao acordar ele lê, só somado (decisão do autor, 18/12/2026).
5. Só propõe com amostra que sustente a conclusão.
6. O observatório só soma: contagem por dia, com consentimento, sem nome, e gente separada de companheiro de teste. Nenhuma regra do jogo depende dele sozinho.
7. Tudo é versionado, tem volta e entra na auditoria.
8. O conselho (`conselho.py`) é a única ponte entre o observatório e o jogo, e só fala de **dificuldade** e **quantidade de criaturas** dos campos de caça (decisão do autor, 17/12/2026). Assunto novo é decisão dele.
9. A decisão só se dá na máquina do servidor, com `python3 conselho.py`. Não existe rota de rede para ela, e não deve existir.
10. Companheiro de teste nunca vira proposta. Com `--treino` se vê o que o Cardinal diria, sem guardar nada.
11. Os campos da vila são de quem começa: nunca ficam mais difíceis que o normal. Endurecer qualquer outro pede muito mais amostra do que aliviar.
12. Depois de uma mudança a conta do campo recomeça, e o resultado é medido contra o que havia antes. O mundo fica sabendo por boato, sem número.
13. O norte (`norte.py`) é o Cardinal olhando o jogo como jogador, à luz das inspirações. Conta o que existe no código, não lê dado de ninguém e não propõe regra: põe em ordem o que falta. O que só a simulação tem vale zero. As metas são palpites do projeto, para a primeira temporada.

14. Dificuldade se julga por quem luta **sozinho** (decisão do autor, 18/12/2026: fora os chefes, o jogo tem de caber em uma pessoa). A luta conta no campo do bicho, e cada pessoa entra com até 20 por dia em cada campo.
15. Contagem omitida por ter pouca gente é silêncio, nunca zero. Lida como zero, 200 quedas de 4 pessoas viravam "quase ninguém cai".
16. Mudou o conselho, roda-se a prova: `python3 estudos/prova_do_cardinal.py 300`, com semente nova. Menos de 80% certas, não entra.
17. O placar (`python3 conselho.py`) conta só mudança aprovada e medida no mundo. Dez medidas com oito acertos abrem a conversa sobre ele aplicar sem o sim do autor; a prova de mentira não abre. Até lá vale a regra 1.
18. O Cardinal não lê a conversa das pessoas, nem conta quem fala com quem. Nada do que se diz entra no observatório.

19. Por caminho, a conta é por bicho e nunca por campo: cruzar as três coisas apontaria pessoas. Grupo com menos de 5 se cala, e se o que se calou dá para achar por subtração, o menor dos outros se cala junto.
20. O que ele sabe dos caminhos vira **aviso**, nunca proposta. E onde um caminho sofre, ele não propõe endurecer, mesmo que a média diga que está fácil.

21. O previsor (`previsor.py`) é uma rede pequena, treinada fora do jogo nas lutas do motor (`estudos/treinar_previsor.py`). Só a conta mora no servidor, em biblioteca padrão. Ele recebe agregados (o bicho do campo, a queda de hoje, quantas pessoas jogaram e o passo) e devolve a queda de depois com faixa. Nunca recebe gente, classe nem conversa. A faixa sai do quanto ele errou em campos de mentira que não treinaram, e mais difícil nunca faz cair menos, por construção. Na treino, `pessoas` é o total que jogou; no jogo é o maior número num dia, que é menor, e por isso cai numa faixa mais larga (mais cautelosa).
22. A previsão vale como mentira até o mundo real dizer. Cada mudança aprovada guarda o que ele previu, e `medir_depois` diz se o real ficou dentro da faixa. Enquanto isso a confiança é "baixa". Treinar de novo é decisão do autor: o arquivo `mundos/<mundo>/previsor.json` é versionado como qualquer conteúdo, e o resultado entra no relatório do Cardinal, que mora no Project.
23. Endurecer um campo só se propõe se a faixa da queda prevista ficar abaixo do que se acha demais (`CAI_DEMAIS`): ele não troca um erro pelo outro.

## A prova, em 18/12/2026

300 mundos de mentira que não serviram para ajustar nada (semente 50000). O gabarito sai do motor de luta.

| | Antes | Depois |
|---|---|---|
| Propostas certas | 60% de 1219 | 97% de 496 |
| Aliviar | 99% | 97% |
| Endurecer | 55% | 98% |
| Pôr mais criaturas | 27% | 96% |
| Campos duros demais que deixou passar | 460 de 678 | 442 de 678 |

Com as contagens por caminho, em 40 mundos com os campos como são hoje, 77 de 81 avisos estavam certos (semente 70000).

O previsor, em 300 mundos novos (semente 91000): o conselho seguiu com 97% de acertos em 482 propostas. Na queda de depois, errou 8,1 pontos em média, contra 10,2 de quem dissesse que nada muda, e o real ficou dentro da faixa em 94% das propostas. Em campos de mentira que nunca viu, a rede erra 3,5 pontos e a regra de um número só, 3,6: **hoje a rede só empata com uma regra de um número só** (e ambas erram menos que "nada muda", 5,3 pontos). A faixa de 90% vale para campos sorteados em geral; os 94% da prova são só dos que viraram proposta. O que a separa da conta é a faixa calibrada, e a vantagem virá quando houver mais coisas para aprender (gente de verdade, mais sinais).

Ele cala muito, quase sempre por falta de gente, e assim deve ser. O que a prova não diz: se gente se comporta como a gente de mentira.

## Como acrescentar

- Sinal novo: entra agregado na telemetria, nunca por jogador.
- Pergunta nova do norte: uma linha em `norte.PERGUNTAS` e a conta em `norte.py`, na raiz. Conta que não vier é erro, não zero.
- O tema `golpes` (31/12/2026) soma, a cada arma forjada que serve a quem a fez, quantos ataques comuns o lobo, o javali e o golem aguentariam. Serve para uma decisão: que metal ou receita deixou um bicho fácil ou duro demais.
- Contagem nova: um `_notar` em `servico.py` e o tema em `observatorio.TEMAS`. Pergunte antes o que se faria de diferente com a resposta; se nada, não conte.
- Proposta nova: diff, evidência, impacto estimado, risco e como medir depois.

## O que falta

- O Aprendiz, sozinho e com a mão dos companheiros de teste, cai em cerca de um terço das lutas com lobos e 60% das com javalis. O aviso existe; a solução é a estrada do Aprendiz até a primeira classe, que ainda não existe no jogo.
- Amostra de gente de verdade: até lá o conselho fica calado, e está certo.
- As margens (`CAI_DEMAIS`, `CAI_DE_MENOS`, `POUCA_CACA`) são palpites à espera de dados.
- O previsor erra sobretudo porque quem jogou é só parte da gente: com poucos jogadores a queda de hoje já vem torta, e nenhuma rede conserta isso.
- O Admin dos contratos simulados ainda é uma política roteirizada. Para o conselho, a tela é a linha de comando.
