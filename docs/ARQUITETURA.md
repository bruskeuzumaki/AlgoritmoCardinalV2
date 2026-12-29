# Arquitetura: o que vale hoje e o que decidir agora

Medições de 16/12/2026. **Alvo definido pelo autor: um MMO de grande volume.** As decisões marcadas como **proposta** esperam o sim dele.

## O Python aguenta?

**Para visual, a pergunta não se aplica.** Personagem melhor, cenário mais rico, luz, animação e efeitos são trabalho do Unreal e da placa de vídeo. O servidor nem sabe que aparência o lobo tem: manda posição, vida e estado. O visual pode crescer muito sem tocar no Python.

**Para regras e simulação, sobra folga.** Um dia inteiro do mundo leva cerca de 22 ms, e acontece a cada 8 s.

**O teto existe e está na quantidade de gente lutando no mesmo lugar ao mesmo tempo.** Cada cliente pergunta 10 vezes por segundo.

| Na mesma zona | Servidor completo, por rede local |
|---|---|
| 10 jogadores | 8% de um núcleo, resposta típica em 2 ms |
| 20 jogadores | 15% |
| 40 jogadores (o limite atual) | 33%, 99% das respostas em até 22 ms |

| Só a conta da zona, sem rede | Uso de um núcleo | Dados por jogador |
|---|---|---|
| 40 jogadores, 60 criaturas | 9% | 159 KB/s |
| 100 jogadores, 60 criaturas | 34% | 239 KB/s |
| 200 jogadores, 100 criaturas | 123%: não cabe | 372 KB/s |

Medido numa máquina modesta de dois núcleos, com jogadores que só andam; em luta custa mais. Leitura prática: **até 40 por zona, tranquilo; perto de 100, o limite; centenas no mesmo campo, só com outra peça no lugar da zona.** Quem cresce mais depressa é o texto que se manda a cada um, então a primeira melhoria é mandar menos, não trocar de linguagem.

## A ideia que protege o futuro

O jogo tem três partes que envelhecem em ritmos diferentes:

1. **O mundo** (economia, Cardinal, classes, história, forja): pensa devagar e muda muito. Python é a melhor escolha e deve continuar.
2. **A zona** (posições, golpes, criaturas em tempo real): pensa depressa. É a única que pode precisar de outra linguagem um dia.
3. **O cliente** (Unreal): só mostra. Já foi trocado duas vezes sem mexer nas regras.

Enquanto a zona falar com o mundo só por mensagens simples, trocar a zona é um trabalho de semanas, e não recomeçar.

## Como se chega a milhares

Nenhum MMO põe todos num programa só. O mundo é um; os lugares são muitos:

```
 jogadores ──▶ entrada (login, fila) ──▶ zona A, cópia 1   ┐
                                        zona A, cópia 2   ├──▶  o MUNDO (um só): economia, história, Cardinal
                                        zona B            ┘            │
                                                                       ▼
                                                              banco oficial e livro
```

- **Cada zona é um programa separado**, e pode rodar em outra máquina. Mais gente pede mais zonas, não uma zona maior.
- **Zona cheia ganha uma cópia.** Grupo e amigos caem sempre na mesma.
- **O mundo continua único.** O que se faz numa cópia vale para todos.
- Conta de guardanapo: 5.000 pessoas conectadas, com 80 por zona, são cerca de 63 programas de zona. Uma zona em linguagem mais rápida reduz esse número e permite multidões maiores no mesmo lugar.

O que isso exige do código de hoje é só uma coisa: **a zona não pode mexer no mundo diretamente.** O resto se constrói quando houver gente.

## Decisões

### 1. Servidor decide, cliente mostra — **vale**
É o que permitiu ir do navegador ao Unity e ao Unreal.

### 2. Python no mundo para sempre; a zona será reescrita antes da abertura ao público — **decidida pelo alvo do autor**
Com o alvo de MMO, trocar a linguagem da zona deixa de ser "se" e passa a ser "quando". O momento certo é depois que o combate estiver gostoso e parar de mudar toda semana, e antes do primeiro teste aberto. Até lá, Python deixa mudar regra em minutos. Escolha entre Go, Rust e C++ nesse dia, com o protótipo na mão. O servidor dedicado do próprio Unreal fica como alternativa só se for preciso simular colisão 3D detalhada no servidor, porque prenderia as regras ao motor.

### 3. O mundo oficial nunca perde a história — **decidida e feita em 16/12/2026**
Há dois tipos de banco:

| | De teste (`py servidor.py`) | Oficial (`py servidor.py --oficial`) |
|---|---|---|
| Arquivo | `dados/cardinal.db` | `dados/veldrava.db` |
| Um dia do mundo | 8 segundos | 1 hora |
| O código mudou | o mundo continua | o mundo continua |
| O mundo não abre | é guardado e simulado de novo | o servidor não sobe e nada é tocado |

- O mundo é salvo num formato próprio (`cardinal/foto.py`). Campo novo recebe um valor padrão; mudança grande pede uma conversão. As regras vêm sempre do código de hoje; a foto guarda o que aconteceu.
- `testes/fotos/` guarda mundos de versões antigas, e o teste exige que todos continuem abrindo. É isso que impede uma atualização de quebrar o mundo oficial sem ninguém notar.
- Antes de cada atualização e a cada 6 horas fica uma cópia (`--copias`, `--restaurar N`).
- O **arquivo** guarda, no mesmo banco, o histórico da simulação que já não muda (expedições, peças forjadas, crônica, série, telemetria, pedidos encerrados, necessidades atendidas e ofertas fechadas), para a foto não crescer com a idade do mundo. Só se acrescenta. **Aprovado pelo autor em 27/12/2026**; regras em [plataforma](modulos/plataforma.md), regra 15.
- O **livro** guarda todo acontecimento público, para sempre. Restaurar uma cópia não apaga o que foi escrito.

Falta: cópia fora da máquina, antes de haver jogadores de verdade, e tirar da foto o pouco que ainda cresce com os dias (lista em [plataforma](modulos/plataforma.md)).

### 4. Separar a zona do mundo em dois programas — **proposta, logo depois da primeira versão**
Hoje uma trava só guarda tudo: enquanto o dia do mundo passa (22 ms, já vimos 73), todos esperam. Com processos separados, cada zona usa o seu núcleo e uma queda não derruba o resto.

### 5. Conteúdo fora do código — **autorizada pelo autor em 17/12/2026, em andamento**
Criaturas, receitas, habilidades, vestígios e falas passam a arquivos de dados conferidos por teste. Dá para criar conteúdo sem programar, e o Cardinal pode propor mudanças neles. O motivo maior: **o Cardinal será o núcleo de outros jogos e aplicações**, e por isso não pode conhecer Veldrava por dentro.

- Cada mundo é uma pasta em `mundos/`, lida por `cardinal/acervo.py`; `CARDINAL_MUNDO` escolhe qual.
- **Já saíram do código:** criaturas e materiais, contratos, chamados, habilidades e caminhos jogáveis. O desenho do primeiro Andar (estradas, rio, fornalhas, veios, regiões e lugares) saiu em 21/12/2026 (A2.1), para `mundos/veldrava/andar1/`; o autor aprovou esta decisão para o mapa na mesma data.
- **Faltam, nesta ordem:** receitas, vestígios, falas, e por fim a parte dos lugares que vive na cena do Unreal (as posições do Andar já estão em dados).

### 6. Conexão permanente e só o que mudou — **proposta, antes de jogar pela internet**
Trocar as 10 perguntas por segundo por uma conexão aberta (WebSocket), mandando só as diferenças e só quem está perto. No mesmo passo: conexão cifrada e conta com login, porque hoje a chave do personagem viaja aberta. Até lá, jogar só na própria máquina ou em rede de confiança. É aqui que entra a primeira biblioteca externa, e o banco passa de SQLite a PostgreSQL se houver mais de um processo gravando.

### 7. Interface em UMG — **proposta, antes de novos painéis grandes**
A tela de hoje é desenhada linha a linha. Foi rápido para começar, mas não funciona dentro de um capacete de VR e dá trabalho para ajustar. O UMG é o sistema de interface do Unreal, editável com o mouse e capaz de existir no mundo. Migrar painel por painel, começando pelos novos.

### 8. Cada jogador diferente dos outros — **direção decidida pelo autor em 16/12/2026**
O principal atrativo é a pessoa olhar o próprio personagem e ver que ninguém tem um igual: peças com desenho próprio, armas que brilham, raridade que se enxerga e equipamento diferente por classe.

**Como se faz sem refazer tudo a cada peça: um esqueleto humano compartilhado.** O esqueleto é a estrutura invisível de ossos. Se todos os personagens usam o mesmo, qualquer armadura serve em qualquer corpo e toda animação serve a todos. A diferença vem do que se veste, não dos ossos. Um esqueleto por personagem obrigaria a refazer cada armadura e cada animação para cada um. Raça de proporção muito diferente ganha o seu próprio.

- **Encaixes:** cabeça, rosto, cabelo, peito, ombros, mãos, pernas, pés, capa, arma, segunda mão.
- **O servidor guarda o que a peça é, não como ela se parece:** receita, material, raridade, qualidade, quem fez, o que ela viveu e um número de nascença. O cliente transforma isso em aparência, sempre a mesma para todos que olham.
- **A aparência se monta em camadas:** forma (receita e classe), metal e cor (material), acabamento (qualidade da forja), marcas únicas (número de nascença) e brilho (raridade e encantamento).
- **O brilho quer dizer alguma coisa.** Peça comum não brilha. Se tudo brilha, nada é raro.
- **Nada se compra pronto com poder.** Aparência mostra história; não dá atributo.
- Cada peça entra com versões mais simples para longe. Cem pessoas com onze peças diferentes na tela são o pior caso, e é ele que se mede.

### 9. Mundo grande em pedaços — **proposta, antes da segunda zona**
O mapa atual tem 160 m e carrega inteiro. Usar o World Partition do Unreal, que carrega só o que está perto, e manter o mapa de chão do servidor gerado da mesma cena. Para masmorras com andares, esse mapa ganha altura.

### 10. Arquivos pesados fora do histórico — **proposta, antes do primeiro pacote grande de arte**
Modelos e texturas não ficam bem no Git comum. Opções: Git LFS no GitHub, que tem cota gratuita e cobra acima dela, ou uma pasta em nuvem com a lista no repositório. Nada pago sem o sim do autor.

### 11. O mundo em sete Andares, descendo — **decidido pelo autor em 16/12/2026**
Cada Andar é uma região aberta, feita de zonas separadas (o desenho da decisão 4). O Guardião de cada um cai uma única vez e abre a descida para todos; isso fica no livro do mundo oficial. Os seres únicos atravessam os Andares e nunca são o Guardião.

### 12. Visual realista, em proporção real — **direção do autor em 16/12/2026; o momento está em aberto**
Sair do boneco de cabeça grande para pessoas de proporção humana, com casas, portas e móveis na mesma medida.

- **O que já ajuda:** o servidor mede tudo em metros, e o personagem já ocupa 1,90 m. Muda o que se vê, não as regras.
- **O que precisa mudar junto:** corpo, animações, criaturas, construções e interface. Meio realista e meio boneco fica pior do que qualquer um dos dois.
- **Proposta:** adotar o esqueleto humano do Unreal como o esqueleto único da decisão 8. Assim servem as animações e os corpos feitos para ele, inclusive os MetaHumans, que vêm na licença do motor.
- **A medir antes de escolher:** quantos corpos assim cabem na tela. Um MetaHuman completo pode ser pesado demais para cem pessoas juntas.
- **Quando:** antes de construir o segundo Andar. Cada modelo novo no estilo de hoje é trabalho a refazer.
- O Cavaleiro da Dívida já foi modelado com proporção real, como primeira amostra.
- **Piloto (16/12/2026):** o corpo é o manequim que vem com o Unreal 5.9, no esqueleto que ficará como o único. A armadura são onze peças rígidas, cada uma presa a um osso e medida pelas juntas, então serve em qualquer pessoa desse esqueleto: é o começo dos encaixes da decisão 8. **Aprovado pelo autor em 16/12**, com 117 quadros por segundo e 9 pessoas na cena. Os golpes de espada são nossos, calculados por cima do clipe (`BonecoAnim`): as pernas continuam correndo enquanto o braço golpeia. Bichos e cenário ficam como estão até haver modelos dedicados.
- **Arquivos da Epic não entram no repositório.** Cada máquina copia do próprio Unreal.

## Ordem sugerida

1. Terminar a primeira versão: grupos, a primeira masmorra e o Cavaleiro da Dívida.
2. Separação em módulos, com a decisão 5 (conteúdo fora do código) e a 4 (zona separada do mundo).
3. Aparência única (decisão 8), começando pela arma que o jogador forja, com as decisões 7, 9 e 10.
4. Decisão 6 (conexão permanente, login e cifra), para convidar gente de fora.
5. Zona em linguagem rápida e cópias de zona, antes do teste aberto.

## O que não fazer agora

Reescrever a zona, montar vários servidores ou contratar hospedagem. São passos para quando houver gente: custam tempo e, no caso da hospedagem, dinheiro todo mês. O que garante a escala agora é manter as fronteiras limpas.
