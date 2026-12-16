---
name: mundo
description: Regras e roteiro para mexer em criaturas, territórios, terreno, marés, estouros, mutações, facções e rumores do mundo.
---

# Mundo

1. Leia `docs/modulos/mundo.md` inteiro, e `docs/modulos/README.md` para as regras gerais. Se o pedido contraria uma regra, diga isso antes de escrever código.
2. Confira em `docs/modulos/mapa.json` se o trabalho fica dentro do módulo. Se não fica, leia também o documento do vizinho.
3. Rode `python3 -m unittest testes.test_bestiario testes.test_terreno testes.test_estouro testes.test_mare testes.test_mutacao testes.test_rumores testes.test_modulos` durante o trabalho e o conjunto inteiro antes de enviar.
4. Se mudou número de equilíbrio, compare antes e depois e anote o resultado.
5. Se mudou rota ou campo, atualize `docs/PROTOCOLO.md` e confira quem o lê em `cliente-unreal/Source/Cardinal`.

Regra nova ou mudada entra no documento do módulo no mesmo commit, com o motivo.
