"""Bandingkan 3 cara membacakan pesan yang SAMA: D (baseline disetujui), P (jalur produksi saat ini: tiap
kalimat terpisah demi cache), E (pengendali ekspresi, tts/ekspresi.py). Plus patokan rekaman manusia (aktris f).

    cd backend/data/tts-lab
    .venv\\Scripts\\python.exe riset\\skrip\\banding_ekspresi.py            # semua
    .venv\\Scripts\\python.exe riset\\skrip\\banding_ekspresi.py seruan     # hanya uji seruan senang vs seru

Keluaran audio: contoh/banding/E/<kasus>_<D|P|E>.wav  — penilaian akhir tetap DENGAR sendiri.
Metrik (objektif, tapi BUKAN ukuran "natural" yang pasti):
- cocok     : F1 kata Whisper vs naskah (kejelasan; turun = ada kata hilang/bocor)
- jeda      : jumlah & rata-rata jeda ≥ 150 ms di dalam pesan
- reset     : rata-rata lompatan nada (semiton) melintasi jeda: nada 150 ms sesudah − 150 ms sebelum. Pembaca berita
              cenderung "mulai dari atas" tiap kalimat (reset besar & seragam); dibandingkan dengan rekaman manusia
- rentang   : rentang nada 10–90 persentil (semiton); terlalu sempit = datar
- waktu/GPU : detik membuat, detik CPU proses, puncak memori GPU (torch)
"""
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "tts"))
os.environ.setdefault("ECHO_TTS_MODEL_DIR", str(ROOT / "backend/data/tts-lab/model"))

import librosa  # noqa: E402
import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402

import ekspresi  # noqa: E402
import engine as eng  # noqa: E402

OUT = ROOT / "backend/data/tts-lab/contoh/banding/E"
K = lambda e, t: {"emosi": e, "teks": t}  # noqa: E731
KASUS = {
    "1_panjang_sedih": [K("sedih", "Aku ikut sedih dengernya."),
                        K("sedih", "Ribut sama keluarga itu berat, apalagi kalau kamu ngerasa nggak didengerin."),
                        K("netral", "Perasaan kamu wajar kok."),
                        K("netral", "Mungkin kasih jeda dulu, sebelum ngobrol lagi sama mereka."),
                        K("hangat", "Kamu nggak sendirian.")],
    "2_pendek": [K("netral", "Iya, aku ngerti kok.")],
    "3_santai": [K("netral", "Oh, jadi tadi kamu nonton film sama adik?"), K("netral", "Seru juga. Film apa?"),
                 K("hangat", "Kapan-kapan cerita lagi.")],
    "4_sedih": [K("sedih", "Duh… pasti nggak enak rasanya~"),
                K("netral", "Tapi satu presentasi yang kurang lancar, bukan berarti kamu gagal."),
                K("netral", "Malam ini istirahat dulu aja."), K("hangat", "Besok kita lihat lagi pelan-pelan.")],
    "5_senang": [K("senang", "Wah, selamat! Akhirnya kamu lulus sidang!"),
                 K("netral", "Wajar kalau badan kamu masih capek, seminggu ini kamu udah kerja keras banget."),
                 K("hangat", "Malam ini istirahat yang cukup. Kamu pantas dapetin itu.")],
    "6_interjeksi": [K("senang", "Wah! Asik banget dengernya!"),
                     K("netral", "Oh, jadi akhirnya kamu berani ngomong langsung ke dia."),
                     K("netral", "Hmm… itu langkah yang berani lho."), K("hangat", "Iya, aku ikut bangga.")],
    "7_ganti_emosi": [K("sedih", "Duh, minggu ini berat banget buat kamu."),
                      K("netral", "Tapi tadi kamu bilang dosennya muji slide kamu."),
                      K("senang", "Wah, itu keren banget!"), K("hangat", "Pelan-pelan aja, aku di sini.")],
}


# ------------------------------------------------------------------------------------------------- metrik
def _f0_st(y: np.ndarray, sr: int):
    y16 = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000)
    f0, v, prob = librosa.pyin(y16, fmin=120, fmax=500, sr=16000, frame_length=1024, hop_length=160)
    ok = v & (prob > 0.5) & np.isfinite(f0)
    st = np.full(len(f0), np.nan)
    st[ok] = 12 * np.log2(f0[ok] / 100)
    return st, len(y16) / 16000


def _jeda(y: np.ndarray, sr: int, min_dtk: float = 0.15) -> list[tuple[float, float]]:
    hop = int(0.01 * sr)
    n = len(y) // hop
    rms = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    sunyi = 20 * np.log10(rms / (rms.max() + 1e-12)) < -35
    bicara = np.flatnonzero(~sunyi)
    if bicara.size == 0:
        return []
    out, i = [], int(bicara[0])
    while i < bicara[-1]:
        if sunyi[i]:
            j = i
            while j < bicara[-1] and sunyi[j]:
                j += 1
            if (j - i) * 0.01 >= min_dtk:
                out.append((i * 0.01, j * 0.01))
            i = j
        i += 1
    return out


def ukur(y: np.ndarray, sr: int) -> dict:
    st, dur = _f0_st(y, sr)
    jeda = _jeda(y, sr)
    resets = []
    for a, b in jeda:
        ia, ib = int(a / 0.01), int(b / 0.01)
        sebelum = st[max(0, ia - 40):ia]
        sesudah = st[ib:ib + 40]
        sebelum, sesudah = sebelum[np.isfinite(sebelum)][-15:], sesudah[np.isfinite(sesudah)][:15]
        if len(sebelum) >= 5 and len(sesudah) >= 5:
            resets.append(float(np.median(sesudah) - np.median(sebelum)))
    v = st[np.isfinite(st)]
    return {"durasi": round(dur, 2), "n_jeda": len(jeda),
            "jeda_rata": round(float(np.mean([b - a for a, b in jeda])), 2) if jeda else 0.0,
            "reset_rata": round(float(np.mean(resets)), 2) if resets else None,
            "reset_sd": round(float(np.std(resets)), 2) if len(resets) > 1 else None,
            "rentang_st": round(float(np.percentile(v, 90) - np.percentile(v, 10)), 2) if v.size > 20 else None}


# ------------------------------------------------------------------------------------------------- 3 cara
def cara_D(e, kal):
    return e.bacakan(" ".join(f"[{k['emosi']}] {k['teks']}" for k in kal)), len(eng.parse_naskah(
        " ".join(f"[{k['emosi']}] {k['teks']}" for k in kal)))


def cara_P(e, kal):
    bagian, sr = [], 24000
    for k in kal:
        for p in eng.parse_naskah(f"[{k['emosi']}] {k['teks']}", gabung=False):
            w, sr = e.potongan(p)
            bagian.append(w)
    return (np.concatenate(bagian), sr), len(bagian)


def cara_E(e, kal):
    seg = ekspresi.rencanakan(kal)
    return e.bacakan_segmen(seg), len(seg)


def manusia(n: int = 8) -> dict:
    """Patokan: rekaman aktris f (netral, senang, sedih) yang berisi lebih dari satu kalimat."""
    hasil = []
    for kode in ("01", "02", "03"):
        files = sorted((ROOT / f"backend/data/indo_actor/wav/Actor/f/{kode}").glob("*.wav"))
        for f in files:
            y, sr = sf.read(f, dtype="float32")
            if len(y) / sr < 5:          # cari yang lebih dari satu kalimat
                continue
            m = ukur(y, sr)
            if m["n_jeda"]:
                hasil.append(m)
            if sum(1 for _ in hasil) >= n * (int(kode)):
                break
    keys = ("jeda_rata", "reset_rata", "reset_sd", "rentang_st")
    return {k: round(float(np.mean([h[k] for h in hasil if h[k] is not None])), 2) for k in keys} | {"n": len(hasil)}


def seruan(e) -> None:
    """Seruan saja: referensi senang (D) vs seru (E), 3 seed. Rentang & puncak nada di 0,8 dtk pertama."""
    kalimat = ["Wah, selamat! Akhirnya kamu lulus sidang!", "Wah! Asik banget dengernya!", "Wah, itu keren banget!"]
    print("\n=== Seruan: senang (D) vs seru (E) ===")
    for gaya in ("senang", "seru"):
        rentang, puncak, cocok = [], [], []
        for t in kalimat:
            for s in range(3):
                eng.SEED = 7 + s
                e.log.clear()
                y, sr = e._kalimat(eng.Kalimat(gaya, t))
                st, _ = _f0_st(y[: int(0.8 * sr)], sr)
                v = st[np.isfinite(st)]
                if v.size > 10:
                    rentang.append(np.percentile(v, 90) - np.percentile(v, 10))
                    puncak.append(np.percentile(v, 95))
                cocok.append(e.pemeriksa.kecocokan(y, sr, t)[0])
                sf.write(OUT / f"seruan_{gaya}_{kalimat.index(t)}_{s}.wav", y, sr)
        eng.SEED = 7
        print(f"  {gaya:7s} rentang nada 0,8 dtk pertama {np.mean(rentang):5.2f} st | puncak {np.mean(puncak):5.2f} st "
              f"(relatif 100 Hz) | cocok Whisper {np.mean(cocok):.2f}")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    e = eng.PersonalityEngine()
    if sys.argv[1:] == ["seruan"]:
        seruan(e)
        return
    hasil = {}
    for nama, kal in KASUS.items():
        teks = " ".join(k["teks"].replace("~", "") for k in kal)
        for cara, fn in (("D", cara_D), ("P", cara_P), ("E", cara_E)):
            torch.cuda.reset_peak_memory_stats()
            t0, c0 = time.perf_counter(), time.process_time()
            (y, sr), n_panggil = fn(e, kal)
            dt, cpu = time.perf_counter() - t0, time.process_time() - c0
            sf.write(OUT / f"{nama}_{cara}.wav", y, sr)
            m = ukur(y, sr) | {"cocok": round(e.pemeriksa.kecocokan(y, sr, teks)[0], 3), "panggilan_f5": n_panggil,
                               "detik": round(dt, 1), "cpu_detik": round(cpu, 1),
                               "gpu_mb": round(torch.cuda.max_memory_allocated() / 2**20)}
            hasil[f"{nama}_{cara}"] = m
            print(f"{nama:16s} {cara} {m}", flush=True)
    hasil["manusia"] = manusia()
    print("manusia", hasil["manusia"])
    (OUT / "hasil.json").write_text(json.dumps(hasil, indent=1), encoding="utf-8")
    seruan(e)


if __name__ == "__main__":
    main()
