# Tarefa: worker de vídeo

Leia também `docs/research/video.md`.
Arquivos: `workers/video/`, `tests/test_video_worker.py`.

`workers/video/app.py` com Wan 2.2 Animate 14B (https://huggingface.co/Wan-AI/Wan2.2-Animate-14B) e saída MP4. `params["mode"]`: `animate` (transferir movimento) ou `replace` (substituir personagem). Entradas: asset `person` (imagem) e asset `driving_video`. Preserve o áudio do vídeo de entrada quando existir. Máximo de 5 s, padrão 480p.

1. Leia em https://github.com/Wan-Video/Wan2.2 o pré-processamento e a inferência do Animate, e a documentação do Diffusers. Reutilize o pré-processamento oficial; não o reescreva.
2. A pesquisa aponta que o detector YOLOv10 do pré-processamento é AGPL. Confirme na fonte. Se for, troque-o por um detector de pessoa com licença permissiva, com a menor mudança possível e um comentário curto.
3. Exponha os steps como parâmetro e permita a LoRA de poucos steps da pesquisa, se a licença permitir uso comercial.

No relatório, diga em uma frase quanto do worker serviria para o SCAIL-2.
Verifique: `uv run pytest -q tests/test_video_worker.py` e `uv run python -c "import workers.video.app"`.
