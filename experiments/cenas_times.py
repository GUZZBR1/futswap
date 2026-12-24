"""Imagens e demonstrações das cenas, geradas com os mesmos pedidos que a API faz para o cliente. Gasta GPU.

    MODAL_ENVIRONMENT=viral uv run python -m experiments.cenas_times --cenas arbitro bar --clubes santos
    MODAL_ENVIRONMENT=viral uv run python -m experiments.cenas_times --cenas arbitro --video
"""

import argparse
import io
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

from PIL import Image

from api import catalog
from harness.contracts import Asset, WorkerRequest, WorkerResponse
from harness.run import call_remote

PUBLIC = Path("web/public")
INTEIRAS = Path("artifacts/cenas")  # 704x1280, fora do git


def gera(req: WorkerRequest) -> bytes:
    resp = WorkerResponse.model_validate(call_remote(req.kind, req.params, req.model_dump()))
    if resp.status != "ok":
        sys.exit(resp.error)
    return resp.data


# Pessoas fictícias da vitrine, geradas só por texto. Cada time mostra uma, para a página não parecer
# feita para um rosto só. A do Flamengo é a selfie original do site.
PESSOAS = {
    "corinthians": "a 24 year old Black Brazilian woman with long box braids",
    "palmeiras": "a 58 year old white Brazilian man with short grey hair, a grey beard and reading glasses",
    "saopaulo": "a 32 year old Brazilian woman of Japanese descent with straight shoulder length black hair",
    "santos": "a 19 year old brown-skinned Brazilian young man with a short fade haircut and no beard",
    "gremio": "a 41 year old Brazilian woman with curly auburn hair and freckles",
}


def selfie_de(clube: str) -> Path:
    if clube not in PESSOAS:
        return PUBLIC / "cenas" / "selfie.jpg"
    caminho = Path("experiments/pessoas") / f"{clube}.jpg"
    if not caminho.is_file():
        req = WorkerRequest(
            job_id=uuid.uuid4().hex, kind="image", params={"width": 832, "height": 1040},
            prompt=f"Casual smartphone selfie of {PESSOAS[clube]}, a fictional person, facing the camera, head "
            "and shoulders, relaxed smile, plain grey t-shirt, daylight in a simple room, natural skin texture",
        )
        caminho.parent.mkdir(exist_ok=True)
        Image.open(io.BytesIO(gera(req))).convert("RGB").save(caminho, quality=90)
    return caminho


def imagem(cena: str, clube: str) -> None:
    selfie = Asset(role="person", mime="image/jpeg", data=selfie_de(clube).read_bytes(), provenance_id="demo-site")
    req = catalog.build_preview_request(uuid.uuid4().hex, f"video-{cena}", None, selfie, clube)
    img = Image.open(io.BytesIO(gera(req))).convert("RGB")
    (INTEIRAS / clube).mkdir(parents=True, exist_ok=True)
    img.save(INTEIRAS / clube / f"{cena}.jpg", quality=92)
    quadro = img.crop((0, 60, 704, 940)).resize((624, 780), Image.LANCZOS)  # o site mostra 4:5
    quadro.save(PUBLIC / "cenas" / clube / f"{cena}.jpg", quality=88)
    mini = PUBLIC / "cenas" / "mini" / clube / f"{cena}.webp"
    mini.parent.mkdir(parents=True, exist_ok=True)
    quadro.resize((312, 390), Image.LANCZOS).save(mini, "WEBP", quality=80)


def video(cena: str, clube: str) -> None:
    inteira = INTEIRAS / clube / f"{cena}.jpg"
    origem = inteira if inteira.is_file() else PUBLIC / "cenas" / clube / f"{cena}.jpg"
    aprovada = Asset(role="person", mime="image/jpeg", data=origem.read_bytes(), provenance_id="demo-site")
    req = catalog.build_request(uuid.uuid4().hex, f"video-{cena}", None, aprovada)
    with tempfile.NamedTemporaryFile(suffix=".mp4") as bruto:
        bruto.write(gera(req))
        bruto.flush()
        # menor para a página: 480 px de largura, sem áudio
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", bruto.name, "-vf", "scale=480:-2", "-an",
                        "-c:v", "libx264", "-crf", "27", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(PUBLIC / "videos" / f"{cena}.mp4")], check=True)
    # a capa é o primeiro quadro, para mostrar a mesma pessoa e o mesmo time do vídeo
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(PUBLIC / "videos" / f"{cena}.mp4"),
                    "-frames:v", "1", "-q:v", "4", str(PUBLIC / "videos" / f"{cena}.jpg")], check=True)


def main() -> None:
    args = argparse.ArgumentParser()
    args.add_argument("--cenas", nargs="+", required=True, choices=list(catalog.CLIPS))
    args.add_argument("--clubes", nargs="+", default=["flamengo"], choices=list(catalog.CLUB_SHIRTS))
    args.add_argument("--video", action="store_true", help="anima a imagem já gerada, em vez de gerar imagem")
    a = args.parse_args()
    for clube in a.clubes:
        for cena in a.cenas:
            (video if a.video else imagem)(cena, clube)
            print(cena, clube, "ok", flush=True)


if __name__ == "__main__":
    main()
