"""Benchmark do FastWan2.2-TI2V-5B: tempo por etapa, por GPU, resolução e decodificador.

    modal run workers/ti2v/bench.py --gpus L40S,H100 --first-frame foto.png --out pasta

Grava results.json e os vídeos, para olhar a qualidade junto com o tempo. Gasta GPU.
"""

import io
import json
import subprocess
import tempfile
import time
from pathlib import Path

import modal

WEIGHTS = "/weights"
MODEL_DIR = f"{WEIGHTS}/fastwan-ti2v-5b"
TAEHV = "https://raw.githubusercontent.com/madebyollin/taehv/9055eee0391548d1787938d040a161cbe396bf98"
FPS, FRAMES = 24, 73
SIZES = {"704x1280": (704, 1280), "576x1024": (576, 1024)}

app = modal.App("viral-ti2v-bench")
weights = modal.Volume.from_name("viral-ti2v-weights")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("ffmpeg", "curl")
    .pip_install("torch==2.16.0", "diffusers==0.43.0", "transformers", "accelerate", "sentencepiece", "ftfy",
                 "pillow", "numpy", "tqdm")
    .run_commands(*(f"curl -fsSL -o /root/{f} {TAEHV}/{f}" for f in ("taehv.py", "taew2_2.pth", "taew2_2_super.pth")))
)


@app.cls(image=image, gpu="L40S", volumes={WEIGHTS: weights}, timeout=1800, memory=49152, max_containers=1)
class Bench:
    @modal.enter()
    def load(self) -> None:
        import sys

        import torch
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline, WanPipeline

        sys.path.insert(0, "/root")
        from taehv import TAEHV as Tiny

        start = time.perf_counter()
        vae = AutoencoderKLWan.from_pretrained(MODEL_DIR, subfolder="vae", torch_dtype=torch.float32)
        self.t2v = WanPipeline.from_pretrained(MODEL_DIR, vae=vae, torch_dtype=torch.bfloat16)
        self.t2v.scheduler = UniPCMultistepScheduler.from_config(self.t2v.scheduler.config, flow_shift=8.0)
        self.vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
        if self.vram_gb > 30:
            self.t2v.to("cuda")
        else:  # 24 GB: os modelos não cabem juntos
            self.t2v.enable_model_cpu_offload()
        self.i2v = WanImageToVideoPipeline(**self.t2v.components, expand_timesteps=True)
        if self.vram_gb <= 30:
            self.i2v.enable_model_cpu_offload()
        self.tiny = {n: Tiny(f"/root/{n}.pth").to("cuda", torch.float16).eval() for n in ("taew2_2", "taew2_2_super")}
        self.load_s = time.perf_counter() - start

    def _timed(self, fn):
        import torch

        torch.cuda.synchronize()
        start = time.perf_counter()
        out = fn()
        torch.cuda.synchronize()
        return out, round(time.perf_counter() - start, 2)

    def _mp4(self, frames) -> bytes:
        """frames: uint8 (T, H, W, 3)."""
        path = Path(tempfile.mkdtemp()) / "o.mp4"
        height, width = frames.shape[1:3]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                        f"{width}x{height}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18",
                        "-pix_fmt", "yuv420p", str(path)], input=frames.tobytes(), check=True)
        return path.read_bytes()

    def _decode(self, name: str, latents):
        import torch

        vae = self.t2v.vae
        if name in self.tiny:  # o TAEHV usa o latente como o modelo entrega, sem escala
            video = self.tiny[name].decode_video(latents.transpose(1, 2).to(torch.float16), parallel=self.vram_gb > 30,
                                                 show_progress_bar=False)[0]
            return (video.permute(0, 2, 3, 1).float().clamp(0, 1) * 255).round().byte().cpu().numpy()
        dtype = torch.float32 if name == "vae-fp32-tiled" else torch.bfloat16
        vae.to("cuda", dtype)
        vae.enable_tiling() if name == "vae-fp32-tiled" else vae.disable_tiling()
        shape = (1, vae.config.z_dim, 1, 1, 1)
        mean = torch.tensor(vae.config.latents_mean, device="cuda", dtype=dtype).view(shape)
        std = torch.tensor(vae.config.latents_std, device="cuda", dtype=dtype).view(shape)
        video = vae.decode(latents.to(dtype) * std + mean, return_dict=False)[0][0]
        return ((video.permute(1, 2, 3, 0).float() / 2 + 0.5).clamp(0, 1) * 255).round().byte().cpu().numpy()

    @modal.method()
    def run(self, cases: list[dict], first_frame: bytes | None) -> dict:
        import torch
        from PIL import Image, ImageOps

        rows, videos = [], {}
        with torch.inference_mode():
            for case in cases:
                width, height = SIZES[case["size"]]
                tag = f"{case['mode']}-{case['size']}"
                try:
                    torch.cuda.reset_peak_memory_stats()
                    (embeds, _), text_s = self._timed(lambda: self.t2v.encode_prompt(
                        case["prompt"], do_classifier_free_guidance=False, device=torch.device("cuda")))
                    args = dict(prompt_embeds=embeds, width=width, height=height, num_frames=FRAMES,
                                num_inference_steps=4, guidance_scale=1.0, output_type="latent",
                                generator=torch.Generator("cuda").manual_seed(case["seed"]))
                    pipe = self.t2v
                    if case["mode"] == "i2v":
                        pipe = self.i2v
                        picture = Image.open(io.BytesIO(first_frame)).convert("RGB")
                        args["image"] = ImageOps.fit(picture, (width, height))
                    latents, denoise_s = self._timed(lambda: pipe(**args).frames)
                    for decoder in case["decoders"]:
                        frames, decode_s = self._timed(lambda: self._decode(decoder, latents))
                        data, encode_s = self._timed(lambda: self._mp4(frames))
                        name = f"{tag}-{decoder}"
                        videos[name] = data
                        rows.append(dict(name=name, text_s=text_s, denoise_s=denoise_s, decode_s=decode_s,
                                         encode_s=encode_s, peak_gb=round(torch.cuda.max_memory_allocated() / 1e9, 1)))
                except Exception as exc:  # falta de memória numa GPU pequena é um resultado
                    rows.append(dict(name=tag, error=f"{type(exc).__name__}: {str(exc)[:200]}"))
                    torch.cuda.empty_cache()
        return {"load_s": round(self.load_s, 1), "vram_gb": round(self.vram_gb), "rows": rows, "videos": videos}


@app.local_entrypoint()
def main(gpus: str = "L40S", first_frame: str = "", out: str = "artifacts/bench", prompt: str = "") -> None:
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    picture = Path(first_frame).read_bytes() if first_frame else None
    every = ["vae-fp32-tiled", "vae-bf16", "taew2_2_super", "taew2_2"]
    # o primeiro caso repetido separa o aquecimento da GPU do tempo normal
    plan = [("t2v", "704x1280", ["vae-fp32-tiled"]), ("t2v", "704x1280", every), ("t2v", "576x1024", every)]
    if picture:
        plan += [("i2v", "704x1280", ["vae-bf16", "taew2_2_super"]), ("i2v", "576x1024", ["taew2_2_super"])]
    cases = [dict(mode=m, size=s, decoders=d, prompt=prompt, seed=11) for m, s, d in plan]
    results = json.loads((folder / "results.json").read_text()) if (folder / "results.json").exists() else {}
    for gpu in gpus.split(","):
        start = time.time()
        try:
            res = Bench.with_options(gpu=gpu)().run.remote(cases, picture)
        except Exception as exc:
            print(gpu, "falhou:", exc)
            continue
        for name, data in res.pop("videos").items():
            (folder / f"{gpu}-{name}.mp4").write_bytes(data)
        res["wall_s"] = round(time.time() - start, 1)
        results[gpu] = res
        (folder / "results.json").write_text(json.dumps(results, indent=1))
        print(gpu, json.dumps(res))
