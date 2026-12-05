# 03 · Especificações técnicas (números e presets)

Valores-padrão. Desvios são permitidos quando o material pede, mas precisam ser anotados na entrega.

## Formato e áreas seguras (Reels/TikTok, 1080x1920)

| Item | Valor |
|---|---|
| Resolução de entrega | 1080x1920 (9:16). Fonte 4K vira 1080x1920 com filtro antisserrilhado. Master 4K só se for pedido. |
| Taxa de quadros | A da fonte (25/30). Não converter 30↔25 sem necessidade. 60 fps só para slow motion (conformar para 30). |
| Duração-alvo | Anúncio de loja: 30–60 s. Oferta direta: 15–30 s. Educativo: até 90 s. |
| Área segura do conteúdo importante | x 90–940 px, y 220–1540 px |
| Zonas proibidas para texto | topo 0–220 px (cabeçalho), base 1540–1920 px (legenda/@ do Instagram), direita 940–1080 px a partir de y 900 (botões) |

## Ritmo

| Item | Valor |
|---|---|
| Pausa entre frases (informativo) | 0,08–0,15 s (refs: mediana 0,00–0,14 s) |
| Velocidade de fala resultante | 180–230 ppm (refs: 190–240) |
| Troca visual máxima sem novidade | 4 s (alerta a partir de 5 s) |
| Duração de plano típica | 1,5–4 s. Inserts de B-roll 0,6–1,5 s. Montagem 0,5–0,9 s. |
| Antecipação do corte | Corte 1–2 quadros antes do ataque da sílaba |
| Punch-in de jump cut | 112–125% (alternando com 100%) |
| Push-in contínuo | 2–5% por segundo, curva ease-in-out |
| Primeira palavra ou movimento | ≤ 0,2 s |
| Início da 1ª palavra de cada frase | O Whisper costuma adiantá-lo (põe a pausa dentro da palavra). Medir na envoltória de 10 ms (primeira janela acima de ~−30 dBFS depois do silêncio) antes de cortar ou sincronizar texto e drop. |
| Abertura sem fala (recuo de câmera, produto) | Rampa de velocidade 1,5–1,8x até a 1ª palavra, sem misturar quadros (misturar gera "fantasma") |

## Tipografia (1080x1920)

| Camada | Fonte | Tamanho | Estilo | Posição | Animação |
|---|---|---|---|---|---|
| Legenda corrida | Sans bold arredondada/geométrica (Inter ExtraBold, Montserrat Bold, Poppins SemiBold) | 54–64 px | branca ou creme `#F4EFE6`, sombra 0/4 px, desfoque 12 px, preto 55%. Alternativa "caixa": texto escuro em caixa branca arredondada (raio 22 px). | Centro x. y ≈ 1100–1250 (ou logo acima da cabeça quando houver faixa superior) | Troca seca. Micro-pop: escala 92→100% + alpha 0→100% em 2–3 quadros |
| Palavras por bloco | — | — | 1–3 palavras, ≤ 18 caracteres por linha, no máximo 2 linhas | — | Destaque da palavra falada: cor de destaque ou alpha 45→100% |
| Título de ênfase | Par: sans pesada condensada ou geométrica (Anton, Oswald, Bebas Neue, Montserrat Black, Inter Black) + serifada itálica ou manuscrita (Playfair Display Italic, Instrument Serif, Great Vibes) | 120–200 px (palavra principal) e 70–90% disso (palavra de apoio) | Creme + 1 destaque da marca. Sobreposição de ~25% da altura da linha entre as duas fontes. | Terço superior (y 280–700) ou sobre o peito | Fade + subida de 8–10 px + desfoque 6→0 px em 5 quadros (~170 ms). Saída em 3–4 quadros. |
| CTA final | Mesma do título | 110–160 px | Destaque da marca | Centro (y 700–1100) | Pop com overshoot (easeOutBack, 0,3 s) + impacto sonoro |

Curvas de animação: entradas com **easeOutCubic** ou **easeOutBack** (overshoot 1,4–1,7), saídas com **easeInCubic**. Nada linear, exceto rolagem constante.

## Cor (medido em 8 bits, 0–255, RGB de vídeo convertido)

| Item | Alvo | Referências |
|---|---|---|
| Ponto de preto (p1) | 8–16 (premium: 12–16) | 0–15 |
| Ponto de branco (p99) | 215–235, sem estourar pele nem produto | 212–232 |
| Luma média | 60–100, conforme o look (low-key 60–80) | 60–97 |
| Pele: ângulo de matiz Lab (atan2 b*, a*) | **45–60°** | 43–58° |
| Pele: saturação (HSV) | 30–55% | 34–66% (66% = excesso) |
| Pele: L* | 55–72 | 54–71 |
| Saturação global (média HSV ×255) | 70–100 | 73–107 |
| Dominante global (a*, b*) | −2…+6 / 0…+8, salvo look intencional | |

Ferramentas no ffmpeg (já disponíveis): `eq`, `curves`, `colorbalance`, `colortemperature`, `vibrance`, `lut3d` (.cube), `hqdn3d`/`nlmeans`/`bm3d` (ruído), `cas`/`unsharp` (nitidez), `vidstabdetect`+`vidstabtransform` (estabilização), `zscale`/`scale` com `in_color_matrix`/`out_color_matrix=bt709`.

Presets de partida:
- **Ruído de baixa luz:** `hqdn3d=2:1.5:4:3` (leve) ou `nlmeans=s=2.5:p=7:r=15` (forte, lento)
- **Nitidez final:** `cas=0.35` na resolução de entrega
- **Estabilização:** `vidstabdetect=shakiness=5:accuracy=15` → `vidstabtransform=smoothing=15:optzoom=1:zoomspeed=0.2`
- **Glow sutil (Cinema quente):** desfoque gaussiano das altas luzes (luma > 180), mistura em *screen* a 10–15%

## Áudio

### Alvos de mixagem
| Item | Valor |
|---|---|
| Master integrado | **−14 LUFS** (refs: −14,1 a −14,4; a ref de −19,7 fica baixa demais no feed) |
| Pico real | **≤ −1,0 dBTP** (duas refs estouram 0 dBTP depois da conversão do Instagram) |
| LRA | 3–7 LU (falado: 3–5) |
| Voz isolada antes da mixagem | −16 a −15 LUFS |
| Trilha sob fala | 12–16 dB abaixo da voz (curto prazo) |
| Trilha sem fala | 4–8 dB abaixo do nível da voz, subindo em 0,3–0,5 s |
| Efeitos | pico 6–10 dB abaixo do pico da voz. Impacto de revelação pode chegar a 3 dB abaixo. |
| Estéreo | voz em mono no centro. Trilha e efeitos em estéreo, com efeitos alternando esquerda/direita em ±25–35%. |

### Cadeia de voz validada (ffmpeg)
```
aresample=48000:resampler=soxr,
highpass=f=85,
afftdn=nr=8:nf=-48,                       # ruído: nr 6–12 conforme o ambiente
equalizer=f=250:t=q:w=1.1:g=-2,           # tira embolo
equalizer=f=3200:t=q:w=0.9:g=2,           # presença
equalizer=f=9000:t=q:w=0.8:g=1,           # ar
deesser=i=0.45:m=0.5:f=0.5,
acompressor=threshold=-24dB:ratio=2.6:attack=8:release=140:makeup=3dB:knee=4
```
Depois: `loudnorm` em **duas passagens** (lineares) para −16 LUFS na voz. No master: `loudnorm=I=-14:TP=-1:LRA=7` em duas passagens + `alimiter=limit=0.89:attack=3:release=50:level=false`.

Outras ferramentas disponíveis: `anlmdn` (ruído mais forte), `adeclick`, `arnndn` (precisa do arquivo de modelo), `speechnorm`, `dynaudnorm`, `sidechaincompress` (ducking: `threshold=0.04:ratio=8:attack=15:release=300`), `aexciter` e `rubberband` (aceleração sem mudar o tom).

### Trilha por objetivo
| Objetivo | Estilo | BPM |
|---|---|---|
| Oferta/data (Black, lançamento) | pop/eletrônico animado, batida marcada | 115–130 |
| Institucional/confiança | corporativo moderno, piano + batida leve | 95–110 |
| Autoridade/educativo | lo-fi / chill hip-hop | 80–95 |
| Esquete de humor | trilha leve e "travessa", pausas cômicas | 100–120 |
| Premium/produto | cinematográfico minimalista, pulsos graves, risers | 90–110 |
| Emoção/depoimento real | piano e cordas suaves | 70–90 |

### Efeitos e trilha sintetizados (sem custo de licença)
Módulo `ferramentas/editor/sintese.py`: whoosh, swish, impacto, boom, ding/plim, pop, shimmer, "plim" de caixa registradora, riser, sucção reversa, prato; e trilha completa (bumbo, palma, chimbal, caixa, baixo, pluck, pad, reverb, sidechain, ducking pela voz).
- Trilha no tempo da fala: escolher o BPM para que um número inteiro de tempos caia entre a revelação (drop) e a cartela (ex.: 33 tempos ≈ 121 BPM).
- Tirar sub-grave abaixo de ~40 Hz e baixar 3–4 dB abaixo de 75 Hz: celular não reproduz e isso rouba volume da normalização.
- Música ~12 dB abaixo da voz (RMS) durante a fala, com recorte de −3,5 dB em 2,5 kHz; sobe +6 dB na cartela.
- Não confiar no `showspectrumpic` com escala log para achar tons: conferir a energia por banda com FFT.

## Exportação

| Item | Valor |
|---|---|
| Vídeo | H.264 High, `-preset slow -crf 17-19 -maxrate 14M -bufsize 28M`, `yuv420p`, 1080x1920 |
| Cor | `-colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv` + conversão explícita `out_color_matrix=bt709:out_range=tv` |
| Áudio | AAC 48 kHz estéreo, 192–320 kbps |
| Contêiner | MP4 com `-movflags +faststart` |
| Alternativas | MOV ProRes 4444 com alfa (`prores_ks -profile:v 4444 -pix_fmt yuva444p10le`) para animações sobrepostas. Chroma: ver "Exportação em chroma key" abaixo. |
| Nome do arquivo | `<cliente>_<tema>_<versão>.mp4` (ex.: `liderphones_black_v1.mp4`) |

### Exportação em chroma key (elemento para o cliente sobrepor no CapCut etc.)
- Verde **`#00FF00`**, não `#00B140`. Medido no recorte (distância U/V normalizada, como no `chromakey` do ffmpeg): o `#00FF00` fica a 0,37 de todas as cores dos cartões (cinza escuro, branco, dourado); o `#00B140` fica a 0,22. Com tolerância 0,30, o `#00B140` apagou os cartões escuros e o dourado; o `#00FF00` saiu limpo de 0,12 a 0,30.
- Nada semitransparente sobre o verde: vidro fosco vira cartão **opaco** no tom médio do vidro, sem sombra nem brilho difuso. Entradas e saídas por escala/deslize, **sem fade** (cada quadro de fade vira um cartão esverdeado depois do recorte).
- Mesma conversão de cor da entrega (`scale=out_color_matrix=bt709:out_range=tv`); sem ela o verde decodifica como (0,215,0). Conferir o verde decodificado num canto do quadro.
- Quadro cheio 1080x1920 com o elemento na posição da edição, H.264 CRF 12. Áudio com os efeitos do elemento (pico −6 dBFS), para o cliente silenciar se não quiser.
- QC: recortar com `chromakey=0x00FF00:<0,12 e 0,30>:0.04` sobre um quadro real e olhar a borda e o dourado. Não usar `despill` no teste: ele puxa o dourado para laranja.
