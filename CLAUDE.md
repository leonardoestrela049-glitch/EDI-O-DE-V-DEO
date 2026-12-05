# Editor audiovisual: instruções permanentes

Este repositório é a base de trabalho de um editor de vídeos comerciais (Reels/TikTok/anúncios) para lojas de iPhone.
O cliente fala português e espera **autonomia total**: receber o bruto, decidir e entregar o vídeo final pronto para publicar, sem tutoriais.

## Antes de editar qualquer vídeo
1. Ler `manual/README.md`, depois `manual/02_manual_de_edicao.md`, `manual/03_especificacoes_tecnicas.md` e `manual/06_historico_e_aprendizados.md` (preferências e regras aprendidas).
2. Seguir o fluxo de `manual/04_fluxo_de_trabalho.md` e o checklist `manual/05_checklist_qc.md` antes da entrega.
3. Ambiente: `bash ferramentas/setup.sh` se `/opt/editor-venv` não existir. Ferramentas de análise em `ferramentas/analise/`. Código reaproveitável em `ferramentas/projetos_anteriores/`.

## Regras fixas
- Preservar os originais. Trabalhar em cópias no scratchpad. **Vídeos e áudios nunca vão para o Git** (o `.gitignore` bloqueia).
- Brutos chegam por link do Google Drive. Baixar via `drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t`.
- Nunca criar avaliações, depoimentos, prints ou números falsos apresentados como reais, mesmo que o pedido seja "só para simular".
- Mídia (trilhas, efeitos, fontes, imagens) só com licença para uso comercial. Efeitos sintetizados em código são livres.
- Não alterar o sentido das falas. Não clonar voz de pessoa real sem autorização.
- Depois de cada entrega ou feedback: atualizar `manual/06_historico_e_aprendizados.md` e, se for regra geral, `02`/`03`.
- Quando chegarem novas referências: analisar com `ferramentas/analise/` e acrescentar em `manual/01_estudo_das_referencias.md`.
