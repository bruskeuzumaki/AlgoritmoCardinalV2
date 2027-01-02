# História

Os textos do mundo, as línguas, os vestígios e o diário. O documento do mundo fica fora do repositório, com o autor.

## Regras

1. O jogo não explica o mistério. Mostra, e quem junta é o jogador.
2. Inscrição nunca é traduzida pelo jogo.
3. Texto de mundo não tem número nem termo de sistema. A tarefa da jornada (`historia.FAZER`) é a exceção: é instrução, em uma linha, com verbo e lugar, e pode ter número. A história de cada passo continua sem nenhum.
4. Os nomes que não podem aparecer estão em `testes/test_historia.py`.
5. Rumor tem camadas: do povo, dos livros proibidos, dos Juramentados, cada uma mais rara.
6. Aventura na superfície, tragédia no fundo.
7. Nomes e seres são originais. De outras obras vem só o princípio.
8. O sorteio de texto não gasta o sorteio da simulação.
9. **Cada coisa tem um nome só na tela** (revisão geral dos textos, aprovada pelo autor em 01/01/2027; `testes/test_textos.py` confere):
   | Diga | Não diga | Onde o outro nome continua |
   |---|---|---|
   | classe | caminho | nas falas e na história |
   | Depósito do Rei Golem | Dungeon, masmorra | nos boatos |
   | Rei Golem | capataz | na história e nos vestígios |
   | levantar | reanimar | no código e no protocolo |
   | equipar um complemento | prender | |
   | missão, missão principal | chamado, jornada | no código. Contrato e encomenda são outra coisa |
   | com as próprias mãos | ao vivo | nos documentos |
   | arma | lâmina, fio, espada | quando a frase vale só para a espada |
10. O ferreiro velho desceu e não voltou. Nenhum texto o mostra na vila, e quem assina pedidos por ele é a Oficina da Vila.
11. Frase que vale para um bicho serve a todos os campos em que ele vive: nada de mata no Cinzal nem de mato nos Dentes de Ferro.

12. Quem termina uma parte volta a quem a mandou, e essa pessoa reage (02/01/2027). Depois do Depósito, o painel pede para contar à Mestra, e ela responde ao martelo antes de qualquer outro assunto, uma vez por pessoa (`MESTRA_E_O_MARTELO`).

## Como acrescentar

- Vestígio novo: `vestigios.py`, em ponto alcançável a pé e perto de algo que o jogador já visita.
- Palavra nova: precisa aparecer em dois lugares diferentes antes de ser necessária.
- Toda função nova responde: o que ela diz sobre o mundo?

## O que falta

- A fala da Mestra é por regras fixas; personagens com memória ainda não existem.
