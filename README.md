# Algoritmo Cardinal - protótipo do ciclo completo (Vila Piloto)

Primeiro marco do projeto: provar, em pequeno, que um mundo de jogo pode
**observar a si mesmo e propor melhorias**, sem que o algoritmo vire dono das
regras. Uma única vila, um recurso (ferro), duas facções, uma Guilda.

Só biblioteca padrão do Python 3.10+. Nada para instalar.

```bash
python3 demo.py                              # ciclo de 120 dias (seed 7) + guard-rails + privacidade
python3 demo.py --seed 3 --dias 90 --completo
python3 -m unittest discover -s testes -v    # 76 testes
```

A demo grava em `saida/`: `cronica.md`, `serie.csv`, `propostas.json`,
`auditoria.json`, `catalogo_historico.json`.

## O ciclo

```
 Simulação ──necessidade──▶ Guilda ──pedido──▶ jogadores ──eventos──▶ Telemetria
     ▲                                              │                     │
     │                                    falhas reais e coletivas        │ agregados (k-anonimato)
     │                                              ▼                     ▼
     └──────── Consequência (facções) ◀──── Motor de Consequências   Motor de Propostas
                                                                          │ proposta (diff + evidência + risco)
                                                                          ▼
                                                              Admin ──aprova──▶ Catálogo (versionado)
```

Dois laços: o **narrativo** (o mundo reage às falhas) e o **evolutivo** (o
sistema sugere melhorias). O Admin só participa do segundo.

## Onde está cada decisão do projeto

| Decisão | Onde |
|---|---|
| Regras só mudam com confirmação de um Admin | `admin.py`; o Cardinal só recebe `LeitorCatalogo` (sem `publicar`) |
| Jogadores e o próprio Cardinal não passam das regras | `constituicao.py` (imutável; valida e classifica propostas) |
| O jogo não pode virar "autoconsciente" | o Cardinal não edita a Constituição, não cria efeito irreversível e não define o próprio risco |
| Missões nascem de pedidos (Guilda) | `guilda.py`: o pedido vem de uma `Necessidade` da simulação |
| Qualidade antes de quantidade | `conteudo.py`: modelos escritos à mão; o Gerador só varia parâmetros |
| Estatísticas privadas, mostradas só se o jogador quiser | `privacidade.py`: perfil isolado, compartilhamento granular, com prazo e assinado |
| Pedido não atendido muda o mundo (estilo Overgeared) | `consequencias.py` |
| Evoluir junto com o hardware | o núcleo só fala por dados; o cliente (VR) não está acoplado |

### As consequências, em detalhe

- **Coletivas**: contam falhas agregadas numa janela de dias, nunca de um jogador.
- **Ignorado ≠ falhado**: `expirou_sem_ser_visto` não conta. `falhou` e
  `expirou_visto_e_recusado` contam.
- **Aviso antes do efeito**: rumores (e a tensão sobe) antes de a facção mudar.
- **Contrapeso**: facção acima do limiar gera resistência diária (uma por
  facção, vale a mais forte), então não há espiral de morte.
- **Limites da Constituição** e efeitos **reversíveis**.

### O Motor de Propostas

Cada proposta traz: o diff campo a campo, o motivo, a evidência (com
intervalo de confiança de Wilson), a estimativa de impacto e o risco.

- Só propõe quando o **limite inferior** do intervalo de confiança já indica
  problema (amostras pequenas enganam).
- O risco **real** é calculado pela Constituição; o declarado pelo Cardinal é
  só informativo. Baixo e médio: 1 aprovação. Alto: 2 Admins diferentes.
- Depois de aprovada, `avaliar_aplicacao` compara o antes e o depois por versão.
- Tudo é versionado, tem rollback e entra numa auditoria encadeada por hash.

## O que é simulado, e o que isso significa (leia antes de tirar conclusões)

- **Os jogadores são sintéticos** (`jogadores.py`). Habilidade, paciência e
  atividade são sorteadas. Os resultados da demo mostram que **a máquina
  funciona**, não que o design de missões é bom: isso só vem de jogadores reais.
- **Os números são marcadores**: janelas, limiares, deltas, recompensas.
  Foram calibrados para o ciclo ficar visível, não para equilibrar um jogo.
- **O conteúdo inicial é deliberadamente cru** (a estrada com distância 0.9 é
  longa demais) para o Motor de Propostas ter o que corrigir.
- A demo tem uma **semana de baixa atividade** (dias 20 a 40) que provoca as
  falhas. O Cardinal não sabe o motivo; só vê pedidos falhando.
- A estimativa de impacto é uma **hipótese** (proporcionalidade) e se declara
  de baixa confiança. Na demo o previsto (0.34) ficou perto do observado (0.33),
  mas com amostra pequena isso pode ser coincidência.
- O texto das missões vem de templates. Em produção uma IA generativa poderia
  redigi-lo, sempre sobre fatos que a Simulação já definiu.

## Simplificações conhecidas

- Cada tentativa de missão se resolve em um dia (não há tentativas de vários dias).
- Não há persistência: tudo vive em memória (próximo passo natural: banco de dados).
- A privacidade é demonstrada por estrutura e testes (módulo isolado, o Cardinal
  não o importa), mas não há autenticação real nem rede.
- Há uma só necessidade por tipo ao mesmo tempo, um só recurso, duas facções.

## Próximos passos sugeridos

1. Trocar os jogadores sintéticos por um cliente simples (texto ou 2D) com
   testadores reais e a mesma API de eventos.
2. Persistência (catálogo, auditoria, telemetria) e API entre núcleo e cliente.
3. Camada de texto com IA generativa sobre fatos da simulação, validada contra
   a Constituição.
4. O simulador da ferraria (qualidade do item dependendo da técnica manual) ligado
   à economia da Vila Piloto.
5. Console do Admin de verdade (hoje é uma classe + política roteirizada na demo).

## Mapa dos arquivos

```
cardinal/
  constituicao.py   regras imutáveis, validação e risco das propostas
  modelos.py        Necessidade, Pedido, Evento, Faccao, Proposta
  catalogo.py       dados versionados + rollback + LeitorCatalogo (somente leitura)
  conteudo.py       conteúdo da Vila Piloto escrito à mão
  mundo.py          simulação determinística: economia e facções
  guilda.py         necessidades -> pedidos; classificação de pedidos vencidos
  telemetria.py     eventos anonimizados, só com consentimento, k-anonimato
  consequencias.py  falhas reais e coletivas -> mudanças no mundo
  propostas.py      automelhoria: propõe com evidência; avalia depois
  admin.py          aprovação, aprovação reforçada, rejeição, rollback
  auditoria.py      registro encadeado por hash
  privacidade.py    perfil privado, compartilhamento assinado
  jogadores.py      testadores sintéticos (o "mundo real" da demo)
  ciclo.py          orquestra um dia do ciclo
demo.py
testes/test_cardinal.py
```
