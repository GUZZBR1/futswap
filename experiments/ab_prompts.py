"""A/B klein-4b x qwen-2511 com os prompts do catálogo, mesma referência e mesma seed. Gasta créditos.

    set -a; . ./.env; set +a
    uv run python -m experiments.ab_prompts --foto caminho/da/foto.jpg --provenance ID
"""

import argparse
import io
import json
import mimetypes
import time
from pathlib import Path

import modal
from PIL import Image, ImageDraw

from api.catalog import CENAS
from harness.contracts import Asset, WorkerRequest, WorkerResponse
from harness.gpus import IMAGE_GPUS
from harness.run import build_report, load_prices
from workers.image.app import Worker, app, download_weights


def contact_sheet(destino: Path, foto: Path, modelos: list[str]) -> None:
    """Uma linha por modelo: referência e as três cenas."""
    w, h = 416, 512
    folha = Image.new("RGB", (w * (len(CENAS) + 1), h * len(modelos)), "black")
    for linha, modelo in enumerate(modelos):
        arquivos = [foto, *(destino / f"{modelo}_{cena}.png" for cena in CENAS)]
        for coluna, arquivo in enumerate(arquivos):
            if arquivo.exists():
                img = Image.open(arquivo).convert("RGB")
                img.thumbnail((w, h))
                folha.paste(img, (coluna * w, linha * h))
        ImageDraw.Draw(folha).text((8, linha * h + 8), modelo, fill="white")
    folha.save(destino / "comparacao.png")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--foto", type=Path, required=True)
    p.add_argument("--provenance", required=True, help="registro de consentimento ou origem da foto")
    p.add_argument("--models", nargs="+", default=list(IMAGE_GPUS), choices=list(IMAGE_GPUS))
    p.add_argument("--cenas", nargs="+", default=list(CENAS), choices=list(CENAS))
    args = p.parse_args()

    person = Asset(
        role="person", mime=mimetypes.guess_type(args.foto.name)[0] or "image/png",
        data=args.foto.read_bytes(), provenance_id=args.provenance,
    )
    destino = Path("artifacts/ab") / time.strftime("%Y%m%d-%H%M%S")
    destino.mkdir(parents=True)
    prices = load_prices()
    reports = []

    with modal.enable_output(), app.run():
        for model in args.models:
            download_weights.remote(model)
            worker = Worker.with_options(gpu=IMAGE_GPUS[model])(model=model)
            for cena in args.cenas:
                prompt = CENAS[cena]
                req = WorkerRequest(job_id=f"{model}_{cena}", kind="image", prompt=prompt, assets=[person])
                t0 = time.perf_counter()
                resp = WorkerResponse.model_validate(worker.generate.remote(req.model_dump()))
                report = build_report(req, resp, time.perf_counter() - t0, prices)
                if resp.status == "ok":
                    report.output_file = f"{req.job_id}.png"
                    (destino / report.output_file).write_bytes(resp.data)
                reports.append(report.model_dump())
                (destino / "report.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
                print(req.job_id, resp.status, resp.error or "", round(report.wall_s, 1),
                      "s", report.estimated_cost_usd)

    contact_sheet(destino, args.foto, args.models)
    print(destino)


if __name__ == "__main__":
    main()
