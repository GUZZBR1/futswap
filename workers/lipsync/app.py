"""Worker de lip sync: MuseTalk 1.5 troca o áudio de um vídeo-base.

Código: https://github.com/TMElyralab/MuseTalk (MIT), commit fixado em MUSETALK_COMMIT.
Pesos: https://huggingface.co/TMElyralab/MuseTalk (MIT no card), mas treinados com HDTF:
o próprio NOTICE manda confirmar uso comercial com os mantenedores do HDTF.
Face-parsing (79999_iter.pth) foi treinado com CelebAMask-HQ, cuja licença é só para
pesquisa não comercial: bloqueia uso comercial até revisão jurídica.

A inferência é o script oficial scripts/realtime_inference.py, executado in-process
com runpy. O avatar pré-processado fica no Volume em results/v15/avatars/<sha256 do vídeo>.
"""

import hashlib
import json
import mimetypes
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import time

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse

APP_NAME = "viral-lipsync"
MODEL_ID = "TMElyralab/MuseTalk"
MODEL_REVISION = "b32b9e5e6dcb70f4c9206ca35d094a6e9eec5975"  # API do HF, 2026-12-23
MUSETALK_COMMIT = "69963839c0cdb66f63a6530c98a329dc3015138b"  # API do GitHub, 2026-12-23
MUSETALK_DIR = "/opt/MuseTalk"
WEIGHTS_DIR = "/weights"
AVATAR_FILES = ("avator_info.json", "latents.pt", "coords.pkl", "mask_coords.pkl")
MAX_SPEECH_S = 15.0
# UNet fp16 e VAE cabem folgados em 24 GB; L4 tem 24 GB e suporta bf16.
GPU = "L4"


def validate(req: WorkerRequest) -> str | None:
    if not any(a.role == "base_video" for a in req.assets):
        return "asset base_video ausente"
    if not any(a.role == "speech" for a in req.assets):
        return "asset speech ausente"
    return None


def cache_key(video: bytes) -> str:
    return hashlib.sha256(video).hexdigest()


def avatar_pronto(pasta: str) -> bool:
    return all(os.path.exists(os.path.join(pasta, nome)) for nome in AVATAR_FILES)


def duration_s(path: str) -> float:
    saida = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(saida)


def error_response(req: WorkerRequest, message: str, cold: bool, timings: Timings) -> dict:
    return WorkerResponse(
        job_id=req.job_id, status="error", model_id=MODEL_ID, model_revision=MODEL_REVISION,
        gpu=GPU, cold_start=cold, timings=timings, error=message,
    ).model_dump()


app = modal.App(APP_NAME)
weights = modal.Volume.from_name("viral-lipsync-weights", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.10")
    .apt_install("ffmpeg", "git")
    .run_commands(
        f"git clone https://github.com/TMElyralab/MuseTalk {MUSETALK_DIR}",
        f"cd {MUSETALK_DIR} && git checkout {MUSETALK_COMMIT}",
    )
    .run_commands(
        "pip install torch==2.0.1 torchvision==0.15.2 torchaudio==2.0.2"
        " --index-url https://download.pytorch.org/whl/cu118",
        f"pip install -r {MUSETALK_DIR}/requirements.txt",
    )
    .uv_pip_install("pydantic>=2.7")
    .add_local_python_source("harness")
)


@app.function(image=image, volumes={WEIGHTS_DIR: weights}, timeout=3600, retries=0)
def fetch_weights() -> None:
    import gdown
    import urllib.request
    from huggingface_hub import snapshot_download

    modelos = f"{WEIGHTS_DIR}/models"
    snapshot_download("TMElyralab/MuseTalk", revision=MODEL_REVISION, local_dir=modelos,
                      allow_patterns=["musetalkV15/*"])
    snapshot_download("stabilityai/sd-vae-ft-mse", revision="31f26fdeee1355a5c34592e401dd41e45d25a493",
                      local_dir=f"{modelos}/sd-vae",
                      allow_patterns=["config.json", "diffusion_pytorch_model.bin"])
    snapshot_download("openai/whisper-tiny", revision="169d4a4341b33bc18d8881c4b69c2e104e1cc0af",
                      local_dir=f"{modelos}/whisper",
                      allow_patterns=["config.json", "pytorch_model.bin", "preprocessor_config.json"])
    snapshot_download("yzd-v/DWPose", revision="1a7144101628d69ee7a3768d1ee3a094070dc388",
                      local_dir=f"{modelos}/dwpose", allow_patterns=["dw-ll_ucoco_384.pth"])

    face = f"{modelos}/face-parse-bisent"
    os.makedirs(face, exist_ok=True)
    # Link do README oficial (Google Drive). Sem hash fixado: conferir antes de usar.
    if not gdown.download(id="154JgKpzCPW82qINcVieuPH3fZ2e0P812", output=f"{face}/79999_iter.pth"):
        raise RuntimeError("download do face-parsing falhou")
    urllib.request.urlretrieve("https://download.pytorch.org/models/resnet18-5c106cde.pth",
                               f"{face}/resnet18-5c106cde.pth")
    weights.commit()


@app.cls(
    image=image, gpu=GPU, volumes={WEIGHTS_DIR: weights}, timeout=900,
    scaledown_window=10, max_containers=1, retries=0,
)
class Worker:
    @modal.enter()
    def setup(self) -> None:
        # O script oficial lê ./models e ./results dentro do repositório: aponta para o Volume.
        for nome in ("models", "results"):
            os.makedirs(f"{WEIGHTS_DIR}/{nome}", exist_ok=True)
            origem = f"{MUSETALK_DIR}/{nome}"
            if not os.path.exists(origem):
                os.symlink(f"{WEIGHTS_DIR}/{nome}", origem)
        self.primeira_chamada = True

    @modal.method()
    def generate(self, request: dict) -> dict:
        import torch

        req = WorkerRequest.model_validate(request)
        cold = self.primeira_chamada
        self.primeira_chamada = False
        # O script oficial carrega os modelos a cada execução, então load_s fica zerado.
        timings = Timings()

        erro = validate(req)
        if erro:
            return error_response(req, erro, cold, timings)
        trabalho = tempfile.mkdtemp()
        try:
            base = next(a for a in req.assets if a.role == "base_video")
            fala = next(a for a in req.assets if a.role == "speech")
            video_path = f"{trabalho}/base{mimetypes.guess_extension(base.mime) or '.mp4'}"
            fala_path = f"{trabalho}/speech{mimetypes.guess_extension(fala.mime) or '.wav'}"
            with open(video_path, "wb") as f:
                f.write(base.data)
            with open(fala_path, "wb") as f:
                f.write(fala.data)
            duracao = duration_s(fala_path)
            if duracao > MAX_SPEECH_S:
                return error_response(req, f"speech com {duracao:.1f} s; máximo {MAX_SPEECH_S:.0f} s",
                                      cold, timings)

            chave = cache_key(base.data)
            avatar = f"{WEIGHTS_DIR}/results/v15/avatars/{chave}"
            preparar = not avatar_pronto(avatar)
            if preparar:
                shutil.rmtree(avatar, ignore_errors=True)
            clip = hashlib.sha256(fala.data).hexdigest()[:16]
            # JSON é YAML válido; o script oficial lê com OmegaConf.
            config = f"{trabalho}/config.yaml"
            with open(config, "w") as f:
                json.dump({chave: {"preparation": preparar, "video_path": video_path,
                                   "bbox_shift": 0, "audio_clips": {clip: fala_path}}}, f)

            cwd = os.getcwd()
            os.chdir(MUSETALK_DIR)
            sys.path.insert(0, MUSETALK_DIR)
            sys.argv = [
                "realtime_inference.py", "--version", "v15", "--inference_config", config,
                "--unet_model_path", "./models/musetalkV15/unet.pth",
                "--unet_config", "./models/musetalkV15/musetalk.json",
                "--whisper_dir", "./models/whisper", "--ffmpeg_path", "/usr/bin",
            ]
            try:
                torch.cuda.reset_peak_memory_stats()
                inicio = time.monotonic()
                try:
                    runpy.run_module("scripts.realtime_inference", run_name="__main__")
                except SystemExit as saida:
                    if saida.code not in (None, 0):
                        raise RuntimeError(f"MuseTalk terminou com código {saida.code}") from saida
                timings.inference_s = time.monotonic() - inicio
            finally:
                os.chdir(cwd)
                sys.path.remove(MUSETALK_DIR)

            saida_video = f"{avatar}/vid_output/{clip}.mp4"
            with open(saida_video, "rb") as f:
                video = f.read()
            os.remove(saida_video)
            if preparar:
                weights.commit()

            return WorkerResponse(
                job_id=req.job_id, status="ok", model_id=MODEL_ID, model_revision=MODEL_REVISION,
                gpu=GPU, cold_start=cold, timings=timings, mime="video/mp4", data=video,
                peak_vram_gb=torch.cuda.max_memory_allocated() / 1e9,
            ).model_dump()
        except Exception as exc:
            return error_response(req, str(exc) or type(exc).__name__, cold, timings)
        finally:
            shutil.rmtree(trabalho, ignore_errors=True)
