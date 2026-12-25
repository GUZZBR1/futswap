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


# Camisa do time escolhido. O escudo vai como segunda imagem de referência (assets/templates/clubes).
# Escudos são marcas dos clubes: vender com eles exige autorização.
CLUB_SHIRTS = {
    "flamengo": "wide horizontal red and black hoops",
    "corinthians": "solid white with a black collar and black sleeve cuffs",
    "palmeiras": "solid deep green with a white collar",
    "saopaulo": "white with one red and one black horizontal band across the chest",
    "santos": "plain all white with a thin black collar",
    "gremio": "vertical sky blue, black and thin white stripes",
}
_SHIRT = "{shirt}"


def _shirt(club: str | None) -> str:
    if club is None:
        return _plain("yellow", "athletic t-shirt")
    return (
        f"a football jersey in {CLUB_SHIRTS[club]}, with one single club crest, copied exactly from the second image, "
        "on the wearer's left chest, while the other side of the chest is plain fabric"
    )


def _crest(club: str) -> Asset:
    return ReferenceAsset("outfit", f"clubes/{club}.png", "escudo-sem-licenca").load()


def _scene(text: str) -> ImageSpec:
    """`text` cita {shirt} onde a camisa do time entra."""
    return ImageSpec(
        f"{_IDENTITY} Photorealistic candid sports photograph of the person {text}. The face is large, sharp and "
        f"well lit. Anatomically correct hands. {_SKIN}",
        width=704, height=1280,
    )


@dataclass(frozen=True)
class ClipSpec:
    """Anima a imagem aprovada só com texto (FastWan TI2V): não precisa de vídeo-base licenciado."""

    motion: str
    preview: ImageSpec  # imagem que o cliente aprova antes da animação
    seconds: int = 5


# id da cena (o mesmo do site): título, cena parada, movimento. Movimentos curtos e com um objeto só
# saem melhor: chute com a bola voando fez surgir um bastão, e erguer a camisa a desfez (2026-12-24).
CLIPS = {
    "camisa": (
        "Você com a camisa do seu time",
        "standing on a football pitch at night facing the camera, arms open, proud broad smile, framed from the "
        "hips up, wearing {shirt}, floodlights and a blurred crowd behind",
        "smiles proudly, pats the chest twice and opens both arms to the crowd",
    ),
    "gol": (
        "Gol no estádio",
        "celebrating a goal on the pitch of a packed stadium at night, framed from the thighs up, shouting with "
        "joy, both arms raised with fists clenched, wearing {shirt}, hard white floodlights",
        "shouts with joy and pumps both fists in the air while the crowd jumps behind",
    ),
    "drible": (
        "Jogando pelo seu time",
        "playing in a professional match, running with a football close to the feet, full body in frame, focused "
        "face turned to the camera, wearing {shirt} and matching shorts, packed stadium behind",
        "jogs forward keeping the single football close to the feet, eyes up, the crowd cheering behind",
    ),
    "chute": (
        "Chute no gramado",
        "standing over a football on an amateur grass pitch in late afternoon sun, one foot resting on the ball, "
        "framed from the knees up, wearing {shirt} and dark shorts, goal net behind",
        "rolls the ball gently under the foot, looks at the camera and smiles with confidence",
    ),
    "goleiro": (
        "Goleiro",
        "as a goalkeeper in front of the goal net, wearing large goalkeeper gloves and {shirt}, holding one "
        "football against the chest with both gloved hands, framed from the thighs up, stadium floodlights",
        "hugs the ball firmly, nods and shouts instructions to the defense, the net moving slightly",
    ),
    "arbitro": (
        "Você é o árbitro",
        "as a football referee on the pitch of a packed stadium, one arm raised holding a single red card, stern "
        "authoritative face, whistle on a cord around the neck, wearing a plain bright yellow referee shirt and "
        "black shorts, framed from the thighs up",
        "holds the red card up high, frowns and points firmly off the pitch with the other hand",
    ),
    "arquibancada": (
        "Selfie na arquibancada",
        "taking a selfie at arm's length in the stands of a packed football stadium at sunset, relaxed open smile, "
        "wearing {shirt}",
        "holds the phone selfie, laughs and turns the head to look at the cheering crowd",
    ),
    "torcida-em-casa": (
        "Assistindo ao jogo em casa",
        "sitting on a living room sofa between two friends, seen from the front, leaning forward with an excited "
        "face, wearing {shirt}, watching a football match, warm indoor light, snacks on the coffee table in front",
        "stays seated on the sofa and throws both arms up celebrating a goal, head in frame, while the friends celebrate",
    ),
    "bar": (
        "No bar com a torcida",
        "at a Brazilian street bar at night watching the match with friends, sitting on a plastic chair, holding a "
        "glass of soda, big smile, wearing {shirt}, string lights and a television behind",
        "raises the glass, cheers and laughs while friends behind celebrate",
    ),
    "estadio": (
        "De torcedor a jogador",
        "walking out of the stadium tunnel onto the pitch as a professional player, framed from the waist up, "
        "focused expression, wearing {shirt}, floodlights and a full stadium",
        "walks forward onto the pitch with confidence while the crowd cheers and camera flashes sparkle",
    ),
    "casa": (
        "Ídolo na sua casa",
        "at a backyard barbecue with friends, standing in the middle, big relaxed smile, framed from the waist up, "
        "wearing {shirt}, warm afternoon light, smoke from the grill",
        "laughs and raises a thumb while friends behind celebrate",
    ),
    "contratacao": (
        "Anúncio de contratação",
        "at a football club press room, wearing a dark blazer over a white t-shirt, holding up with both hands at "
        "chest height {shirt}, confident smile, framed from the waist up, press cameras",
        "keeps holding the jersey still with both hands at chest height, smiles broadly and nods, camera flashes",
    ),
    "campeao": (
        "Campeão por um dia",
        "on a football pitch at night lifting a golden trophy, framed from the waist up, wearing {shirt}, confetti "
        "falling",
        "lifts the trophy above the head, shouting with joy, as confetti falls",
    ),
    "comemoracao": (
        "Comemoração",
        "running on a football pitch at night celebrating, arms spread wide, huge smile, framed from the knees up, "
        "wearing {shirt}",
        "runs toward the camera with arms spread wide, celebrating",
    ),
    "parabens": (
        "Parabéns de craque",
        "on a football pitch looking into the camera with a warm smile and pointing at the viewer, colorful "
        "confetti falling, framed from the waist up, wearing {shirt}",
        "smiles, points at the camera and claps as if wishing a happy birthday, confetti falling",
    ),
}


def motion_prompt(cena: str) -> str:
    return (
        f"The person {CLIPS[cena][2]}. Same face, clothes and objects throughout, natural body motion, realistic "
        "skin, steady handheld camera."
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


TemplateSpec = ImageSpec | VideoSpec | ClipSpec


@dataclass(frozen=True)
class Template:
    experience: Experience
    spec: TemplateSpec
    keywords: frozenset[str]  # sem acento e em minúsculas; sugerem a experiência

    def assets(self) -> tuple[ReferenceAsset, ...]:
        if isinstance(self.spec, VideoSpec):
            return (self.spec.driving_video,)
        return () if isinstance(self.spec, ClipSpec) else self.spec.reference_assets


def _template(
    slug: str, title: str, description: str, spec: TemplateSpec, keywords: set[str],
    availability: Literal["available", "coming_soon"] = "available",
) -> Template:
    video = isinstance(spec, VideoSpec | ClipSpec)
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
        *(
            _template(
                f"video-{cena}", title, f"Um vídeo curto seu: {title.lower()}, a partir da sua foto.",
                ClipSpec(motion_prompt(cena), _scene(still)), {cena},
            )
            for cena, (title, still, _) in CLIPS.items()
        ),
    ]
}

EXPERIENCES: dict[str, Experience] = {slug: t.experience for slug, t in TEMPLATES.items()}


def build_prompt(slug: str, text: str | None) -> str:
    spec = TEMPLATES[slug].spec
    prompt = spec.motion if isinstance(spec, ClipSpec) else spec.prompt
    return f"{prompt} Detalhes do pedido: {text}" if text else prompt


def build_preview_request(job_id: str, slug: str, text: str | None, person: Asset,
                          club: str | None = None) -> WorkerRequest:
    """Imagem parada da cena, para o cliente aprovar antes de gastar a animação."""
    spec = TEMPLATES[slug].spec.preview
    prompt = spec.prompt.replace(_SHIRT, _shirt(club))
    # cena sem {shirt} (árbitro) não leva camisa nem escudo de time
    crest = [_crest(club)] if club and _SHIRT in spec.prompt else []
    return WorkerRequest(
        job_id=job_id, kind="image", assets=[person, *crest],
        prompt=f"{prompt} Detalhes do pedido: {text}" if text else prompt,
        params={"model": spec.model, "width": spec.width, "height": spec.height, "identity": True},
    )


def build_request(job_id: str, slug: str, text: str | None, person: Asset,
                  motion: str | None = None) -> WorkerRequest:
    """Junta a foto do usuário com a especificação e os assets do template."""
    template = TEMPLATES[slug]
    spec = template.spec
    if isinstance(spec, ClipSpec):
        kind, text = "video", None  # o texto do cliente já está na imagem aprovada
        params = {"model": "i2v-a14b", "seconds": spec.seconds}
    elif isinstance(spec, VideoSpec):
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
    prompt = build_prompt(slug, text)
    if isinstance(spec, ClipSpec) and motion:  # o movimento que o cliente pediu, já em inglês
        prompt = f"{prompt} {motion}"
    return WorkerRequest(
        job_id=job_id, kind=kind, prompt=prompt, params=params,
        assets=[person, *(a.load() for a in template.assets())],
    )
