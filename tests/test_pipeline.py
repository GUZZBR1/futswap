import json

import pytest

from harness.contracts import Asset, Timings, WorkerRequest, WorkerResponse
from harness.pipeline import best_take, crop_box


def test_crop_box_keeps_face_inside_requested_aspect():
    left, top, width, height = crop_box(1200, 1600, 9 / 16, (700, 400, 200, 260))
    assert (width, height) == (900, 1600)
    assert left <= 700 and left + width >= 900
    assert top == 0


def test_crop_box_refuses_to_cut_the_face():
    with pytest.raises(ValueError):
        crop_box(1600, 900, 9 / 16, (100, 100, 700, 700))


def test_best_take_ignores_takes_without_face():
    takes = [
        {"identity": {"median": 0.4}},
        {"identity": {"median": None}},
        {"status": "error"},
        {"identity": {"median": 0.6}},
    ]
    assert best_take(takes) is takes[3]
    assert best_take([{"status": "error"}]) is None


def _run(tmp_path, monkeypatch, *extra):
    from harness import pipeline

    def prepared(_photo, _driving, out):
        out.write_bytes(b"png")
        return {}

    monkeypatch.setattr(pipeline, "prepare_photo", prepared)
    photo = tmp_path / "foto.png"
    photo.write_bytes(b"png")
    return pipeline, ["--slug", "reacao-irritada", "--foto", str(photo), "--provenance", "teste",
                      "--out", str(tmp_path / "out"), *extra]


def test_refused_photo_stops_before_the_gpu(tmp_path, monkeypatch):
    pipeline, args = _run(tmp_path, monkeypatch, "--execute")

    def refuse(*_):
        raise ValueError("sem rosto")

    monkeypatch.setattr(pipeline, "prepare_photo", refuse)
    monkeypatch.setattr(pipeline, "call_remote", lambda *_: pytest.fail("não pode chamar a GPU"))
    assert pipeline.main(args) == 1


def test_failed_take_is_reported_and_returns_error(tmp_path, monkeypatch):
    pipeline, args = _run(tmp_path, monkeypatch, "--execute")
    monkeypatch.setattr(pipeline, "build_request", lambda job_id, *_: WorkerRequest(
        job_id=job_id, kind="video", prompt="p", params={},
        assets=[Asset(role="person", mime="image/png", data=b"x", provenance_id="t")],
    ))
    monkeypatch.setattr(pipeline, "call_remote", lambda kind, params, payload: WorkerResponse(
        job_id=payload["job_id"], status="error", model_id="x", model_revision="x", gpu="none",
        cold_start=False, timings=Timings(), error="falhou",
    ).model_dump())
    assert pipeline.main(args) == 1
    report = json.loads(next((tmp_path / "out").glob("*/report.json")).read_text())
    assert report["takes"][0]["status"] == "error" and "chosen" not in report
