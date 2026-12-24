"""Biblioteca de reações de torcedores fictícios, prontas para páginas de futebol postarem.

Cada clipe é gerado uma vez e servido a todos. Aqui ficam os personagens, as reações, os
templates (personagem + reação) e o manifesto; a geração fica em harness/library.py.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Personagens inventados e adultos. Não descrever ninguém a partir de pessoa real.
# Roupa e cenário fixos por personagem, para parecer a mesma pessoa em todos os clipes dela.
PERSONAS: dict[str, tuple[str, str, int]] = {  # nome, descrição, semente
    "tonho": ("Tonho", "a heavyset 45 year old Brazilian man with short greying hair and a moustache, "
              "plain white t-shirt, on a brown living room sofa", 11),
    "cida": ("Dona Cida", "a 62 year old Brazilian woman with short curly silver hair and reading glasses, "
             "plain lilac blouse, in a bright home kitchen", 22),
    "bia": ("Bia", "a 24 year old Brazilian woman with long black braids, plain grey sweatshirt, "
            "sitting on her bed in a bedroom", 33),
    "juca": ("Juca", "a 30 year old Brazilian man with a shaved head and short beard, plain black t-shirt, "
             "in the driver seat of a parked car", 44),
    "nando": ("Nando", "a thin 22 year old Brazilian man with curly bleached hair, plain green t-shirt, "
              "at a desk in a small room", 55),
    "lurdes": ("Lurdes", "a 40 year old Brazilian woman with shoulder length brown hair, plain yellow t-shirt, "
               "on a home balcony in daylight", 66),
    "seu-ze": ("Seu Zé", "a 70 year old Brazilian man, bald on top with white stubble, plain blue polo shirt, "
               "at a table in a neighborhood bar", 77),
    "rafa": ("Rafa", "a 28 year old Brazilian woman with short red hair and freckles, plain smooth solid navy blue hooded sweatshirt, "
             "in front of a plain beige wall", 88),
}


@dataclass(frozen=True)
class Reaction:
    title: str
    emotion: str  # filtro no site
    action: str  # uma reação só, contida, mantida até o fim


REACTIONS: dict[str, Reaction] = {
    "gol": Reaction("Gol!", "alegria", "open their mouth in a big happy shout and raise one fist"),
    "gol-no-fim": Reaction("Gol aos 49", "alegria", "go from tense to amazed, then break into a huge smile"),
    "campeao": Reaction("É campeão", "alegria", "smile with teary eyes and press a hand to their chest"),
    "deboche": Reaction("Deboche no rival", "deboche", "grin mockingly, laugh and wiggle their eyebrows, teasing the viewer"),
    "risada": Reaction("Frango do goleiro", "deboche", "try not to laugh, then laugh covering their mouth"),
    "raiva-do-juiz": Reaction("Raiva do juiz", "raiva", "frown and complain angrily, gesturing once with one hand"),
    "var": Reaction("VAR anulou", "raiva", "frown in outraged disbelief and shake their head no, clearly annoyed"),
    "penalti-perdido": Reaction("Pênalti perdido", "desespero", "freeze with mouth open and put a hand on their head"),
    "rebaixamento": Reaction("Rebaixado", "desespero", "stare blankly with sad eyes, then look down"),
    "trave": Reaction("Bola na trave", "susto", "gasp with wide eyes and cover their mouth with one hand"),
    "penaltis": Reaction("Disputa de pênaltis", "susto", "bite their nails and peek nervously at the screen"),
    "zero-a-zero": Reaction("Zero a zero", "tedio", "rest their chin on one hand, bored, and roll their eyes"),
}

# Curadoria: cada reação aparece com dois personagens.
_CAST = {
    "gol": ("tonho", "bia"), "gol-no-fim": ("seu-ze", "nando"), "campeao": ("cida", "juca"),
    "deboche": ("rafa", "tonho"), "risada": ("lurdes", "nando"), "raiva-do-juiz": ("cida", "juca"),
    "var": ("bia", "seu-ze"), "penalti-perdido": ("juca", "rafa"), "rebaixamento": ("tonho", "lurdes"),
    "trave": ("nando", "cida"), "penaltis": ("lurdes", "bia"), "zero-a-zero": ("seu-ze", "rafa"),
}
TEMPLATES: dict[str, tuple[str, str]] = {
    f"{persona}-{reaction}": (persona, reaction) for reaction, cast in _CAST.items() for persona in cast
}

def video_prompt(clip_id: str) -> str:
    persona, reaction = TEMPLATES[clip_id]
    return (f"Vertical front camera selfie video filmed on a phone. {PERSONAS[persona][1]}. While watching a "
            f"football match off camera, they {REACTIONS[reaction].action}. One person, framed from the chest up, "
            "looking at the camera, natural soft light, casual unedited user generated video, realistic skin, "
            "no text.")


def catalog() -> list[dict[str, str]]:
    """Todos os templates, como o site os mostra."""
    return [
        {"id": clip_id, "persona": persona, "personaName": PERSONAS[persona][0], "reaction": reaction,
         "title": REACTIONS[reaction].title, "emotion": REACTIONS[reaction].emotion}
        for clip_id, (persona, reaction) in TEMPLATES.items()
    ]


def library_dir() -> Path:
    return Path(os.environ.get("VIRAL_LIBRARY_DIR", "artifacts/library"))


def load() -> dict[str, dict[str, Any]]:
    path = library_dir() / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(items: dict[str, dict[str, Any]]) -> None:
    library_dir().mkdir(parents=True, exist_ok=True)
    (library_dir() / "manifest.json").write_text(
        json.dumps(items, indent=2, ensure_ascii=False), encoding="utf-8"
    )


def published_file(clip_id: str, kind: str) -> Path | None:
    """Arquivo ("video", "preview" ou "poster") de um clipe que uma pessoa revisou e publicou."""
    item = load().get(clip_id, {})
    if clip_id not in TEMPLATES or not item.get("published") or not item.get(kind):
        return None
    path = library_dir() / item[kind]
    return path if path.is_file() else None
