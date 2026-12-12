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
}

# Quanto de ferro (kg) o ferreiro gasta por peça: o lingote é maior que a peça.
PERDA_NA_FORJA = 1.25
