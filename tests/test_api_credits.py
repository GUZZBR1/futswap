import threading

import pytest
from fastapi.testclient import TestClient

from api import catalog, engine, library
from api.main import Settings, create_app
from harness.contracts import Timings, WorkerResponse
from tests.test_api_orders import KEY, bearer, order_body, send_upload, wait_status

GRANT = "segredo-de-teste"
VIDEO = "reacao-irritada"


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog.TEMPLATES[VIDEO].experience, "availability", "available")
    settings = Settings(tmp_path / "api", max_daily_jobs=50, cookie_secure=False, grant_key=GRANT)
    with TestClient(create_app(settings)) as c:
        yield c


@pytest.fixture
def requests_seen(monkeypatch):
    seen, real = [], engine.generate
    monkeypatch.setattr(engine, "generate", lambda req: (seen.append(req), real(req))[1])
    return seen


def grant(client, credits=5, purchase="cs_test_compra_1"):
    r = client.post("/v1/wallets", json={"purchaseId": purchase, "credits": credits}, headers={"X-Grant-Key": GRANT})
    assert r.status_code == 201, r.text
    return r.json()["walletToken"]


def balance(client, wallet):
    body = client.get("/v1/wallets/me", headers={"X-Wallet-Token": wallet}).json()
    return body["credits"], body["previewsLeft"]


def order(client, wallet, key, slug=VIDEO):
    headers = {"Idempotency-Key": KEY.format(key), "X-Wallet-Token": wallet}
    # a foto entra pela mesma carteira; com token inválido o envio é recusado, então usa uma sem saldo
    valid = client.get("/v1/wallets/me", headers={"X-Wallet-Token": wallet}).status_code == 200
    uploader = {"X-Wallet-Token": wallet if valid else grant(client, credits=0, purchase="cs_test_envio")}
    return client.post("/v1/orders", json=order_body(send_upload(client, headers=uploader), slug=slug), headers=headers)


def fail(req):
    return WorkerResponse(job_id=req.job_id, status="error", model_id="x", model_revision="x", gpu="none",
                          cold_start=False, timings=Timings(), error="falhou")


def test_grant_needs_the_key_and_is_idempotent(client):
    body = {"purchaseId": "cs_test_compra_1", "credits": 5}
    assert client.post("/v1/wallets", json=body).status_code == 403
    assert grant(client) == grant(client)
    assert balance(client, grant(client)) == (5, 15)


def test_upload_needs_a_wallet(client):
    files = {"file": ("foto.png", b"x", "image/png")}
    assert client.post("/v1/uploads", files=files).status_code == 402


def test_order_without_wallet_is_refused(client):
    assert order(client, "", "sem").status_code == 402
    assert order(client, "token-inventado", "falso").status_code == 402


def test_photo_costs_one_credit_and_pack_runs_out(client):
    wallet = grant(client, credits=2)
    for key in ("a", "b"):
        assert order(client, wallet, key, slug="gol-no-estadio").status_code == 201
    assert order(client, wallet, "c", slug="gol-no-estadio").status_code == 402
    assert balance(client, wallet)[0] == 0


def test_video_only_animates_the_approved_image(client, requests_seen):
    wallet = grant(client)
    body = order(client, wallet, "video").json()
    order_id, token = body["order"]["id"], body["accessToken"]

    waiting = wait_status(client, order_id, token, {"preview_ready", "failed"})
    assert waiting["status"] == "preview_ready" and waiting["previewsRemaining"] == 2
    assert [r.kind for r in requests_seen] == ["image"]
    assert balance(client, wallet) == (5, 14)  # a prévia não gasta crédito
    preview = client.get(waiting["previewUrl"], headers=bearer(token)).content

    assert client.post(f"/v1/orders/{order_id}/approve", headers=bearer(token)).status_code == 200
    assert wait_status(client, order_id, token, {"ready", "failed"})["status"] == "ready"
    assert requests_seen[1].kind == "video" and requests_seen[1].assets[0].data == preview
    assert requests_seen[1].params["steps"] == 8 and requests_seen[1].params["resolution"] == "720p"
    assert balance(client, wallet) == (4, 14)
    assert client.post(f"/v1/orders/{order_id}/approve", headers=bearer(token)).status_code == 409
    assert balance(client, wallet) == (4, 14)


def test_previews_are_limited_per_order(client):
    wallet = grant(client)
    body = order(client, wallet, "previas").json()
    order_id, token = body["order"]["id"], body["accessToken"]
    url = f"/v1/orders/{order_id}/preview"
    for _ in range(2):
        wait_status(client, order_id, token, {"preview_ready"})
        assert client.post(url, headers=bearer(token)).status_code == 200
    wait_status(client, order_id, token, {"preview_ready"})
    assert client.post(url, headers=bearer(token)).status_code == 409
    assert balance(client, wallet) == (5, 12)


def test_failed_animation_returns_the_credit_and_retry_charges_again(client, monkeypatch):
    wallet = grant(client)
    body = order(client, wallet, "falha").json()
    order_id, token = body["order"]["id"], body["accessToken"]
    wait_status(client, order_id, token, {"preview_ready"})
    real = engine.generate
    monkeypatch.setattr(engine, "generate", fail)
    client.post(f"/v1/orders/{order_id}/approve", headers=bearer(token))
    assert wait_status(client, order_id, token, {"failed"})["failure"]["canRetry"] is True
    assert balance(client, wallet) == (5, 14)
    monkeypatch.setattr(engine, "generate", real)
    assert client.post(f"/v1/orders/{order_id}/retry", headers=bearer(token)).status_code == 200
    wait_status(client, order_id, token, {"ready"})
    assert balance(client, wallet) == (4, 14)


def test_failed_preview_returns_the_allowance(client, monkeypatch):
    monkeypatch.setattr(engine, "generate", fail)
    wallet = grant(client)
    body = order(client, wallet, "previa-falha").json()
    wait_status(client, body["order"]["id"], body["accessToken"], {"failed"})
    assert balance(client, wallet) == (5, 15)


def test_single_purchase_only_unlocks_its_own_reaction(client, monkeypatch, tmp_path):
    clip = tmp_path / "clipe.mp4"
    clip.write_bytes(b"video")
    monkeypatch.setattr(library, "published_file", lambda clip_id, kind: clip)
    body = {"purchaseId": "cs_test_reacao_1", "credits": 0, "clips": ["tonho-gol"]}
    key = {"X-Grant-Key": GRANT}
    single = client.post("/v1/wallets", json=body, headers=key).json()
    everything = {"X-Wallet-Token": grant(client)}
    mine = {"X-Wallet-Token": single["walletToken"]}

    assert client.get("/v1/wallets/me", headers=mine).json()["clips"] == ["tonho-gol"]
    assert "clips" not in client.get("/v1/wallets/me", headers=everything).json()
    assert client.get("/v1/library/tonho-gol/video", headers=mine).status_code == 200
    assert client.get("/v1/library/bia-gol/video", headers=mine).status_code == 402
    assert client.get("/v1/library/bia-gol/video", headers=everything).status_code == 200
    assert order(client, single["walletToken"], 1).status_code == 402  # reação não dá crédito
    assert client.post("/v1/wallets", json={**body, "clips": ["nao-existe"]}, headers=key).status_code == 422


def test_interrupted_or_deleted_preview_returns_the_allowance(client, monkeypatch):
    gate, real = threading.Event(), engine.generate
    monkeypatch.setattr(engine, "generate", lambda req: (gate.wait(15), real(req))[1])
    wallet = grant(client)
    first = order(client, wallet, "previa-interrompida").json()
    wait_status(client, first["order"]["id"], first["accessToken"], {"processing"})
    queued = order(client, wallet, "previa-na-fila").json()
    assert balance(client, wallet) == (5, 13)

    client.delete(f"/v1/orders/{queued['order']['id']}", headers=bearer(queued["accessToken"]))
    assert balance(client, wallet) == (5, 14)
    client.app.state.store.interrupt_processing("reinício")  # o que a API faz ao subir de novo
    assert balance(client, wallet) == (5, 15)
    gate.set()


def test_sales_counts_only_one_time_library_access(client):
    key = {"X-Grant-Key": GRANT}
    for purchase, clips, credits in (
        ("cs_test_vitalicio", None, 0), ("cs_live_vitalicio", None, 0), ("cs_test_avulsa", ["tonho-gol"], 0),
        ("cs_test_cenas", None, 2), ("sub_passe", None, 0), ("sim_local", None, 0),
    ):
        body = {"purchaseId": purchase, "credits": credits, "clips": clips}
        assert client.post("/v1/wallets", json=body, headers=key).status_code == 201
    assert client.get("/v1/sales").json() == {"live": 1, "test": 1}
    client.post("/v1/wallets/revoke", json={"purchaseId": "cs_live_vitalicio"}, headers=key)
    assert client.get("/v1/sales").json() == {"live": 0, "test": 1}
