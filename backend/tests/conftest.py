"""Test tidak boleh memanggil ElevenLabs sungguhan, walau shell pengembang punya API key."""
import dataclasses

import pytest

from app import voice


@pytest.fixture(autouse=True)
def tanpa_elevenlabs(monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_api_key="",
                                                              elevenlabs_model="eleven_flash_v2_5"))
