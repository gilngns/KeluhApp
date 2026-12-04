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
    assert voice.tts_ready()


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


def test_multilingual_model_skips_language_code(eleven, monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_model="eleven_multilingual_v2"))
    voice.tts_speak({"emosi": "netral", "teks": "Halo."})
    assert "language_code" not in json.loads(eleven[0].data)


def _pesan(*emosi):
    return [{"emosi": e, "teks": f"Kalimat {i}~"} for i, e in enumerate(emosi)]


def test_v3_never_laughs_at_a_heavy_story():
    for berat in (_pesan("sedih", "sedih", "netral", "hangat"), _pesan("netral", "sedih", "netral", "hangat")):
        naskah = voice.naskah_ekspresif(berat)
        assert "laugh" not in naskah and "chuckle" not in naskah
        assert naskah.startswith("[softly] Kalimat 0 Kalimat 1")


def test_v3_laughs_with_good_news_and_chuckles_when_light():
    assert voice.naskah_ekspresif(_pesan("senang", "netral", "hangat")) == (
        "[laughs] Kalimat 0 [happily] Kalimat 1 [chuckles] Kalimat 2 [pause]")
    assert voice.naskah_ekspresif(_pesan("netral", "netral", "hangat")) == (
        "[warmly] Kalimat 0 Kalimat 1 [chuckles] Kalimat 2 [pause]")


def test_v3_sends_whole_message_once(eleven, monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_model="eleven_v3"))
    assert voice.satu_panggilan()
    wav = voice.tts_pesan(_pesan("senang", "netral", "hangat"))
    assert wav.endswith(bytes(int(24_000 * 0.6) * 2))  # hening di akhir
    body = json.loads(eleven[0].data)
    assert len(eleven) == 1 and body["model_id"] == "eleven_v3" and body["language_code"] == "id"
    assert body["text"].startswith("[laughs]")
