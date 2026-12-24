"""Falhas depois da geração, dono da foto, idempotência por carteira e simulação."""

import pytest

from api import engine
from api.main import Settings, create_app
from fastapi.testclient import TestClient
from harness.contracts import Timings, WorkerResponse
from tests.test_api_orders import create_order, make_client, send_upload, wait_status

GRANT = {"X-Grant-Key": "segredo"}


@pytest.fixture
def paid(tmp_path):
    settings = Settings(tmp_path / "api", max_daily_jobs=50, cookie_secure=False, grant_key="segredo")
    with TestClient(create_app(settings)) as c:
        yield c


def wallet(client, purchase):
    body = client.post("/v1/wallets", json={"purchaseId": purchase, "credits": 2}, headers=GRANT).json()
    return {"X-Wallet-Token": body["walletToken"]}


def order(client, upload, key, who):
    body = {"experienceSlug": "gol-no-estadio", "inputs": {}, "uploadId": upload, "acceptedTermsVersion": "2026-12-23"}
    return client.post("/v1/orders", json=body, headers={"Idempotency-Key": key, **who})


def test_broken_result_fails_the_order_and_refunds(paid, monkeypatch):
    monkeypatch.setattr(engine, "generate", lambda req: WorkerResponse(
        job_id=req.job_id, status="ok", model_id="x", model_revision="x", gpu="none", cold_start=False,
        timings=Timings(), mime="image/png", data=b"not-a-png",
    ))
    me = wallet(paid, "cs_quebrado_1")
    made = order(paid, send_upload(paid, headers=me), "k-quebrado", me).json()
    assert wait_status(paid, made["order"]["id"], made["accessToken"], ["failed", "ready"])["status"] == "failed"
    assert paid.get("/v1/wallets/me", headers=me).json()["credits"] == 2


def test_photo_and_idempotency_key_belong_to_one_wallet(paid):
    ana, bia = wallet(paid, "cs_dona_ana"), wallet(paid, "cs_dona_bia")
    upload = send_upload(paid, headers=ana)
    assert order(paid, upload, "k-ana", bia).status_code == 422
    assert order(paid, upload, "k-ana", ana).status_code == 201
    assert order(paid, upload, "k-ana", ana).status_code == 200
    assert order(paid, upload, "k-ana", bia).status_code == 409


def test_missing_result_file_is_404(tmp_path):
    with make_client(tmp_path / "api") as c:
        made = create_order(c, send_upload(c), "k-arquivo").json()
        oid, token = made["order"]["id"], made["accessToken"]
        wait_status(c, oid, token, ["ready"])
        for f in (tmp_path / "api" / "results").iterdir():
            f.unlink()
        assert c.get(f"/v1/orders/{oid}/result", headers={"Authorization": f"Bearer {token}"}).status_code == 404


def test_fake_video_is_a_real_mp4():
    assert engine.FAKE_VIDEO.read_bytes()[4:8] == b"ftyp"
