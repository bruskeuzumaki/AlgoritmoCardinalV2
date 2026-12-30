# Módulos: fronteiras e regras

Cada parte do jogo tem um dono, um documento de regras e uma skill (o roteiro de trabalho que o Claude segue). O objetivo é mexer numa parte sem quebrar as outras.

| Módulo | Cuida de | Regras | Skill |
|---|---|---|---|
| base | tipos, limites da Constituição, catálogo, privacidade | [base](base.md) | (leia o documento) |
| combate | luta, zona viva, gestos, queda e reanimação | [combate](combate.md) | `combate` |
| mundo | economia da vila, criaturas, terreno, marés, estouros | [mundo](mundo.md) | `mundo` |
| profissao | forja, oficinas, equipamento | [profissao](profissao.md) | `profissao` |
| personagem | classes, níveis, habilidades, missões secretas | [personagem](personagem.md) | `personagem` |
| economia | Guilda, mercado, imóveis | [economia](economia.md) | `economia` |
| historia | textos, rumores, vestígios, línguas | [historia](historia.md) | `historia` |
| cardinal | propostas de mudança, Admin, telemetria | [cardinal](cardinal.md) | (leia o documento) |
| plataforma | servidor, rotas, grupos, salvamento | [plataforma](plataforma.md) | `plataforma` |
| cliente | o jogo no Unreal: tela, som, arte, conforto | [cliente](cliente.md) | `cliente` |

## A fronteira é verificada

[`mapa.json`](mapa.json) diz que arquivos são de quem e quem pode usar quem. `testes/test_modulos.py` falha se um arquivo novo não tiver dono ou se alguém importar fora da fronteira. Para mudar a fronteira, mude o mapa de propósito, no mesmo commit, e diga por quê.

## Regras que valem para todos

1. **O servidor decide.** O cliente manda intenção e desenha a resposta. Nunca manda dano, nota, posição final nem recompensa.
2. **Número de equilíbrio tem nome e mora num lugar só**: `constituicao.py` se limita o mundo inteiro, ou o alto do arquivo do módulo se é só dele.
3. **Toda regra nova nasce com teste** e com o motivo escrito no documento do módulo.
4. **Todo sorteio recebe o gerador de fora.** O mesmo começo leva ao mesmo fim.
5. **Nada sem saída.** Falhar custa e muda o mundo, mas sempre resta um caminho.
6. **Segredos não vazam** por mensagem de erro, rota, rumor ou nome de campo.
7. **Campo novo no protocolo só acrescenta.** Tirar ou mudar o sentido de um campo pede versão nova.
8. **Conforto é requisito:** toda função nova diz como se descobre, como se desfaz e o que acontece se a pessoa sair no meio.
9. **Quem joga sabe o que fazer e quer continuar** (premissas do autor, 29/12/2026). Toda etapa responde, antes do código: há sempre uma próxima missão? a tarefa se entende em um segundo? há um porquê? o esforço se sente? o próximo prêmio está à vista? o ofício serve para alguma coisa? o lugar fala sozinho? sobra algo para contar? A etapa só fecha quando o autor joga e diz que deu vontade de continuar, mesmo com todos os testes passando.

## Quando separar de verdade

Hoje os módulos são fronteiras dentro da mesma pasta, e o teste as segura. Depois da primeira versão, cada um vira uma subpasta de `cardinal/`, um por vez, com o conjunto de testes passando entre um e outro. Ordem sugerida, do mais solto para o mais preso: historia, profissao, economia, cardinal, personagem, combate, mundo, plataforma.

Dois pontos a desfazer nesse dia:
- **combate e personagem se usam nos dois sentidos** (`progressao` lê o poder em `combate`, e `combate` lê as classes). A conta de poder deve ir para a base.
- **`servico.py` (mais de 1.300 linhas) faz de tudo.** Cada módulo deve levar as suas rotas, e o serviço só as reúne.
