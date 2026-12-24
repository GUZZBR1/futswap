"""Motor de geração. VIRAL_ENGINE=fake (padrão) não usa GPU; modal chama o worker real."""

import io
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from harness.contracts import Timings, WorkerRequest, WorkerResponse


FAKE_VIDEO = Path(__file__).with_name("simulacao.mp4")


def mode() -> str:
    value = os.environ.get("VIRAL_ENGINE", "fake")
    if value not in ("fake", "modal"):
        raise RuntimeError(f"VIRAL_ENGINE inválido: {value!r}; use fake ou modal")
    return value


def generate(req: WorkerRequest) -> WorkerResponse:
    if mode() == "modal":
        from harness.run import call_remote

        return WorkerResponse.model_validate(call_remote(req.kind, req.params, req.model_dump()))
    return _fake(req)


def _fake(req: WorkerRequest) -> WorkerResponse:
    if req.kind == "video":
        # MP4 curto de cor lisa: exercita o fluxo sem GPU e abre no navegador.
        return _fake_response(req, "video/mp4", FAKE_VIDEO.read_bytes(), width=480, height=832)
    img = Image.new("RGB", (832, 1024), (60, 60, 60))
    draw = ImageDraw.Draw(img)
    draw.text((416, 512), "SIMULAÇÃO", font=ImageFont.load_default(size=96), fill=(255, 255, 255), anchor="mm")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return _fake_response(req, "image/png", buf.getvalue())


def _fake_response(req: WorkerRequest, mime: str, data: bytes, **size: int) -> WorkerResponse:
    return WorkerResponse(
        job_id=req.job_id, status="ok", model_id="fake", model_revision="fake", gpu="none",
        cold_start=False, timings=Timings(), mime=mime, data=data, **size,
    )
