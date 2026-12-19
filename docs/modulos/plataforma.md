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

## Como acrescentar

- Teste a rota por HTTP de verdade, não só a função.
- Mediu desempenho? Anote máquina, jogadores e criaturas.

## O que falta

- Grupos não são salvos. Ver as decisões 4 e 6 em [ARQUITETURA](../ARQUITETURA.md).
