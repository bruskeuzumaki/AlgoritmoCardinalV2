# Base

Tipos comuns, limites e o catálogo versionado. Todos usam; ela não usa ninguém.

## Regras

1. A Constituição (`constituicao.py`) é imutável durante o jogo. Nem o Cardinal nem o Admin passam dos limites dela.
2. O Cardinal só recebe o catálogo de leitura.
3. A base nunca importa outro módulo.
4. Estatística de jogador fica privada por padrão; compartilhar é escolha dele, com prazo.

5. O conteúdo de um mundo mora em `mundos/<mundo>/` e entra por `acervo.py`, que recusa ficha torta dizendo o que há de errado. O núcleo não pode depender de um nome de Veldrava: outro jogo é outra pasta, escolhida por `CARDINAL_MUNDO`.

## Como acrescentar

- Criatura, contrato ou chamado novo: uma linha em `mundos/veldrava/*.json`, e os testes. Não precisa programar.

- Limite novo: acrescente o campo com unidade e motivo no comentário, e um teste que tente passar dele.

## O que falta

- Receitas, habilidades, vestígios e falas ainda são código Python. Ver a decisão 5 em [ARQUITETURA](../ARQUITETURA.md).
