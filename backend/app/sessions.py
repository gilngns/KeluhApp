"""Penyimpanan sesi 100% di RAM, dengan TTL dan penghapusan permanen.

Tidak ada database, tidak ada file. Audio mentah tidak pernah disimpan di sesi:
hanya hasil analisis (transkrip + skor) yang hidup sampai pengguna menekan
"Akhiri Sesi" atau TTL habis.
"""
from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field

from .config import settings


@dataclass
class Session:
    id: str
    created: float = field(default_factory=time.time)
    touched: float = field(default_factory=time.time)
    consent: dict | None = None  # {"version", "at"}: persetujuan mengirim audio (lihat app/consent.py)
    transcript: dict | None = None
    vocal: dict | None = None
    reframe: dict | None = None
    mirror: dict | None = None
    crisis: bool = False
    # Pesan untukmu: {"status", "sentences": [{"emosi","teks"}], "total", "audio": [bytes WAV per kalimat]}.
    # Audio hanya di RAM, tidak pernah ditulis ke disk, ikut terhapus di wipe().
    voice: dict | None = None
    # obrolan dengan Nuvo: (teks, segmen, PCM int16) tiap giliran cerita; hanya di RAM
    giliran: list = field(default_factory=list)
    obrolan: list = field(default_factory=list)  # (ucapan, jawaban Nuvo): ingatan obrolan, hanya di RAM
    terpakai: dict = field(default_factory=dict)  # rekaman balasan -> sudah berapa kali diputar
    belum_disuarakan: tuple | None = None  # (jawaban, ucapan) yang suaranya belum diambil browser
    draf: tuple | None = None  # (nomor, salinan, audio, tugas jawaban) yang disiapkan sebelum giliran selesai
    nomor_draf: int = 0
    ingatan: tuple | None = None  # (ringkasan cerita terakhir, kapan) dari riwayat di perangkat pengguna
    ingatan_dipakai: bool = False
    tanpa_suara: bool = False  # hasil obrolan tidak dibuatkan pesan suara

    def public(self) -> dict:
        return {
            "session_id": self.id,
            "created": self.created,
            "expires_in": max(0, int(self.touched + settings.session_ttl_seconds - time.time())),
            "transcript": self.transcript,
            "vocal": self.vocal,
            "reframe": self.reframe,
            "mirror": self.mirror,
            "crisis": self.crisis,
        }

    def wipe(self) -> None:
        self.giliran.clear()
        self.obrolan.clear()
        self.belum_disuarakan = self.draf = self.ingatan = None
        if self.voice:
            self.voice.get("audio", []).clear()
        self.consent = self.transcript = self.vocal = self.reframe = self.mirror = self.voice = None


class SessionStore:
    def __init__(self, ttl: int = settings.session_ttl_seconds, max_sessions: int = settings.max_sessions):
        self.ttl = ttl
        self.max = max_sessions
        self._data: dict[str, Session] = {}
        self._lock = threading.Lock()

    def create(self) -> Session:
        with self._lock:
            self._sweep_locked()
            if len(self._data) >= self.max:
                oldest = min(self._data.values(), key=lambda s: s.touched)
                self._delete_locked(oldest.id)
            s = Session(id=secrets.token_urlsafe(18))
            self._data[s.id] = s
            return s

    def get(self, sid: str) -> Session | None:
        with self._lock:
            s = self._data.get(sid)
            if s is None:
                return None
            if time.time() - s.touched > self.ttl:
                self._delete_locked(sid)
                return None
            s.touched = time.time()
            return s

    def delete(self, sid: str) -> bool:
        with self._lock:
            return self._delete_locked(sid)

    def sweep(self) -> int:
        with self._lock:
            return self._sweep_locked()

    def __len__(self) -> int:
        return len(self._data)

    # ---------------------------------------------------------------- internal
    def _delete_locked(self, sid: str) -> bool:
        s = self._data.pop(sid, None)
        if s is None:
            return False
        s.wipe()
        return True

    def _sweep_locked(self) -> int:
        now = time.time()
        dead = [k for k, s in self._data.items() if now - s.touched > self.ttl]
        for k in dead:
            self._delete_locked(k)
        return len(dead)


store = SessionStore()
