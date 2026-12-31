"""Receitas de forja, escritas à mão (dados, como o resto do conteúdo).

`perfil_alvo` é a espessura final desejada em 8 zonas ao longo da peça, em
relação ao lingote inicial (1.0). Não dá para devolver metal: bater demais
numa zona é um erro permanente, como na vida real.
"""

from __future__ import annotations

RECEITAS = {
    "ferradura": {
        "id": "ferradura", "titulo": "Ferradura", "nivel": "iniciante",
        "massa_kg": 0.5,
        "perfil_alvo": [0.50, 0.45, 0.40, 0.40, 0.40, 0.40, 0.45, 0.50],
        "requer_tempera": False,
        "dureza_alvo": 15.0, "tenacidade_min": 0.60,
        "tempo_acabamento": 15.0, "valor_base": 30,
    },
    "faca": {
        "id": "faca", "titulo": "Faca de cozinha", "nivel": "intermediario",
        "massa_kg": 0.4,
        "perfil_alvo": [0.60, 0.55, 0.50, 0.45, 0.40, 0.35, 0.28, 0.18],
        "requer_tempera": True,
        "dureza_alvo": 50.0, "tenacidade_min": 0.30,
        "tempo_acabamento": 45.0, "valor_base": 70,
    },
    "espada_curta": {
        "id": "espada_curta", "titulo": "Espada curta", "nivel": "avancado",
        "massa_kg": 1.2,
        "perfil_alvo": [0.65, 0.60, 0.55, 0.50, 0.45, 0.38, 0.30, 0.20],
        "requer_tempera": True,
        "dureza_alvo": 46.0, "tenacidade_min": 0.40,
        "tempo_acabamento": 60.0, "valor_base": 160,
    },
    # as armas de quem não luta com espada (31/12/2026): forja-se a parte de metal, e o resto se monta na bancada
    "cajado": {                                                  # a ponteira: grossa no meio, onde a brasa mora
        "id": "cajado", "titulo": "Cajado", "nivel": "intermediario",
        "massa_kg": 0.9,
        "perfil_alvo": [0.32, 0.40, 0.50, 0.60, 0.62, 0.52, 0.40, 0.28],
        "requer_tempera": True,
        "dureza_alvo": 40.0, "tenacidade_min": 0.45,
        "tempo_acabamento": 45.0, "valor_base": 140,
    },
    "arco": {                                                    # as lâminas do arco: finas nas pontas, e têm de vergar sem partir
        "id": "arco", "titulo": "Arco", "nivel": "avancado",
        "massa_kg": 1.0,
        "perfil_alvo": [0.26, 0.34, 0.44, 0.56, 0.56, 0.44, 0.34, 0.26],
        "requer_tempera": True,
        "dureza_alvo": 43.0, "tenacidade_min": 0.45,
        "tempo_acabamento": 50.0, "valor_base": 150,
    },
    "sino": {                                                    # a boca do sino: sem têmpera, porque ferro duro demais não canta
        "id": "sino", "titulo": "Sino", "nivel": "intermediario",
        "massa_kg": 1.1,
        "perfil_alvo": [0.60, 0.54, 0.48, 0.42, 0.38, 0.35, 0.33, 0.36],
        "requer_tempera": False,
        "dureza_alvo": 15.0, "tenacidade_min": 0.60,
        "tempo_acabamento": 60.0, "valor_base": 140,
    },
}

# Quanto de ferro (kg) o ferreiro gasta por peça: o lingote é maior que a peça.
PERDA_NA_FORJA = 1.25
