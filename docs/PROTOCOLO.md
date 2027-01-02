# Protocolo de entrada (versão 1)

O cliente (qualquer um: navegador, Unity, Unreal, headset de VR) manda **o que a mão fez**, nunca o que
aconteceu. O servidor traduz para o log de gestos (`cardinal/combate_gestos.py`) e reproduz a luta do zero.
Implementação: `cardinal/protocolo.py` (tradução) e `cardinal/servico.py` (API).

## Espaço
- `x` de -1 (esquerda) a 1 (direita); `y` de -1 (topo) a 1 (chão). 1 unidade ≈ 1 m. Limite: |valor| ≤ 1,5.
- `t`: segundos desde o início da luta, no relógio do cliente.
- Três faixas de ataque do monstro: esquerda (x < -1/3), centro, direita (x > 1/3).

## Entradas
| tipo | campos | significado |
|---|---|---|
| `traco` | `pontos: [[x,y,t],...]`, `habilidade?` | começa no chão (`y ≥ 0,55`): **esquiva** para o lado do arrasto. Com `habilidade`: o desenho é conferido com o gesto dela (precisão 0..1). Senão: **golpe** (velocidade = comprimento/duração, no máximo 12 m/s; a mira é calculada pelo servidor contra o ponto fraco) |
| `toque` | `t, x, y` | **aparar** na faixa do toque |
| `defesa` | `t, acao: esquivar\|aparar, lado: -1\|0\|1` | teclado, voz, botão, câmera |

Vida e dano aparecem para a pessoa multiplicados por dez. O que é resumo (`dano`, `dano_de`, `dano_ate`, `dano_comum`, `mais_de`, `mais_ate` e os `efeitos` dos atributos) já vem multiplicado; o que é da luta (`hp`, `hp_max`, o `valor` dos eventos) não, e o cliente multiplica ao escrever.

O servidor **ignora** qualquer campo extra (`mira`, `dano`, `venceu`...): o cliente não escolhe o resultado.

## API (HTTP + JSON)
| rota | corpo | resposta |
|---|---|---|
| `GET /api/mundo` | | dia, zonas (monstros disponíveis, maré, estouro, mutação), solares, últimas notícias. Nada privado. |
| `GET /api/regras` | | gestos desenhados e presets |
| `GET /api/eventos` | | SSE: rumores, marés, estouros, mutações, feitos |
| `POST /api/jogador` | `{preset, nivel?}` | `{token, perfil}`. Com `nivel` (1 a 8), cria um companheiro simulado, de classe comum e força fixa; só em mundo de teste (o oficial responde 400). Pedir `guerreiro` ou `guardiao` devolve sempre a mesma Mécia e o mesmo Soeiro, com as armas que já têm. |
| `POST /api/treino/iniciar` | `{token, licao}` | uma lição do treino (`golpe`, `esquiva`, `aparo`, `habilidade`, `final`): mesmo combate, ritmo lento, sem XP, drops nem efeito no mundo. O retrato traz `licao: {progresso, meta, cumprida}` e `desfechos` dos ataques (`esquivou`, `aparou`, `levou`); quem decide que a lição foi cumprida é o servidor. |
| `POST /api/luta/iniciar` | `{token, zona, chefe?}` | semente, monstro, parâmetros do ponto fraco, regras |
| `POST /api/luta/entradas` | `{token, luta, entradas:[...]}` | **retrato** reproduzido pelo servidor: vida, fôlego, calor, recargas, ataques que vêm aí, dano, entradas traduzidas |
| `POST /api/luta/concluir` | `{token, luta}` | veredito final, drops, XP; o abate tira um monstro do território |

Enviar `entradas: []` serve de batimento cardíaco para receber o retrato.

## O que o servidor recusa (HTTP 422)
Ação datada do futuro (> 0,6 s à frente do relógio do servidor) ou do passado (> 0,4 s atrás, ou 1,4 s para gesto de toques, que só fecha depois da pausa; para ninguém
reagir ao resultado), pontos fora do alcance do braço, tempo fora da luta, tipo desconhecido, habilidade que o
personagem não tem, traço longo demais para um gesto. Ações com intervalo menor que 0,25 s são descartadas
(um braço humano não age mais rápido). Um lote recusado não deixa rastro na luta.

## Voz
O reconhecimento é do navegador (pt-BR); o dicionário (`esquiva esquerda`, `apara no centro`...) está em
`comando_de_voz` e no cliente.

## Ajuda de aprendizado
As primeiras 5 lutas reais têm aviso mais longo (+0,5 s na primeira, menos a cada luta; some na sexta) e o primeiro ataque demora mais.
A resposta de `/api/luta/iniciar` traz `ajuda_de_aprendiz` (s extras de aviso). Só o tempo muda: as regras de defesa são as mesmas.

## Mouse hoje, VR amanhã: a mesma lei do braço
Todo dispositivo manda a **trajetória** da mão (ou o tempo em que segurou a tecla); o servidor mede a velocidade
e a limita como a de um braço (`cardinal/balanco.py`): um teto absoluto e o **curso** (para chegar a `v` a mão
precisa percorrer `v² / (2·60 m/s²)`). Um peteleco curto de mouse não vale um golpe cheio: é preciso armar o
golpe, como no VR. Vale para o golpe de espada (`traco`) e para o martelo da forja.

O cliente de mouse converte pixels em metros com uma escala fixa (na forja, a altura da tela de jogo ≈ 1,8 m) e
marca cada ponto com o instante do evento do navegador (não o instante em que o código rodou). Um cliente de
VR manda as posições do controle em metros, no mesmo formato: nada muda no servidor.

## Forja ao vivo (versão 1)
Implementação: `cardinal/ferraria/ao_vivo.py`. Bancada de prática: a peça vai para as obras do jogador, sem XP,
economia nem efeito no mundo (por enquanto).

**Espaço da bigorna:** `x` de 0 a 1 ao longo da peça (fora disso o martelo bate na bigorna); `y` = altura da
cabeça do martelo acima da peça, em metros (0 = contato); `t` em segundos desde o início da sessão.

| tipo | campos | significado |
|---|---|---|
| `batida` | `pontos: [[x,y,t],...]` | balanço do martelo (mouse ou VR). O golpe acontece quando a cabeça cruza `y = 0`; força = velocidade de descida medida (máx. 9 m/s, cheia a 6 m/s), limitada pelo curso. Sem levantar 6 cm é só encostar. Sem cruzar é finta. |
| `batida_carregada` | `t0, t, x` | teclado: segurar carrega a força (cheia em 1 s), soltar bate em `x`. |
| `peca` | `t, onde: fogo\|bigorna` | pôr a peça no fogo ou tirá-la. No fogo esquenta, na bigorna esfria (relógio real). |
| `fole` | `t, nivel` 0..1 | quão quente o fogo fica. |
| `temperar` | `t, meio: ar\|oleo\|agua` | banho de têmpera. |
| `normalizar` | `t` | esfriar devagar, sem têmpera. |
| `revenir` | `t0, t` | segurar sobre o fogo e soltar na cor da película (150 °C + 8 °C/s; palha ≈ 9 s, azul ≈ 19 s). |
| `lixa` | `pontos` | passadas ao longo da peça: cobrir a peça, firme e no ritmo. |
| `lixa_tecla` | `toques: [[t, -1\|1],...]` | lixar no teclado alternando ← e → num ritmo regular. |

Na mão do jogador, cada golpe molda 1,6× e cada segundo de lixa vale 3× a conta dos artesãos simulados: as mesmas
decisões, menos repetição. Batidas a menos de 0,35 s uma da outra são descartadas. O cliente não manda força, cor, temperatura nem nota.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/forja/oficina` | `{token}` | a tela da forja antes do fogo. `receitas` (as do caminho da pessoa primeiro): `id`, `titulo`, `maestria` (como em `/api/producao`), `arma` (vazio se não é arma), `grupo` (`sua`, `outra`, `simples`), `texto`, `cuidado`, `da` (algum metal basta), `fora` (por que não vale na mão dela), `de_quem` (que caminhos a equipam) e `metais`: `id`, `nome`, `dito`, `pede`, `tem`, `falta` (vazio, ou o que falta e onde buscar), `conselho` (o banho certo para esta peça neste metal), nas da pessoa também `dano_de` e `dano_ate` (um ataque comum com ela, da peça mal feita à bem feita), `mais_de` e `mais_ate` (a diferença para a equipada, com sinal), `raridade`, `compara` (`sim`, `talvez`, `igual`, `nao`) e `veredito` (o mesmo, em palavras). `atual` é a arma equipada: `nome`, `detalhe`, `dano`, `raridade`, `complemento`. `com` é só o nome dela (vazio = a comum). `complementos`: `id`, `nome`, `faz`, `tem`, só os que estão na mochila. Não gasta nem começa nada. |
| `POST /api/forja/iniciar` | `{token, receita, material, dispositivo, complemento?}` | `conselho {banho, depois}` para a guia da bancada, regras públicas e o primeiro retrato. `complemento` (um id de `complementos`) recusa com 400 se não está na mochila ou se a peça não é arma, e só sai da mochila ao concluir. `dispositivo` é só telemetria: não muda regra. Recusa (400) se faltar o metal escolhido na mochila; o metal só é gasto ao concluir. |
| `POST /api/fundicao/ver` | `{token}` | a tabela da fundição (cada receita traz `pede`, as peças suas forjadas que a fornalha exige, e vem `pecas`, quantas você tem): `fundicao` (`produto`, `de`, `por`, `carvao`) e `mais` (máximo de vezes). |
| `POST /api/fundicao` | `{token, produto, vezes}` | `produto` é `ferro_refinado` (2 brutos + 4 moedas) ou `aco` (2 refinados + 8 moedas); `vezes` de 1 a 10. Devolve `carvao` gasto e o `jogador`. Recusa se faltar metal ou moedas. |
| `POST /api/forja/entradas` | `{token, forja, entradas}` | retrato reproduzido: fase, onde está a peça, fole, cor aparente, incandescência, perfil, golpes e a resposta de cada gesto (`o metal cedeu bem`, `frio: não cede, só tensiona`...). `entradas: []` é o batimento. |
| `POST /api/forja/concluir` | `{token, forja}` | `item` (nota, qualidade, forma, dureza em HRC, tenacidade, acabamento), `raridade_dita` (a raridade da arma, com acento, para a tela), `defeitos` por etapa, `eco` (o que se ouve ao terminar), `respondeu` (o cliente toca uma batida distante) e `complemento` (o nome do que saiu preso nela, ou vazio: se a peça trinca, ele fica na mochila). `de_empunhar` só é verdadeiro se a peça serve ao caminho da pessoa. |
| `POST /api/alquimia/iniciar` | `{token, receita, dispositivo}` | `bancada`, regras públicas e o primeiro retrato. Recusa (422/400) se faltar ingrediente (diz qual) ou se a mochila de frascos estiver cheia. |
| `POST /api/alquimia/entradas` | `{token, bancada, entradas}` | retrato: `aspecto`, `chama`, `textura` por ingrediente, `volume`, `cheiro_de_queimado`, `pronta` e a resposta de cada gesto. Gestos: `moer{ing,toques}`, `despejar{ing,t0,t}`, `chama{t,nivel}`, `mexer{toques}`, `engarrafar{t}`. Nunca traz temperatura nem nota. |
| `POST /api/alquimia/concluir` | `{token, bancada}` | `frasco`, `qualidade`, `nota`, `queimou`, `valor`, `venda` (o que a Guilda de fato paga), `repara` (quanto do fio o óleo devolve), `defeitos` por etapa. Só aqui os ingredientes saem da mochila. O perfil traz `frascos`. |
| `POST /api/alquimia/usar` | `{token, frasco, obra}` | perfil. Óleo de Lâmina devolve fio à obra; com a lâmina inteira recusa e o frasco fica. |
| `POST /api/leilao` | `{token, pagina, receita?, raridade?}` (texto vazio = todas; filtra a lista inteira) | os lotes abertos, 40 por página (`pagina`, `paginas`, `total`; os seus primeiro, depois do que acaba primeiro ao sem prazo): `id`, `obra` (receita, título, nome, raridade, nota, qualidade, durabilidade, `vista`, `historia`), `vendedor` (`Guilda`, `você` ou `um aventureiro`: nunca quem é), `valor` de referência, `lance` atual, `lidero`, `proximo_lance` (nulo se só preço fixo), `compre_ja` (nulo se não aceita), `maximo` (o teto: nenhum lance chega a ele) e `dias_restantes`; mais `duracoes` e `dia`. Vencidos são liquidados antes de responder. |
| `POST /api/leilao/anunciar` | `{token, obra, dias, compre_ja}` | põe uma peça sua. O preço não é seu: lance mínimo é o valor, e `compre_ja` (booleano) liga o preço fixo (valor mais ágio). `dias` é 2, 6 ou 14. Só o autor leiloa peça de assinatura; lâmina com núcleo ou palavras é do dono; peça de lote e lembrança do Cavaleiro são recusadas. Devolve `lote`. |
| `POST /api/leilao/lance` | `{token, lote, valor}` | cobre o lance de quem lidera (mínimo 5% acima). As moedas saem na hora e voltam a quem é coberto. A partir do preço fixo, é compra. |
| `POST /api/leilao/comprar` | `{token, lote}` | "compre já": fecha e entrega a peça agora. Devolve `pago`. |
| `POST /api/leilao/cancelar` | `{token, lote}` | só quem vendeu e só sem lance: a peça volta. |
| `POST /api/encomenda` | `{token}` | (traz também `raridades`, só as que a pessoa conhece; no leilão, e as que estão à venda; `pecas`: as receitas que se pode pedir; `ferreiros`: apelidos de quem já forjou e está no mundo, para direcionar) as encomendas que você vê: suas, as que aceitou, as dirigidas a você e as abertas (até 100). Cada uma: `id`, `receita`, `nota_min`, `raridade_min`, `reagentes` dados, `ouro`, `de`, `minha`, `para`, `dirigida_a_mim`, `estado` (`aberta`/`aceita`), `aceita_por`, `aceitei`, `dias_restantes`, `piso` e `teto` de ouro. Mais `receitas` (reagentes por peça), `raridades` e `dia`. |
| `POST /api/encomenda/preco` | `{token, receita, nota_min, raridade_min, reagentes}` | o `piso` e o `teto` de ouro para um pedido, antes de publicar. |
| `POST /api/encomenda/publicar` | `{token, receita, nota_min, raridade_min, reagentes, ouro, para, reabrir}` | publica e põe ouro e reagentes em depósito. `para` é o apelido de um ferreiro no mundo (2 dias para aceitar); `reabrir` (booleano) manda o pedido ao quadro se ele não aceitar. Devolve `encomenda`. |
| `POST /api/encomenda/aceitar` | `{token, id}` | aceita (a mão precisa chegar à raridade pedida); 7 dias para entregar. |
| `POST /api/encomenda/recusar` | `{token, id}` | o ferreiro de um pedido dirigido diz não. |
| `POST /api/encomenda/cancelar` | `{token, id}` | só quem pediu e só enquanto ninguém aceitou: ouro e reagentes voltam. |
| `POST /api/encomenda/entregar` | `{token, id, obra}` | entrega uma peça sua (sem história gravada, fora de lote, com a nota e a raridade pedidas). Paga `moedas` (menos 5% de `imposto`) e os reagentes; a peça vai a quem pediu. |
| `POST /api/obra/vender` | `{token, obra}` | a Guilda compra uma peça de **lote** (`em_serie`, não entregue, fora da mão): `moedas` de um quarto a uma vez o que o ferro custaria solto (pela nota e pelo desgaste; nunca mais que isso); recusa lâmina com núcleo ou palavras e o perfil. A peça sai da lista, libera lugar e a Guilda a revende no leilão (recusa a venda se o estoque dela estiver cheio). Obra de assinatura não se vende por aqui. |
| `POST /api/alquimia/vender` | `{token, frasco}` | `moedas` pagas pela Guilda (de 0,5 a 1 vez o custo dos ingredientes soltos, pela nota e pela raridade do frasco; queimado, um quarto) e o perfil. Abrir outra bancada fecha a anterior sem gastar nada. |
| `POST /api/producao` | `{token}` | a fila: `vagas`, `receitas` (`oficio` `alquimia` ou `forja`, `aberta`, `provada`, a maior raridade já feita ao vivo; `maestria` com `raridade`, `dito` e `nota`; `materiais` com `id`, `nome`, `pede`, `tem` e `onde`; `lote` com `da`, quantas peças o material permite, `fechado`, o motivo se ainda não abriu, e `chances`, faixas `{ate, partes: [{raridade, dito, em_cem}]}` por tamanho do lote; e `ingredientes`: na forja é o ferro bruto repetido, uma vez por unidade que cada peça gasta) e `fila` com `posicao`, `receita`, `titulo`, `oficio`, `pecas`, `prontas`, `retiradas` e `falta_dias`. |
| `POST /api/producao/iniciar` | `{token, receita, pecas}` | abre um lote (1 a 30 peças). Exige uma peça ao vivo da receita e um conjunto de ingredientes por peça (na forja, `ferro_bruto`: 2 por ferradura ou faca, 4 por espada curta); o material sai da mochila agora. |
| `POST /api/producao/retirar` | `{token, lote}` | passa para a mochila de frascos o que ficou pronto (`retirados`, `raridades`). Mochila cheia: o que está pronto espera. Lote da forja entrega obras (`obras`: os ids, na lista da pessoa), sem limite de mochila. |
| `POST /api/producao/cancelar` | `{token, lote}` | devolve o material do que não começou (`devolvidos`); o que já ficou pronto continua para retirar. |

## Combate clássico: alvo selecionado (versão 1)
Implementação: `cardinal/combate_classico.py`. Mesmas regras de poder do combate por gestos (poder, vida do
monstro, habilidades, teto); muda a forma de agir: ataque automático, barra de habilidades com recarga global
(1,5 s), recarga própria, conjuração e alcance. Sem gesto não há precisão: toda habilidade vale como um gesto
bom (0,8), nunca perfeito, então quem joga por gesto continua com o teto mais alto.

Espaço: metros no chão (`x`, `z`); jogador começa em (0, 0) e o monstro em (0, 14). O monstro entra em combate
quando o jogador chega a 10 m ou o fere, e persegue até o alcance.

| tipo | campos | significado |
|---|---|---|
| `posicao` | `t, x, z` | onde o jogador quer estar. O servidor limita a 7 m/s (+30% de folga): teletransporte vira corrida e o retrato corrige o cliente. |
| `habilidade` | `t, id` | usar uma habilidade da barra. Falhas (`fora de alcance`, `em recarga`, `ainda não está pronto`, `<Habilidade> pede uma arma rara ou melhor na mão (a sua é incomum)`, `<Habilidade> pede mais calor da forja (5 de 40)`...) voltam como evento `falhou`, sem recusar o lote. |
| `cancelar` | `t` | interrompe a conjuração. |

Conjuração é interrompida se o jogador se mexer mais de 0,3 m. Investida: 8 a 25 m, leva ao alvo e atordoa 1,5 s.
Couraça de Ferro: −40% de dano por 6 s.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/classico/iniciar` | `{token, zona, chefe?}` | luta, monstro, `barra` (recarga, conjuração, alcance de cada habilidade), regras e o primeiro retrato. |
| `POST /api/classico/entradas` | `{token, luta, entradas}` | retrato: vida e calor do jogador, posições, conjuração, recargas (`recargas_lista`), vida do monstro, eventos dos últimos 2 s (`dano`, `ferido`, `falhou`, `interrompida`, `efeito`, `vitoria`, `derrota`). |
| `POST /api/classico/concluir` | `{token, luta}` | igual ao da luta por gestos: XP, saque e um monstro a menos no mundo. |

## Zona viva compartilhada (várias criaturas, vários jogadores)
Implementação: `cardinal/zona_viva.py`. O Campo Aberto como lugar: 9 pontos de origem espalhados ao norte da
vila, cada um ocupado por uma criatura do território (sem passar do que o território tem; zona vazia = errantes,
que não contam no território). **Uma simulação por zona para todos os jogadores** (até 40); as regras do jogador
são as do combate clássico. Sem ninguém dentro, a zona dorme e as criaturas voltam ao território.

- **Criaturas:** vagam até 5 m do ponto; entram em combate quando um jogador chega a `6 + 8 × perigo` m (perigo 0
  é pacífico) ou quando são feridas; guardam a **ameaça** de cada jogador (dano causado; chegar perto vale 1) e
  perseguem quem tem mais ameaça entre os que estão de pé; a cada terceiro ataque (perigo ≥ 0,2) preparam um
  **golpe pesado** de 1,5 s (×2,2), que **Investida** ou **Martelo de Batalha** interrompem; a mais de 35 m do ponto
  desistem, voltam, se curam e esquecem a ameaça; abatidas, o ponto ganha outra criatura em 30 s.
- **Recompensa só para quem participou:** cada jogador que feriu a criatura ganha o próprio XP (calculado pelo poder
  dele) e o próprio saque, e os contratos dele contam. Estar perto ou no mesmo grupo não basta (sem atalho de nível).
  O território perde **um** monstro por abate, não um por participante.
- **Queda:** com vida 0 o jogador fica caído. Sozinho (sem aliado de grupo de pé na zona), renasce em 5 s na entrada
  da vila (0, −6). Com aliado, espera até 30 s para ser **reanimado** e pode pedir `renascer` a qualquer momento.
  Reanimar: só alguém do mesmo grupo, a até 4 m, canalização de 3 s, interrompida se quem reanima anda ou apanha;
  volta com 40% da vida. Fora de combate recupera 6 de vida por segundo.
- **Ids públicos:** cada personagem tem um `id` público (`j` + 8 hexadecimais) e um apelido. O token nunca aparece
  para os outros.
- **Relógio:** cada sessão conta o tempo a partir da própria entrada (`t` das entradas, `t` do retrato e dos eventos);
  o servidor converte para o relógio da zona. Entrada até 1 s atrasada é aplicada no instante atual. Sem contato por
  60 s, o jogador sai da zona (não fica parado lá como alvo).

| rota | corpo | resposta |
|---|---|---|
| `POST /api/zona/entrar` | `{token, zona}` | `zona_viva`, `id`, `apelido`, nome, `barra`, regras (ponto de renascer, coleira, golpe pesado, tempos de queda e de reanimar) e o primeiro retrato. |
| `POST /api/zona/entradas` | `{token, zona_viva, entradas, desde}` | retrato: `jogador` (id, apelido, vida, caído e `renasce_em`, alvo, conjuração, recargas, `grupo`), `outros` (id, apelido, posição, fração de vida, caído, `grupo` = do seu grupo, conjurando), `criaturas` (id, monstro, posição, estado, vida, `contra_voce`, `alvo_de`, pacífica, errante, golpe pesado em preparo, atordoada) e os eventos que você pode ver com número maior que `desde`. |
| `POST /api/zona/sair` | `{token, zona_viva}` | abates na sessão e o perfil. |

Atravessar a borda de um ladrilho (A2.3b): a sessão (`zona_viva`) é a mesma e a pessoa também (vida, recargas e reserva seguem); o servidor a leva para a zona vizinha, no mesmo ponto, sem pedir nada ao cliente. `t` do retrato e a numeração `n` dos eventos continuam de onde estavam. Mudam: os `ids` de criatura (são da zona: o cliente lê as criaturas de cada retrato, sem guardar a lista), `outros` (quem está na outra zona não aparece) e o alvo, que se perde. Quem está caído, conjurando ou em luta não cruza. A borda sem vizinho é um salto: o servidor põe a pessoa de volta dentro (`salto` sobe, como numa investida), e isso já vale hoje nos limites do Andar (x −512 e 512, z −904 e 120). `LIMITE_DO_MAPA` (1000 m) ainda vale e tem de crescer com o Andar (A2.6). Quem encosta numa borda de onde não passa (sem ladrilho do outro lado, ou em luta) é posto de volta dentro e recebe o evento privado `borda {jogador, texto, curto}`: `texto` é a frase inteira (caixa de conversa) e `curto` a que flutua sobre o personagem; no máximo um a cada 8 s por sessão. Quem cruza recebe também o evento privado `ladrilho {jogador, zona, nome, regioes, fornalhas, veios}` (A3.2): os campos de caça (como em `regras.regioes`), as fornalhas e os veios do ladrilho novo (como em `regras`) e o nome do lugar; o cliente troca os campos e acrescenta ou atualiza o resto. Vem também ao voltar ao vale. Campo novo só acrescenta.

Entradas: `posicao {t,x,z,salto?}` (`salto` é o último `jogador.salto` recebido: o servidor ignora posições de antes de uma investida ou renascimento; `jogador.trajeto` são os pontos por onde a última investida passou, contornando obstáculos), `alvo {t,id|null}`, `atacar {t,alvo}` (começa o golpe comum sem gastar habilidade; saca a arma; `jogador.atacando` e `jogador.ao_alcance` dizem em quem e se dá para acertar daqui), `habilidade {t,id,alvo}`, `cancelar {t}`, `reanimar {t,alvo}` (id
público de um aliado caído), `renascer {t}` (caído: volta já para a vila), `usar {t,id}` (na masmorra: o sinal de uma placa ou `gongo`, a até 3 m), `janela {t,aberta}` (há uma janela do jogo aberta: no campo, quem parou longe de bicho bravo lê em sossego até sair do lugar ou fechar), `arma {t,guardada}` (guarda ou saca a espada; usar uma habilidade também a saca, e guardada ela não dá o golpe automático).

Eventos públicos: `chegou`, `saiu`, `apareceu`, `alvo_da_criatura`, `dano` (com `de`), `acertou` (criatura acertou
`jogador`), `monstro_conjurando`, `interrompeu`, `abatida` (para quem não participou, com `participantes`), `desistiu`,
`voltou`, `conjurando`, `reanimando`, `reanimado`, `jogador_caiu`, `jogador_renasceu`.
`fugiu` e `escapou`: no campo, alguns bichos quase vencidos tentam fugir (estado `fugindo`).
Eventos só seus: `hesitou` (o golpe de surpresa não veio), `aggro`, `ferido` (com `golpe`; `golpe: "protegido"` é o que você tomou de um aliado), `abateu` (com o seu `xp`, `drops` e `contratos`), `falhou`,
`interrompida`, `efeito`, `derrota` (com `espera`), `renasceu`, `ficou` (o Ficar segurou a sua queda), `firmou` (algo tentou empurrar você e o Firmar o Pé segurou), `devolveu {id, valor}` (o Golpe no Pesado devolveu recarga).

**Posição e atraso:** o retrato sempre fala do passado. O cliente guarda por onde passou nos últimos 2,5 s e só corrige o jogador se o servidor
o vê num ponto onde ele nunca esteve (ou se `salto` mudou). O servidor recupera até 0,7 s de corrida de uma vez; a média nunca passa da velocidade máxima.

### Caminhos e artes
`GET /api/regras` traz `caminhos`: `{id, nome, dom, texto, na_mao, habilidades: [{id, nome, texto}]}`. Mago, Caçador e Sacerdotisa só existem na zona viva.

- **Barra:** cada habilidade traz também `texto`, `custa`, `ganha` e `raio`.
- **Retrato:** `jogador.reserva` é `{nome, valor, brasa, limite, apagado}` ou nulo (Calor do mago, Voz da sacerdotisa, de 0 a 100); `outros[].chama` vai de 0 a 1; `criaturas[]` traz `lenta`, `presa`, `marcada` e `reunida` (o bando que a Couraça de Ferro de um Guardião reuniu).
- **Entrada `habilidade`:** em cura, repique e chamar de volta, `alvo` pode ser o id de um jogador. Nulo: o servidor escolhe quem mais precisa.
- **Árvore do degrau Normal (A1.2):** `jogador.estados` é `{firme, ficar, escudo, protegido_por, rastro, corre, represa}` (segundos que restam; `protegido_por` é o id de quem toma o seu golpe, ou vazio; `corre` é o multiplicador de velocidade que o jeito dá, 1 sem jeito, e **o cliente deve correr nessa velocidade**; `represa` vai de 0 a 1, ou nulo para quem não tem a habilidade). `rastro` (na raiz do retrato) é `[{id, monstro, nome, pos, unico}]`, vazio sem o Ler o Rastro; `armadilhas` é `[{pos, raio, resta}]`, só as suas; `chao` é `[{id, pos, raio, resta}]`, o chão que queima a até 130 m. `criaturas[]` traz também `queimando` e `fraca` (esfriada: bate menos). Todos os campos só acrescentam.
- **Eventos novos (públicos):** `chao {id, jogador, pos, raio, ate}` (o Muro de Calor se acendeu), `escudou {jogador, por, valor}` (o escudo de um aliado segurou um golpe), `provocou {jogador, criatura, id}`, `armadilha_pegou {criatura, jogador, pos}`. Armadilha e Ler o Rastro **não** mandam `arte`: quem os usa não aparece. O evento `arte` de uma flecha em linha traz `linha: true` e `comprimento` (a faixa sai de `de` em direção a `pos`); `raio` já conta o jeito de quem usou. Na barra, `efeito` pode ser agora `lento`, `firme`, `devolve`, `provocar`, `proteger`, `ficar`, `queima`, `armadilha`, `rastro` ou `escudo`; a represa e o jeito não vão para a barra.
- **Eventos:** `arte {id, jogador, de, pos, raio, sobre}`, `curou {jogador, por, fonte, valor}`, `transbordou {jogador, valor}`, `combinou {jogador, com, id}` (só para quem ganhou: `id` é `bando` quando a chuva de fogo feriu mais o bando reunido, `brasa` quando o reparo de um Ferreiro devolveu calor), `conjurando {jogador, id, fim, pos?, raio?}`.

### O mapa
Implementação: `cardinal/mapa.py`. As criaturas do Campo Aberto nascem em três **regiões**, cada uma com o seu bicho. `regras.regioes`, na entrada, traz `id`,
`nome`, `pos`, `raio` e `nativo`. Em `/api/guilda`, cada item de `meus` traz `monstro` (vazio = qualquer um) e `regioes` (para onde a missão aponta).

| rota | corpo | resposta |
|---|---|---|
| `POST /api/mapa` | `{token}` | `visto` (32 linhas de 0 e 1, do sul para o norte), `lugares` (só os que a pessoa já viu, com `icone`, `nome` e `pos`), `fartura` por região, `canto` e `lado` em metros. |

### A masmorra
Implementação: `cardinal/masmorra.py`. `POST /api/zona/entrar` com `zona: "dungeon"` abre o Depósito do Rei Golem: **uma cópia por grupo**
(ou por pessoa sozinha), que fecha quando fica vazia. Só entra quem está a até 8 m de `regras.boca` no Campo Aberto, ou quem tem o grupo lá
dentro. Voltar é entrar em `campo_aberto`: o jogador sai diante da boca.

- **Resposta da entrada:** traz `planta` (`salas` em `[x0, z0, x1, z1]`, `colunas`, `portas`, `gongo`, `saida`, `fundo`, `luzes`), em metros próprios da masmorra.
- **Retrato:** traz `masmorra`: `portas` (`id`, `aberta`), `inscricao`, `placas` (`palavra`, `pos`, `acesa`), `colunas` (inteira ou não), `rachada`
  (segundos que faltam para a couraça fechar), `pancadas` (`pos`, `raio`, `resta`, `total`), `bracada` (o mesmo formato, em volta do chefe; nulo sem braçada), `conta` (o teto vai
  descer no salão inteiro: `resta`, `total`, `abrigos` [[x, z]] e `raio` dos lugares seguros, e `seguro`, se você está a salvo onde está; nulo fora disso), `fazer` (a tarefa do último passo
  da jornada, com o chefe resolvido) e `falta_ver` (se a pessoa ainda não olhou o que há no fundo), `martelo` (o lugar dele, só depois disso), `vencida` e `restam` (trabalhadores de pé).
- **Eventos:** `bracada` (o aviso), `empurrou {jogador}`, `conta {ate, total}`, `conta_caiu {seguros, rachou}`, `porta`, `placa` (`certa`), `gongo`, `pancada` (o aviso), `pancada_caiu`, `coluna` (desabou sobre o chefe), `chamado`, `refez`
  (todos caíram: a sala do chefe volta ao começo) e `masmorra_vencida` (`texto`, `em_paz`).
- A vida do chefe cresce com o número de pessoas. O perfil guarda `conquistas` por zona.

### Encontros de uma pessoa só
No Campo Aberto o retrato traz `cavaleiro`: `pos` (ou nulo), `postura` (o modelo `cavaleiro_<postura>`), `pode` (o que `usar` aceita agora), `marca`,
`passou` (0 a 1), `chamando`, `capela` e `ajoelhado`. O evento `cavaleiro` (`momento`, `texto`) conta o que houve. Criatura com dono só aparece no
retrato e nos eventos de quem é dono dela. O que leva ao encontro não se documenta aqui: está em NUCLEO, que conta os segredos.

### Apelido e grupos
| rota | corpo | resposta |
|---|---|---|
| `POST /api/apelido` | `{token, apelido}` | perfil. 3 a 16 letras, números, espaço, hífen ou apóstrofo; único (sem diferença de maiúsculas). |
| `POST /api/grupo` | `{token}` | `grupo` (id, `membros` com id, apelido, líder e zona, `voce_lidera`, máximo) ou `null`, e os `convites` recebidos. |
| `POST /api/grupo/convidar` | `{token, apelido}` | o grupo (criado na hora, se você não tinha). Convite vale 2 min. |
| `POST /api/grupo/aceitar` | `{token, grupo}` | o grupo. Até 5 membros. |
| `POST /api/grupo/recusar` | `{token, grupo}` | o mesmo de `/api/grupo`, já sem o convite. |
| `POST /api/grupo/palavra` | `{token, id}` | o grupo. Oferece a palavra a um membro, ou aceita a dele. Só vale quando `grupo.palavras` é verdadeiro; cada membro traz `palavra` (`pedida`, `recebida`, `dada` ou vazia). |
| `POST /api/grupo/armar` | `{token, id, obra}` | entrega uma arma sua a um companheiro simulado do grupo, que a empunha na hora; `obra: 0` pede de volta. Responde o grupo e um `texto`. A arma que ele largou volta a quem a deu. Nos `membros`, um companheiro simulado traz ainda `companheiro: true`, `classe`, `dano_comum` e `vista_comum` (com a arma da estrada), `arma` (`id`, `nome`, `titulo`, `material`, `nota`, `raridade`, `vista`, `icone`, `dano` na mão dele, `sua`) ou `null`, e `pode_dar`, as suas que servem nele, com os mesmos campos. Membro com `sumiu_la: true` sumiu de dentro de uma masmorra sem ter saído por vontade. |
| `POST /api/grupo/sair` | `{token}` | sobrou um: o grupo se desfaz; saiu o líder: o próximo lidera. |

Grupos não são salvos (duram enquanto o servidor está de pé); apelido e id público são salvos com o personagem.

### A conversa
Implementação: `cardinal/conversa.py`; palavras em `mundos/<mundo>/conversa.json`.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/conversa` | `{token, canal: "perto"\|"grupo"\|"grito"\|"sussurro", texto, para?}` | `{dito, perto}`: o texto já coberto e quantos estavam ao alcance (conta quem silenciou quem fala, para ninguém descobrir). Recusa: 422 com o motivo. No sussurro, `para` é o id ou o apelido, e a resposta traz `para {id, apelido}`. |
| `POST /api/conversa/sussurros` | `{token, de: "todos"\|"grupo"\|"ninguem"}` | a mesma resposta de `silenciar`. Quem recebeu um sussurro sempre pode responder, por dez minutos. |
| `POST /api/conversa/silenciar` | `{token, id?, silenciar?}` | `{silenciados: [{id, apelido}], sussurros}`. Sem `id`, só mostra. Quem foi silenciado não ouve aviso, e também não consegue mais convidar. |
| `POST /api/conversa/denunciar` | `{token, id, motivo}` | motivos: `ofensa`, `assedio`, `anuncio`, `dado_pessoal`, `outro`. Leva as últimas falas que quem denuncia ouviu, e silencia. |

A fala chega no retrato como evento `fala {canal, de, apelido, texto, cru}`: `texto` com palavrões cobertos, `cru` como foi dito. "Perto" são 32 m; o grito, 96 m, uma vez a cada 12 s, e chama até três bichos bravos que estejam a 22 m (no salão do Guardião, é o som mais alto que se pode fazer). O sussurro chega aos dois, com `com` e `com_nome` de quem o recebe, em qualquer lugar do mundo.
Três denúncias de pessoas sem grupo em comum, em uma hora, descansam a voz por meia hora; o resto quem decide é o autor, com `moderacao.py`.

## A jornada

Implementação: `cardinal/jornada.py`. No Campo Aberto, o retrato traz `jornada`: `{passo, total, titulo, texto, marca: {pos, raio} | null}`, ou nulo se foi dispensada no tutorial ou depois do fim. `pergunta`, quando há, é o que a pessoa ainda não sabe. `raio` zero é um ponto; maior, um campo.
Traz também `qual` (o nome do passo: `mestra`, `caca`, `venda`...; `oferta` quando alguém espera resposta; `depois` quando o capítulo acabou), `fazer` (a tarefa em uma linha), `feitos` e `total_do_passo` (de 0 a 1 no que se cumpre de uma vez; na caravana são metros). São campos novos: quem não os lê continua funcionando.
Cumprir um passo gera o evento privado `jornada {texto, tarefa, fim, moedas, treme}` (`tarefa` é o que se acabou de cumprir; com `treme`, o chão bate junto; `sabe` e `falta`, quando há, são o que se descobriu e a pergunta que fica; no fim do capítulo vêm também `letreiro` e `letreiro_menor`). `POST /api/jornada {token, seguir}` dispensa (`false`) ou chama de volta (`true`), e devolve `seguindo` e `acabou`.
`abateu` e `aggro` trazem `dito`: a frase do registro, já na voz do mundo. O número fica em `xp` e `drops`.

### O Cinzal

Implementação: `cardinal/cinzal.py`. Só para quem está no passo `cinzal` (e, por um instante, mais tarde), o retrato do Campo Aberto traz `cinzal`: `rastros` (`{id, nome, pos, visto}`, os de até 70 m), `couro` (posição, ou nulo), `avental` (verdadeiro se já dá para examiná-lo), `pode` (vazio, o `id` de um rastro ao alcance, `decidir` ou `avental`) e `longe` (`{pos, olha}` ou nulo).
Quem joga responde com `usar {id}`: um rastro (`pegadas`, `coelho`, `tira`), `poupar`, `terminar` ou `avental`. O evento privado `cinzal {momento, texto, titulo?, agora?, sabe?, falta?}` (`agora`: o que fazer em seguida, em `rastro`; `sabe` e `falta`: o que se descobriu e a pergunta que fica, em `rastro` e `parou`) conta o que houve: `rastro`, `ergueu`, `sumiu`, `errou`, `cedeu`, `parou`, `poupou`, `terminou`, `longe`.
Campos novos de criatura no retrato: `oculta` (sumida: não se desenha) e `deitada`; estado novo `mancando` e `deitada`. O aviso do salto é `monstro_conjurando` com `nome: "Salto"`, e a ferida vem com `golpe: "salto"`. Em `jogador`, `acorda_perto` diz que a queda não leva à vila.

### O Risca-Chão

Implementação: `cardinal/risca_chao.py`. Perto dele, ou do lugar que ele acabou de deixar, o retrato do Campo Aberto traz `unico`: `perigo` (mostrar o aviso), `riscos` (`[x0, z0, x1, z1]`, no chão) e `velhos`, `luta`, `resta` (s até ele ir embora), `quedas` (quantas a pessoa ainda pode ter; -1 fora da luta), `preso` (s com a lâmina cravada), `caiu` e `deitado`, `diz` (a pessoa já conhece o golpe: a tela pode dizer o que fazer) e `risco`, nulo ou `{fase: "risca" | "corre", de, ate, falta, aviso, livre, em_voce}`; `livre` é quantos metros, a partir de `de`, ele ainda corre sem força.
Eventos: `risco {criatura, jogador, fim}`, `cravou {criatura, ate}` e `lasca`; e o privado `unico {momento, texto, ...}`, com `momento` em `perigo`, `viu`, `licao`, `cravou`, `partiu`, `marca` (`nome`, `da`, `tira`, `sai`), `venceu` (`nome`, `faz`, `sabe`, `falta`) e `presente` (`nome`, `faz`: o que só se ganha uma vez, como a Pedra da Conta). `ferido.golpe` ganha `risco` e `risco_licao`; `firmou` traz `pedra` se foi ela que segurou.
Cada criatura traz `posto` (`rara`, `nomeada`, `elite`, `chefe`, `forte` se só está muito acima desta pessoa, ou vazio), `legenda` (o que vai embaixo do nome) e `forte` (algum posto; fica para clientes de antes). O perfil traz `marca` (`nome`, `da`, `tira`, `sai`), ou nulo. `/api/informante` aceita `acao: "risca"` e traz `risca`.

## Os chamados

Implementação: `cardinal/chamados.py`; textos em `mundos/<mundo>/chamados.json`. No Campo Aberto, o retrato traz:
- `janela`: `{id, titulo, texto, objetivo, moedas, resta, total}` enquanto um chamado espera resposta, ou nulo. O servidor a fecha sozinho quando o tempo acaba ou uma luta começa.
- `chamados`: os já atendidos, `[{id, titulo, objetivo, tipo, monstro, feitos, total, regioes}]`.

`POST /api/chamado {token, id, aceitar}` responde a janela (409 se ela já passou). Cumprir gera o evento privado `chamado_cumprido {titulo, texto, moedas}`. Para largar um, `POST /api/guilda/abandonar`, sem prejuízo para a palavra de ninguém.

## A pedreira e o Guardião

Implementação: `cardinal/guardiao.py` (o mundo) e `cardinal/silencio.py` (a luta). `regras.pedreira` diz onde fica e se está `aberta`.
`POST /api/pedreira {token, zona_viva, acao, obra?}`, com `acao` em `ver`, `elo` (dá a obra à corrente), `nome` (grava ou tira o seu) e `receber`, devolve `estado` (`parada`, `pronta`, `acordado`, `vencido`), `texto`, `dito`, `trabalhos` (`{id, feito, meta, pronto}`), `resta` (a menor parte da vida dele a que alguém já chegou), `tentativas`, `servem`, `venceram` e `nomes` (só de quem quis gravar), `venceu`, `ajudou`, `gravado`, `receber` e `jogador`.
`POST /api/zona/entrar` com `zona: "fundo"` desce ao salão do assalto: até 40 pessoas, de vários grupos. Quem é do mesmo grupo cai sempre junto; com a luta começada ou o salão cheio, abre-se outra cópia. A vida dele é a mesma para todas. A resposta traz `planta` com `tipo: "fundo"`.
No retrato, `guardiao`: `fase`, `luta`, `vida`, `barulho` (o seu, 0 a 1) e `ouve` (a linha a partir da qual ele escuta), `tapando` e `exausto` (segundos em que está aberto), `pedido {aviso, resta}`, `grito {resta, total}`, `abrigos` (de pé ou não), `correntes {id, pronta}`, `pancadas {pos, raio, resta, total, tipo}`, `fechada` (só 12 s depois de ele acordar), `vencido`, `eco`, `quantos` (de pé no salão), `tamanho` (para quantos a luta foi medida) e `peso {resta, total, precisa, raio, lugares: [{pos, ha}]}`: cada lugar precisa de `precisa` pessoas dentro do `raio` quando `resta` chegar a zero. `{tipo: "usar", id: "corrente1"}` puxa uma corrente.
O barulho é medido no servidor, pela velocidade das posições (até 3,6 m/s não soa) e pelos golpes: o cliente não manda nada a mais.
Eventos: `guardiao_fala`, `fase`, `batida_no_fundo`, `pedido_fim`, `corrente`, `gritou`, `pancada`, `pancada_caiu`, `peso_caiu {seguraram}` e `guardiao_vencido`.

## Guilda do jogador real (vila)
Moedas do visitante, contratos de caça permanentes (Campo Aberto: 5 lobos = 30, 3 javalis = 40, 6 coelhos = 12) e os
pedidos do mundo que o jogador consegue cumprir de verdade: **caçadas** no Campo Aberto (contam os abates da zona
viva) e **encomendas de equipamento** (entregar uma obra da forja com a receita e a nota pedidas; a obra fica
marcada como entregue). Aceitar um pedido do mundo o **reserva** (estado `com_visitante`): os aventureiros simulados
deixam de vê-lo; abandonar devolve ao quadro; vencido, o dia o encerra (`venceu_com_visitante`), a Guilda pede de novo e o `id` vem em `expirados` na próxima vez que a pessoa olhar o quadro. Entregar cumpre o pedido no mundo (rendimento,
necessidade atendida; encomenda escala pela nota, como na oficina) e paga a recompensa. Caçada de chefe e missões
de escolta/entrega ainda ficam só para os simulados. A mochila de saque é vendida ao armazém da Guilda.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/guilda` | `{token}` | quadro: dia, moedas, `contratos`, `pedidos` (com `disponivel` e `motivo`), `meus` (progresso e `pronto`), `saque` (itens e valor), `expirados`. |
| `POST /api/guilda/aceitar` | `{token, pedido}` | o quadro (até 5 pedidos ao mesmo tempo). |
| `POST /api/guilda/abandonar` | `{token, pedido}` | o quadro. |
| `POST /api/guilda/entregar` | `{token, pedido}` | o quadro e `entregue` (recompensa, obra usada, se o mundo mudou). |
| `POST /api/guilda/risca` | `{token, pedido?}` | o quadro, com a fala da Mestra sobre o Risca-Chão no lugar da do dia, e `jogador`. Com `pedido: "unguento"`, ela tira a Marca do Risco (gasta uma gordura de coelho e um fel de lobo). Só perto dela. |
| `POST /api/guilda/vender` | `{token, so?}` | o quadro e `venda` (itens e moedas). Com `so {material, raridade, quantos}`, vende só aquilo; sem ele, a mochila inteira. |

Os abates da zona viva devolvem, no evento `abateu`, o progresso dos contratos (`contratos`).

O quadro traz também `fala`: o que a Mestra diz hoje, conforme o dia, os contratos prontos e a mochila.

## Vestígios e diário
Implementação: `cardinal/vestigios.py`. O retrato da zona traz `vestigios` (`id`, `nome`, `pos`, `visto`, `ao_alcance`)
só dos que estão a até 16 m; examina-se a até 3,6 m.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/vestigios/examinar` | `{token, zona_viva, vestigio}` | `id`, `nome`, `texto`, `inscricao`, `novo`, `batidas` (quantas vezes o chão responde) e, quando o jogador já tem o que precisa, `revelacao`. `sabe` e `falta`, quando há: o que se descobriu e a pergunta que fica. |

O perfil traz `diario`: `vestigios` já examinados, `palavras` (`palavra`, `palpite`, `onde`) e `completo`. O servidor
nunca traduz uma inscrição; guarda os palpites do personagem, e quem junta é o jogador.
Nos `eventos` de `/api/mundo`, `batida: true` marca a notícia em que o chão treme. Essa lista é a vitrine: só lugares que já se visitam, com nome de gente, e no máximo uma notícia da simulação por minuto (o que um jogador fez sai na hora). `tremores` é quantas Batidas vieram de lugares que ainda não se visitam, desde que o servidor ligou: quando cresce, o chão treme sem notícia nenhuma. `/api/eventos` continua cru, com tudo.

### As partes que se aceitam

`passo` e `total` contam dentro da parte: tutorial, `ferreiro` (Ória) e `volta` (Mestra). Entre elas, `jornada` traz `oferta {parte, quem, titulo, texto, aceitar, recusar, recusou}` e `quieta`, verdadeiro se a pessoa já recusou: a tela não mostra o painel, e a oferta fica com `quem` (`oria` ou `mestra`). `recusou` é o que se ouve de quem levou um não.
`POST /api/jornada/oferta {token, parte, aceitar}` responde, e devolve `{aceita, parte}`; 409 se ninguém está oferecendo aquilo agora. Fora do tutorial, `POST /api/jornada` com `seguir: false` devolve a oferta sem perder o que se fez, e com `true` a aceita.

## Obras e a lâmina na mão
Implementação: `cardinal/obras.py`. Cada obra traz `autor`, `nascenca` (um número que nunca muda), `nome`, `raridade`,
`encanto` (o núcleo que recebeu), `complemento` (o id do que está preso nela, ou nulo), `vividos` e `palavras`. O metal, a nota e a raridade mudam o golpe
(`armas[].ganho`, em %, já com o desgaste, `armas[].fio`, o multiplicador, e `armas[].dano`, o de um ataque comum; 0 se não vale para a pessoa). O resto é aparência.
`armas[].conta` diz de onde vem esse dano, em parcelas `{de, quanto}` que somam `armas[].dano`: a primeira é a da arma que todos recebem, e as outras, o que o metal, a mão e a raridade
somam e o desgaste tira (parcela zero não vem; lista vazia se a arma não vale para a pessoa). No `inventario`, `apagado` marca o núcleo que só serviria se fosse mais raro, e `valor` 0, o que a Guilda não compra. `arma_comum {nome, vista, dano}`, no perfil, é a que se usa sem nenhuma forjada na mão.

| rota | corpo | resposta |
|---|---|---|
| `POST /api/arma/empunhar` | `{token, obra}` (0 = guardar) | o perfil. Só armas inteiras e não entregues, e só a do caminho da pessoa (`armas[].arma`: `espada`, `cajado`, `arco` ou `sino`): com outra o servidor recusa com o motivo, e `armas[].porque_nao` vem preenchido (vazio para quem empunha), com `ganho` 0 e `na_mao` falso. |
| `POST /api/arma/engastar` | `{token, obra, material, raridade}` | o perfil. Gasta o item da mochila; o núcleo anterior se perde. |
| `POST /api/arma/complemento` | `{token, obra, material}` (`material` vazio = tirar) | o perfil. Prende na arma um item da mochila que só serve para isso (hoje `couro_da_loba`); o que já estava preso volta para a mochila. `armas[].complemento` e `complemento_faz` são os textos. Arma com complemento é recusada na venda, no leilão, na encomenda e na corrente da Pedreira. |
| `POST /api/arma/consertar` | `{token, obra}` | o perfil e `texto`. Custa `armas[].conserto` moedas e devolve o fio até `volta_ate`. |

O perfil traz `armas` (as que dá para empunhar, com `vista`, `na_mao`, `em_serie` (peça de lote: vai à Guilda, não ao leilão), `minha` (feita por você) e `com_historia` (núcleo ou palavras); as que vieram da história trazem também `icone`, `unica` e `historia`), `empunhada` e, em cada item da mochila, `engasta`, `prende` (serve de complemento) `valor` (o que a Guilda paga) e `serve` (para que ofício serve; vazio se para nenhum).
O evento `bolsa_cheia {texto, trocou?}` avisa que a bolsa encheu. Com `trocou`, diz algo que a pessoa precisa ouvir sempre: o que saiu da bolsa, ou que ela está quase cheia.
O retrato só traz as criaturas a até 130 m e as pessoas a até 170 m (o grupo, sempre): quem não vem na lista saiu de vista, e o cliente o tira da cena.
`POST /api/observatorio {token, aceita, teste?}`: a pessoa aceita, ou deixa de aceitar, entrar nas contagens sem nome (`cardinal/observatorio.py`). O perfil traz `observa`. Companheiro de teste manda `teste: true`, e fica separado de gente.
`caravana` no retrato (nulo se ela está a mais de 170 m): `pos`, `rumo`, `estado` (`parada`, `andando`, `atacada`), `carga` de 0 a 1, `destino`, `junto`, `parte_em` e `andou` (1 = já fez a parte que dá direito ao pagamento). O evento `caravana` traz `momento` (`parte`, `conversa`, `ataque`, `salva`, `perdeu`, `chegou`, `pagamento`) e `texto`.
Fornalhas: `regras.fornalhas` traz `{id, nome, pos, acesa}` e só as do ladrilho em que a pessoa entrou (hoje o vale; a lista é por ladrilho desde A3.1, e a viagem rápida não cruza ladrilho). Ao cruzar a borda, a lista do ladrilho novo vem no evento `ladrilho`. `POST /api/fornalha/acender {token, zona_viva}` vale a até 4,2 m de uma e devolve `nova`, `texto` e a lista refeita. `POST /api/fornalha/viajar {token, zona_viva, para}` leva de uma acesa a outra; o retrato seguinte vem com `salto` novo. Recusa quem está lutando.
Veios de ferro: `regras.veios` traz, do ladrilho da pessoa, `{id, nome, pos, nivel}`, com `nivel` em `seco`, `quase seco`, `pela metade` ou `cheio`: o número nunca sai. `POST /api/veio/extrair {token, zona_viva}` vale a até 4,2 m de um e a uma mão só (3 s entre golpes). Devolve `pedacos` (`{material, raridade}`, de 1 a 2), `nivel`, `texto`, `veios` refeitos e o perfil. Recusa veio seco (o ferro volta com os dias do mundo), mochila cheia, quem está caído e quem bate cedo demais.
Informante: `regras.informante` diz onde ela fica. `POST /api/informante {token, zona_viva, acao, sobre?}`, com `acao` em `ouvir`, `comprar` e `contar`, devolve `nome`, `fala`, `dito` (a resposta de agora), `hoje` (textos de graça), `vende` (`{id, nome, certeza, preco}`, `certeza` em `boato` ou `certo`), `conte` (`{id, nome, paga, novidade}`) e `moedas`. No mapa, o que ela contou entra em `lugares` com os ícones `mp_certo` e `mp_boato`.
Casebre: `regras.soleira` diz onde fica. `POST /api/casebre {token, zona_viva, acao, material?, raridade?, quantos?}`, com `acao` em `ver`, `comprar`, `guardar` e `tirar`, vale a até 4,2 m dela e devolve `minha`, `texto`, `preco`, `manutencao`, `atrasada`, `bau`, `cabe` e `jogador` (o perfil). Eventos: `casa` (a manutenção atrasou), `bolsa_cheia` e `desgaste` (a queda gastou a lâmina da mão), todos com `texto`.
O perfil traz `cabe_na_bolsa`, `casa` e, em cada arma, `durabilidade` de 0 a 1, `estado`, `como_esta`, `conserto` (0 = não precisa) e `volta_ate`.
`/api/mapa` desenha o ladrilho em que a pessoa está (o vale, se não está em campo; A3.3): 128 por 128 células de 8 m, no `canto` e `lado` que a resposta traz. A resposta diz também `ladrilho` `[ti, tj]` (contado a partir da origem, com sinal), a `zona` e o `nome` do lugar; `fartura` e `lugares` são os dele. A informante só conta do vale. O cliente não pede ladrilho: o servidor sabe onde a pessoa está. O mapa de cada pessoa se guarda como `a2:ti,tj=hex;...`, um item por ladrilho em que ela já viu algo (no pior caso uns 4 KB por ladrilho). Os formatos `a1:` e o da grade só do vale são convertidos na leitura para o ladrilho de origem.
`jogador.postura` e `outros[].postura` trazem o caminho da pessoa (`aprendiz`, `guerreiro`, `ferreiro`, `guardiao`); é só aparência, para o jogo escolher a guarda.
No retrato da zona, `jogador.arma` e `outros[].arma` são a **vista**: `receita|material|nota|raridade|nascença|encanto|PALAVRAS`, e `|complemento` no fim só quando há algo preso nela,
de onde todo cliente tira a mesma aparência (`Lamina.cpp`). Vazia = a arma comum do caminho; cajado, arco e sino forjados também vêm vazios aqui, porque o cliente os desenha pelo caminho.
O evento `lamina` (`nome`, `palavra`, `texto`) avisa que uma palavra apareceu. `/api/forja/concluir` devolve `obra`, `nome` e
`de_empunhar`. A Guilda nunca leva a lâmina da mão, a que tem núcleo ou a que ganhou palavra.

## Persistência
`cardinal/persistencia.py`, SQLite. Personagens em JSON a cada 5 s (só o que mudou); o mundo a cada minuto e ao fechar,
num formato próprio que sobrevive às mudanças do código (`cardinal/foto.py`). Mundo de teste em `dados/cardinal.db`;
mundo oficial (`--oficial`) em `dados/veldrava.db`, que nunca é simulado de novo. Detalhes na decisão 3 de
[ARQUITETURA](ARQUITETURA.md). `POST /api/perfil {token}` (o pedido que a própria tela faz, e só ele) devolve também `chegou`: o texto do que a caixa do leilão e das encomendas trouxe enquanto você estava fora ("2 peças e 340 moedas esperavam por você."), uma vez só. Com uma chave de sessão anterior carrega o personagem do banco;
`401 jogador desconhecido` quer dizer que a chave não existe (o cliente cria outro).

## A estrada

`POST /api/estrada {token, acao, caminho}`: `provar` (do nível 6 do Aprendiz em diante; `caminho: "aprendiz"` devolve o que foi emprestado) `escolher` (no nível 8, sem volta), `jeito` (do nível 7 do Normal em diante; `caminho` é o id do jeito, e pode ser trocado) ou `fundir` (aceita o `convite`, sem volta). Só no campo aberto e fora de luta. Responde o perfil e `texto`.
`POST /api/jogador` cria um Aprendiz. Outro `preset` só vale em mundo de teste.

O perfil traz `estrada`: `nivel`, `degrau`, `xp`, `falta`, `jeitos` (as duas escolhas, só a partir do nível 7), `jeito` (o escolhido), `maestria` e `titulo`,  `prova`, `pode_provar`, `pode_escolher`, `caminhos` (só para o Aprendiz: cada classe traz `{id, nome, dom, papel, luta, so, grupo, atencao, na_mao, alcance, arma, atributo, atributo_faz, nivel, fica, habilidades, aprende: [{nivel, id, nome, faz}]}`; `alcance` 0 é corpo a corpo, e `id` vazio em `aprende` é a escolha do nível 7) e as árvores `combate` e `oficio`, listas de `{nome, degrau, situacao, nivel, ate, traz}` com `situacao` em `feito`, `agora` ou `veu`. Quando as duas árvores se encontram, vem `convite {id, nome, chama, preco, herancas}`; depois de fundir, `hibrido` (lista igual às outras) e `herancas [{id, de, nome, texto}]`. Em personagem de antes da estrada, `pronto` é verdadeiro.
O retrato traz `estrada` `{degrau, raridade, nivel, parte, proximo, pontos}` (`raridade`: a da classe, para a cor; vazia no Aprendiz; também vem em cada nó das árvores) (`pontos`: de atributo, livres), que falta em quem já existia pronto. `proximo` é `{nivel, nome}`, o próximo prêmio da subida, ou nulo se o degrau já deu tudo; `nivel` igual ou menor que o de agora é uma escolha à espera.
Em luta de chefe (Depósito e Guardião) o retrato traz `jogador.levantadas_restam` (quantas quedas ainda dá para ser socorrido, de 2 a 0, porque cada pessoa aguenta três quedas por luta, levantada ou voltando sozinha; `null` fora de luta de chefe), `jogador.fora_da_luta` e `outros[].levantavel`; `reanimado` ganha `restam` e `derrota` ganha `sem_levantar`. O cliente deve mostrar o contador ao lado da vida e, ao caído sem volta, "Não dá mais para levantar você nesta luta" (A1.6a: o cliente mostra o contador sob a vida, "Fora da luta até ela acabar" e a mensagem do caído, e não oferece levantar quem tem `levantavel` falso).
Eventos só para a pessoa: `estrada {titulo, texto, aprendeu, barra, pontos}`, em que `barra` substitui a atual e `pontos` é `{ganhou, livres}` (ao escolher a classe, também `tinha` e `principal`, o nome do atributo; falta ou vem nulo se não houve ponto), e `segurou {criatura, valor, golpe}`, o que a Guarda ou a Couraça tirou de um golpe.

## Os atributos

`POST /api/atributos {token, acao, pontos}`: `por` (`pontos` é `{forca: 3, vitalidade: 2}`, só os que entram agora), `sugerido` (o servidor divide os livres) ou `refazer` (todos voltam, por `refazer` moedas; só junto da Mestra). Responde o perfil e `texto`. Recusa com 409 em luta (mesmo que o bicho esteja atacando outra pessoa) ou caído. A vida e as recargas mudam na hora: a zona manda à pessoa o evento `atributos {barra}`, em que `barra` substitui a atual.

O perfil traz `atributos`: `{tem, livres, principal, lista, sugerido, jeitos, por_nivel, proximo, refazer, arma, efeitos}`. `proximo` é quantos pontos o próximo nível traz, zero no topo. Com `tem` falso (personagem que nasceu pronto), o resto pode faltar. `lista` é `[{id, nome, valor, principal, faz}]`, e `sugerido` é `{id: pontos}` com todos os livres, no jeito Resistente. `jeitos` é `[{id, nome, ganha, perde, pontos, seu, onde}]`, os que valem para a classe: `pontos` divide os livres, e `seu` marca o mais parecido com o que a pessoa já fez.
`efeitos` é `[{nome, de, postos, cheio, por, como, depois, ate, zero}]`, para a tela mostrar o valor antes de confirmar. Com n = `postos` mais os que a pessoa está pondo em `de`: `cresce` vale `cheio * (1 + por * n)`, até `ate` se ele for maior que zero; `volta` vale `cheio / (1 + por * n)`; `cedo` vale `cheio - cheio / (1 + por * n)`. `depois` é o que se escreve em seguida ao número, e `zero` é o texto inteiro quando `cedo` ainda dá menos de 0,05.

`POST /api/guilda` traz `refazer`: o preço de ter os pontos de volta, ou zero se nenhum foi posto; e `risca {ha, marca, falta}`: há o que falar do Risca-Chão, a pessoa tem a marca, e o que falta para o unguento.
`jogador.hp_max` e a fração de vida em `outros` já contam a Vitalidade: nenhum cliente deve supor 100.
