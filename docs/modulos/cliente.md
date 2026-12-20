# Cliente (Unreal)

O que o jogador vê, ouve e toca. Fica em `cliente-unreal`.

## Regras

1. Nenhuma regra de jogo mora aqui. Se precisou de uma conta de dano, ela é do servidor.
2. Dica aparece quando serve e some depois que a pessoa faz aquilo uma vez.
3. E interage com o que está perto e fecha painéis. Quem caiu vem primeiro.
4. Toda ação por tecla tem botão na tela, e vice-versa.
5. O mouse mira e o teclado age. Uma exceção, pedida pelo autor: um toque do botão direito numa criatura começa o ataque automático (a tecla F faz o mesmo).
5a. A caixa de conversa tem abas (Tudo, Conversa, Grupo, Combate, Mundo; pedido do autor, 18/12/2026). Todo `Registrar` tem uma aba; quem não diz vai para Mundo. Miudeza de luta é detalhe: fica só na aba dela. O que é de combate, do grupo ou um sussurro aparece por uns segundos acima da caixa se a pessoa está em outra aba, porque pode ser urgente. Aba nova só quando existe o que pôr nela.
6. Nenhuma informação só por cor ou só por som.
7. Tremor, volume, câmera e tamanho da tela são escolhas da pessoa.
8. O brilho de uma peça diz a raridade dela. Peça comum não brilha.
9. Todos os corpos humanos usam o mesmo esqueleto; o que muda é o que se veste.
10. Estilo de hoje: pintado, com luz moderna. A direção decidida pelo autor é realista, em proporção humana (decisão 12 da arquitetura); as pessoas já estão nela (aprovado em 16/12) e podem voltar ao boneco nas opções; bichos e cenário ficam como estão até haver modelos dedicados. O Cavaleiro da Dívida é a amostra.
11. Cada item tem ícone próprio. Lâmina forjada mostra no ícone as mesmas peças que tem na mão; o que é único no mundo tem desenho e moldura só dele.
12. Quem corre olha para onde vai. Encarar o adversário é só para quem está parado, ou quase. A posição dos outros chega aos saltos: o corpo a segue com velocidade contínua, nunca direto.
13. Espada corta com o fio, e o corpo inteiro entra no golpe: quadril, pés plantados e a outra mão. Som, faíscas e número esperam a lâmina encostar; o dano já valeu no servidor.
    Dentro de um caminho, toda habilidade da espada tem gesto ou preparo próprio, diferente dos golpes comuns dele, e o golpe comum não o interrompe: pelo corpo se sabe o que a pessoa fez. Som, faíscas e tremor acompanham o peso de cada uma. Quem prepara uma habilidade segura a pose dela até soltar.
    Som acompanha o corpo, não a notícia do servidor: pisada toca quando o pé chega ao chão, a lâmina zune antes da pancada, a arma de longe soa quando solta. Golpe de espada que o corpo não deu não faz barulho. Som com arranque lento é adiantado para o ponto mais forte cair na hora.
14. Nada do cenário esconde a pessoa dela mesma: tronco e parede empurram a câmera, copa se abre entre as duas. Só as copas perto da câmera usam a folha que se abre (`M_copa_aberta`), para o bosque inteiro não pagar por isso.
15. A bancada do alquimista (`Alquimia`, `HudAlquimia`) segue a da forja: o cliente manda o que a mão fez (toques do pilão e da colher, tempo derramando, chama, frasco fechado) com o relógio dele, e mostra só o que se vê de fora: aspecto, textura, volume, cheiro. Temperatura e nota nunca chegam à tela durante a preparação; a nota só aparece quando o frasco está fechado. Gesto de toques só vai para o servidor depois de 0,7 s de pausa; ao sair no meio, a chama é apagada (o servidor continua contando o tempo e fogo esquecido queima o frasco), o que sobrou no ar se perde (o servidor recusaria gesto velho) e a bancada espera. O frasco só se fecha uma vez; o relógio da bancada para no limite da sessão. A tela dos lotes é da mesma janela: o que anda é do servidor e dos dias do mundo.
16. Habilidade sem gesto próprio cai no golpe comum da classe e fica igual ao ataque básico (era o que acontecia com o dardo do mago, a flecha certeira e a nota aguda). Toda habilidade de uso frequente tem o seu em `GestoDe` (`Figura.cpp`): o dardo é a palma que empurra o calor com o cajado em pé (`Brasa`), a flecha certeira é a corda segura até o rosto antes de soltar (`Mirar`), a nota aguda é o báculo que aponta e a mão na boca (`Nota`). Gesto que acerta entra no enum antes de `Aparar`. Os que não encostam em ninguém entram depois de `Consertar`: laço do caçador (`Lacar`, a mão livre lança rente ao chão), canto morno (`Acalmar`, a palma desce devagar), repique (`Repicar`, o báculo bate no chão), coro (`Coralizar`, os dois braços abrem e sobem) e chamar de volta (`Chamar`, a mão estendida baixa traz de volta ao peito). Conferidos com `estudos/ver_golpes.py` só quanto ao alcance do braço: o jeito de cada um só se vê no jogo.
17. O veio de ferro (`FVeio` em `Terras`, `Veio`/`NoVeio` em `ZonaTerras.cpp`): o cliente só mostra uma rocha com um brilho que diz o nível em palavra (seco apaga a luz, cheio acende mais) e manda um golpe com E; quanto resta e quando volta é do servidor e nunca chega à tela. Cada resposta traz a lista de veios e o desenho se refaz por ela. Sem modelo `veio_de_ferro` usa uma esfera achatada do motor. Sons do ofício (`Fonte/gerar_sons.py`, sempre no fim da lista para não mudar o sorteio dos outros): `picareta` e `pedaco` no veio (sem pedaço, a picareta sai mais abafada), `pilao` ao moer e `borbulha` ao despejar na bancada, `frasco` ao fechar o frasco. A janela dos lotes (`HudAlquimia`) lista também as peças de forja (campo `oficio` da receita), mostra o custo em ferro bruto e esconde o "preparar ao vivo", que para a forja é na bigorna.
18. A janela do comércio (`ZonaComercio.cpp`, `HudComercio.cpp`, aberta pelo botão da Guilda ou por "Pôr no leilão" em `HudArmas`) só mostra e pede: preço, prazo, teto, imposto e quem pode aceitar são do servidor; a tela só limita os botões ao que o servidor mandou (`piso`/`teto`, `proximo_lance`, `compre_ja`). Um pedido por vez (`bNoComercio`). O aviso da caixa (`chegou`, vindo em `/api/perfil`) é dito uma vez. Motivo: preço decidido na tela seria preço que se trapaceia.
19. `UFigura::ConferirAArma` roda a cada leitura do servidor e refaz o gesto se a lâmina está na mão com a espada guardada, ou na cintura com a espada sacada. Motivo: o servidor só bate com a espada sacada, e a tela mostrava a arma no lugar errado às vezes.
20. Padrão de toda janela e tela de ofício (`HudAviso.cpp`): pedido que o jogador faz de dentro de uma janela vai por `PedirComChave`, que conta `PedidosDaJanela`; enquanto houver pedido, `SobreAJanela` põe o véu com "Aguarde" e esvazia `Botoes`, então ninguém repete o clique. Motivo: sem sinal, quem joga achava que tinha falhado e apertava de novo. Janela nova não precisa de código para isso. Telas com estado próprio (forja, bancada do alquimista) têm um `bPedindo` e usam `EsperaDaBancada`.
21. Recusa do servidor feita de dentro de uma janela: a falha chama `MostrarErro`, que (com `bErroDeJanela`) manda para `AvisarNaJanela` e sai em caixa grande no meio da tela, com o motivo inteiro e o botão "Entendi", e fica até a pessoa dispensar. `FraseDaJanela` põe maiúscula e ponto, e troca "sem resposta" por "O servidor não respondeu a tempo...". Sucesso que a janela quer dizer chama `AvisarNaJanela(texto, false)`: faixa verde de 9 s. Nas telas de ofício, `AvisoDaBancada` mostra a recusa em caixa avermelhada; só texto terminado em "..." é espera, em azul. Se a janela fechou antes da resposta (a pessoa apertou E), a recusa não se perde: fica guardada (uma só, a mais nova, com `PainelDoAviso`) e sai na caixa quando aquele painel abrir de novo, e a linha solta diz "Pedido recusado. Abra a janela de novo..."; outro painel não mostra a caixa. Erro de fora de janela (combate, chat) continua na linha vermelha solta. Motivo: texto de 15 pt cinza no rodapé não era lido.

## Como acrescentar

- Gesto novo: nome em `EGolpe`, uma linha na mesma ordem em `Golpes` (`BonecoAnim.cpp`) e a habilidade em `GestoDe` (`Figura.cpp`). Veja antes de compilar com `python3 -m estudos.ver_golpes golpes.png`, que lê as poses do próprio C++.
- Constante exportada: uma por linha (o compilador da Microsoft recusa várias juntas).
- Variável local não repete nome de membro da classe.
- Som, ícone e modelo novos entram sozinhos pelo `montar_cena.py`; gere pelos scripts de `Fonte`.
- Compilar só acontece no PC do autor: diga sempre o que não foi visto rodando.

## O que falta

- A tela é desenhada direto no Canvas, o que não serve para VR. Ver a decisão 7 em [ARQUITETURA](../ARQUITETURA.md).
