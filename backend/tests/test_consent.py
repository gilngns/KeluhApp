"""Persetujuan ditegakkan di server: tanpa catatan persetujuan yang sah, audio tidak dibaca apalagi diproses."""
import asyncio
import re
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app import audio, consent, main  # noqa: E402
from app.config import settings  # noqa: E402
from test_core import voice_like, wav_bytes  # noqa: E402

FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
OK = {"version": consent.CONSENT_VERSION, "agree": True}


def new_session(c):
    """Sesi anonim yang sudah menyetujui pengiriman audio (dipakai juga oleh test_api)."""
    sid = c.post("/api/sessions").json()["session_id"]
    assert c.post(f"/api/sessions/{sid}/consent", json=OK).status_code == 200
    return sid


@pytest.fixture()
def spy(monkeypatch):
    calls = []
    monkeypatch.setattr(main, "_warmup", lambda: None)
    real = audio.decode_bytes
    monkeypatch.setattr(main.audio_io, "decode_bytes", lambda d: calls.append("decode") or real(d))
    monkeypatch.setattr(main.transcriber, "transcribe",
                        lambda y: calls.append("stt") or {"text": "halo", "language": "id", "segments": []})
    with TestClient(main.app) as c:
        yield c, calls


def send(c, sid):
    return c.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(5)), "audio/wav")})


def test_analyze_without_consent_is_refused_before_processing(spy):
    c, calls = spy
    sid = c.post("/api/sessions").json()["session_id"]
    r = send(c, sid)
    assert r.status_code == 403 and r.json()["detail"] == consent.NOT_AGREED
    assert calls == [] and main.store.get(sid).transcript is None


@pytest.mark.parametrize("body", [
    {"version": consent.CONSENT_VERSION, "agree": False},
    {"version": consent.CONSENT_VERSION, "agree": "true"},
    {"version": consent.CONSENT_VERSION, "agree": 1},
    {"version": consent.CONSENT_VERSION, "agree": "ya"},
    {"version": consent.CONSENT_VERSION},
    {"agree": True},
    {"version": "audio-1", "agree": True},
    {"version": "apa-saja", "agree": True},
    {"version": consent.CONSENT_VERSION, "agree": True, "lain": 1},
    {},
])
def test_arbitrary_values_do_not_count_as_consent(spy, body):
    c, calls = spy
    sid = c.post("/api/sessions").json()["session_id"]
    assert c.post(f"/api/sessions/{sid}/consent", json=body).status_code in (400, 409, 422)
    assert send(c, sid).status_code == 403 and calls == []


def test_client_flags_on_upload_are_ignored(spy):
    c, calls = spy
    sid = c.post("/api/sessions").json()["session_id"]
    r = c.post(f"/api/sessions/{sid}/analyze?consent=true", headers={"X-Consent": "true"},
               data={"consent": "true", "agree": "true"},
               files={"audio": ("a.wav", wav_bytes(voice_like(5)), "audio/wav")})
    assert r.status_code == 403 and calls == []


def test_consent_belongs_to_one_session_and_dies_with_it(spy):
    c, calls = spy
    sid, other = new_session(c), c.post("/api/sessions").json()["session_id"]
    assert send(c, sid).status_code == 200
    assert send(c, other).status_code == 403
    assert c.delete(f"/api/sessions/{sid}").json()["deleted"] is True
    assert send(c, sid).status_code == 404
    assert c.post(f"/api/sessions/{sid}/consent", json=OK).status_code == 404


def test_old_consent_version_is_not_enough(spy, monkeypatch):
    c, calls = spy
    sid = new_session(c)
    monkeypatch.setattr(consent, "CONSENT_VERSION", "audio-99")
    assert send(c, sid).status_code == 403 and calls == []


def test_refused_upload_body_is_never_read():
    sid = main.store.create().id
    sent = []

    async def receive():
        raise AssertionError("badan permintaan tidak boleh dibaca")

    async def send_(m):
        sent.append(m)

    path = f"/api/sessions/{sid}/analyze"
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "",
             "headers": [(b"content-type", b"multipart/form-data; boundary=X")],
             "client": ("127.0.0.1", 1), "server": ("test", 80)}
    asyncio.run(main.app(scope, receive, send_))
    assert sent[0]["status"] == 403


def test_session_ended_while_processing_discards_the_result(spy, monkeypatch):
    c, _ = spy
    sid = new_session(c)
    kept = main.store.get(sid)

    def end_meanwhile(y):
        main.store.delete(sid)
        return {"text": "rahasia", "language": "id", "segments": []}

    monkeypatch.setattr(main.transcriber, "transcribe", end_meanwhile)
    assert send(c, sid).status_code == 404
    assert kept.transcript is None and main.store.get(sid) is None


def test_session_ended_during_reframe_discards_result_and_makes_no_voice(spy, monkeypatch):
    c, _ = spy
    sid = new_session(c)
    assert send(c, sid).status_code == 200
    kept = main.store.get(sid)
    voices = []
    monkeypatch.setattr(main, "_start_voice", lambda s: voices.append(s))

    def end_meanwhile(text):
        main.store.delete(sid)
        return {"text_negativity": 0, "risk": False}

    monkeypatch.setattr(main.reframe, "analyze", end_meanwhile)
    assert c.post(f"/api/sessions/{sid}/reframe").status_code == 404
    assert kept.reframe is None and kept.transcript is None and voices == []


def test_frontend_and_backend_agree_on_version_and_text():
    ruang = FRONTEND / "public" / "ruang"
    api = (ruang / "api.js").read_text(encoding="utf-8")
    assert re.search(r'CONSENT_VERSION = "([^"]+)"', api).group(1) == consent.CONSENT_VERSION
    recorder = (ruang / "stt-local.js").read_text(encoding="utf-8")
    # Teks persetujuan sengaja memakai bahasa sehari-hari (bukan istilah teknis), tapi harus tetap jujur
    # soal perilaku yang sebenarnya. Perilakunya dikunci di sini; teks menyebutnya dengan kata biasa.
    assert settings.session_ttl_seconds == 30 * 60 and "terhapus sendiri" in api  # hapus otomatis saat ditinggal
    assert "MAX_SECONDS = 60;" in recorder and settings.max_seconds >= 60
    assert "tidak menyimpan rekaman" in api  # Keluh tidak menyimpan rekaman/cerita
    assert "layanan lain" in api  # ucapan->tulisan & suara balasan dibantu layanan luar
    assert "cuma tulisan balasannya" in api  # ke layanan suara hanya dikirim teks balasan, bukan cerita
    assert "pihak ketiga" in api  # jujur: isi cerita bisa diproses layanan AI pihak ketiga (ECHO_CLOUD_*)
