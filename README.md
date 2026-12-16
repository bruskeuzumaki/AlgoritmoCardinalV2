# Algoritmo Cardinal

Um mundo de RPG que continua acontecendo quando ninguém está olhando, e o jogo que se joga dentro dele.

O **Cardinal** é o núcleo em Python que simula esse mundo: a economia da vila, as facções, as criaturas, as classes, os rumores. Ele percebe o que funciona e o que não funciona e **sugere** mudanças; quem aprova é sempre uma pessoa. **Veldrava** é o mundo que roda sobre ele, visto em terceira pessoa no Unreal Engine.

O objetivo de longo prazo é um VRMMORPG de imersão total. O que existe hoje é um protótipo jogável, com uma zona, uma vila e um servidor local.

## Veldrava

As pessoas de Veldrava moram perto de uma coisa enorme e aprenderam a não falar dela. Há uma torre antiga, ruínas que ninguém sabe quem ergueu e palavras gravadas em pedra que já não se usam. De vez em quando o chão treme, e os mais velhos mudam de assunto.

O jogo não explica. Ele deixa coisas para examinar, e quem junta as pontas é o jogador.

## O que já dá para fazer

- **Lutar no Campo Aberto**, uma zona viva e compartilhada: lobos, javalis e coelhos vagam, perseguem, desistem e voltam. Há golpe comum, habilidades e golpes pesados que se interrompem.
- **Jogar em grupo:** convidar quem está por perto, ver a vida dos aliados e levantar quem caiu.
- **Trabalhar para a Guilda:** contratos de caça, encomendas, venda do saque. Os pedidos nascem das necessidades reais da vila, e deixá-los de lado muda o mundo.
- **Forjar com as próprias mãos:** esquentar, soprar o fole, martelar, temperar, revenir e lixar. A nota vem da técnica, não de um menu.
- **Ter uma lâmina só sua:** o que você forja aparece na sua mão. Metal, capricho, raridade e o que vocês viveram mudam a forma, o brilho e as inscrições.
- **Descer ao Depósito do Rei Golem:** a primeira masmorra, sozinho ou em grupo, com portas que pedem atenção e um capataz de pedra que nunca recebeu a ordem de parar.
- **Decidir o que fazer com a espada:** guardá-la, poupar quem já foge, dar a palavra a alguém. Há quem repare.
- **Investigar:** vestígios espalhados, uma língua esquecida e um diário que guarda os seus palpites.
- **Jogar do seu jeito:** volume, câmera, tamanho da interface, tremor e dicas que somem quando já não servem.

## Começar

Você precisa do **Python 3.10 ou mais novo** (o servidor não instala mais nada) e, para jogar, do **Unreal Engine 5.9** com o Visual Studio. O guia completo está em [cliente-unreal](cliente-unreal/README.md).

```bash
py servidor.py                      # liga o mundo (no Linux e no Mac: python3)
```

Depois, com o Unreal fechado, dê dois cliques em `cliente-unreal/atualizar.bat`: ele compila e abre o projeto. Aperte **Play**.

Esse é o mundo de teste, em que o tempo corre depressa. O mundo definitivo se liga com `py servidor.py --oficial`: ele guarda a história para sempre e nunca é simulado de novo.

Para ter companhia, rode `py companheiro.py --quantos 2` em outro terminal: dois aventureiros entram no campo. Convide-os com **G** e eles seguem você.

## Como as partes conversam

```
   cliente-unreal  ── intenções: andei até aqui, usei isto, bati assim ──▶   servidor.py
   (desenha e toca)                                                         cardinal/  (decide tudo)
                   ◀── retrato: quem está onde, vida, cor do metal ────        │
                                                                               ▼
                                                                     dados/cardinal.db  (personagens e mundo)
```

O cliente nunca manda dano, nota ou recompensa. Manda o que a mão fez, e o servidor refaz a conta. É isso que permite trocar o cliente (navegador, Unity, Unreal e um dia VR) sem mexer no mundo.

## O que tem em cada pasta

| Pasta | O que é | Situação |
|---|---|---|
| [`cardinal/`](cardinal) | o núcleo: regras, simulação, zona viva, forja, textos do mundo | em uso |
| `servidor.py` | liga o mundo na porta 8765 | em uso |
| [`cliente-unreal/`](cliente-unreal/README.md) | **o jogo** | em uso |
| `companheiro.py` | jogadores de teste, para ver o multijogador sozinho | em uso |
| [`testes/`](testes) | testes automáticos do núcleo e do servidor | em uso |
| [`demos/`](demos) | um script por sistema, para ver cada regra funcionando no terminal | apoio |
| [`estudos/`](estudos) | simulações longas, para calibrar a economia e a progressão | apoio |
| [`docs/`](docs) | os documentos abaixo | em uso |
| [`cliente-unity/`](cliente-unity/README.md) | o cliente anterior; é nele que ficam os modelos do cavaleiro e do lobo | parado, não apague |
| `cliente/` | o protótipo de navegador, onde nasceram os gestos, a voz e a forja | parado |
| [`teste-unreal/`](teste-unreal/README.md) | a cena que decidiu a mudança para o Unreal | registro |

## Documentos

- [Núcleo](docs/NUCLEO.md): cada regra do mundo, o motivo dela e os limites conhecidos.
- [Protocolo](docs/PROTOCOLO.md): as rotas do servidor e o que cada cliente manda e recebe.
- [Arquitetura](docs/ARQUITETURA.md): o que o Python aguenta, medido, e as decisões para o futuro.
- [Módulos](docs/modulos/README.md): as fronteiras do jogo e as regras de cada parte.
- [Simulações](docs/SIMULACAO.md): os números de anos de mundo simulado.

Atenção: **Núcleo** conta segredos do jogo, como as regras das classes ocultas. Quem quer só jogar deve parar por aqui.

## Princípios do projeto

1. **O Cardinal sugere, uma pessoa aprova.** Há uma Constituição que nem ele nem os jogadores mudam.
2. **Estatísticas são privadas.** Só aparecem para os outros se o jogador quiser.
3. **Não existe beco sem saída.** Toda falha muda o mundo, e sempre sobra um caminho.
4. **Raça não dá poder.** Muda as conversas e as portas que se abrem, nunca os números.
5. **O mundo não entrega o mistério.** Ele dá pistas e confia em quem joga.

## Testes

```bash
python3 -m unittest discover -s testes -t .
```

São mais de 700 e levam de 2 a 3 minutos. Eles cobrem o núcleo e o servidor. O cliente do Unreal é conferido jogando.

## O que vem depois

1. Um informante na vila e o Guardião do primeiro Andar, que só se vence uma vez. Serão sete Andares, descendo.
2. Personagens e construções de proporção real, no lugar dos bonecos de hoje.
3. Novas raças, com a língua comum entre elas.
4. Mais zonas e, quando o resto estiver firme, o VR.

## Créditos

O cavaleiro e as suas animações são da [KayKit](https://kaylousberg.itch.io), de Kay Lousberg, e o lobo é da [Quaternius](https://quaternius.com), ambos com licença CC0. Esses arquivos não vêm no repositório: num computador novo, baixe os pacotes e ponha em `cliente-unity/Assets/Artes` (a lista está no [guia do Unity](cliente-unity/README.md)). O resto do cenário, os ícones e os sons são gerados por código deste repositório, em `cliente-unreal/Fonte`.
