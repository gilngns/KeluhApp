"""Transkripsi Groq + cadangan Whisper lokal. Tidak ada panggilan jaringan: _kirim ditiru."""
import io
import urllib.error
import wave

import numpy as np
import pytest

from app import transcribe as T


class Lokal:
    def __init__(self):
        self.dipakai = 0

    def transcribe(self, y, prompt=None, beam_size=None):
        self.dipakai += 1
        return {"text": "dari lokal", "segments": [{"start": 0.0, "end": 1.0, "text": "dari lokal"}], "language": "id"}

    def warmup(self):
        pass


@pytest.fixture(autouse=True)
def jatah_bersih(monkeypatch):
    monkeypatch.setattr(T.AwanGroq, "_waktu", __import__("collections").deque())
    monkeypatch.setattr(T.AwanGroq, "_rehat_sampai", 0.0)


def _awan(monkeypatch, kirim):
    a = T.AwanGroq(Lokal(), "kunci-uji")
    monkeypatch.setattr(a, "_kirim", kirim)
    return a


Y = np.zeros(16_000, dtype=np.float32)


def test_groq_text_and_segments_are_used(monkeypatch):
    a = _awan(monkeypatch, lambda y, p: {"text": " Halo Nuvo. ", "language": "indonesian",
                                         "segments": [{"start": 0.1, "end": 0.9, "text": " Halo Nuvo. "}]})
    r = a.transcribe(Y)
    assert r["text"] == "Halo Nuvo." and r["segments"] == [{"start": 0.1, "end": 0.9, "text": "Halo Nuvo."}]
    assert a.lokal.dipakai == 0


def test_failures_fall_back_to_local_whisper(monkeypatch):
    def putus(y, p):
        raise TimeoutError

    a = _awan(monkeypatch, putus)
    assert a.transcribe(Y)["text"] == "dari lokal" and a.lokal.dipakai == 1


def test_quota_rejection_pauses_groq_and_uses_local(monkeypatch):
    panggil = []

    def penuh(y, p):
        panggil.append(1)
        raise urllib.error.HTTPError(T.AwanGroq.URL, 429, "Too Many Requests", {"retry-after": "30"}, None)

    a = _awan(monkeypatch, penuh)
    assert a.transcribe(Y)["text"] == "dari lokal"
    assert a.transcribe(Y)["text"] == "dari lokal"
    assert len(panggil) == 1  # sesudah 429 Groq tidak dicoba lagi sampai jedanya lewat


def test_per_minute_budget_is_shared_and_respected(monkeypatch):
    monkeypatch.setattr(T, "settings", __import__("dataclasses").replace(T.settings, groq_stt_rpm=3))
    panggil = []
    a = _awan(monkeypatch, lambda y, p: panggil.append(1) or {"text": "ok", "segments": []})
    b = _awan(monkeypatch, lambda y, p: panggil.append(1) or {"text": "ok", "segments": []})
    hasil = [x.transcribe(Y)["text"] for x in (a, b, a, b, a)]
    assert len(panggil) == 3 and hasil.count("dari lokal") == 2  # jatah dibagi semua penyalin


def test_audio_is_sent_as_16k_wav_from_memory(monkeypatch):
    terkirim = {}

    class Jawab:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"text": "ok", "segments": []}'

    def urlopen(req, timeout):
        terkirim["isi"], terkirim["kepala"] = req.data, dict(req.header_items())
        return Jawab()

    monkeypatch.setattr(T.urllib.request, "urlopen", urlopen)
    T.AwanGroq(Lokal(), "kunci-uji").transcribe(np.full(8_000, 0.5, dtype=np.float32))
    isi = terkirim["isi"]
    wav = isi[isi.index(b"RIFF"):isi.rindex(b"\r\n--")]
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getnframes()) == (16_000, 1, 8_000)
    assert b"whisper-large-v3-turbo" in isi and b'name="language"\r\n\r\nid' in isi
    assert terkirim["kepala"]["Authorization"] == "Bearer kunci-uji"


def test_local_only_unless_a_key_is_configured(monkeypatch):
    lokal = Lokal()
    for provider, kunci, awan in (("auto", "", False), ("auto", "k", True), ("lokal", "k", False), ("groq", "", False)):
        monkeypatch.setattr(T, "settings", __import__("dataclasses").replace(T.settings, stt_provider=provider,
                                                                              groq_api_key=kunci))
        assert isinstance(T.dengan_awan(lokal), T.AwanGroq) is awan
