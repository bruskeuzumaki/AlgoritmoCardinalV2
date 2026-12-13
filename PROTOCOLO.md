# Protocolo de entrada (versão 1)

O cliente (qualquer um: navegador, Unity, Unreal, headset de VR) manda **o que a mão fez**, nunca o que
aconteceu. O servidor traduz para o log de gestos (`cardinal/combate_gestos.py`) e reproduz a luta do zero.
Implementação: `cardinal/protocolo.py` (tradução) e `cardinal/servico.py` (API).

## Espaço
- `x` de -1 (esquerda) a 1 (direita); `y` de -1 (topo) a 1 (chão). 1 unidade ≈ 1 m. Limite: |valor| ≤ 1,5.
- `t`: segundos desde o início da luta, no relógio do cliente.
- Três faixas de ataque do monstro: esquerda (x < -1/3), centro, direita (x > 1/3).

## Entradas
| tipo | campos | significado |
|---|---|---|
| `traco` | `pontos: [[x,y,t],...]`, `habilidade?` | começa no chão (`y ≥ 0,55`): **esquiva** para o lado do arrasto. Com `habilidade`: o desenho é conferido com o gesto dela (precisão 0..1). Senão: **golpe** (velocidade = comprimento/duração, no máximo 12 m/s; a mira é calculada pelo servidor contra o ponto fraco) |
| `toque` | `t, x, y` | **aparar** na faixa do toque |
| `defesa` | `t, acao: esquivar\|aparar, lado: -1\|0\|1` | teclado, voz, botão, câmera |

O servidor **ignora** qualquer campo extra (`mira`, `dano`, `venceu`...): o cliente não escolhe o resultado.

## API (HTTP + JSON)
| rota | corpo | resposta |
|---|---|---|
| `GET /api/mundo` | | dia, zonas (monstros disponíveis, maré, estouro, mutação), solares, últimas notícias. Nada privado. |
| `GET /api/regras` | | gestos desenhados e presets |
| `GET /api/eventos` | | SSE: rumores, marés, estouros, mutações, feitos |
| `POST /api/jogador` | `{preset}` | `{token, perfil}` |
| `POST /api/treino/iniciar` | `{token, licao}` | uma lição do treino (`golpe`, `esquiva`, `aparo`, `habilidade`, `final`): mesmo combate, ritmo lento, sem XP, drops nem efeito no mundo. O retrato traz `licao: {progresso, meta, cumprida}` e `desfechos` dos ataques (`esquivou`, `aparou`, `levou`); quem decide que a lição foi cumprida é o servidor. |
| `POST /api/luta/iniciar` | `{token, zona, chefe?}` | semente, monstro, parâmetros do ponto fraco, regras |
| `POST /api/luta/entradas` | `{token, luta, entradas:[...]}` | **retrato** reproduzido pelo servidor: vida, fôlego, calor, recargas, ataques que vêm aí, dano, entradas traduzidas |
| `POST /api/luta/concluir` | `{token, luta}` | veredito final, drops, XP; o abate tira um monstro do território |

Enviar `entradas: []` serve de batimento cardíaco para receber o retrato.

## O que o servidor recusa (HTTP 422)
Ação datada do futuro (> 0,6 s à frente do relógio do servidor) ou do passado (> 0,4 s atrás, para ninguém
reagir ao resultado), pontos fora do alcance do braço, tempo fora da luta, tipo desconhecido, habilidade que o
personagem não tem, traço longo demais para um gesto. Ações com intervalo menor que 0,25 s são descartadas
(um braço humano não age mais rápido). Um lote recusado não deixa rastro na luta.

## Voz
O reconhecimento é do navegador (pt-BR); o dicionário (`esquiva esquerda`, `apara no centro`...) está em
`comando_de_voz` e no cliente.

## Ajuda de aprendizado
As primeiras 5 lutas reais têm aviso mais longo (+0,5 s na primeira, menos a cada luta; some na sexta) e o primeiro ataque demora mais.
A resposta de `/api/luta/iniciar` traz `ajuda_de_aprendiz` (s extras de aviso). Só o tempo muda: as regras de defesa são as mesmas.
