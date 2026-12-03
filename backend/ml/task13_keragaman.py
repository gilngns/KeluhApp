"""TASK 13: apakah data kedua aktor Indonesia (banyak kalimat) di latih memperbaiki recall positif lintas korpus?

A = model kandidat C2 yang sudah ada (tidak dilatih ulang). B = baris latih C2 + seluruh potongan kedua aktor,
resep sama (embedding Whisper Base mean+std L1, StandardScaler, LogisticRegression C=0.001, bobot kelas seimbang,
fungsi latih L3). Satu fit, tanpa seleksi apa pun. Terisolasi di data/eksperimen/ser_kandidat_whisper_v1/TASK13/.

Urutan (tiap langkah menolak menimpa):
  python -m ml.task13_keragaman --transkrip --maks-detik 540   # transkripsi aktor (audit kalimat); ulangi s.d. selesai
  python -m ml.task13_keragaman --validasi                     # manifest + pemeriksaan kebocoran
  python -m ml.task13_keragaman --kunci                        # protokol_task13.json (kriteria, sidik)
  python -m ml.task13_keragaman --jalankan                     # latih B, evaluasi A dan B
Transkrip hanya untuk audit kebocoran dan analisis; tidak pernah menjadi fitur atau mengubah label.
"""
from __future__ import annotations

import argparse
import csv
import difflib
import hashlib
import json
import os
import re
import struct
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from ml import kurva_data_indonesia_ser as K   # diimpor pertama: jumlah thread BLAS sama dengan run L3

import numpy as np  # noqa: E402

from app import audio as A  # noqa: E402
from app import features  # noqa: E402
from ml import eval_ser as E  # noqa: E402
from ml.ser_whisper_kandidat import inti  # noqa: E402

AKAR = Path(__file__).resolve().parent.parent
EV = AKAR / "data" / "eksperimen" / "eval_ser"
MODEL_A = AKAR / "data" / "eksperimen" / "ser_kandidat_whisper_v1" / "C2"
OUT = AKAR / "data" / "eksperimen" / "ser_kandidat_whisper_v1" / "TASK13"
XLS = AKAR / "data" / "inesco" / "INESCO Dataset" / "INESCO_sentences.xls"
KELAS = list(inti.KELAS)
POS, AKT = KELAS.index("positif"), KELAS.index("negatif_aktif")
C_TETAP = 0.001
IW_UTAMA = ("01", "06", "07", "08")          # uji tertahan C2 (rotasi 0)
IW_LAIN = ("02", "09", "10")                 # tidak dilatih di A/B; 02 & 09 dipakai memilih C pada L3; 10 tak dipakai
AMBANG_KALIMAT = 0.80
KRITERIA = {
    "K1": "recall positif INESCO: B - A >= +0.20",
    "K2": "BA INESCO: B - A >= +0.05",
    "K3": "BA IndoWave tertahan (01,06,07,08) dan BA Inggris uji: B - A >= -0.03",
    "K4": "tidak ada recall kelas selain positif yang turun > 0.10 pada INESCO, IndoWave tertahan, atau Inggris uji",
    "K5": "recall positif IndoWave tertahan: B - A >= -0.05",
    "keputusan": "sinyal positif: K1-K5 lulus; sinyal parsial: recall positif INESCO naik >= +0.05 dan K3 lulus, "
                 "tetapi tidak semua lulus; selain itu: tidak ada sinyal",
    "H2": "porsi prediksi negatif_aktif dikurangi porsi sebenarnya pada INESCO turun >= 0.05 (dilaporkan)",
    "asal_ambang": "K1, K2, dan batas Inggris diusulkan di laporan TASK 12 sebelum eksperimen ini; sisanya ditetapkan "
                   "di sini sebelum training",
}
ATURAN_KEBOCORAN = {
    "penutur": "tidak ada penutur himpunan evaluasi tertahan di latih B",
    "file": "tidak ada file, md5 audio, atau embedding yang sama antara latih B dan evaluasi tertahan",
    "kalimat": f"kalimat INESCO (>= 3 kata) dianggap tumpang tindih bila mirip >= {AMBANG_KALIMAT} dengan potongan kata "
               "transkrip aktor; bila file INESCO terdampak > 5 %: berhenti; bila > 0: laporkan juga metrik tanpa "
               "file terdampak. Kalimat IndoWave: sama",
}


class Gagal(SystemExit):
    pass


def wajib(ok: bool, pesan: str) -> None:
    if not ok:
        raise Gagal(f"DIHENTIKAN: {pesan}")


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t.lower())).strip()


# ------------------------------------------------------------------ pembaca XLS (OLE2/BIFF8) tanpa dependensi
def baca_kalimat_inesco(path: Path = XLS) -> dict[int, tuple[str, str]]:
    b = path.read_bytes()
    ss = 1 << struct.unpack_from("<H", b, 30)[0]
    nfat, dirstart = struct.unpack_from("<I", b, 44)[0], struct.unpack_from("<I", b, 48)[0]
    difat = list(struct.unpack_from("<109I", b, 76))
    sec = lambda i: b[(i + 1) * ss:(i + 2) * ss]  # noqa: E731
    fat = []
    for s in difat[:nfat]:
        fat += struct.unpack(f"<{ss // 4}I", sec(s))

    def rantai(s):
        out = []
        while s < 0xFFFFFFFA:
            out.append(sec(s))
            s = fat[s]
        return b"".join(out)

    d, wb = rantai(dirstart), None
    for i in range(0, len(d), 128):
        n = struct.unpack_from("<H", d, i + 64)[0]
        if d[i:i + max(n - 2, 0)].decode("utf-16le", "ignore") in ("Workbook", "Book"):
            wb = rantai(struct.unpack_from("<I", d, i + 116)[0])[:struct.unpack_from("<I", d, i + 120)[0]]
    wajib(wb is not None, "stream Workbook tidak ditemukan di XLS")
    rec, p = [], 0
    while p + 4 <= len(wb):
        t, n = struct.unpack_from("<HH", wb, p)
        rec.append((t, wb[p + 4:p + 4 + n]))
        p += 4 + n
    sst, sel = [], {}
    for k, (t, x) in enumerate(rec):
        if t == 0x00FC:
            blok, j = [x], k + 1
            while rec[j][0] == 0x003C:
                blok.append(rec[j][1])
                j += 1
            pos = [0, 8]

            def ambil(m):
                out = b""
                while m:
                    if pos[1] >= len(blok[pos[0]]):
                        pos[0], pos[1] = pos[0] + 1, 0
                    y = blok[pos[0]][pos[1]:pos[1] + m]
                    out += y
                    pos[1] += len(y)
                    m -= len(y)
                return out

            for _ in range(struct.unpack_from("<I", x, 4)[0]):
                panjang, flag = struct.unpack("<HB", ambil(3))
                kaya = struct.unpack("<H", ambil(2))[0] if flag & 8 else 0
                ext = struct.unpack("<I", ambil(4))[0] if flag & 4 else 0
                lebar, teks, sisa = flag & 1, [], panjang
                while sisa:
                    if pos[1] >= len(blok[pos[0]]):
                        pos[0], pos[1] = pos[0] + 1, 1
                        lebar = blok[pos[0]][0] & 1
                    w = 2 if lebar else 1
                    n_ = min(sisa, (len(blok[pos[0]]) - pos[1]) // w)
                    teks.append(blok[pos[0]][pos[1]:pos[1] + n_ * w].decode("utf-16le" if lebar else "latin-1"))
                    pos[1] += n_ * w
                    sisa -= n_
                ambil(kaya * 4 + ext)
                sst.append("".join(teks))
        elif t == 0x00FD:
            r, c, _, i = struct.unpack("<HHHI", x[:10])
            sel[(r, c)] = sst[i]
        elif t == 0x027E:
            r, c, _, v = struct.unpack("<HHHI", x[:10])
            val = v >> 2 if v & 2 else struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
            sel[(r, c)] = val / 100 if v & 1 else val
        elif t == 0x0203:
            r, c, _, val = struct.unpack("<HHHd", x[:14])
            sel[(r, c)] = val
    out = {}
    for r in sorted({k[0] for k in sel}):
        if isinstance(sel.get((r, 0)), (int, float)):
            out[int(sel[(r, 0)])] = (str(sel.get((r, 1), "")).strip(), str(sel.get((r, 2), "")).strip())
    wajib(sorted(out) == list(range(1, 601)), f"daftar kalimat INESCO tidak lengkap: {len(out)}")
    return out


# ------------------------------------------------------------------ data
def muat():
    cfg = json.loads((Path(__file__).parent / "ser_whisper_kandidat" / "konfigurasi_v1.json").read_text(encoding="utf-8"))
    pf = AKAR / cfg["protokol_l3"]
    wajib(sha(pf) == cfg["sha256_protokol_l3"], "protokol L3 berubah")
    pro = json.loads(pf.read_text(encoding="utf-8"))
    d = K.periksa(pro, pf.parent)
    s = next(x for x in pro["sets"] if x["id"] == cfg["pilihan_sel"]["C2"]["set"])
    c = d.c
    tr_a = d.latih_set(s)
    aktor = np.concatenate([d.unit["uji_aktor_f"], d.unit["uji_aktor_m"]])
    tr_b = np.concatenate([tr_a, np.sort(aktor)])
    iw = lambda daftar: np.flatnonzero(np.isin(c.spk, [f"indowave_{x}" for x in daftar]))  # noqa: E731
    grup = {"indowave_tertahan": iw(IW_UTAMA), "indowave_lain": iw(IW_LAIN), "inggris_uji": d.unit["uji_inggris"],
            "inesco": d.unit["uji_inesco"], "aktor_f": d.unit["uji_aktor_f"], "aktor_m": d.unit["uji_aktor_m"]}
    return d, s, tr_a, tr_b, grup


TERTAHAN = ("indowave_tertahan", "indowave_lain", "inggris_uji", "inesco")


def daftar_aktor(d) -> list[int]:
    u = np.concatenate([d.unit["uji_aktor_f"], d.unit["uji_aktor_m"]])
    return [int(f) for f in np.unique(d.c.fi[u])]


def transkrip(maks: float) -> None:
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    d, *_ = muat()
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "transkrip_aktor.jsonl"
    sudah = {json.loads(x)["path"] for x in p.read_text(encoding="utf-8").splitlines() if x} if p.exists() else set()
    sisa = [f for f in daftar_aktor(d) if d.c.aktif[f].path.as_posix() not in sudah]
    if not sisa:
        print(f"SEMUA SELESAI ({len(sudah)} file)")
        return
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=6, local_files_only=True)
    t0 = time.time()
    with open(p, "a", encoding="utf-8") as fh:
        for n, f in enumerate(sisa, 1):
            path = d.c.aktif[f].path
            y = A.peak_normalize(A.trim_silence(A.decode_file(path, features.SR)))
            segs, _ = m.transcribe(y, language="id", beam_size=1, temperature=0.0, condition_on_previous_text=False,
                                   vad_filter=False, without_timestamps=True)
            fh.write(json.dumps({"path": path.as_posix(), "teks": " ".join(s.text.strip() for s in segs).strip(),
                                 "durasi": round(len(y) / features.SR, 2)}, ensure_ascii=False) + "\n")
            fh.flush()
            if n % 50 == 0:
                print(f"  {n}/{len(sisa)} ({time.time() - t0:.0f} dtk)", flush=True)
            if time.time() - t0 > maks:
                print(f"Berhenti terencana: {n} diproses, sisa {len(sisa) - n}. Jalankan lagi.")
                return
    print("SEMUA SELESAI")


def baca_transkrip(d) -> dict[int, str]:
    p = OUT / "transkrip_aktor.jsonl"
    wajib(p.exists(), "transkrip aktor belum ada")
    t = {x["path"]: x["teks"] for x in (json.loads(y) for y in p.read_text(encoding="utf-8").splitlines() if y)}
    out = {f: t.get(d.c.aktif[f].path.as_posix()) for f in daftar_aktor(d)}
    wajib(all(v is not None for v in out.values()), f"transkrip belum lengkap: {sum(v is None for v in out.values())}")
    return out


def cocok(kalimat: str, teks: str) -> float:
    """Kemiripan tertinggi kalimat dengan jendela kata teks yang panjangnya setara."""
    k, t = kalimat.split(), teks.split()
    if not k or not t or len(set(k) & set(t)) < max(1, len(set(k)) // 2):
        return 0.0
    best = 0.0
    for n in (len(k) - 1, len(k), len(k) + 1):
        for i in range(0, max(1, len(t) - n + 1)):
            if n > 0:
                best = max(best, difflib.SequenceMatcher(None, kalimat, " ".join(t[i:i + n]), autojunk=False).ratio())
    return best


def identitas_kalimat(d, f: int, ines: dict, ak: dict, iw: dict) -> tuple[str, str]:
    r = d.c.aktif[f]
    if r.dataset == "inesco":
        no = int(r.path.stem.split("_")[1][1:])
        return f"inesco_{no:03d}", ines[no][0]
    if r.dataset == "indo_actor":
        return "aktor_asr", ak[f]
    if r.dataset == "indowave":
        return "indowave_satu_kalimat", iw.get(r.path.as_posix(), "")
    return r.kalimat, ""


def validasi() -> dict:
    d, s, tr_a, tr_b, grup = muat()
    c = d.c
    wajib(not (OUT / "validasi.json").exists(), "validasi.json sudah ada")
    ines, ak = baca_kalimat_inesco(), baca_transkrip(d)
    iw = {x["path"]: x["teks"] for x in (json.loads(y) for y in (EV / "l3_rencana_v1" / "transkrip_indowave_small.jsonl")
                                         .read_text(encoding="utf-8").splitlines() if y)}
    hasil = {}
    jenis = {"h": "Happiness", "a": "Anger", "s": "Sadness"}
    salah = [f for f in np.unique(c.fi[grup["inesco"]])
             if ines[int(c.aktif[f].path.stem.split("_")[1][1:])][1] != jenis[c.aktif[f].path.stem.split("_")[1][0]]]
    hasil["inesco_jenis_ekspresi_xls_vs_nama_file_tidak_cocok"] = len(salah)
    # distribusi aktor (data nyata)
    ringkas = {}
    for g in ("aktor_f", "aktor_m"):
        fs = np.unique(c.fi[grup[g]])
        du = [A.decode_file(c.aktif[f].path, features.SR).size / features.SR for f in fs]
        ringkas[g] = {"file": int(len(fs)), "unit": int(len(grup[g])), "penutur": sorted(set(c.spk[grup[g]].tolist())),
                      "label_target": dict(Counter(c.aktif[f].target for f in fs)),
                      "label_asli": dict(Counter(c.aktif[f].path.stem.split("_")[2] for f in fs)),
                      "durasi_dtk": {"min": float(np.min(du)), "median": float(np.median(du)), "maks": float(np.max(du))},
                      "transkrip_unik": len({norm(ak[int(f)]) for f in fs}),
                      "transkrip_kosong": int(sum(not norm(ak[int(f)]) for f in fs)),
                      "kata_median": float(np.median([len(norm(ak[int(f)]).split()) for f in fs]))}
    hasil["aktor"] = ringkas
    # variasi naskah f vs m (emosi dan nomor sama)
    kunci = lambda f: (c.aktif[f].path.stem.split("_")[2], c.aktif[f].path.stem.split("_")[1])  # noqa: E731
    fm = {kunci(int(f)): norm(ak[int(f)]) for f in np.unique(c.fi[grup["aktor_f"]])}
    pasang = [difflib.SequenceMatcher(None, fm[kunci(int(f))], norm(ak[int(f)]), autojunk=False).ratio()
              for f in np.unique(c.fi[grup["aktor_m"]]) if kunci(int(f)) in fm]
    hasil["naskah_aktor_f_vs_m_nomor_sama"] = {"n": len(pasang), "mirip_median": float(np.median(pasang)),
                                               "porsi_>=0.6": float(np.mean(np.array(pasang) >= 0.6))}
    # penutur, file, md5, embedding: latih B vs evaluasi tertahan
    spk_tr, f_tr = set(c.spk[tr_b].tolist()), set(c.fi[tr_b].tolist())
    md5 = lambda f: hashlib.md5(c.aktif[f].path.read_bytes()).hexdigest()  # noqa: E731
    md5_tr = {md5(f) for f in f_tr}
    emb_tr = {c.both[u].tobytes() for u in tr_b}
    bocor = {}
    for g in TERTAHAN:
        u = grup[g]
        fs = {int(x) for x in c.fi[u]}
        bocor[g] = {"penutur_sama": sorted(spk_tr & set(c.spk[u].tolist())), "file_sama": len(f_tr & fs),
                    "md5_sama": int(sum(md5(f) in md5_tr for f in fs)),
                    "embedding_sama": int(sum(c.both[x].tobytes() in emb_tr for x in u))}
    hasil["kebocoran_penutur_file_embedding"] = bocor
    dup = Counter(md5(int(f)) for f in daftar_aktor(d))
    hasil["duplikat_md5_di_dalam_aktor"] = int(sum(v - 1 for v in dup.values() if v > 1))
    # kalimat: INESCO dan IndoWave terhadap transkrip aktor
    teks_ak = [norm(v) for v in ak.values()]
    terdampak, contoh, skor_maks = set(), [], []
    for no, (teks, _) in ines.items():
        k = norm(teks)
        if len(k.split()) < 3:
            continue
        sk = [cocok(k, t) for t in teks_ak]
        j = int(np.argmax(sk))
        skor_maks.append(sk[j])
        if sk[j] >= AMBANG_KALIMAT:
            terdampak.add(no)
            contoh.append({"no": no, "inesco": teks, "aktor": teks_ak[j][:120], "mirip": round(sk[j], 2)})
    f_ines = np.unique(c.fi[grup["inesco"]])
    f_dampak = [int(f) for f in f_ines if int(c.aktif[f].path.stem.split("_")[1][1:]) in terdampak]
    hasil["kalimat_inesco_vs_aktor"] = {
        "kalimat_diperiksa": len(skor_maks), "kalimat_<3_kata_dilewati": 600 - len(skor_maks),
        "kalimat_tumpang_tindih": len(terdampak), "file_terdampak": len(f_dampak), "porsi_file": len(f_dampak) / len(f_ines),
        "skor_maks_median": float(np.median(skor_maks)), "skor_maks_p99": float(np.percentile(skor_maks, 99)),
        "contoh": sorted(contoh, key=lambda x: -x["mirip"])[:20], "nomor": sorted(terdampak)}
    sk_iw = [cocok("kualitas hape ini cukup bagus", t) for t in teks_ak]
    hasil["kalimat_indowave_vs_aktor"] = {"mirip_maks": float(max(sk_iw)),
                                          "file_aktor_>=ambang": int(np.sum(np.array(sk_iw) >= AMBANG_KALIMAT))}
    lolos = (all(not v["penutur_sama"] and not v["file_sama"] and not v["md5_sama"] and not v["embedding_sama"]
                 for v in bocor.values())
             and hasil["kalimat_inesco_vs_aktor"]["porsi_file"] <= 0.05
             and hasil["kalimat_indowave_vs_aktor"]["file_aktor_>=ambang"] == 0
             and hasil["inesco_jenis_ekspresi_xls_vs_nama_file_tidak_cocok"] == 0)
    hasil["lolos"] = bool(lolos)
    # manifest
    peran = {}
    for u in tr_a:
        peran[int(c.fi[u])] = "latih_A_dan_B"
    for f in daftar_aktor(d):
        peran[f] = "latih_B_saja (evaluasi A: penutur baru; evaluasi B: data latih)"
    for g in TERTAHAN:
        for f in np.unique(c.fi[grup[g]]):
            wajib(int(f) not in peran, f"file {g} sekaligus latih")
            peran[int(f)] = f"evaluasi_{g}"
    with open(OUT / "manifest_split.csv", "x", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file_id", "path", "dataset", "speaker_id", "label", "split", "n_potongan", "kalimat_id", "teks",
                    "sumber_teks"])
        for f in sorted(peran):
            r = c.aktif[f]
            kid, teks = identitas_kalimat(d, f, ines, ak, iw)
            sumber = {"inesco": "INESCO_sentences.xls", "indo_actor": "ASR whisper small (belum diverifikasi)",
                      "indowave": "ASR whisper small"}.get(r.dataset, "kode dataset")
            w.writerow([f, r.path.as_posix(), r.dataset, r.pembicara, r.target, peran[f], int((c.fi == f).sum()), kid,
                        teks, sumber])
    (OUT / "validasi.json").write_text(json.dumps(E._js(hasil), indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(E._js(hasil), indent=1, ensure_ascii=False)[:5000])
    print("VALIDASI", "LOLOS" if lolos else "GAGAL")
    return hasil


KUNCI_BERKAS = ("ml/task13_keragaman.py", "ml/kurva_data_indonesia_ser.py", "ml/ser_whisper_kandidat/inti.py",
                "ml/audit_emb_whisper.py", "ml/eval_ser.py")
KUNCI_DATA = ("data/eksperimen/eval_ser/emb_whisper_base_v1/emb_whisper_base_v1.npz",
              "data/eksperimen/ser_kandidat_whisper_v1/C2/model.npz",
              "data/eksperimen/ser_kandidat_whisper_v1/C2/model.json",
              "data/eksperimen/ser_kandidat_whisper_v1/TASK13/transkrip_aktor.jsonl",
              "data/eksperimen/ser_kandidat_whisper_v1/TASK13/validasi.json",
              "data/eksperimen/ser_kandidat_whisper_v1/TASK13/manifest_split.csv")


def kunci() -> None:
    d, s, tr_a, tr_b, grup = muat()
    v = json.loads((OUT / "validasi.json").read_text(encoding="utf-8"))
    wajib(v["lolos"], "validasi tidak lolos")
    wajib(not (OUT / "model_B").exists(), "model B sudah ada: protokol harus dibuat sebelum training")
    pro = {"nama": "protokol_task13", "dibuat": time.strftime("%F %T"), "status": "dikunci sebelum training B",
           "A": "model kandidat C2 (tidak dilatih ulang)", "B": "latih C2 + seluruh potongan kedua aktor",
           "resep": {"fitur": "Whisper Base mean+std (L1)", "kepala": "StandardScaler + LogisticRegression",
                     "C": C_TETAP, "bobot": "kelas seimbang per potongan (ml.kurva_data_indonesia_ser.bobot, sel C2)",
                     "max_iter": K.MAX_ITER, "seed": "tidak ada (lbfgs deterministik)", "tuning": "tidak ada"},
           "n_unit": {"A": int(len(tr_a)), "B": int(len(tr_b))},
           "sha_unit_latih_B": hashlib.sha256(np.asarray(tr_b, np.int64).tobytes()).hexdigest(),
           "indowave_utama": list(IW_UTAMA), "indowave_lain": list(IW_LAIN), "kriteria": KRITERIA,
           "aturan_kebocoran": ATURAN_KEBOCORAN,
           "pengetahuan_sebelumnya": "L2 melatih dengan aktor perempuan (+3 penutur IndoWave) dan INESCO recall positif "
                                     "mean+std 0.20; rancangan ini tidak buta terhadap hasil itu",
           "versi": K.versi(), "sidik_kode": {x: sha(AKAR / x) for x in KUNCI_BERKAS},
           "sidik_data": {x: sha(AKAR / x) for x in KUNCI_DATA}}
    with open(OUT / "protokol_task13.json", "x", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=1, ensure_ascii=False)
    print("Protokol dikunci:", sha(OUT / "protokol_task13.json"))


def per_file(model, d, units):
    c = d.c
    P = model.predict_proba(c.both[units])
    ids = np.unique(c.fi[units])
    return ids, np.stack([inti.agregasi(P[c.fi[units] == f], c.rms[units][c.fi[units] == f]) for f in ids])


def metrik(y, P, netral_mati=False) -> dict:
    Q = P.copy()
    if netral_mati:
        Q[:, KELAS.index("netral")] = -1.0
    pred = Q.argmax(1)
    C = np.zeros((4, 4), int)
    np.add.at(C, (y, pred), 1)
    ada = [i for i in range(4) if C[i].sum()]
    rec = {KELAS[i]: float(C[i, i] / C[i].sum()) for i in ada}
    pre = {KELAS[i]: (float(C[i, i] / C[:, i].sum()) if C[:, i].sum() else None) for i in range(4)}
    f1 = [2 * C[i, i] / (C[i].sum() + C[:, i].sum()) for i in ada]
    return {"n": int(C.sum()), "ba": float(np.mean(list(rec.values()))), "macro_f1": float(np.mean(f1)),
            "akurasi": float(np.trace(C) / C.sum()), "recall": rec, "presisi": pre,
            "sampel_per_kelas": {KELAS[i]: int(C[i].sum()) for i in range(4)},
            "prediksi_per_kelas": {KELAS[i]: int(C[:, i].sum()) for i in range(4)}, "confusion": C.tolist(),
            "kelebihan_prediksi_negatif_aktif": float((C[:, AKT].sum() - C[AKT].sum()) / C.sum())}


def auc(y_bin, skor):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y_bin, skor)) if 0 < y_bin.sum() < len(y_bin) else None


def distribusi(y, P) -> dict:
    out = {}
    for i, k in enumerate(KELAS):
        m = y == i
        if m.any():
            out[k] = {"median_p": {KELAS[j]: float(np.median(P[m, j])) for j in range(4)}}
    pa = (y == POS) | (y == AKT)
    out["auc_positif_vs_negatif_aktif"] = auc(y[pa] == POS, np.log(P[pa, POS] + 1e-12) - np.log(P[pa, AKT] + 1e-12))
    out["auc_positif_vs_sisa"] = auc(y == POS, P[:, POS])
    return out


def kriteria(R: dict) -> dict:
    a, b = R["A"], R["B"]
    dd = lambda g, f: f(b[g]["semua"]) - f(a[g]["semua"])  # noqa: E731
    rp = lambda m: m["recall"]["positif"]  # noqa: E731
    ba = lambda m: m["ba"]  # noqa: E731
    h = {"K1": {"delta": dd("inesco", rp)}, "K2": {"delta": dd("inesco", ba)},
         "K3": {"delta": {g: dd(g, ba) for g in ("indowave_tertahan", "inggris_uji")}},
         "K5": {"delta": dd("indowave_tertahan", rp)}}
    turun = {f"{g}/{k}": b[g]["semua"]["recall"][k] - a[g]["semua"]["recall"][k]
             for g in ("inesco", "indowave_tertahan", "inggris_uji") for k in a[g]["semua"]["recall"] if k != "positif"}
    h["K4"] = {"delta": turun}
    tol = 1e-12
    h["K1"]["lulus"] = h["K1"]["delta"] >= 0.20 - tol
    h["K2"]["lulus"] = h["K2"]["delta"] >= 0.05 - tol
    h["K3"]["lulus"] = all(v >= -0.03 - tol for v in h["K3"]["delta"].values())
    h["K4"]["lulus"] = all(v >= -0.10 - tol for v in turun.values())
    h["K5"]["lulus"] = h["K5"]["delta"] >= -0.05 - tol
    semua = all(h[k]["lulus"] for k in ("K1", "K2", "K3", "K4", "K5"))
    h["keputusan"] = ("sinyal positif" if semua else
                      "sinyal parsial" if h["K1"]["delta"] >= 0.05 - tol and h["K3"]["lulus"] else "tidak ada sinyal")
    h["H2"] = {"delta_kelebihan_aktif_inesco": dd("inesco", lambda m: m["kelebihan_prediksi_negatif_aktif"])}
    h["H2"]["terpenuhi"] = h["H2"]["delta_kelebihan_aktif_inesco"] <= -0.05 + tol
    return h


def jalankan() -> None:
    pf = OUT / "protokol_task13.json"
    pro = json.loads(pf.read_text(encoding="utf-8"))
    for k, v in {**pro["sidik_kode"], **pro["sidik_data"]}.items():
        wajib(sha(AKAR / k) == v, f"berubah sejak protokol dikunci: {k}")
    wajib(pro["versi"] == K.versi() and pro["kriteria"] == KRITERIA, "versi atau kriteria berbeda")
    wajib(not (OUT / "model_B").exists() and not (OUT / "hasil_eksperimen.json").exists(), "sudah pernah dijalankan")
    d, s, tr_a, tr_b, grup = muat()
    c = d.c
    wajib(hashlib.sha256(np.asarray(tr_b, np.int64).tobytes()).hexdigest() == pro["sha_unit_latih_B"], "baris latih B beda")
    model_a, meta_a = inti.muat_model(MODEL_A)
    acuan = np.load(EV / "l3_hasil_v2" / "prediksi" / f"{meta_a['set_l3']}__W_mean_std__1e-03.npz")
    ids, P = per_file(model_a, d, d.unit["uji_inesco"])
    selisih_a = float(np.abs(P - acuan["uji_inesco__P"]).max())
    wajib(np.array_equal(ids, acuan["uji_inesco__ids"]) and selisih_a < 1e-5, "model A tidak sama dengan L3")
    # ---------- satu fit B
    t0 = time.time()
    y = c.y[tr_b]
    w = K.bobot(y, d.id_unit[tr_b], "C2", len(KELAS))
    pipa, info = K.latih(c.both[tr_b], y, w, C_TETAP)
    wajib(info["konvergen"], "fit B tidak konvergen")
    model_b = inti.ModelLinear(pipa.scaler.mean_, pipa.scaler.scale_, pipa.lr.coef_, pipa.lr.intercept_, c.kelas)
    selisih = float(np.abs(model_b.predict_proba(c.both[tr_b[:500]])
                           - pipa.lr.predict_proba(pipa.scaler.transform(c.both[tr_b[:500]]))).max())
    wajib(selisih < 1e-5, f"model array B berbeda dari sklearn: {selisih}")
    komposisi = {"unit": int(len(tr_b)), "file": int(len(set(c.fi[tr_b].tolist()))),
                 "unit_per_dataset": dict(Counter(c.ds[tr_b].tolist())),
                 "file_per_dataset": dict(Counter(c.aktif[f].dataset for f in set(c.fi[tr_b].tolist()))),
                 "unit_per_kelas": dict(Counter(c.tgt[tr_b].tolist())),
                 "file_per_dataset_kelas": {f"{a}/{b}": n for (a, b), n in sorted(
                     Counter((c.aktif[f].dataset, c.aktif[f].target) for f in set(c.fi[tr_b].tolist())).items())},
                 "penutur": len(set(c.spk[tr_b].tolist()))}
    meta = {"nama": "ser_whisper_task13_B", "status": "eksperimental; bukan produksi", "dibuat": time.strftime("%F %T"),
            "set_dasar": meta_a["set_l3"], "tambahan": "indo_actor_f, indo_actor_m (seluruh potongan)", "C": C_TETAP,
            "n_iter": info["n_iter"], "encoder": inti.sidik_encoder(), "versi": inti.versi(), "data_latih": komposisi,
            "sha256_protokol_task13": sha(pf)}
    inti.simpan_model(OUT / "model_B", model_b, meta)
    dur_fit = time.time() - t0
    # ---------- evaluasi A dan B (setelah model B tersimpan)
    ines, ak = baca_kalimat_inesco(), baca_transkrip(d)
    v = json.loads((OUT / "validasi.json").read_text(encoding="utf-8"))
    dampak = set(v["kalimat_inesco_vs_aktor"]["nomor"])
    R, pred = {"A": {}, "B": {}}, {}
    for nama, model in (("A", model_a), ("B", model_b)):
        for g, u in {**grup, "latih_aktor_dan_c2": tr_b}.items():
            ids, P = per_file(model, d, u)
            yf = d.y_file(ids)
            spk = d.spk_file(ids)
            r = {"semua": metrik(yf, P), "distribusi": distribusi(yf, P),
                 "per_penutur": {x: metrik(yf[spk == x], P[spk == x]) for x in sorted(set(spk.tolist()))}
                 if len(set(spk.tolist())) <= 20 else {}}
            if g == "inesco":
                r["tanpa_netral_3_kelas"] = metrik(yf, P, netral_mati=True)
                nomor = np.array([int(c.aktif[i].path.stem.split("_")[1][1:]) for i in ids])
                if dampak:
                    r["tanpa_kalimat_tumpang_tindih"] = metrik(yf[~np.isin(nomor, list(dampak))],
                                                               P[~np.isin(nomor, list(dampak))])
                per_kal = {}
                for no in sorted(set(nomor[yf == POS].tolist())):
                    per_kal[int(no)] = int((P[(nomor == no) & (yf == POS)].argmax(1) == POS).sum())
                panjang = np.array([len(norm(ines[int(n)][0]).split()) for n in nomor])
                r["per_kalimat_positif"] = {
                    "n_kalimat": len(per_kal), "dikenali_0_penutur": sum(x == 0 for x in per_kal.values()),
                    "dikenali_>=2_penutur": sum(x >= 2 for x in per_kal.values()), "per_nomor": per_kal,
                    "recall_menurut_panjang_kata": {
                        lab: float((P[m].argmax(1) == POS).mean())
                        for lab, m in (("<=3", (yf == POS) & (panjang <= 3)), ("4-6", (yf == POS) & (panjang >= 4)
                                       & (panjang <= 6)), (">=7", (yf == POS) & (panjang >= 7))) if m.any()}}
            R[nama][g] = r
            pred[(nama, g)] = (ids, P)
    # tetangga terdekat positif INESCO & IndoWave di latih B (deskriptif)
    Z = ((c.both - model_b.mean) / model_b.scale).astype(np.float32)
    C = Z[tr_b]
    cn = (C ** 2).sum(1)
    nn = {}
    for g in ("inesco", "indowave_tertahan"):
        u = grup[g][c.y[grup[g]] == POS]
        lab, ds_ = [], []
        for i in range(0, len(u), 400):
            Q = Z[u[i:i + 400]]
            idx = np.argpartition((Q ** 2).sum(1)[:, None] + cn[None] - 2 * Q @ C.T, 10, axis=1)[:, :10]
            lab.append(c.y[tr_b][idx])
            ds_.append(c.ds[tr_b][idx])
        lab, ds_ = np.concatenate(lab), np.concatenate(ds_)
        nn[g] = {"kelas": {k: float((lab == i).mean()) for i, k in enumerate(KELAS)},
                 "dataset": {str(x): float((ds_ == x).mean()) for x in sorted(set(c.ds[tr_b].tolist()))}}
    hasil = {"protokol_sha256": sha(pf), "waktu": time.strftime("%F %T"), "kelas": KELAS,
             "konfigurasi": pro["resep"], "seed": pro["resep"]["seed"], "split": {"latih_A": pro["n_unit"]["A"],
             "latih_B": pro["n_unit"]["B"], "indowave_utama": list(IW_UTAMA), "indowave_lain": list(IW_LAIN)},
             "komposisi_latih_B": komposisi, "fit_B": {**info, "detik": round(dur_fit, 1), "selisih_sklearn": selisih},
             "selisih_A_vs_L3": selisih_a, "kriteria": kriteria(R), "tetangga_positif_di_latih_B": nn, "hasil": R,
             "artefak": {"model_A": MODEL_A.as_posix(), "model_B": (OUT / "model_B").as_posix(),
                         "manifest": (OUT / "manifest_split.csv").as_posix()}}
    with open(OUT / "hasil_eksperimen.json", "x", encoding="utf-8") as fh:
        json.dump(E._js(hasil), fh, indent=1, ensure_ascii=False)
    with open(OUT / "prediksi_per_file.csv", "x", newline="", encoding="utf-8") as fh:
        wr = csv.writer(fh)
        wr.writerow(["model", "grup", "path", "penutur", "label", "prediksi"] + [f"p_{k}" for k in KELAS])
        for (nama, g), (ids, P) in pred.items():
            for i, p in zip(ids, P):
                r = c.aktif[int(i)]
                wr.writerow([nama, g, r.path.as_posix(), r.pembicara, r.target, KELAS[int(p.argmax())]]
                            + [f"{x:.5f}" for x in p])
    k = hasil["kriteria"]
    print(f"Fit B: {komposisi['unit']} potongan, n_iter {info['n_iter']}, {dur_fit:.0f} dtk")
    for g in ("inesco", "indowave_tertahan", "indowave_lain", "inggris_uji", "aktor_f", "aktor_m"):
        a, b = R["A"][g]["semua"], R["B"][g]["semua"]
        print(f"{g:18} BA {a['ba']:.3f}->{b['ba']:.3f} | recall pos {a['recall'].get('positif', float('nan')):.3f}->"
              f"{b['recall'].get('positif', float('nan')):.3f}" + ("  (aktor = data latih B)" if "aktor" in g else ""))
    print("Kriteria:", {x: k[x]["lulus"] for x in ("K1", "K2", "K3", "K4", "K5")}, "->", k["keputusan"],
          "| H2", k["H2"])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--transkrip", action="store_true")
    g.add_argument("--validasi", action="store_true")
    g.add_argument("--kunci", action="store_true")
    g.add_argument("--jalankan", action="store_true")
    ap.add_argument("--maks-detik", type=float, default=540, dest="maks")
    a = ap.parse_args(argv)
    if a.transkrip:
        transkrip(a.maks)
    elif a.validasi:
        validasi()
    elif a.kunci:
        kunci()
    else:
        jalankan()
    return 0


if __name__ == "__main__":
    sys.exit(main())
