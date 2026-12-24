# Tarefa: pesquisa de infraestrutura e custo

Siga `docs/research/PROTOCOL.md`. Arquivo: somente `docs/research/infra.md`. Grave cedo e complete aos poucos. Sem código e sem deploy.

Contexto: modelos abertos de imagem (4B a 20B parâmetros), vídeo (14B), TTS (1B) e lip sync no Modal, com tráfego irregular. Metas: US$ 0,02 por foto, US$ 0,05 por mensagem falada de 10 s, US$ 0,15 por vídeo de 5 s.

1. Modal (https://modal.com/pricing, https://modal.com/docs): preço por segundo de cada GPU, CPU e RAM; multiplicadores de região e de execução não preemptível; o que é cobrado no cold start e no scaledown; créditos gratuitos; limites de GPU por plano; como definir limite de gasto; GPU memory snapshots; velocidade e preço dos Volumes.
2. Cold start: números publicados e estimativa para pesos de 10, 30 e 60 GB.
3. RunPod Serverless, fal e Cloud Run GPU: preço da mesma GPU, cobrança de cold start, limite de gasto e região. Existe GPU serverless na América do Sul?
4. Tabela: segundos faturáveis de cada GPU do Modal que cabem em US$ 0,02, 0,05 e 0,15. Calcule com um script e confira.
5. Fórmula de custo por resultado aprovado: inferência, cold start, janela ociosa e taxa de aprovação.
6. LGPD: envio de fotos e dados biométricos aos EUA e o que o Modal oferece (DPA, retenção, região). Marque o que exige advogado.

Relatório final (até 200 palavras): recomendação, tabela resumida, riscos de cold start e o que ficou sem verificar.
