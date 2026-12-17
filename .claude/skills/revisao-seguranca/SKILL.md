---
name: revisao-seguranca
description: O que procurar sobre trapaça, dados pessoais, mundo oficial e segredos da história antes de convidar gente de fora.
---

# Revisão de segurança

Comece pela skill `revisao`. Ninguém aqui ataca servidor dos outros: só o nosso, ligado na própria máquina.

**Trapaça**
- O que aconteceria se o cliente fosse reescrito por alguém mal-intencionado? Dano, nota, prêmio, distância e tempo são contas do servidor.
- Pedido repetido, fora de ordem ou no lugar de outra pessoa (id de zona, forja ou luta que não é dela).

**Pessoas**
- A chave do personagem nunca sai para outro jogador, nem em registro de erro.
- Dado de uso só com consentimento, somado e sem nome (`cardinal/observatorio.py`). Grupo pequeno demais não aparece.

**Mundo oficial**
- Algum caminho apaga, refaz ou troca a história? Na dúvida, o servidor não sobe.
- O banco só é aberto se for nosso: foto antiga usa um formato que executa código.

**Segredos**
- Mensagem de erro, rota, nome de campo, mapa ou dica conta o que o jogador deveria descobrir?
- `docs/NUCLEO.md` guarda a história inteira: nada dele aparece no README nem no que vai para o cliente.

**Antes de abrir para fora** (hoje só roda na própria máquina)
- Conexão cifrada, entrada com conta, limite de pedidos por pessoa, limite de personagens novos, cópia de segurança fora da máquina. Ver a decisão 6 em `docs/ARQUITETURA.md`.
