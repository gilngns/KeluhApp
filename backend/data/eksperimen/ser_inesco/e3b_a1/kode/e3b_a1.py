"""E3-B lengan A1 (CMVN per pita) pada desain B E2-C. Konfigurasi & kriteria dikunci di ../konfigurasi.json.

Dari folder backend (python lab, kernel echomirror-lab):
    python -I data/eksperimen/ser_inesco/e3b_a1/kode/e3b_a1.py --bagian statis            (tanpa training)
    python -I data/eksperimen/ser_inesco/e3b_a1/kode/e3b_a1.py --bagian g1                (gerbang G1: 2 model kontrol)
    python -I data/eksperimen/ser_inesco/e3b_a1/kode/e3b_a1.py --bagian a1 --seed 42      (20 model A1)
    python -I data/eksperimen/ser_inesco/e3b_a1/kode/e3b_a1.py --bagian ringkas --seed 42 (tabel & grafik)

TIDAK ada salinan fungsi training/evaluasi: semua diambil lewat AST dari
  - notebooks/ser_training_inesco.ipynb (sel 3, 9, 14, 37, 45; berkas tidak diubah) dan
  - e3a_tahap0c/kode/tahap0c.py (estimator gabungan_berlapis + metrik; berkas tidak diubah),
setelah SHA-256 (akhir baris LF) kedua berkas dicocokkan dengan konfigurasi.json. Lengan A1 hanya mengganti `cmn`
di ruang namanya sendiri. Hanya menulis ke e3b_a1/.
"""
import argparse
import ast
import copy
import hashlib
import json
import math
import platform
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics import balanced_accuracy_score, f1_score, roc_auc_score

sys.stdout.reconfigure(encoding="utf-8")
ap = argparse.ArgumentParser()
ap.add_argument("--bagian", required=True, choices=["statis", "g1", "a1", "ringkas"])
ap.add_argument("--seed", type=int, default=None)
arg = ap.parse_args()
T0 = time.time()

BACKEND = Path.cwd().resolve()
assert (BACKEND / "app" / "audio.py").exists(), "jalankan dari folder backend"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
OUT = EKS / "e3b_a1"
NB = BACKEND / "notebooks" / "ser_training_inesco.ipynb"
T0C = EKS / "e3a_tahap0c" / "kode" / "tahap0c.py"
E2C = EKS / "e2c_77505a7fea"
KONF = json.loads((OUT / "konfigurasi.json").read_text(encoding="utf-8"))
assert KONF["status"].startswith("dikunci"), "konfigurasi belum dikunci"
PENUTUR = ["fcim", "fyat", "mbaz", "mdpa"]
for d in ("model", "prob", "log"):
    (OUT / d).mkdir(parents=True, exist_ok=True)


def sha_lf(p: Path) -> str:
    return hashlib.sha256(p.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


DILINDUNGI = [EKS / n for n in ("loso_209850ca5e", "diag_e1_20261202_002213", "e1b_a572ce1adc", "e2a_a58f4dcbd1",
                                "e2c_77505a7fea", "e3a_tahap0", "e3a_tahap0b", "e3a_tahap0c", "e3b_tahap1")]


def sidik_lindung() -> dict:
    return {f.name: hashlib.sha256(json.dumps({p.relative_to(f).as_posix(): sha(p) for p in sorted(f.rglob("*"))
                                               if p.is_file()}, sort_keys=True).encode()).hexdigest() for f in DILINDUNGI}


# ---------------- pengaman berkas sumber & folder lama ----------------
for kunci, p in (("sha256_notebook_lf", NB), ("sha256_tahap0c_lf", T0C),
                 ("sha256_rencana_tahap1", EKS / "e3b_tahap1" / "konfigurasi_rencana.json"),
                 ("sha256_pengaman", OUT / "PENGAMAN_METODOLOGIS.md")):
    nilai = sha_lf(p) if kunci.endswith("_lf") else sha(p)
    assert nilai == KONF["sumber"][kunci], f"{p.name} berbeda dari yang dikunci ({nilai[:12]})"
SIDIK_AWAL = sidik_lindung()
PROV0C = json.loads((EKS / "e3a_tahap0c" / "provenans.json").read_text(encoding="utf-8"))
for n, v in PROV0C["sidik_folder_dilindungi"].items():
    assert SIDIK_AWAL[n] == v, f"folder {n} berubah sejak tahap 0c"
torch.set_num_threads(4)

# ---------------- ambil kode dari notebook & tahap0c lewat AST (tanpa menyalin) ----------------
SEL = [ "".join(c["source"]) for c in json.loads(NB.read_text(encoding="utf-8"))["cells"]]


def ambil(teks: str, nama: set, ns: dict, berkas: str) -> None:
    """exec definisi fungsi/kelas bernama dari `teks` ke `ns` (bagian lain teks TIDAK dijalankan)."""
    pohon = ast.parse(teks)
    simpul = [n for n in pohon.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in nama]
    assert {n.name for n in simpul} == nama, f"tidak ditemukan di {berkas}: {nama - {n.name for n in simpul}}"
    exec(compile(ast.Module(body=simpul, type_ignores=[]), berkas, "exec"), ns)


def konstanta(teks: str, nama: set) -> dict:
    """Nilai literal assignment tingkat atas (termasuk tuple) bernama di `teks`."""
    hasil = {}
    for n in ast.parse(teks).body:
        if not isinstance(n, ast.Assign):
            continue
        for t in n.targets:
            if isinstance(t, ast.Name) and t.id in nama:
                hasil[t.id] = ast.literal_eval(n.value)
            elif isinstance(t, ast.Tuple) and isinstance(n.value, ast.Tuple):
                for e, v in zip(t.elts, n.value.elts):
                    if isinstance(e, ast.Name) and e.id in nama:
                        hasil[e.id] = ast.literal_eval(v)
    return hasil


C3 = konstanta(SEL[3], {"BATCH_SIZE", "LEARNING_RATE", "WEIGHT_DECAY", "DROPOUT", "EARLY_STOP_PATIENCE",
                        "EARLY_STOP_MIN_DELTA", "CROP_DETIK", "N_MELS", "SPEC_AUGMENT", "CMN_PER_UCAPAN", "BOBOT_KELAS",
                        "N_THREADS", "SR", "HOP", "N_FFT"})
C3["CROP"] = int(round(C3["CROP_DETIK"] * C3["SR"] / C3["HOP"]))
C3["KELAS"] = konstanta(SEL[9], {"KELAS"})["KELAS"]
C45 = konstanta(SEL[45], {"E2C_SIDIK_ISI_SPLIT", "E2C_K", "E2C_EPOCH", "E2C_EPOCH_CATAT", "E2C_MIN_PER_KELAS",
                          "E2C_SEED_RANCANGAN"})
CFG_LOSO = json.loads((EKS / "loso_209850ca5e" / "config.json").read_text(encoding="utf-8"))
_beda = {k: (C3[k], CFG_LOSO[k]) for k in C3 if k in CFG_LOSO and C3[k] != CFG_LOSO[k]}
assert not _beda, f"konstanta notebook berbeda dari LOSO rujukan: {_beda}"
KELAS, CROP, EPOCH, CATAT = C3["KELAS"], C3["CROP"], C45["E2C_EPOCH"], C45["E2C_EPOCH_CATAT"]
assert (EPOCH, CATAT, C45["E2C_K"]) == (KONF["desain"]["epoch"], KONF["desain"]["epoch_catat"], 5)

# ---------------- data (sama dengan notebook sel 5, 9, 11) ----------------
manifest = pd.read_csv(BACKEND / "data" / "inesco" / "manifest.csv")
df = manifest[manifest["status"] == "ok"].copy().reset_index(drop=True)
df["label"] = df["emosi"].map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
df["y"] = df["label"].map({k: i for i, k in enumerate(KELAS)}).astype(np.int64)
z = np.load(EKS / f"cache_logmel{C3['N_MELS']}.npz", allow_pickle=False)
assert str(z["sidik"]) == hashlib.sha256(("|".join(df["sha256"]) + f"|{C3['N_MELS']}|{C3['N_FFT']}|{C3['HOP']}"
                                          "|opus=False|").encode()).hexdigest()[:16], "cache tidak cocok"
flat, panjang = z["flat"], z["panjang"]
batas = np.concatenate([[0], np.cumsum(panjang)])
fitur = [flat[:, batas[i]:batas[i + 1]] for i in range(len(panjang))]
df["detik_proses"] = [f.shape[1] * C3["HOP"] / C3["SR"] for f in fitur]
Y, PEN = df["y"].to_numpy(), df["penutur"].to_numpy()


def ruang_notebook() -> dict:
    ns = {"np": np, "pd": pd, "torch": torch, "nn": nn, "F": F, "copy": copy, "math": math, "time": time,
          "hashlib": hashlib, "Path": Path, "f1_score": f1_score, "balanced_accuracy_score": balanced_accuracy_score,
          "fitur": fitur, "df": df, "device": torch.device("cpu"), **C3, **C45}
    ambil(SEL[14], {"cmn", "statistik_normalisasi", "normalisasi", "potong", "spec_augment", "SetUcapan", "SERKecil",
                    "prediksi", "latih"}, ns, "notebook:sel14")
    ambil(SEL[37], {"_jendela_eval"}, ns, "notebook:sel37")
    ambil(SEL[45], {"baca_split_e2c", "sel_e2c", "nama_sel_e2c", "cek_sel_e2c"}, ns, "notebook:sel45")
    return ns


def cmvn_pita(x: np.ndarray) -> np.ndarray:
    """A1: normalisasi rata DAN simpangan per pita mel per ucapan (seluruh frame), menggantikan cmn notebook."""
    return (x - x.mean(axis=1, keepdims=True)) / (x.std(axis=1, keepdims=True) + 1e-5)


NS = {"kontrol": ruang_notebook(), "a1_cmvn_pita": ruang_notebook()}
NS["a1_cmvn_pita"]["cmn"] = cmvn_pita            # SATU-SATUNYA perbedaan antar lengan
_sp = NS["kontrol"]["baca_split_e2c"](E2C)       # memeriksa sidik isi split, SHA-256 audio, label, penutur, kalimat
df["e2c_komponen"], df["e2c_lipatan_kalimat"], df["e2c_lipatan_acak"] = (
    _sp["komponen"].to_numpy(), _sp["lipatan_kalimat"].to_numpy(), _sp["lipatan_acak"].to_numpy())

T = {"np": np, "torch": torch, "nn": nn, "F": F, "math": math, "balanced_accuracy_score": balanced_accuracy_score,
     "f1_score": f1_score}
_t0c = T0C.read_bytes().replace(b"\r\n", b"\n").decode("utf-8")
exec(compile(ast.Module(body=[n for n in ast.parse(_t0c).body if isinstance(n, ast.Assign) and any(
    isinstance(t, ast.Tuple) and {"KELAS", "BATCH_BARU"} & {e.id for e in t.elts if isinstance(e, ast.Name)}
    for t in n.targets)], type_ignores=[]), "tahap0c:konstanta", "exec"), T)
ambil(_t0c, {"SERKecil", "model_dari", "cek_bobot", "kalibrasi_baru", "siapkan_eval", "prob_eval", "metrik"}, T,
      "tahap0c.py")
assert T["KELAS"] == KELAS and T["BATCH_BARU"] == 256

HASIL_E2C = pd.read_csv(E2C / "hasil.csv")


def kd_e2c(seed: int, nama: str, evaluasi: str) -> float:
    r = HASIL_E2C.query("seed == @seed and model == @nama and lengan == 'snapshot_e20' and evaluasi == @evaluasi")
    assert len(r) == 1
    return float(r["kontrol_durasi_ba"].iloc[0])


def latih_model(lengan: str, seed: int, s: str, g: int):
    ns = NS[lengan]
    i_tr, ev = ns["sel_e2c"]("B", (s, g))
    stat = ns["statistik_normalisasi"](i_tr)
    simpan = {}

    def catat(epoch, model, r, _p):                           # baca saja (sama dengan model_e2c sel 45)
        if epoch in CATAT:
            simpan[epoch] = copy.deepcopy(model.state_dict())

    t0 = time.time()
    m, riwayat, _ = ns["latih"](i_tr, None, stat, epochs=EPOCH, seed=seed, early_stop=False, cetak=False,
                                per_epoch=catat)
    assert sorted(simpan) == CATAT
    assert all(torch.equal(v, simpan[EPOCH][k]) for k, v in m.state_dict().items()), "bobot akhir != epoch 20"
    return i_tr, ev, stat, simpan, riwayat, time.time() - t0


def evaluasi(lengan: str, state: dict, stat, i_tr, ev) -> dict:
    """prob snapshot (EMA) dan snapshot_bn (gabungan_berlapis, data latih) untuk tiap himpunan evaluasi."""
    ns = NS[lengan]
    semua = np.concatenate([i_tr, *ev.values()])
    win = {i: [w.astype(np.float32) for w in ns["_jendela_eval"](ns["normalisasi"](fitur[i], stat))] for i in semua}
    evs = {e: T["siapkan_eval"](ix, win) for e, ix in ev.items()}
    m_ema, m_bn = T["model_dari"](state), T["kalibrasi_baru"](state, i_tr, win)
    return {(k, e): T["prob_eval"](m, evs[e]) for k, m in (("snapshot", m_ema), ("snapshot_bn", m_bn)) for e in ev}


def baris_metrik(y, p, kd) -> dict:
    return {**T["metrik"](y, p, kd), "auc_makro": float(roc_auc_score(y, p, multi_class="ovr", average="macro")),
            "kontrol_durasi_ba": kd}


def akhiri(nama: str, data: dict) -> None:
    assert sidik_lindung() == SIDIK_AWAL, "folder yang dilindungi berubah selama run!"
    data |= {"selesai": datetime.now().isoformat(timespec="seconds"), "detik_total": round(time.time() - T0, 1),
             "sha256_skrip": sha(Path(__file__)), "sidik_folder_dilindungi": SIDIK_AWAL, "folder_lama_utuh": True,
             "versi": {"python": platform.python_version(), "torch": torch.__version__, "numpy": np.__version__,
                       "pandas": pd.__version__}, "perangkat": f"{platform.platform()} | cpu | {torch.get_num_threads()} thread"}
    (OUT / f"{nama}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


# =============================================== bagian ===============================================
if arg.bagian == "statis":
    # tanpa training: konstanta, split 20 sel, checkpoint & prob rujukan ada, jalur evaluasi kontrol = prob tersimpan
    verif = [NS["kontrol"]["cek_sel_e2c"]("B", (s, g)) for s in PENUTUR for g in range(5)]
    hasil = {"konstanta_notebook": C3, "konstanta_e2c": C45, "split_20_sel_lulus": len(verif) == 20,
             "kontrol_cmn_sama_notebook": NS["kontrol"]["cmn"].__code__.co_code == NS["kontrol"]["normalisasi"].__globals__["cmn"].__code__.co_code,
             "a1_cmn_adalah_cmvn": NS["a1_cmvn_pita"]["normalisasi"].__globals__["cmn"] is cmvn_pita}
    for seed in (42, 7):
        for s, g in ((("fcim", 0), ("mbaz", 2))[0 if seed == 42 else 1],):
            nama = f"B_{s}_g{g}"
            ck = torch.load(E2C / "model" / f"model_{seed}_{nama}.pt", map_location="cpu", weights_only=False)
            i_tr, ev = NS["kontrol"]["sel_e2c"]("B", (s, g))
            stat = NS["kontrol"]["statistik_normalisasi"](i_tr)
            hasil[f"stat_identik_{seed}_{nama}"] = bool(np.array_equal(stat[0], ck["stat_mean"].numpy()) and
                                                        np.array_equal(stat[1], ck["stat_std"].numpy()))
            p = evaluasi("kontrol", ck["state_dict_per_epoch"][EPOCH], stat, i_tr, ev)
            pz = np.load(E2C / "prob" / f"prob_{seed}_{nama}.npz")
            ref = pd.DataFrame(pz["prob_snapshot_e20"], index=pz["path"])
            z0 = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_{nama}.npz")
            hasil[f"jalur_eval_{seed}_{nama}"] = {
                "snapshot_vs_e2c": float(max(np.abs(p[("snapshot", e)] - ref.loc[df.loc[ix, "path"]].to_numpy()).max()
                                             for e, ix in ev.items())),
                "snapshot_bn_vs_0c": float(np.abs(p[("snapshot_bn", "kalimat_baru")] - z0["prob_baru_snapshot_bn"]).max())}
    for seed in (42,):
        for s in PENUTUR:
            for g in range(5):
                assert (E2C / "model" / f"model_{seed}_B_{s}_g{g}.pt").exists()
                assert (EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_B_{s}_g{g}.npz").exists()
                for e in ("kalimat_baru", "kalimat_terlihat"):
                    kd_e2c(seed, f"B_{s}_g{g}", e)
    x = [cmvn_pita(f) for f in fitur]
    hasil["cmvn_maks_abs"] = float(max(np.abs(v).max() for v in x))
    hasil["cmvn_dtype"] = str(x[0].dtype)
    ok = (hasil["split_20_sel_lulus"] and hasil["a1_cmn_adalah_cmvn"] and all(
        v for k, v in hasil.items() if k.startswith("stat_identik")) and all(
        max(v.values()) <= 1e-6 for k, v in hasil.items() if k.startswith("jalur_eval")))
    hasil["lulus"] = bool(ok)
    print(json.dumps(hasil, indent=1, ensure_ascii=False, default=str))
    akhiri("statis", hasil)
    sys.exit(0 if ok else 2)

if arg.bagian == "g1":
    baris, lulus = [], True
    for seed, s, g in KONF["gerbang"]["G1"]["model"]:
        nama = f"B_{s}_g{g}"
        ck = torch.load(E2C / "model" / f"model_{seed}_{nama}.pt", map_location="cpu", weights_only=False)
        i_tr, ev, stat, simpan, riwayat, dt = latih_model("kontrol", seed, s, g)
        r = {"seed": seed, "model": nama, "detik_latih": round(dt, 1),
             "stat_identik": bool(np.array_equal(stat[0], ck["stat_mean"].numpy()) and
                                  np.array_equal(stat[1], ck["stat_std"].numpy()))}
        for e in CATAT:
            ref = ck["state_dict_per_epoch"][e]
            beda = {k: float((v.double() - ref[k].double()).abs().max()) for k, v in simpan[e].items()
                    if not torch.equal(v, ref[k])}
            r[f"bobot_e{e}_identik"] = not beda and set(simpan[e]) == set(ref)
            r[f"bobot_e{e}_beda"] = beda
        p = evaluasi("kontrol", simpan[EPOCH], stat, i_tr, ev)
        pz = np.load(E2C / "prob" / f"prob_{seed}_{nama}.npz")
        ref = pd.DataFrame(pz["prob_snapshot_e20"], index=pz["path"])
        z0 = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_{nama}.npz")
        r["prob_snapshot_vs_e2c"] = float(max(np.abs(p[("snapshot", e)] - ref.loc[df.loc[ix, "path"]].to_numpy()).max()
                                              for e, ix in ev.items()))
        r["prob_snapshot_bn_vs_0c"] = float(np.abs(p[("snapshot_bn", "kalimat_baru")] - z0["prob_baru_snapshot_bn"]).max())
        r["lulus"] = bool(r["stat_identik"] and all(r[f"bobot_e{e}_identik"] for e in CATAT) and
                          r["prob_snapshot_vs_e2c"] <= 1e-6 and r["prob_snapshot_bn_vs_0c"] <= 1e-6)
        lulus &= r["lulus"]
        baris.append(r)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        if not r["lulus"]:
            break                                             # berhenti di kegagalan pertama, tidak diperbaiki
    akhiri("g1", {"lulus": bool(lulus), "model": baris})
    print("G1 LULUS" if lulus else "G1 GAGAL: berhenti, jangan jalankan A1")
    sys.exit(0 if lulus else 2)

if arg.bagian == "a1":
    assert arg.seed in KONF["tahap_2a"]["seed_diizinkan"], f"seed {arg.seed} belum disetujui"
    g1 = json.loads((OUT / "g1.json").read_text(encoding="utf-8"))
    assert g1["lulus"] is True, "G1 belum lulus"
    seed, f_hasil = arg.seed, OUT / f"hasil_a1_{arg.seed}.csv"
    sudah = pd.read_csv(f_hasil) if f_hasil.exists() else pd.DataFrame(columns=["model"])
    for s in PENUTUR:
        for g in range(5):
            nama = f"B_{s}_g{g}"
            if (sudah["model"] == nama).sum() == 4:
                print(f"{seed} {nama}: sudah ada, dilewati", flush=True)
                continue
            assert not (sudah["model"] == nama).any(), f"baris tidak lengkap untuk {nama}"
            i_tr, ev, stat, simpan, riwayat, dt = latih_model("a1_cmvn_pita", seed, s, g)
            t1 = time.time()
            p = evaluasi("a1_cmvn_pita", simpan[EPOCH], stat, i_tr, ev)
            baru = []
            for (kond, e), pr in p.items():
                baru.append({"seed": seed, "model": nama, "penutur": s, "lipatan": g, "lengan": "a1_cmvn_pita",
                             "kondisi": kond, "evaluasi": e, "n_eval": len(ev[e]), "n_latih": len(i_tr),
                             **baris_metrik(Y[ev[e]], pr, kd_e2c(seed, nama, e)),
                             "train_loss_akhir": float(riwayat["train_loss"].iloc[-1]), "detik_latih": round(dt, 1),
                             "detik_eval": round(time.time() - t1, 1),
                             "latih_sha": hashlib.sha256(df.loc[i_tr, "path"].str.cat(sep="|").encode()).hexdigest()})
            torch.save({"state_dict_per_epoch": simpan, "stat_mean": torch.from_numpy(stat[0]),
                        "stat_std": torch.from_numpy(stat[1]), "lengan": "a1_cmvn_pita", "seed": seed, "model": nama,
                        "riwayat": riwayat.to_dict(orient="list"), "catatan": "checkpoint E3-B A1; BUKAN model produksi"},
                       OUT / "model" / f"model_{seed}_{nama}.pt")
            np.savez(OUT / "prob" / f"prob_{seed}_{nama}.npz",
                     **{f"path_{e}": df.loc[ix, "path"].to_numpy().astype(str) for e, ix in ev.items()},
                     **{f"y_{e}": Y[ix] for e, ix in ev.items()},
                     **{f"prob_{k}_{e}": v.astype(np.float32) for (k, e), v in p.items()})
            sudah = pd.concat([sudah, pd.DataFrame(baru)], ignore_index=True)
            sudah.to_csv(f_hasil, index=False)
            b = {r["kondisi"]: r for r in baru if r["evaluasi"] == "kalimat_baru"}
            print(f"{seed} {nama}: latih {dt:.0f} dtk | snapshot_bn BA {b['snapshot_bn']['ba']:.3f}"
                  f"{' TL' if b['snapshot_bn']['tidak_layak'] else ''} | snapshot BA {b['snapshot']['ba']:.3f} | "
                  f"total {time.time() - T0:.0f} dtk", flush=True)
    akhiri(f"a1_{seed}", {"seed": seed, "n_baris": len(sudah)})
    print(f"selesai A1 seed {seed}: {len(sudah)} baris | folder lama utuh")
    sys.exit(0)

if arg.bagian == "ringkas":
    seed = arg.seed
    A = pd.read_csv(OUT / f"hasil_a1_{seed}.csv")
    assert len(A) == 80, f"A1 seed {seed} belum lengkap ({len(A)} baris)"
    B0 = pd.read_csv(EKS / "e3a_tahap0c" / f"e2c_{seed}.csv")
    B0 = B0[((B0.kondisi == "snapshot") & (B0.estimator == "-")) | ((B0.kondisi == "snapshot_bn") & (B0.estimator == "baru"))]
    B0 = B0.assign(lengan="baseline_e2c")
    # AUC baseline dari prob tersimpan (kalimat_baru)
    auc = {}
    for nama in B0.model.unique():
        zz = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_{nama}.npz")
        auc[(nama, "snapshot")] = roc_auc_score(zz["y_baru"], zz["prob_snapshot"], multi_class="ovr", average="macro")
        auc[(nama, "snapshot_bn")] = roc_auc_score(zz["y_baru"], zz["prob_baru_snapshot_bn"], multi_class="ovr", average="macro")
    B0["auc_makro"] = [auc[(m, k)] if e == "kalimat_baru" else np.nan for m, k, e in zip(B0.model, B0.kondisi, B0.evaluasi)]
    kol = ["lengan", "seed", "model", "penutur", "lipatan", "kondisi", "evaluasi", "ba", "macro_f1", "recall_angry",
           "recall_happy", "recall_sad", "porsi_angry", "porsi_happy", "porsi_sad", "tidak_layak", "runtuh", "alasan", "auc_makro"]
    D = pd.concat([B0[kol], A[kol]], ignore_index=True)
    D.to_csv(OUT / f"perbandingan_{seed}.csv", index=False)

    def ringkas(d: pd.DataFrame) -> dict:
        pp = d.groupby("penutur")["ba"].agg(["mean", "std"]).reindex(PENUTUR)
        return {"ba_rata": pp["mean"].mean(), **{p: pp.loc[p, "mean"] for p in PENUTUR}, "sd_maks": pp["std"].max(),
                "macro_f1": d["macro_f1"].mean(), "recall_angry": d["recall_angry"].mean(),
                "recall_happy": d["recall_happy"].mean(), "recall_sad": d["recall_sad"].mean(),
                "porsi_angry": d["porsi_angry"].mean(), "porsi_happy": d["porsi_happy"].mean(),
                "porsi_sad": d["porsi_sad"].mean(), "auc_makro": d["auc_makro"].mean(),
                "tidak_layak": int(d["tidak_layak"].sum()), "runtuh": int(d["runtuh"].sum()), "n": len(d)}

    tab = []
    for e in ("kalimat_baru", "kalimat_terlihat"):
        for kond in ("snapshot", "snapshot_bn"):
            for lg in ("baseline_e2c", "a1_cmvn_pita"):
                tab.append({"evaluasi": e, "kondisi": kond, "lengan": lg,
                            **ringkas(D[(D.evaluasi == e) & (D.kondisi == kond) & (D.lengan == lg)])})
    TB = pd.DataFrame(tab)
    TB.to_csv(OUT / f"ringkasan_{seed}.csv", index=False)
    # selisih berpasangan per model (kalimat_baru)
    pas = D[D.evaluasi == "kalimat_baru"].pivot_table(index=["model", "penutur", "kondisi"], columns="lengan", values="ba").reset_index()
    pas["delta"] = pas["a1_cmvn_pita"] - pas["baseline_e2c"]
    pas.to_csv(OUT / f"berpasangan_{seed}.csv", index=False)
    # BA gabungan prediksi 5 lipatan per penutur (konvensi laporan E2-C), kalimat_baru
    gab = {}
    for lg in ("baseline_e2c", "a1_cmvn_pita"):
        for kond in ("snapshot", "snapshot_bn"):
            v = {}
            for p_ in PENUTUR:
                ys, ps = [], []
                for g in range(5):
                    if lg == "baseline_e2c":
                        zz = np.load(EKS / "e3a_tahap0c" / "prob" / f"prob_e2c_{seed}_B_{p_}_g{g}.npz")
                        ys.append(zz["y_baru"])
                        ps.append(zz["prob_snapshot" if kond == "snapshot" else "prob_baru_snapshot_bn"])
                    else:
                        zz = np.load(OUT / "prob" / f"prob_{seed}_B_{p_}_g{g}.npz")
                        ys.append(zz["y_kalimat_baru"])
                        ps.append(zz[f"prob_{kond}_kalimat_baru"])
                v[p_] = balanced_accuracy_score(np.concatenate(ys), np.concatenate(ps).argmax(1))
            gab[f"{lg}/{kond}"] = {**{k: round(x, 4) for k, x in v.items()}, "rata": round(float(np.mean(list(v.values()))), 4)}
    # delta hafalan per penutur (rata per model: terlihat - baru), snapshot_bn
    hf = {}
    for lg in ("baseline_e2c", "a1_cmvn_pita"):
        d = D[(D.kondisi == "snapshot_bn") & (D.lengan == lg)].pivot_table(index=["model", "penutur"], columns="evaluasi", values="ba")
        hf[lg] = (d["kalimat_terlihat"] - d["kalimat_baru"]).groupby("penutur").mean().round(4).to_dict()
    a = TB[(TB.evaluasi == "kalimat_baru") & (TB.kondisi == "snapshot_bn") & (TB.lengan == "a1_cmvn_pita")].iloc[0]
    b = TB[(TB.evaluasi == "kalimat_baru") & (TB.kondisi == "snapshot_bn") & (TB.lengan == "baseline_e2c")].iloc[0]
    ah = KONF["aturan_henti_seed42"]
    henti = bool(a["ba_rata"] < ah["ba_kurang_dari"] and a["tidak_layak"] >= ah["tidak_layak_minimal"])
    K = KONF["kriteria"]
    indikasi = {"K1_TL_proporsional(<=2/20)": bool(a["tidak_layak"] <= 2),
                "K2_ba(+0,03 vs seed ini)": bool(a["ba_rata"] >= b["ba_rata"] + 0.03),
                "K3_fcim_mbaz(+0,05 vs seed ini)": bool(a["fcim"] >= b["fcim"] + 0.05 and a["mbaz"] >= b["mbaz"] + 0.05),
                "K4_fyat_mdpa(>= -0,03 vs seed ini)": bool(a["fyat"] >= b["fyat"] - 0.03 and a["mdpa"] >= b["mdpa"] - 0.03),
                "K5_sd(<0,07)": bool(a["sd_maks"] < 0.07)}
    sp = pas[pas.kondisi == "snapshot_bn"]
    R = {"seed": seed, "catatan": "INDIKASI seed 42 saja, BUKAN verdict (verdict K1-K5+P1 setelah 3 seed)",
         "aturan_henti": {**ah, "terpenuhi": henti, "a1_ba": round(float(a["ba_rata"]), 4), "a1_tl": int(a["tidak_layak"])},
         "indikasi_kriteria_seed_ini": indikasi, "kriteria_terkunci": K,
         "berpasangan_snapshot_bn": {"delta_rata": round(float(sp["delta"].mean()), 4), "naik": int((sp["delta"] > 0).sum()),
                                     "turun": int((sp["delta"] < 0).sum()), "per_penutur": sp.groupby("penutur")["delta"].mean().round(4).to_dict()},
         "ba_gabungan_5_lipatan": gab, "delta_hafalan_snapshot_bn": hf}
    print(TB.round(3).to_string())
    print(json.dumps(R, indent=1, ensure_ascii=False, default=float))
    # ---- grafik ----
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    TEKS, TEKS2, GRID, WB, WA = "#191919", "#666666", "#e6e6e6", "#257de0", "#f47230"
    plt.rcParams.update({"font.size": 10, "text.color": TEKS, "axes.labelcolor": TEKS2, "xtick.color": TEKS2,
                         "ytick.color": TEKS2, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, kond, judul in zip(axs, ("snapshot_bn", "snapshot"), ("snapshot_bn, gabungan_berlapis (dasar verdict)",
                                                                   "snapshot EMA (deskriptif)")):
        x = np.arange(5)
        for j, (lg, w, lab) in enumerate((("baseline_e2c", WB, "baseline E2-C (CMN)"), ("a1_cmvn_pita", WA, "A1 CMVN per pita"))):
            r = TB[(TB.evaluasi == "kalimat_baru") & (TB.kondisi == kond) & (TB.lengan == lg)].iloc[0]
            ax.bar(x + (j - 0.5) * 0.36, [r[p] for p in PENUTUR] + [r["ba_rata"]], width=0.34, color=w,
                   edgecolor="white", linewidth=2, label=lab)
        ax.set_xticks(x, PENUTUR + ["rata"])
        ax.set_title(judul, fontsize=10, color=TEKS)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
        ax.set_ylim(0.3, 0.9)
    axs[0].set_ylabel(f"balanced accuracy, kalimat baru (seed {seed}, rata 5 model)")
    axs[0].legend(frameon=False, loc="upper left")
    fig.suptitle(f"E3-B A1 vs baseline E2-C, seed {seed}", color=TEKS, x=0.01, ha="left")
    fig.tight_layout()
    fig.savefig(OUT / f"a1_vs_baseline_{seed}.png", dpi=150, facecolor="white")
    akhiri(f"ringkasan_{seed}", R)
