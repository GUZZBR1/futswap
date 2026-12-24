"""Catálogo fixo: o contrato público (Experience) e a especificação interna de cada template.

A Experience vai para o frontend. A TemplateSpec (prompt, modelo, assets) nunca sai da API.
Como adicionar um template de imagem ou de vídeo: docs/templates.md.
"""

import mimetypes
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from api.schemas import Experience, Output, PhotoInput, TextInput
from harness.contracts import Asset, AssetRole, WorkerRequest
from harness.gpus import DEFAULT_IMAGE_MODEL

MAX_TEXT = 200
PHOTO_MAX_BYTES = 10 * 1024 * 1024
PHOTO_MIN_SIDE = 512
PHOTO_MIMES = ["image/jpeg", "image/png", "image/webp"]
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "templates"

# A referência serve só para a identidade: sem dizer isso, o modelo copia fundo, luz e pose da foto.
# Os prompts valem para qualquer pessoa: não citar barba, gênero ou idade.
# Roupa: descrever o tecido liso. Nomear o que não se quer ("logo", "crest") faz o modelo desenhar.
_IDENTITY = (
    "The person is the same individual as in the first reference image: keep the face shape, facial "
    "features, hairstyle, skin tone and apparent age. Take only the identity from that photo; the "
    "location, lighting, pose, clothes and expression are new, as described here."
)
_SKIN = "Natural unretouched skin with visible pores, fine lines and slightly uneven tone."


def _plain(color: str, garment: str) -> str:
    return (
        f"a plain solid {color} {garment} made of one uniform matte fabric, completely clean blank "
        "chest and sleeves"
    )


CENAS = {
    "gol": (
        f"{_IDENTITY} Candid action photo of the person celebrating a goal on the pitch of a packed "
        "stadium at night, framed from the thighs up, shouting with joy, both arms raised with fists "
        f"clenched, wearing {_plain('yellow', 'athletic t-shirt')}, creased by the movement. Hard white "
        "floodlights from high up and to the sides, about 5600K, crisp shadows under the brow and chin, "
        "rim light on hair and shoulders, deep dark sky. Shot on a 135mm lens at f/2.8 from pitch level, "
        f"crowd softly out of focus, slight high-ISO grain. A little sweat on the forehead. {_SKIN}"
    ),
    "selfie": (
        f"{_IDENTITY} Casual selfie held at arm's length by the person in the stands of a packed football "
        "stadium at sunset, one arm reaching toward the camera, head slightly tilted, relaxed open smile, "
        f"wearing {_plain('green', 'cotton t-shirt')}. Phone front camera, 24mm wide angle, mild "
        "perspective distortion, slightly off-center handheld framing, deep depth of field. The low orange "
        "sun, about 3000K, is behind and to one side: warm rim light on hair and shoulder, face lit softly "
        "by the cooler open sky with a little shadow. Fans right next to the person, the pitch further "
        f"back. Ordinary phone photo with slight noise. {_SKIN}"
    ),
    "chute": (
        f"{_IDENTITY} Candid photo from a neighborhood amateur game, medium shot framed from the knees up, "
        "of the person striking a football, the ball just leaving the foot at the bottom of the frame, "
        "face large and sharp in the upper third, eyes on the ball, mouth tense with effort, arms out for "
        f"balance, wearing {_plain('blue', 'athletic t-shirt')} and plain dark blue shorts. Grass pitch "
        "with white lines, goal net and trees behind, late afternoon sun from the side, about 4500K, "
        "casting clear shadows on face and body. Shot on a 200mm telephoto at f/2.8, compressed blurred "
        f"background, subtle sensor grain, slight motion blur on the ball and kicking foot only. {_SKIN}"
    ),
}

# Fora de CENAS: precisa da camisa como segunda imagem, e os experimentos geram CENAS só com a foto.
CAMISA = (
    f"{_IDENTITY} Candid photo of the person standing on a football pitch at night, facing the camera, "
    "arms open wide, proud broad smile, framed from the head to the hips so the whole shirt is visible, "
    "wearing the football shirt shown in the second image with the same colors, stripes and collar, "
    "following the folds and shadows of the fabric. White floodlights from high up, about 5600K, rim "
    "light on hair and shoulders, crowd softly out of focus. Shot on an 85mm lens at f/2.8, subtle "
    f"sensor grain. {_SKIN}"
)


@dataclass(frozen=True)
class ReferenceAsset:
    """Arquivo que pertence ao template. `path` é relativo a ASSETS_DIR."""

    role: AssetRole
    path: str
    provenance_id: str  # registro de licença do arquivo

    @property
    def file(self) -> Path:
        return ASSETS_DIR / self.path

    def load(self) -> Asset:
        mime = mimetypes.guess_type(self.path)[0]
        if mime is None:
            raise ValueError(f"tipo desconhecido: {self.path}")
        return Asset(role=self.role, mime=mime, data=self.file.read_bytes(), provenance_id=self.provenance_id)


@dataclass(frozen=True)
class ImageSpec:
    prompt: str
    model: str = DEFAULT_IMAGE_MODEL
    width: int = 832
    height: int = 1024
    # Cenário, uniforme etc. Vão depois da foto do usuário: no prompt, "second image" em diante.
    reference_assets: tuple[ReferenceAsset, ...] = ()


# A prévia vira o primeiro quadro da animação: o enquadramento precisa bater com o do vídeo-base
# (de frente, do peito para cima, rosto grande no terço de cima), senão o movimento sai deslocado.
_FRAMING = (
    "facing the camera straight on, framed from the chest up, centered, head in the upper third, face "
    "large and sharp, shoulders filling the width, arms relaxed down, mouth closed"
)


def _still(scene: str) -> ImageSpec:
    return ImageSpec(
        f"{_IDENTITY} Candid photo of the person {scene}, {_FRAMING}, wearing "
        f"{_plain('yellow', 'athletic t-shirt')}. {_SKIN}",
        width=704, height=1280,
    )


@dataclass(frozen=True)
class VideoSpec:
    prompt: str
    driving_video: ReferenceAsset  # até 77 quadros a 16 fps; o worker corta o excesso
    preview: ImageSpec  # imagem que o cliente aprova antes da animação
    mode: Literal["animate", "replace"] = "animate"
    # 720p com 8 passos (perfil "medio"), em teste. 4 passos em 480p piorou rosto e mãos;
    # 20 passos sem LoRA custa cerca do dobro. Ver docs/templates.md.
    resolution: Literal["480p", "720p"] = "720p"
    steps: int = 8
    few_step_lora: bool = True


TemplateSpec = ImageSpec | VideoSpec


@dataclass(frozen=True)
class Template:
    experience: Experience
    spec: TemplateSpec
    keywords: frozenset[str]  # sem acento e em minúsculas; sugerem a experiência

    def assets(self) -> tuple[ReferenceAsset, ...]:
        if isinstance(self.spec, VideoSpec):
            return (self.spec.driving_video,)
        return self.spec.reference_assets


def _template(
    slug: str, title: str, description: str, spec: TemplateSpec, keywords: set[str],
    availability: Literal["available", "coming_soon"] = "available",
) -> Template:
    video = isinstance(spec, VideoSpec)
    experience = Experience(
        id=slug, slug=slug, title=title, description=description,
        type="video" if video else "image", category="videos" if video else "fotos",
        availability=availability, preview_source="concept",
        inputs=[
            PhotoInput(
                key="photo", label="Sua foto", accepted_mimes=PHOTO_MIMES,
                max_bytes=PHOTO_MAX_BYTES, min_side=PHOTO_MIN_SIDE,
            ),
            TextInput(key="text", label="Detalhes (opcional)", max_length=MAX_TEXT),
        ],
        output=Output(aspect_ratio="9:16" if video else "4:5", has_audio=video),
    )
    return Template(experience, spec, frozenset(keywords))


TEMPLATES: dict[str, Template] = {
    t.experience.slug: t
    for t in [
        _template(
            "gol-no-estadio", "Gol no estádio",
            "Sua foto comemorando um gol em um estádio genérico, com outras pessoas fictícias.",
            ImageSpec(CENAS["gol"]), {"gol", "comemorar", "comemoracao", "comemorando"},
        ),
        _template(
            "selfie-na-arquibancada", "Selfie na arquibancada",
            "Uma selfie sua na arquibancada de um estádio genérico, com uniforme sem marca.",
            ImageSpec(CENAS["selfie"]), {"selfie", "arquibancada", "torcida"},
        ),
        _template(
            "chute-no-gramado", "Chute no gramado",
            "Você chutando uma bola em um gramado, com uniforme sem marca.",
            ImageSpec(CENAS["chute"]), {"chute", "chutar", "chutando", "gramado"},
        ),
        _template(
            "camisa-do-seu-time", "Você com a camisa do seu time",
            "Uma foto sua no gramado vestindo a camisa do time que você escolher.",
            ImageSpec(CAMISA), {"camisa", "uniforme", "manto", "vestindo"},
            availability="coming_soon",  # falta a foto licenciada da camisa de cada time em reference_assets
        ),
        _template(
            "comemoracao-em-video", "Comemoração em vídeo",
            "Um vídeo curto seu comemorando um gol, a partir da sua foto.",
            VideoSpec(
                prompt=(
                    "The person celebrating a goal on a football pitch, natural body motion, "
                    "consistent lighting, realistic skin texture"
                ),
                preview=_still("on the pitch of a packed football stadium at night, floodlights behind"),
                driving_video=ReferenceAsset(
                    "driving_video", "comemoracao-em-video/driving.mp4", "licenca-pendente",
                ),
            ),
            {"video", "dancinha"},
            availability="coming_soon",  # falta o driving_video licenciado
        ),
        _template(
            "reacao-irritada", "Reação irritada",
            "Um vídeo curto seu em uma reação irritada, com gestos exagerados, a partir da sua foto.",
            VideoSpec(
                prompt=(
                    "The person reacting with exaggerated frustration, shouting and gesturing with both "
                    "hands, natural body motion, consistent lighting, realistic skin texture"
                ),
                preview=_still("in the stands of a packed football stadium during a tense match"),
                driving_video=ReferenceAsset(
                    "driving_video", "reacao-irritada/driving.mp4", "vecteezy-42535332",
                ),
            ),
            {"irritado", "raiva", "reacao", "bronca"},
            # "coming_soon" até o vídeo ser validado em GPU. VIRAL_BETA_VIDEO=1 libera para testar o fluxo.
            availability="available" if os.environ.get("VIRAL_BETA_VIDEO") == "1" else "coming_soon",
        ),
    ]
}

EXPERIENCES: dict[str, Experience] = {slug: t.experience for slug, t in TEMPLATES.items()}


def build_prompt(slug: str, text: str | None) -> str:
    prompt = TEMPLATES[slug].spec.prompt
    return f"{prompt} Detalhes do pedido: {text}" if text else prompt


def build_preview_request(job_id: str, slug: str, text: str | None, person: Asset) -> WorkerRequest:
    """Imagem parada da cena, para o cliente aprovar antes de gastar a animação."""
    spec = TEMPLATES[slug].spec.preview
    return WorkerRequest(
        job_id=job_id, kind="image", assets=[person],
        prompt=f"{spec.prompt} Detalhes do pedido: {text}" if text else spec.prompt,
        params={"model": spec.model, "width": spec.width, "height": spec.height},
    )


def build_request(job_id: str, slug: str, text: str | None, person: Asset) -> WorkerRequest:
    """Junta a foto do usuário com a especificação e os assets do template."""
    template = TEMPLATES[slug]
    spec = template.spec
    if isinstance(spec, VideoSpec):
        kind = "video"
        # O texto do cliente já está na imagem aprovada. No vídeo o prompt é fixo, para vir pronto do cache:
        # prompt novo é codificado em CPU dentro da H100 paga (410 s a mais, medido em 2026-12-24).
        text = None
        params = {
            "mode": spec.mode, "resolution": spec.resolution,
            "steps": spec.steps, "few_step_lora": spec.few_step_lora,
        }
    else:
        kind = "image"
        params = {"model": spec.model, "width": spec.width, "height": spec.height}
    return WorkerRequest(
        job_id=job_id, kind=kind, prompt=build_prompt(slug, text), params=params,
        assets=[person, *(a.load() for a in template.assets())],
    )
