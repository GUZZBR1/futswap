# Tarefa: workers de voz e lip sync

Arquivos: `workers/audio/`, `workers/lipsync/`, `tests/test_audio_worker.py`, `tests/test_lipsync_worker.py`. Conclua o primeiro worker antes do segundo.

1. `workers/audio/app.py`: Qwen3-TTS 0.6B Base (https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base). Entradas: `prompt` em português brasileiro (até 300 caracteres), asset `voice` (gravação autorizada) e `params["voice_transcript"]` se o modelo precisar. Saída WAV.
2. `workers/lipsync/app.py`: MuseTalk 1.5 (https://github.com/TMElyralab/MuseTalk). Entradas: assets `base_video` e `speech` (até 15 s). Saída MP4 com o áudio novo. Reutilize a inferência oficial. Guarde o avatar pré-processado em um Volume, com chave pelo SHA-256 do vídeo-base, para o segundo uso pular essa etapa.

Confira a licença do código, dos pesos e de cada dependência (detecção facial, pose, face-parsing, VAE, Whisper) e aponte as que proíbem uso comercial.
Verifique: `uv run pytest -q tests/test_audio_worker.py tests/test_lipsync_worker.py` e importe os dois módulos com `uv run python -c`.
