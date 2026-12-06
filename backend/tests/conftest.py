"""Test tidak boleh memanggil ElevenLabs sungguhan, walau shell pengembang punya API key."""
import dataclasses

import pytest

from app import reframe, sahut, voice


@pytest.fixture(autouse=True)
def tanpa_elevenlabs(monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_api_key="",
                                                              elevenlabs_model="eleven_flash_v2_5"))


@pytest.fixture(autouse=True)
def tanpa_pemanasan_model(monkeypatch):
    """Pemanasan model obrolan & kartu berjalan di thread latar: di test tidak boleh menyentuh Ollama sungguhan."""
    monkeypatch.setattr(sahut, "panaskan", lambda: None)
    monkeypatch.setattr(reframe, "warmup", lambda: None)
