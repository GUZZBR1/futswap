import io
import json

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
    chamadas = _responde(monkeypatch, {"image": "Heavy rain.", "motion": "Jumps in the rain."})
    assert pedido.reescreve("cena", None) is None
    assert pedido.reescreve("cena", "na chuva") == pedido.reescreve("cena", "na chuva")
    assert len(chamadas) == 1


def test_saida_proibida_e_descartada(monkeypatch):
    _responde(monkeypatch, {"image": "Nazista flag.", "motion": "Waves."})
    assert pedido.reescreve("cena", "x") == ("", "Waves.")


def test_falha_nao_trava(monkeypatch):
    _responde(monkeypatch, {})
    monkeypatch.setattr(pedido.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(TimeoutError()))
    assert pedido.reescreve("cena", "outro texto") is None


def test_movimento_pedido_entra_no_video():
    req = catalog.build_request("j", "video-gol", "ignorado", PERSON, motion="Jumps in the rain.")
    assert req.prompt.endswith("Jumps in the rain.")
    assert "ignorado" not in req.prompt
