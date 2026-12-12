"""Conteúdo da Vila Piloto, escrito à mão (qualidade antes de quantidade).

É aqui que os designers humanos definem a visão. O Cardinal só expande e
ajusta isto através de propostas aprovadas pelo Admin. Tudo é dado.
"""

from __future__ import annotations

from .catalogo import Catalogo

FACCOES = {
    "ordem_do_martelo": {"nome": "Ordem do Martelo", "influencia": 60.0},
    "seita_das_cinzas": {"nome": "Seita das Cinzas", "influencia": 40.0},
}

MODELOS = {
    "modelo:escoltar_minerio": {
        "titulo": "Escolta de minério",
        "atende": "escassez_recurso",
        "faccao": "ordem_do_martelo",
        "emissores": ["Ferreiro Aldric", "Capitã Verra"],
        "texto": "{emissor} precisa de minério de ferro na forja. Escolte a carga pela estrada do desfiladeiro.",
        "recompensa_base": 60,
        "expira_dias": 3,
        "rendimento": {"recurso": "ferro", "quantidade": 50},
        "etapas": {
            "preparar_carga": {"descricao": "Reunir a escolta no portão", "distancia": 0.2, "dificuldade": 0.2},
            "estrada": {"descricao": "Atravessar a estrada do desfiladeiro", "distancia": 0.9, "dificuldade": 0.5},
            "entregar": {"descricao": "Entregar o minério à forja", "distancia": 0.3, "dificuldade": 0.2},
        },
    },
    "modelo:coletar_ferro": {
        "titulo": "Coleta na mina velha",
        "atende": "escassez_recurso",
        "faccao": "ordem_do_martelo",
        "emissores": ["Ferreiro Aldric"],
        "texto": "{emissor} paga bem por ferro bruto da mina velha. Traga o que conseguir extrair.",
        "recompensa_base": 45,
        "expira_dias": 3,
        "rendimento": {"recurso": "ferro", "quantidade": 30},
        "etapas": {
            "ir_a_mina": {"descricao": "Chegar à mina velha", "distancia": 0.5, "dificuldade": 0.3},
            "extrair": {"descricao": "Extrair o minério", "distancia": 0.2, "dificuldade": 0.5},
        },
    },
    "modelo:expulsar_acolitos": {
        "titulo": "Expulsar os acólitos",
        "atende": "ameaca_faccao",
        "faccao": "ordem_do_martelo",
        "emissores": ["Capitã Verra"],
        "texto": "{emissor} quer os acólitos da Seita das Cinzas longe das minas antes que o povo ceda ao medo.",
        "recompensa_base": 90,
        "expira_dias": 4,
        "rendimento": {
            "efeitos": [{"faccao": "seita_das_cinzas", "delta_influencia": -9}],
            "delta_tensao": -6,
        },
        "etapas": {
            "rastrear_acolitos": {"descricao": "Rastrear o acampamento dos acólitos", "distancia": 0.5, "dificuldade": 0.4},
            "confrontar": {"descricao": "Confrontar e dispersar o grupo", "distancia": 0.2, "dificuldade": 0.8},
        },
    },
}

CONSEQUENCIAS = {
    "consequencia:escassez_enfraquece_ordem": {
        "gatilho": {"tipo": "escassez_recurso", "falhas_reais_na_janela": 3, "janela_dias": 12},
        "aviso_em": 2,
        "rumor": "Os ferreiros reclamam da falta de ferro e a Seita das Cinzas já distribui pão nas ruas.",
        "efeitos": [
            {"faccao": "seita_das_cinzas", "delta_influencia": 10},
            {"faccao": "ordem_do_martelo", "delta_influencia": -6},
        ],
        "delta_tensao": 8,
        "cooldown_dias": 6,
        "contrapeso": {"faccao": "seita_das_cinzas", "limiar_influencia": 65, "delta_por_dia": -2},
        "reversivel": True,
        "risco": "medio",
    },
    "consequencia:ameaca_ignorada_fortalece_seita": {
        "gatilho": {"tipo": "ameaca_faccao", "falhas_reais_na_janela": 2, "janela_dias": 6},
        "aviso_em": 1,
        "rumor": "Viajantes contam que os acólitos estão recrutando abertamente perto das minas.",
        "efeitos": [
            {"faccao": "seita_das_cinzas", "delta_influencia": 8},
            {"faccao": "ordem_do_martelo", "delta_influencia": -4},
        ],
        "delta_tensao": 10,
        "cooldown_dias": 6,
        "contrapeso": {"faccao": "seita_das_cinzas", "limiar_influencia": 70, "delta_por_dia": -2},
        "reversivel": True,
        "risco": "medio",
    },
}


# Conteúdo da ferraria: encomendas de equipamento da Ordem do Martelo.
# A qualidade mínima é nota do simulador (0-100); o Cardinal só pode propor mexer
# nela dentro do piso e do teto da Constituição.
MODELOS_FERRARIA = {
    "modelo:encomenda_ferraduras": {
        "titulo": "Ferraduras para a cavalaria",
        "atende": "demanda_equipamento",
        "faccao": "ordem_do_martelo",
        "emissores": ["Capitã Verra"],
        "texto": "{emissor} precisa de ferraduras novas: a cavalaria da vila anda descalça.",
        "recompensa_base": 40,
        "expira_dias": 3,
        "rendimento": {"recurso": "arsenal", "quantidade": 4},
        "etapas": {},
        "exigencia": {"receita": "ferradura", "qualidade_minima": 45},
    },
    "modelo:encomenda_facas": {
        "titulo": "Facas para a guarda",
        "atende": "demanda_equipamento",
        "faccao": "ordem_do_martelo",
        "emissores": ["Capitã Verra", "Ferreiro Aldric"],
        "texto": "{emissor} quer facas boas para a guarda: lâmina que segure o fio e não quebre.",
        "recompensa_base": 70,
        "expira_dias": 4,
        "rendimento": {"recurso": "arsenal", "quantidade": 8},
        "etapas": {},
        "exigencia": {"receita": "faca", "qualidade_minima": 50},
    },
    "modelo:encomenda_espadas": {
        "titulo": "Espadas curtas para a patrulha",
        "atende": "demanda_equipamento",
        "faccao": "ordem_do_martelo",
        "emissores": ["Capitã Verra"],
        "texto": "{emissor} encomenda espadas curtas para a patrulha das minas. Nada de lâmina que lasca.",
        "recompensa_base": 150,
        "expira_dias": 5,
        "rendimento": {"recurso": "arsenal", "quantidade": 14},
        "etapas": {},
        "exigencia": {"receita": "espada_curta", "qualidade_minima": 58},
    },
}

MODELOS_FERRARIA["modelo:encomenda_espadas_de_elite"] = {
    "titulo": "Espadas de elite para a guarda",
    "atende": "demanda_equipamento",
    "faccao": "ordem_do_martelo",
    "emissores": ["Capitã Verra"],
    "texto": "{emissor} quer espadas de elite para a guarda de honra: só serve lâmina de ferreiro de nome.",
    "recompensa_base": 260,
    "expira_dias": 6,
    "rendimento": {"recurso": "arsenal", "quantidade": 22},
    "etapas": {},
    "exigencia": {"receita": "espada_curta", "qualidade_minima": 62, "raridade_minima": "incomum"},
}

MODELOS_FERRARIA["modelo:encomenda_espadas_de_campeao"] = {
    "titulo": "Espadas de campeão",
    "atende": "demanda_equipamento",
    "faccao": "ordem_do_martelo",
    "emissores": ["Capitã Verra"],
    "texto": "{emissor} procura uma lâmina digna de um campeão da Ordem. Quem forjar, que mostre o nome.",
    "recompensa_base": 420,
    "expira_dias": 7,
    "rendimento": {"recurso": "arsenal", "quantidade": 30},
    "etapas": {},
    "exigencia": {"receita": "espada_curta", "qualidade_minima": 66, "raridade_minima": "rara"},
}

# Caçadas: a Guilda compra o que os monstros deixam cair. A raridade do drop só depende da sorte.
MODELOS_FERRARIA["modelo:cacada_campo"] = {
    "titulo": "Caça no campo aberto",
    "atende": "demanda_material",
    "faccao": "ordem_do_martelo",
    "emissores": ["Capitã Verra", "Ferreiro Aldric"],
    "texto": "{emissor} compra o que as feras do campo deixam: traga núcleos e peles, pago por peça.",
    "recompensa_base": 55,
    "expira_dias": 4,
    "rendimento": {},
    "coleta": {"zona": "campo_aberto", "abates": 6, "chefe": False},
    "etapas": {
        "ir_ao_campo": {"descricao": "Chegar às campinas", "distancia": 0.4, "dificuldade": 0.2},
        "cacar": {"descricao": "Abater as feras", "distancia": 0.3, "dificuldade": 0.5},
        "voltar": {"descricao": "Voltar à vila com a carga", "distancia": 0.4, "dificuldade": 0.1},
    },
}
MODELOS_FERRARIA["modelo:cacada_dungeon"] = {
    "titulo": "Masmorra do Rei Golem",
    "atende": "demanda_material",
    "faccao": "ordem_do_martelo",
    "emissores": ["Capitã Verra"],
    "texto": "{emissor} paga caro pelo que vier da masmorra: núcleos de minério e brasa, e o que o Rei Golem guardar.",
    "recompensa_base": 140,
    "expira_dias": 5,
    "rendimento": {},
    "coleta": {"zona": "dungeon", "abates": 4, "chefe": True},
    "etapas": {
        "chegar_a_masmorra": {"descricao": "Chegar à entrada da masmorra", "distancia": 0.6, "dificuldade": 0.3},
        "enfrentar": {"descricao": "Atravessar a masmorra e o chefe", "distancia": 0.3, "dificuldade": 0.8},
        "sair": {"descricao": "Voltar vivo", "distancia": 0.5, "dificuldade": 0.3},
    },
}

CONSEQUENCIAS_FERRARIA = {
    "consequencia:arsenal_vazio_enfraquece_ordem": {
        "gatilho": {"tipo": "demanda_equipamento", "falhas_reais_na_janela": 3, "janela_dias": 12},
        "aviso_em": 2,
        "rumor": "A guarda patrulha com lâminas cegas e remendadas, e os acólitos já reparam.",
        "efeitos": [
            {"faccao": "seita_das_cinzas", "delta_influencia": 6},
            {"faccao": "ordem_do_martelo", "delta_influencia": -5},
        ],
        "delta_tensao": 6,
        "cooldown_dias": 6,
        "contrapeso": {"faccao": "seita_das_cinzas", "limiar_influencia": 65, "delta_por_dia": -2},
        "reversivel": True,
        "risco": "medio",
    },
}


def carregar_conteudo_ferraria(catalogo: Catalogo) -> None:
    for chave, dados in {**MODELOS_FERRARIA, **CONSEQUENCIAS_FERRARIA}.items():
        catalogo.publicar(chave, dados, autor="designers", motivo="conteúdo da ferraria", dia=0)


def carregar_conteudo_inicial(catalogo: Catalogo) -> None:
    for chave, dados in {**MODELOS, **CONSEQUENCIAS}.items():
        catalogo.publicar(chave, dados, autor="designers", motivo="conteúdo inicial", dia=0)


# Caminhos de reparação (o Cardinal escolhe e parametriza; os designers escrevem). "exclui" lista
# os obstáculos que tornam o caminho inviável. A mediação não exclui nada: é a saída garantida.
CAMINHOS_DE_REPARACAO = {
    "caminho:restituir": {
        "prazo_dias": 20, "exclui": ["bem_perdido"], "efeito": "o bem volta ao dono",
        "etapas": [{"tipo": "combate", "perigo_base": 0.3, "perigo_por_gravidade": 0.35,
                    "texto": "Recuperar o bem do covil que o levou"}],
    },
    "caminho:indenizar": {
        "prazo_dias": 15, "exclui": ["sem_moedas"], "custo_base": 300, "efeito": "o valor do prejuízo é pago",
        "etapas": [{"tipo": "pagar", "texto": "Pagar a indenização ao ofendido"}],
    },
    "caminho:servico": {
        "prazo_dias": 25, "exclui": [], "efeito": "o jogador serve ao domínio até compensar",
        "etapas": [{"tipo": "combate", "perigo_base": 0.2, "perigo_por_gravidade": 0.4,
                    "texto": "Limpar a estrada das feras que atacam o domínio"},
                   {"tipo": "combate", "perigo_base": 0.25, "perigo_por_gravidade": 0.45,
                    "texto": "Caçar o chefe que assola as terras do ofendido"}],
    },
    "caminho:mediacao": {
        "prazo_dias": 30, "exclui": [], "efeito": "um terceiro intercede e a paz é refeita",
        "etapas": [{"tipo": "combate", "perigo_base": 0.15, "perigo_por_gravidade": 0.15,
                    "texto": "Escoltar a carta do mediador até o ofendido"}],
    },
    # quando o solicitante deixa de servir, um rival oferece o mesmo desafio por outro caminho
    "caminho:desvio": {
        "rivais": {"barao_aldrik": "conde_vesper", "mestre_orsk": "ferreira_ilma", "capitao_brenn": "capita_dara",
                   "*": "mercador_oto"},
        "ajuste_perigo": 0.05, "prazo_extra": 20, "etapas": [],
    },
}


def carregar_conteudo_secreto(catalogo: Catalogo) -> None:
    for chave, dados in CAMINHOS_DE_REPARACAO.items():
        catalogo.publicar(chave, dados, autor="designers", motivo="caminhos de reparação", dia=0)
