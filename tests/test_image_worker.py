import io
import re

import pytest
from PIL import Image

from harness.contracts import Asset, WorkerRequest
from harness.gpus import IMAGE_GPUS
from workers.image import rosto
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


def test_klein_has_no_lora():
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


def test_identity_describes_the_person_and_returns_the_most_similar(monkeypatch):
    calls, person = [], "The person is a man of about 30 with a clean-shaven face."

    def infer(prompt, images, seed, width, height):
        calls.append((prompt, seed))
        return FakeImage()

    monkeypatch.setattr(rosto, "recorte", lambda photo: photo)
    monkeypatch.setattr(rosto, "mais_parecida", lambda photo, results: results[-1])
    payload = WorkerRequest(
        job_id="j1", kind="image", prompt="cena", assets=[png_asset()], seed=2, params={"identity": True},
    ).model_dump()
    resp = run(infer, "qwen-2511", payload, load_s=0.0, cold=False, vram=lambda: None, ask=lambda photo, question: '"gender": "man", "age": 30')
    assert resp.status == "ok"
    assert calls == [(f"{person} cena", seed) for seed in (6, 7, 8)]


def test_most_similar_wins_and_photo_without_face_keeps_the_first(monkeypatch):
    from harness import score

    photo, tries = Image.new("RGB", (8, 8)), [Image.new("RGB", (8, 8), (n, 0, 0)) for n in range(3)]
    monkeypatch.setattr(score, "compare", lambda reference, images: [0.2, 0.7, -1.0])
    assert rosto.mais_parecida(photo, tries) is tries[1]
    monkeypatch.setattr(score, "compare", lambda reference, images: None)
    assert rosto.mais_parecida(photo, tries) is tries[0]


def test_facial_hair_comes_from_the_photo_and_never_goes_to_a_woman():
    man = ('{"gender": "man", "age": 50, "face": "round", "hair": "dark, short, curly", "moustache": "thick", '
           '"moustache_colour": "black", "beard": "none", "glasses": "none", "freckles": false}')
    assert rosto.frase(man) == (
        "The person is a man of about 50 with a round face, dark, short, curly hair, a thick black moustache.")
    assert "moustache" not in rosto.frase(man.replace('"man"', '"woman"'))
    assert "clean-shaven" in rosto.frase(man.replace("thick", "none"))
    assert "long" not in rosto.frase(man.replace('"beard": "none"', '"beard": "long"'))
    assert rosto.frase("não sei") == ""


@pytest.mark.parametrize("answer, unsafe, reason", [
    ('"gender": "man", "age": 12', "no", "recusado:menor"),
    ('"gender": "man", "age": 30', "Yes.", "recusado:impropria"),
])
def test_refuses_minors_and_unsafe_results(monkeypatch, answer, unsafe, reason):
    monkeypatch.setattr(rosto, "recorte", lambda photo: photo)
    monkeypatch.setattr(rosto, "mais_parecida", lambda photo, results: results[0])
    payload = WorkerRequest(job_id="j", kind="image", prompt="p", assets=[png_asset()], params={"identity": True}).model_dump()
    resp = run(fake_infer, "qwen-2511", payload, load_s=0.0, cold=False, vram=lambda: None,
               ask=lambda photo, question: answer if question == rosto.PERGUNTA else unsafe)
    assert (resp.status, resp.error, resp.data) == ("error", reason, None)


def test_photo_without_a_face_is_refused(monkeypatch):
    from harness import score

    monkeypatch.setattr(score, "faces", lambda image: [])
    with pytest.raises(rosto.Recusa, match="sem_rosto"):
        rosto.recorte(Image.new("RGB", (64, 64)))
