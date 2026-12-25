"""Valores repetidos entre o site e a API que precisam andar juntos."""

import re
import re
from pathlib import Path
from typing import get_args

import pytest

from api import catalog
from api.main import TERMS_VERSION
from api.schemas import OrderIn
from harness.contracts import Asset


def test_terms_version_matches_the_site():
    source = (Path(__file__).parent.parent / "web/app/compositor.js").read_text()
    assert re.search(r'const TERMOS = "([^"]+)"', source)[1] == TERMS_VERSION


def test_studio_sends_the_consent_the_api_requires():
    value = get_args(OrderIn.model_fields["consent"].annotation)[0]
    assert f'consent: "{value}"' in Path("web/app/compositor.js").read_text()


def test_every_scene_on_sale_has_a_video_template_and_every_club_a_shirt_and_images():
    config = Path("web/app/config.js").read_text()
    scenes = set(re.findall(r'\{ id: "([a-z-]+)", nome:', config))
    clubs = [c for c, _ in re.findall(r'\["([a-z]+)", "([^"]+)"\]', config.split("export const clubes")[1].split("\n")[0])]
    assert scenes == set(catalog.CLIPS) and set(clubs) == set(catalog.CLUB_SHIRTS)
    for scene in scenes:
        assert catalog.EXPERIENCES[f"video-{scene}"].availability == "available"
        assert Path(f"web/public/videos/{scene}.mp4").is_file(), scene
        for club in clubs:
            assert Path(f"web/public/cenas/{club}/{scene}.jpg").is_file(), (club, scene)
            assert Path(f"web/public/cenas/mini/{club}/{scene}.webp").is_file(), (club, scene)


@pytest.mark.parametrize("club", [None, *catalog.CLUB_SHIRTS])
def test_preview_request_dresses_the_person_with_the_chosen_club(club):
    person = Asset(role="person", mime="image/png", data=b"x", provenance_id="t")
    req = catalog.build_preview_request("j", "video-gol", None, person, club)
    assert "{shirt}" not in req.prompt and len(req.assets) == (2 if club else 1)
    assert len(catalog.build_preview_request("j", "video-arbitro", None, person, club).assets) == 1
    final = catalog.build_request("j", "video-gol", "ignorado", person)
    assert final.params == {"model": "i2v-a14b", "seconds": 5} and "ignorado" not in final.prompt
