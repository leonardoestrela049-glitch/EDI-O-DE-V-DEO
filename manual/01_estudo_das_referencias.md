# 01 · Estudo das referências

Pasta estudada: pasta de referências do cliente no Google Drive (4 Reels baixados via SaveClip; o link fica com o cliente).
Data do estudo: 05/12/2026.

## Como o estudo foi feito

Cada vídeo foi baixado e processado por completo, imagem e áudio:

| Etapa | Ferramenta | O que gerou |
|---|---|---|
| Ficha técnica | `ffprobe` | resolução, fps, codecs, bitrate |
| Quadro a quadro | `ferramentas/analise/ref_visual.py` | luma, contraste, saturação, cor (Lab), nitidez e fluxo óptico de **todos** os quadros; detecção de cortes |
| Folhas de contato | `ref_sheets.py` | 1 quadro/s do vídeo inteiro + 8 quadros/s nos 3 primeiros segundos (gancho) |
| Animações | `ref_strip.py` | quadros consecutivos (30 fps) das entradas de títulos e legendas |
| Fala | `transcribe.py` (Whisper large-v3) | transcrição com tempo de cada palavra |
| Áudio | `ref_audio.py` + `ref_spectro.py` | LUFS, LRA, pico real, bandas da voz, estéreo, BPM, transientes nos cortes, espectrograma anotado |
| Cor de pele | `ref_color.py` | matiz, saturação e ângulo Lab da pele (rostos detectados a 2 quadros/s) |

**Limites da amostra:** os arquivos são cópias do Instagram em 720x1280, H.264 de ~1 Mbps e AAC de 48 a 76 kbps.
Por isso a nitidez fina, o ruído e tudo acima de 16 kHz no áudio não refletem o master original.
Proporções, tempos, estrutura, cor média e loudness são confiáveis.

## Quadro comparativo (medido)

| Métrica | Ref 1 (criador, tutorial CapCut) | Ref 2 (Muca Cell, esquete Black) | Ref 3 (Carvalho, iPhone 18 Pro Max) | Ref 4 (Em Imports, institucional) |
|---|---|---|---|---|
| Duração | 89,6 s | 62,4 s | 48,5 s | 43,2 s |
| Trocas fortes de plano | 24 | 17 | 15 | 12 |
| Duração média / mediana do plano | 3,7 s / 1,8 s | 3,7 s / 2,3 s | 3,2 s / 3,3 s | 3,6 s / 2,5 s |
| Primeira palavra | 0,00 s | 3,40 s (abre com ação) | 0,00 s | 0,00 s |
| Velocidade da fala | 239 ppm | 120 ppm (esquete) | 218 ppm | 190 ppm |
| Pausa mediana entre frases | 0,14 s | 0,29 s | 0,11 s | 0,00 s |
| Loudness integrado | −14,3 LUFS | −14,4 LUFS | −14,1 LUFS | −19,7 LUFS |
| Faixa dinâmica (LRA) | 6,6 LU | 7,9 LU | 2,8 LU | 4,2 LU |
| Pico real | +0,8 dBTP | +1,1 dBTP | −1,2 dBTP | 0,0 dBTP |
| Andamento da trilha | ~89 BPM (lo-fi) | ~117 BPM | ~103 BPM | ~144 BPM |
| Luma média (0–255) | 76 (low-key) | 97 | 60 (low-key) | 88 |
| Ponto de preto / branco (p1 / p99) | 9 / 212 | 0 / 225 | 15 / 224 | 12 / 232 |
| Saturação média | 102 | 107 | 85 | 73 |
| Pele: matiz / saturação / ângulo Lab | 22° / 45% / 58° | 22° / 66% / 57° | 14° / 34% / 43° | 16° / 55% / 52° |
| Cortes com transiente sonoro | 83% | 56% | 100% | 91% |
| Cortes na batida (≤80 ms) vs acaso | 35% vs 23% | 31% vs 30% | 36% vs 26% | 45% vs 37% |

**Conclusões que saem dos números**

1. Nos vídeos falados (1, 3 e 4) **as pausas foram praticamente eliminadas**: mediana de 0 a 0,14 s entre frases e 190 a 240 palavras por minuto. É bem mais rápido que a fala natural (150 a 170 ppm). Ou seja, corte de respiração e, provavelmente, aceleração de 5 a 10%.
2. O corte segue **a fala, não a música**: a proporção de cortes na batida fica perto do acaso. A trilha é cama. Sincronizar com a batida só faz diferença em montagens rápidas e vinhetas.
3. **Quase todo corte tem um transiente sonoro** (whoosh, pop, impacto ou o ataque da própria fala), e nas transições para tela ou gráfico as altas frequências sobem de 10 a 23 dB.
4. **Master em −14 LUFS** é o padrão. Dois dos vídeos estouram 0 dBTP depois da conversão do Instagram, por isso a margem de −1 dBTP é obrigatória.
5. **A pele fica sempre entre 43° e 58° de ângulo Lab** (laranja-pêssego). A Ref 2 passa do ponto na saturação da pele (66%), porque o HDR nativo do iPhone foi empurrado demais.

---

## Ref 1 · Criador de conteúdo: "colorizar no CapCut" (89,6 s)

**Tipo:** educativo/autoridade, com 2 câmeras, gravação de tela e montagem. **Objetivo:** comentário com palavra-chave ("COR"), compartilhamento e seguir.

### Linha do tempo
| Tempo | Bloco | O que acontece | Por quê |
|---|---|---|---|
| 0,0–2,4 | Gancho | Fala começa no quadro 0: *"Eu acho que depois de hoje você não vai mais querer usar o filtro de CapCut nos seus vídeos."* Câmera A em plano médio, com **cartões de vidro 3D flutuando** (prévias de filtros) ao redor e alguns atrás dele. | Afirmação contrária e promessa logo de cara. O elemento 3D quebra o padrão visual no primeiro segundo. |
| 2,4–2,6 | Transição | Gesto rápido dele vira corte para um enquadramento mais fechado, com o movimento camuflando o corte. | Corte no movimento (match on action). |
| 2,5–4,2 | Título | "usar **filtros** de capcut" em três famílias de fonte: sans condensada creme, serifada itálica vermelha. | Destaca a palavra-chave e dá cara "editorial". |
| 4,2–8,3 | Promessa | *"…a forma mais profissional de colorizar…"*, com o título "**colorizar** os seus vídeos" (verde + serifada). | A segunda frase reforça o benefício. |
| 8,3–14,1 | Troca de câmera | Câmera B: contra-plongée com grande-angular e o celular em primeiro plano, a mão invadindo a lente. Título "ferramenta *básica*" com o logo do CapCut. | Quebra de padrão por ângulo, com profundidade e energia. |
| 14,1–21,9 | Contexto | Explica Log. Um cartão de imagem "perfil de cor LOG" fica **atrás da cabeça** (camadas de profundidade). | Ilustra o substantivo técnico na hora em que ele é dito. |
| 21,9–55,5 | Tutorial | Gravação de tela dentro de um **celular em 3D inclinado** sobre fundo azul desfocado. A legenda amarela acompanha palavra a palavra e há degradês sobre as curvas destacando a área mexida. Planos de 3,5 a 10 s. | Tela "chapada" é chata. A mockup 3D e o fundo vivo mantêm o valor de produção. |
| 55,5–56,4 | Interrupção | **Close extremo de perfil** por 0,9 s: *"Agora quer ver uma mágica?"* | Pausa dramática que reengaja antes do clímax. |
| 56,4–63,2 | Tutorial | Efeito "suave" (glow). | |
| 63,2–71,2 | Virada e CTA | *"Mas que tal você pular todo esse caminho…"*, com **montagem rápida de B-roll** (0,5 a 0,9 s por plano: paisagem em tríptico, outras pessoas, caderno, LEGO) e o título fixo "**DIRETO** *da gravação do iphone*" atravessando os cortes. Depois "comenta **"COR"**" sobre a interface da câmera do iPhone (Apple Log OFF→ON). | A aceleração do ritmo marca o clímax. O título fixo dá continuidade enquanto a imagem troca. |
| 71,2–78,0 | Reforço | Câmera B: "mesmo em **LOG**", "excelente mesmo no *celular*". | |
| 78,0–89,6 | CTAs finais | Câmera A: compartilhar com um amigo, depois "**não esquece** *de nos seguir*". Termina sem logo, com *"a gente se vê no meio do caminho"*. | Vários CTAs em sequência. O final aberto favorece o loop. |

### Assinatura visual
- **Cor:** low-key quente (luma 76), com práticas âmbar no fundo, sombras azuladas e altas luzes amornadas. O próprio vídeo ensina: curva em S, curva vermelha puxando as sombras para baixo e curva azul puxando os realces para baixo. Leve *glow* nas altas luzes. Pretos profundos (9) e brancos contidos (212), num rolloff de cinema.
- **Legenda corrida:** sans bold itálica **amarela** (~#F2C400) com sombra suave, 1 a 2 palavras por vez, a ~60% da altura e pequena (≈3% da altura do quadro).
- **Títulos de ênfase:** dupla tipográfica de sans condensada pesada em creme (#F0E6D2) com serifada itálica fina (amarela, vermelha ou verde). A palavra serifada entra **subindo de 6 a 10 px com fade e desfoque→nitidez em 5 quadros** (~170 ms), sobreposta à palavra principal.
- **Áudio:** cama lo-fi contínua (~89 BPM) com bumbo marcado, ruído/riser no fim do gancho (2,5–4 s) e sons "digitais" na entrada da tela (21,5 s). A voz é contínua, sem nenhum silêncio maior que 1 s.

### Aproveitar / evitar
- ✅ Câmera B com objeto em primeiro plano, close extremo como interrupção, mockup 3D para gravação de tela, título fixo sobre montagem rápida, CTA com palavra-chave.
- ⚠️ São 89 s: longo para anúncio. Funciona porque é conteúdo educativo. Para loja, o alvo é 30 a 60 s.

---

## Ref 2 · Muca Cell: esquete "Esquenta Black" (62,4 s)

**Tipo:** esquete de humor com oferta (loja de iPhones). **Objetivo:** visita à loja e lembrança da marca.

### Linha do tempo
| Tempo | Bloco | O que acontece | Por quê |
|---|---|---|---|
| 0,0–0,25 | Entrada | **Zoom-blur radial** do close para o plano aberto, com whoosh. | Movimento no quadro 1. Sem ele, os 3 s sem fala que vêm depois perderiam gente. |
| 0,25–3,4 | Ação | Vendedora digita, o iPhone está na mesa e ela pega o aparelho. Só trilha e ambiente. | Cria expectativa: "o que vai acontecer?" |
| 3,4–8,8 | Conflito | Ligação. A voz do cliente sai com som de telefone e uma **forma de onda verde passa atrás da cabeça dela** (máscara de pessoa): *"Não vou fechar não, vou esperar a Black Friday."* | Torna visível quem fala fora de quadro. A camada atrás da pessoa dá profundidade. |
| 8,8–14,9 | Desenvolvimento | Plano mais fechado: *"Fala cara, beleza? Quanto que vai estar o iPhone na Black?"* | |
| 14,9–15,1 | Transição | Zoom-blur para o salão da loja (balões dourados e vermelhos). | Troca de cenário com energia. |
| 16–18 | Recurso gráfico | **Notificação estilo iOS**: "Cliente indeciso · agora · *Só compro na Black Friday, antes disso não compensa!*" | Formato nativo do celular, entendido na hora. |
| 19–23,4 | Repetição | Outra ligação: *"Até que o valor tá bom, mas eu vou esperar a Black."* | Regra de três: o padrão se repete. |
| 23,4–28,5 | Clímax cômico | "Vai ter Black?" ×5, com **push-ins progressivos no rosto** (close cada vez mais fechado) e riser crescendo. | Exagero cômico. O zoom acompanha a irritação dela. |
| 28,5–34,2 | Virada | Close no calendário: ela circula **6 de novembro** com marcador vermelho. Sem fala, só trilha baixa. | Silêncio = decisão. A informação (data) aparece por imagem. |
| 34,2–42,2 | Resolução | *"Se é black o que eles querem, é black o que eles vão ter."* Colega: *"E você vai antecipar?"* *"Mais do que isso, eu vou esquentar ela."* Push-in com **contorno branco** recortando a pessoa (42 s). | Frase de efeito, com o contorno dando ênfase gráfica. |
| 42,2–54,5 | Oferta | Plano aberto na loja, falando para a câmera: *"iPhones com preço baixo, brindes exclusivos e o melhor de tudo, um brinde surpresa onde você pode levar um iPhone a mais. Vem pra melhor, vem pra Muca Cell."* | Pilha de oferta em 3 itens, com o melhor no fim. CTA rimado. |
| 54,5–62,4 | Vinheta | **Flash branco**, depois traços de luz desenhando o contorno de um iPhone, o monograma com brilho e o logo dourado com slogan. Risers varrendo e impacto. | Assinatura da marca com som próprio. |

### Assinatura visual
- **Cor:** iPhone nativo empurrado, com saturação alta (107), pretos esmagados (0), dominante amarela (b* +13) e pele saturada demais (66%). Passa energia, mas fica no limite. **Não copiar a saturação.**
- **Legenda:** sans semibold **creme/branca** com sombra suave, minúsculas, sem pontuação, acumulando palavra a palavra até 2 linhas, entre 60 e 75% da altura. Estética "nativa" de celular.
- **Áudio:** trilha com batida clara (~117 BPM) mais alta que nos vídeos falados, porque há longos trechos sem fala. Whoosh nas transições, riser nas repetições e na vinheta, e tom sustentado de "chamada".

### Aproveitar / evitar
- ✅ Estrutura de esquete (conflito do cliente → virada → oferta), notificação iOS, forma de onda atrás da pessoa, push-in cômico progressivo, data e oferta por imagem, vinheta com som próprio.
- ⚠️ Saturação e preto esmagado em excesso. Legendas pequenas demais para ler sem som.

---

## Ref 3 · Carvalho: "iPhone 18 Pro Max = câmera profissional" (48,5 s)

**Tipo:** demonstração de produto com apresentadora. **Objetivo:** comentário ("o que você mais grava") e salvar.

### Linha do tempo
| Tempo | Bloco | O que acontece | Por quê |
|---|---|---|---|
| 0,0–4,2 | Gancho | *"Esse celular aqui está muito mais perto de ser uma câmera profissional do que você imagina."* **Faixa superior** (~35% do quadro) com o render do iPhone. Em 2,1 s o render desfoca e uma **câmera DSLR em PNG surge crescendo** em "câmera profissional". | Afirmação ousada, com a imagem traduzindo a comparação palavra a palavra. |
| 4,2–6,1 | Prova prometida | Jump cut com reenquadramento (mais aberto): *"E eu vou te provar em 30 segundos."* | Prazo cria contrato de retenção. |
| 6,1–11,5 | Item 1 | "Abertura variável": macro animado do diafragma na faixa superior, depois render explodido da câmera. | Ilustra o termo técnico no momento exato. |
| 11,5–16,5 | Prova visual | **Tela branca com cartão de foto flutuando e sombra**: noite granulada vs. noite bonita, com a legenda dentro do cartão. | Mudança total de fundo = interrupção de padrão. |
| 17,1–21,4 | Item 2 | "Controle de exposição e foco": a apresentadora **desfocada ao fundo** e duas telas de iPhone na frente. | Inverte a hierarquia: o produto ganha o foco. |
| 21,4–22,5 | Item 3 | "Terceiro, zoom": grade 1X/40X/50X da lua com seta vermelha. | |
| 22,5–26,5 | Exemplo | Foto de estádio/show na faixa superior: "fundo do evento". | Situação real do cliente. |
| 26,5–33,0 | Item 4 | Modo Cinema 4K60 com gravação de tela da edição. | |
| 33,0–36,5 | Ancoragem de preço | Punch-in: *"Agora pensa comigo, quanto custa um equipamento que faz tudo isso?"*, com legenda em **dois tamanhos** ("quanto custa" pequeno, "UM EQUIPAMENTO" grande). | Pergunta retórica, com a ênfase tipográfica na palavra de valor. |
| 36,5–40,7 | Oferta | *"iPhone 18 Pro Max já está aqui na Carvalho."* | Nome do produto e da loja juntos. |
| 40,7–48,5 | CTA | *"Comenta aqui o que você mais grava…"* e *"Salva esse vídeo, você vai querer rever."* | CTA de engajamento (comentário + salvar). |

### Assinatura visual
- **Câmera:** um único plano médio travado, fundo desfocado com o letreiro luminoso da loja (anel amarelo) e balcão. Os jump cuts **alternam a escala** (aberto ↔ fechado) para esconder cortes e marcar ênfase.
- **Cor:** limpa e premium. Low-key (60), **pretos levemente levantados (15)**, pele rosada natural (34% de saturação) e leve tendência magenta. Nada exagerado.
- **Legenda:** sans **bold arredondada branca** com sombra suave, 1 a 3 palavras, troca seca entre blocos e entrada com micro-pop (escala 90→100% e desfoque→nítido em 2 quadros). Fica logo acima da cabeça quando a faixa superior está ativa, ou no peito.
- **Áudio:** voz contínua (pausa mediana de 0,11 s) e muito comprimida (**LRA 2,8 LU**), com cama discreta (~103 BPM) e transiente em 100% dos cortes.

### Aproveitar / evitar
- ✅ Faixa superior ilustrativa (layout "apresentador + gráfico"), lista numerada ("Primeiro, Segundo, Terceiro"), PNG que surge na palavra, cartões com sombra sobre fundo branco, inversão de foco, ancoragem de preço com pergunta, legenda de dois tamanhos.

---

## Ref 4 · Em Imports: "1 minuto e meio para te convencer" (43,2 s)

**Tipo:** institucional, com argumentos numerados e prova social. **Objetivo:** confiança e visita/compra.

### Linha do tempo
| Tempo | Bloco | O que acontece | Por quê |
|---|---|---|---|
| 0,0–0,5 | Abertura | **Porta se abrindo** (a câmera atrás da porta) revela a apresentadora: transição física. | Movimento e "entrada na loja" no primeiro quadro. |
| 0,5–5,0 | Gancho | *"Eu tenho um minuto e meio pra te convencer do porquê comprar o seu novo produto Apple aqui na Em Imports."* **Tipografia cinética** na frase toda: "eu / **tenho**" (fina + black), "**minuto** e meio", "pra te *Convencer*" (manuscrita), "do *porquê*", "comprar", "o seu novo produto **apple**", com um elemento 3D vermelho e cliques de digitação sincronizados. | Prazo explícito e texto vivo palavra a palavra. |
| 5,0–6,3 | Contraste | **Preto e branco** em close: *"E não é só por conta do preço."*, com tom grave sustentado. | A cor vira significado: P&B para "objeção". |
| 6,3–6,5 | Transição | 3 quadros de transição rápida com whoosh. | |
| 6,5–10,1 | Argumento 1 | Novo cenário (parede verde e logo dourado): *"Primeiro, você não está comprando de um perfil que surgiu ontem na internet."* | Ataca o medo de golpe. |
| 10,1–17,9 | **Prova social real** | No sofá: *"Temos loja física aqui na Avenida Paulista"* com o **cartão da foto do prédio**, *"Mais de 60 mil seguidores"* com o **print do perfil do Instagram**, *"avaliação 5 estrelas no Google"* com o **print do Google Maps (5,0 · 286 avaliações)**. Os cartões ficam **atrás da cabeça** dela. | Credibilidade com evidência verificável. |
| 18,0–27,3 | Argumento 2 | Motion graphics em **fundo bege**: "*Segundo:* **Variedade**", "Trabalhamos **com**:" e PNGs de produtos (iPhones, novos, MacBook, iPad), depois "**diversos** outros produtos **apple**" e "todos com **garantia!**". | Pausa visual do rosto. Organiza a lista de produtos. |
| 27,3–34,9 | Objeção de preço | Segurando a maquininha: *"Quer parcelar? Também dá: … até 18 vezes … e ainda te auxiliamos na transferência de arquivos."* | Objeto real reforça a fala. |
| 34,9–40,1 | Fechamento | Corredor da loja: "por **preço**, **segurança** *e* **qualidade**: o seu próximo **iphone** é aqui na…" e o **logo animado** aparece. | Resumo em 3 palavras-chave mais a marca. |
| 40,1–43,2 | Espelho | **Porta se fechando**, com a trilha caindo e som de porta. | Moldura: abre e fecha na porta. |

### Assinatura visual
- **Cor:** contida (saturação 73, a mais baixa), ambiente frio/ciano com pele quente natural e P&B usado como recurso narrativo.
- **Tipografia:** geométrica (estilo Montserrat/Poppins) misturando **fina + black** na mesma linha, manuscrita para palavras emocionais e legenda corrida **fina e discreta** a ~55% da altura.
- **Áudio:** −19,7 LUFS (mais baixo que o ideal), trilha animada (~144 BPM), cliques de digitação na tipografia, tom sustentado no P&B e porta/ambiente no final.

### Aproveitar / evitar
- ✅ Transição física (porta), moldura de abertura e fechamento, P&B para a objeção, argumentos numerados, **prova social com prints reais**, motion graphics de catálogo, resumo em 3 palavras com o logo.
- ⚠️ O master está baixo (−19,7 LUFS): no feed, perde volume para os vídeos vizinhos. A legenda fina some em telas pequenas.

---

## Padrões que se repetem nas 4 referências

1. **A fala começa no quadro 0**, ou a imagem se move no quadro 0 quando a abertura é muda.
2. **Gancho = afirmação ousada + contrato** ("depois de hoje você não vai mais…", "vou te provar em 30 segundos", "tenho um minuto e meio pra te convencer"), ou conflito do cliente na esquete.
3. **Toda afirmação concreta é ilustrada na hora em que é dita**: câmera DSLR, lua com zoom, estádio, print do Instagram, print do Google, foto da fachada, PNG do produto.
4. **Lista numerada** (Primeiro, Segundo, Terceiro) segura a atenção até o fim.
5. **Algo muda na tela a cada 2 a 4 s**: corte, punch-in, gráfico, B-roll ou título.
6. **Camadas de profundidade**: gráficos e cartões atrás da pessoa (3 de 4 vídeos), o que exige máscara de segmentação.
7. **Duas camadas de texto**: legenda corrida pequena e sincronizada, mais títulos grandes de ênfase com par tipográfico.
8. **CTA explícito nos últimos 5 a 10 s**: comentário com palavra-chave, salvar, compartilhar, seguir ou "vem pra loja", às vezes vários em sequência.
9. **Encerramento com assinatura**: vinheta de logo com som (Ref 2), logo animado na frase final (Ref 4) ou loop aberto (Ref 1).
10. **Som em todo corte**, voz sempre na frente e cama musical contínua.
