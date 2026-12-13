# Cliente Unity do Algoritmo Cardinal (modo clássico, estilo MMO)

Primeira fatia do cliente 3D: Campo Aberto em formas simples, câmera em terceira pessoa, WASD, alvo selecionado
(Tab ou clique), barra de habilidades (1 a 0), ataque automático, retratos, barra de conjuração, registro de
combate e números flutuantes. Fala com o mesmo servidor do protótipo web (`servidor.py`): o servidor decide
tudo; o Unity só manda a posição e as habilidades e desenha o retrato que volta.

Versão: **Unity 6.7 LTS** com o modelo **Universal 3D** (URP).

## Montar o projeto (uma vez)

O repositório guarda só os scripts (`Assets/Cardinal`). As pastas de configuração vêm de um projeto novo do
Unity Hub, para não depender de versões de pacote escritas à mão.

1. Instale o **Unity Hub** e, nele, o **Unity 6.7 LTS**.
2. No Hub: **New project** › modelo **Universal 3D** › nome `base-cardinal` (em qualquer pasta) › **Create project**.
   Quando abrir, feche o Unity.
3. Copie as pastas `Assets`, `Packages` e `ProjectSettings` de `base-cardinal` para dentro desta pasta
   (`AlgoritmoCardinalV2/cliente-unity`). Se o Windows perguntar, junte as pastas: `Assets/Cardinal` precisa ficar.
4. No Hub: **Add** › **Add project from disk** › escolha `AlgoritmoCardinalV2/cliente-unity` e abra.

## Jogar

1. Na pasta do repositório, suba o servidor: `py servidor.py` (ou `python servidor.py`).
2. No Unity, menu **Cardinal › Montar cena de teste**. A cena é criada e salva em `Assets/Cardinal/Cenas/CampoAberto.unity`.
3. **Play**.

| Ação | Tecla |
|---|---|
| Andar | W A S D (relativo à câmera) |
| Girar a câmera | segurar o botão direito do mouse |
| Aproximar / afastar | rolar o mouse |
| Selecionar o alvo | Tab ou clique no monstro (Esc tira) |
| Habilidades | 1 a 0 (a barra mostra as do personagem) |
| Nova luta | Enter, depois do resultado |
| Menu vivo (estilo SAO): personagem, mochila, obras | M |

O personagem padrão é o **guerreiro** (Investida, Golpe Firme, Lâmina Ressoante). Para testar outro, selecione o
objeto **Cardinal** na cena e troque `Preset` em **Luta Classica** (`aprendiz`, `guerreiro`, `ferreiro`, `guardiao`).

Dicas de luta: comece com **Investida** de longe (8 a 25 m); ela leva você ao alvo e o atordoa. Habilidades com
conjuração são interrompidas se você andar. O ataque automático acontece sozinho quando o alvo está ao alcance.

## O que o HUD mostra

Retratos do jogador e do alvo, barra de conjuração, barra de ações com recarga, minimapa (você no centro, o
monstro em vermelho; fora do alcance ele fica na borda, apontando a direção), nome da zona, dia do mundo e selos
de maré, estouro e chefe mutante, o quadro da **Guilda de Aventureiros** (pedidos abertos de verdade, do mundo
simulado) e o registro, que mistura o combate com as notícias do mundo (rumores, marés, estouros). A tecla **M**
abre o menu vivo, translúcido, com classe, poder, vitórias, mochila e obras da forja: estatísticas privadas.

## Trocar as formas por arte de verdade

Pacotes estilizados de licença livre (CC0: uso livre, inclusive comercial, sem crédito obrigatório):

| Para | Pacote |
|---|---|
| Personagem | **KayKit – Character Pack: Adventurers** (itch.io, "pague quanto quiser", pode ser 0): FBX com esqueleto e animações |
| Árvores | **KayKit – Forest Nature Pack** (itch.io) |
| Casa | um prédio de **KayKit – Medieval Hexagon** ou **Medieval Builder Pack** (itch.io) |
| Lobo, javali, coelho | **Quaternius – Animated Animals** (OpenGameArt ou quaternius.com) |

1. Baixe e descompacte. Arraste as pastas com os `.fbx` para `Assets/Arte/` no Unity.
2. Menu **Cardinal › Criar ficha de arte**. Ela abre selecionada (`Assets/Cardinal/VisualDoMundo.asset`).
3. Arraste os modelos para os campos: **Jogador**, **Monstros** (já vêm as linhas `coelho_chifrudo`,
   `lobo_cinzento` e `javali_de_ferro`), **Arvores** (quantas quiser) e **Casa**. Campo vazio = forma simples.
4. Se as animações estiverem num pacote separado (ex.: KayKit Character Animations), ponha a pasta delas em
   **Pasta De Animacoes** (ex.: `Assets/Arte/KayKit Animations`).
5. **Cardinal › Montar cena de teste** de novo. O menu ajusta o tamanho de cada modelo, apoia no chão e cria um
   controlador de animação com os clipes que achar (parado, correndo, atacando). Se não achar clipes, o Console avisa.

A troca de arte nunca mexe na regra: o servidor continua decidindo tudo.

## Se algo não funcionar

- **"Insecure connection not allowed"**: o menu de montar a cena libera HTTP local. Se ainda aparecer:
  Project Settings › Player › Other Settings › **Allow downloads over HTTP** › Always allowed.
- **"Sem servidor"**: confira se `servidor.py` está rodando e se a porta é 8765 (campo `Servidor` em **Cliente Cardinal**).
- **Teclas não respondem**: Project Settings › Player › **Active Input Handling** (o cliente aceita o Input System novo e o antigo).
- **Erro de compilação**: mande o texto do Console; os scripts foram escritos sem um Unity aberto para testar.

## Próximos passos

- Ícones nas habilidades e molduras desenhadas no lugar das caixas lisas do HUD.
- Multijogador ao vivo (WebSocket) e, depois, o VR (o protocolo de gestos já existe no servidor).
