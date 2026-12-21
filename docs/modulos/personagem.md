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

## A árvore do degrau Normal: os efeitos novos (A1.2, 20/12/2026)

Desenho e tabelas por classe: `claude/planejamento/a1-arvore.md` no Projeto (aprovado pelo autor em 20/12/2026). A A1.2 pôs no servidor os **doze efeitos** que a tabela pede e as **trinta habilidades novas** em `mundos/veldrava/habilidades.json`. **A A1.3 (20/12/2026) as distribui**: `estrada.json` dá uma habilidade por nível do Normal (tabela do plano), e os números abaixo são provisórios até a medição da A1.5.

| Efeito | O que faz | Campos da técnica | Onde mora |
|---|---|---|---|
| `lento` | o bicho anda devagar; com `valor`, também bate menos; com potência, também fere | `duracao`, `valor` (quanto bate a menos) | `artes._arte_lento` |
| `firme` | não é derrubado nem empurrado | `duracao` | `artes._empurrar` (a única porta de empurrar) |
| `devolve` | dano e interrompe; se interrompeu um golpe pesado, as outras recargas andam `valor` s | `valor`, `interrompe` | `artes._arte_devolve` |
| `provocar` | o bicho larga quem atacava e vem em quem provocou | `valor` (ameaça a mais) | `artes._arte_provocar` |
| `proteger` | toma para si `valor` (fração) do que um aliado do grupo apanha, enquanto estiver a `raio` m | `valor`, `raio`, `duracao` | `zona_viva._acertar` e `_sofrer` |
| `ficar` | não cai abaixo de 1 de vida | `duracao` | `zona_viva._sofrer` |
| `queima` | fere `valor` do golpe a cada segundo, em nome de quem acendeu | `duracao`, `valor` | `artes._queimar` |
| `armadilha` | fica no chão (`valor` s), prende (`duracao` s) o primeiro bicho bravo que pisar a `raio` m | `valor`, `duracao`, `raio` | `artes._passar_o_que_fica` |
| `rastro` | mostra no retrato os bichos e os únicos a até `raio` m | `duracao`, `raio` | `artes._ver_rastro` |
| `escudo` | segura o próximo golpe de uma pessoa, até `valor` de dano | `valor`, `duracao` | `zona_viva._sofrer` |
| `represa` | passivo: a cura direta (canto e coro) vale até `valor` a mais, quanto mais tempo a pessoa ficou sem curar (cheio em `duracao` s) | `valor`, `duracao` | `artes._represa` |
| `jeito` | passivo: a escolha do nível 7 (ver abaixo) | ficha `jeito` | `artes._refazer_jeito` |

Ajustes em efeitos que já existiam: `area` com `duracao` e `valor` vira um chão que queima por um tempo (Muro de Calor); `area` com `linha` fere tudo numa faixa do corpo até o alcance (Flecha que Atravessa); `colher` com `para_gente` dá o calor a um aliado do grupo que o junta, e sempre chega menos do que saiu (Calor Emprestado); `dano` com `duracao` deixa o bicho tonto, menos o chefe (Pancada no Escudo).

18. **O jeito é jeito de jogar, não força** (decisão do autor, 20/12/2026: a escolha do nível 7). Cada ficha de jeito traz só o que `habilidades.JEITOS` permite (`dano`, `dano_um`, `toma`, `corre`, `alcance`, `ritmo`, `area`, `cura_um`, `cura_area`), cada valor com no máximo `JEITO_MAX` (35%) para cima ou para baixo, e as duas escolhas de uma classe se compensam: o que um dá, o outro troca por outra coisa. Os jeitos que a pessoa tem se somam (multiplicando) em `Jogador.jeito`, refeito em `entrar` e `mudou`. **Que só se escolha um por classe é da estrada (A1.3), não do motor.**
19. A represa e o jeito não se usam: não vão para a barra, e a ficha que os marca como ativos é recusada.

Como o desenho foi traduzido para o motor, e o que ficou de fora de propósito:
- **Mais vida, menos vida** (Aço Pesado, Aço Leve) viram `toma` (o que apanha), porque a vida máxima é uma só em todo o motor. **Esquiva melhor** vira `corre` (velocidade): o servidor só limita quem corre mais do que isto, então o cliente precisa ler `jogador.estados.corre` (A1.6).
- **Muralha** usa o efeito `guarda` (que já existia) e não o `defesa`, porque o `defesa` também reúne o bando, que é da Couraça. "Pela frente" não existe: o servidor não conhece para onde o bicho olha.
- **Brecha** vale em qualquer bicho: o "tonto" do texto não é exigido (a A1.5 decide se o exige).
- **Nota Grave** convive com a Nota Aguda, que continua interrompendo: quem já tinha não perde nada.
- **Únicos** no rastro: o bicho errante e os chefes.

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

### A estrada do Normal (A1.3, 20/12/2026)
20. **Uma habilidade por nível** do 1 ao 6 e no 8, em `estrada.json` (`aprende`). Ficaram no Normal as que a tabela desceu (Lâmina Ressoante, Couraça, Laço, Salto, Coro, Chamar de Volta, Chuva de Forja); a Última Fornalha segue na Rara. Quem já está num degrau acima sabe tudo do Normal. **Desvio da tabela, decidido pelo autor (20/12/2026):** o Passo de Cinza do Mago fica no nível 1 (a tabela punha no 2), porque sem ele o Mago do nível 1 ficava mais lento (lobo ×1: 10,5 s → 14,6 s, `estudos/arvore_normal.py`); o nível 2 do Mago fica sem habilidade nova. A1.5 ajustou também números: Golpe de Abertura 10%, Corte Baixo 0,2, Lâmina Ressoante 0,7, Flecha que Atravessa 0,4, Nota Grave 0,55, Salto para Trás recarga 16 s (medição: `estudos/arvore_normal.py`).
21. **O jeito do nível 7** (`jeitos`, dois por classe) é escolha da pessoa (`POST /api/estrada {acao:"jeito", caminho:<id do jeito>}`), vale um por vez, pode ser trocado sem custo e não vai à barra (é passivo). Só se escolhe a partir do nível 7 do Normal, nunca no Aprendiz nem no híbrido.
22. **Teto do Andar**: a condição de raridade vale a qualquer hora, mas o degrau só sobe quando o Andar seguinte existe (`ANDAR_DO_DEGRAU`: Incomum no 2, Rara no 3). No mundo oficial o servidor passa `_andar_aberto()` (1, ou 2 com `guardiao.ANDAR_DE_BAIXO`); em mundo de teste nada espera. Quem já cumpriu sobe na primeira experiência que ganhar depois da abertura. **Não há anúncio do mundo ainda.**
23. **Maestria**: no topo do degrau a experiência vira `maestria` (`MAESTRIA`: três títulos, 40, 120 e 260), nunca poder. As variantes de habilidade que o plano cita ainda não existem: só título. O híbrido não enche maestria (a árvore dele tem outro topo), e quem funde sem ter escolhido o jeito não escolhe mais.
24. **Em aberto para a A1.6:** com tudo aprendido o Normal 8 tem 10 a 11 artes ativas (o Mago, 12 na Rara), e `barra_de_habilidades` não corta nada. Quantas o cliente comporta é decisão do Unreal; os testes de `test_estrada.py` aceitam até 14 até lá.
25. **Custo dos níveis do Normal:** `estrada.CUSTO["normal"]` é a tabela base vezes `RITMO_DO_NORMAL` (3,0 em 20/12/2026 e 2,0 em 21/12/2026, depois de o autor testar e achar lento; decisão dele): 432 de experiência no degrau inteiro, em vez de 216. Medido com bot (`estudos/horas_normal.py`), só caçando um bicho, cada nível leva de 0,1 a 0,4 hora (estimativa com fator 3; com 2 é cerca de um terço a menos); a meta do plano é de 4 a 6 horas por nível, e o resto deve vir de conteúdo (jornada, pedidos, masmorras, anéis 2 e 3). Motivo: subir o custo sem haver o que fazer vira moer o mesmo bicho; por isso o fator é um só, para subir de novo conforme o conteúdo chega. O Aprendiz não mudou.
