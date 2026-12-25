"""Nota de identidade em CPU, com YuNet (MIT) e SFace (Apache-2.0) do OpenCV Zoo.

Mede só se o rosto do vídeo parece o da foto. Não avalia mãos, movimento nem cenário.
"""

import hashlib
import statistics
import urllib.request
from pathlib import Path
from typing import Any

import cv2
import numpy as np

cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)  # aviso repetido do backend

MODELS_DIR = Path("artifacts/models")
_HF = "https://huggingface.co/opencv"
MODELS = {
    "yunet": (
        (
            f"{_HF}/face_detection_yunet/resolve/3cc26e7f1014a5ee5d74a42acee58bafc9d0a310/"
            "face_detection_yunet_2023mar.onnx"
        ),
        "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4",
    ),
    "sface": (
        (
            f"{_HF}/face_recognition_sface/resolve/3d7082438a6e4551e840c9b2bb60b71e8da4b524/"
            "face_recognition_sface_2021dec.onnx"
        ),
        "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79",
    ),
}
# Limiar de cosseno para "mesma pessoa" sugerido pelo exemplo do SFace no OpenCV.
SAME_PERSON = 0.363


def _model(name: str) -> str:
    url, sha256 = MODELS[name]
    path = MODELS_DIR / url.rsplit("/", 1)[1]
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        data = urllib.request.urlopen(url, timeout=120).read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise RuntimeError(f"hash inesperado em {url}")
        path.write_bytes(data)
    return str(path)


def faces(image: np.ndarray) -> list[np.ndarray]:
    """Rostos do maior para o menor. Cada linha do YuNet começa com x, y, largura, altura."""
    height, width = image.shape[:2]
    # O YuNet perde rostos muito grandes; detecta numa cópia menor e volta à escala.
    scale = min(1.0, 640 / max(height, width))
    small = cv2.resize(image, (round(width * scale), round(height * scale)))
    detector = cv2.FaceDetectorYN.create(_model("yunet"), "", (small.shape[1], small.shape[0]), 0.8)
    _, found = detector.detect(small)
    if found is None:
        return []
    rows = []
    for row in found:
        row = row.copy()
        row[:14] /= scale
        rows.append(row)
    return sorted(rows, key=lambda f: f[2] * f[3], reverse=True)


def _embed(recognizer: Any, image: np.ndarray, face: np.ndarray) -> np.ndarray:
    return recognizer.feature(recognizer.alignCrop(image, face)).copy()


def compare(reference: np.ndarray, images: list[np.ndarray]) -> list[float] | None:
    """Similaridade do maior rosto de cada imagem com o da referência; -1 sem rosto. None sem rosto na referência."""
    if not (found := faces(reference)):
        return None
    recognizer = cv2.FaceRecognizerSF.create(_model("sface"), "")
    target = _embed(recognizer, reference, found[0])
    scores = []
    for image in images:
        other = faces(image)
        scores.append(
            float(recognizer.match(target, _embed(recognizer, image, other[0]), cv2.FaceRecognizerSF_FR_COSINE))
            if other else -1.0
        )
    return scores


def sample_frames(video: Path, count: int) -> list[np.ndarray]:
    """Até `count` quadros espaçados; só os escolhidos ficam na memória."""
    capture = cv2.VideoCapture(str(video))
    frames: list[np.ndarray] = []
    if count == 1:
        ok, frame = capture.read()
        if ok:
            frames.append(frame)
    else:
        total = 0
        while capture.grab():  # conta sem guardar; o total do cabeçalho não é confiável
            total += 1
        picks = set(np.linspace(0, max(total - 1, 0), min(count, total)).round().astype(int).tolist())
        capture.release()
        capture = cv2.VideoCapture(str(video))
        for index in range(max(picks, default=-1) + 1):
            if not capture.grab():
                break
            if index in picks:
                frames.append(capture.retrieve()[1])
    capture.release()
    if not frames:
        raise ValueError(f"vídeo sem quadros: {video}")
    return frames


def identity(photo: Path, video: Path, count: int = 16) -> dict[str, float | None]:
    """Similaridade entre o rosto da foto e o dos quadros amostrados."""
    image = cv2.imread(str(photo))
    if image is None or not (reference := faces(image)):
        raise ValueError(f"nenhum rosto na foto {photo}")
    recognizer = cv2.FaceRecognizerSF.create(_model("sface"), "")
    target = _embed(recognizer, image, reference[0])
    frames = sample_frames(video, count)
    scores = []
    for frame in frames:
        if found := faces(frame):
            other = _embed(recognizer, frame, found[0])
            scores.append(float(recognizer.match(target, other, cv2.FaceRecognizerSF_FR_COSINE)))
    return {
        "median": statistics.median(scores) if scores else None,
        "min": min(scores) if scores else None,
        "frames_with_face": len(scores) / len(frames),
    }
