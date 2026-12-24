"""Primeiro teste real: a foto de uma pessoa vira cenas de futebol.

    uv run modal run experiments/teste1_foto.py --foto caminho/da/foto.jpg

Sem --foto, gera antes um retrato fictício e o usa como referência.
"""

import io
import json
import time
from pathlib import Path

import modal

MODEL = "black-forest-labs/FLUX.2-klein-4B"
REVISION = "e7b7dc27f91deacad38e78976d1f2b499d76a294"
GPU = "A10"
GPU_USD_PER_S = 0.000275  # https://modal.com/pricing, 2026-12-23

RETRATO = (
    "Photorealistic smartphone portrait of a fictional 30-year-old Brazilian man, "
    "short curly black hair, trimmed beard, plain grey t-shirt, daylight, front view."
)
CENAS = {
    "gol": (
        "The same person from the reference image, identical face, celebrating a goal on the pitch "
        "of a packed football stadium at night, arms open, shouting with joy, plain yellow football "
        "shirt without logos, floodlights, photorealistic sports photography."
    ),
    "selfie": (
        "The same person from the reference image, identical face, taking a selfie in the stands of a "
        "packed football stadium at sunset, plain green football shirt without logos, "
        "photorealistic smartphone photo."
    ),
    "chute": (
        "Full body shot of the same person from the reference image, identical face, kicking a "
        "football on a grass pitch, plain blue football kit without logos, "
        "photorealistic sports photography."
    ),
}

app = modal.App("viral-teste1")
weights = modal.Volume.from_name("viral-teste1-weights", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("torch", "diffusers==0.43.0", "transformers", "accelerate", "pillow")
    .env({"HF_HOME": "/weights"})
)


@app.function(image=image, volumes={"/weights": weights}, timeout=900, retries=0)
def baixar() -> None:
    """Baixa os pesos em CPU, para a GPU não ficar parada esperando."""
    from huggingface_hub import snapshot_download

    # O arquivo único na raiz repete o transformer; o Diffusers não o usa.
    snapshot_download(MODEL, revision=REVISION, ignore_patterns=["flux-2-klein-4b.safetensors"])
    weights.commit()


@app.function(
    image=image, gpu=GPU, volumes={"/weights": weights}, memory=16384,
    timeout=420, max_containers=1, scaledown_window=2, retries=0,
)
def gerar(foto: bytes | None) -> tuple[dict[str, bytes], dict]:
    import torch
    from diffusers import Flux2KleinPipeline
    from PIL import Image, ImageOps

    inicio = time.monotonic()
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.bfloat16)
    # Offload por componente: os pesos somam 16 GB e a GPU tem 24 GB.
    pipe.enable_model_cpu_offload()
    tempos = {"carga_s": round(time.monotonic() - inicio, 1)}

    saidas: dict[str, bytes] = {}

    def rodar(nome, prompt, ref=None):
        t = time.monotonic()
        img = pipe(
            image=ref, prompt=prompt, width=832, height=1024,
            num_inference_steps=4, guidance_scale=1.0,
            generator=torch.Generator("cuda").manual_seed(0),
        ).images[0]
        tempos[f"{nome}_s"] = round(time.monotonic() - t, 1)
        buf = io.BytesIO()
        img.save(buf, "PNG")
        saidas[nome] = buf.getvalue()
        return img

    if foto:
        ref = ImageOps.exif_transpose(Image.open(io.BytesIO(foto))).convert("RGB")
        ref.thumbnail((1024, 1024))
    else:
        ref = rodar("retrato_ficticio", RETRATO)
    for nome, prompt in CENAS.items():
        rodar(nome, prompt, ref)

    tempos["total_s"] = round(time.monotonic() - inicio, 1)
    tempos["vram_pico_gb"] = round(torch.cuda.max_memory_allocated() / 1e9, 1)
    return saidas, tempos


@app.local_entrypoint()
def main(foto: str = ""):
    baixar.remote()
    saidas, tempos = gerar.remote(Path(foto).read_bytes() if foto else None)
    destino = Path("artifacts/teste1") / time.strftime("%Y%m%d-%H%M%S")
    destino.mkdir(parents=True)
    for nome, dados in saidas.items():
        (destino / f"{nome}.png").write_bytes(dados)
    # Só GPU durante a função; boot do contêiner, CPU e RAM ficam de fora.
    tempos["gpu_usd_estimado"] = round(tempos["total_s"] * GPU_USD_PER_S, 4)
    report = {"model": MODEL, "revision": REVISION, "gpu": GPU, "ai_generated": True, **tempos}
    (destino / "report.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    print(destino)
