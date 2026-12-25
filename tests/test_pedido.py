import io
import json

import pytest

from api import catalog, pedido
from harness.contracts import Asset

PERSON = Asset(role="person", mime="image/png", data=b"x", provenance_id="t")


def _responde(monkeypatch, saida):
    chamadas = []

    def urlopen(req, timeout):
        chamadas.append(req)
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": json.dumps(saida)}}]}).encode())

    pedido._chama.cache_clear()
    monkeypatch.setenv("GROQ_API_KEY", "chave")
    monkeypatch.setattr(pedido.urllib.request, "urlopen", urlopen)
    return chamadas


def test_uma_chamada_por_pedido_e_nenhuma_sem_texto(monkeypatch):
    chamadas = _responde(monkeypatch, {"allowed": True, "image": "Heavy rain.", "motion": "Jumps in the rain."})
    assert pedido.reescreve("cena", None) is None
    assert pedido.reescreve("cena", "na chuva") == pedido.reescreve("cena", "na chuva")
    assert len(chamadas) == 1


@pytest.mark.parametrize("saida", [
    {"allowed": False, "image": "", "motion": ""},
    {"allowed": True, "image": "Nazista flag.", "motion": "Waves."},
])
def test_pedido_improprio_e_recusado(monkeypatch, saida):
    _responde(monkeypatch, saida)
    with pytest.raises(pedido.Recusado):
        pedido.reescreve("cena", "x")


@pytest.mark.parametrize("saida", [{}, {"image": "Rain."}, {"allowed": "sim"}])
def test_sem_conferir_nao_passa(monkeypatch, saida):
    _responde(monkeypatch, saida)
    with pytest.raises(pedido.Indisponivel):
        pedido.reescreve("cena", "outro texto")


def test_sem_chave_so_a_simulacao_aceita_texto(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("VIRAL_ENGINE", "fake")
    assert pedido.reescreve("cena", "na chuva") is None
    monkeypatch.setenv("VIRAL_ENGINE", "modal")
    with pytest.raises(pedido.Indisponivel):
        pedido.reescreve("cena", "na chuva")


def test_movimento_pedido_entra_no_video():
    req = catalog.build_request("j", "video-gol", "ignorado", PERSON, motion="Jumps in the rain.")
    assert req.prompt.endswith("Jumps in the rain.")
    assert "ignorado" not in req.prompt
