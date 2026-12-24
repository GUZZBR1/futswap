"""Troca a camisa de cada cena pela do clube, com o escudo (segunda imagem de referência). Gasta créditos.

    set -a; . ./.env; set +a
    uv run python -m experiments.camisas_clubes clube [clube ...]

Escudos são marca registrada: publicar exige licença.
"""

import io
import sys
import uuid
from pathlib import Path

from PIL import Image

from harness.contracts import Asset, WorkerRequest, WorkerResponse
from workers.image.app import Worker, app

PUBLIC = Path("web/public")
CENAS = PUBLIC / "cenas"
# a camisa mais conhecida de cada clube
CAMISAS = {
    "flamengo": "the classic Flamengo home jersey, wide horizontal red and black hoops",
    "corinthians": "the classic Corinthians home jersey, white with black collar and black sleeve cuffs",
    "palmeiras": "the classic Palmeiras home jersey, solid deep green with a white collar",
    "saopaulo": "the classic Sao Paulo home jersey, white with one red and one black horizontal band across the chest, "
                "the crest centered on top of the bands",
    "santos": "the classic Santos home jersey, plain all white with a thin black collar",
    "gremio": "the classic Gremio home jersey, vertical sky blue, black and thin white stripes",
}
ALVO = {
    "estadio": "the football shirt the man is wearing",
    "casa": "the striped football shirt worn by the man in the middle",
    "contratacao": "the red football shirt the man is holding up with both hands",
    "campeao": "the black football shirt the man is wearing",
    **{c: "the shirt worn by the person in the foreground"
       for c in ("gol", "arquibancada", "chute", "comemoracao", "reacao", "parabens")},
}


def escudo(clube: str) -> bytes:
    crest = Image.open(PUBLIC / "clubes" / f"{clube}.png").convert("RGBA")
    fundo = Image.new("RGBA", crest.size, "white")
    fundo.alpha_composite(crest)
    buf = io.BytesIO()
    fundo.convert("RGB").resize((512, round(512 * crest.height / crest.width)), Image.LANCZOS).save(buf, "PNG")
    return buf.getvalue()


def main() -> None:
    clubes = sys.argv[1:]
    if not clubes:
        sys.exit("informe os clubes; isto sobrescreve as imagens da pasta deles")
    with app.run():
        worker = Worker.with_options(gpu="A10")(model="klein-4b")
        for clube in clubes:
            (CENAS / clube).mkdir(exist_ok=True)
            crest = Asset(role="person", mime="image/png", data=escudo(clube), provenance_id="demo-escudo")
            for cena, alvo in ALVO.items():
                origem = CENAS / f"{cena}.jpg"
                w, h = Image.open(origem).size
                person = Asset(role="person", mime="image/jpeg", data=origem.read_bytes(), provenance_id="demo-site")
                prompt = (
                    f"In the first image, replace {alvo} with {CAMISAS[clube]}, with the club crest from the second "
                    "image printed once on the chest, copied exactly. The crest is the only emblem on the shirt: no "
                    "brand logo, no sponsor, no lettering. Keep the same faces, identity, hair, pose, hands, "
                    "background, lighting and framing."
                )
                req = WorkerRequest(
                    job_id=uuid.uuid4().hex, kind="image", prompt=prompt, assets=[person, crest],
                    params={"width": round(w * 1.5 / 16) * 16, "height": round(h * 1.5 / 16) * 16},
                )
                resp = WorkerResponse.model_validate(worker.generate.remote(req.model_dump()))
                if resp.status != "ok":
                    sys.exit(resp.error)
                saida = Image.open(io.BytesIO(resp.data)).convert("RGB").resize((w, h), Image.LANCZOS)
                saida.save(CENAS / clube / f"{cena}.jpg", quality=88)
                print(clube, cena, flush=True)


if __name__ == "__main__":
    main()
