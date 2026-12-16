---
name: plataforma
description: Regras e roteiro para mexer em servidor, rotas, protocolo, grupos, salvamento e desempenho.
---

# Plataforma

1. Leia `docs/modulos/plataforma.md` inteiro, e `docs/modulos/README.md` para as regras gerais. Se o pedido contraria uma regra, diga isso antes de escrever código.
2. Confira em `docs/modulos/mapa.json` se o trabalho fica dentro do módulo. Se não fica, leia também o documento do vizinho.
3. Rode `python3 -m unittest testes.test_servico testes.test_persistencia testes.test_protocolo testes.test_zona_viva testes.test_modulos` durante o trabalho e o conjunto inteiro antes de enviar.
4. Se mudou número de equilíbrio, compare antes e depois e anote o resultado.
5. Se mudou rota ou campo, atualize `docs/PROTOCOLO.md` e confira quem o lê em `cliente-unreal/Source/Cardinal`.

Regra nova ou mudada entra no documento do módulo no mesmo commit, com o motivo.
