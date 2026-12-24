from harness.contracts import Asset, Timings, WorkerRequest, WorkerResponse
from workers.audio.app import MAX_PROMPT_CHARS, error_response, validate


def request(prompt="Olá, bem-vindo ao jogo.", roles=("voice",)):
    assets = [
        Asset(role=r, mime="audio/wav", data=b"RIFF", provenance_id="consent-1") for r in roles
    ]
    return WorkerRequest(job_id="j1", kind="audio", prompt=prompt, assets=assets)


def test_valid_request_passes():
    assert validate(request()) is None


def test_empty_prompt_is_rejected():
    assert validate(request(prompt="   ")) == "prompt vazio"


def test_prompt_limit_is_300_chars():
    assert validate(request(prompt="a" * MAX_PROMPT_CHARS)) is None
    assert validate(request(prompt="a" * (MAX_PROMPT_CHARS + 1))) is not None


def test_voice_asset_is_required():
    assert validate(request(roles=())) == "asset voice ausente"


def test_error_response_is_valid_contract():
    data = error_response(request(), "falhou", cold=True, timings=Timings(load_s=2.0))
    resp = WorkerResponse(**data)
    assert resp.status == "error"
    assert resp.error == "falhou"
    assert resp.cold_start is True
    assert resp.timings.load_s == 2.0
