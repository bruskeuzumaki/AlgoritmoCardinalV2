# Plataforma

O servidor, as rotas, os grupos, o salvamento e o ciclo que chama todos os módulos.

## Regras

1. A chave do personagem nunca aparece para outro jogador; para fora vai o id público.
2. Entrada malformada é recusada inteira, com motivo, e não deixa rastro.
3. Todo acesso ao estado passa pela trava.
4. Personagem e mundo sobrevivem a mudança de código. Mexeu numa classe que vive no mundo? Campo novo com valor padrão, e `testes/test_foto.py` passando sem trocar as fotos antigas.
5. O mundo oficial nunca é refeito. Na dúvida, o servidor não sobe.
6. Rota nova entra em [PROTOCOLO](../PROTOCOLO.md) no mesmo commit.
7. Só biblioteca padrão até uma decisão registrada em [ARQUITETURA](../ARQUITETURA.md).
8. Trabalho de segundos (salvar um mundo antigo) vai para um processo à parte: a trava e o Python são de quem está jogando.
9. Atraso nosso nunca vira castigo para quem joga: ninguém é puxado de volta para onde acabou de passar.
10. Nenhuma fala chega a outra pessoa sem passar pelo filtro (`conversa.py`). O texto recusado não é guardado, e só a conversa denunciada vai para o banco, por no máximo 90 dias depois de julgada.
11. Quem é silenciado nunca fica sabendo.
12. Sussurro ninguém em volta vê: passa pelo mesmo filtro, cada um escolhe de quem aceita, e quem tem menos de três vitórias não sussurra a desconhecido. Canal novo segue as regras 10 e 11, e só nasce quando existe quem fale nele.
13. Toda resposta do servidor sai numa escrita só e sem espera de confirmação (`wbufsize` e `disable_nagle_algorithm` no manipulador): com cabeçalho e corpo em duas escritas pequenas, numa conexão reaproveitada como a do Unreal, cada pedido esperava 40 ms (Linux) a cerca de 200 ms (Windows), e isso em TODA ida ao servidor, mesmo local. Quem escreve aos poucos (o fluxo de eventos) dá `flush()` a cada passo. `testes/test_latencia_http.py` mede.

14. O salvamento do mundo tira a foto inteira com a trava na mão (`Servico._salvar`), e todo pedido espera por ela. A foto cresce com os dias do mundo (medido em 27/12/2026: cerca de 2,5 KB por dia; no dia 5000 segurava o jogo por 0,22 s, e por conta ficaria perto de 1,7 s no dia 37000). Quando segura mais que `TRAVA_LENTA` (0,5 s), o servidor avisa no terminal com `[salvando]`. Num mundo oficial, onde um dia dura uma hora, isso leva anos para pesar; num mundo de teste acelerado (`--dia-em`), aparece como pedidos de 2 s. O conserto de fundo (guardar o histórico que só cresce de forma incremental, fora da foto) mexe em `foto.py` e na arquitetura, e é decisão do autor.

## Como acrescentar

- Teste a rota por HTTP de verdade, não só a função.
- Mediu desempenho? Anote máquina, jogadores e criaturas.

## O que falta

- Grupos não são salvos. Ver as decisões 4 e 6 em [ARQUITETURA](../ARQUITETURA.md).
