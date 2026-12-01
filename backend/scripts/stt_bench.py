"""Benchmark setelan Whisper pada sampel yang SAMA (sebelum vs sesudah).

    cd backend
    python -m scripts.stt_bench

Dua jenis uji:
1. Sintetis (data/stt/sintetis/, dibuat backend/data/tts-lab/riset/skrip/buat_audio_stt.py): naskah dibacakan F5
   dalam varian normal / pelan (−20 dB + derau) / cepat (1,2×). Rujukan = naskah → WER pasti. Karena suaranya
   sintetis, angka ini hanya untuk MEMBANDINGKAN setelan, bukan klaim akurasi pada manusia.
2. Rekaman manusia (aktris "f", Indonesian Emotional Speech, emosi sedih & netral), dikecilkan −24 dB untuk meniru
   bicara pelan. Tidak ada transkrip resmi, jadi diukur "kata yang masih tertangkap" dibanding transkrip volume
   normal dari setelan terkuat (beam 5, tanpa VAD). Mengukur kata yang HILANG saat pelan, bukan salah eja.

Rekaman uji tidak dikirim ke mana pun. Model yang dipakai hanya yang sudah ada di cache (base, small).
"""
from __future__ import annotations

import glob
import json
import re
import time
from pathlib import Path

import numpy as np

from app import audio
from app.transcribe import PROMPT_GAUL, PROMPT_LISAN
from scripts.stt_compare import align, words

DATA = Path("data")
FILLER = {"eee", "ee", "eh", "hmm", "hm", "em", "emm"}

CONFIGS = {
    # nama: (model, beam, vad, vad_threshold, prompt)
    "C0 sekarang (small, beam 2, VAD 0,5, gaul)": ("small", 2, True, 0.5, PROMPT_GAUL),
    "C1 beam 5": ("small", 5, True, 0.5, PROMPT_GAUL),
    "C2 beam 5 + VAD 0,3": ("small", 5, True, 0.3, PROMPT_GAUL),
    "C3 beam 5 + VAD 0,3 + prompt lisan": ("small", 5, True, 0.3, PROMPT_LISAN),
    "C4 base, beam 5 + VAD 0,3 + lisan": ("base", 5, True, 0.3, PROMPT_LISAN),
    "C5 beam 2 + VAD 0,3 + prompt lisan": ("small", 2, True, 0.3, PROMPT_LISAN),
}


def norm(t: str) -> list[str]:
    setara = {"nggak": "gak", "ngga": "gak", "enggak": "gak", "ga": "gak", "kalo": "kalau", "tau": "tahu",
              "udah": "sudah", "aja": "saja", "temen": "teman", "abis": "habis", "e": "eee", "ehh": "eee"}
    return [setara.get(w, w) for w in words(t)]


class Model:
    _cache: dict = {}

    @classmethod
    def get(cls, name: str):
        if name not in cls._cache:
            from faster_whisper import WhisperModel

            cls._cache[name] = WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=6)
        return cls._cache[name]


def run(cfg: tuple, y: np.ndarray) -> tuple[str, float]:
    name, beam, vad, thr, prompt = cfg
    t0 = time.perf_counter()
    segs, _ = Model.get(name).transcribe(
        y, language="id", beam_size=beam, vad_filter=vad, condition_on_previous_text=False, initial_prompt=prompt,
        vad_parameters={"min_silence_duration_ms": 400, "threshold": thr} if vad else None)
    text = " ".join(s.text.strip() for s in segs).strip()
    return text, time.perf_counter() - t0


def load(path: str) -> np.ndarray:
    return audio.decode_bytes(Path(path).read_bytes())


def sintetis() -> dict:
    files = sorted(glob.glob(str(DATA / "stt/sintetis/*_*.wav")))
    hasil = {}
    for nama, cfg in CONFIGS.items():
        rows = []
        for f in files:
            stem = Path(f).stem
            naskah, varian = stem.rsplit("_", 1)
            ref = norm((DATA / f"stt/sintetis/{naskah}.txt").read_text(encoding="utf-8"))
            y = load(f)
            text, dt = run(cfg, y)
            hyp = norm(text)
            err, salah = align(ref, hyp)
            fil = sum(w in FILLER for w in hyp) if naskah == "naskah4_lisan" else None
            rows.append({"file": stem, "varian": varian, "wer": err / max(1, len(ref)), "detik": dt,
                         "rtf": dt / (len(y) / 16000), "filler": fil, "teks": text, "salah": salah[:8]})
        hasil[nama] = rows
    return hasil


def manusia(n_per_emosi: int = 10) -> dict:
    clips = []
    for emo, folder in (("sedih", "03"), ("netral", "01")):
        clips += [(emo, f) for f in sorted(glob.glob(str(DATA / f"indo_actor/wav/Actor/f/{folder}/*.wav")))[:n_per_emosi]]
    rujukan_cfg = ("small", 5, False, 0.5, PROMPT_GAUL)
    hasil = {nama: [] for nama in CONFIGS}
    for emo, f in clips:
        y = load(f)
        ref = norm(run(rujukan_cfg, y)[0])
        pelan = (y * 10 ** (-24 / 20)).astype(np.float32)
        for nama, cfg in CONFIGS.items():
            hyp = norm(run(cfg, pelan)[0])
            err, _ = align(ref, hyp)
            hilang = max(0, len(ref) - len(hyp))
            hasil[nama].append({"clip": Path(f).name, "emosi": emo, "kata_rujukan": len(ref),
                                "selisih": err / max(1, len(ref)), "hilang": hilang})
    return hasil


def main() -> None:
    import sys

    if len(sys.argv) > 1:  # mis. "C0 C5": hanya setelan dengan awalan ini
        for k in [k for k in CONFIGS if k.split()[0] not in sys.argv[1:]]:
            del CONFIGS[k]
    t = sintetis()
    print("\n=== 1. Sintetis (WER, makin kecil makin baik) ===")
    print(f"{'setelan':40s} {'normal':>7s} {'pelan':>7s} {'cepat':>7s} {'rata':>7s} {'filler':>7s} {'RTF':>6s}")
    for nama, rows in t.items():
        by = {v: np.mean([r["wer"] for r in rows if r["varian"] == v]) for v in ("normal", "pelan", "cepat")}
        fil = [r["filler"] for r in rows if r["filler"] is not None]
        print(f"{nama:40s} {by['normal']:7.1%} {by['pelan']:7.1%} {by['cepat']:7.1%} "
              f"{np.mean(list(by.values())):7.1%} {np.mean(fil):7.1f} {np.mean([r['rtf'] for r in rows]):6.2f}")
    m = manusia()
    print("\n=== 2. Rekaman manusia dikecilkan −24 dB (selisih dari transkrip volume normal) ===")
    for nama, rows in m.items():
        s = {e: np.mean([r["selisih"] for r in rows if r["emosi"] == e]) for e in ("sedih", "netral")}
        print(f"{nama:40s} sedih {s['sedih']:6.1%}  netral {s['netral']:6.1%}  "
              f"kata hilang total {sum(r['hilang'] for r in rows)}")
    out = DATA / f"stt/hasil_bench{'_' + '_'.join(sys.argv[1:]) if len(sys.argv) > 1 else ''}.json"
    out.write_text(json.dumps({"sintetis": t, "manusia": m}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\nRincian per file: {out}")


if __name__ == "__main__":
    main()
