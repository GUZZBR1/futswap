import json
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from api import library
from api.main import Settings, create_app
from harness import library as cli
from harness.contracts import Timings, WorkerResponse
from workers.ti2v.app import check_params

CLIP = "cida-raiva-do-juiz"


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("VIRAL_LIBRARY_DIR", str(tmp_path / "lib"))


@pytest.fixture
def calls(monkeypatch, tmp_path):
    """Worker falso que devolve um MP4 de verdade, para a capa e a prévia passarem pelo ffmpeg."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg indisponível")
    sample = tmp_path / "sample.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=704x1280:rate=24",
                    "-t", "1", "-pix_fmt", "yuv420p", str(sample)], check=True)
    seen = []

    def fake(kind, params, payload):
        seen.append(payload)
        return WorkerResponse(job_id=payload["job_id"], status="ok", model_id="x", model_revision="x", gpu="none",
                              cold_start=False, timings=Timings(), mime="video/mp4", data=sample.read_bytes()).model_dump()

    monkeypatch.setattr(cli, "call_remote", fake)
    return seen


def make_published():
    assert cli.main(["animate", CLIP, "--execute"]) == 0
    assert cli.main(["publish", CLIP]) == 0


def test_templates_point_to_known_personas_and_reactions():
    assert len(library.TEMPLATES) == 24
    for clip_id, (persona, reaction) in library.TEMPLATES.items():
        assert clip_id == f"{persona}-{reaction}"
        assert persona in library.PERSONAS and reaction in library.REACTIONS


def test_site_catalog_is_up_to_date():
    """Se falhar: python -m harness.library export"""
    assert json.loads(cli.WEB_CATALOG.read_text(encoding="utf-8")) == library.catalog()


def test_nothing_is_spent_without_execute(calls):
    assert cli.main([]) == 0 and cli.main(["animate"]) == 0
    assert calls == []


def test_the_video_worker_accepts_the_request(calls):
    make_published()
    from harness.contracts import WorkerRequest

    assert check_params(WorkerRequest.model_validate(calls[0])) == {"frames": 73, "person": None}
    with pytest.raises(ValueError):
        check_params(WorkerRequest.model_validate({**calls[0], "params": {"seconds": 11}}))


def test_publish_needs_a_video(calls):
    with pytest.raises(SystemExit):
        cli.main(["publish", CLIP])


def test_preview_is_public_but_the_full_clip_needs_a_purchase(calls, tmp_path):
    make_published()
    settings = Settings(tmp_path / "api", max_daily_jobs=5, cookie_secure=False, grant_key="k")
    with TestClient(create_app(settings)) as client:
        clips = client.get("/v1/library").json()
        assert len(clips) == 24 and [c["id"] for c in clips if c["ready"]] == [CLIP]
        assert client.get(f"/v1/library/{CLIP}/preview").status_code == 200
        assert client.get(f"/v1/library/{CLIP}/poster").status_code == 200
        assert client.get("/v1/library/bia-gol/preview").status_code == 404
        assert client.get(f"/v1/library/{CLIP}/video").status_code == 402
        token = client.post("/v1/wallets", json={"purchaseId": "cs_test_123456", "credits": 5},
                            headers={"X-Grant-Key": "k"}).json()["walletToken"]
        assert client.get(f"/v1/library/{CLIP}/video", headers={"X-Wallet-Token": token}).status_code == 200


def test_hf_goes_from_text_to_review_and_stops_on_quota(monkeypatch):
    sent = []

    def fake(prompt, seed=42, use_account=False):
        if sent:
            raise RuntimeError("quota")
        sent.append((prompt, use_account))
        return b"mp4"

    monkeypatch.setattr(cli.hf_space, "text_to_video", fake)
    assert cli.main(["animate", "--engine", "hf", "tonho-gol"]) == 0 and sent == []  # sem --execute
    assert cli.main(["animate", "--engine", "hf", "--execute"]) == 1
    assert sent[0][1] is False  # o token só vai com --conta
    assert cli.step_of(library.load(), next(iter(library.load()))) == "revisar e publicar"
