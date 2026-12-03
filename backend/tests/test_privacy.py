"""Privasi audio: unggahan tetap di RAM, file sementara selalu terhapus, log tidak memuat isi.

Semua audio di sini sintetis. Whisper & Ollama di-mock.
"""
import asyncio
import logging
import os
import subprocess
import tempfile
import urllib.error

import numpy as np
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app import audio, consent, main, mp4, reframe, uploads, voice  # noqa: E402
from test_core import voice_like, wav_bytes  # noqa: E402

SR = 16_000
SECRET = "kalimat-rahasia-pengguna-9137"
MB = 1024 * 1024


@pytest.fixture()
def disk(monkeypatch, tmp_path):
    """Catat setiap kali berkas tampungan unggahan pindah ke disk atau file sementara dibuat."""
    events = []
    real_roll = tempfile.SpooledTemporaryFile.rollover
    real_mkstemp = tempfile.mkstemp

    def rollover(self):
        events.append("spool")
        return real_roll(self)

    def mkstemp(*a, **k):
        events.append("mkstemp")
        return real_mkstemp(*a, **k)

    monkeypatch.setattr(tempfile.SpooledTemporaryFile, "rollover", rollover)
    monkeypatch.setattr(tempfile, "mkstemp", mkstemp)
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    yield events, tmp_path


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "_warmup", lambda: None)
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": SECRET, "language": "id", "segments": [{"start": 0.0, "end": 1.0, "text": SECRET}]})

    def down(*a, **k):
        raise urllib.error.URLError("off")

    monkeypatch.setattr(reframe, "_post", down)
    monkeypatch.setattr(voice, "_tts", down)
    with TestClient(main.app, raise_server_exceptions=False) as c:
        yield c


def new_session(c):
    sid = c.post("/api/sessions").json()["session_id"]
    c.post(f"/api/sessions/{sid}/consent", json={"version": consent.CONSENT_VERSION, "agree": True})
    return sid


def agreed_session():
    s = main.store.create()
    consent.record(s, consent.CONSENT_VERSION, True)
    return s.id


def send(c, sid, data, name="rekaman.wav", mime="audio/wav"):
    return c.post(f"/api/sessions/{sid}/analyze", files={"audio": (name, data, mime)})


def stereo_wav(seconds):
    """WAV stereo 48 kHz sintetis (±188 KB per detik) untuk membuat unggahan besar."""
    return subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-ar", "48000", "-ac", "2", "-f", "wav", "pipe:1"],
        input=wav_bytes(voice_like(seconds)), capture_output=True, check=True).stdout


@pytest.mark.parametrize("seconds", [4, 10, 30, 42])
def test_uploads_never_touch_disk(client, disk, seconds):
    events, tmp = disk
    data = stereo_wav(seconds)
    assert len(data) < main.settings.max_upload_bytes
    r = send(client, new_session(client), data)
    assert r.status_code == 200, r.text
    assert events == [] and os.listdir(tmp) == []


def test_file_at_exact_limit_stays_in_memory(client, disk):
    events, _ = disk
    base = stereo_wav(10)
    data = base + bytes(main.settings.max_upload_bytes - len(base))
    r = send(client, new_session(client), data)
    assert r.status_code in (200, 400), r.text
    assert "spool" not in events


@pytest.mark.parametrize("extra", [1, 200 * 1024, 4 * MB])
def test_over_limit_rejected_without_disk(client, disk, extra):
    events, tmp = disk
    r = send(client, new_session(client), bytes(main.settings.max_upload_bytes + extra))
    assert r.status_code == 413 and r.json()["detail"] == uploads.TOO_LARGE
    assert events == [] and os.listdir(tmp) == []


def _multipart(n):
    head = b'--X\r\nContent-Disposition: form-data; name="audio"; filename="a.webm"\r\n\r\n'
    return head + bytes(n) + b"\r\n--X--\r\n"


def _raw_request(path, chunks, disconnect=False):
    """Panggil aplikasi ASGI langsung: badan chunked tanpa Content-Length, bisa diputus di tengah."""
    sent = []
    queue = [{"type": "http.request", "body": c, "more_body": True} for c in chunks]
    queue.append({"type": "http.disconnect"} if disconnect else {"type": "http.request", "body": b"", "more_body": False})

    async def receive():
        return queue.pop(0) if queue else {"type": "http.disconnect"}

    async def send_(message):
        sent.append(message)

    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "scheme": "http",
             "path": path, "raw_path": path.encode(), "query_string": b"", "root_path": "",
             "headers": [(b"content-type", b"multipart/form-data; boundary=X")],
             "client": ("127.0.0.1", 1), "server": ("test", 80)}
    error = None
    try:
        asyncio.run(main.app(scope, receive, send_))
    except Exception as exc:  # noqa: BLE001 - putus koneksi boleh menjadi exception
        error = exc
    status = next((m["status"] for m in sent if m["type"] == "http.response.start"), None)
    return status, error


def _chunks(body, size=64 * 1024):
    return [body[i:i + size] for i in range(0, len(body), size)]


def test_chunked_body_without_length_is_limited(disk):
    events, _ = disk
    sid = agreed_session()
    status, _ = _raw_request(f"/api/sessions/{sid}/analyze", _chunks(_multipart(uploads.MAX_BODY_BYTES + MB)))
    assert status == 413 and events == []


def test_cancelled_upload_leaves_nothing(disk):
    events, tmp = disk
    sid = agreed_session()
    body = _multipart(5 * MB)
    status, _ = _raw_request(f"/api/sessions/{sid}/analyze", _chunks(body[: 3 * MB]), disconnect=True)
    assert status != 200
    assert events == [] and os.listdir(tmp) == []
    assert main.store.get(sid).transcript is None


def test_too_many_pending_uploads_get_503():
    async def run():
        release = asyncio.Event()

        async def slow_app(scope, receive, send):
            await release.wait()

        guard = uploads.UploadGuard(slow_app, max_pending=1)
        scope = {"type": "http", "method": "POST", "path": "/api/sessions/x/analyze", "headers": []}
        sent = []

        async def send_(m):
            sent.append(m)

        first = asyncio.create_task(guard(scope, None, send_))
        await asyncio.sleep(0)
        await guard(scope, None, send_)
        release.set()
        await first
        return guard.pending, sent

    pending, sent = asyncio.run(run())
    assert pending == 0 and sent[0]["status"] == 503


@pytest.mark.parametrize("data", [b"x" * 100, b"\x1a\x45\xdf\xa3" + bytes(2 * MB), b"RIFF\0\0\0\0WAVE" + bytes(100)])
def test_broken_non_mp4_is_rejected_without_temp_file(client, disk, data):
    events, tmp = disk
    r = send(client, new_session(client), data, "rekaman.webm", "audio/webm")
    assert r.status_code == 400
    assert events == [] and os.listdir(tmp) == []


def _mp4(seconds, movflags=(), container="m4a", codec=("-c:a", "aac")):
    """MP4 sintetis. Ditulis ffmpeg ke folder milik tes (decode_file butuh berkas sebagai pembanding)."""
    with tempfile.TemporaryDirectory() as folder:
        out = os.path.join(folder, "a." + container)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", *codec, *movflags, out],
                       input=wav_bytes(voice_like(seconds)), check=True)
        with open(out, "rb") as fh:
            return fh.read()


def _decode_as_file(data, folder):
    path = folder / "pembanding.m4a"
    path.write_bytes(data)
    try:
        return audio.decode_file(path)
    finally:
        path.unlink()


FRAGMENTED = ("-movflags", "frag_keyframe+empty_moov")
LAYOUTS = {
    "moov di akhir 4 dtk": dict(seconds=4),
    "moov di akhir 20 dtk": dict(seconds=20),
    "moov di akhir 150 dtk": dict(seconds=150),
    "moov di akhir stereo 48k": dict(seconds=30, codec=("-ac", "2", "-ar", "48000", "-c:a", "aac")),
    "mov": dict(seconds=20, container="mov"),
    "3gp": dict(seconds=20, container="3gp"),
    "alac": dict(seconds=20, codec=("-c:a", "alac")),
    "faststart": dict(seconds=20, movflags=("-movflags", "+faststart")),
    "fragmented": dict(seconds=20, movflags=FRAGMENTED),
}


@pytest.mark.parametrize("layout", LAYOUTS)
def test_mp4_layouts_decode_in_memory_identical_to_file_decode(disk, layout):
    events, tmp = disk
    data = _mp4(**LAYOUTS[layout])
    expected = _decode_as_file(data, tmp)
    events.clear()
    got = audio.decode_bytes(data)
    assert np.array_equal(got, expected)  # tidak ada sampel hilang atau berubah
    assert events == [] and os.listdir(tmp) == []


def test_mp4_with_video_track_and_trailing_moov(disk):
    events, tmp = disk
    with tempfile.TemporaryDirectory() as folder:
        out = os.path.join(folder, "a.mp4")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=160x120:rate=10:duration=20",
                        "-f", "wav", "-i", "pipe:0", "-c:v", "mpeg4", "-c:a", "aac", "-shortest", out],
                       input=wav_bytes(voice_like(20)), check=True)
        with open(out, "rb") as fh:
            data = fh.read()
        expected = audio.decode_file(out)
    events.clear()
    assert np.array_equal(audio.decode_bytes(data), expected)
    assert "mkstemp" not in events


def _broken_mp4s():
    good = _mp4(20)
    at = good.index(b"stco")
    return {
        "terpotong": good[: len(good) // 2],
        "moov terpotong": good[:-40],
        "tabel posisi bohong": good[: at + 8] + b"\xff\xff\xff\xff" + good[at + 12 :],
        "hanya ftyp": good[:32],
        "sampah": b"\0\0\0\x18ftypM4A " + bytes(5000),
        "acak": b"\0\0\0\x18ftypM4A " + np.random.default_rng(5).bytes(20000),
    }


def test_broken_mp4_is_rejected_without_temp_file(client, disk):
    events, tmp = disk
    for name, data in _broken_mp4s().items():
        events.clear()
        r = send(client, new_session(client), data, "rekaman.m4a", "audio/mp4")
        assert r.status_code == 400 and "MP4" in r.json()["detail"], (name, r.text)
        assert "mkstemp" not in events and "spool" not in events, name
    assert os.listdir(tmp) == []


def test_move_moov_survives_random_damage():
    good = _mp4(4)
    rng = np.random.default_rng(11)
    tail = good.index(b"moov") - 4
    for _ in range(400):
        bad = bytearray(good)
        for at in rng.integers(tail, len(good), 6):
            bad[at] = rng.integers(0, 256)
        try:
            mp4.move_moov_first(bytes(bad))
        except mp4.Mp4Error:
            pass  # satu-satunya kegagalan yang boleh


@pytest.mark.parametrize("fail", ["exit", "timeout"])
def test_ffmpeg_failure_leaves_no_file(monkeypatch, disk, fail):
    data = _mp4(20)
    events, tmp = disk
    events.clear()

    def run(cmd, **kwargs):
        if fail == "timeout":
            raise subprocess.TimeoutExpired(cmd, 60)
        return subprocess.CompletedProcess(cmd, 1, b"", b"rusak")

    monkeypatch.setattr(audio.subprocess, "run", run)
    with pytest.raises(audio.AudioError):
        audio.decode_bytes(data)
    assert events == [] and os.listdir(tmp) == []


@pytest.fixture()
def limits():
    old = (audio.settings.max_decode_seconds, audio.settings.max_seconds)

    def set_(decode, speech):
        object.__setattr__(audio.settings, "max_decode_seconds", decode)
        object.__setattr__(audio.settings, "max_seconds", speech)

    yield set_
    set_(*old)


def test_too_long_audio_is_refused_not_cut(client, limits):
    limits(8.0, 6.0)
    with pytest.raises(audio.AudioTooLong):
        audio.decode_bytes(wav_bytes(voice_like(12)))
    assert 7.9 < audio.duration(audio.decode_bytes(wav_bytes(voice_like(8)))) < 8.1
    for seconds in (12, 7.5):  # melewati batas decode, lalu hanya melewati batas bicara
        sid = new_session(client)
        r = send(client, sid, wav_bytes(voice_like(seconds)))
        assert r.status_code == 422 and "detik" in r.json()["detail"], r.text
        assert main.store.get(sid).transcript is None
    assert send(client, new_session(client), wav_bytes(voice_like(5.5))).status_code == 200


def test_failed_transcription_releases_and_logs_no_content(client, disk, monkeypatch, caplog):
    events, tmp = disk

    def boom(y):
        raise RuntimeError("transkripsi gagal")

    monkeypatch.setattr(main.transcriber, "transcribe", boom)
    sid = new_session(client)
    with caplog.at_level(logging.DEBUG):
        r = send(client, sid, wav_bytes(voice_like(5)), f"{SECRET}.wav")
    assert r.status_code == 500
    assert events == [] and os.listdir(tmp) == []
    assert SECRET not in caplog.text and SECRET not in r.text


def test_logs_have_no_transcript_filename_or_audio(client, caplog, capsys):
    sid = new_session(client)
    data = wav_bytes(voice_like(6, seed=3))
    with caplog.at_level(logging.INFO):
        assert send(client, sid, data, f"{SECRET}.wav").status_code == 200
        assert client.post(f"/api/sessions/{sid}/reframe").status_code == 200
        client.delete(f"/api/sessions/{sid}")
    out = caplog.text + "".join(capsys.readouterr())
    app_logs = "\n".join(r.getMessage() for r in caplog.records if r.name.startswith(("echomirror", "faster_whisper")))
    assert SECRET not in app_logs and sid not in app_logs
    assert "RIFF" not in out
