# Geração de imagem com identidade (Fase 0)

Data de referência: 2026-12-23. Rótulos conforme `PROTOCOL.md`: [V] fonte primária, [A] alegação do desenvolvedor, [T] terceiros, [E] estimativa, [?] não encontrado.

## 1. Conclusão

1. **Recomendação:** família Qwen-Image-Edit 20B, Apache-2.0. Testar em A/B o `FireRed-Image-Edit-1.1` e o `Qwen-Image-Edit-2511` + Lightning; ficar com o de melhor identidade.
2. **Segunda opção:** `FLUX 3 Image Klein` (5.6B, 10 referências). Uso comercial gratuito só abaixo de US$ 5 milhões de receita anual, e a licença proíbe "biometric processing" (exige parecer jurídico).
3. **Piso de custo:** `FLUX.2 [klein] 4B` (Apache-2.0, 4 steps).
4. **Derruba a recomendação:** identidade de 2 pessoas claramente pior que a da API baseline, ou custo com cold start acima de US$ 0,02.
5. Nenhuma fonte independente prova que algum candidato preserve identidade no nível exigido. É o primeiro experimento.
6. Não usar InsightFace (antelopev2, buffalo, inswapper): pesos apenas para pesquisa não comercial.
7. `Qwen-Image-2.1`, o sucessor mais novo, tem licença de pesquisa (não comercial).

## 2. Matriz comparativa

Pesos = soma dos arquivos no repositório (transformer + text encoder + VAE), em GB, lida na API do Hugging Face [V].

| Modelo (data) | Uso comercial | Refs máx. | Steps | Pesos GB | VRAM | Tempo (GPU) |
|---|---|---|---|---|---|---|
| Qwen-Image-Edit-2511 (12/2025) | Sim, Apache | 1–3 ideal (dado do 2509) | 40; 4 ou 8 com Lightning | 40,9 + 16,6 | ~60 bf16; ~30 FP8 [E]; GGUF Q4 transformer 12,8 | ~8 s, L40S, 4 steps [E] |
| FireRed-Image-Edit-1.1 (03/2026) | Sim, Apache | 3 imagens (agente junta mais) | 8 com Lightning (LoRA publicado para 1.0) | 40,9 + 16,6 + 0,3 | 30 otimizado [A] | 4,5 s, GPU não informada [A] |
| FLUX.2 klein 4B (01/2026) | Sim, Apache | 4 (API BFL) | 4 | 7,8 + 8,0 + 0,2 | 8,4–13 [A] | 1,2 s, RTX 5090 [A] |
| FLUX 3 Image Klein (10/2026) | Sim, se receita < US$ 5 mi | 10 | 16 | 11,1 + 8,9 + 0,3 (+ upsampler 18,8) | 31 bf16, 26 FP8 [A]; int8 em 8 GB [A] | edição 1MP int8: 6,2 s PRO 6000; 7,2 s RTX 5090 [A] |
| FLUX.2 klein 9B (01/2026) | Não sem licença paga | 4 [E] | 4 | 18,2 + 16,4 | 19,6–29 [A] | ~2 s, RTX 5090 [A] |
| Qwen-Image-2.1 / Turbo (09–10/2026) | Não sem contrato | 10 [A] | 40 (Turbo: menos) | 14,2 + 17,5 | [?] | [?] |

Resolução: FLUX.2 até 4MP e FLUX 3 Klein até 4K [V]; para Qwen/FireRed assumir ~1MP [E].

Fontes da matriz: [card 2511](https://huggingface.co/Qwen/Qwen-Image-Edit-2511), [card 2509](https://huggingface.co/Qwen/Qwen-Image-Edit-2509), [Lightning](https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning), [GGUF](https://huggingface.co/unsloth/Qwen-Image-Edit-2511-GGUF), [FireRed](https://github.com/FireRedTeam/FireRed-Image-Edit), [klein 4B](https://huggingface.co/black-forest-labs/FLUX.2-klein-4B), [docs FLUX.2](https://docs.bfl.ai/flux_2/flux2_overview), [tempos klein](https://blog.comfy.org/p/flux2-klein-4b-fast-local-image-editing), [FLUX 3 Klein](https://github.com/black-forest-labs/flux-3-image-klein), [Qwen-Image-2.1](https://huggingface.co/Qwen/Qwen-Image-2.1).

## 3. Fichas

### 3.1 Qwen-Image-Edit-2511 (+ Lightning)
- Licença: Apache-2.0 declarada no card ("Qwen-Image is licensed under Apache 2.0") [V] https://huggingface.co/Qwen/Qwen-Image-Edit-2511. Não localizei arquivo LICENSE no repositório; confirmar o [LICENSE do GitHub](https://github.com/QwenLM/Qwen-Image) antes do lançamento [?]. Lightning: Apache-2.0 no card [V].
- Identidade: o desenvolvedor afirma melhor consistência de personagem e fusão de duas fotos de pessoas em uma foto de grupo [A] (card).
- Diffusers: `QwenImageEditPlusPipeline`; exemplo oficial com 40 steps [V].
- Pesos Lightning: LoRA de 0,8 GB (bf16) ou modelo FP8 fundido de 20,6 GB [V].
- Limitações relatadas: artefatos em edição com 3 referências com true CFG, ausentes no Lightning ([discussão #30](https://huggingface.co/Qwen/Qwen-Image-Edit-2511/discussions/30), título) [T]; texto pior que no 2509 ([#6](https://huggingface.co/Qwen/Qwen-Image-Edit-2511/discussions/6), título) [T]. A versão original (08/2025) alterava o rosto em edições simples ([issue #88](https://github.com/QwenLM/Qwen-Image/issues/88)) [T]; não vale automaticamente para o 2511.
- Manutenção: a linha nova (2.1) mudou para licença de pesquisa. Não contar com novas versões Apache do Edit [E].

### 3.2 FireRed-Image-Edit-1.1
- Licença: Apache-2.0 (badge e LICENSE no [repositório](https://github.com/FireRedTeam/FireRed-Image-Edit)) [V, etiqueta; texto do LICENSE não revisado]. Derivado da arquitetura Qwen-Image.
- Alega consistência de identidade "SOTA open-source" e melhor condicionamento multi-imagem [A] (README).
- Fusão de 10+ elementos depende de um agente que corta e junta imagens. Esse agente usa a API Gemini para detectar regiões ([agent/config.py](https://github.com/FireRedTeam/FireRed-Image-Edit/blob/main/agent/config.py)) [V]. É opcional para nós: 1–2 pessoas cabem em 3 imagens.
- Pergunta aberta da comunidade sobre consistência facial multi-imagem: [issue #91](https://github.com/FireRedTeam/FireRed-Image-Edit/issues/91) (título) [T].
- Há arquivo para ComfyUI no [Comfy-Org](https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI) (bf16 40,9 GB para FireRed 1.0) [V].

### 3.3 FLUX 3 Image Klein
- Licença: FLUX Kommunity License v1.0, lida na [cópia do LICENSE.md no repo GGUF](https://huggingface.co/unsloth/flux-3-image-klein-GGUF/blob/main/LICENSE.md) [V, cópia; o original é gated]. Trechos:
  - "'Qualifying User' means you, if at any time you together with your affiliates' gross annualized revenue is less than US$5,000,000."
  - Qualifying User pode "use Outputs [...] for commercial purposes" e usar o modelo em produção só para gerá-las. Licença pessoal, sem sublicenciamento.
  - Obriga filtro de conteúdo ou revisão das saídas, e aviso de conteúdo gerado por IA quando a lei exigir.
  - Proíbe uso para "biometric processing" e em violação de "rights of publicity or 'digital replica' rights" e de leis de dados biométricos.
  - Não li cláusula de exclusão territorial no trecho de concessão ("worldwide").
- Text encoder Qwen3-VL-4B; [upsampler de prompt](https://huggingface.co/black-forest-labs/flux-3-image-klein-pup) Apache-2.0 (Qwen3.5-9B, 18,8 GB bf16) [V]. O README manda não usar o modelo sem upsampler [V]. Isso soma VRAM, tempo e cold start; o README aceita outro LLM com os mesmos system prompts.
- Referências são reduzidas a no máximo 1MP (menos com várias), o que perde detalhes pequenos, como descrito para o upsampler [V].
- Tempos ([benchmark oficial](https://github.com/black-forest-labs/flux-3-image-klein/blob/main/assets/benchmark_distilled.png)) [A]: edição 1024², 16 steps: PRO 6000 6,2 s; RTX 5090 7,2 s; RTX 4070 18,9 s. Edição 2048²: 32–43 s nas duas primeiras.
- Diffusers: repositório marcado como `diffusers` [V].
- Comunidade: poucos relatos sobre identidade; lançamento com 2 meses [?].

### 3.4 FLUX.2 [klein] 4B (distilled e base)
- Licença: LICENSE.md é Apache-2.0 [V] https://huggingface.co/black-forest-labs/FLUX.2-klein-4B/blob/main/LICENSE.md. O card encoraja filtros [V].
- Base 4B: mesma licença, ~50 steps, ~17 s em 5090 [A]. Útil para medir se a destilação piora a identidade.
- Text encoder Qwen3-4B e VAE vêm no repositório [V, tamanhos]; licença individual do encoder não revisada [?].
- Diffusers: `Flux2KleinPipeline` [V]. Variantes FP8 e NVFP4 oficiais [V].
- Limitação: modelo pequeno; risco de deriva de identidade [E]. Não achei comparação 4B x 9B de identidade [?].

### 3.5 FLUX.2 [klein] 9B, base 9B, 9B-KV e [dev]
- FLUX Non-Commercial License v2.1 ([texto](https://github.com/black-forest-labs/flux2/blob/main/model_licenses/LICENSE-FLUX-NON-COMMERICAL)) [V]: uso gerador de receita ou com impacto em usuários finais "is not a Non-Commercial Purpose". A licença permite usar Outputs comercialmente, mas não rodar o modelo em produção.
- Comercial exige [licença paga da BFL](https://bfl.ai/licensing); preço de self-hosting não encontrado [?]. Via API: US$ 0,015 no 1º MP + US$ 0,002 por MP de referência [V] https://bfl.ai/pricing.

### 3.6 Qwen-Image-2.1 e 2.1-Turbo
- "Qwen RESEARCH LICENSE AGREEMENT": "FOR NON-COMMERCIAL PURPOSES ONLY" [V] https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE. Licença comercial sob pedido (model-business@notice.qwencloud.com); preço [?].
- Tecnicamente o mais atraente: 7B, 10 referências, preserva identidade, máscaras [A]. Vale pedir cotação.

## 4. Reforço de identidade

| Item | Licença | Veredito |
|---|---|---|
| InsightFace antelopev2, buffalo_l, inswapper | Código MIT; modelos e dados "non-commercial research purposes only"; licença comercial sob contato [V] [README](https://github.com/deepinsight/insightface) | Bloqueado |
| InfiniteYou | CC-BY-NC-4.0, sobre FLUX.1-dev [V] [card](https://huggingface.co/ByteDance/InfiniteYou) | Bloqueado |
| InstantID | Pesos Apache, mas exige antelopev2 [V] [card](https://huggingface.co/InstantX/InstantID) | Bloqueado na prática |
| PuLID / PuLID-FLUX | Feito para FLUX.1-dev (não comercial) e SDXL; depende de embeddings InsightFace [E, não reverificado hoje] [repo](https://github.com/ToTheBeginning/PuLID) | Descartar |
| BFS face/head swap (LoRAs) | Etiqueta MIT; há versões para klein 4B e Qwen 2511 [V, etiqueta] [card](https://huggingface.co/Alissonerdx/BFS-Best-Face-Swap) | Testar como 2º passo; origem dos dados de treino [?]. A licença do modelo base prevalece |
| CodeFormer | S-Lab 1.0, não comercial [V] [LICENSE](https://github.com/sczhou/CodeFormer/blob/master/LICENSE) | Bloqueado |
| GFPGAN | Apache, mas incorpora componentes StyleGAN2 com licença NVIDIA e DFDNet [V] [LICENSE](https://github.com/TencentARC/GFPGAN/blob/master/LICENSE) | Evitar sem análise jurídica |

**2º passo sem InsightFace** [E]: detectar o rosto, recortar, reeditar o recorte em alta resolução com a referência facial usando o próprio editor, e recompor. Resolve rosto pequeno e troca entre duas pessoas.

### Detectores e embeddings substitutos (inclusive como métrica)

| Componente | Licença dos pesos | Ressalva |
|---|---|---|
| YuNet (detector) | MIT [V] [opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_detection_yunet) | Nenhuma relevante |
| MediaPipe (detector/landmarks) | Repositório Apache-2.0 [V] | Licença de cada modelo não conferida [?] |
| SFace (embedding) | Apache-2.0 [V] [opencv_zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) | Procedência dos dados de treino é risco residual |
| dlib ResNet face recognition | Autor libera em domínio público [V] [dlib-models](https://github.com/davisking/dlib-models) | Treinado com VGG e imagens coletadas da web. O preditor de 68 pontos exclui uso comercial |
| facenet-pytorch | Código MIT [V] | Pesos VGGFace2/CASIA: dados de pesquisa [E] |
| AdaFace | Comercial exige licença da MSU [V] [repo](https://github.com/mk-minchul/AdaFace) | Bloqueado |
| AWS Rekognition | Serviço pago, US$ 0,001 por imagem [V] [preços](https://aws.amazon.com/rekognition/pricing/) | Envia biometria a terceiro (LGPD) |

Proposta de métrica: YuNet + SFace e dlib (duas opiniões), mais avaliação humana cega. Calibrar limiares com fotos reais das mesmas pessoas consentidas. Um embedding único vira alvo fácil e engana.

## 5. Custo por foto [E]

Preço por segundo na [Modal](https://modal.com/pricing) [V]: L4 US$ 0,000206; L40S US$ 0,000553; PRO 6000 US$ 0,000942. Escolha de região multiplica por 1,15–1,75. [RunPod](https://www.runpod.io/pricing) lista L40S a US$ 1,09/h em pods [V]; tarifa serverless [?].

| Cenário (GPU quente, 1 tentativa) | Conta | US$ |
|---|---|---|
| klein 4B, L40S | ~5 s × 0,000553 (1,2 s em 5090 T2I, ×4 por referências e GPU mais lenta) | 0,003 |
| Qwen 2511 Lightning 4 steps, L40S | ~8 s × 0,000553 | 0,004 |
| FireRed 8 steps, L40S | ~14 s × 0,000553 | 0,008 |
| FLUX 3 Klein, PRO 6000 | (6,2 s + ~3 s de upsampler) × 0,000942 | 0,009 |

- Cold start: 16 GB (klein 4B) ~25 s = US$ 0,014 em L40S; 30–58 GB (Qwen FP8 ou bf16) ~40–90 s = US$ 0,022–0,05.
- Com 2 tentativas e validação, GPU quente, os modelos ficam entre US$ 0,006 e 0,018. **A meta de US$ 0,02 só é plausível com baixa taxa de cold start e poucas repetições.** CPU, RAM, armazenamento e moderação não entram na conta.

## 6. APIs comerciais (referência e baseline)

| API | Preço | Fonte |
|---|---|---|
| BFL FLUX 3 Image Klein | US$ 0,009 (1K); 0,014 (2K) | [V] [bfl.ai/pricing](https://bfl.ai/pricing) |
| BFL FLUX 3 Image | US$ 0,048 (1K) | [V] mesma |
| BFL FLUX.2 klein 4B | US$ 0,014 1º MP + 0,001/MP de referência | [V] mesma |
| fal FLUX.2 klein 4B edit | US$ 0,01/MP | [V] [fal](https://fal.ai/models/fal-ai/flux-2/klein/4b/edit) |
| fal Qwen-Image-Edit-2511 | US$ 0,03/MP | [V] [fal](https://fal.ai/models/fal-ai/qwen-image-edit-2511) |
| fal Seedream 4.5 edit | US$ 0,04 | [V] [fal](https://fal.ai/models/fal-ai/bytedance/seedream/v4.5/edit) |
| Gemini Nano Banana 2.1 | US$ 0,0336 (1K); 0,0168 batch | [V] [Google](https://ai.google.dev/gemini-api/docs/pricing) |
| fal Nano Banana Pro edit | US$ 0,15 | [V] [fal pricing](https://fal.ai/pricing) |
| fal GPT Image 2 edit | US$ 0,22 | [V] mesma; GPT Image 2.6 é cobrado por token (US$ 30/M de saída na tabela padrão) [V] [OpenAI](https://developers.openai.com/api/docs/pricing) |

A API do FLUX 3 Klein (US$ 0,009) cabe na meta sem GPU própria nem cold start: é o plano B operacional. Baselines de qualidade sugeridos: Nano Banana 2.1 e um modelo GPT Image. As políticas dessas APIs sobre rostos de pessoas reais não foram verificadas [?].

## 7. Alternativas descartadas

| Modelo | Motivo |
|---|---|
| Ideogram 4.6 Dev (12/2026) | Licença não comercial; relato de exceção abaixo de US$ 1 milhão e API/serviço hospedado à parte [T] [fonte](https://runtimewire.com/article/businesses-earning-under-1-million-a-year-can-use-ideogram-4-6-dev-commercially). LICENSE gated, não lido |
| MiniMax-H3-Image (11/2026) | Serviço hospedado a terceiros exige autorização escrita; exclui UE, Reino Unido, Coreia e EUA, inclusive as saídas; ~135 GB [V] [LICENSE](https://huggingface.co/MiniMaxAI/MiniMax-H3-Image/blob/main/LICENSE) |
| HunyuanImage 3.0 Instruct | Licença exclui UE, Reino Unido e Coreia (Brasil permitido) [V] [LICENSE](https://huggingface.co/tencent/HunyuanImage-3.0-Instruct/blob/main/LICENSE); modelo muito grande para a meta de custo [E] |
| FLUX.2 [dev], SnapRef (CircleStone) | Não comercial [V] |
| Krea 2, Bria Fibo 2.0 edit | Licenças próprias, não analisadas [?] |
| Ming-Image 0.2 (MIT) | Voltado a design; configuração validada com 80 GB [V] |
| MOSS-Image (Apache) | Text-to-image com layout; entrada de foto de referência não documentada no card [V] |
| LongCat-Image-Edit-Turbo (Apache) | Exemplo com uma única imagem de entrada [V] |
| Z-Image-Edit | Não aparece na lista da organização Tongyi-MAI [V] |
| Step1X-Edit, OmniGen2 | Sem versão recente competitiva [E] |
| GLM-Image (MIT) | Cita identidade multi-sujeito [A]; 50 steps e ~36 GB, custo alto [E] |

**Reserva a observar (licença permissiva, não testados):**
- [JoyAI-Image-Edit-Plus](https://huggingface.co/jdopensource/JoyAI-Image-Edit-Plus-Diffusers) (Apache): multi-imagem; ~50 GB; exige branch de PR do Diffusers [V].
- [HiDream-O1-Image](https://huggingface.co/HiDream-ai/HiDream-O1-Image) (MIT): 8B, várias referências de sujeito (exemplo com 10), 28 ou 50 steps, ~35 GB [V].
- [SenseNova-U1.6-8B](https://huggingface.co/sensenova/SenseNova-U1.6-8B-MoT) (Apache): 24 GB, LoRAs de 4/8 steps; o próprio card avisa que é menos confiável com detalhes humanos pequenos e várias referências [V].
- [Boogu-Image-0.1-Edit-Turbo](https://huggingface.co/Boogu/Boogu-Image-0.1-Edit-Turbo) (Apache): 10B, 4 steps; multi-referência [?].

## 8. Limitações esperadas no nosso caso

- **Deriva de identidade:** risco principal. Quase toda evidência positiva é do desenvolvedor.
- **Rosto pequeno em corpo inteiro:** em 1024 px, o rosto tem ~120 px com uma pessoa de corpo inteiro e 60–80 px em cena aberta de estádio [E]. Exigir 2º passo ou enquadramento da cintura para cima.
- **Troca entre duas pessoas:** sem relato específico encontrado [?]. Medir matriz de similaridade 2×2.
- **Texto e escudo:** relato de piora de texto no 2511 [T]. Enviar o uniforme como referência; se o escudo falhar, compor o arquivo oficial por cima. Escudos e patrocinadores exigem licença.
- **Mãos:** sem fonte específica [?]; medir.

## 9. Repositórios e workflows reutilizáveis

- https://github.com/QwenLM/Qwen-Image (inferência e exemplos)
- https://github.com/FireRedTeam/FireRed-Image-Edit (inferência otimizada: LoRA, quantização, cache, compilação)
- https://github.com/ModelTC/LightX2V e https://github.com/ModelTC/Qwen-Image-Lightning
- https://huggingface.co/Comfy-Org/Qwen-Image-Edit_ComfyUI (pesos bf16/FP8/int8)
- https://github.com/black-forest-labs/flux2 (klein 4B e filtros)
- https://github.com/black-forest-labs/flux-3-image-klein (CLI, upsampler, int8 via ComfyUI)

## 10. Perguntas que só um experimento responde

1. FireRed 1.1, Qwen 2511 Lightning, FLUX 3 Klein, klein 4B e uma API: qual preserva mais identidade com 1 e com 2 pessoas consentidas?
2. Lightning 4 steps perde identidade frente a 8 ou 40?
3. 1 foto do usuário x 3 fotos (ou folha de rosto): quanto melhora?
4. Passe único x passe por pessoa x reedição do recorte facial.
5. Taxa de aprovação na 1ª tentativa (define o custo real).
6. Cold start medido por modelo e provedor, com cache de pesos e snapshot.
7. VRAM e segundos reais em L4, L40S e 4090 com FP8/GGUF.
8. Tons de pele diversos: a identidade e a métrica se comportam igual?

Protocolo sugerido: ~20 pessoas consentidas × 10 cenas × 5 modelos × 2 seeds = 2.000 imagens; a ~US$ 0,01 de média, US$ 20 de geração local mais APIs e tempo ocioso [E].

## 11. Pendências jurídicas

- "Biometric processing" na FLUX Kommunity e na Non-Commercial: cobre edição com identidade preservada?
- LGPD: foto facial e embeddings (inclusive os da métrica) podem ser dado sensível; definir consentimento, retenção e exclusão.
- Direito de imagem das pessoas retratadas com o usuário, moderação, menores de idade e rótulo de conteúdo gerado por IA.
