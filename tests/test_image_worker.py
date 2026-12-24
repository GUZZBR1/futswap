import io
import re

from PIL import Image

from harness.contracts import Asset, WorkerRequest
from harness.gpus import IMAGE_GPUS
from workers.image.app import MODELS, run


class FakeImage:
    def save(self, buf, format):
        buf.write(b"fake-png")


def fake_infer(prompt, images, seed, width, height):
    return FakeImage()


def request(assets=()):
    return WorkerRequest(job_id="j1", kind="image", prompt="p", assets=list(assets)).model_dump()


def png_asset():
    buf = io.BytesIO()
    Image.new("RGB", (8, 8)).save(buf, format="PNG")
    return Asset(role="person", mime="image/png", data=buf.getvalue(), provenance_id="c1")


def test_revisions_are_pinned_to_commit_hashes():
    hashes = [MODELS["klein-4b"]["revision"], MODELS["qwen-2511"]["revision"],
              MODELS["qwen-2511"]["lora"]["revision"]]
    assert all(re.fullmatch(r"[0-9a-f]{40}", h) for h in hashes)


def test_klein_is_default_model_and_has_no_lora():
    assert "lora" not in MODELS["klein-4b"]
    assert MODELS["klein-4b"]["repo"] == "black-forest-labs/FLUX.2-klein-4B"


def test_error_without_reference_image_keeps_cold_flag():
    resp = run(fake_infer, "qwen-2511", request(), load_s=3.0, cold=True, vram=lambda: None)
    assert resp.status == "error"
    assert "referência" in resp.error
    assert resp.cold_start is True
    assert resp.timings.load_s == 3.0
    assert resp.gpu == IMAGE_GPUS["qwen-2511"]


def test_ok_response_with_reference_image():
    resp = run(fake_infer, "klein-4b", request([png_asset()]), load_s=0.0, cold=False, vram=lambda: 11.0)
    assert resp.status == "ok"
    assert resp.data == b"fake-png"
    assert resp.mime == "image/png"
    assert resp.cold_start is False
    assert resp.timings.load_s == 0.0
    assert resp.peak_vram_gb == 11.0
    assert resp.model_revision == MODELS["klein-4b"]["revision"]


def test_inference_exception_becomes_error_status():
    def broken(*args):
        raise RuntimeError("boom")

    resp = run(broken, "klein-4b", request([png_asset()]), load_s=0.0, cold=False, vram=lambda: None)
    assert resp.status == "error"
    assert resp.error == "boom"
    assert resp.data is None


def test_klein_accepts_text_only():
    resp = run(fake_infer, "klein-4b", request(), load_s=0.0, cold=False, vram=lambda: None)
    assert resp.status == "ok"


def test_phone_photo_is_rotated_and_output_size_is_fixed():
    seen = {}

    def spy(prompt, images, seed, width, height):
        seen.update(ref=images[0].size, out=(width, height))
        return FakeImage()

    exif = Image.Exif()
    exif[0x0112] = 6  # foto em retrato gravada deitada
    buf = io.BytesIO()
    Image.new("RGB", (80, 40)).save(buf, format="JPEG", exif=exif)
    photo = Asset(role="person", mime="image/jpeg", data=buf.getvalue(), provenance_id="c1")
    run(spy, "klein-4b", request([photo]), load_s=0.0, cold=False, vram=lambda: None)
    assert seen == {"ref": (40, 80), "out": (832, 1024)}
