import dataclasses

import pytest

from app import llm
from app.config import settings


def _setup(monkeypatch, **changes):
    monkeypatch.setattr(llm, "settings", dataclasses.replace(settings, **changes))


@pytest.fixture
def cloud(monkeypatch):
    _setup(monkeypatch, llm_provider="auto", cloud_url="https://contoh.test/v1",
          cloud_key="kunci-uji", cloud_model="model-awan")


def test_cloud_mati_bila_tanpa_kunci(monkeypatch):
    _setup(monkeypatch, cloud_key="")
    assert llm.cloud_active() is False


def test_cloud_mati_bila_provider_lokal(monkeypatch):
    _setup(monkeypatch, llm_provider="lokal", cloud_url="https://contoh.test/v1",
          cloud_key="kunci-uji", cloud_model="model-awan")
    assert llm.cloud_active() is False


def test_pakai_cloud_saat_aktif(monkeypatch, cloud):
    def never_called(*a, **k):
        pytest.fail("lokal tidak boleh dipanggil saat cloud sehat")

    monkeypatch.setattr(llm, "post_ollama", never_called)
    monkeypatch.setattr(llm, "_cloud", lambda *a, **k: "dari cloud")
    assert llm.chat([{"role": "user", "content": "halo"}], local_model="x", temperature=0.5,
                     max_tokens=70, local_timeout=10) == "dari cloud"


def test_fallback_ke_lokal_saat_cloud_gagal(monkeypatch, cloud):
    def fails(*a, **k):
        raise RuntimeError("kuota habis")

    monkeypatch.setattr(llm, "_cloud", fails)
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: {"message": {"content": "dari lokal"}})
    assert llm.chat([{"role": "user", "content": "halo"}], local_model="x", temperature=0.5,
                     max_tokens=70, local_timeout=10) == "dari lokal"


def test_tanpa_cloud_langsung_lokal(monkeypatch):
    _setup(monkeypatch, cloud_key="")
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: {"message": {"content": "lokal saja"}})
    assert llm.chat([{"role": "user", "content": "halo"}], local_model="x", temperature=0.5,
                     max_tokens=70, local_timeout=10) == "lokal saja"
