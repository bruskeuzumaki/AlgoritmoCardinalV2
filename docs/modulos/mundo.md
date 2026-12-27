# Mundo

A vila, as facções, os territórios, as criaturas e os eventos grandes.

## Regras

1. Monstro é recurso finito: caçar demais esvazia a região.
2. Há aviso antes de todo efeito ruim: rumor primeiro, mudança depois.
3. Nenhuma falha de uma pessoa só muda o mundo; contam falhas coletivas.
4. Toda espiral tem contrapeso, e os estados ruins terminam sozinhos.
5. Quem está começando não encontra o que não pode vencer.
6. Maré, estouro e mutação só enxergam contagens, nunca jogadores.

7. Juramento desfeito muda o mundo uma vez, para sempre (`mundo.juramentos_desfeitos`). Quem chega depois vive a lembrança, sem mudar nada.
8. Encontro secreto fecha sempre a conta: nenhum fim deixa o personagem preso ou marcado para sempre.

9. Cada região de caça tem dono: é o bicho dela que aparece ali. É isso que faz valer a marca de uma missão.
10. Missão marca uma região, nunca um ponto. O mapa não denuncia segredo: lugar que a pessoa não viu não aparece, nem como dúvida.
11. O primeiro Andar é um lugar só, de um quilômetro, desenhado em dados, em `mundos/<mundo>/andar1/andar.json` (estradas, rio, fornalhas, veios, lugares) e `regioes.json` (campos de caça e lugares do mapa). `cardinal/andar.py` e `cardinal/mapa.py` só leem e conferem; paisagem e regras leem deles, e posição nenhuma se repete em outro arquivo. `testes/test_andar_dados.py` compara com `testes/andar_antes.json`: mudar o Andar de propósito é mudar os dados e essa cópia no mesmo commit.
12. Viagem rápida se conquista andando. Só leva a uma fornalha quem já a acendeu, nunca no meio de uma luta, e o mapa não conta que existe uma que a pessoa não viu.
13. Bicho longe de todo mundo dorme, e cada pessoa só recebe o que está perto dela. Sem isso, um mundo largo pesaria para todos.
14. A caravana (`caravana.py`) vai e volta sozinha. Acompanhar é andar perto e desistir é parar de andar: não há contrato nem castigo. Sem ninguém, às vezes ela perde a carga, e a vila fica sem aquele ferro. Ela muda o mundo no máximo uma vez por dia dele.
15. O casebre (`andar.CASEBRE`) é uma construção só, e cada pessoa encontra dentro dela a própria casa. A luz na entrada só aparece para quem tem a chave.
16. A informante (`informante.py`) só tem como certo o que uma pessoa de verdade foi ver e contou; o resto ela vende como boato, e diz que é boato. O mundo guarda quantos contaram, nunca quem. Inscrição e encontro secreto ela escuta e não vende: a regra 10 vale para ela também.
17. O Guardião de um Andar (`guardiao.py`) só aparece quando o Andar inteiro trabalhou: as metas seguem quantas pessoas jogaram na semana, sem contar companheiros de teste, e nunca pedem menos do que o menor assalto (10) daria. Cada pessoa dá no máximo uma parte em doze da corrente: o feito é do mundo. Ele cai uma vez, para sempre; quem chega depois vive o eco. No mundo oficial o bloco só sobe quando existir o Andar de baixo (`ANDAR_DE_BAIXO`).
18. O mundo guarda quem ajudou pelo id público. Nome na pedra, só de quem pedir, e dá para tirar.
19. A jornada (`jornada.py`) diz o que fazer agora e o que vem depois, um passo de cada vez. Não tranca nada, aceita o que já foi feito, pode ser dispensada, e nunca fala de segredo.
20. O chamado (`chamados.py`) é a missão que se abre onde a pessoa está, por causa do que há ali agora. Nunca no meio de uma luta, nunca duas janelas juntas, com espera entre uma e outra. Recusar não custa nada. Cumpre-se no lugar e paga-se na hora.
21. O que se manda ao cliente é só conteúdo (título, texto, objetivo, moedas, tempo). Presa na tela, no ar ou dentro de um capacete, quem decide é o cliente.
22. Os veios de ferro (`andar.VEIOS`, `minerio.py`) são do mundo: a reserva de cada um vive em `mundo.veios`, é refeita na leitura (`minerio.conferir`, mundo antigo nasce com tudo cheio) e volta com os dias. Veio novo entra em `VEIOS` com posição livre no chão, longe de fornalha e de vestígio.
23. O mapa que cada pessoa desenha andando é uma grade de ladrilhos de `LADO` metros, 128 por 128 células cada, com o ladrilho (0, 0) no Andar de hoje. Guarda-se só o ladrilho em que ela viu algo (`a2:ti,tj=hex;...`), e os formatos de antes (`a1:` e a grade só do vale) são lidos como o ladrilho de origem: ninguém perde o que já desenhou. Quem mudar a grade ou a marca escreve a migração na leitura e um teste com um mapa gravado de antes (`testes/test_mapa_ladrilhos.py`).
24. Os ladrilhos do Andar que têm conteúdo estão em `mundos/<mundo>/andar1/ladrilhos.json`, lidos por `ladrilhos.py`; hoje só o (0, 0), que continua se chamando `campo_aberto`. As coordenadas são sempre as globais do Andar. Borda de ladrilho sem conteúdo é fechada, e vale `RECUO` (4 m) antes do fim do terreno: a correção do servidor chega depois do passo do cliente, e sem a folga quem corria passava da beira e caía (relato do autor, 26/12/2026); lado com vizinho não tem recuo, e fornalhas, veios, lugares, campos de caça, início e renascer têm de ficar dentro da área firme (`ladrilhos._firme`, conferido em `test_ladrilhos`; ponte e soleira são pontos de dentro do vale e não entram na conta); quem luta não cruza, e bicho nunca cruza (decisão do autor, 22/12/2026). `ladrilhos.conferir(pos, t, em_luta, bicho)` decide FICA, PASSA ou BARRA; quem chama tem de passar `em_luta` e `bicho`. No servidor, `servico._conferir_a_borda` roda a cada chamada de `entradas_da_zona` de quem tem sessão num ladrilho: BARRA põe a pessoa de volta dentro (com `_levar`, um salto que o cliente aceita), PASSA a leva (`_cruzar`) para a zona vizinha no mesmo ponto, **na mesma sessão e com a mesma pessoa** (vida, recargas, reserva e tempos seguem, deslocados para o relógio da zona nova; o `zona_viva` não muda; o relógio e a numeração dos eventos do cliente seguem sem pulo). Só passa quem vai mais de 1 m além da linha (`FAIXA`): em cima dela não se fica cruzando. Não cruza quem luta, está caído ou conjurando, ou está na oferta, no duelo ou de joelhos da dívida; se a zona do outro lado não a aceita, ela fica onde estava. Ficam para trás, na zona velha: alvo, conjuração, armadilhas e chão queimado dela, e os eventos daquela mesma chamada. A caravana só existe na zona de origem. Criatura nenhuma é movida pelo servidor entre zonas: bicho nunca cruza. Quem é barrado na borda recebe o evento privado `borda` (frase inteira e frase curta), no máximo um a cada 8 s por sessão: quem encosta fica sabendo por que não passa. O limite de posição que o servidor aceita do cliente (`ladrilhos.limite_do_mapa()`) é 1000 m e cresce sozinho com o canto mais longe de um ladrilho que existe (mais 64 m), para o cliente poder andar em qualquer ladrilho. Quem muda essa regra muda `conferir` e o teste no mesmo commit.

## Como acrescentar

- Criatura nova: `bestiario.py`, nome e história do material em `historia.py`, modelo no cliente.
- Região nova: `mapa.py` (nome, centro, raio, bicho), longe da vila e sem encostar em outra.
- Lugar ou estrada nova no Andar: `mundos/veldrava/andar1/andar.json` (e `regioes.json` se for campo ou lugar do mapa), depois `python3 cliente-unreal/Fonte/gerar_terras.py` (uns 6 minutos), que refaz o chão, as árvores, o mapa e o chão livre do servidor. `testes/test_andar.py` confere se dá para chegar a tudo a pé.
- Lugar novo em `andar.LUGARES` ou fornalha nova já entra sozinho no que a informante compra e vende.
- Ladrilho novo com conteúdo: uma ficha em `mundos/veldrava/andar1/ladrilhos.json` (`id` da zona, `t`, `nome`); `test_ladrilhos.py` confere o formato. `testes/test_ladrilho_so_dados.py` prova (A2.6) que isso basta: copia o mundo, acrescenta o ladrilho (1, 0) só nos dados e sobe o servidor de verdade nessa cópia. O servidor recusa, com o nome do arquivo, campo de caça ou lugar que não caiba no retângulo do ladrilho da zona (as posições são as globais do Andar). Ladrilho real só entra nos dados do jogo quando o Unreal tiver o chão dele, senão a pessoa cruza para um lugar sem terreno.
- O que o ladrilho novo ganha do servidor, pelo `id` da zona: o chão livre em `cardinal/mapas/<id com ':' e ',' trocados por '_'>.json` (ex.: `campo_aberto_1_0.json`, em coordenadas globais; sem o arquivo, chão livre sem obstáculos), os campos de caça em `regioes.json` na chave `regioes` com o `id` da zona (sem eles, nenhum bicho nasce lá), e o tipo de bicho vem do tipo de lugar (`campo_aberto`). O terreno que o jogador vê (Blender/Unreal) é do `gerar_terras.py`, que hoje só desenha o ladrilho (0, 0): refazê-lo por ladrilho é a parte da A2.4 que precisa do PC do autor.
- Zona nova: território, mapa de terreno gerado da cena (`gerar_cena.py --caminhos`) e pontos de origem livres.
- Encontro de uma pessoa só: `divida.py` é o modelo; criatura com `dono` não existe para os outros.
- Evento novo: rode um estudo de 360 dias em duas sementes antes e depois.

## O que falta

- Só o Campo Aberto e a masmorra do Rei Golem existem como lugar; as outras zonas são simulação.
