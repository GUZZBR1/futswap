"""Linha de base: taxa de aprovação do klein-4b sem harness. Gasta créditos.

Gera uma amostra por seed para cada cena do catálogo. Você avalia a grade e preenche o juizes.csv.

    set -a; . ./.env; set +a
    uv run python -m experiments.aprovacao_klein --foto caminho/da/foto.jpg --provenance ID
"""

import argparse
import csv
import json
import mimetypes
import time
from pathlib import Path

import modal
from PIL import Image, ImageDraw, ImageOps

from api.catalog import CENAS, _IDENTITY, _SKIN, _plain
from harness.contracts import Asset, WorkerRequest, WorkerResponse
from harness.gpus import IMAGE_GPUS
from harness.run import build_report, load_prices
from workers.image.app import Worker, app, download_weights

MODELO = "klein-4b"

# v2: realismo de pele e cabelo em todo prompt, e chute com enquadramento mais fechado e braços
# mais simples, para reduzir membros extras. A linha de identidade e as demais cenas não mudam.
REALISMO_V2 = (
    "A real, unretouched photograph. Skin shows visible pores, fine peach fuzz, natural texture that "
    "varies across the face, subtle skin lines and creases where the face moves, with a matte natural "
    "sheen. Hair shows individual strands and natural flyaways. Natural imperfections throughout."
)


def build_v2() -> dict[str, str]:
    prompts = {}
    for cena, texto in CENAS.items():
        assert _SKIN in texto, cena
        novo = texto.replace(_SKIN, REALISMO_V2)
        if cena == "chute":
            for antigo, trocado in [
                ("arms out for balance", "one arm bent, the other relaxed at the side"),
                (
                    "of the person striking a football",
                    "of the person striking a football with the standing leg planted under the hips "
                    "and the kicking leg extended, exactly two legs",
                ),
                ("slight motion blur on the ball and kicking foot only", "sharp focus on the ball, the legs and the face"),
            ]:
                assert antigo in novo, antigo
                novo = novo.replace(antigo, trocado)
        prompts[cena] = novo
    return prompts


def build_v3() -> dict[str, str]:
    """v2 mais gol sem mãos no quadro: punho fechado esconde os dedos e a mão sai com menos de cinco."""
    prompts = build_v2()
    antigo = "both arms raised with fists clenched"
    assert antigo in prompts["gol"], "gol"
    prompts["gol"] = prompts["gol"].replace(
        antigo, "both arms raised, forearms and hands cut by the top edge of the frame"
    )
    return prompts


def build_v4() -> dict[str, str]:
    """v3 com mão e perna fora do quadro: são onde o modelo mais erra. Chute passa a ser da cintura para cima."""
    prompts = build_v3()
    gol = prompts["gol"]
    for antigo, novo in [
        ("framed from the thighs up", "framed from the chest up"),
        (
            "both arms raised, forearms and hands cut by the top edge of the frame",
            "both arms raised above the top edge of the frame, hands and forearms outside the frame",
        ),
    ]:
        assert antigo in gol, antigo
        gol = gol.replace(antigo, novo)
    prompts["gol"] = gol
    selfie = prompts["selfie"]
    assert "one arm reaching toward the camera" in selfie, "selfie"
    prompts["selfie"] = selfie.replace(
        "one arm reaching toward the camera",
        "one arm reaching toward the camera, the hand holding the phone with five clearly separated "
        "fingers and a relaxed grip",
    )
    prompts["chute"] = (
        f"{_IDENTITY} Candid photo from a neighborhood amateur game, medium shot framed from the waist up, "
        "of the person about to strike a football, face large and sharp in the upper third, eyes on the "
        "ball at the bottom edge of the frame, mouth tense with effort, arms bent at the sides with the "
        f"hands outside the frame, wearing {_plain('blue', 'athletic t-shirt')}. Grass pitch with white "
        "lines, goal net and trees behind, late afternoon sun from the side, about 4500K, casting clear "
        "shadows on face and body. Shot on a 200mm telephoto at f/2.8, compressed blurred background, "
        f"subtle sensor grain, sharp focus on the ball and the face. {REALISMO_V2}"
    )
    return prompts


def build_v5() -> dict[str, str]:
    """v4 com a selfie da v3: pedir cinco dedos fez a mão aparecer mais e sair pior."""
    prompts = build_v4()
    prompts["selfie"] = build_v3()["selfie"]
    return prompts


PROMPTS = {
    "v1": dict(CENAS),
    "v2": build_v2(),
    "v3": build_v3(),
    "v4": build_v4(),
    "v5": build_v5(),
}


def grade(
    destino: Path, foto: Path, cenas: list[str], seeds: list[int], numero: dict[tuple[str, int], int]
) -> None:
    """Uma linha por cena; a primeira coluna é a referência. O número na imagem é o que vai no CSV."""
    w, h = 208, 256
    folha = Image.new("RGB", (w * (len(seeds) + 1), h * len(cenas)), "black")
    # Fotos de celular guardam a rotação no EXIF; o worker aplica a mesma correção antes de gerar.
    ref = ImageOps.exif_transpose(Image.open(foto)).convert("RGB")
    ref.thumbnail((w, h))
    for linha in range(len(cenas)):
        folha.paste(ref, (0, linha * h))
    for linha, cena in enumerate(cenas):
        for coluna, seed in enumerate(seeds, start=1):
            arquivo = destino / f"{cena}_s{seed}.png"
            if arquivo.exists():
                img = Image.open(arquivo).convert("RGB")
                img.thumbnail((w, h))
                folha.paste(img, (coluna * w, linha * h))
            ImageDraw.Draw(folha).text(
                (coluna * w + 6, linha * h + 6), str(numero[(cena, seed)]), fill="yellow"
            )
    folha.save(destino / "grade.png")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--foto", type=Path, required=True)
    p.add_argument("--provenance", required=True, help="registro de consentimento ou origem da foto")
    p.add_argument("--seeds", type=int, default=8)
    p.add_argument("--variante", choices=list(PROMPTS), default="v1")
    args = p.parse_args()

    person = Asset(
        role="person", mime=mimetypes.guess_type(args.foto.name)[0] or "image/jpeg",
        data=args.foto.read_bytes(), provenance_id=args.provenance,
    )
    cenas = list(CENAS)
    seeds = list(range(args.seeds))
    destino = Path("artifacts/aprovacao") / f"{time.strftime('%Y%m%d-%H%M%S')}-{args.variante}"
    destino.mkdir(parents=True)
    (destino / "prompts.json").write_text(
        json.dumps(PROMPTS[args.variante], indent=2, ensure_ascii=False), encoding="utf-8"
    )
    prices = load_prices()
    reports = []

    with modal.enable_output(), app.run():
        download_weights.remote(MODELO)
        worker = Worker.with_options(gpu=IMAGE_GPUS[MODELO])(model=MODELO)
        for cena in cenas:
            for seed in seeds:
                job = f"{cena}_s{seed}"
                req = WorkerRequest(
                    job_id=job, kind="image", prompt=PROMPTS[args.variante][cena], assets=[person], seed=seed
                )
                t0 = time.perf_counter()
                resp = WorkerResponse.model_validate(worker.generate.remote(req.model_dump()))
                report = build_report(req, resp, time.perf_counter() - t0, prices)
                if resp.status == "ok":
                    report.output_file = f"{job}.png"
                    (destino / report.output_file).write_bytes(resp.data)
                reports.append(report.model_dump())
                (destino / "report.json").write_text(json.dumps(reports, indent=2), encoding="utf-8")
                print(job, resp.status, resp.error or "", round(report.wall_s, 1), "s", report.estimated_cost_usd)

    numero: dict[tuple[str, int], int] = {}
    with (destino / "juizes.csv").open("w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f)
        escritor.writerow(["n", "cena", "seed", "aprova"])
        n = 0
        for cena in cenas:
            for seed in seeds:
                n += 1
                numero[(cena, seed)] = n
                escritor.writerow([n, cena, seed, ""])
    grade(destino, args.foto, cenas, seeds, numero)
    print(destino)


if __name__ == "__main__":
    main()
