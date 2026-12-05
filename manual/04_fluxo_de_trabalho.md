# 04 · Fluxo de trabalho: do bruto à entrega

Executado automaticamente a cada vídeo bruto recebido, sem precisar de nova explicação.

## 0. Preparação do ambiente
```bash
bash ferramentas/setup.sh             # cria o venv com as bibliotecas (se o ambiente ainda não tiver)
```
Pastas de trabalho (fora do repositório, porque vídeo não vai para o Git):
```
<scratchpad>/<projeto>/bruto/     # originais baixados. SOMENTE LEITURA.
<scratchpad>/<projeto>/trabalho/  # cópias, áudios intermediários, legendas, prévias
<scratchpad>/<projeto>/entrega/   # arquivo final
```

## 1. Recebimento
1. Baixar do link do Drive (arquivo: `drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t`; pasta: listar IDs via `drive.google.com/embeddedfolderview?id=<ID_PASTA>`).
2. `ffprobe` de cada arquivo: resolução, fps, codec, HDR/Log (transferência `arib-std-b67`/`smpte2084`/Apple Log), rotação e duração.
3. `chmod a-w bruto/*` para garantir que os originais não sejam tocados.

## 2. Diagnóstico (automático)
| Análise | Comando |
|---|---|
| Transcrição com tempo por palavra | `python -I ferramentas/analise/transcribe.py <video> <saida.json> large-v3` |
| Quadro a quadro + cortes | `python -I ferramentas/analise/ref_visual.py <video> <prefixo>` |
| Folhas de contato | `python -I ferramentas/analise/ref_sheets.py <video> <shots.json> <prefixo> 1.0` |
| Áudio (loudness, ruído, bandas) | `python -I ferramentas/analise/ref_audio.py <video> <words.json> <shots.json> <saida.json>` |
| Cor e pele | `python -I ferramentas/analise/ref_color.py <video> <frames.json>` |

Saída: lista de problemas (tropeços, pausas, ruído, exposição, balanço de branco, tremor) e mapa das falas.
Atenção: o Whisper pode errar o início depois de contagem regressiva ou silêncio. Nesses casos, cortar o trecho e retranscrever com VAD.

## 3. Roteiro de edição (EDL)
1. Escolher as tomadas (seção 3 de `02_manual_de_edicao.md`).
2. Montar a estrutura (gancho → contexto → desenvolvimento → prova → oferta → CTA).
3. Gerar a EDL em JSON: lista de trechos `{fonte, entrada, saída, escala, ancora_zoom, transição}` e lista de eventos gráficos e sonoros `{tempo, tipo, conteúdo}`.
4. Ajustar as pausas para os alvos de `03`.

## 4. Plano visual e sonoro
Para cada frase do roteiro, decidir:
- enquadramento (100% / 112–125% / push-in), com âncora no rosto (detecção de rosto)
- ilustração (PNG, print real, B-roll, gravação de tela) quando houver substantivo concreto
- título de ênfase (2–6 por vídeo)
- efeito sonoro de cada transição e entrada gráfica

## 5. Produção
| Etapa | Implementação |
|---|---|
| Decodificação e recorte | ffmpeg → numpy (rgb24). Fonte 4K: decodificar em 1620x2880 com pré-filtro gaussiano para o downscale. |
| Zoom e reenquadramento | `cv2.warpAffine` com âncora no rosto e easing. Desfoque de movimento por média de subquadros nas transições. |
| Cor | filtros ffmpeg (`eq`, `curves`, `colorbalance`, `lut3d`) ou matrizes em numpy. Conferir a pele com `ref_color.py`. |
| Legendas e títulos | ASS (libass) para legendas, com desenho `\p1` para caixas arredondadas. PIL (supersample 2x) para cartões, prints e PNGs compostos com alfa pré-multiplicado. |
| Profundidade (atrás da pessoa) | máscara de segmentação por quadro (ver "Ferramentas a instalar") → composição em 3 camadas |
| Áudio | cadeia de voz (`03`), trilha com ducking, efeitos sintetizados ou licenciados, loudnorm em 2 passagens |
| Codificação | x264 conforme `03`, áudio AAC, `faststart` |

## 6. Prévia
Antes do render final: folha de contato de 12–24 quadros nos pontos críticos (gancho, transições, títulos, CTA) para conferir enquadramento, legenda e cor.

## 7. Controle de qualidade
Rodar o `05_checklist_qc.md` inteiro. Inclui retranscrever o vídeo final e comparar com as legendas, medir loudness e pico, e revisar quadros.

## 8. Entrega
- Enviar o arquivo final com resumo curto: duração, o que foi feito e decisões criativas que vale o cliente saber.
- Registrar no `06_historico_e_aprendizados.md`: projeto, versão, feedback recebido e regra aprendida.
- Vídeos **não** vão para o repositório. Os originais continuam no Drive do cliente.

## Ferramentas instaladas e a instalar
| Ferramenta | Situação | Uso |
|---|---|---|
| ffmpeg 6.1 (x264/x265/ProRes/SVT-AV1, libass, vidstab, lut3d, loudnorm, afftdn, deesser, sidechaincompress, rubberband, frei0r, libplacebo) | ✅ no sistema | tudo de vídeo e áudio |
| Python 3.13 + numpy, OpenCV 4 (headless < 5), Pillow | ✅ via `setup.sh` | composição, detecção de rosto, gráficos |
| faster-whisper (large-v3 / large-v3-turbo) | ✅ via `setup.sh` (modelo baixado do Hugging Face) | transcrição PT-BR com tempo por palavra |
| librosa | ✅ via `setup.sh` | BPM, batidas, transientes |
| Fontes Inter / Inter Display | ✅ no sistema | legendas e títulos |
| Fontes do par editorial (Anton, Bebas Neue, Playfair Display, Instrument Serif, Montserrat, Poppins, Great Vibes) | ⏳ precisa liberar `fonts.googleapis.com` e `fonts.gstatic.com` ou receber os arquivos | títulos de ênfase |
| Segmentação de pessoa (ONNX, ex.: BiRefNet/MODNet via Hugging Face) | ⏳ a instalar | textos e cartões atrás da pessoa, contorno recortado |
| Locução com IA PT-BR (ElevenLabs) | ⏳ precisa de chave de API (pedida pelo formulário seguro, nunca no chat) | narração, chamadas comerciais |
| Trilhas licenciadas | ⏳ biblioteca do cliente (Epidemic, Artlist, etc.) ou geração com licença comercial | trilha sonora |
