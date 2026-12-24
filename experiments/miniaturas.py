"""Miniaturas das cenas para o carrossel e as grades (celular baixa só o que vê).

    uv run python experiments/miniaturas.py   # rodar de novo sempre que trocar imagens em web/public/cenas
"""

from pathlib import Path

from PIL import Image

CENAS = Path("web/public/cenas")

# só o que o site mostra: as cenas de cada time e a selfie de exemplo
for origem in [CENAS / "selfie.jpg", *CENAS.glob("*/*.jpg")]:
    rel = origem.relative_to(CENAS)
    if rel.parts[0] == "mini":
        continue
    destino = (CENAS / "mini" / rel).with_suffix(".webp")
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(origem).convert("RGB")
    im.thumbnail((420, 747), Image.LANCZOS)
    im.save(destino, quality=74, method=6)
