import httpx

from evaluator import run
from evaluator.metrics import chrf, percentile, wer


def test_metrics_perfect_match():
    refs = ["Bonjou.", "Mèsi anpil."]
    assert chrf(refs, refs) == 100.0
    assert wer(refs, refs) == 0.0


def test_percentile():
    assert percentile([1, 2, 3, 4, 100], 50) == 3
    assert percentile([1, 2, 3, 4, 100], 95) == 100
    assert percentile([], 95) == 0.0


def test_gate_fails_when_chrf_low(monkeypatch, tmp_path):
    ds = tmp_path / "ds.jsonl"
    ds.write_text('{"id":"1","source":"Good morning.","reference":"Bonjou."}\n')

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"translation": "zzz", "model_version": "t", "track": "canary"})

    real_client = httpx.Client
    monkeypatch.setattr(
        run.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw)
    )
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert run.main(["--target-url", "http://x", "--dataset", str(ds), "--min-chrf", "50"]) == 2
    assert run.main(["--target-url", "http://x", "--dataset", str(ds), "--min-chrf", "0"]) == 0
