import json
from pathlib import Path

import pytest

import harness.run as run_mod
from harness.contracts import Timings, WorkerResponse
from harness.run import build_parser, estimate_cost, load_prices, main, parse_param

PNG = b"\x89PNGfake"


@pytest.fixture
def photo(tmp_path: Path) -> Path:
    path = tmp_path / "foto.png"
    path.write_bytes(PNG)
    return path


def ok_response(**overrides) -> dict:
    base = dict(
        job_id="ignorado", status="ok", model_id="black-forest-labs/FLUX.2-klein-4B",
        model_revision="e7b7dc27f91deacad38e78976d1f2b499d76a294", gpu="L40S", cold_start=True,
        timings=Timings(load_s=10.0, preprocess_s=0.1, inference_s=2.0, postprocess_s=0.4),
        peak_vram_gb=12.5, mime="image/png", data=b"\x89PNGout",
    )
    base.update(overrides)
    return WorkerResponse(**base).model_dump()


def test_simulation_prints_request_without_bytes(photo, tmp_path, monkeypatch, capsys):
    def boom(*args):
        raise AssertionError("não deve chamar o worker sem --execute")

    monkeypatch.setattr(run_mod, "call_remote", boom)
    rc = main(["--kind", "image", "--prompt", "estádio", "--asset", f"person={photo}:consent-1",
               "--param", "model=qwen-2511", "--out", str(tmp_path / "out")])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["params"] == {"model": "qwen-2511"}
    assert out["assets"][0]["bytes"] == len(PNG)
    assert "data" not in out["assets"][0]
    assert out["assets"][0]["provenance_id"] == "consent-1"
    assert not (tmp_path / "out").exists()


def test_execute_writes_output_and_report(photo, tmp_path, monkeypatch):
    calls = []

    def fake(kind, params, payload):
        calls.append((kind, params, payload["assets"][0]["data"]))
        return ok_response()

    monkeypatch.setattr(run_mod, "call_remote", fake)
    rc = main(["--kind", "image", "--asset", f"person={photo}:consent-1", "--param", "model=klein-4b",
               "--seed", "7", "--out", str(tmp_path / "out"), "--execute"])
    assert rc == 0
    assert calls == [("image", {"model": "klein-4b"}, PNG)]
    (job_dir,) = (tmp_path / "out").iterdir()
    assert (job_dir / "output.png").read_bytes() == b"\x89PNGout"
    report = json.loads((job_dir / "report.json").read_text())
    assert report["status"] == "ok"
    assert report["output_file"] == "output.png"
    assert report["seed"] == 7
    assert report["provenance_ids"] == ["consent-1"]
    assert report["ai_generated"] is True
    assert report["estimated_cost_usd"] == pytest.approx(12.5 * 0.000553)


def test_worker_error_writes_report_without_output(photo, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(run_mod, "call_remote", lambda *a: ok_response(
        status="error", mime=None, data=None, error="CUDA out of memory", peak_vram_gb=None))
    rc = main(["--kind", "image", "--asset", f"person={photo}:consent-1", "--out", str(tmp_path / "out"), "--execute"])
    assert rc == 1
    (job_dir,) = (tmp_path / "out").iterdir()
    assert not (job_dir / "output.png").exists()
    report = json.loads((job_dir / "report.json").read_text())
    assert report["status"] == "error"
    assert report["error"] == "CUDA out of memory"
    assert "CUDA out of memory" in capsys.readouterr().err


def test_unknown_gpu_has_no_cost(tmp_path, monkeypatch):
    monkeypatch.setattr(run_mod, "call_remote", lambda *a: ok_response(gpu="TPU-v5"))
    main(["--kind", "image", "--out", str(tmp_path / "out"), "--execute"])
    (job_dir,) = (tmp_path / "out").iterdir()
    report = json.loads((job_dir / "report.json").read_text())
    assert report["estimated_cost_usd"] is None


def test_cost_is_sum_of_measured_times_times_price():
    timings = Timings(load_s=1.0, preprocess_s=0.5, inference_s=2.0, postprocess_s=0.5)
    assert estimate_cost(timings, "L40S", {"L40S": 0.5}) == pytest.approx(2.0)
    assert estimate_cost(timings, "L4", {"L40S": 0.5}) is None


def test_pricing_file_has_the_gpus_used():
    prices = load_prices()
    assert prices["L40S"] == pytest.approx(0.000553)
    assert prices["RTX-PRO-6000"] == pytest.approx(0.000942)


def test_param_values_are_json_when_possible():
    assert parse_param("steps=4") == ("steps", 4)
    assert parse_param("model=klein-4b") == ("model", "klein-4b")
    with pytest.raises(Exception):
        parse_param("semIgual")


def test_asset_requires_provenance(photo):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--kind", "image", "--asset", f"person={photo}"])


def test_asset_role_must_be_known(photo):
    with pytest.raises(SystemExit):
        build_parser().parse_args(["--kind", "image", "--asset", f"carro={photo}:c1"])


def test_each_image_model_runs_on_its_own_gpu(monkeypatch):
    from unittest.mock import MagicMock

    import modal

    cls = MagicMock()
    monkeypatch.setattr(modal.Cls, "from_name", lambda app, name: cls)
    run_mod.call_remote("image", {}, {})  # o padrão é o Qwen, que segura melhor o rosto
    cls.with_options.assert_called_with(gpu="RTX-PRO-6000")
    run_mod.call_remote("image", {"model": "klein-4b"}, {})
    cls.with_options.assert_called_with(gpu="A10")
