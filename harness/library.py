"""Gera a biblioteca de reações, direto do texto (FastWan2.2-TI2V-5B, 4 passos).

    python -m harness.library                      # o que falta, sem gastar
    python -m harness.library animate --execute    # gera no Modal (L40S)
    python -m harness.library animate --engine hf --execute [--conta]  # demo gratuita do Hugging Face
    python -m harness.library publish ID ...       # depois de assistir: publica no site
    python -m harness.library export               # atualiza o catálogo que o site usa
"""

import argparse
import json
import subprocess
import sys
import uuid
from pathlib import Path

from api import library
from harness import hf_space
from harness.contracts import WorkerRequest, WorkerResponse
from harness.run import build_report, call_remote, load_prices

EST_VIDEO_USD = 0.03  # estimativa para planejar, não medição
SECONDS = 3  # os clipes de referência têm 2,9 s; o worker aceita até 10
WEB_CATALOG = Path(__file__).resolve().parent.parent / "web" / "app" / "templates.json"
STEPS = ["plan", "animate", "publish", "export"]


def step_of(items: dict, key: str) -> str:
    item = items.get(key, {})
    if not item.get("video"):
        return "gerar"
    return "publicado" if item.get("published") else "revisar e publicar"


def modal_video(clip_id: str) -> bytes | None:
    persona = library.TEMPLATES[clip_id][0]
    req = WorkerRequest(job_id=uuid.uuid4().hex, kind="video", prompt=library.video_prompt(clip_id),
                        seed=library.PERSONAS[persona][2], params={"model": "ti2v-5b", "seconds": SECONDS})
    resp = WorkerResponse.model_validate(call_remote(req.kind, req.params, req.model_dump()))
    report = build_report(req, resp, resp.timings.total_s, load_prices())
    print(f"  {resp.status}, {resp.timings.total_s:.0f} s, custo estimado: {report.estimated_cost_usd}", flush=True)
    if resp.status != "ok":
        print(f"  erro: {resp.error}", file=sys.stderr)
        return None
    return resp.data


def animate(items: dict, todo: list[str], engine: str, use_account: bool) -> int:
    library.library_dir().mkdir(parents=True, exist_ok=True)
    for key in todo:
        print(key, flush=True)
        try:
            if engine == "hf":
                seed = library.PERSONAS[library.TEMPLATES[key][0]][2]
                data = hf_space.text_to_video(library.video_prompt(key), seed=seed, use_account=use_account)
            else:
                data = modal_video(key)
        except Exception as exc:  # cota, credencial ou serviço fora do ar: insistir não adianta
            print(f"  erro: {exc}", file=sys.stderr)
            return 1
        if data is None:
            return 1
        (library.library_dir() / f"{key}.mp4").write_bytes(data)
        items.setdefault(key, {}).update(video=f"{key}.mp4", engine=engine, published=False)
        library.save(items)  # salva a cada item: uma falha não perde o que já foi pago
    return 0


def make_previews(key: str) -> dict[str, str]:
    """Versão pequena, para tocar ao passar o mouse, e a capa. O arquivo cheio é para quem comprou."""
    folder = library.library_dir()
    names = {"preview": f"{key}-previa.mp4", "poster": f"{key}.jpg"}
    source = str(folder / f"{key}.mp4")
    ffmpeg = ["ffmpeg", "-y", "-loglevel", "error", "-i", source]
    subprocess.run([*ffmpeg, "-vf", "scale=360:-2", "-an", "-c:v", "libx264", "-crf", "28",
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(folder / names["preview"])], check=True)
    subprocess.run([*ffmpeg, "-vf", "scale=360:-2", "-frames:v", "1", str(folder / names["poster"])], check=True)
    return names


def export() -> None:
    WEB_CATALOG.write_text(json.dumps(library.catalog(), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m harness.library")
    p.add_argument("step", nargs="?", default="plan", choices=STEPS)
    p.add_argument("ids", nargs="*")
    p.add_argument("--execute", action="store_true", help="gera de verdade (no Modal, gasta créditos)")
    p.add_argument("--engine", choices=["modal", "hf"], default="modal", help="onde gerar")
    p.add_argument("--conta", action="store_true", help="hf: usa a cota da sua conta (envia o token ao Space)")
    args = p.parse_intermixed_args(argv)  # aceita ids depois das opções também no Python 3.12
    items = library.load()
    if unknown := set(args.ids) - set(library.TEMPLATES):
        p.error(f"id desconhecido: {', '.join(sorted(unknown))}")

    if args.step == "export":
        export()
        return 0
    if args.step == "publish":
        if not args.ids:
            p.error("informe os ids")
        for key in args.ids:
            if step_of(items, key) == "gerar":
                p.error(f"{key}: ainda não tem vídeo")
            items[key].update(make_previews(key), published=True)
        library.save(items)
        return 0

    # ids explícitos refazem o clipe; sem ids, só o que falta
    todo = args.ids or [k for k in library.TEMPLATES if step_of(items, k) == "gerar"]
    if args.step == "plan":
        for key in library.TEMPLATES:
            print(f"{key:28} {step_of(items, key)}")
    if args.step == "animate" and args.execute:
        return animate(items, todo, args.engine, args.conta)
    print(f"gerar: {len(todo)} vídeos (~US$ {len(todo) * EST_VIDEO_USD:.2f} no Modal, sem contar partida a frio)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
