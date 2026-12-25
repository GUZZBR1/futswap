import threading

import pytest
from fastapi.testclient import TestClient

from api import catalog, engine, library, pedido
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


def test_server_animates_without_the_browser(client, requests_seen):
    wallet = grant(client)
    headers = {"X-Wallet-Token": wallet}
    body = {**order_body(send_upload(client, headers=headers), slug=VIDEO), "autoApprove": True}
    r = client.post("/v1/orders", json=body, headers={**headers, "Idempotency-Key": KEY.format(1)})
    created = r.json()
    done = wait_status(client, created["order"]["id"], created["accessToken"], {"ready", "failed"})
    assert done["status"] == "ready"
    assert [req.kind for req in requests_seen] == ["image", "video"]
    assert balance(client, wallet) == (4, 14)


def test_orders_run_in_parallel(tmp_path, monkeypatch):
    """Os três precisam estar na geração ao mesmo tempo para qualquer um terminar."""
    together, real = threading.Barrier(3, timeout=5), engine.generate
    monkeypatch.setattr(engine, "generate", lambda req: (together.wait(), real(req))[1])
    settings = Settings(tmp_path / "api", max_daily_jobs=50, cookie_secure=False, grant_key=GRANT, workers=3)
    with TestClient(create_app(settings)) as c:
        made = [order(c, grant(c, purchase=f"cs_test_{n}"), n, slug="gol-no-estadio").json() for n in range(3)]
        for m in made:
            assert wait_status(c, m["order"]["id"], m["accessToken"], {"ready", "failed"})["status"] == "ready"


def test_delete_while_generating_returns_the_credit_once(client, monkeypatch):
    inside, gate, real = threading.Event(), threading.Event(), engine.generate
    monkeypatch.setattr(engine, "generate", lambda req: (inside.set(), gate.wait(15), real(req))[2])
    wallet = grant(client, credits=1)
    made = order(client, wallet, 1, slug="gol-no-estadio").json()
    assert inside.wait(10) and balance(client, wallet)[0] == 0
    client.delete(f"/v1/orders/{made['order']['id']}", headers=bearer(made["accessToken"]))
    assert balance(client, wallet)[0] == 1
    client.app.state.store.finish_failed(made["order"]["id"], report="{}")  # falha que chega depois não paga de novo
    gate.set()
    assert balance(client, wallet)[0] == 1


def test_lost_response_recovers_the_same_order(client):
    headers = {"X-Wallet-Token": grant(client), "Idempotency-Key": KEY.format("perdida")}
    body = order_body(send_upload(client, headers=headers), slug="gol-no-estadio")
    first, again = (client.post("/v1/orders", json=body, headers=headers) for _ in range(2))
    assert (first.status_code, again.status_code) == (201, 200)
    assert again.json()["accessToken"] == first.json()["accessToken"]


def test_refused_photo_explains_and_cannot_be_retried(client, monkeypatch):
    monkeypatch.setattr(engine, "generate", lambda req: fail(req).model_copy(update={"error": "recusado:menor"}))
    wallet = grant(client)
    made = order(client, wallet, 1).json()
    done = wait_status(client, made["order"]["id"], made["accessToken"], {"failed"})
    assert done["failure"] == {"code": "photo_minor", "canRetry": False}
    assert balance(client, wallet) == (5, 15)


def test_refused_text_is_not_charged(client, monkeypatch):
    def refuse(scene, text):
        raise pedido.Recusado

    monkeypatch.setattr(pedido, "reescreve", refuse)
    wallet = grant(client)
    assert order(client, wallet, 1).status_code == 422
    assert balance(client, wallet) == (5, 15)


@pytest.mark.parametrize("slug", ["gol-no-estadio", VIDEO])  # crédito e prévia
def test_failure_after_chargeback_does_not_give_the_credit_back(client, monkeypatch, slug):
    inside, gate = threading.Event(), threading.Event()
    monkeypatch.setattr(engine, "generate", lambda req: (inside.set(), gate.wait(15), fail(req))[2])
    wallet = grant(client)
    made = order(client, wallet, 1, slug=slug).json()
    assert inside.wait(10)
    revoke = {"purchaseId": "cs_test_compra_1"}
    assert client.post("/v1/wallets/revoke", json=revoke, headers={"X-Grant-Key": GRANT}).status_code == 204
    gate.set()
    wait_status(client, made["order"]["id"], made["accessToken"], {"failed"})
    assert balance(client, wallet) == (0, 0)
