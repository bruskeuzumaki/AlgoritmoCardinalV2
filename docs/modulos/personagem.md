# Personagem

Classes, árvore, níveis, habilidades, missões secretas e desavenças.

## Regras

1. Condição de classe secreta nunca aparece, nem em mensagem de erro.
2. O híbrido é escolha explícita e sem volta, com a perda dita às claras.
3. A sorte só mexe na qualidade do saque e fica fora dos atributos.
4. Matar monstro fraco não sobe nível.
5. Raça não dá poder: muda conversas, portas e nomes.
6. Desavença sempre tem caminho de reparação e nunca trava forja, mercado ou caça.
7. Título é reconhecimento, não atributo.
8. Todo caminho precisa de uma escolha que só ele faz. O mago arrisca a própria vida pelo calor guardado; o caçador decide onde os outros ferem; a sacerdotisa decide quem fica de pé. Caminho que é só "outro jeito de bater" não entra.
9. Quem fere de longe bate menos parado do que quem está perto do perigo. Quem cura também fere, para poder andar só.

## Como acrescentar

- Classe nova: `classes.py`; a validação da árvore garante que é alcançável.
- Todo caminho tem a sua guarda: a postura com que segura a espada e os dois golpes comuns que mais usa. O servidor manda o caminho em `postura`, e a tabela `Guardas`, em `cliente-unreal/Source/Cardinal/BonecoAnim.cpp`, diz como o corpo fica. É só aparência, sem poder.
- Caminho jogável novo: `mundos/veldrava/caminhos.json`, e as habilidades em `mundos/veldrava/habilidades.json`. Regra que ainda não existe vira efeito em `artes.py`. Meça com `python3 estudos/caminhos.py` (sozinho) e `estudos/guardiao.py` (assalto).
- Raça nova: língua e nomes em historia, diálogos e aparência no cliente, nenhum número.

## O que falta

- As raças ainda não estão no código.
