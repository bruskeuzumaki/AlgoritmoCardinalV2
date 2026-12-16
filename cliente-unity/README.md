# Cliente Unity do Algoritmo Cardinal (modo clássico, estilo MMO)

> **Parado desde 15/12/2026.** O jogo agora é o [cliente-unreal](../cliente-unreal/README.md). Esta pasta continua aqui por dois
> motivos: o Unreal importa dela o cavaleiro e o lobo (`Assets/Artes`, que só existe no seu computador), e ela serve de referência. Não a apague.

Primeira fatia do cliente 3D: o Campo Aberto como **zona viva**, com várias criaturas do território ao mesmo
tempo (vagam, avançam quando você chega perto, perseguem, desistem se você as arrasta para longe, reaparecem),
câmera em terceira pessoa, WASD, alvo selecionado (Tab ou clique), barra de habilidades (1 a 0), ataque
automático, placas de nome e vida, retratos, barra de conjuração, registro de combate e números flutuantes. Fala com o mesmo servidor do protótipo web (`servidor.py`): o servidor decide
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
| Pular | Espaço |
| Girar a câmera | segurar o botão direito do mouse |
| Aproximar / afastar | rolar o mouse |
| Selecionar o alvo | Tab (alterna entre os mais próximos, primeiro os que estão contra você) ou clique (Esc tira) |
| Habilidades | 1 a 0 (a barra mostra as do personagem) |
| Entrar de novo na zona | Enter (se a conexão cair) |
| Menu vivo (estilo SAO): personagem, mochila, obras | M |
| Falar com a Mestra da Guilda / usar a bigorna | E (perto deles, na vila) |

O personagem padrão é o **guerreiro** (Investida, Golpe Firme, Lâmina Ressoante). Para testar outro, selecione o
objeto **Cardinal** na cena e troque `Preset` em **Luta Classica** (`aprendiz`, `guerreiro`, `ferreiro`, `guardiao`).

Dicas de luta:
- **Coelhos** são pacíficos (placa clara); **lobos e javalis** avançam quando você chega perto (placa amarela, vermelha em combate).
- Comece com **Investida** de longe (8 a 25 m): leva você ao alvo e o atordoa.
- Quando o retrato do alvo mostrar **"Golpe pesado: interrompa!"**, use Investida ou Martelo de Batalha; se não der, ele bate dobrado.
- Habilidades com conjuração são interrompidas se você andar. O ataque automático começa quando você usa uma habilidade no alvo ou ele avança contra você.
- Puxar uma criatura para longe do canto dela (35 m) faz ela desistir e voltar curada.
- Se cair, renasce na entrada da vila em 5 s; fora de combate a vida volta sozinha.
- Cada abate tira um monstro do território do mundo; criaturas "errantes" (quando o mundo esvaziou o campo) não contam.

A luta isolada antiga (`LutaClassica`) continua no projeto, mas a cena agora usa a zona viva (`ZonaVivaCliente`).

## Outros jogadores

O Campo Aberto é compartilhado: quem entra no mesmo servidor aparece no seu campo, com apelido, vida, corrida, golpes
e quedas (azul; verde se for do seu grupo). O dano dos outros aparece em números pequenos e cinza; o seu continua grande.

- **Testar sozinho:** com o servidor rodando, abra outro terminal na pasta do repositório e rode
  `py companheiro.py --quantos 2`. Dois companheiros entram e caçam com você. Ctrl+C manda embora.
- **Seu apelido:** objeto **Cardinal** › **Zona Viva Cliente** › **Apelido** (3 a 16 letras ou números).
- **Outra pessoa na mesma rede:** rode `py servidor.py --host 0.0.0.0` e, no Unity da outra máquina, troque `Servidor` em
  **Cliente Cardinal** por `http://IP-DA-SUA-MÁQUINA:8765`. Só em rede de confiança: não há senha nem criptografia.

## A vila

Logo atrás de onde você começa ficam a **Mestra da Guilda** (manto dourado, ao lado do quadro) e a **bigorna**.
Chegue perto e aperte **E**.

- **Guilda:** suas moedas, os pedidos aceitos (progresso, Entregar, Abandonar), os **contratos de caça** (sempre há:
  lobos, javalis, coelhos) e os **pedidos do mundo** que dá para cumprir (caçadas no Campo Aberto e encomendas de
  equipamento). Aceitar um pedido do mundo tira ele do quadro dos outros aventureiros; entregar muda o mundo.
  **Vender saque** troca a mochila por moedas. Os botões são clicáveis.
- **Bigorna:** a bancada da forja, a mesma do navegador. Escolha a peça e o material e acenda. Mouse: segure o botão,
  levante o martelo e desça (o golpe acontece quando ele encosta). Teclado: ← → escolhem o ponto, segure Espaço e
  solte. F fogo, 1 2 3 fole, Z X C banho, N normalizar, R (segure) revenir, lixar com passadas do mouse ou ← →
  alternados, Enter termina, Esc sai. A obra serve para as encomendas da Guilda.

## Acabamento (gerado por código)

Sem arquivos de arte: ícones das habilidades, molduras arredondadas e sons são desenhados e sintetizados pelo
próprio cliente (`Visual.cs`, `Sons.cs`). Barra de ações com ícone, recarga girando e dica ao passar o mouse;
minimapa redondo; tela de abertura; números de dano que estalam; clarão e faíscas no acerto; criatura que tomba ao
morrer; anel do alvo pulsando; sons de golpe, crítico, dano recebido, aviso de golpe pesado (posicionais: num fone
surround vêm do lado certo), abate, erro, clique, martelo na bigorna e chiado da têmpera; câmera com zoom e
seguimento suaves; pulo; sol de fim de tarde, luz ambiente colorida e neblina ao longe. Para a ambientação nova,
use **Cardinal › Montar cena de teste** de novo.

## Personagem salvo

O servidor guarda o personagem (moedas, mochila, obras, pedidos) e o Unity guarda só a chave dele. No próximo Play,
o mesmo personagem volta ("Bem-vindo de volta" no registro). Cada tipo (`Preset`) tem o seu. Para começar do zero:
selecione o objeto **Cardinal**, clique nos três pontinhos de **Zona Viva Cliente** e escolha
**Esquecer personagem salvo**.

## O que o HUD mostra

Retratos do jogador e do alvo, barra de conjuração, barra de ações com recarga, minimapa (você no centro, o
monstro em vermelho; fora do alcance ele fica na borda, apontando a direção), nome da zona, dia do mundo e selos
de maré, estouro e chefe mutante, o quadro da **Guilda de Aventureiros** (pedidos abertos de verdade, do mundo
simulado) e o registro, que mistura o combate com as notícias do mundo (rumores, marés, estouros). A tecla **M**
abre o menu vivo, translúcido, com classe, poder, vitórias, mochila e obras da forja: estatísticas privadas.

## Trocar as formas por arte de verdade

Pacotes estilizados de licença CC0 (uso livre, inclusive comercial, sem crédito obrigatório). Todos vêm em
`.fbx` (use esse) e `.gltf`.

| Para | Pacote | Observação |
|---|---|---|
| Personagem | **KayKit – Character Pack: Adventurers** (itch.io) | 5 personagens no plano grátis ("pague quanto quiser", pode pôr 0). Os movimentos completos vêm no pacote separado abaixo. |
| Animações do personagem | **KayKit – Character Animations** (itch.io, grátis) | Parado, corrida, ataques. Feito para os Adventurers. |
| Árvores | **KayKit – Forest Nature Pack** (itch.io) | |
| Casa | **KayKit – Medieval Builder Pack** ou **Medieval Hexagon** (itch.io) | Escolha um prédio inteiro, não uma peça. |
| Lobo, javali, coelho | **Quaternius – Animated Animals** (OpenGameArt ou quaternius.com) | As animações vêm dentro de cada `.fbx`. |

### Passo a passo

1. **Baixar e descompactar.** Dentro de cada zip, procure a pasta `fbx` (às vezes `FBX` ou `Characters/fbx`).
2. **Importar.** Com o Unity aberto, arraste essas pastas `fbx` para a janela **Project**, dentro de `Assets/Arte/`
   (crie a pasta). Ex.: `Assets/Arte/Adventurers`, `Assets/Arte/Animacoes`, `Assets/Arte/Floresta`, `Assets/Arte/Animais`.
3. **Criar a ficha.** Menu **Cardinal › Criar ficha de arte**. O Inspector mostra a ficha.
4. **Preencher a ficha** arrastando da janela Project:
   - **Jogador:** um personagem, ex.: `Knight.fbx` (o arquivo, não a textura `.png`).
   - **Monstros:** nas linhas `lobo_cinzento`, `javali_de_ferro` e `coelho_chifrudo`, arraste o `.fbx` do animal
     (ex.: `Wolf.fbx`; se não houver javali, use outro animal ou deixe vazio).
   - **Arvores:** aumente o tamanho da lista e arraste 2 ou 3 árvores. **Casa:** um prédio.
   - **Pasta De Animacoes:** o caminho da pasta do pacote de animações, como aparece no Project, ex.:
     `Assets/Arte/Animacoes`.
5. **Espada.** Importe também `sword_1handed.fbx` e a textura (no pacote Adventurers, pasta de armas/`Assets`). O menu de
   montar acha o arquivo e põe na mão direita; para outra arma, arraste para **Arma** na ficha. Sem arquivo, entra uma
   espada de formas simples. Não é preciso converter para Humanoid: personagem e animações do KayKit têm os mesmos ossos e
   o menu liga um ao outro. A conversão só serve para pacotes com esqueletos diferentes.
6. **Montar.** **Cardinal › Montar cena de teste** de novo e **Play**.

O menu de montar ajusta a altura de cada modelo, apoia no chão, troca materiais rosa por materiais do URP, liga o
"repetir" (Loop Time) do parado e da corrida e cria o controlador de animação.

### Deu errado?

Use **Cardinal › Diagnosticar arte** e mande o texto do Console. Ele lista, para cada modelo, o tipo de esqueleto,
os clipes de animação encontrados, quais foram escolhidos (parado, correndo, atacando) e os shaders.

| Sintoma | Causa provável | O que fazer |
|---|---|---|
| Modelo **rosa** | material feito para o pipeline antigo | Montar a cena de novo (o menu troca). Se continuar: Edit › Rendering › Materials › Convert Selected Built-in Materials to URP. |
| Modelo **gigante, minúsculo ou deitado** | escala ou eixo do FBX | Altura: campos de altura na ficha. Deitado: no Import Settings do FBX, aba Model, marque **Bake Axis Conversion** e Apply. |
| Personagem **parado em pose de T** | animações em outro arquivo com esqueleto diferente | Montar a cena de novo e conferir no Console quantos ossos foram ligados. Só se os esqueletos forem diferentes: **Cardinal › Converter personagem para Humanoid**. |
| **Pernas dentro do chão** | altura da animação diferente da do modelo | Montar a cena de novo (o menu prende a altura aos pés e o `PesNoChao` corrige durante o jogo). |
| Pacote de animações dá erro de esqueleto | arquivos Rig_Large misturados, ou o pacote antigo "KayKit Animations" | Deixar na pasta só os **Rig_Medium** do pacote **Character Animations**. |
| Bicho **virado para o lado** | o menu não reconheceu a cabeça | Campo **Giro** do monstro na ficha (90, 180 ou -90) e montar de novo. |
| Anda mas **congela** a animação | clipe sem repetição | Montar a cena de novo (o menu liga o Loop Time). |
| Console: "nenhum clipe de animação encontrado" | pasta de animações vazia ou caminho errado | Conferir **Pasta De Animacoes** (começa com `Assets/`). |
| Monstro continua a **forma simples** | o id da linha não bate com o monstro da luta | Os ids são `coelho_chifrudo`, `lobo_cinzento`, `javali_de_ferro` (o Diagnóstico mostra o que a ficha tem). |

## Se algo não funcionar

- **"Insecure connection not allowed"**: o menu de montar a cena libera HTTP local. Se ainda aparecer:
  Project Settings › Player › Other Settings › **Allow downloads over HTTP** › Always allowed.
- **"Sem servidor"**: confira se `servidor.py` está rodando e se a porta é 8765 (campo `Servidor` em **Cliente Cardinal**).
- **Teclas não respondem**: Project Settings › Player › **Active Input Handling** (o cliente aceita o Input System novo e o antigo).
- **Erro de compilação**: mande o texto do Console; os scripts foram escritos sem um Unity aberto para testar.

## Próximos passos

- Ícones nas habilidades e molduras desenhadas no lugar das caixas lisas do HUD.
- Multijogador ao vivo (WebSocket) e, depois, o VR (o protocolo de gestos já existe no servidor).
