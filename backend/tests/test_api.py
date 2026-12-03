"""Uji alur API lengkap. Whisper & Ollama di-mock agar bisa jalan di CI tanpa model besar."""
import urllib.error

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app import main, reframe, voice  # noqa: E402
from test_core import voice_like, wav_bytes  # noqa: E402
from test_consent import new_session  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "_warmup", lambda: None)
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Aku selalu gagal. Pasti dosen mikir aku bodoh.", "language": "id",
        "segments": [{"start": 0.5, "end": 2.0, "text": "Aku selalu gagal."}]})

    def down(*a, **k):
        raise urllib.error.URLError("off")

    monkeypatch.setattr(reframe, "_post", down)
    with TestClient(main.app) as c:
        yield c


def test_times_are_relative_to_original_recording(client):
    import numpy as np

    sr = 16_000
    y = np.concatenate([np.zeros(2 * sr, np.float32), voice_like(5)])  # diam 2 dtk dulu, lalu bicara
    sid = new_session(client)
    body = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(y), "audio/wav")}).json()
    v = body["vocal"]
    assert 1.8 <= v["offset"] <= 2.1 and abs(v["recorded"] - 7.0) < 0.1
    assert v["offset"] + v["duration"] <= v["recorded"] + 0.05 and v["window"] == 3.0
    assert body["transcript"]["segments"][0]["start"] == round(0.5 + v["offset"], 2)


def test_full_flow(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0 <= body["vocal"]["stress"] <= 100 and body["transcript"]["text"]

    r = client.post(f"/api/sessions/{sid}/reframe")
    assert r.status_code == 200
    out = r.json()
    assert out["reframe"]["source"] == "fallback" and out["reframe"]["findings"]
    assert out["mirror"]["kind"]
    m = out["mirror"]
    assert abs(m["final"] - (0.2 * m["vocal"] + 0.8 * m["text"])) < 0.2
    assert m["shield"]["alternative"] and len(m["shield"]["questions"]) == 3

    got = client.get(f"/api/sessions/{sid}")
    assert got.json()["reframe"] is not None
    assert got.headers["cache-control"] == "no-store"  # data sesi tidak boleh di-cache (PWA/proxy)
    assert client.delete(f"/api/sessions/{sid}").json()["deleted"] is True
    assert client.get(f"/api/sessions/{sid}").status_code == 404


def test_rejects_short_and_garbage(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(1)), "audio/wav")})
    assert r.status_code == 422
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.webm", b"xx", "audio/webm")})
    assert r.status_code == 400


def test_reframe_requires_analysis(client):
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 409


def test_unknown_session(client):
    assert client.post("/api/sessions/nope/reframe").status_code == 404


def test_about(client):
    a = client.get("/api/about").json()
    assert a["features"]["count"] > 50 and len(a["distortions"]) == 10


def _analyze(client) -> str:
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")})
    return sid


def _wait_voice(client, sid: str, until=("ready", "text_only", "failed", "off")) -> dict:
    import time

    for _ in range(100):
        v = client.get(f"/api/sessions/{sid}/voice").json()
        if v["status"] in until:
            return v
        time.sleep(0.02)
    raise AssertionError(f"status pesan suara macet di {v['status']}")


def _wav(n: int) -> bytes:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\x01\x00" * n)
    return buf.getvalue()


def test_voice_message_text_and_audio_arrive_together_and_are_wiped(client, monkeypatch):
    import wave
    import io

    kalimat = [{"emosi": "sedih", "teks": "Aku ikut sedih dengernya.", "tetap": True},
               {"emosi": "hangat", "teks": "Aku di sini~", "tetap": False}]
    monkeypatch.setattr(voice, "compose", lambda transcript, result: kalimat)
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    spoken = []
    monkeypatch.setattr(voice, "tts_speak", lambda k: spoken.append(k) or _wav(100))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "ready" and v["ready"] == v["total"] == 2
    assert [s["text"] for s in v["sentences"]] == ["Aku ikut sedih dengernya.", "Aku di sini"]  # "~" tidak tampil
    assert [k["tetap"] for k in spoken] == [True, False]  # hanya kalimat baku boleh di-cache layanan suara
    audio = client.get(f"/api/sessions/{sid}/voice/audio")
    assert audio.headers["content-type"] == "audio/wav" and audio.headers["cache-control"] == "no-store"
    with wave.open(io.BytesIO(audio.content)) as w:
        assert w.getnframes() == 200  # dua kalimat jadi satu audio utuh
    client.delete(f"/api/sessions/{sid}")
    assert client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404


def test_voice_text_is_held_back_until_audio_is_ready(client, monkeypatch):
    import threading

    gate = threading.Event()
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emosi": "netral", "teks": "Makasih udah cerita."},
                                                        {"emosi": "hangat", "teks": "Aku di sini."}])
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    monkeypatch.setattr(voice, "tts_speak", lambda k: gate.wait(5) and _wav(10))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid, until=("speaking",))
    assert v["sentences"] == [] and client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404
    gate.set()
    assert _wait_voice(client, sid)["status"] == "ready"


def test_voice_falls_back_to_text_when_tts_is_down(client, monkeypatch):
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emosi": "netral", "teks": "Makasih udah cerita."},
                                                        {"emosi": "hangat", "teks": "Aku di sini."}])
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "text_only" and len(v["sentences"]) == 2 and v["ready"] == 0


def test_no_voice_message_on_crisis(client, monkeypatch):
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Aku capek hidup, rasanya pengen mati aja.", "language": "id", "segments": []})
    called = []
    monkeypatch.setattr(voice, "compose", lambda t, r: called.append(1) or [])
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off" and not called


def test_crisis_reframe_has_no_reframing_cards(client, monkeypatch):
    # Ungkapan tidak langsung (bukan "pengen mati") + Ollama mati: risiko tetap terdeteksi di /analyze dan /reframe,
    # dan respons /reframe tidak membawa kartu reframing apa pun untuk ditampilkan atau dibacakan.
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Gue emang beban keluarga. Gue udah nggak kuat, mending gue ilang aja.", "language": "id", "segments": []})
    sid = new_session(client)
    from test_core import voice_like, wav_bytes as _wav_bytes  # noqa: PLC0415
    a = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", _wav_bytes(voice_like(5)), "audio/wav")}).json()
    assert a["crisis"] is True and a["support"]
    out = client.post(f"/api/sessions/{sid}/reframe").json()
    assert out["crisis"] is True and out["support"] and out["reframe"]["risk"] is True
    assert out["reframe"]["findings"] == []
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off"


def test_voice_message_survives_without_llm_and_tts(client):
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "text_only" and len(v["sentences"]) >= 3  # kalimat cadangan, tampil sebagai teks


def test_text_only_flow(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku emang selalu gagal, nggak ada gunanya nyoba."})
    assert r.status_code == 200 and r.json()["vocal"] is None and r.json()["transcript"]["text"]
    out = client.post(f"/api/sessions/{sid}/reframe").json()
    m = out["mirror"]
    assert m["kind"] == "text_only" and m["vocal"] is None and m["final"] == m["text"]


def test_text_needs_consent_and_content(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "halo"}).status_code == 403
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "... "}).status_code == 422
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "a" * 4001}).status_code == 422


def test_text_crisis_gets_support(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek hidup, rasanya pengen mati aja."}).json()
    assert r["crisis"] is True and r["support"]


def test_browser_transcript_skips_server_whisper(client, monkeypatch):
    def jangan(y):
        raise AssertionError("Whisper server tidak boleh jalan")

    monkeypatch.setattr(main.transcriber, "transcribe", jangan)
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")},
                    data={"transcript": "Gue capek banget hari ini."})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["stt"] == "browser" and body["transcript"]["text"] == "Gue capek banget hari ini."
    assert 0 <= body["vocal"]["stress"] <= 100


def test_blank_browser_transcript_falls_back_to_server(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")},
                    data={"transcript": "  ... "})
    assert r.status_code == 200 and r.json()["stt"] == "server"
