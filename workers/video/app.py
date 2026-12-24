"""Worker de vídeo: Wan2.2-Animate-14B em modo animate ou replace, saída MP4.

Fluxo: pré-processamento oficial do Wan2.2 (pose, rosto, fundo e máscara) e
inferência via WanAnimatePipeline do Diffusers. Ver docs/research/video.md.

Antes da primeira chamada: `modal run workers/video/app.py::download_weights`.
"""

import hashlib
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import modal

from harness.contracts import Timings, WorkerRequest, WorkerResponse

APP_NAME = "viral-video"
GPU = "H100"

# Revisões fixadas (consultadas na API em 2026-12-23).
MODEL_ID = "Wan-AI/Wan2.2-Animate-14B-Diffusers"
MODEL_REVISION = "6f4df10861c758af86ac3c979aacc1bf5c03eff0"  # Apache-2.0
PROCESS_REPO = "Wan-AI/Wan2.2-Animate-14B"
PROCESS_REVISION = "cb93a225fbaf1ca100f54e79da8f994995b689b3"  # Apache-2.0
LORA_REPO = "lightx2v/Wan2.2-Distill-Loras"
LORA_REVISION = "57adea585d1d21085e2dfc91ce3c7b646cdd9345"  # Apache-2.0
LORA_FILE = "wan2.2_i2v_A14b_high_noise_lora_rank64_lightx2v_4step_1022.safetensors"
WAN_COMMIT = "1ea34ff48f87168174e12956e200b1d908b1c5ff"  # Wan2.2, Apache-2.0
SAM2_COMMIT = "2b90b9f5ceec907a1c18123530e92e794ad901a4"  # sam2, Apache-2.0
# Detector de pessoa: YOLOX-s (Apache-2.0). Substitui det/yolov10m.onnx (AGPL-3.0).
YOLOX_URL = "https://github.com/Megvii-BaseDetection/YOLOX/releases/download/0.1.1rc0/yolox_s.onnx"

WEIGHTS = "/weights"
DIFFUSERS_DIR = f"{WEIGHTS}/diffusers"
PROCESS_DIR = f"{WEIGHTS}/original"
LORA_PATH = f"{WEIGHTS}/lightx2v/{LORA_FILE}"
DET_PATH = f"{WEIGHTS}/det/yolox_s.onnx"
EMBEDS_DIR = f"{WEIGHTS}/prompt_embeds"
MAX_SEQUENCE = 512  # o mesmo padrão de WanAnimatePipeline.__call__
WAN_DIR = "/opt/Wan2.2"
PREPROCESS_DIR = f"{WAN_DIR}/wan/modules/animate/preprocess"

MODES = ("animate", "replace")
RESOLUTIONS = {"480p": (480, 832), "720p": (720, 1280)}  # (altura, largura)
FPS = 16
# 4,8 s. O pipeline gera em segmentos de 77 quadros; um quadro a mais abre outro
# segmento inteiro e dobra o custo de inferência.
SEGMENT_FRAMES = 77
DEFAULT_PROMPT = "A person moving naturally, consistent lighting and realistic details"
EXT = {"image/png": ".png", "image/jpeg": ".jpg", "video/mp4": ".mp4",
       "video/quicktime": ".mov", "video/webm": ".webm"}

app = modal.App(APP_NAME)
weights = modal.Volume.from_name(f"{APP_NAME}-weights", create_if_missing=True)

image = (
    modal.Image.debian_slim(python_version="3.12")
    .apt_install("git", "ffmpeg", "libgl1", "libglib2.0-0")
    .pip_install(
        "torch==2.16.0", "torchvision==0.29.2", "diffusers==0.43.0", "transformers", "accelerate",
        "sentencepiece", "ftfy", "imageio[ffmpeg]", "huggingface_hub", "peft",
        # Os extras trazem as bibliotecas CUDA que o torch não instala (ex.: libcurand).
        "onnxruntime-gpu[cuda,cudnn]==1.32.0", "opencv-python-headless", "decord", "loguru", "pandas",
        "matplotlib", "pillow", "numpy", "moviepy", "pydantic>=2.7",
    )
    # A extensão CUDA do sam2 é opcional e não compila sem CUDA_HOME, que o build não tem.
    .env({"SAM2_BUILD_CUDA": "0"})
    .pip_install(f"git+https://github.com/facebookresearch/sam2.git@{SAM2_COMMIT}")
    .run_commands(
        f"git clone https://github.com/Wan-Video/Wan2.2 {WAN_DIR}"
        f" && git -C {WAN_DIR} checkout {WAN_COMMIT}"
    )
    .env({"PYTHONPATH": WAN_DIR})
    .add_local_python_source("harness")
)


@app.function(image=image, volumes={WEIGHTS: weights}, timeout=7200)
def download_weights() -> None:
    """Baixa os pesos para o Volume. Não baixa det/yolov10m.onnx (AGPL)."""
    import os
    import urllib.request

    from huggingface_hub import hf_hub_download, snapshot_download

    snapshot_download(MODEL_ID, revision=MODEL_REVISION, local_dir=DIFFUSERS_DIR)
    snapshot_download(
        PROCESS_REPO,
        revision=PROCESS_REVISION,
        local_dir=PROCESS_DIR,
        allow_patterns=[
            "process_checkpoint/pose2d/*",
            "process_checkpoint/sam2/sam2_hiera_large.pt",
            "relighting_lora/*",
        ],
    )
    hf_hub_download(LORA_REPO, LORA_FILE, revision=LORA_REVISION, local_dir=f"{WEIGHTS}/lightx2v")
    os.makedirs(os.path.dirname(DET_PATH), exist_ok=True)
    urllib.request.urlretrieve(YOLOX_URL, DET_PATH)
    weights.commit()


def embeds_path(prompt: str) -> Path:
    key = hashlib.sha256(f"{MODEL_REVISION}|{MAX_SEQUENCE}|{prompt}".encode()).hexdigest()
    return Path(EMBEDS_DIR) / f"{key}.pt"


def encode_prompt_to_volume(prompt: str, device: str) -> Any:
    """Codifica o prompt carregando só o codificador de texto (~11 GB) e guarda no Volume."""
    import torch
    from diffusers import WanAnimatePipeline

    text = WanAnimatePipeline.from_pretrained(
        DIFFUSERS_DIR, vae=None, transformer=None, image_encoder=None, image_processor=None,
        scheduler=None, torch_dtype=torch.bfloat16,
    ).to(device)
    with torch.no_grad():  # encode_prompt não desliga o autograd; o grafo prenderia o codificador
        embeds, _ = text.encode_prompt(
            prompt, do_classifier_free_guidance=False, max_sequence_length=MAX_SEQUENCE, device=device,
        )
    embeds = embeds.cpu()
    path = embeds_path(prompt)
    path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(embeds, path)
    weights.commit()
    return embeds


@app.function(image=image, volumes={WEIGHTS: weights}, cpu=4, memory=32768, timeout=900)
def cache_prompt(prompt: str) -> None:
    """Pré-calcula em CPU o prompt fixo de uma cena, para a GPU não carregar o codificador."""
    if not embeds_path(prompt).exists():
        encode_prompt_to_volume(prompt, "cpu")
    print(embeds_path(prompt))


class YoloXPerson:
    """Detector de pessoa YOLOX-s, com a interface que `pose2d.Yolo` usa.

    Decodificação e pré-processamento seguem demo/ONNXRuntime do YOLOX.
    A decodificação é testada com tensor sintético em tests/test_video_detector.py.
    """

    SIZE = 640

    def __init__(self, checkpoint: str, device: str = "cuda", **_: Any):
        import onnxruntime

        providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
        self.session = onnxruntime.InferenceSession(checkpoint, providers=providers)
        # O ONNX Runtime cai para CPU sem erro; falhar aqui evita pagar H100 por isso.
        if "CUDAExecutionProvider" not in self.session.get_providers():
            raise RuntimeError("ONNX Runtime sem CUDA: o pré-processamento rodaria em CPU")
        self.input_name = self.session.get_inputs()[0].name

    def preprocess(self, image):
        import cv2
        import numpy as np

        h, w = image.shape[:2]
        r = min(self.SIZE / h, self.SIZE / w)
        canvas = np.full((self.SIZE, self.SIZE, 3), 114, dtype=np.uint8)
        resized = cv2.resize(image[:, :, ::-1], (int(w * r), int(h * r)), interpolation=cv2.INTER_LINEAR)
        canvas[: resized.shape[0], : resized.shape[1]] = resized  # YOLOX usa BGR
        tensor = np.ascontiguousarray(canvas.transpose(2, 0, 1), dtype=np.float32)
        return tensor, np.array([h, w, r], dtype=np.float32)

    def __call__(self, img, shape):
        import cv2
        import numpy as np

        h, w, r = shape[0]
        raw = self.session.run(None, {self.input_name: img})[0][0].copy()  # (8400, 85)
        grids, strides = [], []
        for s in (8, 16, 32):
            n = self.SIZE // s
            xv, yv = np.meshgrid(np.arange(n), np.arange(n))
            grids.append(np.stack((xv, yv), 2).reshape(-1, 2))
            strides.append(np.full((n * n, 1), s))
        grid, stride = np.concatenate(grids), np.concatenate(strides)
        raw[:, :2] = (raw[:, :2] + grid) * stride
        raw[:, 2:4] = np.exp(raw[:, 2:4]) * stride

        scores = (raw[:, 4] * raw[:, 5]).tolist()  # classe 0 do COCO = pessoa
        xyxy = np.stack([raw[:, 0] - raw[:, 2] / 2, raw[:, 1] - raw[:, 3] / 2,
                         raw[:, 0] + raw[:, 2] / 2, raw[:, 1] + raw[:, 3] / 2], 1)
        xywh = [[float(x1), float(y1), float(x2 - x1), float(y2 - y1)] for x1, y1, x2, y2 in xyxy]
        keep = cv2.dnn.NMSBoxes(xywh, scores, 0.1, 0.45)
        keep = [int(i) for i in np.array(keep).reshape(-1)]
        if not keep:
            return [[{"bbox": np.array([0.0, 0.0, 0.0, 0.0, -1.0]), "track_id": 0}]]
        best = max(keep, key=lambda i: xywh[i][2] * xywh[i][3])
        x1, y1, x2, y2 = xyxy[best] / r
        bbox = np.array([max(0, x1), max(0, y1), min(w, x2), min(h, y2), scores[best]], dtype=np.float32)
        return [[{"bbox": bbox, "track_id": 0}]]


def check_params(req: WorkerRequest) -> dict[str, Any]:
    """Valida a requisição. Levanta ValueError com a mensagem para o usuário."""
    if req.kind != "video":
        raise ValueError(f"kind deve ser 'video', veio {req.kind!r}")
    mode = req.params.get("mode", "animate")
    if mode not in MODES:
        raise ValueError(f"mode inválido: {mode!r}; use 'animate' ou 'replace'")
    resolution = req.params.get("resolution", "480p")
    if resolution not in RESOLUTIONS:
        raise ValueError(f"resolution inválida: {resolution!r}; use '480p' ou '720p'")
    steps = req.params.get("steps", 20)
    if isinstance(steps, bool) or not isinstance(steps, int) or not 1 <= steps <= 50:
        raise ValueError("steps deve ser inteiro entre 1 e 50")
    few_step = req.params.get("few_step_lora", False)
    if not isinstance(few_step, bool):
        raise ValueError("few_step_lora deve ser true ou false")
    assets = {a.role: a for a in req.assets}
    for role in ("person", "driving_video"):
        if role not in assets:
            raise ValueError(f"falta o asset {role!r}")
    for role in ("person", "driving_video"):
        if assets[role].mime not in EXT:
            raise ValueError(f"mime não suportado em {role}: {assets[role].mime!r}")
    return {"mode": mode, "resolution": resolution, "steps": steps, "few_step_lora": few_step,
            "person": assets["person"], "driving": assets["driving_video"]}


def error_response(req: WorkerRequest | None, message: str, cold: bool) -> WorkerResponse:
    return WorkerResponse(
        job_id=req.job_id if req else "",
        status="error",
        model_id=MODEL_ID,
        model_revision=MODEL_REVISION,
        gpu=GPU,
        cold_start=cold,
        timings=Timings(),
        error=message,
    )


def _ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _encode_mp4(frames, out: Path) -> None:
    """Codifica os quadros em H.264 (CRF 18) por pipe para o ffmpeg.

    export_to_video grava com bitrate baixo por padrão: 357 kbps em 512x768 no teste de GPU.
    """
    from PIL import Image

    def rgb8(frame) -> bytes:
        if isinstance(frame, Image.Image):
            return frame.convert("RGB").tobytes()
        import numpy as np

        arr = np.asarray(frame)
        if arr.dtype != np.uint8:  # o pipeline devolve float em [0, 1]
            arr = (np.clip(arr, 0.0, 1.0) * 255.0).round().astype(np.uint8)
        return arr.tobytes()

    first = frames[0]
    if isinstance(first, Image.Image):
        width, height = first.size
    else:
        height, width = first.shape[:2]
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in frames:
            proc.stdin.write(rgb8(frame))
    if proc.returncode:
        raise RuntimeError(f"ffmpeg falhou ao codificar {out.name} (código {proc.returncode})")


@app.cls(
    image=image,
    gpu=GPU,
    volumes={WEIGHTS: weights},
    timeout=1800,  # 720p com 20 passos: carga, pré-processo e inferência podem passar de 900 s
    scaledown_window=10,
    max_containers=1,
    retries=0,
)
class Worker:
    loaded: bool = False  # estado por contêiner; a primeira chamada carrega tudo
    pipe: Any = None
    preprocessor: Any = None

    def _load(self) -> None:
        """Carrega o pipeline, os LoRAs e o pré-processamento na primeira chamada."""
        import onnxruntime
        import torch
        from diffusers import AutoencoderKLWan, WanAnimatePipeline

        onnxruntime.preload_dlls()  # carrega as bibliotecas CUDA dos pacotes nvidia-*

        sys.path.insert(0, PREPROCESS_DIR)
        import pose2d
        from process_pipepline import ProcessPipeline

        pose2d.Yolo = YoloXPerson  # troca do detector YOLOv10 (AGPL) pelo YOLOX (Apache-2.0)
        self.preprocessor = ProcessPipeline(
            det_checkpoint_path=DET_PATH,
            pose2d_checkpoint_path=f"{PROCESS_DIR}/process_checkpoint/pose2d/vitpose_h_wholebody.onnx",
            sam_checkpoint_path=f"{PROCESS_DIR}/process_checkpoint/sam2/sam2_hiera_large.pt",
            flux_kontext_path=None,
        )
        vae = AutoencoderKLWan.from_pretrained(DIFFUSERS_DIR, subfolder="vae", dtype=torch.float32)
        # O codificador de texto fica de fora: o prompt vem pronto do Volume (ver _prompt_embeds).
        pipe = WanAnimatePipeline.from_pretrained(
            DIFFUSERS_DIR, vae=vae, text_encoder=None, tokenizer=None, torch_dtype=torch.bfloat16,
        )
        pipe.load_lora_weights(f"{PROCESS_DIR}/relighting_lora", weight_name="adapter_model.safetensors",
                               adapter_name="relight")
        pipe.load_lora_weights(LORA_PATH, adapter_name="fewstep")
        self.pipe = pipe.to("cuda")
        self.loaded = True

    def _prompt_embeds(self, prompt: str) -> Any:
        import torch

        path = embeds_path(prompt)
        if path.exists():
            return torch.load(path, weights_only=True).to("cuda")
        return encode_prompt_to_volume(prompt, "cpu").to("cuda")

    def _preprocess(self, clip: Path, ref: Path, out_dir: Path, resolution: str, replace: bool) -> None:
        h, w = RESOLUTIONS[resolution]
        self.preprocessor(
            video_path=str(clip),
            refer_image_path=str(ref),
            output_path=str(out_dir),
            resolution_area=[w, h],
            fps=FPS,
            replace_flag=replace,
        )

    def _infer(self, p: dict[str, Any], seed: int, prompt: str, out_dir: Path) -> tuple[Path, int, int]:
        import torch
        from diffusers.utils import load_image, load_video
        from PIL import ImageOps

        replace = p["mode"] == "replace"
        names = ["relight"] if replace else []
        if p["few_step_lora"]:
            names.append("fewstep")
        if names:
            self.pipe.set_adapters(names, adapter_weights=[1.0] * len(names))
        else:
            self.pipe.disable_lora()

        # Como no código oficial: o tamanho vem dos quadros de pose e a foto é preenchida.
        pose_video = load_video(str(out_dir / "src_pose.mp4"))
        width, height = pose_video[0].size
        image = ImageOps.pad(load_image(str(out_dir / "src_ref.png")), (width, height))
        extra = {}
        if replace:
            extra = {
                "background_video": load_video(str(out_dir / "src_bg.mp4")),
                "mask_video": load_video(str(out_dir / "src_mask.mp4")),
            }
        frames = self.pipe(
            image=image,
            pose_video=pose_video,
            face_video=load_video(str(out_dir / "src_face.mp4")),
            prompt_embeds=self._prompt_embeds(prompt),
            height=height,
            width=width,
            segment_frame_length=SEGMENT_FRAMES,
            num_inference_steps=p["steps"],
            guidance_scale=1.0,
            mode=p["mode"],
            generator=torch.Generator("cuda").manual_seed(seed),
            **extra,
        ).frames[0]
        silent = out_dir / "generated.mp4"
        _encode_mp4(frames, silent)
        return silent, width, height

    @modal.method()
    def generate(self, request: dict) -> dict:
        import tempfile

        import torch

        cold = not self.loaded
        req: WorkerRequest | None = None
        try:
            req = WorkerRequest.model_validate(request)
            p = check_params(req)
            t = Timings()

            start = time.perf_counter()
            if not self.loaded:
                self._load()
            t.load_s = time.perf_counter() - start

            work = Path(tempfile.mkdtemp())
            person = work / f"person{EXT[p['person'].mime]}"
            person.write_bytes(p["person"].data)
            raw = work / f"driving{EXT[p['driving'].mime]}"
            raw.write_bytes(p["driving"].data)
            clip = work / "clip.mp4"  # até SEGMENT_FRAMES quadros, com áudio do original quando houver
            _ffmpeg("-i", str(raw), "-map", "0:v:0", "-map", "0:a:0?",
                    "-r", str(FPS), "-frames:v", str(SEGMENT_FRAMES), "-shortest", "-c:v", "libx264", "-preset", "medium",
                    "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip))
            out_dir = work / "pre"
            out_dir.mkdir()

            start = time.perf_counter()
            self._preprocess(clip, person, out_dir, p["resolution"], p["mode"] == "replace")
            t.preprocess_s = time.perf_counter() - start

            prompt = req.prompt or DEFAULT_PROMPT
            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            silent, width, height = self._infer(p, req.seed, prompt, out_dir)
            t.inference_s = time.perf_counter() - start
            peak = torch.cuda.max_memory_allocated() / 1024**3

            start = time.perf_counter()
            final = work / "final.mp4"
            _ffmpeg("-i", str(silent), "-i", str(clip), "-map", "0:v:0", "-map", "1:a:0?",
                    "-c:v", "copy", "-c:a", "aac", "-shortest", str(final))
            data = final.read_bytes()
            t.postprocess_s = time.perf_counter() - start

            return WorkerResponse(
                job_id=req.job_id, status="ok", model_id=MODEL_ID, model_revision=MODEL_REVISION,
                gpu=GPU, cold_start=cold, timings=t, peak_vram_gb=peak, mime="video/mp4", data=data,
                width=width, height=height,
            ).model_dump()
        except Exception as exc:  # erro de geração vira status error com a mensagem
            return error_response(req, f"{type(exc).__name__}: {exc}", cold).model_dump()
