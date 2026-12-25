"""Falhas depois da geração, dono da foto, idempotência por carteira e simulação."""

import pytest

from api import engine
from api.main import Settings, create_app
from api.store import MAX_PENDING_UPLOADS, MAX_WALLET_IN_FLIGHT, Store, later, now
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
    body = {"experienceSlug": "gol-no-estadio", "inputs": {}, "uploadId": upload, "acceptedTermsVersion": "2026-12-24", "consent": "photo_is_mine_adult"}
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


def test_reads_do_not_wait_for_a_writer(tmp_path):
    store = Store(tmp_path)
    store.init()
    store.grant_wallet("w", "cs_test_leitura", 1)
    with store.tx():
        assert store.get_wallet("w")["credits"] == 1


def test_wallet_keeps_only_the_latest_unused_uploads(tmp_path):
    store = Store(tmp_path)
    store.init()
    ids = [store.add_upload(b"x", mime="image/png", ext=".png", width=1, height=1, wallet_id="w")
           for _ in range(MAX_PENDING_UPLOADS + 2)]
    assert [store.get_upload(i) is not None for i in ids] == [False, False] + [True] * MAX_PENDING_UPLOADS
    assert len(list(store.uploads_dir.iterdir())) == MAX_PENDING_UPLOADS


def test_one_wallet_cannot_fill_the_queue(tmp_path):
    store = Store(tmp_path)
    store.init()
    for wallet in ("a", "b"):
        store.grant_wallet(wallet, f"cs_test_{wallet}", 10)

    def order(wallet, n):
        upload = store.add_upload(b"x", mime="image/png", ext=".png", width=1, height=1, wallet_id=wallet)
        t = now()
        return store.create_order({
            "id": f"{wallet}{n}", "idempotency_key": f"{wallet}{n}", "request_hash": "h", "experience_slug": "s",
            "status": "queued", "inputs_text": None, "upload_id": upload, "terms_version": "v", "accepted_at": t,
            "photo_sha256": "s", "token_hash": "t", "created_at": t, "updated_at": t, "expires_at": later(t),
            "wallet_id": wallet, "stage": "final", "photo": 1,
        }, day=t[:10], max_daily=100)

    assert [order("a", n) for n in range(MAX_WALLET_IN_FLIGHT + 1)][-1] == "wallet_busy"
    assert order("b", 0) is None
