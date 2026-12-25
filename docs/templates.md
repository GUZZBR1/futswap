# Como adicionar um template

Cada template é um `_template(...)` em `api/catalog.py`. A `Experience` (contrato público) sai
de `_template`; a `ImageSpec` ou `VideoSpec` fica só no servidor.

## Cena em vídeo (o que o site vende)

Uma entrada em `CLIPS`, no `api/catalog.py`: título, cena parada (com `{shirt}` onde a camisa do time entra) e
movimento. A foto vira a cena (qwen-2511, a mais parecida de 3 tentativas) e o servidor já manda animar (Wan 2.2 I2V-A14B, `workers/i2v`). Não precisa de vídeo-base.
Acrescente o mesmo id em `catalogo` (`web/app/config.js`) e gere as imagens e a demonstração:

    MODAL_ENVIRONMENT=viral uv run python -m experiments.cenas_times --cenas <id> --clubes flamengo santos ...
    MODAL_ENVIRONMENT=viral uv run python -m experiments.cenas_times --cenas <id> --video

Um teste falha se faltar template, imagem de algum time ou demonstração. Prefira movimentos curtos com um objeto só.

## Imagem

1. Escreva o prompt. Comece com `_IDENTITY`. Descreva enquadramento (rosto grande o bastante
   para ser reconhecido), direção e temperatura da luz, lente e textura de pele. Prefira frases
   afirmativas a listas do que evitar.
2. Opcional: assets de cenário ou uniforme em `assets/templates/<slug>/`, listados em
   `reference_assets` com um `provenance_id` (registro de licença). A foto do usuário é a primeira
   imagem; cite os assets no prompt como "second image", "third image".
3. Opcional: `model` (`klein-4b` ou `qwen-2511`), `width` e `height` (múltiplos de 32).
4. Adicione `_template(slug, título, descrição, ImageSpec(...), palavras-chave)`.

Para `model="qwen-2511"` em produção, baixe os pesos antes:
`modal run workers/image/app.py::download_weights --model qwen-2511`.

## Vídeo

1. Grave ou licencie o vídeo-base: uma única pessoa, de frente no primeiro quadro, sem cortes,
   até 77 quadros a 16 fps (4,8 s; o worker corta o excesso). Vertical 9:16, em plano médio:
   cabeça com cerca de 1/3 da altura, tronco embaixo. A escala da pessoa no vídeo vira a escala
   da saída: com a pessoa pequena, o rosto sai pequeno.
2. Salve em `assets/templates/<slug>/driving.mp4` e registre a licença em `provenance_id`.
3. Adicione `_template(..., VideoSpec(prompt=..., driving_video=ReferenceAsset(...)), ...)`.
   `mode="animate"` move a pessoa da foto; `mode="replace"` troca a pessoa dentro do vídeo-base.
   `resolution` é `480p` ou `720p`. Padrão de `VideoSpec`, em teste: `720p`, `steps=8`, `few_step_lora=True`.
   Máxima qualidade: `steps=20` sem a LoRA (cerca do dobro do custo). 480p com 4 passos piora rosto e mãos.
   `preview=_still("...")` descreve a imagem que o cliente aprova antes da animação; ela precisa ter o
   mesmo enquadramento do vídeo-base.
4. Deixe `availability="coming_soon"` até testar em GPU; depois mude para `available`.

Antes do primeiro uso: `modal deploy workers/video/app.py` e
`modal run workers/video/app.py::download_weights`. As medições em GPU estão mais abaixo.

## Verificação

`uv run pytest -q`. Um teste falha se um template `available` apontar para um arquivo que não existe.

## Licenças

Não usar InsightFace, YOLOv10 nem pesos ou assets não comerciais.

## Medição em GPU (2026-12-24)

Wan2.2-Animate-14B numa H100, `reacao-irritada`, 77 quadros, uma amostra de cada, foto sintética.

| Perfil | Saída | Inferência (quente) | Custo estimado | Semelhança do rosto (mediana) |
|---|---|---|---|---|
| 720p, 8 passos (padrão) | 704x1280 | 125 s | US$ 0,157 | 0,66 |
| 480p, 4 passos | 464x832 | 25 s | US$ 0,036 | 0,70 |

- Carga do modelo: 58 s (US$ 0,07) quando o contêiner está frio.
- Prompt fora do cache: mais 410 s (cerca de US$ 0,49) codificando em CPU dentro da H100. Antes de publicar um
  template novo: `modal run workers/video/app.py::cache_prompt --prompt "..."`.
- Visual: 720p é mais nítido; nessa amostra apareceram relógios que não estavam na foto. O 480p não mostrou
  mãos nem rosto quebrados.
- Custo por tempo de GPU medido, sem a subida do contêiner; não é a fatura.
