"""Persetujuan sebelum audio diproses, dicatat pada sesi (RAM, ikut terhapus bersama sesi).

Server tidak bisa membuktikan seseorang membaca teksnya. Yang ditegakkan: tidak ada audio yang diterima
untuk sesi yang belum menyatakan setuju secara eksplisit pada versi teks yang SEDANG berlaku.
"""
from __future__ import annotations

import time

from fastapi import HTTPException

from .sessions import Session, store

# Samakan dengan CONSENT_VERSION di frontend/public/ruang/api.js (diperiksa tests/test_consent.py).
# Naikkan setiap isi persetujuan berubah.
CONSENT_VERSION = "audio-20"

NO_SESSION = "Sesi tidak ditemukan atau sudah berakhir"
NOT_AGREED = "Setujui dulu pengiriman suara sebelum mengirim rekaman."
OUTDATED = "Isi persetujuan sudah diperbarui. Muat ulang halaman, lalu baca dan setujui lagi."


def record(session: Session, version: str, agree: bool) -> dict:
    if version != CONSENT_VERSION:
        raise HTTPException(409, OUTDATED)
    if agree is not True:
        raise HTTPException(400, NOT_AGREED)
    session.consent = {"version": version, "at": time.time()}
    return {"consent_version": version}


def problem(sid: str) -> tuple[int, str] | None:
    """None bila sesi boleh mengirim audio; selain itu (status HTTP, pesan)."""
    s = store.get(sid)
    if s is None:
        return 404, NO_SESSION
    if not s.consent or s.consent["version"] != CONSENT_VERSION:
        return 403, NOT_AGREED
    return None


def require(sid: str) -> Session:
    found = problem(sid)
    if found:
        raise HTTPException(*found)
    return store.get(sid)
