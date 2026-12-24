import pytest

from api import catalog, engine
from harness.contracts import Asset
from harness.gpus import IMAGE_GPUS
from workers.video.app import MODES, RESOLUTIONS, check_params

PERSON = Asset(role="person", mime="image/jpeg", data=b"foto", provenance_id="pedido")
VIDEO = "comemoracao-em-video"


def test_available_templates_have_their_files():
    for t in catalog.TEMPLATES.values():
        if t.experience.availability == "available":
            assert all(a.file.is_file() for a in t.assets()), t.experience.slug


def test_specs_use_values_the_workers_accept():
    for t in catalog.TEMPLATES.values():
        if isinstance(t.spec, catalog.ImageSpec):
            assert t.experience.type == "image"
            assert t.spec.model in IMAGE_GPUS
            assert t.spec.width % 32 == 0 and t.spec.height % 32 == 0
        elif isinstance(t.spec, catalog.ClipSpec):
            assert t.experience.type == "video" and 1 <= t.spec.seconds <= 10
            assert t.spec.preview.width % 32 == 0 and t.spec.preview.height % 32 == 0
        else:
            assert t.experience.type == "video"
            assert t.spec.mode in MODES and t.spec.resolution in RESOLUTIONS


def test_image_request_sends_person_before_template_references(monkeypatch, tmp_path):
    (tmp_path / "estadio.png").write_bytes(b"cenario")
    monkeypatch.setattr(catalog, "ASSETS_DIR", tmp_path)
    base = catalog.TEMPLATES["gol-no-estadio"]
    spec = catalog.ImageSpec(
        "p", model="qwen-2511",
        reference_assets=(catalog.ReferenceAsset("scene", "estadio.png", "lic-1"),),
    )
    monkeypatch.setitem(catalog.TEMPLATES, "multi", catalog.Template(base.experience, spec, frozenset()))

    req = catalog.build_request("j1", "multi", "camisa amarela", PERSON)

    assert req.kind == "image"
    assert [a.role for a in req.assets] == ["person", "scene"]
    assert req.assets[1].mime == "image/png" and req.assets[1].provenance_id == "lic-1"
    assert req.params == {"model": "qwen-2511", "width": 832, "height": 1024}
    assert req.prompt.endswith("Detalhes do pedido: camisa amarela")


def test_video_request_is_accepted_by_the_video_worker(monkeypatch, tmp_path):
    (tmp_path / VIDEO).mkdir()
    (tmp_path / VIDEO / "driving.mp4").write_bytes(b"video")
    monkeypatch.setattr(catalog, "ASSETS_DIR", tmp_path)

    req = catalog.build_request("j2", VIDEO, None, PERSON)

    assert req.kind == "video"
    params = check_params(req)
    assert params["driving"].data == b"video" and params["person"].data == b"foto"
    assert (params["mode"], params["resolution"], params["steps"], params["few_step_lora"]) == (
        "animate", "720p", 8, True,
    )
    resp = engine._fake(req)
    assert resp.mime == "video/mp4" and resp.width and resp.height


def test_missing_driving_video_fails(monkeypatch, tmp_path):
    monkeypatch.setattr(catalog, "ASSETS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        catalog.build_request("j3", VIDEO, None, PERSON)


def test_scene_prompts_do_not_name_what_must_not_be_drawn():
    for prompt in catalog.CENAS.values():
        assert not {"logo", "crest", "lettering", "beard"} & set(prompt.lower().replace(",", " ").split())


def test_video_prompt_ignores_the_order_text_so_it_stays_cached():
    person = catalog.Asset(role="person", mime="image/png", data=b"x", provenance_id="p")
    req = catalog.build_request("j", "reacao-irritada", "de boné", person)
    assert req.prompt == catalog.TEMPLATES["reacao-irritada"].spec.prompt
