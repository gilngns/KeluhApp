import os

os.environ["ECHO_STT_PROVIDER"] = "lokal"

import dataclasses  # noqa: E402

import pytest  # noqa: E402

from app import reframe, sahut, voice  # noqa: E402


@pytest.fixture(autouse=True)
def tanpa_elevenlabs(monkeypatch):
    monkeypatch.setattr(voice, "settings", dataclasses.replace(voice.settings, elevenlabs_api_key="",
                                                              elevenlabs_model="eleven_flash_v2_5"))


@pytest.fixture(autouse=True)
def tanpa_pemanasan_model(monkeypatch):
    monkeypatch.setattr(sahut, "panaskan", lambda: None)
    monkeypatch.setattr(reframe, "warmup", lambda: None)
