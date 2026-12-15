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
    "pele_de_lobo": ("Pele de Lobo",
                     "Os caçadores penduram uma na porta de casa. Perguntados por quê, respondem que o avô já fazia assim."),
    "presa_afiada": ("Presa Afiada",
                     "Gasta de um lado só, como a de um bicho que passou a vida roendo ferro."),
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
    "nucleo_primordial": ("Núcleo Primordial",
                          "Três letras no centro, quase apagadas: VEL. Na escuridão, elas acendem quando o chão treme."),
}

POVO = (
    "Na taverna, juram que o trovão debaixo da terra é só trovão preso.",
    "As mães de Veldrava ainda assustam as crianças com Velandro, o ladrão que quis roubar o fogo.",
    "Um ferreiro velho diz que os Artífices partiram para buscar ferro melhor, e que voltam qualquer dia.",
    "Dizem que forasteiro que acorda sem passado é bom presságio. Nunca houve tantos bons presságios na Guilda.",
    "Um mercador anão contou a história do mestre traído, e um elfo riu: na terra dele, quem caiu foi uma estrela.",
    "Os gnomos têm uma cantiga sobre um inventor que se trancou do lado de fora. Ninguém acha graça, só eles.",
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

# (camada, frases, um dia em cada quantos, em média). Raro de propósito: a pista só vale se não for cantilena.
CAMADAS = (("juramentada", JURAMENTADA, 400), ("proibida", PROIBIDA, 60), ("povo", POVO, 12))


def descrever(material: str) -> dict[str, str]:
    nome, texto = MATERIAIS.get(material, (material.replace("_", " ").capitalize(), ""))
    return {"nome": nome, "texto": texto}
