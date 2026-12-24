# Pesquisa Fase 0: geração de vídeo

Data de referência: 2026-12-23. Nenhum peso baixado, nenhum crédito gasto.

Rótulos: `[V]` fonte primária lida; `[A]` alegação do desenvolvedor; `[T]` terceiros; `[E]` estimativa; `[?]` não encontrado.

## 1. Conclusão

- **Recomendação (substituição de personagem):** SCAIL-2. Faz animação e substituição sem esqueleto, pesos MIT, base Wan 2.1, roda em ComfyUI.
- **Segunda opção (e baseline):** Wan2.2-Animate-14B, Apache 2.0, maduro, provavelmente mais barato. Trocar o detector YOLOv10 (AGPL).
- **Animar imagem com áudio:** Kandinsky 6.0 (MIT).
- **Viggle-Animate: descartado.** A licença exclui os EUA, inclusive como local de execução e de exibição das saídas.
- **Custo:** US$ 0,15 é plausível em 480p com 4 a 6 passos; não está demonstrado para 720p. `[E]`
- **Derruba a recomendação:** SCAIL-2 falhar em chute/corrida/identidade, ou passar de ~100 s de H100 por clipe. Aí o Wan Animate vira principal.

## 2. Matriz comparativa

| Modelo | Data | Substitui | Transfere movimento | Imagem→vídeo | Áudio | Licença | Comercial no Brasil com nuvem nos EUA |
|---|---|---|---|---|---|---|---|
| SCAIL-2 | jun/2026 | sim | sim | via vídeo guia | não | MIT (HF), Apache (GitHub) | sim |
| Wan2.2-Animate-14B | set/2025 | sim | sim | via vídeo guia | não | Apache 2.0 | sim |
| Wan-Animate-2 14B | ago/2026 | não documentado | sim | via vídeo guia | não | Apache 2.0 | sim |
| Kandinsky 6.0 Lite/Pro | dez/2026 (pesos destilados) | não | não | sim | sim | MIT | sim |
| Wan 2.2 I2V A14B | jul/2025 | não | não | sim | não | Apache 2.0 | sim |
| VACE 14B | mai/2025 | sim (máscara) | sim (controle) | sim | não | Apache 2.0 | sim |
| SteadyDancer 14B | nov/2025 | não | sim (pose) | via pose | não | Apache 2.0 | sim |
| Bernini-R | jun/2026 | edição por referência | parcial | sim | não | Apache 2.0 | sim |
| LTX-2.5 22B | jul-ago/2026 | não nativo | via IC-LoRA | sim | sim | LTX Community | sim, abaixo de US$ 10 mi, com ressalvas |
| Viggle-Animate | ago/2026 | sim | sim | via quadro repintado | opcional | MiniMax H3 Community | **não** |
| HunyuanVideo 1.5 | nov/2025 | não | não | sim | não | Tencent Community | sim (exclui UE, UK, Coreia) |
| MoCha | 2025 | sim | - | - | não | AGPL-3.0 | evitar |

## 3. Fichas

### 3.1 SCAIL-2

- Card: https://huggingface.co/zai-org/SCAIL-2 `[V]`. Código: https://github.com/zai-org/SCAIL-2 (último push em 2026-12-20) `[V]`.
- **Licença:** `license: mit` no card; LICENSE do GitHub é Apache 2.0 `[V]`. Sem limite de território ou receita nesses textos.
- **Dependências:**
  - VAE Wan 2.1 e umT5-XXL (incluídos no repositório), CLIP visual. Licença específica do CLIP não relida `[?]`.
  - SAM3 para máscaras: "SAM License", com vedações militares, nuclear, armas e controle de exportação; não vi cláusula não comercial nem limite de receita nos trechos buscados https://github.com/facebookresearch/sam3/blob/main/LICENSE `[V]` (leitura parcial).
  - SCAIL-Pose (pré-processamento) https://github.com/zai-org/SCAIL-Pose `[V]`. O **modo por pose** usa NLFPose, cujos pesos são "available for noncommercial research use" https://github.com/isarandi/nlf `[V]`. **Não usar esse modo.** O modo end-to-end e o de substituição usam máscaras SAM3 `[V]`.
  - DWPose/YOLOX (só modo pose): código Apache; termos dos dados de treino dos pesos não verificados `[?]`.
- **Tamanho:** DiT 32,8 GB fp16; 17,7 GB fp8; 16,7 GB int8; 11,0 GB NVFP4 https://huggingface.co/Comfy-Org/SCAIL-2 `[V]`. Repositório original: 82,5 GB.
- **VRAM:** int8 rodou em RTX 3090 24 GB https://comfylab.dev/blog/workflows/scail-2-character-replacement-comfyui-workflow/ `[T]`.
- **Tempo por segmento de 81 quadros:**
  - RTX 3090, 896×512: 571 s no total, com carga de modelo `[T]` (mesma URL).
  - RTX 4090 com LightX2V: 3,5 min https://note.com/kongo_jun/n/n35ff1ad3704b?hl=en `[T]`; ~6 min com 6 passos https://www.f22labs.com/blogs/how-we-built-a-sign-language-avatar-with-scail-2/ `[T]`.
  - Padrão sem LoRA: 40 passos, CFG 5 `[V]` (README). Muito mais lento.
  - H100: `[?]`.
- **Resolução:** 512p e 704p; o card diz que substituição e modo pose vão melhor em 704p `[V]`.
- **Duração:** 81 quadros por segmento; o template ComfyUI estende em blocos de 76 `[T]`. fps de saída a confirmar `[?]`.
- **Suporte:** ComfyUI nativo `[T]`; Diffusers não encontrado `[?]`; LoRA LightX2V I2V documentada no README (8 passos, CFG 1) `[V]`.
- **Extras:** LoRA de relighting para substituição e LoRA DPO para mãos `[V]`/`[T]`.
- **Limitações (issues do repositório, `[T]`):**
  - Substituição instável: funciona com uma foto e falha com outra (#25). Recomendação do mantenedor: referência em fundo preto, alinhada à pose do 1º quadro.
  - Rosto herda traços do ator do vídeo-base (#27). Mitigações: prompt detalhado, várias referências.
  - Pele lisa demais (#20); iluminação (#30); roupa do vídeo-base vaza (#21).
  - Várias pessoas exigem máscaras por cor e várias referências (#32).
  - https://github.com/zai-org/SCAIL-2/issues

### 3.2 Wan2.2-Animate-14B

- https://huggingface.co/Wan-AI/Wan2.2-Animate-14B `[V]`.
- **Licença:** Apache 2.0; o card diz "We claim no rights over the your generated contents" `[V]`. O repositório HF não tem arquivo LICENSE próprio (requisição retornou "Entry not found"); vale o card e o Apache do código `[V]`.
- **Modos:** `animation` e `replacement` (`--replace_flag`, com LoRA de relighting) `[V]`.
- **Pré-processamento, peso a peso:**

| Peso | Função | Licença | Situação |
|---|---|---|---|
| `det/yolov10m.onnx` | detecção | repositório YOLOv10 é **AGPL-3.0** https://github.com/THU-MIG/yolov10 `[V]` | risco; trocar por detector Apache (ex.: YOLOX) `[E]` |
| `pose2d/vitpose_h_wholebody.onnx` | pose | código Apache 2.0 https://github.com/ViTAE-Transformer/ViTPose `[V]` | termos dos dados de treino `[?]` |
| `sam2/sam2_hiera_large.pt` | máscara | Apache 2.0 https://github.com/facebookresearch/sam2 `[V]` | ok |
| FLUX.1-Kontext-dev (opcional, `--use_flux`) | retargeting | licença "dev" não comercial; **não reli** `[?]` | não usar |

- **Tamanho:** DiT 34,5 GB, T5 11,4 GB, CLIP 4,8 GB, VAE 0,5 GB, LoRA de relighting 2,9 GB `[V]` (árvore do HF). Versão fp8 ~18,4 GB `[T]`; GGUF em https://huggingface.co/QuantStack/Wan2.2-Animate-14B-GGUF.
- **VRAM:** oficial para Animate `[?]`; relatos divergem (24 a 48 GB com fp8) `[T]` https://www.runpod.io/articles/guides/comfyui-wan-2-2.
- **Tempo:** B200, 480×832, 124 quadros, 20 passos, 2 blocos: 160 s por render, 140 s de amostragem, **sem** pré-processamento https://huggingface.co/Viggle/Viggle-Animate `[A]` (medido por concorrente).
- **Duração/fps:** janelas de 77 quadros encadeáveis (~4,8 s a 16 fps) https://docs.comfy.org/tutorials/video/wan/wan2-2-animate `[V]`.
- **Suporte:** Diffusers e ComfyUI nativos `[V]`; LightX2V `[V]`; workflow ComfyUI já usa LoRA I2V de 4 passos `[V]`.
- **Limitações:**
  - Pré-processamento é **só para uma pessoa**; vídeos com várias "may produce incorrect results or fail" https://github.com/Wan-Video/Wan2.2/blob/main/wan/modules/animate/preprocess/UserGuider.md `[V]`.
  - Retargeting básico exige os dois personagens de frente no 1º quadro `[V]`.
  - Mãos e pés falham quando rápidos, cortados ou cruzados; oclusão e blur reduzem fidelidade; câmera se mistura com o movimento `[T]` (guias de fornecedores, baixa confiança).
  - Comparação do Viggle mostra borrão em movimento rápido e chute alto `[A]`.
- **Manutenção:** repositório Wan2.2 com push em 2026-09 `[V]`.

### 3.3 Wan-Animate-2

- https://github.com/Wan-Video/Wan-Animate-2 e https://huggingface.co/Wan-AI/Wan2.2-Animate-2-14B `[V]`. Lançado em 2026-08-07. LICENSE Apache 2.0 `[V]`.
- Consome o vídeo guia direto, sem extratores de pose/máscara. Versões Base e destilada (10 passos, sem CFG) `[V]`.
- **README descreve só animação de personagem; não documenta modo de substituição** `[V]`.
- Exige legenda da imagem gerada por LLM antes da inferência (sugerem Qwen) `[V]`.
- **Hardware:** padrões ajustados para **8× A800 em 720p**; 480p testado em 2× A800 `[V]`. VRAM em uma GPU e tempo: `[?]`.
- **Tamanho:** DiT 32,8 GB (base ou destilado), T5 11,4 GB, CLIP 4,8 GB `[V]`.
- **Suporte:** Diffusers, DiffSynth, ComfyUI, LightX2V `[V]`.
- **Problemas abertos `[T]`:** deriva de identidade, similaridade InsightFace caindo a 40-50% (issue #6); possível bug que carrega o DiT em fp32 (issue #5).
- Variante Lite (tempo real, 4 GPUs) está no paper https://arxiv.org/abs/2608.06009; pesos não encontrados `[?]`.

### 3.4 Viggle-Animate

- https://huggingface.co/Viggle/Viggle-Animate `[V]`. Finetune de 33,1 B do transformer `ref2va` do MiniMax-H3, destilado para 3 forwards.
- **Licença:** https://huggingface.co/Viggle/Viggle-Animate/blob/main/LICENSE (lida inteira; é a MiniMax H3 Community License, licenciante Nanonoble Pte. Ltd.) `[V]`. Código dos repositórios Viggle é Apache 2.0, pesos não `[V]`.

Trechos decisivos `[V]`:

- "Excluded Territories" means the European Union, the United Kingdom, the Republic of Korea **and the United States of America**.
- "Solely within the Applicable Territory, we grant you a ... license" (II).
- "You may not use, reproduce, modify, distribute, or display the MiniMax H3 Works **or any of their Outputs** or results outside the Applicable Territory" (V.4).
- Receita: autorização prévia por escrito "if your commercial products and services generate more than **20 million US dollars** ... in yearly revenue" (IV.1).
- "You shall prominently display “MiniMax H3” on the user interface" (IV.2).
- Obrigações: salvaguardas técnicas e canal de denúncia (V.5), repassar restrições aos usuários (V.2), declarar conteúdo gerado por máquina (AUP 12), consentimento para personificar (AUP 13), não usar saídas para melhorar outro modelo (V.3).
- Foro: Hong Kong.

**Veredito objetivo:**

| Pergunta | Resposta |
|---|---|
| Uso no Brasil permitido? | Sim |
| Hospedagem em nuvem nos EUA? | **Não** |
| Saídas vistas/compartilhadas nos EUA, UE, UK, Coreia? | **Não** |
| Limite de receita? | Sim, US$ 20 mi/ano sem autorização |

Executar em região não americana (Modal tem `sa`, `ca`, `ap`) resolveria a execução, mas não a exibição das saídas em redes sociais, nem a dúvida sobre provedor americano `[E]`. Só com licença escrita da MiniMax. Isto é leitura técnica, não parecer jurídico.

- **Técnico:** pico de 80,1 GiB em bf16 (480×832, 124 quadros); precisa de GPU ≥ 96 GB ou offload `[A]`. 26 s em B200 `[A]`. Repositório 69 GB `[V]`, além de componentes do H3. ComfyUI por nós da comunidade.
- Entrada é um quadro do vídeo já repintado: exige um editor de imagem antes (custo extra).
- Limitações `[A]`: herda erros da edição; forma do corpo segue o vídeo; lip-sync exige passar o áudio.
- Sucessor: https://huggingface.co/Viggle/Viggle-Remake (mesma licença) `[V]`.

### 3.5 VACE

- https://github.com/ali-vilab/VACE e https://huggingface.co/Wan-AI/Wan2.1-VACE-14B (Apache 2.0) `[V]`. Versão LTX-Video segue a licença do LTX. Pesos 75 GB; 480p e 720p `[V]`.
- Edição por máscara/controle, anterior aos modelos de 2026. Anotadores auxiliares têm licenças próprias não auditadas `[?]`. VRAM e tempo do 14B `[?]`. Manter só como alternativa para inpainting.

### 3.6 Kandinsky 6.0 (imagem→vídeo com áudio)

- https://github.com/kandinskylab/kandinsky-6 (LICENSE MIT) e https://huggingface.co/kandinskylab/Kandinsky-6.0-Lite-distill-5s-Diffusers `[V]`. Paper https://arxiv.org/abs/2610.05608.
- Lite 3B e Pro 29B; 5 s, 24 fps, áudio 44 kHz com lip-sync; destilados com 10 passos; Diffusers `[V]`/`[A]`. Licença do encoder Qwen não verificada `[?]`.
- Pesos: Lite destilado 26,7 GB; Pro destilado 80,6 GB `[V]`.
- Tempo (texto→vídeo, 480×864, sem carga e sem MP4) `[A]`:

| | 4090 | A100 80 | H100 |
|---|---:|---:|---:|
| Lite destilado | 68,0 s | 78,6 s | 31,2 s |
| Pro destilado | 235,0 s | 236,0 s | 87,8 s |

- Identidade do usuário em I2V e qualidade em português: `[?]`.

### 3.7 LTX-2.5

- https://huggingface.co/Lightricks/LTX-2.5 (acesso com aceite). Texto lido por espelho: https://huggingface.co/unsloth/LTX-2.5-GGUF/blob/main/LICENSE (LTX-2.x Community License, 2026-08-11) `[T]` (espelho; confirmar no original).
- "Entities with annual revenues of at least $10,000,000 ... are required to obtain a paid license".
- Cláusula de uso 20: proíbe produto que "directly competes with Licensor's commercial products or services" sem licença separada. A Lightricks vende apps de foto e vídeo, então **avaliar com jurídico** `[E]`. Foro: Nova York.
- Imagem→vídeo com áudio; muitos IC-LoRAs; sem substituição de personagem nativa. VRAM e tempo não levantados `[?]`.

### 3.8 MiniMax H3, HunyuanVideo, Wan 2.5+

- MiniMax H3: mesma licença e mesma exclusão dos EUA.
- HunyuanVideo 1.5: "DOES NOT APPLY IN THE EUROPEAN UNION, UNITED KINGDOM AND SOUTH KOREA", saídas inclusas https://huggingface.co/tencent/HunyuanVideo-1.5/blob/main/LICENSE `[V]`.
- **Wan 2.5, 2.6, 2.7, 3.0: sem pesos.** Busca no HF por autor `Wan-AI` retorna vazio para os quatro `[V]`. Só API https://howaiworks.ai/alibaba-wan-open-weights-stopped-at-2-2/ `[T]`. A família Wan continua soltando modelos auxiliares abertos (Animate-2, Dancer).

## 4. Otimização

| Técnica | Ganho relatado | Perda / ressalva |
|---|---|---|
| LoRAs de 4-8 passos (LightX2V, Apache 2.0) https://huggingface.co/lightx2v/Wan2.2-Distill-Loras | 20-40 passos para 4-8, sem CFG | Câmera lenta e menos movimento no Wan 2.2 I2V/T2V; mantenedor admite que I2V fica "still worse than the 40-step base" https://huggingface.co/lightx2v/Wan2.2-Lightning/discussions `[T]`. Crítico para chute e corrida |
| FP8 / INT8 | DiT de ~33 GB para ~17 GB `[V]` | perda pequena esperada, não medida aqui `[?]` |
| NVFP4 | 11 GB no SCAIL-2 `[V]` | exige Blackwell |
| GGUF | cabe em 8-16 GB | mais lento `[T]` |
| LightWan2.2 (NVFP4 + atenção esparsa + 4 passos) https://huggingface.co/lightx2v/LightWan2.2-A14B | RTX 5090, I2V: 480p 787→10,7 s; 720p 2685→26,7 s `[A]` | só I2V/T2V e Blackwell; não cobre Animate; Modal não lista 5090 |
| Cache (TeaCache/MagCache) | útil com 40-50 passos | pouco ganho com 4 passos `[E]` |
| LightX2V (framework) https://github.com/ModelTC/LightX2V | suporta Animate e Animate-2 destilado, offload, FP8 `[V]` | números por modelo Animate `[?]` |

## 5. Custo no Modal

Preços por segundo https://modal.com/pricing `[V]`: B200 0,002081; H100 0,001192; A100 80 GB 0,000747; L40S 0,000553; CPU 0,0000131/núcleo; memória 0,00000222/GiB. Fixar região custa 1,15x a 1,75x; não preemptível, 3x (CPU e memória, pelo trecho lido).

Premissa de acompanhamento `[E]`: 8 núcleos + 64 GiB = 8×0,0000131 + 64×0,00000222 = 0,000247/s.

| GPU | US$/s total | Orçamento de tempo para US$ 0,15 |
|---|---:|---:|
| B200 | 0,002328 | 64 s |
| H100 | 0,001439 | 104 s |
| A100 80 | 0,000994 | 151 s |
| L40S | 0,000800 | 188 s |

Por clipe de ~5 s (1 janela de 77-81 quadros a 16 fps), **só inferência quente**:

| Cenário | Segundos | Conta | US$ | Base |
|---|---:|---|---:|---|
| Animate-14B padrão, 480p, B200, 124 q | 160 | ×0,002328 | 0,37 | `[A]` |
| Viggle, 480p, B200 (só referência) | 26 | ×0,002328 | 0,06 | `[A]` |
| Kandinsky Lite destilado, H100 | 31,2 | ×0,001439 | 0,045 | `[A]` tempo |
| Kandinsky Pro destilado, H100 | 87,8 | ×0,001439 | 0,13 | `[A]` tempo |
| Animate-14B 4 passos, 480p, H100 | ~60 (45-90) | ×0,001439 | 0,09 (0,06-0,13) | `[E]` |
| Animate-14B 4 passos, 720p, H100 | ~105 (80-150) | ×0,001439 | 0,15 (0,12-0,22) | `[E]` |
| SCAIL-2 6-8 passos, 512p, H100 | 80-200 | ×0,001439 | 0,12-0,29 | `[E]` |
| SCAIL-2 6-8 passos, 704p, H100 | 150-380 | ×0,001439 | 0,22-0,55 | `[E]` |
| Animate-2 destilado, 480p, H100 | ~170 (incerteza 2x) | ×0,001439 | 0,24 | `[E]` |

Contas das estimativas:

- **Animate 480p:** 140 s / 40 forwards = 3,5 s por forward em B200. 4 forwards = 14 s; H100 ~2x mais lenta = 28 s; +~30 s de pré-processamento, VAE e encode = ~60 s.
- **Animate 720p:** razão de pixels 921.600/399.360 = 2,3; 28×2,3 = 65 s; +~40 s = ~105 s.
- **SCAIL-2:** 4090 em 210-360 s `[T]`; H100 2,2x a 2,7x mais rápida (razões da tabela Kandinsky) = 80-165 s, teto arredondado para 200. 704p: 1280×704 / 896×512 = 1,96x.
- **Animate-2:** vídeo guia em contexto ~dobra os tokens; 10 passos × 3,5 s × 2 = 70 s em B200; ×2 + 30 = ~170 s.

Fora da conta, e relevante `[E]`:

- Cold start com 30-60 GB: supondo 60-120 s em H100, +US$ 0,09-0,17 por partida fria. Precisa de lote, container quente ou snapshot.
- Ociosidade, falhas e regeneração: 1,5 tentativa por entrega multiplica o custo por 1,5.
- 5 s a 30 fps são 150 quadros = 2 janelas, quase dobra. Gerar a 16 fps e interpolar, ou usar vídeo-base de 16 fps.

## 6. Limitações para futebol

| Caso | O que se sabe |
|---|---|
| Movimento rápido, chute, corrida | Viggle alega ser forte `[A]` e mostra Animate borrando `[A]`. LoRAs de 4 passos podem amortecer movimento `[T]` |
| Interação com bola | nenhuma fonte encontrada `[?]` |
| Oclusão | reduz fidelidade `[T]` |
| Várias pessoas | Animate: pré-processamento só 1 pessoa `[V]`. SCAIL-2: suporta, com máscaras; problema de temporização `[T]` |
| Corte de câmera | nenhum garante; dividir por plano `[E]` |
| Mãos | falham em movimento rápido; SCAIL-2 tem LoRA DPO `[T]` |
| Identidade | SCAIL-2 herda traços do ator; Animate-2 deriva `[T]` |

## 7. APIs comerciais (baseline)

| Serviço | Preço | 5 s | Fonte |
|---|---|---:|---|
| fal Wan 2.2 Animate (move/replace) 480p | 0,04 por "segundo" de 16 quadros | 0,20 (80 q); 0,38 (150 q) | https://fal.ai/models/fal-ai/wan/v2.2-14b/animate/replace `[V]` |
| idem 720p | 0,08 | 0,40 (80 q); 0,75 (150 q) | idem `[V]` |
| fal Kling v3 motion control standard | 0,126/s | 0,63 | https://fal.ai/models/fal-ai/kling-video/v3/standard/motion-control `[V]` |
| fal Kling v3 motion control pro | 0,168/s | 0,84 | https://fal.ai/models/fal-ai/kling-video/v3/pro/motion-control `[V]` |
| Kling 2.6 motion control (revendas) | ~0,06-0,07/s | 0,30-0,35 | https://kie.ai/kling-2.6-motion-control `[T]` |

Há relato de que o fal retira o endpoint Wan Animate em 2027-01-04 `[T]`, não confirmado.

A meta de US$ 0,15 fica abaixo de todas as APIs acima.

## 8. Alternativas descartadas

- **Viggle-Animate / Remake / MiniMax H3:** território exclui os EUA.
- **MoCha:** AGPL-3.0 no card https://huggingface.co/Orange-3DV-Team/MoCha `[V]`.
- **HunyuanVideo 1.5:** território restrito e não faz substituição.
- **Wan 2.5-3.0:** só API.
- **SteadyDancer:** só animação por pose; redundante com SCAIL-2 https://huggingface.co/MCG-NJU/SteadyDancer-14B `[V]`.
- **Bernini-R:** Apache 2.0, dois transformers Wan 2.2 14B; exemplos de vídeo em 8 GPUs https://huggingface.co/ByteDance/Bernini-R-Diffusers `[V]`. Caro para a meta; revisitar se a substituição falhar.
- **LongCat-Video-Avatar 1.6 (MIT):** avatar falante por áudio, fora do caso principal; útil depois para mensagem de aniversário.
- **LTX-2.5:** reserva para áudio nativo, depende da análise da cláusula 20.

Não investiguei: HunyuanCustom, SkyReels V3 (licença própria `[T]`), demais lançamentos fora das famílias acima.

## 9. Repositórios e workflows reutilizáveis

- https://github.com/zai-org/SCAIL-2 e https://github.com/zai-org/SCAIL-Pose (máscaras SAM3, `process_replacement.py`).
- https://huggingface.co/Comfy-Org/SCAIL-2 (fp8/int8, LoRAs) e template nativo do ComfyUI.
- https://docs.comfy.org/tutorials/video/wan/wan2-2-animate (workflow com LightX2V).
- https://huggingface.co/Wan-AI/Wan2.2-Animate-14B-Diffusers.
- https://github.com/Wan-Video/Wan-Animate-2.
- https://github.com/ModelTC/LightX2V.
- https://github.com/kandinskylab/kandinsky-6.

## 10. Perguntas que só um experimento responde

1. SCAIL-2 ou Animate: qual mantém identidade em chute, corrida e comemoração, com vídeos-base autorizados? Medir similaridade facial e revisão humana.
2. A bola e o contato pé-bola sobrevivem à substituição?
3. Segundos reais em H100, A100 e L40S, com 4, 6 e 8 passos, 512p/704p, incluindo pré-processamento e cold start.
4. A LoRA de 4 passos amortece o movimento quando há vídeo guia?
5. 480p com upscale é aceitável em celular, ou 704p é obrigatório?
6. Uma selfie basta, ou é preciso gerar antes uma referência de corpo inteiro na pose do 1º quadro (custo extra)?
7. Taxa de rejeição e regeneração por vídeo-base. Define o custo por entrega.
8. Trocar YOLOv10 por detector Apache altera a qualidade do Animate?

Pendências jurídicas: cláusula 20 do LTX; dados de treino de ViTPose/DWPose; SAM License inteira; consentimento de imagem e direitos do vídeo-base (nenhuma licença de modelo cobre).
