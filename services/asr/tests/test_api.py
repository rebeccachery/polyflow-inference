from fastapi.testclient import TestClient

from app.main import app


def test_transcribe_stub():
    with TestClient(app) as client:
        r = client.post(
            "/v1/transcribe",
            files={"file": ("clip.wav", b"\x00" * 1600, "audio/wav")},
            data={"language": "ht"},
        )
        assert r.status_code == 200
        assert r.json()["text"] == "[stub:ht] 1600 bytes"


def test_rejects_empty_upload():
    with TestClient(app) as client:
        r = client.post("/v1/transcribe", files={"file": ("clip.wav", b"", "audio/wav")})
        assert r.status_code == 422


def test_ready():
    with TestClient(app) as client:
        assert client.get("/readyz").json() == {"status": "ready"}
