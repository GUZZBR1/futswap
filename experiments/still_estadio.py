"""Gera a imagem inicial (pessoa no estádio) usada pela animação. Gasta créditos.

    set -a; . ./.env; set +a
    uv run python -m experiments.still_estadio foto.jpg saida.png ID_DE_PROVENIENCIA

O vídeo-base precisa ter o rosto na mesma posição e escala do rosto desta imagem.
No teste de 2026-12-24 (clipe 32840 do Mixkit, imagem 832x1024) o ajuste foi manual:

    ffmpeg -ss 1.5 -t 4.85 -i 32840.mp4 -an \
      -vf "scale=1344:756,pad=iw+832:ih+1024:416:512:black,crop=832:1024:697:634" driving.mp4
"""

import mimetypes
import sys
import uuid
from pathlib import Path

from api.catalog import _IDENTITY, _SKIN, _plain
from harness.contracts import Asset, WorkerRequest, WorkerResponse
from workers.image.app import Worker, app

PROMPT = (
    f"{_IDENTITY} Candid photo on the pitch of a packed football stadium at night. The person stands "
    "facing the camera, framed from the waist up, centered, arms relaxed down at the sides, mouth closed, "
    "slight smile, with plenty of space above the head showing floodlights and stands, wearing "
    f"{_plain('yellow', 'athletic t-shirt')}. Hard white floodlights, 85mm lens, crowd softly out of focus. {_SKIN}"
)


def main() -> None:
    photo, out, provenance = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    person = Asset(
        role="person", mime=mimetypes.guess_type(photo)[0], data=photo.read_bytes(), provenance_id=provenance,
    )
    req = WorkerRequest(
        job_id=uuid.uuid4().hex, kind="image", prompt=PROMPT, assets=[person],
        params={"width": 832, "height": 1024},
    )
    with app.run():
        worker = Worker.with_options(gpu="A10")(model="klein-4b")
        resp = WorkerResponse.model_validate(worker.generate.remote(req.model_dump()))
    if resp.status != "ok":
        sys.exit(resp.error)
    out.write_bytes(resp.data)


if __name__ == "__main__":
    main()
