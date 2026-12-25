import io
import json
import sqlite3
import threading
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from api import catalog, engine
from api.main import Settings, create_app
from api.store import Store

TERMS = "2026-12-24"
KEY = "chave-{}"


def photo(size=(600, 800)):
    buf = io.BytesIO()
    Image.new("RGB", size, (30, 120, 60)).save(buf, format="PNG")
    return buf.getvalue()


def make_client(data_dir, max_daily=50):
    return TestClient(create_app(Settings(data_dir, max_daily_jobs=max_daily, cookie_secure=False, require_credits=False)))


@pytest.fixture
def data_dir(tmp_path):
    return tmp_path / "api"


@pytest.fixture
def client(data_dir):
    with make_client(data_dir) as c:
        yield c


def send_upload(client, data=None, headers=None):
    r = client.post("/v1/uploads", files={"file": ("foto.png", data or photo(), "image/png")}, headers=headers)
    assert r.status_code == 201, r.text
    return r.json()["uploadId"]


def order_body(upload_id, slug="gol-no-estadio", text=None):
    inputs = {"text": text} if text is not None else {}
    return {"experienceSlug": slug, "inputs": inputs, "uploadId": upload_id, "acceptedTermsVersion": TERMS, "consent": "photo_is_mine_adult"}


def create_order(client, upload_id, key, **kw):
    return client.post("/v1/orders", json=order_body(upload_id, **kw), headers={"Idempotency-Key": key})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def wait_status(client, order_id, token, statuses, timeout=10):
    deadline = time.time() + timeout
    while True:
        body = client.get(f"/v1/orders/{order_id}", headers=bearer(token)).json()
        if body.get("status") in statuses:
            return body
        if time.time() > deadline:
            raise AssertionError(f"status preso: {body}")
        time.sleep(0.05)


def test_full_flow_to_ready_and_result_download(client):
    catalog = client.get("/v1/experiences").json()
    slugs = [e["slug"] for e in catalog]
    assert slugs[:6] == [
        "gol-no-estadio", "selfie-na-arquibancada", "chute-no-gramado", "camisa-do-seu-time",
        "comemoracao-em-video", "reacao-irritada",
    ]
    assert slugs[6:] and all(s.startswith("video-") for s in slugs[6:])
    assert "price" not in catalog[0] and "preview" not in catalog[0]

    up = send_upload(client)
    r = create_order(client, up, KEY.format("flow"), text="camisa amarela")
    assert r.status_code == 201, r.text
    body = r.json()
    order_id, token = body["order"]["id"], body["accessToken"]
    assert body["order"]["status"] == "queued"
    assert "viral_order_" in r.headers["set-cookie"] and "HttpOnly" in r.headers["set-cookie"]
    assert "SameSite=lax" in r.headers["set-cookie"]

    done = wait_status(client, order_id, token, {"ready", "failed"})
    assert done["status"] == "ready"
    assert done["result"]["aiGenerated"] is True
    assert done["result"]["media"]["width"] == 832 and done["result"]["media"]["height"] == 1024

    res = client.get(f"/v1/orders/{order_id}/result", headers=bearer(token))
    assert res.status_code == 200 and res.headers["content-type"] == "image/png"
    assert res.headers["cache-control"] == "no-store"
    with Image.open(io.BytesIO(res.content)) as img:
        assert img.size == (832, 1024)


def test_coming_soon_video_is_listed_but_cannot_be_ordered(client):
    video = client.get("/v1/experiences/comemoracao-em-video").json()
    assert video["type"] == "video" and video["availability"] == "coming_soon"
    up = send_upload(client)
    r = create_order(client, up, KEY.format("breve"), slug="comemoracao-em-video")
    assert r.status_code == 422
    assert client.post("/v1/intents", json={"text": "quero um video"}).json() == []


def test_video_order_reaches_ready_and_serves_mp4(client, monkeypatch, tmp_path):
    slug = "comemoracao-em-video"
    (tmp_path / slug).mkdir()
    (tmp_path / slug / "driving.mp4").write_bytes(b"video")
    monkeypatch.setattr(catalog, "ASSETS_DIR", tmp_path)
    monkeypatch.setattr(catalog.TEMPLATES[slug].experience, "availability", "available")
    up = send_upload(client)
    body = create_order(client, up, KEY.format("video"), slug=slug).json()
    order_id, token = body["order"]["id"], body["accessToken"]
    wait_status(client, order_id, token, {"preview_ready", "failed"})
    assert client.post(f"/v1/orders/{order_id}/approve", headers=bearer(token)).status_code == 200

    done = wait_status(client, order_id, token, {"ready", "failed"})

    assert done["status"] == "ready"
    media = done["result"]["media"]
    assert (media["mime"], media["width"], media["height"]) == ("video/mp4", 480, 832)
    res = client.get(f"/v1/orders/{order_id}/result", headers=bearer(token))
    assert res.headers["content-type"] == "video/mp4"


def test_response_has_no_internal_fields(client):
    up = send_upload(client)
    body = create_order(client, up, KEY.format("interno")).json()
    text = json.dumps(body).lower()
    for word in ("model", "gpu", "cost", "custo", "report", "modal", "fake", "payment", "price"):
        assert word not in text


def test_bearer_only_and_cookie_flow(client):
    up = send_upload(client)
    body = create_order(client, up, KEY.format("cookie")).json()
    order_id = body["order"]["id"]
    wait_status(client, order_id, body["accessToken"], {"ready"})
    assert client.get(f"/v1/orders/{order_id}").status_code == 200  # cookie do próprio pedido


def test_wrong_token_and_missing_order_return_same_404(client):
    up = send_upload(client)
    body = create_order(client, up, KEY.format("404")).json()
    order_id = body["order"]["id"]
    wrong = client.get(f"/v1/orders/{order_id}", headers=bearer("token-errado"))
    missing = client.get("/v1/orders/naoexiste", headers=bearer("token-errado"))
    assert wrong.status_code == missing.status_code == 404
    assert wrong.json() == missing.json()


def test_idempotency_same_body_same_order_different_body_409(client):
    up = send_upload(client)
    first = create_order(client, up, KEY.format("idem"), text="a")
    again = create_order(client, up, KEY.format("idem"), text="a")
    assert again.status_code == 200
    assert again.json()["order"]["id"] == first.json()["order"]["id"]
    assert "accessToken" not in again.json()
    other = create_order(client, up, KEY.format("idem"), text="b")
    assert other.status_code == 409


def test_idempotency_key_is_required(client):
    up = send_upload(client)
    r = client.post("/v1/orders", json=order_body(up))
    assert r.status_code == 422


def test_moderation_refuses_before_generation_and_keeps_photo(client, data_dir):
    up = send_upload(client)
    r = create_order(client, up, KEY.format("mod"), text="conteudo com SEXO explicito")
    assert r.status_code == 422
    store = client.app.state.store
    assert store.get_order_by_key(KEY.format("mod")) is None
    ok = create_order(client, up, KEY.format("mod2"), text="camisa amarela")
    assert ok.status_code == 201  # a foto não foi consumida pela recusa


def test_daily_limit_counts_orders_and_returns_429(data_dir):
    with make_client(data_dir, max_daily=2) as client:
        ups = [send_upload(client) for _ in range(3)]
        assert create_order(client, ups[0], KEY.format("d1")).status_code == 201
        assert create_order(client, ups[1], KEY.format("d2")).status_code == 201
        r = create_order(client, ups[2], KEY.format("d3"))
        assert r.status_code == 429
        assert "Tente amanhã" in r.json()["detail"]


def test_queue_limit_of_20_returns_429(client, monkeypatch):
    gate = threading.Event()
    real = engine.generate

    def blocked(req):
        gate.wait(15)
        return real(req)

    monkeypatch.setattr(engine, "generate", blocked)
    try:
        ups = [send_upload(client) for _ in range(22)]
        first = create_order(client, ups[0], KEY.format("q0")).json()
        wait_status(client, first["order"]["id"], first["accessToken"], {"processing"})
        codes = [create_order(client, up, KEY.format(f"q{i}")).status_code for i, up in enumerate(ups[1:], 1)]
        assert codes[:20] == [201] * 20  # vinte na fila, depois do que está em processamento
        assert codes[20] == 429
    finally:
        gate.set()


def test_delete_during_generation_discards_result(client, monkeypatch):
    gate = threading.Event()
    finished = threading.Event()
    real = engine.generate
    original_finish = Store.finish_ready

    def blocked(req):
        gate.wait(15)
        return real(req)

    def spy(self, order_id, **kw):
        saved = original_finish(self, order_id, **kw)
        finished.set()
        return saved

    monkeypatch.setattr(engine, "generate", blocked)
    monkeypatch.setattr(Store, "finish_ready", spy)
    up = send_upload(client)
    body = create_order(client, up, KEY.format("del")).json()
    order_id, token = body["order"]["id"], body["accessToken"]
    wait_status(client, order_id, token, {"processing"})
    assert client.delete(f"/v1/orders/{order_id}", headers=bearer(token)).status_code == 204
    gate.set()
    assert finished.wait(10)
    assert wait_status(client, order_id, token, {"deleted"})["status"] == "deleted"
    assert client.get(f"/v1/orders/{order_id}/result", headers=bearer(token)).status_code == 409
    assert list(client.app.state.store.results_dir.iterdir()) == []


def test_restart_marks_processing_as_failed_without_regenerating(data_dir, monkeypatch):
    gate = threading.Event()
    real = engine.generate
    monkeypatch.setattr(engine, "generate", lambda req: (gate.wait(15), real(req))[1])
    with make_client(data_dir) as first:
        up = send_upload(first)
        body = create_order(first, up, KEY.format("restart")).json()
        order_id, token = body["order"]["id"], body["accessToken"]
        wait_status(first, order_id, token, {"processing"})
    with make_client(data_dir) as second:
        failed = second.get(f"/v1/orders/{order_id}", headers=bearer(token)).json()
        assert failed["status"] == "failed"
        assert failed["failure"] == {"code": "interrupted", "canRetry": True}
        gate.set()
        time.sleep(0.2)
        assert second.get(f"/v1/orders/{order_id}", headers=bearer(token)).json()["status"] == "failed"


def test_generation_error_shows_only_closed_code_and_retry_limit(client, monkeypatch):
    def boom(req):
        raise RuntimeError("erro interno do modelo xyz")

    monkeypatch.setattr(engine, "generate", boom)
    up = send_upload(client)
    body = create_order(client, up, KEY.format("falha")).json()
    order_id, token = body["order"]["id"], body["accessToken"]
    failed = wait_status(client, order_id, token, {"failed"})
    assert failed["failure"] == {"code": "generation_failed", "canRetry": True}
    assert "xyz" not in json.dumps(failed)

    for _ in range(2):
        r = client.post(f"/v1/orders/{order_id}/retry", headers=bearer(token))
        assert r.status_code == 200
        wait_status(client, order_id, token, {"failed"})
    final = client.get(f"/v1/orders/{order_id}", headers=bearer(token)).json()
    assert final["failure"]["canRetry"] is False
    assert client.post(f"/v1/orders/{order_id}/retry", headers=bearer(token)).status_code == 409


def test_expired_order_removes_files(client):
    up = send_upload(client)
    body = create_order(client, up, KEY.format("exp")).json()
    order_id, token = body["order"]["id"], body["accessToken"]
    wait_status(client, order_id, token, {"ready"})
    result_path = client.app.state.store.get_order(order_id)["result_path"]
    db = client.app.state.store.db_path
    past = "2000-01-01T00:00:00.000000+00:00"
    conn = sqlite3.connect(db)
    conn.execute("UPDATE orders SET expires_at = ? WHERE id = ?", (past, order_id))
    conn.commit()
    conn.close()
    wait_status(client, order_id, token, {"expired"})
    assert not Path(result_path).exists()
    assert client.get(f"/v1/orders/{order_id}/result", headers=bearer(token)).status_code == 409


def test_invalid_engine_refuses_to_start(data_dir, monkeypatch):
    monkeypatch.setenv("VIRAL_ENGINE", "outro")
    with pytest.raises(RuntimeError), make_client(data_dir):
        pass


def test_intents_suggest_by_keyword_with_original_text(client):
    r = client.post("/v1/intents", json={"text": "quero um gol comemorando no estádio"})
    assert r.status_code == 200
    suggestions = r.json()
    assert suggestions[0]["experienceSlug"] == "gol-no-estadio"
    assert suggestions[0]["prefilled"] == {"text": "quero um gol comemorando no estádio"}
    assert client.post("/v1/intents", json={"text": "xyz qualquer coisa"}).json() == []


def test_pelada_as_a_football_match_is_allowed():
    from api.moderation import is_blocked

    assert not is_blocked("Quero jogar uma pelada com meus amigos")
    assert is_blocked("uma mulher pelada")
