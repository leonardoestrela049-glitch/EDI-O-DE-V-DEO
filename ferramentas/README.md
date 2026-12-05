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

## `projetos_anteriores/`: código das edições já entregues
Servem de base reutilizável: cadeia de voz, loudnorm em 2 passagens, legendas ASS com caixa arredondada e revelação por palavra, zoom ancorado no rosto, transição de foco, desfoque de movimento, efeitos sonoros sintetizados (whoosh, impacto, ding, plim, pop, pad), cartões em PIL com pop easeOutBack, render rawvideo→x264 com tags bt709.

| Script | Projeto |
|---|---|
| `edit.py` | 01.mov, primeira versão (punch-ins, zoom-through com flash, legenda Inter Black) |
| `edit2.py` | Império Phones, checklist do upgrade (multiclipe 4K, barra de checklist, chips, banner, cartão final) |
| `edit3.py` | 01.mov, versão suave (caixa branca, foco puxado, mural de cartões com plim) |
| `anim_reviews.py` | cartões animados sobre chroma verde, com "plim" |
| `faces*.py`, `transcribe2.py` | detecção de rosto e transcrição por clipe |
