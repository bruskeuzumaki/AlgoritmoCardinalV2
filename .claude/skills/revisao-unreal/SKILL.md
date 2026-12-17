---
name: revisao-unreal
description: O que procurar ao revisar o cliente em C++ do Unreal: compilação no Windows, coletor de lixo, rede tardia, quadros por segundo, importação e conforto.
---

# Revisão do cliente no Unreal

Comece pela skill `revisao`. Regras em `docs/modulos/cliente.md`. Aqui não há compilador do Unreal: leia como se fosse ele.

**Compila no Windows?**
- Uma `static constexpr` por linha em classe exportada.
- Nome local igual a membro da classe é erro. Função do motor: confira a assinatura no cabeçalho da versão 5.9, não de memória.
- `include` de tudo que se usa por inteiro; classe só citada basta declarar. Módulo novo entra em `Cardinal.Build.cs`.

**Vive o quanto precisa?**
- Objeto do Unreal guardado em membro tem `UPROPERTY`, também dentro de `TArray`, `TMap` e `USTRUCT`.
- Resposta de rede e relógio usam a versão fraca (`BindWeakLambda`, `CreateWeakLambda`) e conferem se a zona ainda é a mesma.
- Quem sai da lista do servidor sai da cena. Quem volta é criado de novo, vestido e na pose certa.

**Cabe no quadro?**
- Nada de `LoadObject`, `NewObject` ou leitura de arquivo a cada quadro. O que é muito se divide por vários quadros.
- Raio contra malha grande: quantos por quadro, vezes quantas criaturas?

**Movimento**
- Número que chega aos saltos nunca vai direto para a tela. Giro e mistura: teste quadro a quadro, porque foto parada não mostra o estalo.
- Confira eixos: o importador espelha o Y; o Y do Unreal cresce para o sul.

**Mundo já montado**
- Peça, ícone ou som novo entra sozinho num projeto antigo (`consertar`, em `montar_cena.py`)? O que mudou num arquivo já importado não é reimportado: use nome novo.
- Faltou um arquivo: o jogo avisa e segue?

**Conforto**
- Dá para descobrir, desfazer e fechar? Informação só por cor ou só por som? Texto cabe na tela com a interface no maior tamanho?
