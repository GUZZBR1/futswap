# Como adicionar um template

Cada template é um `_template(...)` em `api/catalog.py`. A `Experience` (contrato público) sai
de `_template`; a `ImageSpec` ou `VideoSpec` fica só no servidor.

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
   `resolution` é `480p` ou `720p`. Padrão de `VideoSpec`: `720p`, `steps=20`, `few_step_lora=False`.
   `steps=4` com `few_step_lora=True` é o modo barato.
4. Deixe `availability="coming_soon"` até testar em GPU; depois mude para `available`.

Antes do primeiro uso: `modal deploy workers/video/app.py` e
`modal run workers/video/app.py::download_weights`. O worker de vídeo ainda não foi testado em GPU.

## Verificação

`uv run pytest -q`. Um teste falha se um template `available` apontar para um arquivo que não existe.

## Licenças

Não usar InsightFace, YOLOv10 nem pesos ou assets não comerciais.
