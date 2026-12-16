# Arquitetura: o que vale hoje e o que decidir agora

Medições de 16/12/2026. As decisões marcadas como **proposta** esperam o sim do autor.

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

## Decisões

### 1. Servidor decide, cliente mostra — **vale**
É o que permitiu ir do navegador ao Unity e ao Unreal.

### 2. Python no mundo, para sempre; na zona, até o limite doer — **proposta**
Trocar a linguagem da zona (Go, Rust ou C++) só quando um destes acontecer: 60 pessoas na mesma zona em uso real, resposta acima de 50 ms em 1% dos casos, ou física de VR que o servidor precise simular. O servidor dedicado do próprio Unreal é a outra opção, e só compensa se o servidor precisar de colisão 3D detalhada; ele prenderia as regras ao motor.

### 3. Salvar o mundo de um jeito que sobreviva às mudanças — **proposta, a mais urgente**
Os personagens já sobrevivem. O mundo não: a cada atualização do código ele é simulado de novo, e o que os jogadores mudaram nele se perde. Isso contradiz a ideia de um juramento quebrado mudar o mundo para sempre. Fazer: estado do mundo em formato próprio, com versão e conversão de uma para a outra, e um livro permanente dos grandes acontecimentos.

### 4. Separar a zona do mundo em dois processos — **proposta, antes da segunda zona**
Hoje uma trava só guarda tudo: enquanto o dia do mundo passa (22 ms, já vimos 73), todos esperam. Com processos separados, cada zona usa o seu núcleo e uma queda não derruba o resto.

### 5. Conteúdo fora do código — **proposta, junto com a separação em módulos**
Criaturas, receitas, habilidades, vestígios e falas passam a arquivos de dados conferidos por teste. Dá para criar conteúdo sem programar, e o Cardinal pode propor mudanças neles.

### 6. Conexão permanente e só o que mudou — **proposta, antes de jogar pela internet**
Trocar as 10 perguntas por segundo por uma conexão aberta (WebSocket), mandando só as diferenças e só quem está perto. No mesmo passo: conexão cifrada e conta com login, porque hoje a chave do personagem viaja aberta. Até lá, jogar só na própria máquina ou em rede de confiança. É aqui que entra a primeira biblioteca externa, e o banco passa de SQLite a PostgreSQL se houver mais de um processo gravando.

### 7. Interface em UMG — **proposta, antes de novos painéis grandes**
A tela de hoje é desenhada linha a linha. Foi rápido para começar, mas não funciona dentro de um capacete de VR e dá trabalho para ajustar. O UMG é o sistema de interface do Unreal, editável com o mouse e capaz de existir no mundo. Migrar painel por painel, começando pelos novos.

### 8. Personagens: um esqueleto, peças que se trocam — **proposta, antes de comprar ou gerar modelos**
É a escolha que mais custa refazer. Um esqueleto humano único para as raças de proporção parecida, com corpo, cabelo, rosto e armadura em peças. Toda animação serve a todos, e peça nova não pede animação nova. O cavaleiro atual é provisório. Cada modelo entra com versões mais simples para longe e com o mesmo estilo pintado.

### 9. Mundo grande em pedaços — **proposta, antes da segunda zona**
O mapa atual tem 160 m e carrega inteiro. Usar o World Partition do Unreal, que carrega só o que está perto, e manter o mapa de chão do servidor gerado da mesma cena. Para masmorras com andares, esse mapa ganha altura.

### 10. Arquivos pesados fora do histórico — **proposta, antes do primeiro pacote grande de arte**
Modelos e texturas não ficam bem no Git comum. Opções: Git LFS no GitHub, que tem cota gratuita e cobra acima dela, ou uma pasta em nuvem com a lista no repositório. Nada pago sem o sim do autor.

## Ordem sugerida

1. Terminar a primeira versão: grupos, a primeira masmorra e o Cavaleiro da Dívida.
2. Decisão 3 (salvar o mundo). Pode entrar já, porque toda história permanente depende dela.
3. Separação em módulos, com a decisão 5.
4. Decisões 7, 8, 9 e 10, antes da leva de arte.
5. Decisões 4 e 6, antes de convidar gente de fora.

## O que não fazer agora

Reescrever o servidor em outra linguagem, montar vários servidores ou contratar hospedagem. Custaria meses e não melhoraria nada que se vê no jogo de hoje.
