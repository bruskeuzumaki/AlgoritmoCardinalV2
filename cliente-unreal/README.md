# Veldrava no Unreal

O cliente do jogo no Unreal 5.9. O servidor (`servidor.py`) continua decidindo tudo; aqui só se desenha e se mandam intenções.

**O que já dá para jogar:** andar com o cavaleiro pelo Campo Aberto, câmera atrás dele, escolher um alvo e lutar contra lobos, coelhos e javalis, com sons, faíscas e o aviso do golpe pesado. Na entrada da vila, a Mestra da Guilda dá contratos e compra o saque. Outros jogadores na mesma zona aparecem.

**O que ainda está só no Unity:** a forja.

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
| Botão direito + mouse, ou ← → | gira a câmera |
| Rolagem | aproxima e afasta |
| Tab ou clique esquerdo | escolhe o alvo (o clique também usa os botões e as habilidades) |
| 1, 2, 3... | habilidades (o golpe comum é automático, de perto) |
| E | fala com a Mestra da Guilda (de perto) |
| M | personagem e mochila |
| Espaço | pula |
| Enter | tenta conectar de novo |
| Esc | sai do Play (é do Unreal) |

Para ter companhia: `py companheiro.py --quantos 2` em outro terminal.

Endereço do servidor, tipo de personagem, apelido e volume dos sons ficam em `Config/DefaultGame.ini`. O personagem salvo fica em `Saved/personagem_guerreiro.txt`; apagar o arquivo começa outro.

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
| `Jogador` | movimento e câmera |
| `Criatura` | criaturas e outros jogadores |
| `Mestra` | a Mestra da Guilda e o quadro de avisos |
| `Figura`, `BonecoAnim` | corpo, espada e animações |
| `Efeitos` | sons, faíscas e clarões |
| `CardinalHud` | interface |
| `Mundo` | mapa do servidor em metros para o do Unreal |

O servidor conhece os obstáculos por `cardinal/mapas/campo_aberto.json`, feito por `Fonte/gerar_cena.py --caminhos`. Mudou pedra, árvore ou construção na cena? Gere de novo.

`Content/Python/montar_cena.py` monta o mundo; `Fonte/gerar_cena.py` gera os modelos (com `--mapa`, também o minimapa), `Fonte/gerar_icones.py` os ícones e `Fonte/gerar_sons.py`, os sons (você não precisa rodá-los).
