"""Valores repetidos entre o site e a API que precisam andar juntos."""

import re
from pathlib import Path

from api.main import TERMS_VERSION


def test_terms_version_matches_the_site():
    source = (Path(__file__).parent.parent / "web/app/compositor.js").read_text()
    assert re.search(r'const TERMOS = "([^"]+)"', source)[1] == TERMS_VERSION
