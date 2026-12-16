# Teste no Unreal: a Porta de Veldrava

> O teste deu certo e o jogo agora mora em `cliente-unreal`. Esta pasta fica só como registro.

Uma cena só, para decidir **vendo** se vale sair do Unity. Não mexe no servidor nem no `cliente-unity`.

Campo Aberto no fim da tarde, um chalé da vila, a entrada das ruínas com a brasa vazando pela fresta, o lobo cinza e o cavaleiro.

![prévia](previa.jpg)

*Prévia feita no Blender, só para conferir a composição. No Unreal a luz, a névoa e o céu são outros.*

## Passo a passo

1. Instale o **Epic Games Launcher** e, nele, em **Unreal Engine > Biblioteca**, instale a versão **5.8** ou mais nova (testado na 5.9; se ele perguntar, aceite converter o projeto). É um download grande; não precisa do Visual Studio para este teste.
2. No PC, atualize o repositório: `git pull`.
3. Abra `teste-unreal/TesteVeldrava.uproject` com dois cliques.
4. Espere. Na primeira vez o Unreal prepara os shaders e depois **monta a cena sozinho**. Uma janela "Cardinal" avisa quando terminar e diz se algo ficou de fora.
5. Aperte **Play** (Alt+P) e voe pela cena: WASD, mouse, E/Q para subir e descer. Esc sai.
6. Quando o aviso de shaders no canto sumir, use o menu **Cardinal > Tirar foto**. Ela vai para `Saved/Screenshots/WindowsEditor/veldrava.png`.

O lobo e o cavaleiro vêm de `cliente-unity/Assets/Artes`, os mesmos arquivos que você já usa. Se a pasta não estiver ali, a cena monta sem eles.

## Se algo sair errado

| O que aparece | O que fazer |
|---|---|
| Não montou nada | Menu **Cardinal > Montar cena de teste**. Sem o menu: no Output Log, escolha `Python` e rode `import montar_cena; montar_cena.montar()` |
| Janela de erro | Mande o arquivo `Saved/cardinal.txt` |
| Lobo ou cavaleiro virado para o lado | Mude `GIRO_DO_LOBO` ou `GIRO_DO_CAVALEIRO` no alto de `Content/Python/montar_cena.py` e monte de novo |
| Espada torta na mão | Mude `GIRO_DA_ESPADA` no mesmo arquivo |
| Muito claro ou escuro | Mude `EXPOSICAO` no mesmo lugar (positivo clareia) |

Montar de novo apaga o que estiver na fase `Veldrava`. Para mexer à mão, salve uma cópia dela com outro nome.

## O que este teste mostra e o que não mostra

Mostra a luz, a névoa, o céu e a profundidade do Unreal em um estilo **pintado**, na linha do WoW Forever.
Não mostra modelos finais (estes são simples, feitos por código), nem combate, nem conexão com o servidor.

Os modelos são refeitos por `Fonte/gerar_cena.py` (precisa de `bpy`, `numpy` e `pillow`); você não precisa rodá-lo.
