from fastapi.testclient import TestClient

from app.main import app


def test_translate_stub_roundtrip():
    with TestClient(app) as client:
        r = client.post("/v1/translate", json={"text": "Good morning"})
        assert r.status_code == 200
        body = r.json()
        assert body["translation"] == "[eng_Latn->hat_Latn] Good morning"
        assert body["track"] == "stable"


def test_rejects_unsupported_language():
    with TestClient(app) as client:
        r = client.post("/v1/translate", json={"text": "hi", "target_lang": "xxx_Latn"})
        assert r.status_code == 422


def test_probes_and_metrics():
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200
        client.post("/v1/translate", json={"text": "hello"})
        metrics = client.get("/metrics").text
        assert 'route="/v1/translate"' in metrics
        assert "pf_model_loaded" in metrics
