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

10. **Todos acordam como Aprendiz** (decisão do autor, 18/12/2026). Caminho pronto só nasce em mundo de teste, para companheiros e ensaios; o oficial recusa. Quem já existia continua como estava.
11. Escolher um caminho não sobe a raridade: a primeira classe é **comum**. Incomum e rara vêm de condição que o jogo não conta, e recomeçam o nível. Nenhum degrau começa mais fraco do que o anterior terminou (`estrada.FORCA`).
12. Duas árvores, a de combate e a de ofício, e uma não empurra a outra. A pessoa vê por onde passou; no lugar do seguinte há um véu.
13. As três ferramentas do Aprendiz (Guarda, Fôlego, Passo para o Lado) ficam com a pessoa para sempre. São elas que deixam jogar só.
14. Toda condição de raridade se cumpre sozinho.
15. **Híbrido** (decisão do autor, 18/12/2026): as duas árvores param, uma só cresce no lugar, e cada uma deixa uma **herança** fixa, que é um jeito de jogar e nunca mais força. Ele se oferece quando as duas já são incomuns e viveram juntas; a pessoa lê o preço e escolhe, sem volta. O topo dele fica abaixo do topo de quem seguiu uma classe só. As fichas moram em `mundos/veldrava/hibridos.json`.

## Números da estrada (18/12/2026)

`python3 estudos/caminhos.py --estrada`. Quedas de quem luta sozinho, com a mão dos companheiros:

| | Lobos | Javalis |
|---|---|---|
| Aprendiz, nível 1 | 29% | 47% |
| Aprendiz, nível 3 | 13% | 29% |
| Aprendiz, nível 8 | 10% | 25% |
| Primeira classe comum, nível 1 | 0 a 10% | 0 a 33% |
| Rara | 0% | 0 a 1% |

A Sacerdotisa comum não cai nunca, e o Mago comum cai em 33% com javalis: é o que falta equilibrar.

## Como acrescentar

- Classe nova: `classes.py`; a validação da árvore garante que é alcançável.
- Todo caminho tem a sua guarda: a postura com que segura a espada e os dois golpes comuns que mais usa. O servidor manda o caminho em `postura`, e a tabela `Guardas`, em `cliente-unreal/Source/Cardinal/BonecoAnim.cpp`, diz como o corpo fica. É só aparência, sem poder.
- Caminho jogável novo: `mundos/veldrava/caminhos.json`, e as habilidades em `mundos/veldrava/habilidades.json`. Regra que ainda não existe vira efeito em `artes.py`. Meça com `python3 estudos/caminhos.py` (sozinho) e `estudos/guardiao.py` (assalto).
- Raça nova: língua e nomes em historia, diálogos e aparência no cliente, nenhum número.

## O que falta

- O Ferreiro de Batalha funciona no servidor, e falta a tela no Unreal que mostra o convite e as heranças.
- Do épico para cima, só na simulação. O segundo ofício também.
- O nível do Ferreiro só conta para a raridade que ele alcança; ainda não muda a forja em si.
- O Guardião do aço não aprende nada novo ao virar incomum.
- As raças ainda não estão no código.
