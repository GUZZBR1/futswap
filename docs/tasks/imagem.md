# Tarefa: harness e worker de imagem

Leia também `docs/research/imagem.md`.
Arquivos: `harness/` (exceto `contracts.py`), `workers/image/`, `tests/test_harness.py`, `tests/test_image_worker.py`.

1. `harness/run.py`: `python -m harness.run --kind image --prompt ... --asset role=caminho:provenance_id [--param k=v] [--seed N] --out artifacts/`. O padrão é simulação: imprime a requisição validada, sem os bytes, e não chama nada remoto. Só com `--execute` chama `modal.Cls.from_name("viral-<kind>", "Worker")`, mede `wall_s` e grava o arquivo gerado e o `report.json` (modelo `Report`).
2. `harness/pricing.json`: preço por segundo de cada GPU, lido de https://modal.com/pricing, com URL e data. Custo estimado = soma dos tempos × preço; GPU sem preço resulta em `None`.
3. `workers/image/app.py`: dois modelos via Diffusers, com 1 ou mais imagens de referência. `params["model"]` escolhe, e o harness o repassa como parâmetro de classe do Modal. Um contêiner carrega um só modelo.
   - `klein-4b`: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B
   - `qwen-2511` (padrão, segura melhor o rosto): https://huggingface.co/Qwen/Qwen-Image-Edit-2511 com LoRA Lightning
4. Testes com worker falso para CLI, custo, montagem do report e erro.

Verifique: `uv run pytest -q` e `uv run python -c "import workers.image.app"`.
