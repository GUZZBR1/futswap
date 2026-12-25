"""CLI do harness. Valida a requisição; só com --execute chama o worker no Modal.

Uso:
  python -m harness.run --kind image --prompt "..." --asset person=foto.png:consent-1 \
      [--param model=qwen-2511] [--seed 1] --out artifacts/ [--execute]
"""

import argparse
import json
import mimetypes
import sys
import time
import uuid
from pathlib import Path
from typing import Any, get_args

from harness.contracts import Asset, Kind, Report, Timings, WorkerRequest, WorkerResponse
from harness.gpus import DEFAULT_IMAGE_MODEL, IMAGE_GPUS

PRICING = Path(__file__).with_name("pricing.json")


def parse_asset(text: str) -> Asset:
    left, _, provenance = text.rpartition(":")
    role, _, path = left.partition("=")
    if not (role and path and provenance):
        raise argparse.ArgumentTypeError("use role=caminho:provenance_id")
    mime = mimetypes.guess_type(path)[0]
    if mime is None:
        raise argparse.ArgumentTypeError(f"tipo desconhecido: {path}")
    return Asset(role=role, mime=mime, data=Path(path).read_bytes(), provenance_id=provenance)


def parse_param(text: str) -> tuple[str, Any]:
    key, sep, value = text.partition("=")
    if not (key and sep):
        raise argparse.ArgumentTypeError("use chave=valor")
    try:
        return key, json.loads(value)
    except json.JSONDecodeError:
        return key, value


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="python -m harness.run")
    p.add_argument("--kind", required=True, choices=get_args(Kind))
    p.add_argument("--prompt", default="")
    p.add_argument("--asset", action="append", default=[], type=parse_asset, metavar="ROLE=CAMINHO:PROVENANCE")
    p.add_argument("--param", action="append", default=[], type=parse_param, metavar="K=V")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default="artifacts")
    p.add_argument("--execute", action="store_true", help="chama o worker no Modal (gasta créditos)")
    return p


def load_prices(path: Path = PRICING) -> dict[str, float]:
    return json.loads(path.read_text(encoding="utf-8"))["usd_per_second"]


def estimate_cost(timings: Timings, gpu: str, prices: dict[str, float]) -> float | None:
    rate = prices.get(gpu)
    return None if rate is None else timings.total_s * rate


def build_report(req: WorkerRequest, resp: WorkerResponse, wall_s: float, prices: dict[str, float]) -> Report:
    return Report(
        job_id=req.job_id,
        kind=req.kind,
        status=resp.status,
        model_id=resp.model_id,
        model_revision=resp.model_revision,
        gpu=resp.gpu,
        seed=req.seed,
        cold_start=resp.cold_start,
        timings=resp.timings,
        wall_s=wall_s,
        peak_vram_gb=resp.peak_vram_gb,
        estimated_cost_usd=estimate_cost(resp.timings, resp.gpu, prices),
        provenance_ids=[a.provenance_id for a in req.assets],
        error=resp.error,
    )


def call_remote(kind: str, params: dict[str, Any], payload: dict[str, Any]) -> dict[str, Any]:
    import modal

    direct = {"i2v-a14b": "viral-i2v", "ti2v-5b": "viral-ti2v"}  # imagem + texto, sem vídeo-base
    if kind == "video" and params.get("model") in direct:
        return modal.Cls.from_name(direct[params["model"]], "Worker")().generate.remote(payload)
    cls = modal.Cls.from_name(f"viral-{kind}", "Worker")
    if kind != "image":
        return cls().generate.remote(payload)
    model = params.get("model", DEFAULT_IMAGE_MODEL)
    if model not in IMAGE_GPUS:
        raise ValueError(f"modelo desconhecido: {model}; use um de {sorted(IMAGE_GPUS)}")
    return cls.with_options(gpu=IMAGE_GPUS[model])(model=model).generate.remote(payload)


def simulate(req: WorkerRequest) -> dict[str, Any]:
    """Requisição validada para conferência, sem os bytes dos arquivos."""
    out = req.model_dump(exclude={"assets"})
    out["assets"] = [{**a.model_dump(exclude={"data"}), "bytes": len(a.data)} for a in req.assets]
    return out


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    req = WorkerRequest(
        job_id=uuid.uuid4().hex,
        kind=args.kind,
        prompt=args.prompt,
        assets=args.asset,
        seed=args.seed,
        params=dict(args.param),
    )
    if not args.execute:
        print(json.dumps(simulate(req), indent=2, ensure_ascii=False))
        return 0

    t0 = time.perf_counter()
    raw = call_remote(args.kind, req.params, req.model_dump())
    wall_s = time.perf_counter() - t0
    resp = WorkerResponse.model_validate(raw)
    report = build_report(req, resp, wall_s, load_prices())

    job_dir = Path(args.out) / req.job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    if resp.status == "ok":
        name = "output" + (mimetypes.guess_extension(resp.mime) or "")
        (job_dir / name).write_bytes(resp.data)
        report.output_file = name
    (job_dir / "report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")
    print(report.model_dump_json(indent=2))
    if resp.status == "error":
        print(f"erro do worker: {resp.error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
