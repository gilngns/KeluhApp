"""Penyedia suara ElevenLabs: tanpa jaringan (urlopen dipalsukan)."""
import dataclasses
import io
import json
import wave

import pytest

from app import voice
from app.config import settings


class _Resp:
    def __init__(self, data: bytes):
        self.data = data

    def read(self) -> bytes:
        return self.data

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def eleven(monkeypatch):
    s = dataclasses.replace(settings, tts_provider="elevenlabs", elevenlabs_api_key="kunci-uji",
                            elevenlabs_voice_id="suara123", elevenlabs_model="eleven_flash_v2_5")
    monkeypatch.setattr(voice, "settings", s)
    voice._cache_tetap.clear()
    calls = []

    def fake_urlopen(req, timeout):
        calls.append(req)
        return _Resp(b"\x00\x01" * 2400)  # 0,1 dtk PCM 24 kHz

    monkeypatch.setattr(voice.urllib.request, "urlopen", fake_urlopen)
    return calls


def test_ready_needs_key_and_voice(monkeypatch):
    s = dataclasses.replace(settings, tts_provider="elevenlabs", elevenlabs_api_key="", elevenlabs_voice_id="x")
    monkeypatch.setattr(voice, "settings", s)
    assert not voice.tts_ready()
    monkeypatch.setattr(voice, "settings", dataclasses.replace(s, elevenlabs_api_key="k"))
    assert voice.tts_ready() and not voice.tts_local()


def test_off_provider_is_text_only(monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(settings, tts_provider="off"))
    assert not voice.tts_ready()


def test_speak_sends_reply_text_only_and_returns_wav(eleven):
    wav = voice.tts_speak({"emosi": "sedih", "teks": "Wajar kok kamu capek~", "tetap": False})
    req = eleven[0]
    body = json.loads(req.data)
    assert req.full_url.startswith("https://api.elevenlabs.io/v1/text-to-speech/suara123")
    assert "output_format=pcm_24000" in req.full_url
    assert req.get_header("Xi-api-key") == "kunci-uji"
    assert body["text"] == "Wajar kok kamu capek"  # tanda "~" dibuang
    assert body["language_code"] == "id"
    assert body["voice_settings"] == voice.GAYA_SUARA["sedih"]
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()) == (1, 2, 24_000, 2400)


def test_fixed_sentences_cached(eleven):
    k = {"emosi": "hangat", "teks": "Makasih udah mau cerita.", "tetap": True}
    assert voice.tts_speak(k) == voice.tts_speak(k)
    assert len(eleven) == 1
    voice.tts_speak({**k, "tetap": False})
    assert len(eleven) == 2  # kalimat dari curhatan tidak pernah disimpan


def test_ekspresif_falls_back_to_per_sentence(eleven):
    kal = [{"emosi": "netral", "teks": "Satu."}, {"emosi": "senang", "teks": "Dua."}]
    wav = voice.tts_speak_ekspresif(kal, None)
    with wave.open(io.BytesIO(wav)) as w:
        assert w.getnframes() == 4800
    assert len(eleven) == 2


def test_multilingual_model_skips_language_code(eleven, monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_model="eleven_multilingual_v2"))
    voice.tts_speak({"emosi": "netral", "teks": "Halo."})
    assert "language_code" not in json.loads(eleven[0].data)


def test_no_warmup_spend_for_api(eleven):
    assert voice.warm_fixed(wait_seconds=0) == 0 and not eleven
