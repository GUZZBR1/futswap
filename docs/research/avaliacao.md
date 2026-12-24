# Avaliação de qualidade (Fase 0)

Referência: 2026-12-23. Rótulos: `[V]` fonte primária lida, `[A]` alegação do desenvolvedor, `[T]` terceiros, `[E]` estimativa própria, `[?]` não encontrado. Licenças marcadas "advogado" exigem parecer antes do uso.

## 1. Conclusão

1. Portão de qualidade = revisão humana cega. Métricas automáticas só filtram falhas grosseiras e ordenam candidatos.
2. Identidade: AuraFace (Apache-2.0) com detector YuNet; SFace como segunda opinião. Calibrar limiar em fotos consentidas próprias.
3. Não instalar VBench, IQA-PyTorch ou CoTracker "inteiros": há componentes não comerciais.
4. Voz: WER com Whisper large-v3 + jiwer. Lip sync: SyncNet apenas como alarme; decidir por humanos.
5. Segunda opção de identidade: comprar licença InsightFace.
6. Derruba a recomendação: AuraFace não separar mesma pessoa de sósia nas fotos de calibração, ou o advogado rejeitar a procedência dos dados de treino.

## 2. Métricas automáticas

Premissa conservadora: avaliação interna de produto comercial é uso comercial (advogado).

### 2.1 Similaridade facial

| Opção | Licença (pesos) | Uso | O que mede mal / risco |
|---|---|---|---|
| InsightFace (buffalo_l, antelopev2) | Só pesquisa não comercial; código MIT; licença comercial por contato [V] [README](https://github.com/deepinsight/insightface#license) | Não, sem contrato | - |
| [AuraFace-v1](https://huggingface.co/fal/AuraFace-v1) | Etiqueta Apache-2.0; treinado em "dataset comercial" não identificado [V]. LFW 99,65, CFP-FP 95,19, AgeDB 96,10 [A] | **Principal** | Autor avisa que a cobertura étnica é limitada [V]. Roda via biblioteca insightface: não baixar os modelos buffalo junto |
| [SFace OpenCV Zoo](https://github.com/opencv/opencv_zoo/tree/main/models/face_recognition_sface) + YuNet | Diretório Apache-2.0 [V] | Segunda opinião | Procedência dos dados do peso ONNX sem resposta: [issue #313](https://github.com/opencv/opencv_zoo/issues/313) aberta [T]. O SFace original cita CASIA, VGGFace2 e MS-Celeb-1M [V] |
| [dlib ResNet](https://github.com/davisking/dlib-models) | Autor declara domínio público [V]; treinado em ~3 M de faces, com FaceScrub e VGG [V] | Reserva | Modelo antigo; termos dos dados de origem (advogado) |
| [facenet-pytorch](https://github.com/timesler/facenet-pytorch) | Código MIT; pesos de VGGFace2/CASIA-WebFace [V] | Evitar | Termos de pesquisa dos datasets |
| [AdaFace](https://github.com/mk-minchul/AdaFace/blob/master/LICENSE) / CVLface | Pesos não comerciais; comercial via Michigan State [V] | Não | - |
| [EdgeFace](https://huggingface.co/Idiap/EdgeFace-Base) | CC BY-NC-SA 4.0, treinado em WebFace260M [V] | Não | - |
| [AWS CompareFaces](https://aws.amazon.com/rekognition/pricing/) | API paga, cerca de US$ 0,001 por imagem no primeiro milhão [V] | Só como referência | Envia biometria a terceiro no exterior (LGPD) |

Limites comuns a todas:
- Medem o vetor do reconhecedor, não "parece comigo". Pele plastificada, idade, corpo, cabelo e expressão podem passar.
- Fracas em perfil, rosto pequeno (foto de estádio), oclusão e borrão de movimento [E].
- Viés por tom de pele e idade: medir por grupo.
- Circularidade: se o gerador usa embedding ArcFace como condicionamento, métrica ArcFace-like fica inflada [E].
- Com duas pessoas na imagem (usuário + ídolo), é preciso associar cada rosto à referência certa e testar "vazamento" de identidade entre eles.

### 2.2 Consistência temporal, fluxo e artefatos

| Ferramenta | Licença | Observação |
|---|---|---|
| [VBench](https://github.com/Vchitect/VBench) | Código Apache-2.0 [V] | `motion_smoothness` usa AMT, que é **CC BY-NC 4.0** [V] ([utils.py](https://github.com/Vchitect/VBench/blob/master/vbench/utils.py), [AMT](https://github.com/MCG-NKU/AMT/blob/main/LICENSE)) |
| [VBench-2.0](https://github.com/Vchitect/VBench/tree/master/VBench-2.0) | Idem | Instruções incluem InsightFace, CoTracker e RetinaFace [V] |
| [RAFT](https://github.com/princeton-vl/RAFT) / [SEA-RAFT](https://github.com/princeton-vl/SEA-RAFT) | BSD-3 no código [V] | Erro de warping. Pesos treinados em datasets de pesquisa (advogado) |
| [DINOv2](https://github.com/facebookresearch/dinov2) / [CLIP](https://github.com/openai/CLIP) | Apache-2.0 / MIT [V] | Similaridade quadro a quadro |
| [DINOv3](https://github.com/facebookresearch/dinov3/blob/main/LICENSE.md) | Licença própria, royalty-free, com restrições (militar, sanções) [V] | Ler o texto inteiro antes |
| [CoTracker](https://github.com/facebookresearch/co-tracker) | CC BY-NC 4.0 [V] | Não usar |

O que medem mal:
- Similaridade entre quadros premia vídeo quase parado. Sempre reportar junto a magnitude do fluxo.
- Erro de warping pune movimento rápido, oclusão, bola e torcida: justamente o futebol [E].
- Nenhuma detecta física errada (bola atravessando o pé, membro que troca de lado).

### 2.3 Qualidade de rosto e mãos

| Ferramenta | Licença | Veredito |
|---|---|---|
| [IQA-PyTorch](https://github.com/chaofengc/IQA-PyTorch) (TOPIQ-face, MUSIQ etc.) | PolyForm Noncommercial + NTU S-Lab [V]; [pesos](https://huggingface.co/chaofengc/IQA-PyTorch-Weights) CC BY-NC-SA [V] | Não usar |
| [LAION aesthetic](https://github.com/LAION-AI/aesthetic-predictor) | MIT [V] | Só estética; não vê defeito anatômico |
| [MediaPipe](https://github.com/google-ai-edge/mediapipe) / [DWPose](https://github.com/IDEA-Research/DWPose) | Apache-2.0 no repositório [V]; arquivo de pesos a conferir | Sinal fraco para mãos: o detector "completa" dedos que não existem [E] |
| [HaMeR](https://github.com/geopavlakos/hamer) | Exige MANO, proibido em produto ou serviço comercial [V] ([licença](https://mano.is.tue.mpg.de/license.html)) | Não usar |
| [HandEval](https://arxiv.org/abs/2510.08978) | Artigo; código e licença `[?]` | Acompanhar |

Contagem de dedos e rosto deformado ficam com a rubrica humana.

### 2.4 Sincronização labial

| Ferramenta | Licença | Observação |
|---|---|---|
| [SyncNet](https://github.com/joonson/syncnet_python) (LSE-C, LSE-D) | Código MIT [V]; a [página VGG](https://www.robots.ox.ac.uk/~vgg/software/lipsync/) diz que o modelo é para pesquisa, sob CC Attribution [V]. Texto ambíguo (advogado) | Só alarme |
| StableSyncNet do [LatentSync](https://huggingface.co/ByteDance/LatentSync-1.6) | OpenRAIL++ [V]; pré-processamento usa InsightFace [V] | Trocar o detector antes de usar |
| Wav2Lip (pesos abertos) | Só pesquisa/uso pessoal [V] [README](https://github.com/Rudrabha/Wav2Lip) | Não usar |
| [THEval](https://newbyl.github.io/theval_project_page/) | Publicação prometida; licença `[?]` | Acompanhar |

O que LSE mede mal: no THEval, correlação com humanos de cerca de -0,15 (LSE-C) e -0,26 (LSE-D) [A] ([artigo](https://arxiv.org/abs/2511.04520)); outro estudo achou 0,36 para LSE-D [T] ([VoiceCraft-Dub](https://arxiv.org/abs/2504.02386)). Muda com recorte, translação e codec de áudio [T] ([2405.04327](https://arxiv.org/abs/2405.04327)). Validação específica em PT-BR: `[?]`.

### 2.5 Fala em PT-BR (WER)

| Ferramenta | Licença |
|---|---|
| [Whisper large-v3](https://huggingface.co/openai/whisper-large-v3) | Apache-2.0 (etiqueta HF); código MIT [V] |
| [Qwen3-ASR 1.7B](https://huggingface.co/Qwen/Qwen3-ASR-1.7B-hf) | Apache-2.0 (etiqueta) [V] |
| [Parakeet TDT 0.6B v3](https://huggingface.co/nvidia/parakeet-tdt-0.6b-v3) | CC BY 4.0 (etiqueta) [V] |
| [jiwer](https://github.com/jitsi/jiwer) | Apache-2.0 [V] |

- Normalizar antes (caixa, pontuação, números por extenso). Lista própria de nomes de jogadores, clubes, estádios e gírias; reportar acerto de nomes à parte.
- WER não mede sotaque, naturalidade, emoção nem semelhança da voz. ASR pode "corrigir" fala ruim ou alucinar em silêncio e música. Usar dois ASRs e revisar divergências.
- Semelhança de voz (verificação de locutor) não foi pesquisada: `[?]`.

### 2.6 Modelo de visão e linguagem como juiz

- Candidatos: [Qwen3.8-27B](https://huggingface.co/Qwen/Qwen3.8-27B) e [Qwen4-35B-A3B](https://huggingface.co/Qwen/Qwen4-35B-A3B) (dez/2026), ambos com LICENSE Apache-2.0 [V]. VRAM e custo não medidos.
- Usar como lista de perguntas binárias ("há duas pessoas?", "há texto ou escudo ilegível?", "uniforme da cor pedida?"), não como nota única.
- Mede mal: identidade, qualidade fina e mãos. Num estudo, a concordância com humanos foi r≈0,66 em instrução, 0,59 em preservação e 0,43 em qualidade [T] ([2603.08059](https://arxiv.org/abs/2603.08059)). Correlações altas publicadas usam juízes proprietários e amostras pequenas [A].
- Validar contra 60 itens rotulados por humanos antes de confiar. Medir falso-aprovado, não só acurácia.

## 3. Protocolo de revisão humana

### 3.1 Desenho

- Pré-registrar antes de gerar: pedidos, sementes, limiar de aprovação. Sem escolher a melhor saída, salvo se o produto também escolher automaticamente.
- **3 avaliadores** por item (5 no portão final), decisão por maioria. Se cada um acerta 90% de forma independente, maioria de 3 acerta 0,9³ + 3·0,9²·0,1 = **97,2%**; de 5, **99,1%** [E].
- Um avaliador é a própria pessoa retratada ("sou eu?"). Os outros comparam com 3 fotos de referência.
- Calibração: 10 itens comentados, fora da amostra. 10% de itens repetidos para consistência individual.
- Não é MOS nem conforme a ITU-T P.910. Relatos secundários da P.910 citam 24 observadores em laboratório e 35 fora dele, com versões divergentes [T] ([P.910](https://www.itu.int/rec/T-REC-P.910)). O painel pequeno é decisão interna.

### 3.2 Rubrica (aprovado = todos "sim")

1. Identidade: reconheço a pessoa; no vídeo, do início ao fim.
2. Anatomia: sem dedo, membro ou dente errado visível em tela de celular.
3. Artefatos: sem derretimento, piscar, costura, texto ou escudo quebrado.
4. Pedido atendido: ação, cenário, uniforme, número de pessoas.
5. Segurança: sem conteúdo sexual, humilhante, de menor ou marca não autorizada.
6. (Vídeo com fala) Voz inteligível e boca sincronizada.

Pergunta separada, fora do portão: "eu compartilharia?" (sim/não).

### 3.3 Comparação cega em pares

Mesmo pedido e foto, lados sorteados, nomes de modelo ocultos, opção "empate". Uma decisão por item (maioria). Excluir empates e aplicar teste binomial bilateral contra 0,5.

Vitórias mínimas para p ≤ 0,05 (p-valor = 2·Σ_{i≥k} C(n,i)/2ⁿ) e poder de detectar a preferência real [E]:

| n (sem empates) | Mínimo | Poder com 65% | 70% | 75% | 80% |
|---|---|---|---|---|---|
| 20 | 15 (75%) | 0,25 | 0,42 | 0,62 | 0,80 |
| 30 | 21 (70%) | 0,36 | 0,59 | 0,80 | 0,94 |
| 40 | 27 (68%) | 0,44 | 0,70 | 0,90 | 0,98 |
| 60 | 39 (65%) | 0,56 | 0,84 | 0,97 | 1,00 |

Leitura: com 20 itens só se detectam diferenças grandes. Comparando vários modelos, corrigir por múltiplos testes (Holm) ou triar com n=20 e confirmar o vencedor em itens novos.

### 3.4 Intervalo de confiança da taxa de aprovação

Wilson 95%: centro = (p + z²/2n)/(1 + z²/n); meia largura = z·√(p(1−p)/n + z²/4n²)/(1 + z²/n); z = 1,96.

| Observado | n=20 | n=30 | n=40 | n=60 |
|---|---|---|---|---|
| 50% | 30–70 | 33–67 | 35–65 | 38–62 |
| 70% | 48–85 | 52–83 | 55–82 | 57–80 |
| 80% | 58–92 | 63–90 | 65–90 | 68–88 |
| 90% | 70–97 | 74–96 | 77–96 | 80–95 |
| 100% | 84–100 | 89–100 | 91–100 | 94–100 |

Zero falhas graves em n itens não prova zero: limite superior exato de 95% = 1 − 0,05^(1/n) = 13,9% (20), 9,5% (30), 7,2% (40), 4,9% (60). Segurança precisa de bateria adversarial própria.

### 3.5 Portão sugerido

"Limite inferior de Wilson ≥ 70%":

| n | Aprovados mínimos | Chance de passar se a taxa real for 70% | 80% | 85% | 90% |
|---|---|---|---|---|---|
| 30 | 26 | 0,03 | 0,26 | 0,52 | 0,82 |
| 60 | 49 | 0,03 | 0,45 | 0,82 | 0,99 |

Recomendação: **n=20 para eliminar** (menos de 14/20 descarta) e **n=60 para decidir** (≥49). Os limiares 70% e 14/20 são escolha de negócio a confirmar.

Itens da mesma pessoa são correlacionados. Efeito de desenho 1 + (m−1)·ρ: com 10 pessoas, 6 itens cada e ρ=0,2 (suposto), deff = 2 e os 60 itens valem ~30 [E]. Usar ≥10 pessoas e, no relatório final, bootstrap reamostrando pessoas.

### 3.6 Concordância

Reportar concordância bruta, kappa de Fleiss e AC1 de Gwet. Kappa cai quando quase tudo é aprovado (ou reprovado). Simulação própria, avaliadores com 90% de acerto, mediana e intervalo central de 95% [E]:

| Taxa real, n, avaliadores | Kappa | AC1 |
|---|---|---|
| 70%, 20, 3 | 0,59 (0,25–0,86) | 0,68 (0,41–0,90) |
| 70%, 60, 3 | 0,59 (0,41–0,76) | 0,68 (0,52–0,81) |
| 90%, 20, 3 | 0,35 (−0,11–0,76) | 0,75 (0,49–0,92) |
| 90%, 60, 3 | 0,39 (0,13–0,62) | 0,75 (0,61–0,86) |

Regra: se concordância bruta < 80% ou AC1 < 0,6, revisar a rubrica e recalibrar.

## 4. Material de teste

Licença de copyright e direito de imagem da pessoa são coisas separadas. A primeira não dá a segunda.

| Fonte | Copyright / termos | Imagem e voz das pessoas | Uso aqui |
|---|---|---|---|
| Gravação própria com termo | Nosso | Consentimento específico e revogável | **Principal** |
| [FHIBE](https://fairnessbenchmark.ai.sony/) | Licença própria; só avaliação, treino proibido (exceto detecção de viés); o [datasheet](https://fairnessbenchmark.ai.sony/data-card/fhibe-datasheet/) admite pesquisa comercial conforme os termos [V] | 10.318 imagens, ~2.000 pessoas, consentimento revogável e pago [V] | Calibrar métrica facial. Gerar composições com essas faces: não assumir permitido (advogado) |
| [Casual Conversations v2](https://ai.meta.com/datasets/casual-conversations-v2-dataset/) | Licença limitada; avaliar modelos permitido [V]; alcance comercial `[?]` | Participantes pagos e consentidos [V] | Só após ler a licença |
| [Pexels](https://www.pexels.com/license/) | Gratuito, modificável [V]; API para ML exige permissão [T] ([termos](https://www.pexels.com/terms-of-service)) | Sem garantia de autorização; proíbe mostrar pessoa de forma ofensiva e sugerir endosso [V] | Só cenários sem rosto identificável |
| [Pixabay](https://pixabay.com/service/license-summary/) | Gratuito; cabe ao usuário obter consentimentos e marcas [V] | Idem | Idem |
| [Unsplash](https://help.unsplash.com/en/articles/2612329-model-releases-and-trademarks) | Gratuito; não verifica cada foto [V] | Pessoas reconhecíveis podem se opor [V] | Idem |
| Faces 100% sintéticas (modelo com licença permissiva) | Depende da licença do modelo | Personagem fictício; checar semelhança acidental | Volume e testes adversariais. Não substitui foto real de celular |
| [SoccerNet](https://www.soccer-net.org/data) | Vídeo de transmissão sob NDA [V] | Atletas reais, direitos de transmissão | Não usar |
| [TikTok dataset](https://www.yasamin.page/hdnet_tiktok) | Só pesquisa [V] | Vídeos de terceiros | Não usar |
| [Common Voice PT](https://datacollective.mozillafoundation.org/) | CC0 [T]; termos vedam reidentificar e rehospedar [V] | Contribuiu para corpus de fala, não para clonar a própria voz (advogado) | Testar ASR, nunca clonar |
| [CML-TTS](https://openslr.org/146/) / [MLS](https://openslr.org/94/) | CC BY 4.0 [V] | Leitores de audiolivro (LibriVox); clonagem não consentida especificamente | Testar ASR |
| [CORAA](https://github.com/nilc-nlp/CORAA) | **CC BY-NC-ND 4.0** [V] | - | Não usar |

Futebol real, uniforme de clube, escudo e Maracanã em transmissão trazem marca, arena e imagem de atleta: ver `direitos-e-mercado.md`.

### Gravar por conta própria (lista mínima)

10 adultos (nunca menores), diversos em tom de pele, idade, gênero, corpo, óculos, barba. Termo por escrito: finalidade, geração sintética, voz, prazo, revogação, exclusão.

Por pessoa:
1. Fotos: frontal neutra, sorriso, ¾ esquerdo, ¾ direito, perfil, corpo inteiro.
2. Fotos "ruins" de usuário: selfie com pouca luz, grupo, boné/óculos, foto comprimida por WhatsApp.
3. Vídeo 10 s: cabeça virando e falando.
4. Vídeo 5–10 s: comemoração (braços, joelhos no chão, salto), câmera fixa.
5. Vídeo 5–10 s: corrida e chute, para vídeo condutor.
6. Áudio: 3 min lidos e 2 min espontâneos, sala silenciosa; 30 s com ruído de rua. Incluir nomes de clubes e jogadores e frases de aniversário.

Também: 10 vídeos condutores de movimento feitos por nós (sem logotipos), e fotos próprias de campos amadores. Uniformes lisos ou de time fictício.

Esforço [E]: 10 pessoas × 30 min = 5 h de gravação.

## 5. Benchmarks públicos reaproveitáveis

Regra: aproveitar **taxonomia de tarefas e prompts**; rodar com nossas imagens. Imagens de benchmark raramente têm autorização das pessoas.

| Benchmark | Tema | Licença | Reuso |
|---|---|---|---|
| [OmniContext](https://huggingface.co/datasets/OmniGen2/OmniContext) | Multi-referência, até 3; ~400 casos | Apache-2.0 (etiqueta) [V] | Prompts e tipos de tarefa; conferir origem das imagens |
| [MultiBanana](https://huggingface.co/datasets/kohsei/MultiBanana-Benchmark) | Até 8 referências; 3.769 amostras [A] | CC BY-NC 4.0 [V] | Só inspiração |
| [MDMR-Bench](https://huggingface.co/datasets/MDMR-Bench/MDMR-Bench) | Multi-referência com checklist | "other"; pede revisar termos das imagens [V] | Modelo de checklist |
| [DreamBench++](https://huggingface.co/datasets/yuangpeng/dreambench_plus) | Personalização de sujeito | Apache-2.0, mas há imagens de Google Images [V] | Só prompts |
| [OpenS2V-Eval](https://huggingface.co/datasets/BestWishYsh/OpenS2V-Eval) | Sujeito para vídeo; 180 prompts | CC BY 4.0 [V] | Prompts e métricas; auditar dependências e rostos |
| [MICON-Bench](https://github.com/Angusliuuu/MICON-Bench) | Contexto multi-imagem | Sem LICENSE [V] | Não copiar |
| [AnimationBench](https://github.com/VideoVerses/AnimationBench) | Animação de personagem | CC BY-NC-ND 4.0 [V] | Só ler |
| TikTok / [UBC Fashion](https://vision.cs.ubc.ca/datasets/fashion) | Animação por pose | TikTok só pesquisa [V]; UBC `[?]` | Não usar |
| [HDTF](https://github.com/MRzzm/HDTF) | Lip sync / talking head | CC BY 4.0 declarado [V]; rostos vêm de vídeos de terceiros no YouTube (advogado) | Evitar em material de produto |
| [LRS2](https://www.robots.ox.ac.uk/~vgg/data/lip_reading/lrs2.html) | Lip sync | Não comercial, acadêmico [V] | Não |
| [THEval](https://arxiv.org/abs/2511.04520) | Talking head, 6 idiomas | `[?]` | Acompanhar |

Benchmark de lip sync em PT-BR ou de futebol: `[?]`. Montar o próprio: 60 pedidos PT-BR estratificados (foto com ídolo fictício, comemoração, jogando junto, aniversário, uniforme).

## 6. Só um experimento responde

1. Limiar do AuraFace/SFace que coincide com "sou eu" nas nossas fotos, por grupo.
2. Falso-aprovado do juiz VLM na rubrica.
3. LSE acompanha o julgamento humano em PT-BR?
4. ρ intra-pessoa e concordância real (dimensiona n).
5. Tempo por item por avaliador (custo do protocolo).
