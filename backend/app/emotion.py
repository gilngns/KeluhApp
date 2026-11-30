"""Inferensi emosi & skor tekanan vokal dari model hasil training sendiri.

Model (ml/train_emotion.py) memprediksi 7 emosi dasar per potongan 3 detik. Skor tekanan
vokal 0–100 = jumlah probabilitas emosi x bobot "ketegangan" emosi tersebut, dirata-rata
per potongan (dibobot energi suara). Hasilnya juga berupa timeline untuk grafik.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field

import numpy as np

from . import features
from .config import settings

log = logging.getLogger("echomirror.emotion")

LABELS = ["neutral", "happy", "sad", "angry", "fear", "disgust", "surprise"]
LABEL_ID = {
    "neutral": "Netral", "happy": "Senang", "sad": "Sedih", "angry": "Marah",
    "fear": "Cemas/Takut", "disgust": "Jengkel", "surprise": "Terkejut",
}
# Seberapa besar tiap emosi menyumbang "tekanan vokal" (0–1).
STRESS_WEIGHT = {
    "neutral": 0.10, "happy": 0.05, "sad": 0.60, "angry": 0.90,
    "fear": 1.00, "disgust": 0.70, "surprise": 0.40,
}


@dataclass
class VocalResult:
    stress: float  # 0–100
    emotions: dict[str, float]  # label -> probabilitas rata-rata
    dominant: str
    timeline: list[dict] = field(default_factory=list)
    source: str = "model"  # "model" | "heuristic"
    duration: float = 0.0

    def to_dict(self) -> dict:
        return {
            "stress": round(self.stress, 1),
            "emotions": {k: round(v, 4) for k, v in self.emotions.items()},
            "dominant": self.dominant,
            "dominant_label": LABEL_ID.get(self.dominant, self.dominant),
            "timeline": self.timeline,
            "source": self.source,
            "duration": round(self.duration, 2),
        }


def stress_from_probs(probs: dict[str, float]) -> float:
    return 100.0 * sum(STRESS_WEIGHT.get(k, 0.3) * p for k, p in probs.items())


class EmotionModel:
    def __init__(self, path=settings.emotion_model_path):
        self.path = path
        self._bundle = None
        self._lock = threading.Lock()
        self._tried = False

    def _load(self):
        with self._lock:
            if self._tried:
                return self._bundle
            self._tried = True
            try:
                import joblib

                bundle = joblib.load(self.path)
                if bundle.get("feature_version") != features.FEATURE_VERSION:
                    log.warning("Versi fitur model %s != %s; pakai heuristik",
                                bundle.get("feature_version"), features.FEATURE_VERSION)
                    return None
                self._bundle = bundle
                log.info("Model emosi dimuat: %s (%s)", self.path, bundle.get("model_name"))
            except FileNotFoundError:
                log.warning("Model emosi belum ada di %s; pakai heuristik prosodi", self.path)
            except Exception:  # pragma: no cover
                log.exception("Gagal memuat model emosi")
            return self._bundle

    @property
    def ready(self) -> bool:
        return self._load() is not None

    def info(self) -> dict:
        b = self._load()
        if b is None:
            return {"source": "heuristic"}
        return {"source": "model", "model_name": b.get("model_name"), "trained_at": b.get("trained_at"),
                "n_features": len(b.get("feature_names", [])), "metrics": b.get("metrics", {})}

    # ------------------------------------------------------------------ predict
    def analyze(self, y: np.ndarray, sr: int = features.SR) -> VocalResult:
        segs = list(features.segments(y, sr, settings.segment_seconds))
        X = np.stack([features.extract(s, sr) for _, s in segs])
        energy = np.array([float(np.sqrt(np.mean(s.astype(np.float64) ** 2))) for _, s in segs])
        bundle = self._load()
        if bundle is not None:
            pipe = bundle["pipeline"]
            labels = [str(lab) for lab in bundle["labels"]]
            P = pipe.predict_proba(X)
            source = "model"
        else:
            labels = LABELS
            P = np.stack([_heuristic_probs(x) for x in X])
            source = "heuristic"

        # potongan yang nyaris hening tidak ikut menentukan
        w = energy / (energy.max() + 1e-9)
        w = np.where(w < 0.15, 0.0, w)
        if w.sum() == 0:
            w = np.ones_like(w)
        avg = (P * w[:, None]).sum(0) / w.sum()
        probs = {lab: float(p) for lab, p in zip(labels, avg)}

        timeline = []
        for (t, _), row, wi in zip(segs, P, w):
            pr = {lab: float(p) for lab, p in zip(labels, row)}
            top = max(pr, key=pr.get)
            timeline.append({
                "t": round(t, 2),
                "stress": round(stress_from_probs(pr), 1),
                "emotion": top,
                "silent": bool(wi == 0.0),
            })
        dominant = max(probs, key=probs.get)
        return VocalResult(
            stress=float(np.clip(stress_from_probs(probs), 0, 100)),
            emotions=probs, dominant=dominant, timeline=timeline,
            source=source, duration=y.size / sr,
        )


def _sig(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def _heuristic_probs(x: np.ndarray) -> np.ndarray:
    """Cadangan bila model belum dilatih: tebak 'arousal' dari prosodi.

    Bukan klasifikasi sungguhan — hanya agar aplikasi tetap berjalan saat development.
    """
    f = dict(zip(features.FEATURE_NAMES, x))
    pitch_var = f["f0_std"] / (f["f0_mean"] + 1e-6) if f["f0_mean"] > 0 else 0.0
    loud_var = f["rms_std"] / (f["rms_mean"] + 1e-6)
    arousal = _sig(6 * (pitch_var - 0.12)) * 0.5 + _sig(3 * (loud_var - 0.8)) * 0.3 + _sig(
        (f["centroid_mean"] - 1500) / 400) * 0.2
    low = 1 - arousal
    p = {
        "neutral": 0.55 * low, "sad": 0.30 * low, "happy": 0.15 * low,
        "angry": 0.30 * arousal, "fear": 0.40 * arousal, "surprise": 0.15 * arousal,
        "disgust": 0.15 * arousal,
    }
    v = np.array([p[k] for k in LABELS], dtype=np.float64)
    return v / v.sum()


emotion_model = EmotionModel()
