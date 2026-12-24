import re

import pytest

from harness.contracts import Asset, WorkerRequest, WorkerResponse
from workers.video import app as video


def request(params=None, assets=None, kind="video"):
    if assets is None:
        assets = [
            Asset(role="person", mime="image/png", data=b"png", provenance_id="consent-1"),
            Asset(role="driving_video", mime="video/mp4", data=b"mp4", provenance_id="license-1"),
        ]
    return WorkerRequest(job_id="j1", kind=kind, assets=assets, params=params or {})


def test_defaults_are_animate_480p_20_steps():
    p = video.check_params(request())
    assert (p["mode"], p["resolution"], p["steps"], p["few_step_lora"]) == ("animate", "480p", 20, False)


def test_replace_mode_and_few_steps_are_accepted():
    p = video.check_params(request({"mode": "replace", "steps": 4, "few_step_lora": True, "resolution": "720p"}))
    assert (p["mode"], p["steps"], p["few_step_lora"], p["resolution"]) == ("replace", 4, True, "720p")


@pytest.mark.parametrize(
    "params",
    [{"mode": "swap"}, {"resolution": "1080p"}, {"steps": 0}, {"steps": 51}, {"steps": True},
     {"few_step_lora": "yes"}],
)
def test_invalid_params_are_rejected(params):
    with pytest.raises(ValueError):
        video.check_params(request(params))


def test_missing_driving_video_is_rejected():
    only_person = [Asset(role="person", mime="image/png", data=b"x", provenance_id="c")]
    with pytest.raises(ValueError, match="driving_video"):
        video.check_params(request(assets=only_person))


def test_unsupported_mime_is_rejected():
    bad = [
        Asset(role="person", mime="image/gif", data=b"x", provenance_id="c"),
        Asset(role="driving_video", mime="video/mp4", data=b"x", provenance_id="c"),
    ]
    with pytest.raises(ValueError, match="mime"):
        video.check_params(request(assets=bad))


def test_wrong_kind_is_rejected():
    with pytest.raises(ValueError, match="kind"):
        video.check_params(request(kind="image"))


def test_error_response_is_valid_contract():
    resp = video.error_response(request(), "ValueError: boom", cold=True)
    assert isinstance(resp, WorkerResponse)
    assert resp.status == "error" and resp.error == "ValueError: boom"
    assert resp.cold_start is True and resp.gpu == video.GPU


@pytest.mark.parametrize(
    "revision",
    [video.MODEL_REVISION, video.PROCESS_REVISION, video.LORA_REVISION, video.WAN_COMMIT, video.SAM2_COMMIT],
)
def test_revisions_are_full_hashes(revision):
    assert re.fullmatch(r"[0-9a-f]{40}", revision)


def test_detector_is_not_yolov10():
    assert "yolov10" not in video.DET_PATH.lower()
    assert "yolov10" not in video.YOLOX_URL.lower()
