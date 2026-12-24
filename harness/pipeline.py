"""Camada sobre o worker de vídeo: entrada, takes, seleção e acabamento.

Uso (sem --execute só confere a foto e mostra o plano, sem custo):
  python -m harness.pipeline --slug reacao-irritada --foto foto.jpg --provenance ID \
      [--perfil final] [--takes 2] [--execute]
"""

import argparse
import json
import mimetypes
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any

import cv2

from api.catalog import TEMPLATES, VideoSpec, build_request
from harness import score
from harness.contracts import Asset, WorkerResponse
from harness.run import build_report, call_remote, load_prices

# Seed de um perfil não reproduz o resultado em outro: os takes são escolhidos no próprio perfil.
PROFILES: dict[str, dict[str, Any]] = {
    "rascunho": {"resolution": "480p", "steps": 4, "few_step_lora": True},
    "medio": {"resolution": "720p", "steps": 8, "few_step_lora": True},
    "final": {"resolution": "720p", "steps": 20, "few_step_lora": False},
}
MIN_FACE_PX = 120


def crop_box(width: int, height: int, aspect: float, face: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """Maior recorte com a proporção pedida (largura/altura), com o rosto no terço de cima."""
    crop_w, crop_h = (round(height * aspect), height) if width / height > aspect else (width, round(width / aspect))
    x, y, w, h = face
    left = min(max(round(x + w / 2 - crop_w / 2), 0), width - crop_w)
    top = min(max(round(y + h / 2 - crop_h / 3), 0), height - crop_h)
    if x < left or x + w > left + crop_w or y < top or y + h > top + crop_h:
        raise ValueError("o rosto não cabe no recorte; use uma foto mais aberta")
    return left, top, crop_w, crop_h


def prepare_photo(photo: Path, driving: Path, out: Path) -> dict[str, Any]:
    """Recusa foto ruim antes de gastar GPU e recorta na proporção do vídeo-base."""
    image = cv2.imread(str(photo))
    if image is None:
        raise ValueError(f"não consegui ler a foto: {photo}")
    found = score.faces(image)
    if not found:
        raise ValueError("nenhum rosto encontrado na foto")
    if len(found) > 1 and found[1][2] * found[1][3] > 0.3 * found[0][2] * found[0][3]:
        raise ValueError("mais de uma pessoa em destaque na foto")
    face = tuple(float(v) for v in found[0][:4])
    if face[2] < MIN_FACE_PX:
        raise ValueError(f"rosto com {face[2]:.0f} px de largura; mínimo {MIN_FACE_PX}")

    base = score.sample_frames(driving, 1)[0]
    height, width = image.shape[:2]
    left, top, crop_w, crop_h = crop_box(width, height, base.shape[1] / base.shape[0], face)
    cv2.imwrite(str(out), image[top : top + crop_h, left : left + crop_w])
    return {"face_px": round(face[2]), "crop": [left, top, crop_w, crop_h]}


def best_take(takes: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Maior similaridade mediana entre os takes que geraram vídeo com rosto."""
    scored = [t for t in takes if t.get("identity", {}).get("median") is not None]
    return max(scored, key=lambda t: t["identity"]["median"], default=None)


def interpolate(source: Path, out: Path, fps: int) -> None:
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(source),
         "-vf", f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
         "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
         "-movflags", "+faststart", str(out)],
        check=True,
    )


def main(argv: list[str] | None = None) -> int:
    videos = sorted(s for s, t in TEMPLATES.items() if isinstance(t.spec, VideoSpec))
    p = argparse.ArgumentParser(prog="python -m harness.pipeline")
    p.add_argument("--slug", required=True, choices=videos)
    p.add_argument("--foto", required=True, type=Path)
    p.add_argument("--provenance", required=True, help="registro de consentimento ou licença da foto")
    p.add_argument("--driving", type=Path, help="vídeo-base no lugar do que está no template")
    p.add_argument("--driving-provenance", help="registro de licença do --driving")
    p.add_argument("--perfil", choices=sorted(PROFILES), default="rascunho")
    p.add_argument("--takes", type=int, default=1, choices=range(1, 5))
    p.add_argument("--fps", type=int, default=30, help="0 desliga a interpolação")
    p.add_argument("--out", type=Path, default=Path("artifacts/pipeline"))
    p.add_argument("--execute", action="store_true", help="chama o worker no Modal (gasta créditos)")
    args = p.parse_args(argv)

    spec = TEMPLATES[args.slug].spec
    if args.driving and not args.driving_provenance:
        p.error("--driving exige --driving-provenance")
    driving = args.driving or spec.driving_video.file
    run_id = uuid.uuid4().hex
    run_dir = args.out / run_id
    run_dir.mkdir(parents=True)

    prepared = run_dir / "photo.png"
    try:
        gate = prepare_photo(args.foto, driving, prepared)
    except ValueError as exc:
        print(f"foto recusada: {exc}", file=sys.stderr)
        return 1
    profile = PROFILES[args.perfil]
    report: dict[str, Any] = {
        "slug": args.slug, "profile": args.perfil, "params": profile, "photo": gate, "takes": [],
    }
    if not args.execute:
        print(json.dumps({**report, "planned_takes": args.takes, "dir": str(run_dir)}, indent=2))
        return 0

    person = Asset(role="person", mime=mimetypes.guess_type(prepared)[0], data=prepared.read_bytes(),
                   provenance_id=args.provenance)
    prices = load_prices()
    # Chamadas em sequência, sem nada no meio, para reaproveitar o contêiner quente.
    for seed in range(args.takes):
        req = build_request(f"{run_id}-{seed}", args.slug, None, person)
        req.seed = seed
        if args.driving:
            req.assets[1] = Asset(role="driving_video", mime="video/mp4", data=driving.read_bytes(),
                                  provenance_id=args.driving_provenance)
        req.params.update(profile)
        t0 = time.perf_counter()
        resp = WorkerResponse.model_validate(call_remote(req.kind, req.params, req.model_dump()))
        take = build_report(req, resp, time.perf_counter() - t0, prices).model_dump()
        if resp.status == "ok":
            take["output_file"] = f"take{seed}.mp4"
            (run_dir / take["output_file"]).write_bytes(resp.data)
        report["takes"].append(take)
        (run_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))

    for take in report["takes"]:
        if take["output_file"]:
            take["identity"] = score.identity(prepared, run_dir / take["output_file"])
    chosen = best_take(report["takes"])
    if chosen:
        final = run_dir / "final.mp4"
        source = run_dir / chosen["output_file"]
        if args.fps:
            interpolate(source, final, args.fps)
        else:
            final.write_bytes(source.read_bytes())
        report["chosen"] = chosen["output_file"]
        report["same_person"] = chosen["identity"]["median"] >= score.SAME_PERSON
    (run_dir / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
    print(json.dumps(report, indent=2, ensure_ascii=False))
    print(run_dir)
    return 0 if chosen else 1


if __name__ == "__main__":
    sys.exit(main())
