# Veldrava no Unreal

O cliente do jogo no Unreal 5.9. O servidor (`servidor.py`) continua decidindo tudo; aqui só se desenha e se mandam intenções.

**O que já dá para jogar:** andar com o cavaleiro pelo Campo Aberto, câmera atrás dele, escolher um alvo e lutar contra lobos, coelhos e javalis, com sons, faíscas e o aviso do golpe pesado. Na entrada da vila, a Mestra da Guilda dá contratos e compra o saque. Outros jogadores na mesma zona aparecem. Na oficina da vila você forja ferraduras, facas e espadas, e pelo mundo há coisas que brilham em azul para examinar.

## Preparar (uma vez)

1. Abra o **Visual Studio Installer > Modificar** e confira se **Desenvolvimento de jogos com C++** está marcado. É ele que compila o jogo.
2. `git pull`.
3. Abra `cliente-unreal/CardinalVeldrava.uproject`. O Unreal avisa que falta compilar o módulo `Cardinal`: responda **Sim** e espere alguns minutos.
4. Na primeira abertura o mundo se monta sozinho, e uma janela "Cardinal" avisa quando terminar.

O lobo e o cavaleiro vêm de `cliente-unity/Assets/Artes`. Mantenha essa pasta no lugar.

## Depois de cada `git pull`

Feche o Unreal e dê dois cliques em `cliente-unreal/atualizar.bat`. Ele compila e abre o projeto. Abrir direto o `.uproject` usaria a versão antiga do código.

## Jogar

1. Num terminal, na pasta do projeto: `py servidor.py`
2. No Unreal: **Play** (Alt+P) e um clique na tela.

| Tecla | O que faz |
|---|---|
| W A S D | anda |
| Botão direito (segurar) + mouse, ou ← → | gira a câmera |
| Botão direito (um toque) numa criatura, ou F | começa o ataque automático, sem gastar habilidade |
| Rolagem | aproxima e afasta |
| Tab ou clique esquerdo | escolhe o alvo (o clique também usa os botões e as habilidades) |
| 1, 2, 3... | habilidades (usar uma também começa o ataque automático) |
| E | levanta um aliado caído; fala com a Mestra; usa a bigorna; acende uma fornalha ou viaja por ela; abre o casebre da encruzilhada; fala com Ória, no Pouso; olha o bloco da Pedreira Calada, e puxa as correntes lá embaixo; entra na masmorra e pede para sair; toca placas e gongo; examina; fecha o painel aberto |
| M | mapa: o que você já viu, as regiões de caça e as suas missões. Botões Perto, Longe e Tudo. Clique para pôr uma bandeira |
| C | você: nível, atributos e o que cada um muda. Com **Shift**, o + e o − andam de cinco em cinco |
| B | equipamento: o que você usa, a bolsa e a ficha do item escolhido, comparado com o seu. Dali se equipa, guarda, prende um complemento, engasta um núcleo, conserta (perto da bigorna), vende ou leva ao leilão |
| K | a mesma janela, já aberta nas armas |
| J | diário: vitórias, quedas, as suas obras e o que você examinou |
| X | guarda e saca a espada |
| Ctrl esquerdo (segurar) ou V (ligar) | passo leve: anda devagar e sem barulho |
| T | as suas árvores, de combate e de ofício, e a aba "As classes": conhecer, provar e escolher a sua; no nível 7 do Normal, escolher o jeito |
| G | grupo: quem está por perto, convidar, sair, e dar uma arma sua a um companheiro simulado |
| Y, N | aceitar ou recusar um convite, ou um chamado; confirmar ou não a saída da masmorra |
| R | caído, desistir de esperar e voltar à vila |
| O | opções: volume, câmera, tamanho da interface, tremor, dicas |
| Espaço | pula |
| Enter | escreve na conversa (sem conexão, tenta conectar de novo). `/p` perto, `/g` grupo, `/b` gritar, `/s Nome` sussurrar, `/r` responder ao último sussurro |
| Roda do mouse sobre a caixa de conversa | volta no histórico. As abas separam Conversa, Grupo, Combate e Mundo; o botão `-` recolhe a caixa |
| Esc | sai do Play (é do Unreal) |

### Na bancada da forja

Antes do fogo, a tela da oficina mostra a lista de peças, os materiais e a comparação com a sua arma. Clique num material para abrir a janela de escolha (**E** volta), e **Enter** acende a forja.

A linha no alto da tela diz o próximo passo. Os botões embaixo fazem o mesmo que as teclas.

| Tecla | O que faz |
|---|---|
| F | põe a peça no fogo ou na bigorna |
| 1 2 3 | fole fraco, médio e forte |
| Mouse + Espaço | o mouse mira; segure Espaço para carregar e solte para bater |
| ← → | ajuste fino da mira com o mouse parado. Com a peça fria, alternar lixa |
| Botão esquerdo | outro jeito de bater: segure, levante o martelo e desça. Com a peça fria, lixa |
| Z X C | banho de ar, óleo ou água |
| N | normaliza (esfria devagar) |
| R | segure e solte na cor certa para revenir |
| Enter, E | termina a obra; sai (a peça espera você) |

### No veio de ferro

Há três veios fora da vila: a encruzilhada, o posto da vigia e a pedreira. Cada um aparece como uma rocha com um brilho azulado (a luz diz o quanto resta: apagada é seca, mais forte é cheia) e uma marca azul no minimapa. Perto dele (uns 4 m), **E** dá um golpe de picareta: saem 1 ou 2 pedaços de ferro bruto para a mochila e a picareta treme por 3 s. O veio se esvazia e volta com os dias do mundo; a pedreira rende mais e mais rara. O ferro também cai de javalis de ferro e golens de minério.

Com ferro na mochila, a tela de lotes da bancada do alquimista também lista as peças da forja (custo em ferro bruto por peça); a peça ao vivo continua sendo na bigorna.

### Na bancada do alquimista

A bancada fica na vila, ao lado da oficina (a leste da bigorna, uns 6 m adiante). **E** abre a tela da receita e dos lotes. Escolha a receita e aperte **Preparar ao vivo**. Os botões embaixo fazem o mesmo que as teclas.

| Tecla | O que faz |
|---|---|
| 1 2 3 | escolhe o ingrediente e volta ao pilão |
| ← → | alterne num ritmo parelho: mói no pilão (ou mexe com a colher, depois de M) |
| M | passa para a colher |
| D | começa a derramar o ingrediente escolhido; aperte de novo para parar |
| Z X C V | chama apagada, fraca, média, forte |
| Enter | fecha o frasco e pede o resultado |
| E | sai: a chama é apagada e a bancada espera por você (o que já está no frasco continua lá) |
| Desistir | volta à tela da receita sem gastar nada; é por ali que se chega aos lotes |

O frasco só mostra o que se vê de fora: aspecto, textura, cheiro. A temperatura e a nota ficam com o servidor. No fim, venda à Guilda ou unte a lâmina que você empunha. Quem já fez um frasco ao vivo pode pôr um lote na fila (sem mexer na bancada): ele anda com os dias do mundo, e você retira o pronto na mesma tela.

Para ter Mécia e Soeiro esperando na porta do Depósito: `py servidor.py --dupla`. Para outra companhia: `py companheiro.py --quantos 2` em outro terminal. Convide-os com **G**: eles aceitam, seguem você, lutam ao lado e levantam quem cair.

Endereço do servidor, tipo de personagem e apelido ficam em `Config/DefaultGame.ini`. O que você muda nas opções fica em `Saved/opcoes.ini`. O personagem salvo fica em `Saved/personagem_guerreiro.txt`; apagar o arquivo começa outro.

## Ajudar a melhorar o mundo

Em **Opções (O)**, "Ajudar a melhorar o mundo" deixa o servidor contar por onde você anda, o que caça e onde cai. Vem desligado. As contagens são somadas por dia e sem nome, e desligar vale na hora. Para ver o que se juntou: `py estudos/observatorio.py --teste` (companheiros) ou sem `--teste` (gente).

## Pessoas em proporção real (piloto)

O `atualizar.bat` copia, uma vez só, o corpo humano e as animações que já vêm com o seu Unreal 5.9 para `Content/Characters` (a pasta não vai para o repositório). Em **Opções (O)** dá para trocar entre o corpo novo e o boneco na hora, e ligar o contador de quadros por segundo. Para medir com gente na cena: `py companheiro.py --quantos 8`.

## Se algo sair errado

| O que aparece | O que fazer |
|---|---|
| "could not be compiled" ao abrir | Confira o passo 1. Se continuar, mande `Saved/Logs/CardinalVeldrava.log` |
| "Sem servidor" | Ligue o `servidor.py` e aperte Enter na tela do jogo |
| Personagem cai ou flutua | Menu **Cardinal > Montar mundo** e Play de novo |
| Bonecos invisíveis ou parados | Mesma coisa; a janela diz qual arquivo não achou |
| Espada torta na mão | Mande uma foto de perto |

## Onde fica cada coisa

| Arquivo em `Source/Cardinal` | Papel |
|---|---|
| `Zona` | conversa com o servidor, teclas e alvo |
| `ZonaGrupo`, `HudGrupo` | grupo, convites e reanimação |
| `Jogador` | movimento e câmera |
| `Criatura` | criaturas e outros jogadores |
| `Mestra` | a Mestra da Guilda e o quadro de avisos |
| `Figura`, `BonecoAnim` | corpo, espada e animações |
| `Efeitos` | sons, faíscas e clarões |
| `Forja`, `HudForja`, `HudOficina` | a bancada, e a tela em que se escolhe o que forjar |
| `HudOficio` | as peças da tela de toda profissão: receitas com maestria, materiais, lote com chances e fila |
| `HudMateriais` | o espaço de material e a janela de escolha, para qualquer ofício |
| `Alquimia`, `HudAlquimia` | a bancada do alquimista e a fila de lotes |
| `HudMestra` | a conversa com a Mestra e a página dos contratos |
| `ZonaComercio`, `HudComercio` | leilão, encomendas e fundição (botão "Leilão e encomendas" no painel da Guilda) |
| `Lamina`, `HudEquipamento`, `HudBolsa` | a aparência de cada lâmina (na mão e no ícone), a janela de equipamento e o quadrado de um item |
| `Masmorra` | a boca no campo e o Depósito do Rei Golem por dentro |
| `Cavaleiro`, `ZonaCavaleiro`, `HudCavaleiro` | a capela sem porta e o que acontece nela |
| `ZonaMapa`, `HudMapa` | o mapa, as regiões e as missões marcadas |
| `FiguraReal` | o piloto realista: corpo humano do Unreal vestido com a nossa armadura |
| `ZonaJanela`, `HudJanela` | as janelas de missão, no canto ou no ar |
| `ZonaJornada`, `HudJornada` | o passo da jornada, a marca e a distância |
| `Fundo`, `ZonaGuardiao`, `HudGuardiao` | a Pedreira Calada, o salão embaixo dela e a luta do Guardião |
| `ZonaInformante`, `HudInformante` | Ória, a que escuta: comprar notícia e contar o que se viu |
| `ZonaCasa`, `HudCasa` | o casebre, o baú, a bolsa cheia e o conserto das lâminas |
| `Terras`, `ZonaTerras`, `HudTerras` | as terras do Andar: chão, bosques, capim em volta de quem anda, Pouso e fornalhas |
| `Caravana` | a carroça da estrada e os dois que a puxam |
| `Opcoes` | preferências de quem joga |
| `CardinalHud` | interface |
| `Mundo` | mapa do servidor em metros para o do Unreal |

O servidor conhece os obstáculos por `cardinal/mapas/campo_aberto.json`, feito por `Fonte/gerar_cena.py --caminhos`. Mudou pedra, árvore ou construção na cena? Gere de novo.

`Content/Python/montar_cena.py` monta o mundo; `Fonte/gerar_cena.py` gera os modelos (com `--mapa`, também o minimapa), `Fonte/gerar_icones.py` os ícones e `Fonte/gerar_sons.py`, os sons (você não precisa rodá-los).
