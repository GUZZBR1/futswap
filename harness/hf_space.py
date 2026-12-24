"""Texto para vídeo numa demo pública com GPU gratuita do Hugging Face (FastWan2.2-TI2V-5B, 4 passos).

É um Space de terceiros, sem garantia de ficar no ar e com cota diária: serve para montar a
biblioteca, não para atender cliente. Só enviar textos de personagens fictícios, nunca foto ou
dado de cliente. O token da conta só vai junto quando pedido (--conta), porque quem mantém o
Space é outra pessoa.
"""

from pathlib import Path

SPACE = "Upsampler/wan-2-2-5b-video"
WIDTH, HEIGHT, SECONDS, STEPS = 576, 1024, 3, 4  # o Space vai até 1024 de altura


def text_to_video(prompt: str, seed: int = 42, use_account: bool = False) -> bytes:
    from gradio_client import Client
    from huggingface_hub import get_token

    client = Client(SPACE, token=get_token() if use_account else False, verbose=False)
    video, _ = client.predict(
        input_image=None, prompt=prompt, height=HEIGHT, width=WIDTH, duration_seconds=SECONDS,
        guidance_scale=0, steps=STEPS, seed=seed, randomize_seed=False, api_name="/generate_video",
    )
    return Path(video["video"]).read_bytes()
