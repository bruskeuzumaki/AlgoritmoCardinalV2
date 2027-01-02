# Plataforma

O servidor, as rotas, os grupos, o salvamento e o ciclo que chama todos os módulos.

## Regras

1. A chave do personagem nunca aparece para outro jogador; para fora vai o id público.
2. Entrada malformada é recusada inteira, com motivo, e não deixa rastro.
3. Todo acesso ao estado passa pela trava.
4. Personagem e mundo sobrevivem a mudança de código. Mexeu numa classe que vive no mundo? Campo novo com valor padrão, e `testes/test_foto.py` passando sem trocar as fotos antigas.
5. O mundo oficial nunca é refeito. Na dúvida, o servidor não sobe.
6. Rota nova entra em [PROTOCOLO](../PROTOCOLO.md) no mesmo commit.
7. Só biblioteca padrão até uma decisão registrada em [ARQUITETURA](../ARQUITETURA.md).
8. Trabalho de segundos (salvar um mundo antigo) vai para um processo à parte: a trava e o Python são de quem está jogando.
9. Atraso nosso nunca vira castigo para quem joga: ninguém é puxado de volta para onde acabou de passar.
10. Nenhuma fala chega a outra pessoa sem passar pelo filtro (`conversa.py`). O texto recusado não é guardado, e só a conversa denunciada vai para o banco, por no máximo 90 dias depois de julgada.
11. Quem é silenciado nunca fica sabendo.
12. Sussurro ninguém em volta vê: passa pelo mesmo filtro, cada um escolhe de quem aceita, e quem tem menos de três vitórias não sussurra a desconhecido. Canal novo segue as regras 10 e 11, e só nasce quando existe quem fale nele.
13. Toda resposta do servidor sai numa escrita só e sem espera de confirmação (`wbufsize` e `disable_nagle_algorithm` no manipulador): com cabeçalho e corpo em duas escritas pequenas, numa conexão reaproveitada como a do Unreal, cada pedido esperava 40 ms (Linux) a cerca de 200 ms (Windows), e isso em TODA ida ao servidor, mesmo local. Quem escreve aos poucos (o fluxo de eventos) dá `flush()` a cada passo. `testes/test_latencia_http.py` mede.
14. A foto do mundo é tirada com a trava na mão, e todo pedido espera por ela. Medido em 27/12/2026 num mundo com o histórico inteiro na foto (Linux, 2 núcleos): 0,24 s no dia 5000, 0,67 s no dia 10000, 3,07 s no dia 37055. No mundo oficial, de um dia por hora, meio segundo chegaria com cerca de um ano no ar. Quando segura mais que `TRAVA_LENTA` (0,5 s), o servidor avisa no terminal com `[salvando]`.
15. O histórico que só cresce sai da foto e vai para a tabela `arquivo` (`cardinal/arquivo.py`), aprovada pelo autor em 27/12/2026. Hoje: expedições, peças forjadas, crônica, série e eventos da telemetria (listas de que o jogo não lê o começo); pedidos encerrados e quem os viu, necessidades atendidas e ofertas fechadas (saem quando ninguém mais olha para elas). Regras:
    - Foto e maços entram na mesma transação, e a memória só solta um item depois que o banco confirma.
    - Maço nenhum é apagado nem reescrito. Cada um aponta para o anterior, e a foto guarda a ponta em `ciclo.arquivados`: por isso restaurar uma cópia, ou desfazer a restauração, encontra o histórico certo.
    - Lista arquivada não tem mais o começo na memória: para contar, `arquivo.quantos`, nunca `len`; para ler tudo, `Banco.ler_arquivo`.
    - Registro novo é uma linha em `arquivo.REGISTROS`, que diz o que já pode sair. O que se encerra sai fora de ordem. Pedido fica mais `FOLGA` dias além da maior janela das consequências; necessidade só sai depois que nenhum pedido na memória a cita; pedido que está com um jogador fica até vencer.
    - Classe que está num maço segue a regra 4, como a foto: campo novo com valor padrão, e nome antigo em `RENOMEADAS`. `testes/fotos/*.maco` guarda um de cada registro, e o teste exige que abram. Uma conversão nova em `CONVERSOES` recebe os maços também.
    - Todo maço é relido antes de gravar. A foto é do formato 3 para que um código de antes a recuse: ele repetiria o número das peças, e o Cardinal dele acharia que nada foi tentado. No banco oficial ele não sobe; num banco de teste, simularia o mundo de novo.
    - A foto sozinha já não é o mundo inteiro: cópia de segurança para fora da máquina leva o banco todo.
    - Um mundo de antes passa uma vez só, ao abrir e antes de aceitar gente. A foto de antes fica como cópia de motivo `arquivo`. Se algo não bate, no oficial o servidor não sobe; no de teste, tudo continua na foto.
16. O que passa entre um personagem e o mundo (leilão, encomenda, caixa de quem estava fora, elo da corrente, ferro da caravana para a corrente, queda do Guardião, juramento desfeito, pedido do mundo na Guilda, notícia contada à informante) liga `_mundo_pendente` ainda com a trava na mão (`_trocou_com_o_mundo`), e o próximo salvamento, qualquer que seja, leva os dois na mesma transação. A resposta não espera o disco: `_gravar_logo` acorda o fio do banco. Motivo: num mundo do dia 39000, cada lance esperava 6 s. Se o servidor cair nos segundos seguintes, a troca é desfeita por inteiro, nunca pela metade. Rota nova que mexe nos dois lados usa `_trocou_com_o_mundo` (com `ja=True` se só acontece uma vez) ou `_grava_o_leilao`. Ficam de fora, de propósito, o veio de ferro, a venda do saque e as moedas do casebre: são frequentes, cada gravação do mundo segura o jogo, e o que uma queda desencontra ali é só estoque ou contagem que se refaz. A ficha do personagem vira texto junto com a foto, porque o que se guarda é o mesmo instante dos dois lados.

17. **O visitante de ensaio** (`estudos/visitante.py`, aprovado pelo autor em 02/01/2027) é o jogo em texto, para uma IA jogar como gente e dizer o que achou. Como se roda e quem ele é: `estudos/visitante.md`.
    - Ele só recebe o que a tela do Unreal mostra, com as mesmas palavras. Mudou um texto fixo, uma janela ou uma frase do registro em `cliente-unreal`? Mude também aqui, senão ele reclama do que já não existe.
    - Acontecimento novo que ainda não tem palavra vai para `sem_texto.log`, e não para ele.
    - O relógio é de mentira e só anda quando ele age ou lê. Os da dupla andam no mesmo relógio, pelo programa deles.
    - Ele aponta, e não decide: cada achado se confere no jogo antes de mudar qualquer coisa. E não substitui gente.

## Como acrescentar

- Teste a rota por HTTP de verdade, não só a função.
- Mediu desempenho? Anote máquina, jogadores e criaturas.

- O servidor avisa `[salvando]`? `python3 pesar.py --banco ARQUIVO` diz o que pesa na foto daquele mundo. Só lê.

## O que falta

- Grupos não são salvos. Ver as decisões 4 e 6 em [ARQUITETURA](../ARQUITETURA.md).
- Na foto ainda crescem, devagar: os acontecimentos públicos (`eventos`), `rumores.emitidos`, `nucleos_usados`, `missoes.instancias`, `mare.historico`, as vendas do mercado antigo (`Mercado.vendas`), `_ja_tentou`, `capacidade_por_dia` e `gasto_cacada_por_dia`. `python3 pesar.py` mostra quanto.
