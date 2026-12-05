# Ferramentas

Instalação: `bash ferramentas/setup.sh` (cria `/opt/editor-venv`). Rodar os scripts com `/opt/editor-venv/bin/python -I <script>`.
Requer `ffmpeg`/`ffprobe` no sistema.

## `analise/`: estudo de referências e diagnóstico de brutos
| Script | Entrada → saída |
|---|---|
| `transcribe.py <video> <saida.json> <modelo>` | Whisper (`large-v3` ou `large-v3-turbo`) com tempo por palavra. Defina `HF_HUB_DISABLE_XET=1` no primeiro download do modelo. |
| `ref_visual.py <video> <prefixo>` | métricas de cada quadro (luma, contraste, saturação, Lab, nitidez, fluxo óptico, zoom) e detecção de cortes → `<prefixo>_frames.json`, `<prefixo>_shots.json` |
| `ref_sheets.py <video> <shots.json> <prefixo> <passo_s> [t0 t1]` | folhas de contato com carimbo de tempo (cabeçalho vermelho = corte) |
| `ref_strip.py <video> <t0> <n> <passo_q> <y0> <y1> <png>` | quadros consecutivos recortados, para estudar animação de texto |
| `ref_audio.py <video> <words.json> <shots.json> <saida.json>` | LUFS/LRA/pico real, voz x cama, bandas, estéreo, BPM, transientes nos cortes |
| `ref_spectro.py <video> <words.json> <shots.json> <png>` | espectrograma mel com cortes (vermelho) e fala (verde) |
| `ref_color.py <video> <frames.json>` | resumo de cor e movimento, mais tom de pele por detecção de rosto |

## `editor/`: módulos reaproveitáveis de edição
| Arquivo | Para quê |
|---|---|
| `rastrear.py <video> <saida.npz> [--modnet modelo.onnx]` | rosto (Haar), movimento de câmera (LK + RANSAC) e máscara da pessoa (MODNet) por quadro. Base para enquadramento no rosto, estabilização só do tremor e texto atrás da pessoa. |
| `sintese.py` | trilha e efeitos gerados em código (sem licença de terceiros): bumbo, palma, chimbal, caixa, baixo, pluck aditivo, pad com polyBLEP, riser, whoosh, impacto, boom, ding, pop, shimmer, "plim" de caixa registradora, reverb por convolução, sidechain, ducking pela voz |
| `grafico.py` | camadas RGBA pré-multiplicadas: texto com gradiente/sombra/brilho, cartão de vidro fosco, placa difusa, transformações (escala, desfoque), easings |

## `projetos_anteriores/`: código das edições já entregues
Servem de base reutilizável: cadeia de voz, loudnorm em 2 passagens, legendas ASS com caixa arredondada e revelação por palavra, zoom ancorado no rosto, transição de foco, desfoque de movimento, efeitos sonoros sintetizados (whoosh, impacto, ding, plim, pop, pad), cartões em PIL com pop easeOutBack, render rawvideo→x264 com tags bt709.

| Script | Projeto |
|---|---|
| `edit.py` | 01.mov, primeira versão (punch-ins, zoom-through com flash, legenda Inter Black) |
| `edit2.py` | Império Phones, checklist do upgrade (multiclipe 4K, barra de checklist, chips, banner, cartão final) |
| `edit3.py` | 01.mov, versão suave (caixa branca, foco puxado, mural de cartões com plim) |
| `edit4_muca.py` | Muca Cell, teste "medo de comprar seminovo?": rampa de velocidade na abertura, gancho dessaturado com título atrás da cabeça (MODNet), revelação de cor no drop, cartões de vidro com check, títulos em par (pesada + itálico), cartela com @ da loja, trilha sintetizada no tempo da fala |
| `edit4_muca_cartoes_chroma.py` | Os cartões de check do `edit4_muca.py` exportados sobre verde `#00FF00` (cartão opaco, sem fade, áudio com pop + "plim"): modelo para exportar elementos em chroma |
| `vinheta_imperio_logo.py` | Vinheta de final com logo recebido como imagem: recorte com sombras (P = I − (1 − a)·B), peças animadas em sequência (emblema, letras, fios), brilho no dourado, som sintetizado. `--matte` confere o recorte |
| `anim_reviews.py` | cartões animados sobre chroma verde, com "plim" |
| `faces*.py`, `transcribe2.py` | detecção de rosto e transcrição por clipe |
