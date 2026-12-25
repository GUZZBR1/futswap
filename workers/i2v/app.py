"""Worker Wan2.2-I2V-A14B em 4 passos: anima a imagem aprovada sem trocar o rosto da pessoa.

Medido em 2026-12-24 com 6 pessoas e 6 cenas, semelhança média (SFace) entre a selfie e os quadros do vídeo:
FastWan TI2V-5B (workers/ti2v) 0,41, com quadros perto de 0; este, 0,70, pior quadro 0,48.
Em 480x832 o rosto fica igual ao de 704x1280 com um terço do tempo; 576x1024 é o meio-termo de nitidez.

Pesos (Apache-2.0): https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B-Diffusers, com o LoRA de 4 passos já fundido:
https://huggingface.co/lightx2v/Wan2.2-Distill-Loras. Antes da primeira chamada: `modal run workers/i2v/app.py::prepare_weights`.
"""

import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse

MODEL_ID = "Wan-AI/Wan2.2-I2V-A14B-Diffusers"
MODEL_REVISION = "596658fd9ca6b7b71d5057529bbf319ecbc61d74"
LORA_ID = "lightx2v/Wan2.2-Distill-Loras"
LORA_REVISION = "57adea585d1d21085e2dfc91ce3c7b646cdd9345"
GPU = "RTX-PRO-6000"  # 96 GB; medido: 78 GB em 480x832 e 89 GB em 704x1280
WEIGHTS = "/weights"
MODEL_DIR = f"{WEIGHTS}/wan22-i2v-4passos"
WIDTH, HEIGHT, FPS, STEPS = 576, 1024, 16, 4
OUTPUT_FPS = 32  # quadros intermediários calculados pelo ffmpeg: a 16 fps o movimento parece picotado
MAX_SECONDS = 5  # o modelo foi treinado em 81 quadros

app = modal.App("viral-i2v")
volume = modal.Volume.from_name("viral-weights", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg")
    .pip_install(
        "torch==2.16.0", "diffusers==0.43.0", "transformers", "accelerate", "peft", "sentencepiece", "ftfy",
        "pillow", "numpy", "safetensors", "huggingface_hub", "pydantic>=2.7",
    )
    .add_local_python_source("harness")
)


@app.function(
    image=image, volumes={WEIGHTS: volume}, timeout=5400, memory=140_000, cpu=8, ephemeral_disk=600_000, retries=0,
)
def prepare_weights() -> None:
    """Baixa o modelo, funde os dois LoRAs e grava o resultado no Volume (medido: 6 min)."""
    import torch
    from diffusers import WanImageToVideoPipeline
    from huggingface_hub import hf_hub_download, snapshot_download

    source = snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_dir="/tmp/wan")
    pipe = WanImageToVideoPipeline.from_pretrained(source, torch_dtype=torch.bfloat16)
    for name, second in (("high", False), ("low", True)):
        file = hf_hub_download(
            LORA_ID, f"wan2.2_i2v_A14b_{name}_noise_lora_rank64_lightx2v_4step_1022.safetensors",
            revision=LORA_REVISION, local_dir="/tmp/lora",
        )
        pipe.load_lora_weights(
            "/tmp/lora", weight_name=Path(file).name, adapter_name=name, load_into_transformer_2=second,
        )
    for transformer in (pipe.transformer, pipe.transformer_2):
        transformer.fuse_lora()
        transformer.unload_lora()
    pipe.save_pretrained(MODEL_DIR, max_shard_size="10GB")
    volume.commit()


def check_params(req: WorkerRequest) -> dict[str, Any]:
    if req.kind != "video":
        raise ValueError(f"kind deve ser 'video', veio {req.kind!r}")
    if not req.prompt.strip():
        raise ValueError("prompt vazio")
    seconds = req.params.get("seconds", MAX_SECONDS)
    if isinstance(seconds, bool) or not isinstance(seconds, int) or not 1 <= seconds <= MAX_SECONDS:
        raise ValueError(f"seconds deve ser inteiro entre 1 e {MAX_SECONDS}")
    person = next((a for a in req.assets if a.role == "person"), None)
    if person is None:
        raise ValueError("falta a imagem a animar (role person)")
    return {"frames": seconds * FPS + 1, "person": person}


def encode(raw: bytes, width: int, height: int, out: Path) -> None:
    """Quadros RGB de 8 bits para H.264, com o movimento suavizado até OUTPUT_FPS."""
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}",
         "-r", str(FPS), "-i", "-", "-vf", f"minterpolate=fps={OUTPUT_FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out)],
        input=raw, check=True,
    )


@app.cls(
    image=image, gpu=GPU, cpu=4, volumes={WEIGHTS: volume}, timeout=900, startup_timeout=600,
    scaledown_window=5,  # ocioso custa como gerando
    max_containers=3, retries=0,  # um por pedido em paralelo (VIRAL_WORKERS na API)
)
class Worker:
    @modal.enter()
    def load(self) -> None:
        import torch
        from diffusers import AutoencoderKLWan, FlowMatchEulerDiscreteScheduler, WanImageToVideoPipeline

        start = time.perf_counter()
        vae = AutoencoderKLWan.from_pretrained(MODEL_DIR, subfolder="vae", torch_dtype=torch.float32)
        self.pipe = WanImageToVideoPipeline.from_pretrained(MODEL_DIR, vae=vae, torch_dtype=torch.bfloat16)
        self.pipe.scheduler = FlowMatchEulerDiscreteScheduler(shift=5.0)
        self.pipe.to("cuda")
        self.load_s = time.perf_counter() - start
        self.served = False

    def _decode(self, latents: Any) -> bytes:
        import torch

        vae = self.pipe.vae
        mean, std = (
            torch.tensor(values).view(1, -1, 1, 1, 1).to(latents.device, torch.float32)
            for values in (vae.config.latents_mean, vae.config.latents_std)
        )
        with torch.inference_mode():
            video = vae.decode(latents.to(torch.float32) * std + mean, return_dict=False)[0][0]
        return ((video.permute(1, 2, 3, 0).clamp(-1, 1) + 1) * 127.5).round().byte().cpu().numpy().tobytes()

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
            start = time.perf_counter()
            photo = ImageOps.fit(Image.open(io.BytesIO(p["person"].data)).convert("RGB"), (WIDTH, HEIGHT))
            t.preprocess_s = time.perf_counter() - start

            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            latents = self.pipe(
                image=photo, prompt=req.prompt, width=WIDTH, height=HEIGHT, num_frames=p["frames"],
                num_inference_steps=STEPS, guidance_scale=1.0, guidance_scale_2=1.0, output_type="latent",
                generator=torch.Generator("cuda").manual_seed(req.seed),
            ).frames
            raw = self._decode(latents)
            t.inference_s = time.perf_counter() - start

            start = time.perf_counter()
            out = Path(tempfile.mkdtemp()) / "out.mp4"
            encode(raw, WIDTH, HEIGHT, out)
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
