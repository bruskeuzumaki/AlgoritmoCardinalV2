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
12. Duas árvores, a de combate e a de ofício, e uma não empurra a outra. A pessoa vê por onde passou; no lugar do seguinte há um véu. **Exceção, na escolha da classe** (decisão do autor, 31/12/2026): as habilidades até o nível 8 da classe comum aparecem todas, com o que cada uma faz em palavras claras, porque a escolha não tem volta. O que vem nas qualidades maiores, e a condição para chegar lá, seguem escondidos.
13. As três ferramentas do Aprendiz (Guarda, Fôlego, Passo para o Lado) ficam com a pessoa para sempre. São elas que deixam jogar só.
14. Toda condição de raridade se cumpre sozinho.
15. **Híbrido** (decisão do autor, 18/12/2026): as duas árvores param, uma só cresce no lugar, e cada uma deixa uma **herança** fixa, que é um jeito de jogar e nunca mais força. Ele se oferece quando as duas já são incomuns e viveram juntas; a pessoa lê o preço e escolhe, sem volta. O topo dele fica abaixo do topo de quem seguiu uma classe só. As fichas moram em `mundos/veldrava/hibridos.json`.
16. **Combinações** (o autor decidiu em 18/12/2026 que as classes combinam em grupo; as quatro primeiras, em `artes.py`, foram escolhidas pelo Claude e esperam a validação dele). Uma classe prepara, outra aproveita, e **quem prepara não ganha o bônus que deixou para os outros** (a marca do Caçador, anterior, vale para todos), para que uma classe sozinha continue vencendo o seu campo sem depender de ninguém:
    - Caçador: a presa marcada apanha 12% mais de todos.
    - Guerreiro: o bicho que a investida deixou tonto apanha 20% mais de todos, menos dele (`TONTO_FERE`); chefe fica de fora, como na couraça.
    - Guardião do aço: a Couraça de Ferro chama para ele os bichos que já lutam a 10 m e os reúne; a chuva de fogo ou a Última Fornalha de outro fere o bando reunido 30% mais (`REUNIDO_FERE`). Chefe de Andar não é reunido, e só se puxa bicho que luta com o próprio grupo.
    - Ferreiro: o Reparo de Campo devolve até 25 de calor ao Mago por perto, sem passar de 100 (nunca o faz transbordar); a Sacerdotisa e o próprio Ferreiro não ganham (`CALOR_DO_REPARO`).
    Todo bônus avisa: `criaturas[].reunida` e o evento `combinou`. Ainda falta ensinar os companheiros simulados a usar as duas artes que preparam.

17. **Cada caminho empunha a sua arma** (pedidos do autor, 20 e 31/12/2026). Aprendiz, Guerreiro, Guardião do aço e Ferreiro empunham lâminas; o Mago, o cajado que se forja; o Caçador, o arco; a Sacerdotisa, o sino (`obras.ARMA_DE`), com o mesmo ganho. A peça de outro caminho continua na lista, com `porque_nao`, e pode ser vendida ou dada. Motivo: o Mago aparecia com uma espada "na mão" e o poder dela, segurando um cajado. Por ora as três saem da forja; o Entalhador e o Sineiro continuam no desenho dos ofícios. Quem lutava assim antes da regra deixa de receber o bônus sem perder a peça.

## Os atributos (31/12/2026)

Desenho aprovado pelo autor em 31/12/2026; a conta mora em `atributos.py`, e a medição em `estudos/atributos.py`.

26. **Cinco atributos**: Força, Destreza, Inteligência, Espírito e Vitalidade. Todos começam em 10, e o efeito conta daí. O principal da classe (Força para quem luta com lâmina, Destreza para o Caçador, Inteligência para o Mago, Espírito para a Sacerdotisa) aumenta o golpe em 1% por ponto; a Vitalidade dá 3 de vida. Os outros servem a qualquer classe, para nenhum ponto ir fora sem a pessoa saber: Força, a Guarda segura mais (até 95%); Destreza, o golpe comum sai mais depressa (0,8% por ponto) e o Passo para o Lado volta mais cedo; Inteligência, as outras habilidades voltam mais cedo (1% por ponto); Espírito, o que se cura cura mais. Não há teto por atributo. A sorte fica fora (regra 3).
    **O Guardião do aço é a exceção** (decisão do autor, 31/12/2026): cada ponto de Força dá a ele 0,4% de golpe, e o que ele apanha é dividido por 1 + 0,8% por ponto (`GOLPE_DE`, `DEFESA_DE`). Medido com robô, 48 lutas, distribuição sugerida, no nível 8: dois javalis em 20 s (o Guerreiro, 13 s), com 83% da vida (79%); no nível 1, contra três javalis, o Guerreiro cai sempre, e ele em 73%.
    **O efeito forte é de quem escolhe o atributo em segundo.** No Caçador a Destreza não apressa o golpe comum, e no Mago a Inteligência devolve as habilidades só 0,3% mais cedo por ponto: o principal já dá o golpe, e daria os dois.
    **Jeitos de crescer** (decisão do autor, 31/12/2026: a sugestão mandava sempre pôr no principal e na Vitalidade). O botão "Sugestões" oferece de dois a três, e cada classe só vê os que valem para ela (`JEITOS`, `JEITOS_DE`): Resistente (60% no principal, 40% na Vitalidade), para todas; Ágil (60% no principal, 25% na Destreza, 15% na Vitalidade), no Guerreiro e na Sacerdotisa; Engenhoso (o mesmo, com Inteligência), no Guardião do aço, no Caçador, na Sacerdotisa e no Aprendiz; Feroz (80% no principal, 20% na Vitalidade), só no Mago, que ficaria com um jeito só.
    Regra de aceite: nenhum jeito vence em tudo, e nenhum cai muito mais que os outros. **Exceção conhecida:** no primeiro nível do Mago o Feroz vence as três lutas medidas; do nível 4 em diante ele derruba mais depressa e termina com menos vida. Mede-se com `python3 estudos/atributos.py --jeitos`. No Caçador do nível 8 o Feroz venceria em quase tudo, e por isso não é oferecido; quem quiser pôr tudo na Destreza continua podendo. Quem prova um caminho com o maior atributo igual à segunda escolha dele vê o Feroz no lugar, e dois jeitos que dariam os mesmos pontos aparecem uma vez só. **Falta uma segunda utilidade para a Força** em quem não luta com lâmina: a que se testou (apanhar menos) perde para a Vitalidade.
27. **A qualidade da classe diz quantos pontos cada nível dá** (decisão do autor): Aprendiz e Comum 5, Incomum 7, Rara 10, Épica 14, Lendária 20. Épica e Lendária são o topo da lista. É por aí que as classes superiores fazem diferença.
28. **O ciclo**: ao escolher a classe e a cada qualidade nova, o nível volta a 1 e os pontos já ganhos ficam. O autor viu o risco: com o nível mantido, a troca de qualidade recalculava tudo de uma vez e a pessoa disparava na frente. Na escolha da classe os pontos voltam todos à mão, porque o atributo principal pode mudar; depois, só a Mestra os devolve, por uma moeda por ponto posto, fora de luta. Enquanto se prova um caminho, vale como principal o atributo mais alto.
29. **Missão e inimigo nivelam com a qualidade e o nível, e a experiência é equivalente** (o autor, 31/12/2026: "só para não desmotivar"). Três consequências:
    - a experiência de um bicho olha o nível e a qualidade, e nunca os atributos nem a arma: quem distribuiu bem ou forjou bem não ganha menos;
    - nenhum nível se abre sem criatura à altura dele. `testes/test_atributos.py` (`OConteudoAcompanha`) cobra isso de toda classe em todo nível; hoje passa do Aprendiz 1 à Rara 6. Ao criar a Épica, o teste só passa quando houver bicho para ela;
    - chefe e masmorra se medem com os atributos de quem chega lá, e não com a força do nível. **Ainda não está feito**: com os pontos sugeridos, o golpe de um Comum 8 cresce 45%, e o de uma Rara no topo mais que dobra, então o que foi calibrado antes de 31/12/2026 ficou fácil. O Depósito é o primeiro a medir de novo.
30. Só o Aprendiz para no nível 8. As outras classes terão subida exponencial, com mais níveis (decisão do autor). **Não está no código**: entra com o conteúdo desses níveis, pela regra 29.
    **Em aberto, para o autor:** do Comum em diante a qualidade sobe assim que a condição se cumpre, sem esperar o nível 8, e a pessoa não escolhe a hora. Medido em 31/12/2026: um Guerreiro pode subir no Comum 5 e ficar com 60 pontos guardados, em vez de 75. Direção sugerida: oferecer a subida, e a pessoa aceita quando quiser. No mundo oficial só importa quando o segundo Andar abrir.
31. Personagem que nasceu pronto (sem estrada) não tem pontos, e a janela diz por quê. Quem existia antes dos atributos recebeu os pontos do que já viveu, por distribuir.
32. **Toda habilidade da classe comum funciona com a arma que se recebe ao escolhê-la** (31/12/2026). O Olhar do Armeiro (nível 1) pedia arma incomum e a Couraça de Ferro (nível 2), rara, mas a arma da classe comum conta sempre como comum, forjada ou não: o Guardião do aço passava a classe inteira sem as duas. A exigência saiu, com o sim do autor para a primeira e pelo mesmo motivo na segunda. `testes/test_atributos.py` cobra isso das cinco classes.
33. O texto da tela de escolha mora nos dados: `ficha` em `estrada.json` (papel, como luta, sozinho, em grupo, atenção) e `faz` em `habilidades.json`. `texto` é a voz do mundo; `faz` é a explicação, e só pode citar número pela técnica (`{duracao}`), para nunca mentir depois de um ajuste.
34. **Firmar o Pé** ainda não serve para nada: nenhum bicho empurra. Resolve-se na fatia Depósito, com um empurrão do Rei Golem (sim do autor, 31/12/2026).

Medido em 31/12/2026 com robô, 24 lutas por caso, na distribuição sugerida (60% no principal, o resto na Vitalidade): Aprendiz 8 contra dois javalis caía em 96% das lutas e passou a 0%; Mago contra o golem, de 100% para 4%. **O que não se mediu:** o valor do Passo mais cedo e da Guarda mais forte, porque o robô quase não os usa. Só gente jogando diz.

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
- **Mais vida, menos vida** (Aço Pesado, Aço Leve) viram `toma` (o que apanha), porque a vida máxima é uma só em todo o motor. **Esquiva melhor** vira `corre` (velocidade): o servidor só limita quem corre mais do que isto, e o cliente corre conforme `jogador.estados.corre` (desde 31/12/2026).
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
