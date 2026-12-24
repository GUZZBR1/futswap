from harness.contracts import Asset, Timings, WorkerRequest, WorkerResponse
from workers.lipsync.app import AVATAR_FILES, avatar_pronto, cache_key, error_response, validate


def request(roles=("base_video", "speech")):
    assets = [
        Asset(role=r, mime="video/mp4", data=b"x", provenance_id="consent-1") for r in roles
    ]
    return WorkerRequest(job_id="j1", kind="lipsync", assets=assets)


def test_valid_request_passes():
    assert validate(request()) is None


def test_base_video_is_required():
    assert validate(request(roles=("speech",))) == "asset base_video ausente"


def test_speech_is_required():
    assert validate(request(roles=("base_video",))) == "asset speech ausente"


def test_cache_key_is_sha256_of_video():
    assert cache_key(b"abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert cache_key(b"abc") != cache_key(b"abd")


def test_avatar_is_ready_only_with_all_files(tmp_path):
    assert not avatar_pronto(str(tmp_path))
    for nome in AVATAR_FILES[:-1]:
        (tmp_path / nome).write_bytes(b"")
    assert not avatar_pronto(str(tmp_path))
    (tmp_path / AVATAR_FILES[-1]).write_bytes(b"")
    assert avatar_pronto(str(tmp_path))


def test_error_response_is_valid_contract():
    data = error_response(request(), "falhou", cold=False, timings=Timings())
    resp = WorkerResponse(**data)
    assert resp.status == "error"
    assert resp.error == "falhou"
    assert resp.cold_start is False
