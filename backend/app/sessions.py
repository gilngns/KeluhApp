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
    consent: dict | None = None
    transcript: dict | None = None
    vocal: dict | None = None
    reframe: dict | None = None
    mirror: dict | None = None
    crisis: bool = False
    voice: dict | None = None
    giliran: list = field(default_factory=list)
    obrolan: list = field(default_factory=list)
    terpakai: dict = field(default_factory=dict)
    belum_disuarakan: tuple | None = None
    draf: tuple | None = None
    nomor_draf: int = 0
    ingatan: tuple | None = None
    ingatan_dipakai: bool = False
    tanpa_suara: bool = False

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
