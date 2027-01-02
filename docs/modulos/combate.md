# Combate

Luta por alvo, luta por gestos, a zona viva e a queda. `zona_viva.py` avança em passo fixo; `combate_gestos.py` refaz a luta a partir dos gestos.

## Regras

1. Só ganha recompensa quem feriu a criatura. Estar perto ou no grupo não basta.
2. Todo golpe pesado tem aviso e pode ser interrompido.
3. Sozinho, quem cai volta à vila em 5 s. Com aliado de pé, espera até 30 s e pode desistir quando quiser.
4. Reanimar leva 3 s a até 4 m e para se quem ajuda anda ou apanha.
5. O gesto perfeito vale mais que a tecla, e o teclado nunca fica inviável.
6. Criatura respeita o terreno e desiste a 35 m do seu canto.
7. O servidor recusa o impossível: velocidade, intervalo, alcance e entrada do futuro.
8. Masmorra é uma cópia por grupo, e chefe se vence entendendo a sala, não só batendo. A sala mostra como; o texto não explica.
9. Todos caíram: só a luta do chefe recomeça. As portas abertas ficam abertas.
10. Alguns bichos quase vencidos tentam fugir. Deixar ir é uma escolha de verdade: custa a recompensa, e o mundo repara.
11. Espada guardada não bate sozinha. Guardar a espada é um gesto com sentido na história, não um enfeite.
12. Ser único tem regra própria, e a luta com ele é só um dos jeitos de resolver. O outro o jogo nunca anuncia.
13. **Guardião de Andar** (`silencio.py`): três fases distintas numa tentativa só, e ele muda conforme a vida baixa (decisão do autor, 17/12/2026). A linha de Guardiões é difícil de propósito: cada fase ensina uma regra, e a última castiga quem só decorou as outras.
14. A vida de um Guardião é de cada tentativa: **se todos caem, ele volta inteiro** (decisão do autor, 17/12/2026). Assim ninguém vence um chefe que outros gastaram, e o prêmio é só de quem estava lá e fez alguma coisa. O mundo lembra apenas até onde já se chegou. Um chefe que muda a temporada é de um **assalto** (de 10 a 40 pessoas, com vida, dificuldade e mecânica na medida de quem desce); quem barra os poucos é um golpe que pede muitas mãos, nunca um aviso na porta (decisão do autor, 17/12/2026). Quem cai sem ninguém para levantar fica de fora até a tentativa acabar. Nada que uma pessoa faça o atordoa.
15. Todo golpe que derruba tem aviso no chão ou na tela, com tempo de sair. Difícil não é injusto.
16. O golpe comum nunca depende de ter uma habilidade pronta (pedido do autor, 18/12/2026): botão direito na criatura, ou F, começa a luta. Quem já luta e troca de alvo leva o golpe comum junto, se o novo também o ataca. Bicho que foge só é perseguido por quem mandar de novo: deixar ir continua sendo uma escolha.

17. **Quem se põe na frente** (A1.2, desenho aprovado em 20/12/2026) só protege gente do **grupo**, e toma de verdade: se cai com a parte do aliado, cai. Para de valer se ele se afasta mais do que o `raio` ou cai. O escudo (Sino de Alerta) é de qualquer pessoa por perto e segura **um** golpe, até o limite; golpe segurado por inteiro não vira ferida nem número.
18. **Ficar** deixa 1 de vida e some com o tempo: depois, cai como qualquer um. **Firme** é a única porta contra empurrões (`_empurrar`); hoje só o Rei Golem empurra (regra 34), e quem criar outro empurrão passa por ela.
19. **Provocar** não vale em chefe nem em bicho que luta com outro grupo. Provocar não fere, então não rende recompensa.
20. Em chefe, o que prende ou atrasa dura **um quarto** (lento, laço, armadilha) e a pancada que deixa tonto não pega; o que fere em tique (queima, chão) vale inteiro. O que enfraquece (esfriar) também cai a um quarto, e a armadilha não acorda nem prende chefe. A queima fere o Guardião pelo `_ferir` dele; o chão não queima se quem o acendeu caiu.
21. **Armadilha** ninguém vê: não anuncia `arte`, e só quem a deixou a recebe no retrato. No máximo duas por pessoa, bicho manso não gasta, e some com quem a deixou. O que **fere em tique** (queima, chão que queima) fere em nome de quem acendeu: rende recompensa a ele, e para quando ele sai da zona.
22. **Três quedas por luta de chefe** (A1.4, decisão do autor, 20/12/2026, com a mudança de 20/12 à tarde: conta a queda, não a levantada). Vale no Depósito (enquanto o Rei Golem luta) e no salão do Guardião (enquanto ele luta), nunca em bicho de campo nem no Cavaleiro. Cada queda da pessoa conta (`Jogador.quedas`), seja ela levantada por um aliado (mão ou Chamar de Volta, os dois por `_erguer`) ou volte renascendo sozinha: a terceira (`QUEDAS_MAX`) a deixa `fora_da_luta`. Assim uma equipe sem força para vencer o chefe não o desgasta caindo e voltando sem fim: são no máximo três vidas por pessoa. Quem fica de fora não é mais levantada, renasce na chegada em `RENASCER_SOZINHO` s e não passa de `_limite_da_luta()` (nem por investida, passo ou recuo: `_fora_do_limite`) até a luta acabar, isto é, o chefe cair ou se recolher (a vida dele volta inteira). O saque de quem já feriu o chefe continua (`participantes`/`fizeram`). Sair e voltar no meio da luta não zera a conta (`_contas_da_luta`). A palavra dada ao Cavaleiro ainda encurta o tempo de levantar, mas não muda o limite. O retrato traz `jogador.levantadas_restam` (quantas quedas ainda dá para ser socorrido: 2, 1, 0; nulo fora de luta de chefe), `jogador.fora_da_luta` e `outros[].levantavel`; o evento `reanimado` traz `restam` e o `derrota` traz `sem_levantar` na última queda.
23. **Criatura com trato próprio** (30/12/2026): `Criatura.trato` cuida do passo e do golpe especial dela no lugar da zona (`cinzal.py`). `piso` é a vida de que ela não passa para baixo; nos estados `mancando` e `deitada` (`RENDIDAS`) não é alvo e não leva dano; em `oculta_ate`, também não.
24. O **salto** da loba se escapa sempre com o Passo para o Lado, a qualquer hora do aviso, e só volta quando a recarga dele já pode ter voltado (`SALTA_CADA`). Com o salto a cada três golpes, quem jogava certo ainda levava um em cada três: ferramenta que acabou de ser ensinada tem de responder. Correr de lado também escapa. Depois de errar, ela fica 2 s sem reação.
25. **A vida máxima é de cada pessoa** (`Jogador.vida`, 31/12/2026), e não mais 100 para todos. O que era "x de vida" e custa à própria pessoa (queimar calor, descansar) vale em proporção (`_medida`).
26. **Lutas da regra velha** (`_regra_velha`): o Guardião da Pedreira e o Cavaleiro da Dívida foram medidos com 100 de vida e sem atributos, e a luta do Guardião não muda no MVP. Ali o golpe não sente os atributos, e o dano e a cura crescem com a vida da pessoa: a barra maior não compra tempo. Luta nova **não** entra nesta regra; mede-se com atributos.
27. **Duas defesas não se somam nem se estragam** (`_defender`, 31/12/2026): vale a mais forte, e a outra espera com o tempo que lhe sobrar. Antes, a Couraça (40%) usada durante a Muralha (60%) piorava a defesa da pessoa.
28. **O golpe comum se conta da hora em que devia ter saído** (`_desde`, 31/12/2026), e não do passo da zona em que saiu. A zona anda de 0,05 em 0,05 s, e todo intervalo subia para o múltiplo seguinte: um ganho de até 2,5% no ritmo não mudava nada.
29. **Vida e dano aparecem vezes dez** (`previsao.NA_TELA`, sim do autor em 01/01/2027): a luta não muda, e a diferença entre duas notas passa a caber no número. O servidor já multiplica o que é resumo (`dano` da arma, da oficina e do companheiro, os efeitos dos atributos); o que é da luta (`hp`, `valor` dos eventos) vai na medida de sempre, e o cliente multiplica ao escrever (`Leitura::NaTela`).
30. **No Depósito, o bicho cresce com o grupo sem perder a conta** (01/01/2027). Ele ganha 70% de vida por pessoa a mais ao entrar na luta, e cresce junto se alguém chega no meio; nunca encolhe. Até então, quem o acordava ferindo de longe o deixava com a vida de uma pessoa só: num grupo de três, a barra caía para menos de 40% no primeiro golpe, e ele lutava com um terço da vida.
31. **A força do Depósito: 1,6 de vida e 1,2 de golpe** (`VIDA_DAQUI`, `MAO_DAQUI`, 01/01/2027). Com 2,0 e 1,5 o autor jogou com um Guerreiro, entendeu tudo e **não venceu o Rei Golem**. Quem nunca viu o jogo precisa vencer, então a força desceu. Medido com `estudos/deposito.py`, a dupla de verdade e um jogador simulado que erra (`ELA=gente`: demora a reagir, não vê uma em cada três pancadas, esquece a coluna metade das vezes), limite de 8 minutos:
    - **Ferro bruto nos três:** 14 vitórias em 14, nas cinco classes, de 131 a 327 s.
    - **Armas da estrada, uma luta por classe:** Guardião, Caçador e Sacerdotisa vencem, de 281 a 312 s; Guerreiro e Mago, não. Forjar corta a luta quase pela metade, e é aí que se sente, mais do que em ganhar ou perder.
    - Com 2,0 e 1,5, o mesmo jogador vencia com o Guerreiro e perdia com o Mago. O simulado é régua, e não pessoa: se o autor ou um convidado não vence, a régua está errada.
    - `servidor.py --deposito-facil` deixa os bichos de lá com um décimo da vida, para conferir o final. Só em mundo de teste.
32. **O que some da tela some do mapa do servidor** (01/01/2027). A coluna que cai no salão do Rei Golem deixa de segurar passo, flecha e magia (`masmorra.por_colunas`), e volta a segurar se ele a reergue. O autor: atrás da coluna quebrada, o jogo dizia que havia algo no caminho. Cada Depósito tem o seu chão, e a dupla atualiza o dela pelo retrato.
33. **Conta fechada, o golpe letal do Rei Golem** (aprovado em 01/01/2027; `masmorra._fechar_a_conta`). Depois que ele perde um terço da vida, e de novo 45 s depois de cada uma, ergue os braços, as tochas do salão se apagam uma a uma e o teto desce. Escapa quem tem uma coluna de pé entre si e ele (`masmorra.abrigado`: servidor, tela e dupla fazem a mesma conta).
    - **Aviso:** 4 s, ou mais, se a coluna que resta está longe. Ninguém morre por falta de tempo de correr.
    - **A primeira é lição**, por pessoa e por descida: tira metade da vida, e ela fica de pé. Da segunda em diante derruba, e nem guarda nem escudo seguram. O Ficar do Guardião segura.
    - **Quem se abriga ganha uma abertura:** a couraça racha como na pancada, e a coluna não se gasta. Por isso vale guardar a última.
    - **Quem conta é quem estava de pé no salão quando ele ergueu os braços.** Quem entra depois, ou caiu e foi levantado no meio, não leva. Sair pela passagem não é abrigo. Ele não sai do lugar enquanto fecha a conta, e o abrigo se mede daquele ponto.
    - **A tela diz a resposta** ("Vá para trás de uma coluna", mais o anel dourado): exceção à regra 8, aprovada pelo autor, porque o golpe é letal.
    - **Sem coluna de pé, ele não faz o golpe.** Golpe letal novo segue estas mesmas regras: aviso, resposta que qualquer classe dá, e a primeira vez é lição.
34. **A braçada empurra** (sim do autor em 31/12/2026; `masmorra._cair_a_bracada`). Um em cada quatro golpes comuns do Rei Golem avisa por 1 s e joga 4 m para trás quem está perto. Para na parede, na coluna e na porta. Firmar o Pé segura no lugar; o golpe em si dói igual.

35. **Risco no chão, o golpe letal do Risca-Chão** (aprovado em 30/12/2026; `risca_chao._riscar`). Ele toma distância, o fogo corre pelo chão até uma pessoa da luta por 2,4 s, e ele dispara, ganhando força enquanto corre.
    - **Escapa quem corre na direção dele:** nos primeiros 9 m da corrida ele não derruba ninguém. A linha acompanha a pessoa: correr de lado ou para longe não adianta, nem o Passo para o Lado, que leva para longe. De onde ele para até o trecho seguro dá 1,4 s de corrida: sobra um segundo para entender.
    - Segue a regra dos letais (33): a primeira vez, em cada tentativa, tira metade e não derruba; guarda e escudo não seguram; o Ficar segura. Quem tem a Marca não recebe lição.
    - Se não pega ninguém, a lâmina crava: 5 s preso, apanhando 50% a mais. Abaixo de 40% da vida, risca mais vezes.
    - **Pedra no caminho protege quem está atrás dela** (aprovado pelo autor em 01/01/2027), mas não dá a abertura: ele para, e a lâmina não crava. Encostar numa pedra não impede o risco de começar.
    - O risco começado vai até o fim: sair do alcance dele no meio não desfaz a luta.
36. **Bicho único no campo aberto conta as quedas de cada pessoa** (`ZonaViva.unico`), como os chefes de masmorra (regra 22), sem mexer com quem está no mesmo campo e não luta com ele. Na terceira, ela não o fere mais nem é levantada, e ele passa por ela sem tocar. Só conta a queda que foi dele.
    - De fora da arena (`LARGA_A`, 62 m do meio) ninguém o fere: a tela manda chegar mais perto.
    - A vida cresce com quem luta de verdade (`PARTICIPOU`, 1% da vida dele em dano ou em cura de quem luta). É a mesma conta que diz quem leva a Lasca: quem só cura também leva.
37. **Força do Risca-Chão** (medida com `ERRO=0.35 python3 -m estudos.risca_chao CLASSES NIVEL METAL 10`: dez lutas por caso, jogador simulado que reage em 0,4 a 0,9 s e erra um risco em cada três): vida de 34 mil até três pessoas, 46 mil para quatro e cinco, mais 9 mil por pessoa além disso. O golpe comum tira de 17% a 23% da vida; a cabeçada, metade, e atira a 5 m.
    | Grupo | Vence | Dura |
    |---|---|---|
    | As cinco classes, nível 8, aço | 10 em 10, com 2 quedas | 4 min e meio |
    | As cinco, nível 4, ferro refinado | 10 em 10, com 5 quedas | quase 8 min |
    | As cinco, nível 1, ferro bruto | nenhuma: o tempo acaba | |
    | Três com Sacerdotisa, nível 8, aço | de 6 a 8 em 10 | 6 min |
    | Três sem Sacerdotisa, nível 8, aço | 0 ou 1 em 10 | |
    | Uma pessoa, nível 8, aço | nenhuma; tira de 5% a 7% dele antes de cair | |
38. **O "golpe pesado" que a Lasca da Lâmina e a Pedra da Conta olham** passa por `_sob_golpe` e `_empurrar` (artes.py). Golpe novo que avisa antes entra no primeiro; golpe novo que empurra passa pelo segundo. O que fere aos poucos chama `_ferir` com `em_tique`, e não gasta a Lasca.
39. **Quem lê parado fica em paz** (aprovado pelo autor em 02/01/2027; `ZonaViva._em_paz`). No campo aberto, com uma janela aberta e sem sair do lugar há um segundo, bicho nenhum **começa** briga com a pessoa.
    - **A paz nasce só onde nenhum bicho bravo já repararia na pessoa, e acaba quando ela sai do lugar** (o autor, 02/01/2027: abrir o menu antes e sair andando não pode fazer ninguém atravessar um campo hostil). Também não serve para descansar no meio deles.
    - Quem já está em luta continua em luta: abrir a janela não é escudo. Quem anda, ataca, conjura ou já está metido em luta não tem paz, mesmo com a janela aberta.
    - Não vale em masmorra, nem para o bicho único (`ZonaViva.unico`).
    - Motivo: o visitante de ensaio tentou distribuir pontos seis vezes e escolher a classe três, e um lobo interrompeu quase todas.

- **A previsão** (`previsao.py`, 31/12/2026) é a conta de `zona_viva` sem sorteio e sem habilidade, só com o ataque comum. O dano vai para a tela; os golpes até o bicho cair, só para quem calibra. `testes/test_previsao.py` a compara com a luta de verdade, golpe a golpe: quem mudar o ataque comum, a vida ou o golpe do monstro muda as duas, senão a tela promete o que a luta não cumpre.

## Como acrescentar

- Habilidade nova: `habilidades.py` e a técnica em `combate_classico.py`; ícone e som no cliente; teste de alcance, recarga e interrupção.
- Efeito novo: um `_arte_<efeito>` em `artes.py`, o nome em `habilidades.EFEITOS` e, se o alvo é uma pessoa, em `artes.DE_GENTE`; o que não precisa de bicho vai em `SEM_ALVO`; o que ninguém deve ver quem faz vai em `SILENCIOSAS`. Lista dos efeitos e dos seus campos em `docs/modulos/personagem.md`.
- Criatura nova: ver o módulo mundo.
- Masmorra nova: a planta mora no servidor (`masmorra.py`) e o cliente monta o que recebe; modelos em `gerar_cena.py --masmorra`.
- Guardião novo: calibre com `python3 estudos/guardiao.py 5 40`, que põe grupos de mentira, mais e menos atentos, para tentar cada fase.
- Regra nova: escreva primeiro o teste com a zona parada e o relógio na mão.

## O que falta

- A posição é plana: o servidor não conhece altura. Basta para o campo e para a primeira masmorra, que é de um piso só.
