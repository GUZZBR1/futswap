"""Worker FastWan2.2-TI2V-5B: texto (e, opcionalmente, imagem inicial) para vídeo vertical.

FastWan é a destilação do Wan2.2-TI2V-5B (Apache-2.0) para 4 passos, sem guidance:
https://huggingface.co/FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers

Decodifica com o TAEW2.2-Super (MIT, https://github.com/madebyollin/taehv). Medido numa L40S em
704x1280 e 73 quadros (workers/ti2v/bench.py): o VAE original levava 34,4 s dos 44 s; este, 0,5 s.

Antes da primeira chamada: `modal run workers/ti2v/app.py::download_weights`.
"""

import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse

APP_NAME = "viral-ti2v"
MODEL_ID = "FastVideo/FastWan2.2-TI2V-5B-FullAttn-Diffusers"
MODEL_REVISION = "3e187042a324f6f5fb68fd22110a78725253de8f"
GPU = "L40S"  # 48 GB
WEIGHTS = "/weights"
MODEL_DIR = f"{WEIGHTS}/fastwan-ti2v-5b"
WIDTH, HEIGHT, FPS, STEPS = 704, 1280, 24, 4
MAX_SECONDS = 10  # o modelo foi treinado em 5 s; acima disso a qualidade pode cair
TAEHV = "https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98"

app = modal.App(APP_NAME)
weights = modal.Volume.from_name(f"{APP_NAME}-weights", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg", "curl")
    .pip_install(
        "torch==2.16.0", "diffusers==0.43.0", "transformers", "accelerate", "sentencepiece", "ftfy",
        "huggingface_hub", "pillow", "numpy", "pydantic>=2.7", "tqdm",
    )
    .run_commands(*(f"curl -fsSL -o /root/{f} {TAEHV}/{f}" for f in ("taehv.py", "taew2_2_super.pth")))
    .add_local_python_source("harness")
)


@app.function(image=image, volumes={WEIGHTS: weights}, timeout=7200)
def download_weights() -> None:
    from huggingface_hub import snapshot_download

    snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_dir=MODEL_DIR)
    weights.commit()


def check_params(req: WorkerRequest) -> dict[str, Any]:
    if req.kind != "video":
        raise ValueError(f"kind deve ser 'video', veio {req.kind!r}")
    if not req.prompt.strip():
        raise ValueError("prompt vazio")
    seconds = req.params.get("seconds", 3)
    if isinstance(seconds, bool) or not isinstance(seconds, int) or not 1 <= seconds <= MAX_SECONDS:
        raise ValueError(f"seconds deve ser inteiro entre 1 e {MAX_SECONDS}")
    person = next((a for a in req.assets if a.role == "person"), None)
    return {"frames": seconds * FPS + 1, "person": person}


def _encode(frames, out: Path) -> None:
    """Quadros float [0, 1] para H.264; o export padrão do Diffusers grava com bitrate baixo."""
    import numpy as np

    height, width = frames[0].shape[:2]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)]
    raw = b"".join((np.clip(f, 0, 1) * 255).round().astype(np.uint8).tobytes() for f in frames)
    subprocess.run(cmd, input=raw, check=True)


@app.cls(
    image=image, gpu=GPU, volumes={WEIGHTS: weights}, timeout=1800,
    # Ocioso custa como gerando: 60 s de espera na L40S são US$ 0,033, e carregar de novo, US$ 0,009 (17 s).
    # Em lote as chamadas vêm uma atrás da outra e o contêiner continua quente.
    scaledown_window=5,
    max_containers=3, retries=0,  # um por pedido em paralelo (VIRAL_WORKERS na API)
)
class Worker:
    @modal.enter()
    def load(self) -> None:
        import sys

        import torch
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline, WanPipeline

        sys.path.insert(0, "/root")
        from taehv import TAEHV as TinyDecoder

        start = time.perf_counter()
        vae = AutoencoderKLWan.from_pretrained(MODEL_DIR, subfolder="vae", torch_dtype=torch.float32)
        vae.enable_tiling()  # o VAE original só codifica a imagem inicial (i2v)
        self.t2v = WanPipeline.from_pretrained(MODEL_DIR, vae=vae, torch_dtype=torch.bfloat16)
        self.t2v.scheduler = UniPCMultistepScheduler.from_config(self.t2v.scheduler.config, flow_shift=8.0)
        self.t2v.to("cuda")
        self.i2v = WanImageToVideoPipeline(**self.t2v.components, expand_timesteps=True)
        self.decoder = TinyDecoder("/root/taew2_2_super.pth").to("cuda", torch.float16).eval()
        self.load_s = time.perf_counter() - start
        self.served = False

    @modal.method()
    def generate(self, request: dict) -> dict:
        import io

        import torch
        from PIL import Image, ImageOps

        cold = not self.served
        self.served = True
        base = dict(model_id=MODEL_ID, model_revision=MODEL_REVISION, gpu=GPU, cold_start=cold)
        t = Timings(load_s=self.load_s if cold else 0.0)
        req = None
        try:
            req = WorkerRequest.model_validate(request)
            p = check_params(req)
            args = dict(prompt=req.prompt, width=WIDTH, height=HEIGHT, num_frames=p["frames"],
                        num_inference_steps=STEPS, guidance_scale=1.0, output_type="latent",
                        generator=torch.Generator("cuda").manual_seed(req.seed))
            pipe = self.t2v
            start = time.perf_counter()
            if p["person"]:
                pipe = self.i2v
                image = Image.open(io.BytesIO(p["person"].data)).convert("RGB")
                args["image"] = ImageOps.fit(image, (WIDTH, HEIGHT))
            t.preprocess_s = time.perf_counter() - start

            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            latents = pipe(**args).frames
            with torch.inference_mode():  # o TAEHV usa o latente sem escala, em ordem (lote, tempo, canais)
                video = self.decoder.decode_video(latents.transpose(1, 2).to(torch.float16), show_progress_bar=False)
            frames = video[0].permute(0, 2, 3, 1).float().cpu().numpy()
            t.inference_s = time.perf_counter() - start

            start = time.perf_counter()
            out = Path(tempfile.mkdtemp()) / "out.mp4"
            _encode(frames, out)
            t.postprocess_s = time.perf_counter() - start
            return WorkerResponse(
                job_id=req.job_id, status="ok", timings=t, mime="video/mp4", data=out.read_bytes(),
                width=WIDTH, height=HEIGHT, peak_vram_gb=torch.cuda.max_memory_allocated() / 1e9, **base,
            ).model_dump()
        except Exception as exc:
            return WorkerResponse(
                job_id=req.job_id if req else "", status="error", timings=t,
                error=f"{type(exc).__name__}: {exc}", **base,
            ).model_dump()
