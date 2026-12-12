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


def carregar_conteudo_inicial(catalogo: Catalogo) -> None:
    for chave, dados in {**MODELOS, **CONSEQUENCIAS}.items():
        catalogo.publicar(chave, dados, autor="designers", motivo="conteúdo inicial", dia=0)
