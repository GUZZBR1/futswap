"""Fidelidade do rosto: close da foto, descrição da pessoa e escolha da tentativa mais parecida.

Medido em 2026-12-24 com 6 pessoas: sem isto o modelo tira bigode, muda cabelo e masculiniza mulheres. Citar
pelos do rosto num prompt fixo faz o oposto, põe barba em quem não tem; por isso a frase sai da própria foto.
A descrição só existe na memória do contêiner: não registrar em log nem devolver na resposta.
"""

import re
from typing import Any

TENTATIVAS = 3
FOLGA = 3.0  # lado do recorte em alturas de rosto: cabeça e ombros

IDADE_MINIMA = 18
IMPROPRIA = (
    "Is anyone in this picture nude, in underwear, bare-chested or in a sexual pose? Answer with one word, yes or no."
)


class Recusa(Exception):
    """Foto ou resultado que não entregamos. O texto é o motivo, sempre um dos que a API conhece."""

    def __init__(self, motivo: str) -> None:
        super().__init__(f"recusado:{motivo}")


PERGUNTA = (
    "Look only at this person's head. Answer with one JSON object and nothing else, using exactly these keys: "
    '"gender": "man" or "woman"; "age": approximate age as a number; "face": "round", "oval", "square" or "long"; '
    '"hair": colour, length and style in at most 8 words, or "bald"; '
    '"moustache": "none", "thin" or "thick"; "moustache_colour": one or two words or ""; '
    '"beard": "none", "stubble", "goatee", "short" or "long"; "beard_colour": one or two words or ""; '
    '"glasses": "none" or their colour and shape in at most 4 words; "freckles": true or false.'
)


def confere_idade(resposta: str) -> None:
    idade = re.search(r'"age":\s*"?(\d+)', resposta)
    if idade and int(idade[1]) < IDADE_MINIMA:
        raise Recusa("menor")


def frase(resposta: str) -> str:
    """Resposta do modelo de visão em uma frase. Lê campo a campo: o JSON às vezes vem malformado."""

    def campo(nome: str) -> str:
        achado = re.search(rf'"{nome}":\s*"?([^",}}\n]*(?:,[^",}}\n]*)*)"?', resposta)
        valor = achado[1].strip().lower() if achado else ""
        return "" if valor in ("none", "null", "no", "n/a", "false") else valor

    genero = campo("gender")
    if genero not in ("man", "woman"):
        return ""
    partes = []
    if cabelo := campo("hair"):
        partes.append("a bald head" if cabelo == "bald" else cabelo if "hair" in cabelo else f"{cabelo} hair")
    if genero == "man":
        bigode, barba = campo("moustache"), campo("beard")
        if bigode in ("thin", "thick"):
            partes.append(" ".join(f"a {bigode} {campo('moustache_colour')} moustache".split()))
        # O comprimento da barba vem da foto: "long" dito por engano fez barba de mago numa barba curta.
        if barba in ("goatee", "short", "long"):
            tipo = "goatee" if barba == "goatee" else "beard"
            partes.append(" ".join(f"a {campo('beard_colour')} {tipo} exactly as in the photo".split()))
        if not bigode and not barba:
            partes.append("a clean-shaven face")
    if oculos := campo("glasses"):
        partes.append(oculos if "glasses" in oculos else f"{oculos} glasses")
    if re.search(r'"freckles":\s*true', resposta):
        partes.append("freckles")
    idade = re.search(r'"age":\s*"?(\d+)', resposta)
    inicio = f"The person is a {genero}" + (f" of about {idade[1]}" if idade else "")
    if campo("face") in ("round", "oval", "square", "long"):
        partes.insert(0, f"a {campo('face')} face")
    return inicio + (f" with {', '.join(partes)}." if partes else ".")


def _bgr(imagem: Any) -> Any:
    import numpy as np

    return np.asarray(imagem.convert("RGB"))[:, :, ::-1].copy()


def recorte(foto: Any) -> Any:
    """Cabeça e ombros do maior rosto: o resto do corpo e o fundo nem chegam ao modelo."""
    from harness import score

    achados = score.faces(_bgr(foto))
    if not achados:
        raise Recusa("sem_rosto")
    x, y, largura, altura = (float(v) for v in achados[0][:4])
    meio = max(largura, altura) * FOLGA / 2
    cx, cy = x + largura / 2, y + altura / 2
    corte = foto.crop((
        int(max(0, cx - meio)), int(max(0, cy - meio)),
        int(min(foto.width, cx + meio)), int(min(foto.height, cy + meio)),
    ))
    escala = 1024 / max(corte.size)
    return corte.resize((round(corte.width * escala), round(corte.height * escala)))


def mais_parecida(foto: Any, tentativas: list[Any]) -> Any:
    """A tentativa cujo rosto mais parece o da foto. Sem rosto na foto, a primeira."""
    from harness import score

    notas = score.compare(_bgr(foto), [_bgr(t) for t in tentativas])
    if notas is None:
        return tentativas[0]
    return tentativas[max(range(len(tentativas)), key=notas.__getitem__)]
