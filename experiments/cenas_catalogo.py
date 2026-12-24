"""Prévias das cenas do catálogo que o site ainda não tinha (depois rode camisas_clubes). Gasta créditos.

    set -a; . ./.env; set +a
    uv run python -m experiments.cenas_catalogo
"""

import io
import uuid

from PIL import Image

from api.catalog import _IDENTITY, _SKIN, CENAS as PROMPTS, _plain
from experiments.camisas_clubes import CENAS
from harness.contracts import Asset, WorkerRequest, WorkerResponse
from workers.image.app import Worker, app

SHIRT = _plain("yellow", "athletic t-shirt")
NOVAS = {
    "gol": PROMPTS["gol"],
    "arquibancada": PROMPTS["selfie"],
    "chute": PROMPTS["chute"],
    "comemoracao": (
        f"{_IDENTITY} Candid photo of the person running on a football pitch at night celebrating, arms "
        f"spread wide, huge smile, framed from the knees up, wearing {SHIRT}. Floodlights, packed stadium "
        f"softly out of focus. {_SKIN}"
    ),
    "reacao": (
        f"{_IDENTITY} Candid photo of the person in the stands of a football stadium reacting with "
        "exaggerated frustration, shouting, both hands raised beside the head, framed from the waist up, "
        f"wearing {SHIRT}. Evening light, fans out of focus behind. {_SKIN}"
    ),
    "parabens": (
        f"{_IDENTITY} Candid photo of the person on a football pitch looking into the camera with a warm "
        "smile and pointing at the viewer as if sending a birthday message, colorful confetti falling, "
        f"framed from the waist up, wearing {SHIRT}. Floodlights behind. {_SKIN}"
    ),
}


def gera(worker, origem: bytes, prompt: str) -> Image.Image:
    person = Asset(role="person", mime="image/jpeg", data=origem, provenance_id="demo-site")
    req = WorkerRequest(
        job_id=uuid.uuid4().hex, kind="image", prompt=prompt, assets=[person],
        params={"width": 832, "height": 1040},
    )
    resp = WorkerResponse.model_validate(worker.generate.remote(req.model_dump()))
    if resp.status != "ok":
        raise RuntimeError(resp.error)
    return Image.open(io.BytesIO(resp.data)).convert("RGB").resize((624, 780), Image.LANCZOS)


def main() -> None:
    selfie = (CENAS / "selfie.jpg").read_bytes()
    with app.run():
        worker = Worker.with_options(gpu="A10")(model="klein-4b")
        for cena, prompt in NOVAS.items():
            base = CENAS / f"{cena}.jpg"
            gera(worker, selfie, prompt).save(base, quality=86)
            print(cena, "ok", flush=True)


if __name__ == "__main__":
    main()
