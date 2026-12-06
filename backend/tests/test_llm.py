"""Dispatcher model bahasa: cloud dulu bila diatur, lalu Ollama lokal sebagai cadangan."""
import dataclasses

import pytest

from app import llm
from app.config import settings


def _atur(monkeypatch, **ubah):
    """settings itu frozen; ganti nama `settings` di modul llm dengan salinan yang diubah."""
    monkeypatch.setattr(llm, "settings", dataclasses.replace(settings, **ubah))


@pytest.fixture
def awan(monkeypatch):
    _atur(monkeypatch, llm_provider="auto", cloud_url="https://contoh.test/v1",
          cloud_key="kunci-uji", cloud_model="model-awan")


def test_cloud_mati_bila_tanpa_kunci(monkeypatch):
    _atur(monkeypatch, cloud_key="")
    assert llm.awan_aktif() is False


def test_cloud_mati_bila_provider_lokal(monkeypatch):
    _atur(monkeypatch, llm_provider="lokal", cloud_url="https://contoh.test/v1",
          cloud_key="kunci-uji", cloud_model="model-awan")
    assert llm.awan_aktif() is False


def test_pakai_cloud_saat_aktif(monkeypatch, awan):
    def jangan(*a, **k):
        pytest.fail("lokal tidak boleh dipanggil saat cloud sehat")

    monkeypatch.setattr(llm, "post_ollama", jangan)
    monkeypatch.setattr(llm, "_awan", lambda *a, **k: "dari cloud")
    assert llm.balas([{"role": "user", "content": "halo"}], model_lokal="x", suhu=0.5,
                     maks_token=70, timeout_lokal=10) == "dari cloud"


def test_fallback_ke_lokal_saat_cloud_gagal(monkeypatch, awan):
    def gagal(*a, **k):
        raise RuntimeError("kuota habis")

    monkeypatch.setattr(llm, "_awan", gagal)
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: {"message": {"content": "dari lokal"}})
    assert llm.balas([{"role": "user", "content": "halo"}], model_lokal="x", suhu=0.5,
                     maks_token=70, timeout_lokal=10) == "dari lokal"


def test_tanpa_cloud_langsung_lokal(monkeypatch):
    _atur(monkeypatch, cloud_key="")
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: {"message": {"content": "lokal saja"}})
    assert llm.balas([{"role": "user", "content": "halo"}], model_lokal="x", suhu=0.5,
                     maks_token=70, timeout_lokal=10) == "lokal saja"
