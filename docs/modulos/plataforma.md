# Plataforma

O servidor, as rotas, os grupos, o salvamento e o ciclo que chama todos os módulos.

## Regras

1. A chave do personagem nunca aparece para outro jogador; para fora vai o id público.
2. Entrada malformada é recusada inteira, com motivo, e não deixa rastro.
3. Todo acesso ao estado passa pela trava.
4. Personagem é salvo em JSON e sobrevive a mudança de código.
5. Rota nova entra em [PROTOCOLO](../PROTOCOLO.md) no mesmo commit.
6. Só biblioteca padrão até uma decisão registrada em [ARQUITETURA](../ARQUITETURA.md).

## Como acrescentar

- Teste a rota por HTTP de verdade, não só a função.
- Mediu desempenho? Anote máquina, jogadores e criaturas.

## O que falta

- A foto do mundo é descartada quando o código muda. Grupos não são salvos. Ver as decisões 3, 4 e 6 em [ARQUITETURA](../ARQUITETURA.md).
