"""TASK 10A-L3: penyusun protokol (DRAF) dan daftar unit. Hanya pengindeksan: tanpa training, inferensi, atau metrik.

  python -m ml.protokol_l3            # menulis protokol_l3_draf.json + unit_l3_draf.npz (ditolak bila sudah ada)
  python -m ml.protokol_l3 --periksa  # membangun ulang di memori dan membandingkan dengan berkas yang ada

Status berkas = draf. Hal yang masih menunggu persetujuan dicatat di `usulan_revisi`; protokol baru dikunci
(protokol_l3_v1.json) setelah keputusan itu diambil.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import sys
import zlib
from collections import Counter
from pathlib import Path

import numpy as np

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
from ml import audit_emb_whisper as W  # noqa: E402

DIR = AKAR / "data" / "eksperimen" / "eval_ser" / "l3_rencana_v1"
F_PRO, F_UNIT = "protokol_l3_draf.json", "unit_l3_draf.npz"
SEED_ROTASI = (42, 7, 2027, 11, 123)
N_PER_KELAS = {1: 6, 2: 3, 3: 2}
N_DRAW_USULAN = 5                       # draw 0 = rancangan disetujui; draw 1..4 = usulan revisi
DIBUANG = ("1006_TIE_HAP_XX", "1006_TIE_NEU_XX", "1013_WSI_DIS_XX", "1013_WSI_SAD_XX")
BERKAS_KUNCI = ("ml/protokol_l3.py", "ml/audit_emb_whisper.py", "ml/eval_ser.py", "ml/loso_ser.py",
                "ml/train_emotion.py", "app/features.py", "app/audio.py")
ARTEFAK = ("data/eksperimen/eval_ser/emb_whisper_base_v1/emb_whisper_base_v1.npz",
           "data/eksperimen/eval_ser/emb_whisper_base_v1/tabel_unit.npz",
           "data/eksperimen/eval_ser/emb_whisper_base_v1/manifest.json",
           "data/eksperimen/eval_ser/fitur_v1.npz",
           "data/eksperimen/eval_ser/l3_rencana_v1/transkrip_indowave_small.jsonl")


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def wajib(ok: bool, pesan: str) -> None:
    if not ok:
        raise SystemExit(f"DIHENTIKAN: {pesan}")


def rotasi() -> list[dict]:
    spk = [f"{i:02d}" for i in range(1, 11)]
    o = [spk[i] for i in np.random.default_rng(42).permutation(10)]
    out = []
    for r in range(5):
        urut = [o[(2 * r + j) % 10] for j in range(10)]
        out.append({"rotasi": r, "seed_sampling": SEED_ROTASI[r], "uji": sorted(urut[:4]), "pool": sorted(urut[4:8]),
                    "val": sorted(urut[8:])})
    return out


def bangun():
    c = W.muat()
    nama = np.array([Path(str(p)).stem for p in c.tab["path"]])
    iw = c.ds == "indowave"
    en = np.isin(c.ds, ("crema", "ravdess"))
    buang = np.flatnonzero(en & np.isin(nama, DIBUANG))
    wajib(len(buang) == 4 and set(c.split[buang]) == {"latih"}, f"unit konflik tidak seperti audit: {len(buang)}")
    U = {"latih_inggris": np.setdiff1d(np.flatnonzero(en & (c.split == "latih")), buang),
         "dibuang_konflik_label": buang,
         "val_inggris": np.flatnonzero(en & (c.split == "val")),
         "uji_inggris": np.flatnonzero(en & (c.split == "uji")),
         "uji_aktor_f": np.flatnonzero(c.spk == "indo_actor_f"),
         "uji_aktor_m": np.flatnonzero(c.spk == "indo_actor_m"),
         "uji_inesco": np.flatnonzero(c.ds == "inesco")}
    unit_spk = {s: np.flatnonzero(iw & (c.spk == f"indowave_{s}")) for s in (f"{i:02d}" for i in range(1, 11))}
    for s, u in unit_spk.items():
        wajib(len(u) == 24 and len(set(c.fi[u])) == 24 and set(Counter(c.tgt[u]).values()) == {6},
              f"penutur IndoWave {s} tidak 24 file seimbang")
    rot = rotasi()
    sets, arrays = [{"id": "k0", "sel": "dasar", "rotasi": None, "k": 0, "subset": [], "draw": 0, "status": "disetujui"}], {}
    arrays["set_k0"] = np.array([], np.int64)
    for R in rot:
        r = R["rotasi"]
        for peran in ("uji", "val", "pool"):
            U[f"r{r}_indowave_{peran}"] = np.sort(np.concatenate([unit_spk[s] for s in R[peran]]))
        for k in (1, 2, 3):
            for sub in itertools.combinations(R["pool"], k):
                tag = "-".join(sub)
                # C2: semua file tiap penutur (tanpa sampling)
                sid = f"C2_r{r}_k{k}_{tag}"
                arrays["set_" + sid] = np.sort(np.concatenate([unit_spk[s] for s in sub]))
                sets.append({"id": sid, "sel": "C2", "rotasi": r, "k": k, "subset": list(sub), "draw": 0,
                             "status": "disetujui"})
                # C1: anggaran tetap 24 file, seimbang kelas; k=1 memakai semua file (tidak ada pengacakan)
                for d in range(1 if k == 1 else N_DRAW_USULAN):
                    pilih = []
                    for s in sub:
                        for kelas in c.kelas:
                            calon = unit_spk[s][c.tgt[unit_spk[s]] == kelas]
                            calon = calon[np.argsort(nama[calon])]
                            kunci = zlib.crc32(f"L3|C1|r{r}|{tag}|d{d}|{s}|{kelas}".encode())
                            rng = np.random.default_rng([R["seed_sampling"], kunci])
                            pilih += rng.choice(calon, N_PER_KELAS[k], replace=False).tolist()
                    sid = f"C1_r{r}_k{k}_{tag}_d{d}"
                    arrays["set_" + sid] = np.sort(np.array(pilih, np.int64))
                    sets.append({"id": sid, "sel": "C1", "rotasi": r, "k": k, "subset": list(sub), "draw": d,
                                 "status": "disetujui" if d == 0 else "usulan_revisi"})
    # ---------- gerbang kebocoran
    spk_dari = lambda u: set(c.spk[u].tolist())  # noqa: E731
    tetap_uji = np.concatenate([U["uji_inggris"], U["uji_aktor_f"], U["uji_aktor_m"], U["uji_inesco"]])
    wajib(not spk_dari(U["latih_inggris"]) & (spk_dari(U["val_inggris"]) | spk_dari(tetap_uji)), "penutur Inggris bocor")
    wajib(not spk_dari(U["val_inggris"]) & spk_dari(U["uji_inggris"]), "penutur val/uji Inggris beririsan")
    for R in rot:
        r = R["rotasi"]
        a, b, d_ = (spk_dari(U[f"r{r}_indowave_{p}"]) for p in ("uji", "val", "pool"))
        wajib(not (a & b or a & d_ or b & d_) and len(a | b | d_) == 10, f"peran penutur rotasi {r} tidak disjoint")
    for s in sets[1:]:
        u = arrays["set_" + s["id"]]
        r = s["rotasi"]
        wajib(set(u) <= set(U[f"r{r}_indowave_pool"]), f"{s['id']}: unit di luar pool")
        wajib(len(u) == (24 if s["sel"] == "C1" else 24 * s["k"]), f"{s['id']}: jumlah unit salah")
        wajib(len(set(Counter(c.tgt[u]).values())) == 1, f"{s['id']}: kelas tidak seimbang")
        wajib(len(spk_dari(u)) == s["k"], f"{s['id']}: jumlah penutur salah")
    for nm in ("uji_aktor_f", "uji_aktor_m", "uji_inesco"):
        wajib(not set(U[nm]) & set(U["latih_inggris"]), f"{nm} ada di latih")
    wajib(len(U["latih_inggris"]) == 4060 and len(U["uji_inesco"]) == 2623, "jumlah unit tak terduga")
    unit = {**U, **arrays}
    ringkas = {k: {"unit": int(len(v)), "file": int(len(set(c.fi[v].tolist()))),
                   "kelas_unit": {str(a): int(b) for a, b in sorted(Counter(c.tgt[v].tolist()).items())}}
               for k, v in U.items()}
    n_set = Counter((s["sel"], s["status"]) for s in sets)
    pro = {
        "nama": "protokol_l3_draf", "status": "DRAF - belum dikunci; menunggu keputusan atas usulan_revisi",
        "disetujui": {
            "lengan": {"W_mean": 512, "W_mean_std": 1024, "fitur_lama_100": 100},
            "kepala": "StandardScaler (tanpa bobot, fit pada baris latih set) + LogisticRegression(max_iter=5000)",
            "class_weight": "balanced", "grid_C": [1e-5, 3e-5, 1e-4, 3e-4, 1e-3],
            "perluasan_grid": "bila C terpilih = 1e-5 pada >= separuh kombinasi satu lengan: tambah 3e-6 dan 1e-6",
            "C1": {"anggaran_unit": 24, "per_kelas_per_penutur": {str(k): v for k, v in N_PER_KELAS.items()},
                   "pangsa_bobot_indonesia": 0.12},
            "C2": {"unit": "semua 24 per penutur", "bobot": 1},
            "unit_konflik_dikeluarkan_dari_latih": list(DIBUANG),
            "uji_saja": ["indo_actor_f", "indo_actor_m", "inesco (4 penutur)"],
            "agregasi": "eval_ser.prob_per_file (bobot energi RMS), BA argmax per file",
            "kriteria": {"metrik_utama": "BA 4 kelas, penutur IndoWave uji; rata atas subset lalu atas rotasi",
                         "H1": "sel C1: BA(k=3) - BA(k=1) >= +0.05 dan positif pada >= 4 dari 5 rotasi",
                         "H2": "sel C2: BA(k=3) - BA(k=0) >= +0.10 dan positif pada >= 4 dari 5 rotasi",
                         "H3": "W-mean atau W-mean+std (terpilih val) - fitur lama >= +0.05 pada k=3, >= 4 dari 5 rotasi",
                         "H4": "BA uji Inggris k=3 tidak turun > 0.03 dari k=0",
                         "keputusan": "berhasil: (H1 atau H2) dan H3 dan H4; sebagian: (H2 atau H1) tanpa H3; selain itu gagal"},
        },
        "usulan_revisi": {
            "R1_seleksi_per_rotasi": "C dipilih per (rotasi, sel, lengan, k) hanya dari val rotasi itu",
            "R2_grid_fitur_lama": "grid fitur lama 100 = [1e-3, 1e-2, 1e-1, 1, 10] (jumlah nilai sama)",
            "R3_lengan_utama": "lengan Whisper utama per sel = skor seleksi val rata-rata tertinggi (k=1..3); seri: W_mean",
            "R4_sel_H3_H4": "H3 dan H4 dinilai pada sel yang sama dengan H yang lolos (H1: C1, H2: C2)",
            "R5_keputusan": "'sebagian' juga mensyaratkan H4",
            "R6_pangsa_12": "bobot eksplisit, class_weight=None: dalam tiap kelas Indonesia 12%, tiap kelas total 25%",
            "R7_draw_C1": "k=2 dan k=3 sel C1 memakai rata-rata 5 draw (d0..d4)",
            "R8_penutur": "H1 dan H2 juga mensyaratkan selisih positif pada >= 8 dari 10 penutur; CI bootstrap per penutur",
            "R9_klaim": "kesimpulan IndoWave dibatasi pada 'penutur baru, kalimat yang sama'; aktor dan INESCO 3 kelas "
                        "dilaporkan sebagai uji kalimat lain (deskriptif)",
        },
        "rotasi": rot,
        "jenis_kelamin_indowave": "ganjil = laki-laki, genap = perempuan (File Naming Guidelines)",
        "sampling": "C1: rng = default_rng([seed_rotasi, crc32('L3|C1|r{r}|{subset}|d{draw}|{penutur}|{kelas}')]), pilih "
                    "tanpa pengembalian dari unit penutur-kelas yang diurutkan menurut nama file",
        "sets": sets,
        "jumlah_set": {f"{a}|{b}": int(n) for (a, b), n in sorted(n_set.items())},
        "ringkas_unit": ringkas,
        "gerbang_sebelum_run": [
            "G1 hash kode, artefak, dan berkas unit sama dengan protokol",
            "G2 reproduksi L2 'tanpa data Indonesia' (W_mean_std, C=1e-3, balanced, 4 unit konflik masih ikut): "
            "uji Inggris 0.647, INESCO 0.345, aktor m 0.279 (toleransi 0.0005)",
            "G3 penutur antarperan disjoint, aktor dan INESCO tidak di latih"],
        "penyimpanan": {"folder": "data/eksperimen/eval_ser/l3_hasil_v1 (ditolak bila sudah ada)",
                        "berkas": ["fit.jsonl (satu baris per fit, bisa dilanjutkan)",
                                   "seleksi.json (ditulis sebelum uji dibuka)", "prediksi_uji.npz",
                                   "laporan.json", "laporan.md"]},
        "sidik_kode": {k: sha(AKAR / k) for k in BERKAS_KUNCI},
        "sidik_artefak": {k: sha(AKAR / k) for k in ARTEFAK},
    }
    return pro, unit


def sha_unit(unit: dict) -> str:
    h = hashlib.sha256()
    for k in sorted(unit):
        h.update(k.encode())
        h.update(np.asarray(unit[k], np.int64).tobytes())
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--periksa", action="store_true")
    ap.add_argument("--dir", type=Path, default=DIR)
    a = ap.parse_args(argv)
    pro, unit = bangun()
    pro["sha_unit"] = sha_unit(unit)
    p, u = a.dir / F_PRO, a.dir / F_UNIT
    if a.periksa:
        lama = json.loads(p.read_text(encoding="utf-8"))
        with np.load(u) as z:
            isi = {k: z[k] for k in z.files}
        wajib(sha_unit(isi) == lama["sha_unit"] == pro["sha_unit"], "daftar unit tidak tereproduksi")
        wajib(json.loads(json.dumps(pro)) == lama, "isi protokol tidak tereproduksi")
        print("PERIKSA LULUS: protokol dan daftar unit tereproduksi persis; gerbang kebocoran lolos.")
        return
    wajib(not p.exists() and not u.exists(), "berkas draf sudah ada (tidak ditimpa)")
    a.dir.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(u, **{k: np.asarray(v, np.int64) for k, v in unit.items()})
    with open(p, "x", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=1, ensure_ascii=False)
    print("Ditulis:", p.name, sha(p)[:16], "|", u.name, "| sha_unit", pro["sha_unit"][:16])
    print("Jumlah set:", pro["jumlah_set"])
    for k in ("latih_inggris", "dibuang_konflik_label", "val_inggris", "uji_inggris", "uji_aktor_f", "uji_aktor_m",
              "uji_inesco", "r0_indowave_uji", "r0_indowave_val", "r0_indowave_pool"):
        print(f"  {k:24} {pro['ringkas_unit'][k]}")


if __name__ == "__main__":
    main()
