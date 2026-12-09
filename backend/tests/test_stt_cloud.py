import io
import urllib.error
import wave

import numpy as np
import pytest

from app import transcribe as T


class Local:
    def __init__(self):
        self.consumed = 0

    def transcribe(self, y, prompt=None, beam_size=None):
        self.consumed += 1
        return {"text": "dari lokal", "segments": [{"start": 0.0, "end": 1.0, "text": "dari lokal"}], "language": "id"}

    def warmup(self):
        pass


@pytest.fixture(autouse=True)
def clean_quota(monkeypatch):
    monkeypatch.setattr(T.GroqCloud, "_time", __import__("collections").deque())
    monkeypatch.setattr(T.GroqCloud, "_pause_until", 0.0)


def _cloud(monkeypatch, send_out):
    a = T.GroqCloud(Local(), "test-key")
    monkeypatch.setattr(a, "_send", send_out)
    return a


Y = np.zeros(16_000, dtype=np.float32)


def test_groq_text_and_segments_are_used(monkeypatch):
    a = _cloud(monkeypatch, lambda y, p: {"text": " Halo Nuvo. ", "language": "indonesian",
                                         "segments": [{"start": 0.1, "end": 0.9, "text": " Halo Nuvo. "}]})
    r = a.transcribe(Y)
    assert r["text"] == "Halo Nuvo." and r["segments"] == [{"start": 0.1, "end": 0.9, "text": "Halo Nuvo."}]
    assert a.local.consumed == 0


def test_failures_fall_back_to_local_whisper(monkeypatch):
    def breaks(y, p):
        raise TimeoutError

    a = _cloud(monkeypatch, breaks)
    assert a.transcribe(Y)["text"] == "dari lokal" and a.local.consumed == 1


def test_quota_rejection_pauses_groq_and_uses_local(monkeypatch):
    calls = []

    def full_quota(y, p):
        calls.append(1)
        raise urllib.error.HTTPError(T.GroqCloud.URL, 429, "Too Many Requests", {"retry-after": "30"}, None)

    a = _cloud(monkeypatch, full_quota)
    assert a.transcribe(Y)["text"] == "dari lokal"
    assert a.transcribe(Y)["text"] == "dari lokal"
    assert len(calls) == 1


def test_per_minute_budget_is_shared_and_respected(monkeypatch):
    monkeypatch.setattr(T, "settings", __import__("dataclasses").replace(T.settings, groq_stt_rpm=3))
    calls = []
    a = _cloud(monkeypatch, lambda y, p: calls.append(1) or {"text": "ok", "segments": []})
    b = _cloud(monkeypatch, lambda y, p: calls.append(1) or {"text": "ok", "segments": []})
    result = [x.transcribe(Y)["text"] for x in (a, b, a, b, a)]
    assert len(calls) == 3 and result.count("dari lokal") == 2


def test_audio_is_sent_as_16k_wav_from_memory(monkeypatch):
    sent_req = {}

    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"text": "ok", "segments": []}'

    def urlopen(req, timeout):
        sent_req["body"], sent_req["headers"] = req.data, dict(req.header_items())
        return Reply()

    monkeypatch.setattr(T.urllib.request, "urlopen", urlopen)
    T.GroqCloud(Local(), "test-key").transcribe(np.full(8_000, 0.5, dtype=np.float32))
    content = sent_req["body"]
    wav = content[content.index(b"RIFF"):content.rindex(b"\r\n--")]
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getnframes()) == (16_000, 1, 8_000)
    assert b"whisper-large-v3-turbo" in content and b'name="language"\r\n\r\nid' in content
    assert sent_req["headers"]["Authorization"] == "Bearer test-key"


def test_local_only_unless_a_key_is_configured(monkeypatch):
    local = Local()
    for provider, key, cloud in (("auto", "", False), ("auto", "k", True), ("lokal", "k", False), ("groq", "", False)):
        monkeypatch.setattr(T, "settings", __import__("dataclasses").replace(T.settings, stt_provider=provider,
                                                                              groq_api_key=key))
        assert isinstance(T.with_cloud(local), T.GroqCloud) is cloud
