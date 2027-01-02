# O visitante de ensaio

Uma IA que joga Veldrava como gente e conta ao autor o que achou, **enquanto joga**. É sempre a mesma pessoa: na primeira noite não sabe nada, e nas seguintes volta com a memória do que viveu e com a lista do que mudou.

Ele não mede a tela do Unreal (cores, controles, câmera, som) e não substitui a visita de uma pessoa. Serve para que ela não gaste a primeira impressão em defeito de texto.

## Como se roda

1. Abra a partida: `python3 -m estudos.visitante PASTA 8790`. A `PASTA` é a casa dele, e fica fora do repositório.
2. Dê a um agente novo só o comando `python3 estudos/visitante.py --dizer 8790 COMANDO`, numa pasta sem mais nada, e o pedido abaixo. Ele não abre código, documento nem conversa.
3. Ao fim, leia na `PASTA`: `retorno.md` (o que ele contou, com a missão e o minuto), `partida.log` (tudo o que viu e fez) e `sem_texto.log` (o que aconteceu no jogo e este programa não soube dizer: conserte antes da próxima).
4. **Confira cada achado no jogo antes de mudar qualquer coisa.** Parte do que ele estranha é do programa de texto, e não do jogo.

## Quem ele é

Caio, 31 anos, joga MMO há doze. Joga à noite, cansado, uma ou duas horas. Pula texto comprido, não lê manual, gosta de entender sozinho e de chefe bem feito. Irrita-se com andar à toa, com aviso que não diz o que fazer e com número sem explicação. É sincero.

## O que se pede a ele

- **Na primeira noite:** nada se explica. Ele conta a primeira impressão, cada missão que acaba, cada janela nova, cada escolha e o motivo, cada vez que se perdeu ou caiu, o momento em que fecharia o jogo, e o que acha que está acontecendo na história. Nunca recebe a lista de mudanças.
- **Nas noites seguintes:** recebe o caderno dele (`caderno.md`, na `PASTA`, escrito por ele no fim de cada noite) e a lista do que mudou, em palavras de quem joga. Passa por cada item e responde com `contar sobre_mudanca`: achou? melhorou? trouxe outro incômodo?
- **Uma primeira impressão só acontece uma vez.** Se o começo do jogo mudar muito, convida-se outra pessoa, com outra `PASTA` e outro jeito de ser, e ele continua ao lado.

## O que o programa decide por ele

Anda, desvia, bate, usa as habilidades e forja com a mão de quem joga pela primeira vez (demora, erra a mira, às vezes não vê a pancada). Tudo o mais é decisão dele. Leilão, encomendas, lotes e a casa não abrem.
