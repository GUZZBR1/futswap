"""Valores repetidos entre o site e a API que precisam andar juntos."""

import re
from pathlib import Path
from typing import get_args

from api.main import TERMS_VERSION
from api.schemas import OrderIn


def test_terms_version_matches_the_site():
    source = (Path(__file__).parent.parent / "web/app/compositor.js").read_text()
    assert re.search(r'const TERMOS = "([^"]+)"', source)[1] == TERMS_VERSION


def test_studio_sends_the_consent_the_api_requires():
    value = get_args(OrderIn.model_fields["consent"].annotation)[0]
    assert f'consent: "{value}"' in Path("web/app/compositor.js").read_text()
