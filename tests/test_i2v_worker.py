import shutil
from unittest.mock import MagicMock

import pytest

from harness import run
from harness.contracts import Asset, WorkerRequest
from workers.i2v import app as i2v


def request(seconds=5, assets=True):
    person = Asset(role="person", mime="image/png", data=b"x", provenance_id="c1")
    return WorkerRequest(job_id="j", kind="video", prompt="p", assets=[person] if assets else [],
                         params={"model": "i2v-a14b", "seconds": seconds})


def test_five_seconds_are_81_frames():
    assert i2v.check_params(request())["frames"] == 81


@pytest.mark.parametrize("bad", [request(seconds=6), request(seconds=0), request(assets=False)])
def test_refuses_what_the_model_cannot_do(bad):
    with pytest.raises(ValueError):
        i2v.check_params(bad)


def test_harness_routes_by_model(monkeypatch):
    import modal

    from_name = MagicMock()
    monkeypatch.setattr(modal.Cls, "from_name", from_name)
    run.call_remote("video", {"model": "i2v-a14b"}, {})
    from_name.assert_called_with("viral-i2v", "Worker")
    run.call_remote("video", {"model": "ti2v-5b"}, {})
    from_name.assert_called_with("viral-ti2v", "Worker")


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg indisponível")
def test_output_is_smoothed_to_32_fps(tmp_path):
    from tests.test_video_encode import probe

    out = tmp_path / "v.mp4"
    i2v.encode(b"".join(bytes([n * 9]) * (128 * 128 * 3) for n in range(17)), 128, 128, out)
    assert probe(out)["avg_frame_rate"] == "32/1"
