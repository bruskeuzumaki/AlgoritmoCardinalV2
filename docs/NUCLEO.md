# O núcleo: como o mundo funciona por dentro

> Documento de referência, escrito ao longo do projeto: cada seção registra uma regra, o motivo dela e os limites
> conhecidos. Para rodar o jogo, comece pelo [README](../README.md). As rotas do servidor estão em
> [PROTOCOLO](PROTOCOLO.md) e os números das simulações em [SIMULACAO](SIMULACAO.md).

O primeiro marco do projeto foi provar, em pequeno, que um mundo de jogo pode **observar a si mesmo e propor
melhorias** sem que o algoritmo vire dono das regras: uma vila, um recurso (ferro), duas facções, uma Guilda.
Tudo o que veio depois (classes, forja, combate, zona viva) foi construído em volta desse ciclo.

Só biblioteca padrão do Python 3.10+. Nada para instalar.

```bash
python3 demos/demo.py                              # ciclo de 120 dias (seed 7) + guard-rails + privacidade
python3 demos/demo.py --seed 3 --dias 90 --completo
python3 -m unittest discover -s testes -t .       # todos os testes (2 a 3 minutos)
```

A demo grava em `saida/`: `cronica.md`, `serie.csv`, `propostas.json`,
`auditoria.json`, `catalogo_historico.json`.

## O ciclo

```
 Simulação ──necessidade──▶ Guilda ──pedido──▶ jogadores ──eventos──▶ Telemetria
     ▲                                              │                     │
     │                                    falhas reais e coletivas        │ agregados (k-anonimato)
     │                                              ▼                     ▼
     └──────── Consequência (facções) ◀──── Motor de Consequências   Motor de Propostas
                                                                          │ proposta (diff + evidência + risco)
                                                                          ▼
                                                              Admin ──aprova──▶ Catálogo (versionado)
```

Dois laços: o **narrativo** (o mundo reage às falhas) e o **evolutivo** (o
sistema sugere melhorias). O Admin só participa do segundo.

## Onde está cada decisão do projeto

| Decisão | Onde |
|---|---|
| Regras só mudam com confirmação de um Admin | `admin.py`; o Cardinal só recebe `LeitorCatalogo` (sem `publicar`) |
| Jogadores e o próprio Cardinal não passam das regras | `constituicao.py` (imutável; valida e classifica propostas) |
| O jogo não pode virar "autoconsciente" | o Cardinal não edita a Constituição, não cria efeito irreversível e não define o próprio risco |
| Missões nascem de pedidos (Guilda) | `guilda.py`: o pedido vem de uma `Necessidade` da simulação |
| Qualidade antes de quantidade | `conteudo.py`: modelos escritos à mão; o Gerador só varia parâmetros |
| Estatísticas privadas, mostradas só se o jogador quiser | `privacidade.py`: perfil isolado, compartilhamento granular, com prazo e assinado |
| Pedido não atendido muda o mundo (estilo Overgeared) | `consequencias.py` |
| Evoluir junto com o hardware | o núcleo só fala por dados; o cliente (VR) não está acoplado |

### As consequências, em detalhe

- **Coletivas**: contam falhas agregadas numa janela de dias, nunca de um jogador.
- **Ignorado ≠ falhado**: `expirou_sem_ser_visto` não conta. `falhou` e
  `expirou_visto_e_recusado` contam.
- **Aviso antes do efeito**: rumores (e a tensão sobe) antes de a facção mudar.
- **Contrapeso**: facção acima do limiar gera resistência diária (uma por
  facção, vale a mais forte), então não há espiral de morte.
- **Limites da Constituição** e efeitos **reversíveis**.

### O Motor de Propostas

Cada proposta traz: o diff campo a campo, o motivo, a evidência (com
intervalo de confiança de Wilson), a estimativa de impacto e o risco.

- Só propõe quando o **limite inferior** do intervalo de confiança já indica
  problema (amostras pequenas enganam).
- O risco **real** é calculado pela Constituição; o declarado pelo Cardinal é
  só informativo. Baixo e médio: 1 aprovação. Alto: 2 Admins diferentes.
- Depois de aprovada, `avaliar_aplicacao` compara o antes e o depois por versão.
- Tudo é versionado, tem rollback e entra numa auditoria encadeada por hash.

## O que é simulado, e o que isso significa (leia antes de tirar conclusões)

- **Os jogadores são sintéticos** (`jogadores.py`). Habilidade, paciência e
  atividade são sorteadas. Os resultados da demo mostram que **a máquina
  funciona**, não que o design de missões é bom: isso só vem de jogadores reais.
- **Os números são marcadores**: janelas, limiares, deltas, recompensas.
  Foram calibrados para o ciclo ficar visível, não para equilibrar um jogo.
- **O conteúdo inicial é deliberadamente cru** (a estrada com distância 0.9 é
  longa demais) para o Motor de Propostas ter o que corrigir.
- A demo tem uma **semana de baixa atividade** (dias 20 a 40) que provoca as
  falhas. O Cardinal não sabe o motivo; só vê pedidos falhando.
- A estimativa de impacto é uma **hipótese** (proporcionalidade) e se declara
  de baixa confiança. Na demo o previsto (0.34) ficou perto do observado (0.33),
  mas com amostra pequena isso pode ser coincidência.
- O texto das missões vem de templates. Em produção uma IA generativa poderia
  redigi-lo, sempre sobre fatos que a Simulação já definiu.

## Simplificações conhecidas

- Cada tentativa de missão se resolve em um dia (não há tentativas de vários dias).
- O ciclo da demo vive em memória; quem guarda personagens e mundo é o servidor (`cardinal/persistencia.py`).
- A privacidade é demonstrada por estrutura e testes (módulo isolado, o Cardinal
  não o importa), mas não há autenticação real nem rede.
- Há uma só necessidade por tipo ao mesmo tempo, um só recurso, duas facções.

## Mapa dos arquivos

```
cardinal/
  constituicao.py   regras imutáveis, validação e risco das propostas
  modelos.py        Necessidade, Pedido, Evento, Faccao, Proposta
  catalogo.py       dados versionados + rollback + LeitorCatalogo (somente leitura)
  conteudo.py       conteúdo da Vila Piloto escrito à mão
  mundo.py          simulação determinística: economia e facções
  guilda.py         necessidades -> pedidos; classificação de pedidos vencidos
  telemetria.py     eventos anonimizados, só com consentimento, k-anonimato
  consequencias.py  falhas reais e coletivas -> mudanças no mundo
  propostas.py      automelhoria: propõe com evidência; avalia depois
  admin.py          aprovação, aprovação reforçada, rejeição, rollback
  auditoria.py      registro encadeado por hash
  privacidade.py    perfil privado, compartilhamento assinado
  jogadores.py      testadores sintéticos (o "mundo real" da demo)
  ciclo.py          orquestra um dia do ciclo
  raridade.py       normal, incomum, rara, épica, lendária
  classes.py        linhas de classe com condições secretas e limitações
  equipamento.py    raridade (classe + material) separada da qualidade (técnica)
  bestiario.py      monstros, drops pela sorte, armazém da Guilda
  habilidades.py    habilidades de combate, de ofício e híbridas (poder da obra)
  combate.py        poder de combate e resolução abstrata das lutas
  cacada_livre.py   caça livre: territórios finitos, grupos, loot pessoal
  oficinas.py       oficinas de jogadores, taxas, reputação, pagamento por trabalho
  ferraria/         simulador de forja por gestos e forja em equipe (ver seções abaixo)
  servico.py        o que o servidor oferece aos clientes (rotas, visitantes, Guilda, forja)
  zona_viva.py      o Campo Aberto em tempo real, compartilhado
  terreno.py        onde dá para pisar, e caminhos que contornam obstáculos
  combate_classico.py  alvo selecionado, habilidades com recarga
  persistencia.py   personagens e foto do mundo em SQLite
  historia.py       textos do mundo: rumores, falas, descrições
  vestigios.py      o que se pode examinar, e o diário
```

## Ferraria

`python3 demos/demo_ferraria.py` roda o simulador de forja. A peça é conduzida por
**gestos** (`aquecer`, `esperar`, `martelar`, `temperar`, `revenir`, `acabar`);
a qualidade vem da técnica, não de um menu.

- **O que é simulado:** temperatura e cor da peça (o ferreiro vê cores, não graus),
  trabalhabilidade por temperatura, perfil de espessura em 8 zonas (metal não volta),
  queima por fogo forte, martelagem fria (tensão e fissuras), temperatura crítica
  conforme o carbono, têmpera (ar/óleo/água), risco de trinca, revenimento por cor.
- **Materiais:** ferro bruto, ferro refinado e aço. Aço rende mais e pune mais.
- **Diagnóstico:** cada defeito aponta a etapa responsável, no mesmo vocabulário do
  funil do Cardinal (aquecer, martelar, temperar, revenir, acabar), pronto para a telemetria.
- **Contrato com o cliente VR:** o cliente envia só o log de gestos; o servidor
  reproduz (`reproduzir`) e calcula a nota. Gestos desconhecidos ou fora de faixa são recusados.
- **Artesãos simulados** (mestre, aprendiz, novato): servem para calibrar. Os testes
  exigem mestre > aprendiz > novato em toda receita e material.

**Limites honestos:** a física é uma aproximação de jogo, não metalurgia validada;
os números (nota, dureza, faixas de tier) são marcadores de calibração a serem
ajustados com testadores humanos; os artesãos são sintéticos.

## Oficinas e a ferraria dentro do mundo

`python3 demos/demo_oficinas.py` mostra tudo isto rodando. Para ligar no ciclo: `Ciclo(ferraria=True)`.

- **Encomendas de equipamento:** o arsenal da Ordem se desgasta; quando cai abaixo
  do limiar, a Guilda emite encomendas (ferraduras, facas, espadas) com receita e
  **qualidade mínima**. A peça precisa atingir a nota e não trincar. Encomenda não
  cumprida é falha real e coletiva: arsenal vazio enfraquece a Ordem, com rumor
  antes do efeito e contrapeso, como nas outras consequências.
- **Oficinas:** existe sempre a Forja Comunal (aberta a todos, só ferro bruto).
  Jogadores podem **criar a sua** (custa moedas, que saem do mundo) ou **entrar na
  de outro**. Cada pessoa pertence a uma só. O dono cobra uma taxa até o teto da
  Constituição; o resto vai para quem forjou. Reputação por entregas libera ferro
  refinado e aço.
- **Forja em equipe:** várias pessoas na mesma peça, com papéis (fornalha, martelo,
  têmpera, acabamento). Passar a peça custa segundos e ela esfria. O crédito sai dos
  gestos de cada um (`SessaoEmEquipe` guarda o autor de cada gesto), então um mestre
  com um aprendiz ensina e paga o aprendiz pelo que ele fez.
- **Ferro de verdade:** a oficina puxa ferro do estoque da vila. Forjar disputa
  ferro com todo mundo e pode agravar a escassez.
- **Telemetria e automelhoria:** cada etapa da forja é um passo do funil, e a falha
  aponta a etapa crítica. Se quase ninguém consegue entregar (limite superior do
  intervalo de confiança baixo), o Cardinal **sugere** baixar a qualidade mínima, com
  evidência. O piso da Constituição (arma fraca mata) vale para ele, e o Admin decide.

**Limites honestos:** jogadores e equipes são simulados, e a economia (taxas, preços,
unidades de ferro por kg, bônus de qualidade) é um primeiro chute para calibrar com
testadores reais. A divisão de crédito por etapa usa pesos escolhidos à mão. A forja
em equipe simulada atribui papéis pelo melhor atributo; jogadores reais combinariam
isso de outro jeito.

## Classes, raridade e drops

`python3 demos/demo_classes.py` mostra tudo rodando.

- **Duas escalas, de propósito.** *Raridade* (normal, incomum, rara, épica, lendária)
  vem da classe de quem forja e do material. *Qualidade* (Refugo a Mestre) é a nota
  técnica. Uma espada épica mal forjada vale menos que uma épica perfeita.
- **Teto de raridade:** a raridade da peça é o menor valor entre o teto da classe de
  profissão e o material (o metal ou um núcleo de monstro). Uma classe épica faz de
  normal a épico. Lendário só sai de classe lendária com núcleo lendário. Em equipe,
  quem faz o martelo e a têmpera dá o teto.
- **Classes secretas:** todo personagem começa em classes normais. As de raridade
  maior se destravam por condições restritas, sem missão, rumor ou dica: a recompensa
  é a própria classe. **Limitações:** passar de um limite (por exemplo, peças
  trincadas) perde a classe para sempre naquele personagem. Os contadores só crescem.
  As condições só são lidas por designers; o Cardinal não recebe esse catálogo, não
  propõe mudar classes (a Constituição recusa) e a Guilda só pede o que alguém na
  vila já consegue forjar, para um pedido impossível não virar dica.
- **Monstros e drops:** campo aberto e dungeons. A raridade do drop depende **somente
  da sorte** do personagem (estatística privada); a sorte não muda se o monstro solta
  algo nem quanto. O teto do monstro limita a raridade (só o chefe da dungeon chega a
  lendária).
- **Guilda compra, oficina compra da Guilda:** a Guilda pede caçadas quando o armazém
  de núcleos seca, paga por peça conforme a raridade e revende núcleos às oficinas
  com margem (as moedas da margem saem do mundo). A oficina usa o cofre (taxas) e
  só compra núcleo quando a encomenda exige raridade que o metal não sustenta.

**Limites honestos:** as condições de classe e os números (preços, pesos de drop,
força da sorte) são placeholders para os designers e para calibração com testadores.
Só as caçadas pedidas pela Guilda são simuladas, então as classes de combate evoluem
devagar na simulação (a caça livre no mundo aberto ainda não existe). Um personagem
tem uma classe de combate e uma de profissão (hipótese minha, a confirmar).

## Duas árvores, linhagens híbridas e caça livre

`python3 demos/demo_linhagens.py` mostra tudo rodando.

- **Duas árvores + um terceiro espaço.** A árvore de combate e a de profissão seguem
  separadas e claras. Quem avança nas duas pode abrir uma **linhagem** (terceiro espaço),
  por condições secretas que cruzam os dois históricos. Existem *Forjador de Guerra* (o
  ferreiro que luta) e *Guardião do Aço* (o combatente que entende de equipamento). O
  primeiro está no jogo; o segundo depende de armas raras nas mãos de combatentes, que
  só chegarão com o mercado entre jogadores.
- **Habilidades:** *combate* (especialista, não gasta recurso), *ofício* (efeito pequeno) e
  *híbridas*: poder que vem da maestria da forja. Só funcionam com a **arma que o próprio
  personagem forjou**, gastam **calor da forja** (que a forja produz e que esfria 15% por
  dia) e crescem com a raridade e a qualidade da arma. O ferreiro lutador perde do
  especialista no combate puro, e a linhagem só o supera usando a própria obra.
- **Gestos:** cada habilidade já declara o gesto de VR que a ativa, e a precisão do gesto
  entra no poder. O simulador de combate por gestos vem depois, no lugar de
  `combate.resolver`, que hoje é uma probabilidade.
- **Teto de portadores configurável:** cada classe aceita `limite_portadores`. Hoje é
  `None` (muitos podem alcançar); o número final vem de uma projeção de longo prazo.
  Quem espera por uma vaga não perde a classe.
- **Caça livre:** monstros são recurso finito por território, com recuperação lenta (caçar
  demais esvazia a região; o chefe volta em ~6 dias). Dungeons pedem grupo para o chefe.
  O loot é pessoal (cada um rola com a própria sorte). A Guilda compra o que sobra dentro
  de um orçamento diário, e o resto não vende.
- **Segredo:** o Cardinal continua sem enxergar classes, contadores, sorte ou habilidades.

**Limites honestos:** a luta é uma probabilidade e as potências, preços e a mortalidade (~24%
das expedições) são marcas de calibração. Combatentes não têm armas raras até existir
mercado. Se duas linhagens ficarem disponíveis, vence a de maior raridade (a escolha do
jogador é tema futuro).

## Mercado entre jogadores

`cardinal/mercado.py`. Oficinas que não têm encomenda da Guilda forjam espadas e facas para vender; aventureiros compram o que mais aumenta seu poder por moeda.

Regras da Constituição (valem para todos): preço entre 0,5x e 4x o valor de referência, imposto de 5% que sai do mundo, no máximo 5 ofertas abertas por oficina, oferta vale 14 dias e depois vira sucata paga pela Guilda (40% do valor), ninguém compra a própria obra, peça trincada não se vende. O líquido da venda é dividido como na forja em equipe (taxa da oficina e crédito pelo trabalho de cada um).

O Cardinal não enxerga o mercado (nem ofertas, nem compradores). Comprar arma rara abre os contadores `abates_com_arma_rara/epica` das linhagens.

Limites honestos: compradores e preços da simulação são sintéticos, e os números (probabilidade de produzir, faixa 0,8x a 1,3x) são calibração provisória. Em 360 dias cerca de 40% das ofertas vendem e o resto expira. Não há leilão, encomenda direta entre jogadores nem revenda de peças.

## Combate por gestos

`cardinal/combate_gestos.py`. Substitui a probabilidade abstrata (`combate.resolver`) nas caçadas livres; o modo abstrato continua com `Ciclo(combate_por_gestos=False)`.

Como a forja: o cliente VR manda um LOG de gestos (golpear com velocidade e mira, esquivar, aparar, habilidade com o traçado desenhado no ar) e o servidor REPRODUZ a luta do zero. O monstro ataca numa agenda determinística (aviso, faixa, alvo). O dano do golpe depende de velocidade e de acertar o ponto fraco; fôlego limita o ritmo; esquiva e aparo têm janelas de tempo. A precisão de uma habilidade sai da semelhança do traçado com o desenho dela (posição e tamanho livres, forma e direção contam); abaixo de 35% o gesto falha e o calor da forja se perde. Classe, arma, obra própria e calor continuam sendo exigências (`habilidades.py`).

O servidor recusa o impossível: velocidade de braço acima de 12 m/s, ações com menos de 0,25 s de intervalo, traçado que teletransporta ou sai do alcance, log fora de ordem. Um log sem golpes não derrota ninguém.

Equilíbrio: o poder da classe e da arma escala dano e resistência; arma fraca demais "raspa" no monstro (penetração), e o dano do monstro cresce com o tempo de luta. Gesto bom ajuda muito, mas não compensa arma muito abaixo do monstro. Em grupo a vida do monstro cresce 60% por aliado.

Limites honestos: não há cliente VR, então os "jogadores" são sintéticos (reflexo, mira e tremor ligados a um número de habilidade). Os gestos são desenhos 2D simples, e o reconhecimento real em 3D com controle de movimento precisa de testes com pessoas. Todos os números são calibração provisória; nas simulações cerca de 30 a 35% das expedições terminam em morte, acima dos 24% do modo abstrato. A suíte ficou mais lenta (cerca de 70 s) porque cada luta é simulada.

## Missões secretas e desavenças

`cardinal/missoes_secretas.py`, `cardinal/desavencas.py`. Base de design: o episódio 1 de Overgeared (uma missão de alto risco leva a um tomo lendário e a uma classe que salta degraus e muda o jogo; os designers não esperavam que alguém chegasse ali tão cedo). Fonte consultada: resumos do episódio, que não detalham os requisitos da missão, então as etapas aqui são nossas.

- **Convite silencioso:** o gatilho é um conjunto de contadores como o das classes, avaliado sem aviso. O jogador só vê um NPC chamando; ler o gatilho exige ser designer.
- **Dificuldade pela raridade, sempre solo:** rara, épica e lendária têm etapas cada vez mais duras; o registro recusa etapa de grupo ou perigo acima do máximo da Constituição. Derrota numa etapa não conta como morte e a etapa se refaz.
- **Classes de missão:** `via_missao` no `ClasseDef`. A classe troca a do slot e pode saltar degraus, e nunca vem por contador. Exemplos: Forjador de Relíquias (rara), Caçador de Lendas (épica) e Sucessor do Tomo Primordial (lendária, teto de forja lendário).
- **Decisão livre:** entregar (moedas e reputação), roubar (a classe vem, sem moedas, e abre uma desavença proporcional à raridade) ou desistir (a missão adormece). Os dois contadores novos, `missoes_concluidas_honestamente` e `obras_tomadas_do_solicitante`, podem alimentar outras classes no futuro.
- **Alerta aos designers** quando uma classe secreta é alcançada antes do dia previsto (a reunião de emergência da SATISFY). O alerta não leva identidade.
- **Nunca sem saída:** a desavença só faz a parte ofendida deixar de oferecer pedidos ao jogador. Não mexe em contadores, não faz perder classe e não trava forja, mercado nem caça. O Cardinal recebe só um caso anônimo (parte, motivo, gravidade, obstáculos) e o Planejador monta um caminho de reparação a partir do catálogo (restituir, indenizar, servir, mediar). O plano nunca cobra moedas que o jogador não tem, e se falha ou vence o prazo ele replaneja com menos esforço e mais prazo. A mediação é sempre possível, e o catálogo que não a tenha é recusado. Sem reparação o mundo esfria sozinho em 60 dias (coexistência). Missão adormecida há 20 dias ganha um desvio: o mesmo desafio por um rival, um pouco mais duro. A retaliação é uma multa de no máximo 10% do saldo.
- **Efeito coletivo pequeno:** cada caso soma uma tensão limitada ao mundo.

Limites honestos: o custo da classe de Overgeared (reset de nível) NÃO foi aplicado, porque ainda não decidimos o equivalente aqui. Os números de dificuldade são calibração. Os jogadores sintéticos escolhem entregar ou roubar por um traço fixo derivado do id. Em 300 dias, cerca de 3 em 10 conclusões foram por roubo.

## Árvore unificada, níveis e atributos

`cardinal/arvore.py`, `cardinal/progressao.py`.

- **Um tronco só:** todo personagem nasce na raiz (o Aventureiro). Os ramos de combate e de ofício saem dela e se cruzam nos nós híbridos por uma ponte (é preciso ter subido os dois). As classes de missão são portas laterais. O jogador só vê por onde já passou, e a árvore inteira é dos designers. `ArvoreUnificada.validar` confere que tudo é alcançável, que ninguém desce de raridade e que cada híbrido é alcançável pelos dois ramos.
- **Níveis dentro da classe, salto de raridade por condição:** o nível sobe por uso (xp de caçada, forja e missão), e a raridade só sobe por condição secreta ou missão. Mudar de classe recomeça no nível 1, mas com mais atributos que o topo da raridade anterior.
- **Cada nível alto vale muito mais:** o passo de atributos por nível é 1 na normal e 45 na lendária. As raridades altas têm menos níveis (8, 8, 6, 5, 5), então cada um é sentido. O nível 1 de cada raridade reproduz o multiplicador de poder de antes (poder = raiz de orçamento/10), e o teto vem da Constituição.
- **Entrar no híbrido é uma escolha, e sem volta:** o híbrido nunca vem sozinho. Quando as condições secretas valem, a oferta aparece e fica aberta, sem prazo, até o jogador decidir. A prévia mostra os atributos de agora e de depois (a perda de ofício é dita com franqueza), avisa que não há volta e nunca mostra as condições. A entrada exige a confirmação explícita; não existe desfazer, porque desfazer espalharia como chegar lá. Se uma limitação estourar enquanto a oferta espera, ela se perde. Missões dos ramos-pai ainda abertas se encerram sem punição, e os ramos congelados não recebem novas missões.
- **O híbrido evolui só por si:** ao entrar no nó híbrido, os ramos-pai congelam (o xp vai todo para o híbrido, e eles não evoluem nem por contador). Só a entrada do híbrido exige os pais, e os níveis seguintes só pedem os contadores dele. O guerreiro-ferreiro não "desponta" como guerreiro puro.
- **Especialista versus híbrido:** a mesma raridade e o mesmo nível dão a cada área do híbrido só 55% do orçamento (o especialista fica com 100% da sua área). O híbrido compensa com as habilidades que só ele tem e com subir até a lendária.
- **A sorte fica fora dos atributos:** continua sendo a única coisa que mexe nos drops.

Limites honestos: a curva de xp e os passos são calibração provisória. Ao entrar no híbrido o ferreiro perde cerca de metade dos atributos de ofício no nível 1, e isso pode desestimular a entrada. A compensação são as habilidades e o teto mais alto, e isso precisa de teste. Nas simulações ninguém entrou num híbrido em 360 dias.

### Híbrido: portas por patamar e comparação com os ramos puros

Cada nó do híbrido tem uma PORTA que exige os pais certos (rara: ferreiro raro + guerreiro incomum; épica: ferreiro épico + guerreiro raro; lendária: ferreiro lendário + guerreiro épico). Quem já merece uma porta alta só recebe a oferta dela (a mais alta por linhagem), então ninguém entra num patamar abaixo do que já tem. Quem já é híbrido evolui por dentro, sem olhar os pais congelados. A fatia por área do híbrido subiu para 72% (total 1,44x o orçamento do patamar), e assim o total do híbrido na porta fica de 3% a 5% abaixo do total dos pais, o preço do compromisso.

`python3 estudos/comparacao_hibrido.py` imprime a comparação. Resumo do que ela mostra:
- Na porta, o híbrido ganha em combate (poder 1,70 contra 1,40 na porta rara) e perde em ofício (29 contra 40).
- Ao longo do esforço, o híbrido sobe mais rápido (recebe xp das duas atividades) e satura cedo, ficando de 3% a 6% abaixo dos pais nos patamares rara e épica e 5% acima no lendário contra um par ferreiro lendário e guerreiro épico.
- **Bônus próprio do nó lendário:** o híbrido é tão difícil de alcançar quanto a classe principal, então no nó lendário a fusão é completa: cada área recebe 100% do orçamento (nos patamares abaixo, 72%). O híbrido lendário se equipara a quem chega às duas classes lendárias em paralelo (680 de atributos dos dois lados), e ainda traz as habilidades que só ele tem. Na porta lendária o salto é grande (cerca de 34% acima dos pais), de propósito: é o prêmio do caminho mais difícil.

## XP que cai contra fracos e conteúdo que acompanha as classes altas

- **XP de abate** (`progressao.xp_de_abate`): proporcional a `(poder do monstro / poder do jogador)^1.5`,
  limitado entre 5% e 125% do XP base; chefe vale o dobro. Farmar monstro fraco não sobe nível.
- **Participação** (`progressao.participou`): em grupo, quem causou menos de 25% da sua fatia justa de dano
  não recebe XP nem contadores. O saque segue pessoal (sorte própria), mas só rola para quem participou: carregado não leva nada.
- **Patamar** (`Monstro.patamar`, `MissaoDef.patamar`): escala o poder do inimigo sem mexer no `perigo`.
  Novas zonas de elite: `ruinas_antigas` (1,5) e `abismo_da_forja` (2,0), com poder mínimo de entrada.
  Missões secretas: rara 1,0 / épica 1,2 / lendária 1,3 (todas viáveis solo para a classe um degrau abaixo).
- **Limites conhecidos:** as zonas de elite quase não registram mortes (calibração provisória);
  a telemetria por faixa de poder (para o Cardinal não facilitar tudo) ainda não existe.

## Saque só para quem participou e telemetria por faixa de poder

- **Saque:** em grupo, quem não participou (menos de 25% da fatia justa de dano) não rola saque, além de não
  ganhar XP nem contadores.
- **Faixa de poder (0–3):** a telemetria guarda só essa faixa grossa (mesmos degraus das zonas), nunca o poder
  nem a classe. `Telemetria.funil(..., faixa=)` agrega por faixa, com k-anonimato em cada uma.
- **Motor de propostas:** antes de sugerir facilitar uma etapa, compara a falha entre as faixas com dados.
  Se só algumas falham, não propõe facilitar para todos; registra em `ignoradas_por_faixa` para o Admin ver.
  Agora o motor propõe o ajuste só para a faixa que falha (ver abaixo).

## Fila de funcionalidades

1. (feito, parcial) Zonas de elite recalibradas: patamar 1,5 e 2,0 (vitória de quem entra, habilidade 0,6: ~53% e ~23%). Na simulação de 360 dias a mortalidade nelas segue baixa (0–6%), porque só jogadores fortes chegam lá.
2. (feito) Custo da classe lendária: reset de nível e XP, poder segue acima do topo anterior.
3. (feito) Estouro da Dungeon (stampede).
   devasta os campos de caça; a Guilda emite missão emergencial para jogadores de nível alto.

## Estouro da Dungeon (stampede)

`cardinal/estouro.py`, calibrado em `Constituicao.estouro_*`. Só enxerga contagens do território.
- **Pressão:** +1 por dia com a masmorra cheia (≥85%) e o chefe vivo; −2 por dia se esvazia. Conquista (chefe
  abatido) zera a pressão. Zonas de elite demoram mais (×1,5 e ×2).
- **Alerta** (45 dias × fator): a Guilda abre um chamado emergencial para jogadores de poder alto (poder mínimo da
  zona + 0,5), em grupo, pago por abate com orçamento diário próprio (300 moedas), só a quem lutou.
- **Estouro** (90 dias × fator): os monstros da masmorra vazam para o campo (35% dos encontros, em fúria, patamar
  ×1,15), o campo para de se regenerar e perde 15% dos monstros por dia; a tensão do mundo sobe.
- **Fim:** contido (chefe abatido ou horda abaixo de 50%) ou dissipado após 12 dias (campo a 30%, masmorra a 40%):
  o mundo segue, ninguém fica sem caminho.
- **Limite:** o chamado é um quadro à parte da Guilda, resolvido por combate real; não passa pelo funil de
  pedidos nem pela telemetria.

## Classe lendária por missão (custo estilo Overgeared)
A classe do slot é trocada e o nível e o XP voltam a 1/0 (o progresso anterior se perde), mas o recomeço
lendário continua acima do topo da classe anterior (nível 1 lendário > nível máximo épico).

## Mutação evolutiva dos chefes de masmorra

`cardinal/mutacao.py` (inspirada na "Existence Evolution" de The Exiled Heavy Knight Knows How to Game the System:
chefes que devoram aventureiros e evoluem). Três sinais secretos da masmorra: aventureiros caídos nela, tempo
sem conquista e masmorra lotada; com 2 dos 3, há 10% de chance por dia de o chefe evoluir (até nível 2, com 45 dias
entre mutações). Efeitos: patamar do chefe +20% por nível e dos comuns +8%; saque do chefe mutante com rolagens
extras (a sorte segue como única regra de qualidade); o Estouro da Dungeon avança mais rápido. Derrotar o chefe
desfaz tudo. O jogador só vê o novo nome do chefe; as condições nunca aparecem.
Observação: nas zonas de elite, sem desafiantes, a mutação chega ao teto em poucos meses (calibração provisória).

## Dificuldade por faixa de poder

Cada etapa de modelo tem `ajuste_por_faixa` (faixas 0 a 4, 1,0 = neutro) que multiplica a dificuldade para
quem está naquela faixa. Quando só algumas faixas falham, o motor propõe baixar o ajuste só delas (-15% por
proposta); se todas falham, a proposta continua geral. A Constituição só deixa facilitar (piso 0,6, nunca acima
de 1,0), e o Admin aprova como sempre.

## Rumores

`cardinal/rumores.py`: frases vagas, sem números, quando uma masmorra está enchendo (antes do chamado da Guilda),
lotada, transbordando, ou quando o chefe mudou (só depois de a mutação acontecer). Nunca falam das condições da
mutação.

## Registro de feitos

`cardinal/feitos.py`: o primeiro grupo a derrotar cada forma evoluída de um chefe (por masmorra e nível) entra
no registro da Guilda. Só conta quem lutou de fato. Quem não consentiu aparece como "um aventureiro anônimo",
e quem consentiu pode ocultar o nome depois (e mostrar de novo); quem nunca consentiu não consegue se mostrar.
Nada de classe, atributo ou estatística é gravado, e o Cardinal não lê o registro.

**Títulos (decisão do usuário: sem bônus de atributo).** O primeiro grupo ganha "Matador de <forma evoluída>".
O título é cosmético (aparece ao lado do nome se o nome é público) e dá reconhecimento no mundo: NPCs reagem
(os convites da Guilda são iguais para todos, por decisão do usuário). Quem tem título
mas não é público segue reconhecido sem que ninguém veja o título. Um título equipado por vez.

## Durabilidade do equipamento (custo da derrota)

Decisão do usuário: a derrota custa durabilidade da arma. Cada derrota desgasta 15% da arma de quem estava na
saída. A durabilidade encolhe só o bônus da arma, até 40% dele (nunca zera: ninguém fica sem caminho). Abaixo
de 60% o jogador conserta se tiver moedas (40 por unidade de desgaste × multiplicador de valor da raridade); o
dinheiro do conserto sai do mundo (sumidouro). Tudo em `Constituicao.durabilidade_*`, `desgaste_*`, `reparo_*`.
O conserto é feito por oficinas de jogadores: precisa de alguém da oficina presente (que não seja o cliente), cada oficina atende até 5 por dia, a taxa dela vai para o cofre e o resto é dividido entre quem trabalhou. Sem oficina disponível, o ferreiro do mundo conserta qualquer arma (nunca bloqueia), mas cobra mais quanto mais valiosa ela for (1,25x normal/incomum, 1,5x rara, 1,75x épica, 2x lendária) e o dinheiro sai do mundo (sumidouro). Sem filtro por nível de ofício dos reparadores. O nível de ofício de quem conserta só melhora o resultado e o preço, nunca bloqueia: o conserto devolve a durabilidade a 0,85 no ferreiro do mundo e a 0,90 / 0,93 / 0,96 / 0,98 / 1,0 numa oficina cujo melhor ofício presente é normal / incomum / rara / épica / lendária (+5% de preço por degrau, sempre abaixo do NPC). Qualquer ferreiro conserta qualquer raridade de arma; a oficina com o melhor ofício presente é preferida.

## Estudos e simulações longas
- `estudos/revisao.py`: 360 dias, várias sementes. `estudos/revisao_longa.py <anos> <sementes>`: fotografia anual.
- `estudos/estudo_lendarios.py <dias> <semente> [frações]`: o que muda quando uma fração dos jogadores tem a classe de combate lendária.
Resultados e leitura em [SIMULACAO](SIMULACAO.md).

## Zona de topo, adaptação e alerta de lendários
`coracao_da_forja` (patamar 2,6, poder mínimo 6,0, faixa 4); `adaptacao.py` (monstros +10% por nível quando grupos 2+ faixas acima caçam na zona, máx. 3, desfaz sozinho); `Ciclo.alertas_ao_admin` (5% de lendários, agregado e sem nomes). Épica de combate agora pede 18 chefes e 15 masmorras; lendária, 35 chefes, 30 masmorras e no máximo 20 mortes.

- **Mochila de saque:** o que a Guilda não compra no dia (orçamento esgotado) fica com o jogador (até 30 itens) e é comprado nos dias seguintes com a sobra do orçamento, o de maior valor primeiro. Em 360 dias (sementes 3 e 7): 64 e 73 itens adiados, 0 perdidos e mochilas vazias no fim (antes, 92 a 94 itens por mundo se perdiam).

- **Proteção do iniciante no campo:** o campo não sorteia às cegas. Só aparecem monstros que o jogador vence entre 75% e 95% das vezes (se nada sobra, vale a lista inteira). Quem começa encontra o Coelho Chifrudo (novo, só solta o comum) e o lobo; os fortes deixam de perder tempo com o trivial. Quem tem poder abaixo de 1,3 faz saídas mais curtas (2 encontros em vez de 5). Em 360 dias a mortalidade nas saídas ao campo caiu de 34% / 39% para 22% / 24% (sementes 3 e 7); no primeiro trimestre ainda é de 32% / 40% (era 52% / 56%). Os jogadores simulados de pouca habilidade continuam perdendo cerca de 1 em cada 4 lutas (derrota por luta ≈ 21%, contra ≈ 5% a 10% dos mais hábeis): é o desafio que sobra para o iniciante. Calibração provisória (`protecao_vitoria_min/max`).

- **Reabastecimento adaptativo removido:** a adaptação da masmorra agora só aumenta o patamar dos monstros. Em 360 dias (sementes 3 e 7) os estouros seguiram em 6 a 8 por mundo, e a mortalidade no campo em 22% / 24%.


**10 anos com tudo junto** (sementes 3 e 7, 60 jogadores sintéticos; `python3 estudos/revisao_longa.py 10 3 7`):
- Nível médio de 2,3 / 2,1 no ano 1 para 4,6 / 5,2 no ano 10 (máximo 8).
- Classe de combate épica: 41 / 37 de 60 no ano 10 (mais 9 / 10 com a épica de legado); lendária: 0 / 1. A lendária continua sendo prestígio e a épica o patamar do jogador dedicado, como você decidiu.
- Mortalidade no campo: 22% / 24% no ano 1, menos de 8% a partir do ano 2 e 0% no fim, porque os fortes saem do campo. Abismo e Coração da Forja ficam entre 1% e 23%.
- Ruínas Antigas: a mortalidade sobe nos anos finais (25% e 41% no ano 10). Não é efeito da adaptação (ela ficou em 0 nas Ruínas); é composição: os fortes migram para o Abismo e o Coração, e ficam nas Ruínas os jogadores logo acima do poder mínimo (2,9 a 3,5), que morrem 36% das saídas; entre 3,5 e 4,2 morrem 10%, e acima de 4,2 nenhum.
- Estouros: 23 e 13 em 10 anos; mutações de chefe 17 e 15, com 11 derrotadas; 5 feitos registrados; 9 e 10 híbridos.
- Conserto: as moedas pagas a oficinas de jogadores somam 56 mil e 116 mil em 10 anos; o ferreiro do mundo (sumidouro) recebeu só 104 e 97 moedas em todo o período. Ou seja, quase nenhum dinheiro de conserto sai do mundo; falta medir a inflação.
- Saque guardado na mochila: 811 e 779 itens adiados no total, nenhum perdido.
Limites: 2 sementes, 60 jogadores sintéticos; não medi a concentração de moedas (Gini) nem a inflação desta rodada.

- **Maré de Monstros** (`mare.py`): evento mundial nas zonas comuns de nivelamento (campo, masmorra, Ruínas). Quando uma zona tem 30% ou mais de derrotas numa janela de 14 dias (mínimo 15 saídas), a Guilda convoca a maré: 7 dias, no máximo uma por zona a cada 21 dias, com reabastecimento dos monstros comuns ao dobro da velocidade. Em grupo há **reanimação**: ao perder uma luta, um aliado de pé levanta o caído (chance de 35% por aliado, até 90%): o grupo recua sem derrota e sem desgaste da arma; sozinho não há reanimação. O XP de todos cai para 60% (sem power-leveling); missões e contadores contam normalmente. A Guilda chama veteranos (faixa acima da zona, chance igual para todos de 40%) a formar grupo com os novatos (70%); só os veteranos que lutaram ao lado de um novato que também lutou recebem bônus de moedas (10 por abate, teto de 250 por dia). Os novatos ficam só com o saque. O mecanismo só vê contagens agregadas por zona, nunca jogadores. Em 360 dias (sementes 3 e 7): 9 e 8 marés, 31 e 13 reanimações, 1260 e 960 moedas pagas; mortalidade no campo de 22% / 24% para 18% / 20% e, no primeiro quartil do ano, de 32% / 40% para 24% / 29%.

**Economia: o que a simulação mostrou e o que mudou** (`python3 estudos/estudo_economia.py <anos> <sementes>`, 10 anos, sementes 3 e 7)
- A massa de moedas cresce quase em linha reta: de 67 mil / 61 mil no ano 1 para 674 mil / 578 mil no ano 10 (cerca de 60 a 70 mil por ano). Os sumidouros eram só ~4% do que entrava (cerca de 1 mil por ano). A mediana por jogador sobe até ~1.000–1.500 e cai no fim; a concentração sobe: Gini de 0,6 para 0,8 e os 10% mais ricos de 51% para 70% do total. Os preços fixos da Guilda não sobem, então a perda é de poder de compra: sobra moeda e falta no que gastar.
- De onde vem a moeda (anos 1–2, semente 3): caça 39%, encomendas de equipamento da Guilda 25%, sucata de ofertas vencidas 23% (era a fonte de crescimento mais rápida: quem produz demais e não vende recebe 40% do valor da Guilda), pedidos 6%, missões secretas 5%.
- Mudanças: a sucata paga 10% do valor em vez de 40% (a massa em 3 anos caiu de 213 mil para 173 mil, sem prejudicar a mediana) e as oficinas pagam manutenção de 0,05% do cofre por dia (sumidouro pequeno: o dinheiro está nas carteiras, não nos cofres).
- Testado e descartado: a Guilda pagar menos pelo saque quando o estoque dela enche. Cortou pela metade o ganho dos caçadores (a renda da maioria): a mediana caiu de ~1.000 para ~420 e o Gini subiu para 0,77, sem atingir quem mais acumula.
- Conclusão: o que falta são **coisas para gastar**, não cortar a renda. Ver propostas ao usuário.

**Economia, parte 2: imóveis e taxa de treino** (opções 2 e 4 escolhidas pelo usuário)
- **Imóveis** (`imoveis.py`): casebre (300 moedas, manutenção de 0,3 por dia, depósito +20 itens na mochila de saque), casa (1.500, 1,2 por dia, +50) e mansão (6.000, 4,5 por dia, +100). Um por jogador, com melhoria em ordem. Não dá atributo, poder nem saque melhor; só conforto. A compra sai do mundo e a manutenção também. Se a manutenção atrasa, o conforto é suspenso, mas o imóvel nunca é tomado. Jogadores simulados compram quando têm 2,5 vezes o preço.
- **Taxa de treino:** ao receber uma classe nova paga-se 0 (normal), 40 (incomum), 150 (rara), 500 (épica) ou 1.500 (lendária), no máximo metade do saldo. Nunca impede a classe nem deixa o jogador sem moedas.
- **Resultado em 10 anos (sementes 3 e 7):** a massa de moedas no ano 10 caiu de 674 mil / 578 mil para 280 mil / 256 mil, e o crescimento de ~65 mil por ano para ~20 mil. Os sumidouros subiram de ~1 mil por ano para 20–30 mil, perto do que entra pela caça. Cerca de 60 jogadores (todos) chegam a ter imóvel; 6 a 7 têm mansão no fim. A taxa de treino soma ~18 mil em 10 anos, menos que os imóveis.
- **Mediana por jogador:** 700–800 no meio do período e 450 / 710 no ano 10 (antes 1.000 a 1.500 no auge), porque parte da renda vira conforto.
- **Não resolvido:** a concentração continua alta (Gini 0,8 e 70–74% das moedas nos 10% mais ricos no ano 10). Imóveis e treino pesam sobre todos, não só sobre quem mais acumula, porque o topo do imóvel (mansão) tem preço fixo e poucos chegam a ele.
Limites: 2 sementes, 60 jogadores sintéticos; preços e manutenções são calibração provisória.

- **Entrada das Ruínas Antigas:** novo monstro de entrada, o Aprendiz de Pedra (perigo 0,3, mesmo patamar da Sentinela), e a seleção de monstros ao alcance (a mesma do campo) passa a valer nas Ruínas. Quem chega com poder até 0,6 acima do mínimo da zona faz saídas de 2 encontros e não enfrenta o chefe nelas. Sete anos na semente 7: a mortalidade de quem entra (poder 2,9 a 3,5) caiu de 36% para 21%, e a das Ruínas no geral de 19% para 14%; acima de 4,2 de poder quase ninguém morre (1%). Fica um desafio de entrada em torno de 1 derrota a cada 5 saídas.

**Quarto nível de imóvel: o Solar** (escolhido pelo usuário em vez de manutenção ligada à riqueza)
- **Solar:** compra de 25.000 moedas (basta ter 1,4 vez o preço), manutenção de 25 por dia e mais 1 por dia por título exposto, depósito +200 na mochila de saque. Salão de troféus (mostra os títulos do dono só se o nome dele é público; quem nunca consentiu ou ocultou o nome aparece vazio), marco no mapa (nome escolhido pelo dono, ou "Solar nº" e um número, nunca o id; some do mapa se a manutenção atrasa, mas o solar continua do dono) e **mecenato**: o dono financia 1.000 moedas de recompensa pelo chefe de uma masmorra; a Guilda retém 10% (sai do mundo), o resto é dividido entre quem lutou na conquista e, sem conquista em 30 dias, volta ao mecenas. Sem poder, atributo ou saque melhor. A sede do grupo ficou para depois.
- **Resultado em 10 anos (sementes 3 e 7):** o primeiro solar aparece no ano 5 (semente 3) e só no ano 10 (semente 7, com 2). Na semente 3 o Gini no ano 10 ficou em 0,74 (era 0,82 antes dos imóveis e do solar); na semente 7, 0,75 contra 0,79 no ano 9. Os 10% mais ricos ficam com 65% e 71% (antes 74% e 73%). O mecenato pagou 11.700 e 10.800 moedas em 10 anos e a taxa da Guilda reteve 2.300 e 2.200. Com a folga de 2,5 vezes (versão anterior), só um solar aparecia em dois mundos e o efeito era pequeno.
- **Limite:** o efeito sobre a concentração é moderado e tardio, porque poucos jogadores chegam a 35 mil moedas. Mansões e solares juntos puxam o topo para baixo, mas o Gini continua entre 0,74 e 0,75. Duas sementes e jogadores sintéticos.

**Revisão de 10 anos com tudo junto, depois do Solar e da sede do grupo** (sementes 3 e 7; `python3 estudos/revisao_longa.py 10 3 7`)
- Nível médio de 2,3 / 2,0 no ano 1 para 4,5 / 4,3 no ano 10 (máximo 8 e 6).
- Classe épica de combate: 44 / 30 de 60 no ano 10 (mais 9 / 10 de épica de legado). **Lendária: 1 / 5**, crescendo (na semente 7: 1, 2, 2, 2, 3, 5 do ano 5 ao 10). Com 5 de 60 (8%) o alerta ao Admin de 5% já dispara. Antes das mudanças do dia eram 0 e 1; a mortalidade menor deixa mais jogadores abaixo do limite de 20 mortes da lendária.
- Mortalidade: campo 20% no ano 1 e menos de 6% depois; Ruínas 19% a 24% nos anos finais (era 25% a 41%); Abismo 1% a 7% e Coração da Forja 3% a 8% (primeiros anos do Coração: 29% a 41%).
- Estouros: 21 e 16 em 10 anos. Híbridos: 10 e 10.
- **Ponto de atenção: as mutações de chefe pararam.** Em cada mundo houve 8 no primeiro ano e nenhuma depois, apesar de 4 chefes mutantes derrotados (antes eram 17 e 15 mutações em 10 anos). Hipótese: com menos mortes e masmorras limpas por jogadores fortes, as condições secretas (2 de 3: mortes, dias sem conquista, dias lotada) quase não se cumprem mais. A investigar.
- Saque guardado na mochila: 896 e 1.064 itens adiados no total. Conserto em oficinas: 59 mil e 77 mil moedas acumuladas em 10 anos; ferreiro do mundo: 704 e 50.

**Mutação: o chefe aprende com conquistas fáceis** (teste pedido pelo usuário)
- Diagnóstico (semente 7, 4 anos): cada masmorra chegava ao nível 2 de mutação nos primeiros 150 dias e, depois que o chefe era derrotado, nunca mais mutava, porque ele caía a cada 1 a 7 dias e nunca passavam os 60 dias sem conquista. O chefe do Coração da Forja ficou 4 anos mutante e sem ser derrotado.
- Mudança (`mutacao.py`): quarto sinal secreto. Se o chefe cai 8 vezes em 60 dias sem baixas na zona, ele aprende e volta um degrau acima (até o teto de 2). Se o chefe evoluído fizer vítimas, ele esquece um degrau e a sequência recomeça: o ciclo se equilibra sozinho. Respeita o intervalo mínimo de 45 dias.
- Resultado (4 anos, semente 7): a masmorra comum voltou a mutar de ~55 em ~55 dias e o chefe é derrotado em 1 a 2 semanas (11 mutações e 11 derrotas só nela); as Ruínas voltaram a mutar uma vez no ano 4; o Abismo não voltou a mutar depois do ano 1; o Coração segue mutante e sem ser derrotado. Em 10 anos (antes): 8 mutações no ano 1 e nenhuma depois.
- Pendente: medir quantos grupos chegam ao chefe do Coração e com que taxa vencem.

**Medição do chefe do Coração da Forja (semente 7, 7 anos)**
- 1.154 saídas ao Coração: 1.119 sozinhas (97%), 1 em dupla e 34 em trio. Só 7 saídas chegaram ao chefe e as 7 venceram (6 contra a forma normal e 1 contra a forma de nível 2). Mortalidade geral na zona: 7%.
- Conclusão: o chefe não é forte demais; ele quase não é desafiado porque o jogador sintético de elite caça sozinho (o chefe só aparece para grupos de 2 ou mais) e os trios se formam por sorteio, quase nunca de três jogadores do mesmo nível. Não é um problema da regra do jogo e sim da simulação. Não suavizei o patamar do chefe.
- Possível melhoria da simulação: formar os grupos por poder (vizinhos de nível) em vez de por sorteio.

**Grupos por poder parecido na simulação** (melhoria da simulação, não da regra do jogo)
- Os trios agora se formam com os três jogadores mais fortes entre os que saem para caçar, em vez de por sorteio. O chefe do Coração passa a ser desafiado: 900 a 970 saídas por ano ao Coração no fim (antes cerca de 800 e quase todas solo), mortalidade de 2% e 5 a 7 feitos registrados em 10 anos.
- 10 anos (sementes 3 e 7): nível médio 4,9 e 4,4; classe épica de combate 34 e 30 de 60 (mais 6 e 9 de legado); **lendária 2 e 3 (3% e 5%)**, antes 1 e 5; híbridos 9 e 12. As mutações de chefe ficaram em 17 e 15 em 10 anos (com 13 e 10 derrotadas) e os estouros em 16 e 12.
- Não apertei mais a lendária: com os grupos por poder ela fica em 3% a 5%, perto do prestígio desejado; o alerta ao Admin (5%) segue como proteção.

## O primeiro Guardião (segredo)

`cardinal/guardiao.py` e `cardinal/silencio.py`. **O Que Pediu Silêncio** guarda a descida embaixo da Pedreira Calada.
Três fases numa tentativa só: ele escuta (caça o som), ele pede (quem cala respira, quem não cala apanha, e o salão repete as
habilidades) e ele não ouve mais (procura quem está quieto; o grito só para na pedra). A vida é de cada tentativa, dividida em terços.

**A escala (17/12/2026, decisão do autor).** A primeira versão caía com quatro pessoas em umas dez tentativas, e o chefe que muda a
temporada não pode caber numa mesa. Agora é um assalto de 10 a 40 no mesmo salão, e o que separa um grupo de um mundo é **o Peso**: três
blocos descem em três lugares distantes, e cada um pede 15% do assalto embaixo (duas pessoas em dez, seis em quarenta). A luta se mede
por quem desceu quando a passagem se fecha: peso, pedras e mãos. Com menos de dez, vale a medida de dez.
**Cada tentativa começa do zero** (decisão do autor, 17/12/2026): se todos caem, ele volta inteiro. Antes a vida era do mundo e não voltava,
e quem desse o último golpe levaria o feito dos outros. Agora o mundo só guarda até onde se chegou e quantas vezes se tentou. A lasca é de quem
estava lá embaixo e fez alguma coisa; quem abriu o caminho recebe moedas e o nome na pedra. Se dois assaltos lutam ao mesmo tempo e um vence, o
outro acaba sem prêmio. Como a medida é a de quem desce, um mundo pequeno não congela.

**O outro fim.** Só na segunda fase: um quarto do assalto ou mais, e nunca menos de três (dez pessoas em quarenta), todos os que desceram no salão, a até 12 m dele, de espada guardada e sem
barulho nenhum por 75 segundos. Ele abre a passagem, e o mundo guarda que foi em paz. Três falas (`GUARDIAO_CALA`) dizem que
algo está acontecendo, sem dizer o quê. Na terceira fase já não há como: ele não ouve o silêncio de ninguém. Nenhum retrato,
erro ou rota o denuncia.

**Calibração** (`python3 estudos/guardiao.py 4 10 --inteira`; 4.600 de vida por pessoa, `FORCA` 1,4, assalto variado com duas sacerdotisas em dez,
17/12/2026). Com cura no grupo a régua antiga ficou fácil, então a mão dele pesa mais e a vida cresceu. Os companheiros são desajeitados: a régua diz
quanto dos golpes avisados uma pessoa treinada teria evitado. São só quatro tentativas por linha, então leia a tendência, não o número:

| Sai de | Vence (assalto de 10) | O que resta dele, no meio | Quanto dura |
|---|---|---|---|
| 0% | 0 de 4 | 59% | 4 min e meio |
| 50% | 0 de 4 | 48% | quase 7 min |
| 70% | 1 de 4 | 3% | 11 min |
| 80% | 1 de 4 | 23% | 9 min |
| 90% | 2 de 4 | 15% | 9 min e meio |
| 97% | 3 de 4 | nada | 10 min |

## O Cavaleiro da Dívida (segredo)

`cardinal/divida.py`. O primeiro dos sete, e o modelo dos outros.

- **O que o traz:** deixar escapar um bicho que já fugia (sem feri-lo depois que ele correu), entregar um compromisso à Guilda sem abandonar nenhum depois, e entrar na capela sem porta com a espada guardada (tecla X). A ideia original pedia entregar no último dia do prazo. Virou "cumprir a palavra" porque os contratos permanentes não vencem e, no mundo de teste, um dia dura 8 segundos.
- **A oferta:** segurar E ergue a espada; a força é o tempo medido no servidor (cheia em 2,5 s). Ir embora não custa nada, e ele volta a se oferecer 3 dias depois.
- **A espera:** um ano do mundo, 360 dias: 48 minutos no mundo de teste, 15 dias no oficial. Ele aparece ao longe, de 42 m no começo a 9 m no fim. Enquanto dura, nenhum bicho acerta de surpresa.
- **O dia:** o prazo só corre com a pessoa jogando (5 minutos), para ninguém perder por estar dormindo.
- **Os fins:** ajoelhar com a espada guardada e ficar parado 5 s (nunca mata: a vida cai na medida do golpe dado); cruzar espadas, contra 62% a 112% do próprio poder, conforme o golpe; não aparecer, e ele vem 20% mais forte. Qualquer fim salda a conta.
- **No duelo:** o golpe pesado dele devolve o que recebeu desde o último. Interromper ou sair de perto perdoa. Com jogador roteirizado, quem deu um toque vence de qualquer jeito; quem bateu com tudo só vence se sair de perto do golpe pesado (51 a 64 s).
- **O que muda no mundo:** o primeiro que paga de joelhos desfaz o juramento. Sai uma notícia, e a palavra passa a valer entre jogadores: dois do mesmo grupo dão a palavra um ao outro e se levantam na metade do tempo. Deixar o outro caído e ir embora a quebra, e quem quebrou espera 30 dias para dar outra.
- **O que fica com a pessoa:** a espada dele (épica) para o primeiro; para os outros, uma lembrança (incomum). A classe ligada a promessas ainda não existe: depende de as classes novas chegarem ao jogo em tempo real.
- **Para testar sem esperar:** `py servidor.py --divida-em 15`.

## Protótipo jogável (cliente + servidor)

Para rodar: `python3 servidor.py` e abrir http://127.0.0.1:8765 (Chrome ou Edge). Só biblioteca padrão.

- **Servidor** (`cardinal/servico.py`): o mundo simulado atrás de uma API JSON, eventos ao vivo (SSE) e o cliente web. O mundo avança sozinho (um dia a cada 8 s por padrão) e o abate de um visitante tira um monstro do território.
- **Protocolo** (`cardinal/protocolo.py`, [PROTOCOLO](PROTOCOLO.md)): o cliente manda o que a mão fez; o servidor traduz, valida e reproduz a luta do zero a cada retrato. O ponto fraco do monstro e a mira são calculados no servidor.
- **Cliente** (`cliente/index.html`, um arquivo só): mapa vivo com marés, estouros e mutações; arena de combate em canvas com o aviso do ataque por faixa, ponto fraco, gestos de habilidade, vida/fôlego/calor.
- **Entradas**: mouse/toque (arrastar golpeia, arrastar do chão esquiva, tocar apara), teclado (A S D esquiva; Q W E apara; 1 a 4 habilidades), voz em português ("esquiva esquerda") e **câmera (experimental)**, em que o movimento do braço no ar vira o traço.
- **Som posicional**: o aviso do ataque soa do lado de onde ele vem (fone estéreo ou 7.1).
- **Limites**: um jogador por luta; a câmera foi testada só com câmera falsa e a voz depende do reconhecimento do navegador; o headset de áudio não rastreia movimento. Não há VR de verdade ainda.

### Treino guiado
- Cinco lições (golpear, esquivar, aparar, desenhar uma habilidade, primeira luta guiada) num ritmo lento (`Ritmo` em `combate_gestos.py`), sem XP, drops ou efeito no mundo. O servidor só dá a lição por cumprida quando viu, na reprodução da luta, o que ela pede.
- As instruções mudam entre mouse/toque e teclado; dicas visuais (faixas seguras, "toque aqui") somem depois de dois acertos.
- As primeiras 5 lutas reais têm aviso mais longo (aprendiz); depois o ritmo é o normal. Voz e câmera ainda não têm lições.
