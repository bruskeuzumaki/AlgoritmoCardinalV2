# Base

Tipos comuns, limites e o catálogo versionado. Todos usam; ela não usa ninguém.

## Regras

1. A Constituição (`constituicao.py`) é imutável durante o jogo. Nem o Cardinal nem o Admin passam dos limites dela.
2. O Cardinal só recebe o catálogo de leitura.
3. A base nunca importa outro módulo.
4. Estatística de jogador fica privada por padrão; compartilhar é escolha dele, com prazo.

## Como acrescentar

- Limite novo: acrescente o campo com unidade e motivo no comentário, e um teste que tente passar dele.

## O que falta

- O conteúdo (monstros, receitas, habilidades) ainda é código Python. Ver a decisão 5 em [ARQUITETURA](../ARQUITETURA.md).
