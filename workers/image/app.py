"""Worker de imagem: edição com referências via Diffusers, no Modal.

Um contêiner carrega um modelo, escolhido pelo parâmetro de classe `model`.
Pesos ficam no Volume `viral-weights`, baixados por `download_weights` com revisão fixada.
Dependências pesadas são importadas só dentro das funções que rodam no contêiner.
"""

import io
import math
import time
from pathlib import Path
from typing import Any, Callable

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse
from harness.gpus import DEFAULT_IMAGE_MODEL, IMAGE_GPUS
from workers.image import rosto

WEIGHTS = "/weights"
WIDTH, HEIGHT = 832, 1024  # retrato 4:5; ambos múltiplos de 32
MAX_REF_SIDE = 1536
FACE_MODELS = f"{WEIGHTS}/rosto"  # detector e reconhecedor de rosto do harness.score

# Revisões: sha de cada repositório, consultado em https://huggingface.co/api/models/<repo>.
MODELS: dict[str, dict[str, Any]] = {
    # Apache-2.0: https://huggingface.co/black-forest-labs/FLUX.2-klein-4B/blob/main/LICENSE.md
    "klein-4b": {
        "repo": "black-forest-labs/FLUX.2-klein-4B",
        "revision": "e7b7dc27f91deacad38e78976d1f2b499d76a294",
        "steps": 4,
    },
    # Apache-2.0 (card): https://huggingface.co/Qwen/Qwen-Image-Edit-2511
    "qwen-2511": {
        "repo": "Qwen/Qwen-Image-Edit-2511",
        "revision": "6f3ccc0b56e431dc6a0c2b2039706d7d26f22cb9",
        "steps": 4,
        # Lightning, Apache-2.0 (card): https://huggingface.co/lightx2v/Qwen-Image-Edit-2511-Lightning
        "lora": {
            "repo": "lightx2v/Qwen-Image-Edit-2511-Lightning",
            "revision": "107d238d68b8387e32843d0b4a2e24ceb0d3ad86",
            "file": "Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors",
        },
    },
}

# Agendador do LoRA de 4 passos, como no exemplo oficial do Qwen-Image-Lightning (shift = 3).
LIGHTNING_SCHEDULER = {
    "base_image_seq_len": 256,
    "base_shift": math.log(3),
    "invert_sigmas": False,
    "max_image_seq_len": 8192,
    "max_shift": math.log(3),
    "num_train_timesteps": 1000,
    "shift": 1.0,
    "shift_terminal": None,
    "stochastic_sampling": False,
    "time_shift_type": "exponential",
    "use_beta_sigmas": False,
    "use_dynamic_shifting": True,
    "use_exponential_sigmas": False,
    "use_karras_sigmas": False,
}

image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(
        "diffusers==0.43.0",
        "torch",
        "torchvision",  # o processador do Qwen exige
        "opencv-python-headless>=5.1.0.95",
        "transformers",
        "accelerate",
        "peft",
        "safetensors",
        "pillow",
        "huggingface_hub",
        "pydantic>=2.7",
    )
    .add_local_python_source("harness", "workers")
)
app = modal.App("viral-image")
volume = modal.Volume.from_name("viral-weights", create_if_missing=True)


@app.function(image=image, volumes={WEIGHTS: volume}, timeout=3600, retries=0)
def download_weights(model: str) -> None:
    from huggingface_hub import hf_hub_download, snapshot_download

    from harness import score

    cfg = MODELS[model]
    snapshot_download(cfg["repo"], revision=cfg["revision"], local_dir=f"{WEIGHTS}/{model}")
    if "lora" in cfg:
        lora = cfg["lora"]
        hf_hub_download(
            lora["repo"], lora["file"], revision=lora["revision"], local_dir=f"{WEIGHTS}/{model}-lora"
        )
    use_face_models()
    for name in score.MODELS:
        score._model(name)
    volume.commit()


def use_face_models() -> None:
    from harness import score

    score.MODELS_DIR = Path(FACE_MODELS)


def build_infer(model: str) -> tuple[Callable[..., Any], Callable[[Any, str], str] | None]:
    import torch

    cfg = MODELS[model]
    path = f"{WEIGHTS}/{model}"
    dtype = torch.bfloat16
    if "lora" in cfg:
        from diffusers import FlowMatchEulerDiscreteScheduler, QwenImageEditPlusPipeline
        from diffusers.models import QwenImageTransformer2DModel

        transformer = QwenImageTransformer2DModel.from_pretrained(path, subfolder="transformer", torch_dtype=dtype)
        scheduler = FlowMatchEulerDiscreteScheduler.from_config(LIGHTNING_SCHEDULER)
        pipe = QwenImageEditPlusPipeline.from_pretrained(
            path, transformer=transformer, scheduler=scheduler, torch_dtype=dtype
        )
        pipe.load_lora_weights(f"{WEIGHTS}/{model}-lora", weight_name=cfg["lora"]["file"])
    else:
        from diffusers import Flux2KleinPipeline

        pipe = Flux2KleinPipeline.from_pretrained(path, torch_dtype=dtype)
    pipe.to("cuda")

    def infer(prompt: str, images: list, seed: int, width: int, height: int) -> Any:
        generator = torch.Generator("cuda").manual_seed(seed)
        if "lora" in cfg:
            out = pipe(
                image=images,
                prompt=prompt,
                negative_prompt=" ",
                true_cfg_scale=1.0,
                guidance_scale=1.0,
                num_inference_steps=cfg["steps"],
                num_images_per_prompt=1,
                width=width,
                height=height,
                generator=generator,
            )
        else:
            out = pipe(
                image=images or None,
                prompt=prompt,
                width=width,
                height=height,
                guidance_scale=1.0,
                num_inference_steps=cfg["steps"],
                generator=generator,
            )
        return out.images[0]

    def ask(photo: Any, question: str) -> str:
        """O codificador de texto do Qwen é um modelo de visão: responde sobre a imagem sem carregar mais nada."""
        small = photo.copy()
        small.thumbnail((768, 768))
        chat = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question}]}]
        text = pipe.processor.apply_chat_template(chat, tokenize=False, add_generation_prompt=True)
        inputs = pipe.processor(text=[text], images=[small], return_tensors="pt").to("cuda")
        with torch.inference_mode():
            out = pipe.text_encoder.generate(**inputs, max_new_tokens=160, do_sample=False)
        answer = out[:, inputs["input_ids"].shape[1]:]
        return pipe.processor.batch_decode(answer, skip_special_tokens=True)[0]

    return infer, ask if "lora" in cfg else None


def peak_vram_gb() -> float:
    import torch

    return torch.cuda.max_memory_allocated() / 1e9


def run(
    infer: Callable[..., Any],
    model: str,
    payload: dict[str, Any],
    *,
    load_s: float,
    cold: bool,
    vram: Callable[[], float | None],
    ask: Callable[[Any, str], str] | None = None,
) -> WorkerResponse:
    cfg = MODELS[model]
    timings = Timings(load_s=load_s)
    job_id = str(payload.get("job_id", ""))
    try:
        req = WorkerRequest.model_validate(payload)
        refs = [a for a in req.assets if a.mime.startswith("image/")]
        if not refs and "lora" in cfg:
            raise ValueError(f"{model} exige ao menos uma imagem de referência")

        t0 = time.perf_counter()
        from PIL import Image, ImageOps

        images = []
        for a in refs:
            # Fotos de celular guardam a rotação no EXIF.
            img = ImageOps.exif_transpose(Image.open(io.BytesIO(a.data))).convert("RGB")
            img.thumbnail((MAX_REF_SIDE, MAX_REF_SIDE))
            images.append(img)
        # params["identity"]: a primeira referência é uma pessoa e o resultado precisa parecer com ela.
        photo = images[0] if images and req.params.get("identity") else None
        prompt, seeds = req.prompt, [req.seed]
        if photo is not None:
            images[0] = rosto.recorte(photo)
            if ask:
                answer = ask(images[0], rosto.PERGUNTA)
                rosto.confere_idade(answer)
                prompt = f"{rosto.frase(answer)} {prompt}".strip()
            seeds = [req.seed * rosto.TENTATIVAS + k for k in range(rosto.TENTATIVAS)]
        timings.preprocess_s = time.perf_counter() - t0

        t0 = time.perf_counter()
        size = req.params.get("width", WIDTH), req.params.get("height", HEIGHT)
        results = [infer(prompt, images, seed, *size) for seed in seeds]
        result = rosto.mais_parecida(photo, results) if photo is not None else results[0]
        if photo is not None and ask and "yes" in ask(result, rosto.IMPROPRIA).lower():
            raise rosto.Recusa("impropria")
        timings.inference_s = time.perf_counter() - t0

        t0 = time.perf_counter()
        buf = io.BytesIO()
        result.save(buf, format="PNG")
        timings.postprocess_s = time.perf_counter() - t0

        return WorkerResponse(
            job_id=req.job_id,
            status="ok",
            model_id=cfg["repo"],
            model_revision=cfg["revision"],
            gpu=IMAGE_GPUS[model],
            cold_start=cold,
            timings=timings,
            peak_vram_gb=vram(),
            mime="image/png",
            data=buf.getvalue(),
        )
    except Exception as e:
        return WorkerResponse(
            job_id=job_id,
            status="error",
            model_id=cfg["repo"],
            model_revision=cfg["revision"],
            gpu=IMAGE_GPUS[model],
            cold_start=cold,
            timings=timings,
            error=str(e) or type(e).__name__,
        )


@app.cls(
    gpu=IMAGE_GPUS[DEFAULT_IMAGE_MODEL],  # o harness troca com with_options para outros modelos
    image=image,
    volumes={WEIGHTS: volume},
    timeout=600,
    # Ocioso custa como gerando. O mesmo cliente só volta minutos depois: esperar 20 s só somava US$ 0,014 por pedido.
    scaledown_window=5,
    max_containers=3,  # um por pedido em paralelo (VIRAL_WORKERS na API)
    retries=0,
)
class Worker:
    model: str = modal.parameter(default=DEFAULT_IMAGE_MODEL)

    @modal.enter()
    def load(self) -> None:
        t0 = time.perf_counter()
        use_face_models()
        self.infer, self.ask = build_infer(self.model)
        self.load_s = time.perf_counter() - t0
        self.served = False

    @modal.method()
    def generate(self, payload: dict[str, Any]) -> dict[str, Any]:
        import torch

        cold = not self.served
        self.served = True
        torch.cuda.reset_peak_memory_stats()
        resp = run(
            self.infer,
            self.model,
            payload,
            load_s=self.load_s if cold else 0.0,
            cold=cold,
            vram=peak_vram_gb,
            ask=self.ask,
        )
        return resp.model_dump()
