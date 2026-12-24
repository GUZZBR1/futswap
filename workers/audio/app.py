"""Worker de voz: Qwen3-TTS 0.6B Base narra o prompt com a voz autorizada.

Modelo: https://huggingface.co/Qwen/Qwen3-TTS-12Hz-0.6B-Base
Licença: Apache-2.0 (etiqueta do modelo no HF e LICENSE do repositório QwenLM/Qwen3-TTS).
"""

import io
import time

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse

APP_NAME = "viral-audio"
MODEL_ID = "Qwen/Qwen3-TTS-12Hz-0.6B-Base"
MODEL_REVISION = "5d83992436eae1d760afd27aff78a71d676296fc"  # API do HF, 2026-12-23
WEIGHTS_DIR = "/weights/qwen3-tts"
# Modelo de 0.6B cabe folgado em 24 GB; bf16 exige Ampere ou mais novo (L4 é Ada).
GPU = "L4"
MAX_PROMPT_CHARS = 300
LANGUAGE = "Portuguese"


def validate(req: WorkerRequest) -> str | None:
    if not req.prompt.strip():
        return "prompt vazio"
    if len(req.prompt) > MAX_PROMPT_CHARS:
        return f"prompt com mais de {MAX_PROMPT_CHARS} caracteres"
    if not any(a.role == "voice" for a in req.assets):
        return "asset voice ausente"
    return None


def error_response(req: WorkerRequest, message: str, cold: bool, timings: Timings) -> dict:
    return WorkerResponse(
        job_id=req.job_id, status="error", model_id=MODEL_ID, model_revision=MODEL_REVISION,
        gpu=GPU, cold_start=cold, timings=timings, error=message,
    ).model_dump()


app = modal.App(APP_NAME)
weights = modal.Volume.from_name("viral-audio-weights", create_if_missing=True)
image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("qwen-tts==0.1.1", "soundfile", "pydantic>=2.7")
    .add_local_python_source("harness")
)


@app.function(image=image, volumes={"/weights": weights}, timeout=1800, retries=0)
def fetch_weights() -> None:
    from huggingface_hub import snapshot_download

    snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_dir=WEIGHTS_DIR)
    weights.commit()


@app.cls(
    image=image, gpu=GPU, volumes={"/weights": weights}, timeout=600,
    scaledown_window=10, max_containers=1, retries=0,
)
class Worker:
    @modal.enter()
    def load(self) -> None:
        import torch
        from qwen_tts import Qwen3TTSModel

        inicio = time.monotonic()
        self.model = Qwen3TTSModel.from_pretrained(
            WEIGHTS_DIR, device_map="cuda:0", dtype=torch.bfloat16,
        )
        self.load_s = time.monotonic() - inicio
        self.primeira_chamada = True

    @modal.method()
    def generate(self, request: dict) -> dict:
        import soundfile as sf
        import torch

        req = WorkerRequest.model_validate(request)
        cold = self.primeira_chamada
        self.primeira_chamada = False
        timings = Timings(load_s=self.load_s if cold else 0.0)

        erro = validate(req)
        if erro:
            return error_response(req, erro, cold, timings)
        try:
            voz = next(a for a in req.assets if a.role == "voice")
            # Sem transcrição, usa só o vetor de timbre (x_vector_only_mode).
            transcricao = req.params.get("voice_transcript")

            inicio = time.monotonic()
            audio, sr = sf.read(io.BytesIO(voz.data))
            timings.preprocess_s = time.monotonic() - inicio

            torch.manual_seed(req.seed)
            torch.cuda.reset_peak_memory_stats()
            inicio = time.monotonic()
            wavs, sr = self.model.generate_voice_clone(
                text=req.prompt,
                language=LANGUAGE,
                ref_audio=(audio, sr),
                ref_text=transcricao,
                x_vector_only_mode=transcricao is None,
            )
            timings.inference_s = time.monotonic() - inicio

            inicio = time.monotonic()
            buf = io.BytesIO()
            sf.write(buf, wavs[0], sr, format="WAV")
            timings.postprocess_s = time.monotonic() - inicio

            return WorkerResponse(
                job_id=req.job_id, status="ok", model_id=MODEL_ID, model_revision=MODEL_REVISION,
                gpu=GPU, cold_start=cold, timings=timings, mime="audio/wav", data=buf.getvalue(),
                peak_vram_gb=torch.cuda.max_memory_allocated() / 1e9,
            ).model_dump()
        except Exception as exc:
            return error_response(req, str(exc) or type(exc).__name__, cold, timings)
