"""Smoke test jalur inferensi kandidat. TANPA training: LogisticRegression.fit diblokir, classifier TIRUAN (bobot acak).

Memeriksa kesetaraan dengan ekstraksi L1 dan agregasi L3, rumus classifier terhadap sklearn, penanganan berbagai
format audio, penolakan audio hening/kosong/rusak, determinisme, dan simpan/muat model. Angka prediksi dari model
tiruan TIDAK bermakna dan tidak dilaporkan sebagai performa. Semua berkas sementara ditulis ke folder temp.

  python -m ml.ser_whisper_kandidat.uji_asap
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from app import audio as A
from app import features
from ml import eval_ser as E
from ml import loso_ser as L
from ml.ser_whisper_kandidat import inti

AKAR = Path(__file__).resolve().parents[2]
EMB = AKAR / "data" / "eksperimen" / "eval_ser" / "emb_whisper_base_v1"
CACHE = AKAR / "data" / "eksperimen" / "eval_ser" / "fitur_v1.npz"
hasil: list[str] = []


def lulus(teks: str) -> None:
    hasil.append(teks)
    print("  LULUS:", teks, flush=True)


def cek(ok: bool, pesan: str) -> None:
    if not ok:
        raise AssertionError(pesan)


def _terlarang(*a, **k):
    raise AssertionError("training tidak boleh terjadi pada smoke test")


def ffmpeg(*args) -> None:
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def tulis_wav(p: Path, y: np.ndarray, sr: int = 16000) -> None:
    import wave
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())


def model_tiruan() -> inti.ModelLinear:
    rng = np.random.default_rng(0)
    return inti.ModelLinear(rng.normal(0, 1, inti.N_EMB), rng.uniform(0.5, 2, inti.N_EMB),
                            rng.normal(0, 0.02, (4, inti.N_EMB)).astype(np.float32),
                            rng.normal(0, 0.1, 4).astype(np.float32))


def uji_kesetaraan(enc, tmp: Path, n_file: int = 40):
    with np.load(EMB / "emb_whisper_base_v1.npz", allow_pickle=False) as z:
        fi, mean, std = z["fi"], z["mean"], z["std"]
        baris = z["baris_cache"]
    t = np.load(EMB / "tabel_unit.npz", allow_pickle=False)
    with np.load(CACHE, allow_pickle=False) as z:
        X = z["X"]
    rng = np.random.default_rng(7)
    pilih = []
    for ds in ("crema", "ravdess", "indowave", "indo_actor", "inesco"):
        f_ds = np.unique(fi[t["dataset"] == ds])
        pilih += rng.choice(f_ds, n_file // 5, replace=False).tolist()
    banyak = [f for f, n in Counter(fi.tolist()).items() if n >= 4][:5]       # file panjang (banyak potongan)
    pilih = sorted(set(pilih + banyak))
    model = model_tiruan()
    n_unit, maks_p = 0, 0.0
    emb_semua, e_semua, f_semua = [], [], []
    for f in pilih:
        u = np.flatnonzero(fi == f)
        segs, info = inti.siapkan_audio(AKAR / str(t["path"][u[0]]))
        cek(len(segs) == len(u), f"jumlah potongan berbeda: {len(segs)} vs {len(u)}")
        emb, energi = inti.ekstrak(enc, segs)
        cek(np.array_equal(emb[:, :512], mean[u]) and np.array_equal(emb[:, 512:], std[u]),
            f"embedding tidak identik dengan L1: {t['path'][u[0]]}")
        cek(np.array_equal(energi, X[baris[u], E.RMS_IDX].astype(np.float64)), "energi berbeda dari cache fitur")
        n_unit += len(u)
        emb_semua.append(emb)
        e_semua.append(energi)
        f_semua += [int(f)] * len(u)
    lulus(f"embedding inferensi identik BIT dengan L1 dan energi identik dengan cache: {len(pilih)} file, "
          f"{n_unit} potongan (5 dataset, termasuk file multi-potongan)")
    emb, energi, f_semua = np.concatenate(emb_semua), np.concatenate(e_semua), np.array(f_semua)

    class Hib:                                     # antarmuka eval_ser.prob_per_file (matriks hibrida)
        classes_ = np.arange(4)

        def predict_proba(self, Xh):
            return model.predict_proba(Xh[:, 81:])

    Xh = np.zeros((len(emb), 81 + inti.N_EMB), np.float32)
    Xh[:, E.RMS_IDX] = energi
    Xh[:, 81:] = emb
    ids, P_ref = E.prob_per_file(Hib(), Xh, f_semua, np.arange(len(emb)), 4)
    P = model.predict_proba(emb)
    for j, f in enumerate(ids):
        m = f_semua == f
        maks_p = max(maks_p, float(np.abs(inti.agregasi(P[m], energi[m]) - P_ref[j]).max()))
    cek(maks_p < 1e-12, f"agregasi berbeda dari eval_ser: {maks_p}")
    lulus(f"agregasi per file sama dengan eval_ser.prob_per_file (selisih maks {maks_p:.1e})")
    return emb


def uji_rumus(emb: np.ndarray) -> None:
    """Objek sklearn dengan atribut diisi manual (tanpa fit) vs ModelLinear."""
    m = model_tiruan()
    sc = StandardScaler()
    sc.mean_, sc.scale_, sc.var_, sc.n_features_in_, sc.n_samples_seen_ = m.mean, m.scale, m.scale ** 2, inti.N_EMB, 1
    lr = LogisticRegression()
    lr.classes_, lr.coef_, lr.intercept_, lr.n_features_in_ = np.arange(4), m.coef, m.intercept, inti.N_EMB
    ref = lr.predict_proba(sc.transform(emb.copy()))
    d = float(np.abs(m.predict_proba(emb) - ref).max())
    cek(d < 1e-6, f"rumus classifier berbeda dari sklearn: {d}")
    lulus(f"rumus ModelLinear == StandardScaler + LogisticRegression sklearn (selisih maks {d:.1e}, tanpa fit)")


def uji_simpan(tmp: Path) -> Path:
    m = model_tiruan()
    folder = tmp / "model_tiruan"
    inti.simpan_model(folder, m, {"tiruan": True, "nama": "tiruan", "encoder": inti.sidik_encoder(),
                                  "versi": inti.versi()})
    m2, meta = inti.muat_model(folder)
    F = np.random.default_rng(1).normal(size=(5, inti.N_EMB)).astype(np.float32)
    cek(np.array_equal(m.predict_proba(F), m2.predict_proba(F)) and meta["kelas"] == list(inti.KELAS), "simpan/muat")
    try:
        inti.simpan_model(folder, m, {})
        raise AssertionError("folder tertimpa")
    except FileExistsError:
        pass
    try:
        inti.Kandidat(folder)
        raise AssertionError("model tiruan diterima")
    except RuntimeError:
        pass
    (folder / "model.npz").write_bytes((folder / "model.npz").read_bytes() + b"x")
    try:
        inti.muat_model(folder)
        raise AssertionError("checksum lolos")
    except RuntimeError:
        pass
    lulus("simpan/muat model: hasil identik, tidak menimpa, model tiruan ditolak tanpa izin, checksum rusak ditolak")
    folder2 = tmp / "model_tiruan2"
    inti.simpan_model(folder2, m, {"tiruan": True, "nama": "tiruan", "encoder": inti.sidik_encoder(),
                                   "versi": inti.versi()})
    return folder2


def uji_format(folder: Path, tmp: Path) -> None:
    k = inti.Kandidat(folder, izinkan_tiruan=True)
    t = np.load(EMB / "tabel_unit.npz", allow_pickle=False)
    dasar = AKAR / str(t["path"][np.flatnonzero((t["dataset"] == "indowave"))[0]])
    ref_segs, ref_info = inti.siapkan_audio(dasar)
    ref_emb, _ = inti.ekstrak(k.encoder, ref_segs)
    varian = {"mono16k_pcm16": ["-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le"],
              "stereo_kanal_sama": ["-ac", "2"], "sr8000": ["-ar", "8000"], "sr22050": ["-ar", "22050"],
              "sr44100": ["-ar", "44100"], "sr48000": ["-ar", "48000"], "float32": ["-c:a", "pcm_f32le"],
              "hening_2dtk_di_tepi": ["-af", "adelay=2000:all=1,apad=pad_dur=2"]}
    print("  kemiripan embedding terhadap berkas asli (deskriptif, bukan ukuran performa):")
    for nama, args in varian.items():
        p = tmp / f"{nama}.wav"
        ffmpeg("-i", dasar, *args, p)
        h = k.prediksi(p)
        cek(abs(sum(h["probabilitas"].values()) - 1) < 1e-9 and set(h["probabilitas"]) == set(inti.KELAS), nama)
        emb, _ = inti.ekstrak(k.encoder, inti.siapkan_audio(p)[0])
        cos = float(emb[0] @ ref_emb[0] / (np.linalg.norm(emb[0]) * np.linalg.norm(ref_emb[0])))
        print(f"    {nama:20} potongan {len(emb)}, dipakai {h['audio']['durasi_dipakai_dtk']:.2f} dtk "
              f"(asli {ref_info['durasi_dipakai_dtk']:.2f}), cosinus {cos:.4f}")
        if nama in ("float32",):
            cek(cos > 0.999, f"{nama}: embedding jauh berbeda")
    lulus("format: mono, stereo, 8/22,05/44,1/48 kHz, PCM16, float32, hening di tepi diproses tanpa galat")
    y = A.decode_file(dasar, 16000)
    tulis_wav(tmp / "satu_detik.wav", np.resize(A.trim_silence(y), 16000))
    cek(k.prediksi(tmp / "satu_detik.wav")["audio"]["n_potongan"] == 1, "1 detik")
    tulis_wav(tmp / "jeda_tengah.wav", np.concatenate([y, np.zeros(16000, np.float32), y]))
    cek(k.prediksi(tmp / "jeda_tengah.wav")["audio"]["n_potongan"] >= 1, "jeda tengah")
    tulis_wav(tmp / "panjang40.wav", np.resize(y, 40 * 16000))
    h = k.prediksi(tmp / "panjang40.wav")
    cek(h["audio"]["n_potongan"] == 6 and h["audio"]["terpotong_batas_6"]
        and any("6 potongan" in c for c in h["catatan"]), "40 detik")
    lulus(f"durasi: 1 dtk (1 potongan), jeda di tengah, 40 dtk (6 dari {h['audio']['n_jendela_tersedia']} jendela, "
          "diberi catatan)")
    tulis_wav(tmp / "nol.wav", np.zeros(32000, np.float32))
    tulis_wav(tmp / "pendek.wav", np.resize(A.trim_silence(y), int(0.15 * 16000)))
    (tmp / "kosong.wav").write_bytes(b"")
    (tmp / "acak.wav").write_bytes(np.random.default_rng(0).bytes(4000))
    (tmp / "terpotong.wav").write_bytes((tmp / "satu_detik.wav").read_bytes()[:30])
    (tmp / "header_saja.wav").write_bytes((tmp / "satu_detik.wav").read_bytes()[:44])
    for nama in ("nol", "pendek", "kosong", "acak", "terpotong", "header_saja", "tidak_ada"):
        try:
            k.prediksi(tmp / f"{nama}.wav")
            raise AssertionError(f"{nama}: seharusnya ditolak")
        except inti.AudioDitolak as exc:
            print(f"    ditolak {nama:12} -> {str(exc)[:70]}")
    lulus("audio hening total, terlalu pendek, kosong, acak, terpotong, hanya header, tidak ada: ditolak dengan pesan")
    a1, a2 = k.prediksi(dasar), k.prediksi(dasar)
    k2 = inti.Kandidat(folder, izinkan_tiruan=True)
    cek(a1 == a2 == k2.prediksi(dasar), "tidak deterministik")
    lulus("determinisme: dua panggilan dan dua instance encoder memberi keluaran identik")
    cli = subprocess.run([sys.executable, "-m", "ml.ser_whisper_kandidat.prediksi", "--model", str(folder),
                          "--izinkan-tiruan", str(dasar), str(tmp / "nol.wav")], capture_output=True, text=True,
                         cwd=str(AKAR), encoding="utf-8")
    cek(cli.returncode == 1 and "DITOLAK" in cli.stdout and "label" in cli.stdout, f"CLI: {cli.stderr[-300:]}")
    lulus("CLI prediksi: berkas sah diproses, berkas hening ditolak, kode keluar 1")


def main() -> int:
    LogisticRegression.fit = _terlarang
    cek(features.SR == 16000 and L is not None, "konfigurasi")
    with tempfile.TemporaryDirectory(prefix="uji_ser_") as t:
        tmp = Path(t)
        enc = inti.muat_encoder()
        print("Kesetaraan dengan ekstraksi L1 dan agregasi L3…")
        emb = uji_kesetaraan(enc, tmp)
        uji_rumus(emb)
        print("Simpan/muat…")
        folder = uji_simpan(tmp)
        print("Format, durasi, penolakan, determinisme…")
        uji_format(folder, tmp)
    print(f"\nSMOKE TEST LULUS ({len(hasil)} kelompok). Classifier tiruan: tidak ada angka performa.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
