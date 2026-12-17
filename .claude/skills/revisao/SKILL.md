---
name: revisao
description: Roteiro de revisão de código do Algoritmo Cardinal: por onde começar, o que conferir, como classificar e onde anotar os achados. Use quando pedirem revisão, auditoria ou caça a defeitos.
---

# Revisão

Revisar é achar o que quebraria o jogo de alguém. Gosto de estilo não é achado.

1. Escolha o recorte: um commit, um módulo ou um risco. Leia `docs/modulos/README.md` e o documento do módulo; cada regra de lá é uma pergunta a fazer ao código.
2. Rode `python3 estudos/revisar.py`. Ele confere sozinho as regras que dá para conferir, inclusive com pedidos malformados por HTTP. Leia cada achado no código antes de acreditar nele: falso alarme se corrige na conferência, não no código.
3. Leia o código com a skill da parte: `revisao-servidor`, `revisao-unreal` ou `revisao-seguranca`. Siga o caminho de um dado do começo ao fim: do clique à tela, do pedido ao banco.
4. Para cada suspeita, escreva a cena concreta: quem faz o quê, em que estado, e o que dá errado. Sem cena, não é achado.
5. Prove. Um teste que falha vale mais que um argumento.
6. Classifique:
   - **grave**: perde progresso ou história, derruba o servidor, trava o jogo, entrega segredo ou deixa trapacear.
   - **media**: resultado errado, ou estraga a experiência de alguém.
   - **leve**: custa manutenção.
7. Corrija só o que é seguro e cabe no recorte, com teste em `testes/test_revisao.py`. Mudança de arquitetura, de regra do jogo ou do mundo oficial é do autor: anote como aberto e explique as saídas.
8. Anote em `docs/revisoes/achados.json` (campos: `id`, `quando`, `modulo`, `gravidade`, `situacao`, `texto`, `evidencia`, `saida`). Nunca apague um achado; mude a `situacao` para `corrigido` ou `aceito`.
9. Rode `python3 estudos/revisar.py --anotar`, para o histórico mostrar se o código melhora ou piora.

Conta ao autor, nesta ordem: o que foi corrigido, o que depende dele, o que não foi olhado.

Defeito que aparece duas vezes merece uma conferência nova em `estudos/revisar.py`.
