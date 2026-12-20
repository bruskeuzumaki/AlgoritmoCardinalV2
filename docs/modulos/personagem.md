# Personagem

Classes, árvore, níveis, habilidades, missões secretas e desavenças.

## Regras

1. Condição de classe secreta nunca aparece, nem em mensagem de erro.
2. O híbrido é escolha explícita e sem volta, com a perda dita às claras.
3. A sorte só mexe na qualidade do saque e fica fora dos atributos.
4. Matar monstro fraco não sobe nível.
5. Raça não dá poder: muda conversas, portas e nomes.
6. Desavença sempre tem caminho de reparação e nunca trava forja, mercado ou caça.
7. Título é reconhecimento, não atributo.
8. Todo caminho precisa de uma escolha que só ele faz. O mago arrisca a própria vida pelo calor guardado; o caçador decide onde os outros ferem; a sacerdotisa decide quem fica de pé. Caminho que é só "outro jeito de bater" não entra.
9. Quem fere de longe bate menos parado do que quem está perto do perigo. Quem cura também fere, para poder andar só.

10. **Todos acordam como Aprendiz** (decisão do autor, 18/12/2026). Caminho pronto só nasce em mundo de teste, para companheiros e ensaios; o oficial recusa. Quem já existia continua como estava.
11. Escolher um caminho não sobe a raridade: a primeira classe é **comum**. Incomum e rara vêm de condição que o jogo não conta, e recomeçam o nível. Nenhum degrau começa mais fraco do que o anterior terminou (`estrada.FORCA`).
12. Duas árvores, a de combate e a de ofício, e uma não empurra a outra. A pessoa vê por onde passou; no lugar do seguinte há um véu.
13. As três ferramentas do Aprendiz (Guarda, Fôlego, Passo para o Lado) ficam com a pessoa para sempre. São elas que deixam jogar só.
14. Toda condição de raridade se cumpre sozinho.
15. **Híbrido** (decisão do autor, 18/12/2026): as duas árvores param, uma só cresce no lugar, e cada uma deixa uma **herança** fixa, que é um jeito de jogar e nunca mais força. Ele se oferece quando as duas já são incomuns e viveram juntas; a pessoa lê o preço e escolhe, sem volta. O topo dele fica abaixo do topo de quem seguiu uma classe só. As fichas moram em `mundos/veldrava/hibridos.json`.
16. **Combinações** (o autor decidiu em 18/12/2026 que as classes combinam em grupo; as quatro primeiras, em `artes.py`, foram escolhidas pelo Claude e esperam a validação dele). Uma classe prepara, outra aproveita, e **quem prepara não ganha o bônus que deixou para os outros** (a marca do Caçador, anterior, vale para todos), para que uma classe sozinha continue vencendo o seu campo sem depender de ninguém:
    - Caçador: a presa marcada apanha 12% mais de todos.
    - Guerreiro: o bicho que a investida deixou tonto apanha 20% mais de todos, menos dele (`TONTO_FERE`); chefe fica de fora, como na couraça.
    - Guardião do aço: a Couraça de Ferro chama para ele os bichos que já lutam a 10 m e os reúne; a chuva de fogo ou a Última Fornalha de outro fere o bando reunido 30% mais (`REUNIDO_FERE`). Chefe de Andar não é reunido, e só se puxa bicho que luta com o próprio grupo.
    - Ferreiro: o Reparo de Campo devolve até 25 de calor ao Mago por perto, sem passar de 100 (nunca o faz transbordar); a Sacerdotisa e o próprio Ferreiro não ganham (`CALOR_DO_REPARO`).
    Todo bônus avisa: `criaturas[].reunida` e o evento `combinou`. Ainda falta ensinar os companheiros simulados a usar as duas artes que preparam.

17. **A lâmina é arma de quem luta com espada** (pedido do autor, 20/12/2026). Só Aprendiz, Guerreiro, Guardião do aço e Ferreiro empunham lâminas forjadas. Mago (cajado), Caçador (arco) e Sacerdotisa (sino) ficam com a arma básica do caminho e sem o bônus de arma forjada; a lâmina continua na lista, com `porque_nao`, e pode ser vendida ou dada. Motivo: o Mago aparecia com uma espada "na mão" e o poder dela, segurando um cajado. Isto vale até existirem o Entalhador (cajados e arcos) e o Sineiro (sinos), já no desenho dos ofícios; quem lutava assim antes da regra deixa de receber o bônus sem perder a peça.

## Números da estrada (18/12/2026)

`python3 estudos/caminhos.py --estrada`. Quedas de quem luta sozinho, com a mão dos companheiros:

| | Lobos | Javalis |
|---|---|---|
| Aprendiz, nível 1 | 29% | 47% |
| Aprendiz, nível 3 | 13% | 29% |
| Aprendiz, nível 8 | 10% | 25% |
| Primeira classe comum, nível 1 | 0 a 10% | 0 a 33% |
| Rara | 0% | 0 a 1% |

A Sacerdotisa comum não cai nunca, e o Mago comum cai em 33% com javalis: é o que falta equilibrar.

## Como acrescentar

- Classe nova: `classes.py`; a validação da árvore garante que é alcançável.
- Todo caminho tem a sua guarda: a postura com que segura a espada e os dois golpes comuns que mais usa. O servidor manda o caminho em `postura`, e a tabela `Guardas`, em `cliente-unreal/Source/Cardinal/BonecoAnim.cpp`, diz como o corpo fica. É só aparência, sem poder.
- Caminho jogável novo: `mundos/veldrava/caminhos.json`, e as habilidades em `mundos/veldrava/habilidades.json`. Regra que ainda não existe vira efeito em `artes.py`. Meça com `python3 estudos/caminhos.py` (sozinho) e `estudos/guardiao.py` (assalto).
- Raça nova: língua e nomes em historia, diálogos e aparência no cliente, nenhum número.

## O que falta

- Do épico para cima, só na simulação. O segundo ofício também.
- O nível do Ferreiro só conta para a raridade que ele alcança; ainda não muda a forja em si.
- O Guardião do aço não aprende nada novo ao virar incomum.
- As raças ainda não estão no código.
