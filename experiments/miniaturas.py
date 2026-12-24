"""Miniaturas das cenas para o carrossel e as grades (celular baixa só o que vê).

    uv run python experiments/miniaturas.py   # rodar de novo sempre que trocar imagens em web/public/cenas
"""

from pathlib import Path

from PIL import Image

CENAS = Path("web/public/cenas")

for origem in CENAS.rglob("*.jpg"):
    rel = origem.relative_to(CENAS)
    if rel.parts[0] == "mini":
        continue
    destino = CENAS / "mini" / rel
    destino.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(origem).convert("RGB")
    im.thumbnail((360, 640), Image.LANCZOS)
    im.save(destino, quality=78, optimize=True, progressive=True)
