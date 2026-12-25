import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api import main
from api.main import Settings, create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(Settings(tmp_path / "api", max_daily_jobs=50, cookie_secure=False, require_credits=False))) as c:
        yield c


def jpeg_bytes(size=(600, 800), orientation=None):
    img = Image.new("RGB", size, (200, 50, 50))
    exif = Image.Exif()
    exif[0x010F] = "CameraMaker"  # metadado que não pode sobreviver
    if orientation:
        exif[0x0112] = orientation
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()


def upload(client, data, filename="foto.jpg"):
    return client.post("/v1/uploads", files={"file": (filename, data, "image/jpeg")})


def test_upload_applies_exif_rotation_and_strips_metadata(client):
    r = upload(client, jpeg_bytes(size=(600, 800), orientation=6))
    assert r.status_code == 201
    row = client.app.state.store.get_upload(r.json()["uploadId"])
    assert (row["width"], row["height"]) == (800, 600)  # rotação de 90 graus aplicada
    with Image.open(row["path"]) as saved:
        assert saved.format == "JPEG"
        assert saved.size == (800, 600)
        assert len(saved.getexif()) == 0
        assert "exif" not in saved.info


def test_fake_file_with_image_extension_is_rejected(client):
    r = upload(client, b"isto nao e uma imagem", filename="foto.jpg")
    assert r.status_code == 422


def test_upload_over_10_mb_is_rejected_during_read(client):
    r = upload(client, b"0" * (10 * 1024 * 1024 + 1))
    assert r.status_code == 413


def test_upload_over_pixel_limit_is_rejected(client, monkeypatch):
    monkeypatch.setattr(main, "MAX_PIXELS", 1000)
    assert upload(client, jpeg_bytes(size=(600, 800))).status_code == 413


def test_png_is_accepted_and_keeps_format(client):
    buf = io.BytesIO()
    Image.new("RGBA", (520, 520), (0, 0, 0, 0)).save(buf, format="PNG")
    r = client.post("/v1/uploads", files={"file": ("foto.png", buf.getvalue(), "image/png")})
    assert r.status_code == 201
    assert client.app.state.store.get_upload(r.json()["uploadId"])["mime"] == "image/png"


def test_iphone_heic_becomes_jpeg(client):
    buf = io.BytesIO()
    Image.new("RGB", (600, 800), (200, 50, 50)).save(buf, format="HEIF")
    r = upload(client, buf.getvalue(), filename="IMG_0001.HEIC")
    assert r.status_code == 201
    row = client.app.state.store.get_upload(r.json()["uploadId"])
    assert row["mime"] == "image/jpeg"
    with Image.open(row["path"]) as saved:
        assert (saved.format, saved.size) == ("JPEG", (600, 800))
