# 05 · Checklist de controle de qualidade

Todo vídeo passa por esta lista **antes** de ser entregue. Item reprovado = corrigir e rodar de novo.

## Automático (medir)
- [ ] **Duração e formato:** 1080x1920, fps da fonte, H.264 High, yuv420p, tags bt709, `faststart` (`ffprobe`)
- [ ] **Loudness:** integrado −14 ±0,5 LUFS. Pico real ≤ −1,0 dBTP (`ffmpeg -af ebur128=peak=true`)
- [ ] **Fala x legenda:** retranscrever o vídeo final e comparar palavra por palavra com as legendas (nenhuma palavra faltando, sobrando ou trocada)
- [ ] **Sincronia:** legenda entra até 2 quadros antes da palavra e nunca depois. Voz sem atraso em relação à boca (conferir quadros com consoantes p/b/m)
- [ ] **Pausas:** nenhuma pausa não intencional acima de 0,3 s
- [ ] **Silêncio digital** no início ou no fim: nenhum, salvo intencional
- [ ] **Pele:** ângulo Lab 45–60°, saturação 30–55% (`ref_color.py` no final)
- [ ] **Pontos de preto e branco:** p1 ≥ 6 e p99 ≤ 240, sem estouro em rosto e produto
- [ ] **Quadros pretos, verdes ou congelados** indesejados: nenhum (sem quadro repetido ou vazio entre cortes)

## Visual (folha de contato a 2 quadros/s + pontos críticos a 30 quadros/s)
- [ ] Gancho: movimento ou fala até 0,2 s, promessa clara até 3 s
- [ ] Nenhum trecho acima de ~4 s sem novidade visual
- [ ] Cortes limpos, sem quadro de piscada, boca torta ou gesto cortado no meio
- [ ] Transições fluidas, sem salto de cor ou exposição entre planos da mesma cena
- [ ] Zoom e reenquadramento sem perda visível de nitidez e sem cortar testa ou queixo de forma estranha
- [ ] Texto dentro da área segura (x 90–940, y 220–1540) e sem cobrir o rosto nem o produto
- [ ] **Ortografia** de todas as legendas e títulos (acentos, nomes: iPhone, Pro Max, Líder Phones)
- [ ] Hierarquia: no máximo 1 título de ênfase por vez, legenda legível sem som em tela de celular
- [ ] Gráficos com acabamento: bordas suaves (antisserrilhado), sombras coerentes, sem halo verde de chroma
- [ ] Logo e cores da marca corretos

## Áudio (escuta por medição + espectrograma)
- [ ] Voz clara do começo ao fim, sem chiado, estalo, clique, respiração alta ou "voz de robô" (ruído reduzido demais)
- [ ] Trilha nunca compete com a fala (diferença ≥ 12 dB sob a fala)
- [ ] Trilha sobe nos trechos sem fala e termina em cadência ou fade com o vídeo, sem corte abrupto
- [ ] Cada efeito sonoro está sincronizado com seu evento visual (± 1 quadro)
- [ ] Mono-compatível (voz no centro, sem cancelamento de fase)
- [ ] Trilha e efeitos com licença comercial registrada

## Conteúdo e ética
- [ ] O sentido das falas originais foi preservado
- [ ] Toda avaliação, print, número e depoimento mostrado é real e da própria loja
- [ ] Preços, condições e datas conferidos com o cliente
- [ ] CTA presente, claro e coerente com o objetivo

## Entrega
- [ ] Arquivo com nome padronizado e tamanho razoável (≈ 10–25 MB por 30 s)
- [ ] Resumo das decisões enviado junto
- [ ] `06_historico_e_aprendizados.md` atualizado
