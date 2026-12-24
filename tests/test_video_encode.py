import json
import shutil
import subprocess

import pytest
from PIL import Image

from workers.video import app as video

pytestmark = pytest.mark.skipif(
    shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None, reason="ffmpeg indisponível",
)


def probe(path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-of", "json",
         "-show_entries", "stream=codec_name,pix_fmt,width,height,avg_frame_rate,nb_read_frames", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(out.stdout)["streams"][0]


def test_encodes_h264_at_16fps_with_every_pil_frame(tmp_path):
    frames = [Image.effect_noise((256, 144), 64).convert("RGB") for _ in range(8)]
    out = tmp_path / "generated.mp4"

    video._encode_mp4(frames, out)

    s = probe(out)
    assert (s["codec_name"], s["pix_fmt"], s["width"], s["height"]) == ("h264", "yuv420p", 256, 144)
    assert (s["avg_frame_rate"], s["nb_read_frames"]) == ("16/1", "8")


def test_encodes_float_arrays_from_the_pipeline(tmp_path):
    np = pytest.importorskip("numpy")  # só existe na imagem do Modal
    rng = np.random.default_rng(0)
    frames = [rng.random((144, 256, 3), dtype=np.float32) for _ in range(8)]  # float em [0, 1]
    out = tmp_path / "generated.mp4"

    video._encode_mp4(frames, out)

    s = probe(out)
    assert (s["width"], s["height"], s["nb_read_frames"]) == (256, 144, "8")
