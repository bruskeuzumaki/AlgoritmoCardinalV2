"""A história de Veldrava dentro do jogo: textos escritos por humanos, o Cardinal só escolhe quando aparecem.

Três camadas da verdade, cada uma mais rara que a anterior:
  - povo: o que todos repetem (e quase sempre está errado);
  - proibida: o que os livros escondidos contam;
  - juramentada: o que só os Juramentados sabem. Nunca explica: sugere.

A BATIDA é o tremor que antecede um Estouro da Dungeon. É um aviso honesto ao jogador e, ao mesmo tempo, a pista
principal do mistério central. Nenhum texto daqui tem números nem cita condições secretas.

A resposta do mistério NÃO está neste arquivo nem sai do servidor: fica com os designers. O desfecho segue aberto.
"""

from __future__ import annotations

MUNDO = "Veldrava"

# material -> (nome, texto). Cada texto deixa uma ponta solta; as palavras em velkar nunca são traduzidas aqui.
MATERIAIS: dict[str, tuple[str, str]] = {
    "pele_de_lobo": ("Pele de Caça",
                     "Os caçadores penduram uma na porta de casa. Perguntados por quê, respondem que o avô já fazia assim."),
    "presa_afiada": ("Presa Afiada",
                     "Gasta de um lado só, como a de um bicho que passou a vida roendo ferro."),
    "gordura_de_coelho": ("Gordura de Coelho",
                          "Branca e mole, cheira a erva pisada. A velha do poço diz que os coelhos do campo engordam nos cantos da antiga estrada, e não explica mais."),
    "fel_de_lobo": ("Fel de Lobo",
                    "Amargo de um jeito que fica na boca o dia todo. Um caçador jura que o lobo cuspia no lugar exato onde ele ia pisar."),
    "couro_da_loba": ("Couro da Loba",
                      "Veio com o nó. Ninguém o desfez, e a sua mão também não quis."),
    "lasca_da_lamina": ("Lasca da Lâmina",
                        "O fio ainda corta, depois de tanto tempo dentro de um bicho. Perto do cabo, o aço foi dobrado do jeito que se dobra na bigorna da vila."),
    "pedra_da_conta": ("Pedra da Conta",
                       "Redonda, lisa, com um risco para cada carga que passou por ele. O último risco ficou pela metade."),
    "cerda_de_ferro": ("Cerda de Ferro",
                       "Fria e dura, e puxa a faca para perto. Moída, deixa nas mãos um pó que cheira a bigorna de manhã cedo."),
    "ferro_bruto": ("Ferro Bruto",
                    "Pesado, escuro, com o gosto de chuva velha. Quem o carrega sente que ele esfria mais devagar do que devia."),
    "nucleo_de_ferro_selvagem": ("Núcleo de Ferro Selvagem",
                                 "Ferro que cresceu dentro de um javali. Os velhos dizem que o campo já foi pátio de ferreiro, "
                                 "e que a terra ainda se lembra."),
    "nucleo_de_minerio": ("Núcleo de Minério",
                          "Tem a marca de uma ferramenta. Alguém contou, pesou e guardou isto, e nunca voltou para buscar."),
    "nucleo_de_brasa": ("Núcleo de Brasa",
                        "Não esfria. Encostado ao ouvido, parece estalar no mesmo compasso do martelo da vila."),
    "nucleo_de_runa": ("Núcleo de Runa",
                       "Uma palavra gravada por mão paciente: DRAVA. Os estudiosos discutem se é um nome ou uma ordem."),
    "nucleo_do_abismo": ("Núcleo do Abismo",
                         "Quente por fora, gelado por dentro. Quem o parte ao meio encontra geada."),
    "lasca_do_silencio": ("Lasca do Silêncio",
                          "Bata nela com o que quiser. Ela não responde. Perto do ouvido, some até o barulho de quem segura."),
    "nucleo_primordial": ("Núcleo Primordial",
                          "Três letras no centro, quase apagadas: VEL. Na escuridão, elas acendem quando o chão treme."),
}

# o que a fundição faz do ferro bruto: não cai de bicho nenhum, por isso não está entre os materiais do bestiário
METAIS_FUNDIDOS: dict[str, tuple[str, str]] = {
    "ferro_refinado": ("Ferro Refinado",
                       "Saiu do fogo mais claro do que entrou. Quem o segura diz que ele faz o que a mão pede, e que isso nem sempre é bom."),
    "aco": ("Aço",
            "Canta quando cai no chão. Os ferreiros velhos o chamam pelo nome de uma palavra que ninguém na vila sabe mais traduzir."),
}

POVO = (
    "Na taverna, juram que o trovão debaixo da terra é só trovão preso.",
    "As mães de Veldrava ainda assustam as crianças com Velandro, o ladrão que quis roubar o fogo.",
    "Um ferreiro velho diz que os Artífices partiram para buscar ferro melhor, e que voltam qualquer dia.",
    "Dizem que forasteiro que acorda sem passado é bom presságio. Nunca houve tantos bons presságios na Guilda.",
    "Um mercador anão contou a história do mestre traído, e um elfo riu: na terra dele, quem caiu foi uma estrela.",
    "Os gnomos têm uma cantiga sobre um inventor que se trancou do lado de fora. Ninguém acha graça, só eles.",
    "O bêbado da taverna jura que o avô riscava os dias na parede. No fim de um ano, o velho se vestiu bem, saiu e não disse para onde.",
    "Um caçador levantou um estranho caído na estrada e seguiu viagem. Conta que, na volta, alguém parado na beira tirou o elmo para ele.",
    "Os carregadores dizem que quem volta da estrada com a carroça inteira nunca volta sozinho. Há quem escute, e quem escuta não é da Guilda.",
    "Há uma capela sem porta a sudoeste da vila. Quem entra armado só acha pó. Ninguém explica por que a deixaram aberta.",
    "Entre os Rauven, ninguém dorme quando o chão treme. Eles ficam em pé, escutando, como quem deve respeito.",
)
PROIBIDA = (
    "Queimaram um livro na praça da vila. Quem viu de perto jura que a última página falava de um rei, e não de um ladrão.",
    "Um escriba bêbado repetia que não se corta o pé de um ladrão. Corta-se a mão. No dia seguinte, ninguém mais o viu.",
    "Acharam um mapa antigo com o nome do mundo escrito errado: Aldrava. O cartógrafo da Ordem o comprou e o trancou.",
    "Numa parede das Ruínas contaram as cadeiras dos Artífices. Falta gente na história que nos ensinaram.",
    "A Seita das Cinzas reza virada para o chão. Um acólito explicou: é educado responder a quem chama.",
)
JURAMENTADA = (
    "Alguém ouviu, dentro de um sonho: \"Não partimos. Ficamos. Ficar foi o pior.\"",
    "Uma voz sem dono, na estrada vazia: \"Não é para entrar que ele bate.\"",
    "Escrito na geada de uma janela, por dentro: \"Ele está cansado.\"",
)

BATIDA = (
    "A terra treme perto de {lugar}. Não parece trovão: é compassado demais.",
    "Os copos dançaram nas mesas da vila. Quem mora perto de {lugar} diz que o som veio de baixo, como ferro em ferro.",
    "Os cães calaram todos juntos, e então veio a batida. Depois dela, só se ouviam os rugidos de {lugar}.",
)

# --- a Mestra da Guilda: prática, curiosa e mais atenta ao chão do que admite --------------------------------
MESTRA_PRIMEIRA = ("Acordou na estrada, sem passado e com a espada na mão? Entre na fila. Comece pelos coelhos: o campo é "
                   "gentil com quem chega devagar.")
MESTRA_PRONTO = (
    "Voltou inteiro, e com o serviço feito. Há quem só consiga uma das duas coisas.",
    "Feito? Então a estrada dorme melhor hoje. Pegue o que é seu.",
)
MESTRA_CHEIA = "Essa mochila está pesando. Deixe comigo, que eu sei quem paga por isso e não pergunta para quê."
MESTRA_REFAZ = "\"Feche os olhos e solte os ombros. O que o corpo aprendeu, ele desaprende. Agora comece de novo, do seu jeito.\""      # os pontos de atributo voltam
MESTRA_DIAS = (
    "O quadro muda todo dia. O que as pessoas pedem diz mais sobre o medo delas do que sobre os lobos.",
    "Se ouvir o chão bater, não corra. Conte as pancadas e venha me dizer. Estou fazendo uma lista.",
    "Um javali com ferro por dentro. Vinte anos neste balcão e ainda me pergunto o que esse campo andou comendo.",
    "Há coisa escrita por aí, em pedra e em viga velha. Os estudiosos passam reto, procurando livro.",
    "O ferreiro velho deixou a oficina aberta. Use. Bigorna parada também enferruja.",
    "Já reparou que as ruínas são quentes? No inverno, a neve derrete em volta delas. Ninguém gosta de falar disso.",
    "Todo povo tem a sua história para o trovão de baixo da terra. O estranho é que, em todas, alguém está do lado de fora.",
    "Cuidado com quem reza olhando para o chão. Não por mal: é que às vezes eles parecem ouvir resposta.",
    "Um elfo me corrigiu: não é ladrão, é estrela. Um anão corrigiu o elfo. Servi uma rodada e saí de perto.",
    "Se for às ruínas, leia o que está no alto do arco. Se entender, finja que não entendeu até chegar aqui.",
)

# --- a tela da oficina: aqui se explica, não se faz mistério (o autor, 31/12/2026: "alguns textos não estão condizentes") ----
OFICINA = {      # receita: (o que é, onde a forma costuma dar errado)
    "faca": ("Gasta metade do metal. Ajuda menos que a espada.", "Bata leve perto do fim: metal tirado não volta."),
    "espada_curta": ("Mais forte que a faca, e gasta o dobro do metal.", "É longa: confira a espessura de ponta a ponta antes do banho."),
    "cajado": ("A arma do Mago. Você forja a ponteira, grossa no meio.", "Não afine o meio: metal tirado não volta."),
    "arco": ("A arma do Caçador. Você forja as duas lâminas do arco.", "As duas pontas têm de ficar finas e iguais."),
    "sino": ("A arma da Sacerdotisa. A boca é larga e a borda é fina.", "Um lado fica grosso e o outro fino: siga a marca de cada trecho."),
    "ferradura": ("Não é arma. Boa para treinar o martelo e para as encomendas.", "Não bata no ferro frio: volte ao fogo antes que a cor apague."),
}
OFICINA_METAL = {"ferro_bruto": ("Ferro bruto", "O mais fácil de achar, e o mais fraco."), "ferro_refinado": ("Ferro refinado", "Mais forte que o ferro bruto."), "aco": ("Aço", "O mais forte.")}
# os conselhos valem pela conta da forja (testes/test_oficina.py os confere): o ferro pede água e já sai no ponto; o aço pede óleo e reaquecimento
OFICINA_SEM_BANHO = "Não mergulhe esta peça: deixe esfriar devagar (N)."
OFICINA_BANHO = {"ferro_bruto": "Mergulhe na água (C). No óleo, este ferro fica mole.", "ferro_refinado": "Mergulhe na água (C). No óleo, este ferro fica mole.",
                 "aco": "Mergulhe no óleo (X). Na água, o aço pode trincar."}
OFICINA_COR = {"faca": "palha", "espada_curta": "púrpura", "cajado": "azul-claro", "arco": "azul"}
OFICINA_REAQUECER = "Agora ela está dura e quebradiça. Segure R e solte na cor {cor}."
OFICINA_NO_PONTO = "Ela já está no ponto: não reaqueça. Lixe de um lado ao outro, e Enter termina."
OFICINA_DE_OUTRO = "Você não pode equipar esta arma. Forje-a para dar a alguém do seu grupo, vender no leilão ou cumprir uma encomenda."
OFICINA_DE_QUEM = {"espada": "Guerreiro e Guardião do aço", "cajado": "Mago", "arco": "Caçador", "sino": "Sacerdotisa"}
OFICINA_DE_NINGUEM = "Toda classe pode fazer. Não se equipa: serve para treinar a mão e cumprir encomendas."
OFICINA_VEREDITO = {"sim": "Melhor que a sua, mesmo se sair mal.", "talvez": "Só fica melhor que a sua se sair boa.", "igual": "Quase igual à sua.", "nao": "A sua já é melhor."}
# De onde vem o dano de uma arma, linha a linha, na ficha dela. É explicação, e não história: por isso diz nota e raridade
DANO_VEM = {"estrada": "A arma da estrada já daria", "metal": "O metal: {metal}", "sua_mao": "A sua mão na forja: nota {nota}", "outra_mao": "A mão de quem forjou: nota {nota}",
            "raridade": "A raridade: {raridade}", "desgaste": "O desgaste da arma"}
ARMA_COMUM = {"espada": "Espada comum", "cajado": "Cajado comum", "arco": "Arco comum", "sino": "Sino comum"}

# --- o que fica no ar quando a peça sai da bigorna -----------------------------------------------------------
FORJA_TRINCOU = (
    "O ferro estalou e calou. Os velhos guardam os cacos num balde: dizem que metal que grita merece descanso.",
    "Rachou. O ferreiro velho perdeu a conta das dele, e era por isso que acertava.",
)
FORJA_SIMPLES = (
    "Uma peça honesta. Vai servir a alguém que não sabe o seu nome.",
    "A bigorna guarda um pouco de cada golpe. A sua já começou a ficar conhecida.",
)
FORJA_BOA = (
    "Você pousa o martelo, e a bigorna soa mais uma vez. Sozinha.",
    "O último golpe some no ar. Um instante depois, bem longe, debaixo de tudo, alguém repete o compasso.",
    "A brasa se curva na direção da peça, como quem se aproxima para ver melhor.",
)


def fala_da_mestra(dia: int, novato: bool, pronto: bool, itens: int, do_fundo: bool = False, risca_solto: bool = True) -> str:
    """O que ela diz hoje. Depende só do dia e da situação: abrir o painel de novo não troca a frase. `do_fundo`: a pessoa volta com a notícia do martelo."""
    if do_fundo:
        return MESTRA_E_O_MARTELO + (" " + MESTRA_E_O_CHAO if risca_solto else "")
    if pronto:
        return MESTRA_PRONTO[dia % len(MESTRA_PRONTO)]
    if novato:
        return MESTRA_PRIMEIRA
    if itens >= 12:
        return MESTRA_CHEIA
    return MESTRA_DIAS[dia % len(MESTRA_DIAS)]


def eco_da_forja(nota: float, trincou: bool, qual: int) -> tuple[str, bool]:
    """(frase, se alguém respondeu à martelada). A resposta só vem para trabalho bem feito."""
    frases = FORJA_TRINCOU if trincou else FORJA_BOA if nota >= 70 else FORJA_SIMPLES
    i = qual % len(frases)
    return frases[i], frases is FORJA_BOA and i < 2


# Nome de lâmina: cada número de nascença dá sempre o mesmo.
LAMINA_COISA = ("Vigília", "Geada", "Promessa", "Cinza", "Lembrança", "Estiagem", "Travessia", "Madrugada", "Teimosia", "Colheita",
                "Saudade", "Tempestade", "Espera", "Fagulha", "Maré", "Herança", "Penumbra", "Coragem", "Centelha", "Despedida")
LAMINA_DE = ("do Primeiro Frio", "da Estrada Velha", "dos Que Ficaram", "da Última Brasa", "do Campo Aberto", "da Torre Calada",
             "de Quem Volta", "do Sino Rachado", "da Casa Vazia", "dos Dias Compridos", "do Ferreiro sem Nome", "da Chuva Parada",
             "de Ninguém", "do Outro Lado", "da Pedra Morna", "dos Lobos", "do Fim da Tarde", "da Mão Firme", "do Poço Fundo", "da Noite Curta")
MASMORRA_VENCIDA = ("O capataz desabou, e o depósito inteiro ficou quieto. Pela primeira vez em muito tempo, ninguém carrega nada.",
                    "Pedra sobre pedra, ele parou. Lá no fundo, longe, o martelo errou um compasso.")
MASMORRA_EM_PAZ = ("O capataz ergue a cabeça, escuta, e pousa no chão o que carregava. Um por um, os outros fazem o mesmo. Ele inclina "
                   "o corpo enorme para você, como quem bate o ponto, e não se mexe mais.")
NOTICIA_VENCIDA = "Aventureiros voltaram do depósito de minério cobertos de pó: o Rei Golem caiu."
NOTICIA_EM_PAZ = "O barulho no depósito de minério parou. Quem desceu para olhar diz que o Rei Golem está sentado, e parece dormir."

# --- o Cavaleiro da Dívida: fala pouco, e sempre como quem presta contas ---------------------------------------
CAVALEIRO_OFERTA = ("Ele já estava ali, ajoelhado, sem elmo, com a nuca à mostra. \"Um golpe\", diz. \"Do tamanho que quiser. Eu não me "
                    "defendo. Daqui a um ano, devolvo igual.\"")
CAVALEIRO_RECUSA = "Quando você olha para trás, a capela está vazia. No pó, duas marcas de joelho, muito antigas e muito fundas."
CAVALEIRO_GOLPE = ("A lâmina desce. Ele não geme, não cai. Passa a mão na nuca, olha o sangue como quem confere um recibo, e se levanta. "
                   "\"Anotado. Até o dia.\"")
CAVALEIRO_VISTO = "Há alguém parado ao longe, olhando para você. Quando um pássaro passa entre os dois, o lugar está vazio."
CAVALEIRO_DIA = "O sino de uma capela que não tem sino. Hoje faz um ano. Ele está esperando."
CAVALEIRO_FUGIU = "\"Você não veio\", diz uma voz às suas costas. Não há raiva nela. \"Então eu vim.\""
CAVALEIRO_DUELO = "Ele assente, quase triste, e ergue a espada. \"Assim também se paga.\""
CAVALEIRO_ERGUEU = "Você se levanta antes da hora. A espada dele para no ar. \"Entendo\", diz. \"Quase todos se levantam.\""
CAVALEIRO_PAZ = ("A lâmina desce e para na sua pele. Ele espera, e você não se mexe. Então a espada cai no chão, e a mão que a segurava "
                 "treme. \"Ninguém tinha voltado para pagar\", ele diz. \"Eu não sabia o que viria depois.\"")
CAVALEIRO_VENCIDO = ("Ele cai de joelhos, no mesmo lugar em que você o encontrou. \"Pago\", diz, e parece cansado. \"Mas não era isso que "
                     "eu esperava de você.\" No instante seguinte, só há pó.")
CAVALEIRO_COBROU = "O golpe chega, do tamanho exato do seu. \"Estamos quites\", ele diz, e o passo dele se afasta sem pressa."
CAVALEIRO_PRIMEIRA = ("Ele deixa a espada com você e sai pela abertura, devagar, como quem desaprendeu a andar sem peso. Muito embaixo, "
                      "alguma coisa que estava presa se solta, e o chão inteiro estremece.")
CAVALEIRO_ECO = ("Você pisca, e a capela está vazia há muito tempo. Alguém já esteve aqui antes de você e pagou de verdade. O que você "
                 "viveu foi a lembrança, e ela também pesa.")
NOTICIA_DIVIDA = ("A capela sem porta amanheceu com uma espada a menos. De repente, por toda Veldrava, palavra dada pesa. E, lá embaixo, "
                  "a batida ficou mais perto.")
ESPADA_DO_CAVALEIRO = "Devolvida com Juros"
LEMBRANCA_DO_CAVALEIRO = "Lembrança da Dívida"
TEXTO_DA_ESPADA = ("Ele a carregou por mais anos do que se contam, e há um risco no aço para cada dia de espera. O último ainda brilha. "
                   "Só existe esta.")
TEXTO_DA_LEMBRANCA = "Pesa menos do que deveria. Às vezes, contra a luz, dá para ver a mão que a segurava antes."
PALAVRA_DADA = "Vocês deram a palavra. Enquanto ela valer, um levanta o outro na metade do tempo."
PALAVRA_QUEBRADA = "A palavra entre vocês se quebrou. O frio dela fica na mão por um bom tempo."

COMPLEMENTO_NOME = {"couro_da_loba": "Couro da Loba", "lasca_da_lamina": "Lasca da Lâmina", "pedra_da_conta": "Pedra da Conta"}
COMPLEMENTO_FAZ = {"couro_da_loba": "Nas quedas, a arma se gasta só a metade.",
                   "lasca_da_lamina": "Escape de um golpe pesado com o Passo para o Lado, e o seu próximo golpe bate mais forte.",
                   "pedra_da_conta": "Uma vez por luta, um golpe que empurra não tira você do lugar nem interrompe a sua habilidade."}

# O Risca-Chão (risca_chao.py). Textos aprovados pelo autor em 01/01/2027
RISCA_PERIGO = "Lugar perigoso. O que vive aqui é muito mais forte que você."
RISCA_VISTO = "O que se mexe lá no fundo não é pedra. Quando ele se vira, a luz bate numa lâmina quebrada. O lombo cresceu em volta dela."
RISCA_LICAO = "Não fuja do fogo no chão. Corra para ele e atravesse a linha."
RISCA_CRAVOU = "A lâmina cravou no chão. Bata agora!"
RISCA_PARTIU = "Ele levanta a cabeça, escuta alguma coisa que você não ouve, e vai embora riscando o chão."
RISCA_ACORDOU = "Você acorda na vila com terra na boca. No ombro ficou um risco fino e reto, que não sangra. Quando o chão bate, ele lateja."
RISCA_VENCIDO = "Ele não cai de uma vez. Dobra as patas devagar, como quem enfim acha onde se deitar. A lâmina se solta sozinha."
RISCA_SABE, RISCA_FALTA = "Esta lâmina saiu da oficina do ferreiro velho.", "Quem a cravou nele?"
NOTICIA_RISCA_CAIU = "O chão amanheceu sem risco novo. Dizem que alguém tirou o ferro das costas do Risca-Chão."
RISCO_ANTIGO = "O mato já cobre os riscos mais velhos. Os javalis voltaram a passar desta linha, um pouco desconfiados."
MARCA_DO_RISCO = {"nome": "Marca do Risco", "da": "Os javalis comuns não começam mais briga com você.",
                  "tira": "O Risca-Chão reconhece você de longe, e o golpe dele mata desde o primeiro.",
                  "sai": "Com um unguento da Mestra, de gordura de coelho e fel de lobo. Ou quando ele cair."}
MESTRA_E_O_RISCA = "Esse trabalho eu não ofereço. Quem volta de lá volta contando a mesma coisa: o fogo no chão chega antes dele."
MESTRA_E_O_RISCA_CAIDO = "Risquei o nome dele do livro. Foi o único risco que me deu gosto fazer."
MESTRA_TIRA_A_MARCA = "Arde. E depois você volta a ser só mais um, para ele e para os outros."
INFORMANTE_E_O_RISCA = "Correram dele, todos, e todos em linha reta. Só um voltou inteiro, e esse tem vergonha de contar. Diz que tropeçou para o lado errado."
INFORMANTE_OUVIU_O_RISCA = "Hoje ouvi ferro riscando o chão {onde}."
INFORMANTE_E_O_RISCA_CAIDO = "Parou de riscar. Eu ainda acordo na hora em que ele passava."
CARAVANA_E_O_RISCA = ("\"Meu pai dizia que javali velho larga o bando para morrer. Esse largou e não morreu. Tem ferro nas costas, e não é ferro de javali. "
                      "Ferro de javali não tem cabo.\"")
CARAVANA_OUVIU_O_RISCA = "\"Ouviram? Ferro riscando o chão, {onde}. Hoje a gente passa falando baixo.\""
REI_DEIXOU_A_PEDRA = "Onde ele parou ficou uma pedra redonda, riscada. Cabe na sua mão."
LAMINA_PALAVRA = "Uma palavra apareceu na sua arma. Você não a gravou."


def nome_da_arma(nascenca: int, titulo: str) -> str:
    """O cajado, o arco e o sino têm nome de batismo da mesma lista das lâminas: "Sino da Casa Vazia"."""
    return f"{titulo} {LAMINA_DE[nascenca // len(LAMINA_COISA) % len(LAMINA_DE)]}"


def nome_da_lamina(nascenca: int) -> str:
    return f"{LAMINA_COISA[nascenca % len(LAMINA_COISA)]} {LAMINA_DE[nascenca // len(LAMINA_COISA) % len(LAMINA_DE)]}"


def e_batida(texto: str) -> bool:
    """Este rumor é a Batida? (o cliente faz o chão tremer junto)"""
    # o "de" antes do lugar pode ter virado "do", "da", "dos" ou "das"
    return any(all(p.removesuffix("de ") in texto for p in b.split("{lugar}")) for b in BATIDA)


# (camada, frases, um dia em cada quantos, em média). Raro de propósito: a pista só vale se não for cantilena.
CAMADAS = (("juramentada", JURAMENTADA, 400), ("proibida", PROIBIDA, 60), ("povo", POVO, 12))


def descrever(material: str) -> dict[str, str]:
    nome, texto = {**MATERIAIS, **METAIS_FUNDIDOS}.get(material, (material.replace("_", " ").capitalize(), ""))
    return {"nome": nome, "texto": texto}


# onde se acha o que um ofício pede, dito em duas palavras embaixo do espaço
ONDE_SE_ACHA = {"gordura_de_coelho": "dos coelhos", "fel_de_lobo": "dos lobos", "cerda_de_ferro": "dos javalis", "ferro_bruto": "do veio e dos javalis"}
# para que serve, na ficha da bolsa: quem vende precisa saber antes do que abre mão
SERVE_PARA = {**dict.fromkeys(("gordura_de_coelho", "fel_de_lobo", "cerda_de_ferro"), "Serve na alquimia: Óleo de Lâmina."),
              "ferro_bruto": "Serve na forja, e vira ferro refinado na Fundição.", "ferro_refinado": "Serve na forja, e vira aço na Fundição.", "aco": "Serve na forja."}
# o nível de maestria de uma receita. Nunca diz quantos níveis há, nem o nome do seguinte (o autor, 01/01/2027)
MAESTRIA_NENHUMA = "Faça a primeira para começar a sua maestria."
MAESTRIA_SEGUE = "Material melhor e mais prática levam a peças melhores."
LOTE_FECHADO = "O lote abre depois que você fizer a primeira."
# o que vai embaixo do nome de uma criatura que não é como as outras
LEGENDA = {"rara": "Criatura rara", "nomeada": "Criatura nomeada", "elite": "Elite", "chefe": "Chefe", "forte": "Muito mais forte que você"}


# --- a caravana da estrada --------------------------------------------------------------------------
CARAVANA_PARTE = ("\"Rédea curta e olho no mato. Quem quiser companhia, é só andar do lado.\"",
                  "\"Vamos indo. Se ouvirem uivo, finjam que não ouviram. Se vierem dois uivos, corram.\"",
                  "\"Carga amarrada, pão no bolso. A estrada é comprida para quem vai calado.\"")
CARAVANA_CONVERSA = (
    "\"Sabe por que o Pouso tem três chaminés? Eram três irmãos, e nenhum queria acender o fogo do outro. Hoje é um fogo só. Ninguém conta como acabou a briga.\"",
    "\"O vigia da torre era cego, sim. Puseram ele lá de propósito. Dizem que quem vigia o que vem de baixo não precisa dos olhos.\"",
    "\"A pedreira parou num dia de semana, no meio da manhã. O bloco ainda está na corda. Meu avô jurava que eles ouviram alguém pedir silêncio.\"",
    "\"Não bebo do Olho d'Água. A água é boa. É que, quando o chão bate, ela treme antes.\"",
    "\"Naquele bosque as árvores crescem em roda, de costas para fora. Feito mãe com criança no meio.\"",
    "\"No Cinzal não houve incêndio. Pergunte a qualquer um. A cinza já estava lá quando plantaram.\"",
    "\"As fornalhas da estrada? Ninguém construiu. Quer dizer, alguém construiu. Mas ninguém se lembra de ter construído.\"",
    "\"Meu pai fazia este caminho e contava as batidas. Um dia me disse que elas estavam mais perto uma da outra. Depois não quis mais contar.\"",
    "\"Forasteiro, é? Vocês acordam sempre no mesmo trecho da estrada. Nunca achou estranho? Eu acho. Mas são boa gente.\"",
    "\"Ferro bom vem de baixo, e ferro muito bom não devia ter vindo. A gente carrega assim mesmo. Boca para alimentar não pergunta.\"",
)
CARAVANA_ATAQUE = ("\"Lobos! Cortem o caminho deles para a carroça!\"", "\"No mato, dos dois lados! Não deixem chegar na carga!\"")
CARAVANA_SALVA = ("\"Foram embora. Amarrem isso de novo, e vamos, antes que contem para os primos.\"", "\"Ainda tenho os dedos todos. Estou devendo uma a vocês.\"")
CARAVANA_PERDEU = ("\"Levaram tudo. Larguem, larguem! Saco se costura. A gente, não.\"", "\"Era o ferro do mês. Paciência. A carroça ainda roda, e amanhã tem estrada de novo.\"")
CARAVANA_CHEGOU = ("\"Chegamos. Parece pouco, dito assim. Quem faz a estrada sabe.\"", "\"Inteiros, e com carga! Isso merece sopa.\"")
NOTICIA_CARAVANA_FERRO = "A caravana do Pouso chegou à vila, e chegou acompanhada. Descarregaram o ferro antes de dar bom-dia."
NOTICIA_CARAVANA_PERDIDA = "A caravana do Pouso chegou à vila de carroça vazia. Ninguém ia com ela."

# O que se conta quando um campo de caça muda de verdade: (piorou ou minguou, endureceu ou encheu)
_CAMPO_MUDOU = {
    "dificuldade": (("Os bichos de {lugar} andam de barriga cheia. Os caçadores dizem que dá para voltar inteiro.",
                     "Dizem que {lugar} amansou. Ninguém sabe por quê, e quem vive da caça prefere não perguntar."),
                    ("Quem voltou de {lugar} voltou mancando, e com a bolsa mais pesada. O bicho de lá aprendeu a morder.",
                     "Os velhos da vila mandam ir acompanhado a {lugar}. Os de lá acordaram de mau humor.")),
    "criaturas": (("O rastro em {lugar} está mais ralo. Alguma coisa os fez mudar de caminho.",),
                  ("Há rastro novo em {lugar}, e mais de um. Vieram de longe, e parecem ter vindo para ficar.",
                   "Contam que {lugar} amanheceu com mais olhos no mato do que na véspera."))}


def campo_mudou(oque: str, para_mais: bool, lugar: str) -> str:
    falas = _CAMPO_MUDOU[oque][1 if para_mais else 0]
    return falas[sum(map(ord, lugar)) % len(falas)].replace("{lugar}", lugar)


# O casebre da encruzilhada: uma entrada só, e cada um encontra do outro lado a sua própria casa
CASEBRE_A_VENDA = ("A Guilda vende a chave desta casa. Dizem que todo mundo entra por aqui, e que ninguém nunca encontrou "
                   "ninguém lá dentro. A Mestra não explica. Ela só pergunta se você quer a chave.")
CASEBRE_COMPRADO = "A chave é velha e o ferro está morno. Lá dentro há uma cama, um baú e uma lareira que já estava acesa."
CASEBRE_ATRASADO = "Alguém pendurou um bilhete na sua maçaneta: \"O telhado não se conserta sozinho.\" O baú emperrou para receber. Para devolver, não."
CASEBRE_NOTAS = (
    "Alguém deixou pão na soleira. Ainda está quente.",
    "A cama está feita. Você não se lembra de tê-la feito.",
    "Na poeira da mesa há um desenho de martelo. É pequeno, como se fosse de criança.",
    "A lareira queima sem lenha. Queima baixo, como quem não quer incomodar.",
    "Há um par de botas junto da entrada. Não são suas, e amanhã talvez não estejam mais.",
    "Encoste o ouvido no chão. Não, melhor não.",
    "A chuva de ontem entrou pelo telhado e parou no ar antes da cama. O assoalho está seco.",
    "Alguém riscou dias na viga, um por um, e perdeu a conta. A letra é parecida com a sua.",
    "O baú está um dedo mais perto da parede do que você o deixou.",
    "Tudo quieto. É a primeira vez em muito tempo que quieto parece bom.")
BOLSA_CHEIA = "A bolsa não fecha mais. O que você acaba de achar ficou no chão, para os corvos."
BOLSA_TROCOU = "A bolsa não fecha mais. {saiu} ficou no chão para dar lugar a {entrou}."
BOLSA_QUASE = "A bolsa está quase cheia. A Mestra da Guilda, na vila, compra o que você não quer levar."
LAMINA_GASTA = {"inteira": "Está como no dia em que nasceu.", "marcada": "Há marcas miúdas nela. Ainda sabe o que faz.",
                "gasta": "Ela cansou. Ainda serve, mas reclama.", "cega": "Quase não serve mais de arma. Ainda é sua, e ainda dá para salvar."}
LAMINA_CAIU = "{nome} bateu na pedra quando você caiu. A arma sentiu."
CONSERTO_DA_SUA_MAO = "A mão que a fez conhece cada defeito dela. Ficou inteira."
CONSERTO_DE_OUTRA_MAO = "Você faz o que pode. Quem a forjou sabia alguma coisa que a sua mão ainda não sabe."


# --- Ória, a que escuta: mora ao lado do poço do Pouso e troca o que ouve por moeda. Do poço ela não fala ----------
INFORMANTE_NOME = "Ória, a que escuta"
INFORMANTE_PRIMEIRA = ("Chegue mais perto, que eu não grito. Eu compro o que você viu e vendo o que os outros viram. O que ninguém confirmou "
                       "eu vendo barato, e aviso que é conversa. Mentira eu não vendo. Vendo só o que me contaram.")
INFORMANTE_DIAS = (
    "Todo mundo acha que segredo é o que não se conta. Segredo é o que se conta e ninguém acredita.",
    "Um homem me vendeu a mesma estrada duas vezes. Na segunda, ela ia para outro lado. Paguei as duas.",
    "Os vigias olham para fora. Alguém devia olhar para os vigias. Mas disso eu não vivo.",
    "Se lhe disserem que viram tudo, compre barato. Se disserem que não viram nada, pague bem.",
    "Escolhi este lugar por causa do poço. Água parada carrega voz de muito longe.",
    "Tem gente que volta da estrada com a bolsa cheia e tem gente que volta com a cara branca. Eu pago mais pelos segundos.",
    "A Mestra da vila faz lista das batidas. Eu também. Um dia vamos comparar, e nenhuma das duas vai dormir.",
)
INFORMANTE_FUNDO = (
    "Hoje não cheguei perto do poço. Ele estava contando, e eu não quis saber até quanto.",
    "Há um caminho para baixo, neste Andar. Não me pergunte onde. Pergunte por que ninguém que o procura volta com pressa.",
    "Ontem à noite joguei uma pedra no poço. Alguém a devolveu, com cuidado, na beirada.",
)
INFORMANTE_NOVIDADE = ("{nome}? Ninguém tinha me contado isso ainda. Sente-se. Comece do começo, e não enfeite.",
                       "Espere. {nome}. Você esteve lá, com os próprios pés? Então deixa de ser conversa. Isto é seu.")
INFORMANTE_JA_SABIA = ("{nome}. Já me falaram, mas a sua versão tem menos medo. Vale alguma coisa.",
                       "Bate com o que os outros viram. A cada um que volta, {nome} é menos conversa.")
INFORMANTE_CONFIRMOU = "Lembra do que lhe vendi barato? Era verdade. {nome}. Voltou gente de lá. Corrigi a sua marca, e esta é por minha conta."
INFORMANTE_MENTIRA = "Lembra do que lhe vendi barato? O lugar existe, o lado é que era outro. {nome}. Refiz a sua marca. Boato é assim, e eu avisei."
INFORMANTE_PEDRA = ("Letra gravada? Não, não me mostre. Diga baixo. Hm. Isso eu não compro, e não vendo. Mas volte se achar mais. "
                    "E não leia em voz alta perto do poço.")
INFORMANTE_PEDRAS = ("São todas do mesmo punho, não são? Você reparou. Os estudiosos não repararam. Ninguém grava a mesma coisa em tantos "
                     "lugares se espera que alguém leia. Grava assim quem tem medo de esquecer.")
INFORMANTE_CARAVANA = ("A caravana desceu inteira. Teve companhia. Faz diferença, e eles sabem.", "A caravana perdeu a carga na estrada, e ninguém ia com ela. Na vila vai faltar ferro, e vão dizer que foi azar.")


# --- o Guardião do primeiro Andar e a pedreira ----------------------------------------------------------------
GUARDIAO_NOME = "O Que Pediu Silêncio"
GUARDIAO_ACORDA = ("Ele não abre os olhos. Vira a cabeça. Foi você.",
                   "\"De novo.\" A voz vem de todas as paredes, e é quase um pedido.",
                   "Ele não se vira quando você corre. Vira quando você para.")
GUARDIAO_FASES = ("Ele cai sobre um joelho e põe um dedo diante da boca. \"Por favor.\" As paredes repetem, e repetem o que você fez também.",
                  "Ele leva as mãos à cabeça e puxa. O que cai no chão não faz som nenhum. Agora é ele quem grita, e não ouve.")
GUARDIAO_BATIDA = "O chão prende o fôlego. Ele também."
GUARDIAO_PEDE = ("\"Silêncio.\"", "\"Escutem. Só um instante. Escutem.\"", "\"Parem. Ele está tentando falar.\"")
GUARDIAO_GRITO = "Ele enche o peito. A poeira corre para dentro dele. Ponha pedra no meio."
GUARDIAO_PESO = "Ele bate na parede, e o teto responde. As pedras descem devagar, como se ainda desse tempo de alguém segurar."
GUARDIAO_CALA = ("Ele abaixa as mãos.", "Ele inclina a cabeça, como quem escuta uma coisa que esperava há muito tempo.", "\"Assim\", ele diz, tão baixo que podia ser a pedra.")
GUARDIAO_RECOLHE = "Ele ergue as pedras, uma por uma, sem bater uma na outra. O silêncio volta, e onde ele toca as feridas se fecham. Está inteiro de novo."
GUARDIAO_DE_OUTROS = "Ele para no meio do gesto e se desfaz em pó, sem um ruído. Em outro lugar deste mesmo salão, alguém terminou o que vocês começaram."
GUARDIAO_CAIU = ("Ele cai devagar, como se ainda quisesse não fazer barulho. A passagem se abre atrás dele. Você espera o silêncio. Não vem. "
                 "A batida lá de baixo está mais alta do que nunca, e agora não há mais ninguém pedindo que ela pare.")
GUARDIAO_EM_PAZ = ("Ele se senta. Passa a mão pela parede, e a parede se abre sem um ruído. \"Ouviram?\", pergunta. \"Não é raiva. Nunca foi raiva.\" "
                   "Depois encosta a cabeça na pedra, e pela primeira vez parece descansar.")
GUARDIAO_ECO = "O salão se lembra. Por um instante tudo aconteceu de novo, e de novo ninguém lá embaixo respondeu."
NOTICIA_GUARDIAO_CAIU = "O Que Pediu Silêncio caiu. O caminho para baixo está aberto, e ninguém na pedreira consegue dormir com o barulho."
NOTICIA_GUARDIAO_PAZ = "O caminho para baixo está aberto, e não houve luta. Quem subiu de lá fala baixo, e pede que os outros falem baixo também."
NOTICIA_BLOCO_SUBIU = "Na Pedreira Calada, o bloco subiu. Levou a manhã inteira. Embaixo havia uma escada, e ninguém quis ser o primeiro."
NOTICIA_FASE = ("Quem volta do fundo da pedreira conta que ele se ajoelhou. Não sabem dizer se foi dor.",
                "Lá no fundo, alguma coisa gritou. Ouviram na vila. Os cães foram os primeiros a se esconder.")
PEDREIRA_PARADA = ("O bloco está na corda desde aquela manhã. A corrente apodreceu elo por elo, e ninguém veio trocar. Por baixo dele passa um ar morno, "
                   "e quem fica muito tempo perto acaba falando baixo sem perceber.")
PEDREIRA_PRONTA = "Está tudo aqui: a corrente, o ferro, e gente que sabe voltar. Ninguém puxa. Ainda não. O que há embaixo não está pronto para ser visto."
PEDREIRA_ABERTA = "O bloco balança lá no alto. Embaixo, degraus gastos no meio, como se muita gente tivesse descido. Não há marcas de quem subiu."
PEDREIRA_DEPOIS = "Na pedra do bloco, alguém abriu espaço para nomes. A escada continua lá. Dizem que o salão se lembra, e que dá para descer até a lembrança."
PEDREIRA_ELO = ("O elo entra na corrente com um estalo. Você pede desculpa, sem saber a quem.", "Mais um elo. A corrente já encosta no chão.")


# --- a jornada do primeiro Andar: (título, o que fazer, o que se diz quando está feito), na ordem de jornada.PASSOS ---------
JORNADA = (
    ("Você acordou na estrada",
     "Sem passado, e com uma espada que não se lembra de ter comprado. Há uma mulher atrás de um balcão, ali na vila, que já viu muitos assim. Fale com ela.",
     "Ela anota o seu nome antes de perguntar. Então o chão bate, e ali perto uma porta de pedra treme no batente. \"O ferreiro velho desceu por ela\", diz a Mestra. \"Disse que voltava para o jantar. O prato esfriou faz tempo.\""),
    ("O primeiro sangue",
     "A Mestra quer saber se a espada é enfeite. Na Baixada Mansa, ao norte da vila, os coelhos têm chifre e pouca paciência. Traga alguns.",
     "Sua mão sabia o que fazer antes de você. Isso devia assustar mais."),
    ("O que vale uma pele",
     "Aqui tudo serve para alguém. Leve à Mestra o que você tirou do campo, e descubra quanto vale uma manhã de trabalho.",
     "Moeda de ferro, gasta de um lado só. Todo mundo aqui confere o peso antes de guardar."),
    ("O que a terra guarda",
     "O ferro da vila não nasce na oficina. Ao sul, perto da fornalha apagada, há uma rocha escura que brilha. Chegue perto e bata nela: o que cair é seu.",
     "Pesado e frio, como se tivesse esperado por isso. Agora você sabe de onde vem a espada de todo mundo."),
    ("Feita por você",
     "O ferreiro velho deixou a oficina aberta quando desceu. Acenda o fogo e faça uma faca, ou uma espada curta. Não precisa ser bonita. Precisa ser sua.",
     "Está morna ainda. Entre tantas lâminas do mundo, nenhuma outra é igual a esta."),
    ("O fio e o lobo",
     "Empunhe o que você forjou. Depois suba até a Mata do Uivo e ponha a lâmina à prova contra quem não foge.",
     "O lobo caiu pela sua lâmina, não pela da estrada. Na vila, vão querer ver o fio."),
    ("Um fogo que espera",
     "Ao sul, onde o caminho se divide, há uma fornalha apagada. Ninguém se lembra de quem a construiu. Acenda-a, e o fogo da vila saberá onde você está.",
     "Agora há dois fogos que conhecem você. De um se chega ao outro."),
    ("Quem faz a estrada",
     "Uma carroça vai e volta entre a vila e o Pouso. Ande ao lado dela um bom pedaço. Os carregadores falam mais quando alguém escuta, e os lobos pensam duas vezes.",
     "Eles não agradecem. Só diminuem o passo, para você não ficar para trás."),
    ("A que escuta",
     "No fim da estrada fica o Pouso das Três Fumaças. Procure Ória, ao lado do poço. Ela vai lhe contar o que há neste Andar, e vai cobrar por isso.",
     "\"O ferreiro da sua vila dormiu aqui\", ela diz, sem que você pergunte. \"Não comprou nada. Só quis saber onde havia fogo apagado. Eu sei por onde ele andou. Isso eu não vendo. Isso eu conto.\""),
    ("O fogo dos três",
     "Ele foi acendendo fornalhas pelo caminho, para ter como voltar. Comece por esta. São três chaminés para um fogo só, e hoje nem esse.",
     "O fogo pega como se estivesse só cochilando. Uma mulher aparece na janela da cozinha. \"O último que acendeu isso me pediu pão\", diz. \"E não tirava os olhos da minha horta.\""),
    ("Pão para um",
     "A cozinheira conversa melhor com a horta em paz. Os coelhos escolheram o canteiro do repolho, outra vez. Ajude, e ela conta o resto.",
     "\"Levou pão para um. Perguntei se ia sozinho, e ele disse que sim, como quem pede desculpa.\" Ela aponta para o oeste, onde a terra é cinza."),
    ("Debaixo da cinza",
     "Nada cresce no Cinzal, e mesmo assim os lobos ficam. Não caçam. Não vão embora. Andam em volta de alguma coisa.",
     "Um avental de couro, cortado com capricho em um dos lados. No avesso há riscos de carvão, em grupos, como quem conta alguma coisa. O vento que levanta a ponta vem do lago."),
    ("Riscos de carvão",
     "A fornalha do Olho d'Água fica de frente para o lago e de costas para todo o resto. Acenda-a, e veja o que a luz mostra.",
     "Na pedra há riscos de carvão, em grupos, como quem conta. Param no meio de um. A água do lago treme, e só depois o chão bate."),
    ("O que é emprestado",
     "Até aqui você lutou com o que trouxe da estrada. Há quem empreste o cajado, o arco, o sino. Prove um deles. Devolver não custa nada.",
     "É estranho segurar o que é de outro e a mão já saber. Por hoje, serve. Para descer, vai ter de ser seu."),
    ("Lenha sem fumaça",
     "Uma velha busca lenha no Bosque das Mães, e os lobos aprenderam o horário dela. Ela viu o ferreiro. Deixe o caminho livre, e ela vem.",
     "\"Pediu lenha bem seca. Da que não faz fumaça.\" Ela ajeita o feixe nas costas. \"E perguntou se ainda havia ferro na pedreira. Eu disse que ferro há. Gente é que falta.\""),
    ("O som de afiar",
     "Nos Dentes de Ferro, os javalis gastam a presa na pedra, e o rangido corre longe. Outro dia houve um rangido mais fino no meio do deles. Faça-os calar e procure.",
     "Numa das pedras há um risco reto, estreito, ainda brilhando. Javali não afia assim. A pedreira fica logo a leste, e de lá não vem som nenhum."),
    ("Ferro para uma peça",
     "A Pedreira Calada parou numa manhã de trabalho, e deixou a lenha arrumada na fornalha. Acenda-a. Depois bata no veio, como ele bateu.",
     "No veio há a marca de uma picareta só. Ele tirou ferro para uma peça, e nem um pedaço a mais. O fogo que você acendeu já sabe o caminho da vila. A Mestra vai querer ouvir isso."),
    ("Melhor que a primeira",
     "A bigorna é a dele, e agora o ferro vem do mesmo lugar. Faça uma peça melhor do que a primeira. Você já sabe onde errou.",
     "Você a vira contra a luz e não acha o que esconder. Na parede da oficina há um prego vazio, e em volta dele a sombra clara de um martelo."),
    ("Os últimos que o viram",
     "Os tropeiros da Charneca conhecem todo mundo que anda na estrada. Mas não param enquanto houver buraco de coelho para quebrar pata de boi. Aproveite e prove a peça nova.",
     "\"Vinha de volta para a vila, carregado\", diz um deles. \"Dei boa-noite, e ele me perguntou que dia era. Contou nos dedos e apertou o passo.\""),
    ("O livro da Mestra",
     "Ela anota tudo o que bate, treme ou some. O dia em que ele desceu também deve estar lá.",
     "Ela corre o dedo pela lista das batidas e para numa linha. \"Foi nesta noite.\" Depois olha pela janela. \"E foi na manhã seguinte que os javalis começaram a cavar.\""),
    ("Todos para o mesmo lado",
     "Os javalis da Lombada cavam e não comem nada. A Mestra quer saber o que procuram. Abra espaço e olhe os buracos.",
     "Os buracos fazem fila, e a fila segue em linha reta. Você segue com os olhos até onde ela aponta. É a porta."),
    ("Quem vai descer",
     "Ele desceu sozinho, com pão para um. Você não precisa repetir isso. Mas, antes de chamar alguém, decida quem é que vai.",
     "Já não é emprestado. A Mestra risca uma palavra no livro, ao lado do seu nome, e escreve outra."),
    ("A porta",
     "Fogo aceso, ferro bom, caminho escolhido. A porta do Depósito está onde sempre esteve. Hoje ela não treme. Parece que escuta.",
     "A pedra está morna na sua mão. Do outro lado, bem no fundo, alguém continua trabalhando."),
    ("Pão para três",
     "Há duas pessoas sentadas diante da porta, com jeito de quem espera há dias. Uma afia uma espada que não tem mais o que afiar. O outro olha para o escuro e não diz nada.",
     "Soeiro parte o pão em três antes de alguém pedir. \"Ele desceu sozinho\", diz Mécia, de pé. \"Foi a única coisa que fez com pressa.\""),
    ("O que ficou no fundo",
     "O barulho lá do fundo não muda de ritmo. Quem trabalha há tanto tempo já não levanta os olhos para quem chega.",
     "Você deixou o martelo no lugar. Quem guarda uma ferramenta assim pretende voltar por ela. Atrás de você, a porta treme outra vez."),
)
# O último passo de quem tem a dupla no grupo: o que Soeiro faz e diz entra na cena. Sem ele, valem os de cima
NO_FUNDO_COM_ELES = ("Soeiro encosta a porta por dentro, sem bater. O barulho lá do fundo não muda de ritmo. Quem trabalha há tanto tempo já não levanta os olhos para quem chega.",
                     "Você deixou o martelo no lugar. Quem guarda uma ferramenta assim pretende voltar por ela. \"Ninguém larga isso por descuido\", diz Soeiro. Atrás de vocês, a porta treme outra vez.")

# O que fazer, dito sem rodeio, na mesma ordem. É a letra grande da tela, e a única da jornada em que cabe número: a história fica embaixo, sem nenhum.
FAZER = (
    "Fale com a Mestra, na vila",
    "Derrube 3 coelhos na Baixada Mansa",
    "Venda à Mestra o que você caçou",
    "Tire ferro do veio, ao sul da vila",
    "Forje uma faca ou uma espada na bigorna",
    "Empunhe a sua lâmina e derrube um lobo na Mata do Uivo",
    "Acenda a fornalha da encruzilhada",
    "Acompanhe a caravana por um trecho",
    "Fale com Ória, no Pouso",
    "Acenda a fornalha do Pouso",
    "Derrube 6 coelhos na Campina do Pouso",
    "Examine os rastros dos lobos no Cinzal",
    "Acenda a fornalha do Olho d'Água",
    "Prove uma classe (T)",
    "Derrube 5 lobos no Bosque das Mães",
    "Derrube 5 javalis nos Dentes de Ferro",
    "Acenda a fornalha da Pedreira e tire ferro do veio",
    "Forje uma lâmina melhor que a primeira",
    "Derrube 6 coelhos na Charneca do Vento",
    "Conte à Mestra o que os tropeiros viram",
    "Derrube 3 javalis na Lombada de Ferro",
    "Escolha a sua classe (T)",
    "Vá até a porta do Depósito",
    "Chame Mécia e Soeiro para o grupo (G)",
    "Passe pelo Rei Golem e veja o que há no fundo do salão",
)
LA_DENTRO = ("Examine o martelo, no fundo do salão (E)", "Volte ao campo: entre na luz, no fundo do salão (E)")      # a tarefa do último passo, com o capataz resolvido: antes e depois do martelo

# As duas partes do capítulo que alguém oferece, e que se pode recusar: (título, a oferta, aceitar, recusar, o que se ouve de quem recusou), na ordem de jornada.PARTES
OFERTAS = (
    ("O caminho do ferreiro",
     "Ele deu a volta no Andar inteiro antes de descer. Ninguém faz isso por passeio. Quem quer ir atrás dele faz bem em passar onde ele passou. Quer que eu comece?",
     "Quero saber", "Agora não",
     "\"Então fica guardado. Caminho não estraga.\""),
    ("Melhor do que ele foi",
     "Ela ouve tudo sem levantar os olhos do livro. \"Pão, lenha, fogo, ferro. Isso não é fugir. Isso é arrumar a mala.\" Fecha o livro. \"Se você vai atrás dele, vá melhor do que ele foi.\"",
     "Eu vou", "Agora não",
     "\"A porta não sai do lugar\", ela diz. \"Infelizmente.\""),
)
# O Cinzal por dentro (cinzal.py): a tarefa de cada momento, os rastros, e a loba. Ninguém diz quem fez o curativo.
FAZER_NO_CINZAL = ("Vá até o meio da cinza", "Decida o que fazer com a loba", "Examine o que ela guardava")
CINZAL_FALTAM = ("Você achou todos os rastros. Agora vá até o meio da cinza.", "Ainda há um rastro para achar. Siga a seta.", "Ainda há outros dois rastros para achar. Siga a seta.")
CINZAL_RASTROS = {
    "pegadas": ("As pegadas em roda", "Dezenas de pegadas, umas por cima das outras, sempre na mesma volta. Nenhuma entra na roda. É assim que se anda em torno de quem dorme."),
    "coelho": ("O coelho inteiro", "Um coelho morto, sem uma mordida. Alguém o trouxe até aqui e o deixou, como se deixa um prato do lado de fora de uma porta."),
    "tira": ("A tira de couro", "Uma tira fina de couro, com um nó bem dado. Lobo não dá nó. Há sangue seco de um lado só."),
}
# O que a pessoa sabe agora, e a pergunta que fica com ela até a próxima resposta. O texto do mundo pode ser subjetivo; isto, não.
CINZAL_SABE = {
    "pegadas": ("Os lobos guardam alguém.", "Quem está no meio da cinza?"),
    "coelho": ("Eles levam comida a quem não sai do lugar.", "Por que ela não sai?"),
    "tira": ("Uma pessoa esteve aqui e deu este nó.", "Quem ajudaria um lobo?"),
    "escolha": ("O curativo e a tira são do mesmo couro.", "De onde veio esse couro?"),
    "avental": ("O couro foi cortado daqui, e quem o usava contava alguma coisa.", "O que os riscos contam? Siga o vento, até o lago."),
}
LOBA_ERGUEU = "Os outros se deitam, todos ao mesmo tempo. No meio da cinza, uma loba velha se levanta. Ela não rosna. Ela conta os seus passos."
LOBA_PAROU = "Ela não corre. Volta mancando até onde estava e se deita sobre um pedaço de couro. Na pata há um curativo, amarrado com o mesmo nó."
LOBA_POUPADA = ("Ela espera o golpe. Quando ele não vem, cheira a sua mão, devagar, como quem confere se é a mão certa. Não é. "
                "Levanta-se e vai, e os outros vão atrás.")
LOBA_TERMINADA = "Ela não tenta fugir. No fim, puxa o couro para mais perto, com os dentes. Os outros ficam olhando você até a cinza cobrir tudo."
LOBA_LONGE = "Longe, no alto, uma loba está sentada. Não olha para você. Olha para a porta."
MESTRA_E_O_NO = "Ela pega o que você trouxe e passa o dedo no nó. \"Este nó é dele\", diz. Não pergunta mais nada, e isso é pior."
PROCURE = ("Fale com Ória, no Pouso", "Fale com a Mestra, na vila")      # a tarefa enquanto a oferta espera resposta
# Enquanto falta nível: o que se pede vira o caminho até lá. Tarefa, e por isso com número.
FALTA_NIVEL = {"prova": "Chegue ao nível {n} para provar uma classe", "classe": "Chegue ao nível {n} para escolher a sua classe"}
FIM_DO_CAPITULO = ("O que ficou no fundo", "Fim do primeiro capítulo")
DEPOIS_DO_CAPITULO = "Explore o Andar como quiser"
CONTE_A_MESTRA = "Conte à Mestra o que você viu no fundo"
# Uma vez por pessoa, quando ela volta com a notícia. A segunda frase aponta para o que ainda anda solto, sem dizer o nome; some depois que ele cai
MESTRA_E_O_MARTELO = "De pé, encostado na parede. Então ninguém tomou dele: ele deixou, e seguiu. Vou anotar a lápis, porque essa conta não fechou."
MESTRA_E_O_CHAO = "E ande de olho no chão, lá fora. Alguma coisa vem riscando a terra, e não é para contar batidas."

# A dupla que espera na porta do Depósito (dupla.py). Mécia fala demais e Soeiro fala o que precisa. Nenhum dos dois sabe o que há lá embaixo.
DUPLA = {
    "cedo": {"Mécia": "Vai descer? Você ainda nem sabe como luta.",
             "Soeiro": "Volte quando souber. A gente espera. Disso a gente entende."},
    "cedo_convite": {"Mécia": "Ainda não. Escolha primeiro a sua classe. A gente não sai daqui.",
                     "Soeiro": "Ainda não. Escolha a sua classe e volte."},
    "pronta": {"Mécia": "Olha só. Agora você luta do seu jeito. Chame a gente para o seu grupo, e descemos juntos.",
               "Soeiro": "Trouxe pão para três. Ele levou para um só."},
    "de_dentro": {"Mécia": "Assim não, cada um de um lado da porta. Suba, e a gente desce junto.",
                  "Soeiro": "Suba primeiro. Daqui para baixo se vai junto."},
    "pede_arma": {"Mécia": "Minha espada é a da estrada, igual à de todo mundo. Se você me forjar uma melhor, eu uso. Se não, desço assim mesmo. Só vai ser pior.",
                  "Soeiro": "A minha também. Com uma lâmina boa eu aguento mais tempo na frente de vocês. Sem ela, aguento menos."},
    "ja_tem": {"Mécia": "Ainda estou com a que você me deu. Vamos.",
               "Soeiro": "A lâmina que você me deu continua inteira."},
    "recebeu": {"Mécia": "Pesa do jeito certo. Agora, sim.",
                "Soeiro": "Esta não vai entortar. Obrigado."},
    "trocou": {"Mécia": "Esta eu fico. Tome a outra de volta.",
               "Soeiro": "Fico com esta. A outra é sua."},
    "devolveu": {"Mécia": "É sua. Volto para a da estrada, então.",
                 "Soeiro": "Ela sempre foi sua."},
    "la_embaixo": {"Mécia": "A gente continua aqui embaixo, no mesmo lugar. Desça!",
                   "Soeiro": "Ninguém saiu do lugar. Pode vir."},
    "tochas": {"Mécia": "As tochas! Para trás da coluna, agora!",
               "Soeiro": "Escondam-se. Vai cair tudo."},
    "perdeu_estrada": {"Mécia": "A minha espada entortou antes de ele sentir. Forje uma para mim, e a gente volta.",
                       "Soeiro": "Com esta lâmina eu não seguro. Preciso de uma sua."},
    "perdeu_armada": {"Mécia": "Foi quase. Quando a pedra abriu, a gente devia ter batido mais.",
                      "Soeiro": "Fiquem mais perto de mim na próxima."},
    "acabou": {"Mécia": "Ele parou. Achei que eu ia ficar feliz.",
               "Soeiro": "Ele só trabalhava."},
}
# A tarefa de quem já tem os dois no grupo: letra grande da tela, sem rodeio
DUPLA_FAZER = {"armar": "Arme Mécia e Soeiro no grupo (G), ou desça assim mesmo", "descer": "Desça ao Depósito com Mécia e Soeiro"}
DUPLA_NAO = {"longe": "chame os dois para o grupo antes de entregar uma arma", "na_mao": "essa é a arma que está na sua mão. Guarde-a antes de entregar", "nada": "não há nada seu na mão de {nome}"}

# --- o registro fala como o mundo: o número fica na barra, na bolsa e no painel --------------------------------------------
_TOMBA = {
    "coelho_chifrudo": ("O coelho tomba de lado, e o mato se fecha em volta.", "Um salto a menos no campo.", "O chifre cravou no chão, e o coelho não se levantou.", "Ele ainda tentou correr. Só tentou."),
    "lobo_cinzento": ("O lobo tomba, e tudo em volta fica quieto por um instante.", "O uivo parou no meio.", "Ele caiu olhando para você, como quem decora um rosto.", "O lobo desaba. Em algum lugar, outro responde."),
    "javali_de_ferro": ("O javali cai como cai uma bigorna.", "As cerdas de ferro ainda vibram quando ele para.", "O chão sentiu o tombo antes de você.", "Ele bufa, dobra as patas e não carrega mais nada."),
}
_TOMBA_OUTRO = ("{nome} caiu, e o pó demora a baixar.", "{nome} parou. O silêncio chega devagar.", "{nome} não se levanta mais.")
_AVANCA = {
    "coelho_chifrudo": ("O coelho abaixa o chifre. Ele está falando sério.", "O coelho bate a pata no chão e vem."),
    "lobo_cinzento": ("O lobo baixa a cabeça e vem.", "Você ouve o rosnado antes de ver os dentes.", "Dois olhos parados, ao longe. Agora, mais perto."),
    "javali_de_ferro": ("O javali raspa o casco e escolhe você.", "Ele abaixa a cabeça e vem em linha reta, na sua direção."),
}
_AVANCA_OUTRO = ("{nome} se vira para você.", "{nome} percebeu você.")
_RENDEU = ("Dá para aproveitar: {coisas}.", "Você recolhe {coisas}.", "Na bolsa: {coisas}.")
_RARIDADE_DITA = {"normal": "", "incomum": ", melhor que o comum", "rara": ", coisa rara", "epica": ", de fazer a Mestra se levantar", "lendaria": ", e você confere duas vezes se é verdade"}


def _um(frases: tuple[str, ...], qual: int, nome: str = "") -> str:
    return frases[qual % len(frases)].replace("{nome}", nome)


def dito_do_abate(monstro: str, nome: str, drops: list[tuple[str, str]], qual: int) -> str:
    """O que o registro diz quando um bicho cai. `qual` gira as frases, para ninguém ler a mesma duas vezes seguidas."""
    frase = _um(_TOMBA.get(monstro, _TOMBA_OUTRO), qual, nome)
    if not drops:
        return frase
    coisas = [descrever(m)["nome"].lower() + _RARIDADE_DITA.get(r, "") for m, r in drops]
    return frase + " " + _um(_RENDEU, qual // 2).replace("{coisas}", coisas[0] if len(coisas) == 1 else "; ".join(coisas[:-1]) + "; e " + coisas[-1])


def dito_do_avanco(monstro: str, nome: str, qual: int) -> str:
    return _um(_AVANCA.get(monstro, _AVANCA_OUTRO), qual, nome)
