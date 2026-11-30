"""Uji alur API lengkap. Whisper & Ollama di-mock agar bisa jalan di CI tanpa model besar."""
import urllib.error

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app import main, reframe  # noqa: E402
from test_core import voice_like, wav_bytes  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "_warmup", lambda: None)
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Aku selalu gagal. Pasti dosen mikir aku bodoh.", "segments": [], "language": "id"})

    def down(*a, **k):
        raise urllib.error.URLError("off")

    monkeypatch.setattr(reframe, "_post", down)
    with TestClient(main.app) as c:
        yield c


def test_full_flow(client):
    sid = client.post("/api/sessions").json()["session_id"]
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0 <= body["vocal"]["stress"] <= 100 and body["transcript"]["text"]

    r = client.post(f"/api/sessions/{sid}/reframe")
    assert r.status_code == 200
    out = r.json()
    assert out["reframe"]["source"] == "fallback" and out["reframe"]["findings"]
    assert out["mirror"]["kind"]

    assert client.get(f"/api/sessions/{sid}").json()["reframe"] is not None
    assert client.delete(f"/api/sessions/{sid}").json()["deleted"] is True
    assert client.get(f"/api/sessions/{sid}").status_code == 404


def test_rejects_short_and_garbage(client):
    sid = client.post("/api/sessions").json()["session_id"]
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(1)), "audio/wav")})
    assert r.status_code == 422
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.webm", b"xx", "audio/webm")})
    assert r.status_code == 400


def test_reframe_requires_analysis(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 409


def test_unknown_session(client):
    assert client.post("/api/sessions/nope/reframe").status_code == 404


def test_about(client):
    a = client.get("/api/about").json()
    assert a["features"]["count"] > 50 and len(a["distortions"]) == 10
