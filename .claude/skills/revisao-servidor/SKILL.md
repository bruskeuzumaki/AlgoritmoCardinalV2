---
name: revisao-servidor
description: O que procurar ao revisar o servidor em Python: trava, sorteio, salvamento, economia, retrato e custo por jogador.
---

# Revisão do servidor

Comece pela skill `revisao`. Regras em `docs/modulos/plataforma.md` e no documento do módulo revisado.

**Estado e trava**
- Todo método chamado por rota entra em `self.trava`. O que ele devolve vira texto depois que a trava é solta: devolva cópias, nunca o dicionário vivo.
- Trabalho longo (salvar, simular) fora da trava.
- Função de fora chamada dentro de uma zona (`ao_abater`, `ao_cair`) pode encontrar a pessoa já fora dela.

**Salvar e reabrir**
- Campo novo em `Visitante`: está em `_registro` e em `_do_registro`, com valor padrão?
- Classe que vive no mundo: siga `cardinal/foto.py`; `testes/test_foto.py` passa sem trocar as fotos antigas?
- O que se confere só na memória (apelido, limite, dono) vale para quem não entrou desde que o servidor subiu?

**Dinheiro e prêmio**
- Dá para receber duas vezes, com dois pedidos juntos ou depois de um erro no meio? O que se tira vem antes do que se dá.
- Moeda nova tem por onde sair do mundo?

**Entrada**
- Tudo que vem da rede pode ser lista, objeto, texto enorme ou número absurdo. `x in DICIONARIO` com uma lista derruba o pedido: use `_e_um`.
- Tempo e posição: do futuro, do passado, longe demais, no meio de uma parede.

**Custo**
- O que cresce com o número de jogadores ao quadrado? O que cresce com a idade do mundo? Meça com 40 jogadores antes de dizer que pesa.

**Sorteio**
- Recebe o gerador de fora, e um sorteio novo não muda os que já existiam (use um gerador à parte).
