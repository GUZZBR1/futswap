"""Catálogo fixo do MVP de foto.

CENAS é cópia de experiments/teste1_foto.py. Importar aquele módulo criaria
objetos do Modal (rede) no import, então o texto fica duplicado aqui.
"""

from api.schemas import Experience, Output, PhotoInput, TextInput

MAX_TEXT = 200
PHOTO_MAX_BYTES = 10 * 1024 * 1024
PHOTO_MIN_SIDE = 512
PHOTO_MIMES = ["image/jpeg", "image/png", "image/webp"]

CENAS = {
    "gol": (
        "The same person from the reference image, identical face, celebrating a goal on the pitch "
        "of a packed football stadium at night, arms open, shouting with joy, plain yellow football "
        "shirt without logos, floodlights, photorealistic sports photography."
    ),
    "selfie": (
        "The same person from the reference image, identical face, taking a selfie in the stands of a "
        "packed football stadium at sunset, plain green football shirt without logos, "
        "photorealistic smartphone photo."
    ),
    "chute": (
        "Full body shot of the same person from the reference image, identical face, kicking a "
        "football on a grass pitch, plain blue football kit without logos, "
        "photorealistic sports photography."
    ),
}


def _inputs() -> list[PhotoInput | TextInput]:
    return [
        PhotoInput(
            key="photo", label="Sua foto", accepted_mimes=PHOTO_MIMES,
            max_bytes=PHOTO_MAX_BYTES, min_side=PHOTO_MIN_SIDE,
        ),
        TextInput(key="text", label="Detalhes (opcional)", max_length=MAX_TEXT),
    ]


def _experience(slug: str, title: str, description: str) -> Experience:
    return Experience(
        id=slug, slug=slug, title=title, description=description,
        type="image", category="fotos", availability="available", preview_source="concept",
        inputs=_inputs(), output=Output(aspect_ratio="4:5", has_audio=False),
    )


EXPERIENCES: dict[str, Experience] = {
    e.slug: e
    for e in [
        _experience(
            "gol-no-estadio", "Gol no estádio",
            "Sua foto comemorando um gol em um estádio genérico, com outras pessoas fictícias.",
        ),
        _experience(
            "selfie-na-arquibancada", "Selfie na arquibancada",
            "Uma selfie sua na arquibancada de um estádio genérico, com uniforme sem marca.",
        ),
        _experience(
            "chute-no-gramado", "Chute no gramado",
            "Você chutando uma bola em um gramado, com uniforme sem marca.",
        ),
    ]
}

SCENE_BY_SLUG = {"gol-no-estadio": "gol", "selfie-na-arquibancada": "selfie", "chute-no-gramado": "chute"}

# Palavras (sem acento, minúsculas) que sugerem cada experiência.
KEYWORDS = {
    "gol-no-estadio": {"gol", "comemorar", "comemoracao", "comemorando"},
    "selfie-na-arquibancada": {"selfie", "arquibancada", "torcida"},
    "chute-no-gramado": {"chute", "chutar", "chutando", "gramado"},
}


def build_prompt(slug: str, text: str | None) -> str:
    prompt = CENAS[SCENE_BY_SLUG[slug]]
    return f"{prompt} Detalhes do pedido: {text}" if text else prompt
