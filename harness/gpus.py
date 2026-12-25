"""GPU de cada modelo de imagem. O harness pede a GPU; o worker a registra no report."""

IMAGE_GPUS = {
    "klein-4b": "A10",  # 24 GB; pesos somam ~16 GB
    "qwen-2511": "RTX-PRO-6000",  # 96 GB; bf16 soma ~58 GB
}
DEFAULT_IMAGE_MODEL = "qwen-2511"
