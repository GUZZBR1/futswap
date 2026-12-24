import pytest
from pydantic import ValidationError

from harness.contracts import Asset, Report, Timings, WorkerResponse, cost_per_approved


def report(cost, approved):
    return Report(
        job_id="j", kind="image", status="ok", model_id="m", model_revision="r", gpu="L4",
        seed=0, cold_start=False, timings=Timings(), wall_s=1, peak_vram_gb=None,
        estimated_cost_usd=cost, provenance_ids=[], approved=approved,
    )


def test_failed_attempts_count_in_cost():
    assert cost_per_approved([report(0.01, True), report(0.03, False)]) == pytest.approx(0.04)


def test_cost_is_unknown_without_approval_or_price():
    assert cost_per_approved([report(0.01, False)]) is None
    assert cost_per_approved([report(0.01, True), report(None, False)]) is None


def test_asset_requires_provenance():
    with pytest.raises(ValidationError):
        Asset(role="person", mime="image/png", data=b"x", provenance_id="")


def test_ok_response_requires_data():
    with pytest.raises(ValidationError):
        WorkerResponse(job_id="j", status="ok", model_id="m", model_revision="r", gpu="L4",
                       cold_start=True, timings=Timings())
