"""Pemanggil model bahasa: cloud (endpoint ala-OpenAI) sebagai utama bila diatur, dengan cadangan Ollama lokal.

Dua pemakai: kartu hasil (reframe.call_llm) dan jawaban obrolan (sahut.jawab). Keduanya lewat `balas()`:
coba cloud dulu bila aktif, lalu jatuh ke Ollama lokal kalau cloud gagal/kuota habis/timeout — jadi aplikasi
tidak pernah mati.

PRIVASI: saat cloud aktif, isi cerita (transkrip & tulisan) dikirim ke layanan pihak ketiga yang diatur di
ECHO_CLOUD_URL. Teks persetujuan (ruang/api.js) dan halaman Tentang menyebut ini. Isi cerita tidak pernah dicatat
di log, baik saat berhasil maupun gagal.
"""
from __future__ import annotations

import json
import logging
import urllib.request

from .config import settings

log = logging.getLogger("echomirror.llm")


def post_ollama(path: str, payload: dict, timeout: float) -> dict:
    """POST ke Ollama lokal (dipakai juga oleh warmup & panaskan)."""
    req = urllib.request.Request(
        settings.ollama_url.rstrip("/") + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL dari config lokal)
        return json.loads(resp.read().decode())


def awan_aktif() -> bool:
    """True bila jawaban harus dicoba ke cloud dulu."""
    return settings.llm_provider in ("awan", "auto") and bool(settings.cloud_key) and bool(settings.cloud_url) and bool(settings.cloud_model)


def _awan(messages: list[dict], *, model: str, suhu: float, maks_token: int,
          top_p: float | None, json_mode: bool, timeout: float) -> str:
    body: dict = {"model": model, "messages": messages, "temperature": suhu, "max_tokens": maks_token}
    if top_p is not None:
        body["top_p"] = top_p
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    # Model Claude (mis. Haiku 5.5) default "mikir" dulu; untuk tugas terstruktur di sini thinking cuma
    # menghabiskan jatah token (kartu balik kosong, lalu jatuh ke detektor pola yang kasar) tanpa menambah
    # kualitas. Matikan untuk model Claude; model lain tidak mengenal param ini jadi tidak dikirimi.
    if "claude" in model.lower():
        body["thinking"] = {"type": "disabled"}
    req = urllib.request.Request(
        settings.cloud_url.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + settings.cloud_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 (URL dari config)
        data = json.loads(resp.read().decode())
    return data["choices"][0]["message"]["content"]


def balas(messages: list[dict], *, model_lokal: str, suhu: float, maks_token: int, timeout_lokal: float,
          top_p: float | None = None, seed: int | None = None, num_ctx: int | None = None,
          repeat_penalty: float | None = None, format_schema: dict | None = None,
          model_awan: str | None = None, timeout_awan: float | None = None) -> str:
    """Kembalikan teks jawaban model. Coba cloud dulu (bila aktif), lalu Ollama lokal sebagai cadangan.

    format_schema: skema JSON untuk kartu — di lokal jadi `format` Ollama, di cloud jadi response_format json_object."""
    if awan_aktif():
        try:
            teks = _awan(messages, model=model_awan or settings.cloud_model, suhu=suhu, maks_token=maks_token,
                         top_p=top_p, json_mode=format_schema is not None, timeout=timeout_awan or settings.cloud_timeout)
            if teks and teks.strip():
                return teks
            # content kosong/null (mis. jatah token habis sebelum teks selesai): pakai lokal, jangan balik kosong
            log.warning("Model awan balik kosong, pakai model lokal")
        except Exception as exc:  # noqa: BLE001 - jatuh ke lokal; isi cerita tidak dicatat
            log.warning("Model awan gagal (%s), pakai model lokal", type(exc).__name__)

    opts: dict = {"temperature": suhu, "num_predict": maks_token}
    if top_p is not None:
        opts["top_p"] = top_p
    if seed is not None:
        opts["seed"] = seed
    if num_ctx is not None:
        opts["num_ctx"] = num_ctx
    if repeat_penalty is not None:
        opts["repeat_penalty"] = repeat_penalty
    payload: dict = {"model": model_lokal, "stream": False, "keep_alive": settings.ollama_keep_alive,
                     "messages": messages, "options": opts}
    if format_schema is not None:
        payload["format"] = format_schema
    data = post_ollama("/api/chat", payload, timeout_lokal)
    return data.get("message", {}).get("content", "")
