"""E2-C tahap A-C: kelompok kalimat, lipatan bebas kebocoran, pemeriksaan validitas, baseline non-CNN (teks, durasi).
TIDAK ada training CNN. Input: manifest.csv, kalimat.csv (dari INESCO_sentences.xls via baca_xls.py + audit_a.py),
teks_mirip.csv (audit_b.py). Output ke folder data/eksperimen/ser_inesco/e2c_<sidik>/.
Jalankan dari folder backend: python split_e2c.py <folder_scratch>"""
import hashlib
import json
import platform
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score

S = Path(sys.argv[1])
BACKEND = Path(".").resolve()
DATA = BACKEND / "data" / "inesco"
EKS = BACKEND / "data" / "eksperimen" / "ser_inesco"
KONF = {"K_LIPATAN": 5, "SEED_SPLIT": 20261202, "AMBANG_MIRIP": 0.8, "KELAS": ["angry", "happy", "sad"],
        "aturan_kelompok": "teks identik (setelah normalisasi) ATAU rasio difflib >= AMBANG_MIRIP -> satu komponen (transitif)",
        "lipatan_acak": "K-fold atas file (bukan kalimat), seed SEED_SPLIT+1, stratifikasi label x penutur"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


SHA_MANIFEST, SHA_XLS = sha(DATA / "manifest.csv"), sha(DATA / "INESCO Dataset" / "INESCO_sentences.xls")
SIDIK = hashlib.sha256((json.dumps(KONF, sort_keys=True) + SHA_MANIFEST + SHA_XLS).encode()).hexdigest()[:10]
OUT = EKS / f"e2c_{SIDIK}"
OUT.mkdir(exist_ok=True)
print("folder:", OUT)

# ---- data ----
kal = pd.read_csv(S / "kalimat.csv")
m = pd.read_csv(DATA / "manifest.csv")
df = m[m.status == "ok"].copy().reset_index(drop=True)
df["kalimat_no"] = df.kalimat_no.astype(int)
df["label"] = df.emosi.map({"anger": "angry", "happiness": "happy", "sadness": "sad"})
kal["label"] = kal.tipe.map({"Anger": "angry", "Happiness": "happy", "Sadness": "sad"})
assert kal.no.tolist() == list(range(1, 601))

# ---- komponen kalimat (union-find) ----
induk = {n: n for n in kal.no}


def akar(x):
    while induk[x] != x:
        induk[x] = induk[induk[x]]
        x = induk[x]
    return x


mir = pd.read_csv(S / "teks_mirip.csv")
for a, b in zip(mir.no_a, mir.no_b):
    induk[akar(a)] = akar(b)
kal["komponen"] = [akar(n) for n in kal.no]
komp = kal.groupby("komponen").agg(n=("no", "size"), campur=("label", "nunique")).reset_index()
print("komponen:", len(komp), "| >1 kalimat:", int((komp.n > 1).sum()), "| campur label:", int((komp.campur > 1).sum()))

# ---- lipatan kalimat: greedy seimbang per kelas, urutan acak bersidik ----
rng = np.random.default_rng(KONF["SEED_SPLIT"])
K = KONF["K_LIPATAN"]
kls = {k: i for i, k in enumerate(KONF["KELAS"])}
hit = np.zeros((K, 3))
urut = komp.iloc[rng.permutation(len(komp))].sort_values("n", ascending=False, kind="stable")
lip_komp = {}
for _, r in urut.iterrows():
    isi = kal[kal.komponen == r.komponen].label.map(kls).value_counts()
    biaya = []
    for f in range(K):
        h = hit.copy()
        h[f, isi.index] += isi.values
        biaya.append((h.max(0) - h.min(0)).sum() * 1000 + h[f].sum())
    f = int(np.argmin(biaya))
    lip_komp[r.komponen] = f
    hit[f, isi.index] += isi.values
kal["lipatan_kalimat"] = kal.komponen.map(lip_komp)
df = df.merge(kal[["no", "komponen", "lipatan_kalimat", "label", "n_huruf"]].rename(
    columns={"no": "kalimat_no", "label": "label_xls"}), on="kalimat_no", validate="many_to_one")

# ---- lipatan acak (kontrol diagnostik): per file ----
rng2 = np.random.default_rng(KONF["SEED_SPLIT"] + 1)
df["lipatan_acak"] = -1
for _, g in df.groupby(["label", "penutur"]):
    idx = g.index.to_numpy()[rng2.permutation(len(g))]
    df.loc[idx, "lipatan_acak"] = np.arange(len(idx)) % K

# ---- pemeriksaan validitas otomatis ----
cek = {}
cek["label_nama_file_sama_dengan_xls"] = bool((df.label == df.label_xls).all())
cek["satu_label_per_kalimat"] = bool(df.groupby("kalimat_no").label.nunique().max() == 1)
cek["satu_lipatan_per_kalimat"] = bool(df.groupby("kalimat_no").lipatan_kalimat.nunique().max() == 1)
cek["satu_lipatan_per_komponen"] = bool(df.groupby("komponen").lipatan_kalimat.nunique().max() == 1)
cek["teks_identik_228_368_satu_lipatan"] = bool(kal.set_index("no").loc[[228, 368], "lipatan_kalimat"].nunique() == 1)
cek["file_unik"] = bool(df.path.is_unique)
cek["satu_file_per_penutur_kalimat"] = bool(df.groupby(["penutur", "kalimat_no"]).size().max() == 1)
over_b, min_kelas = [], []
for s in sorted(df.penutur.unique()):
    for g in range(K):
        te = df[(df.penutur == s) & (df.lipatan_kalimat == g)]
        tr = df[(df.penutur != s) & (df.lipatan_kalimat != g)]
        over_b.append(len(set(te.kalimat_no) & set(tr.kalimat_no)) + len(set(te.komponen) & set(tr.komponen))
                      + len(set(te.path) & set(tr.path)) + int(s in set(tr.penutur)))
        min_kelas.append(min(te.label.value_counts().reindex(KONF["KELAS"], fill_value=0).min(),
                             tr.label.value_counts().reindex(KONF["KELAS"], fill_value=0).min()))
cek["B_tanpa_overlap_kalimat_komponen_file_penutur"] = bool(sum(over_b) == 0)
cek["B_min_file_per_kelas_test_dan_latih"] = int(min(min_kelas))
over_a = [len(set(df[df.lipatan_kalimat == g].komponen) & set(df[df.lipatan_kalimat != g].komponen)) for g in range(K)]
cek["A_tanpa_overlap_komponen"] = bool(sum(over_a) == 0)
cek["acak_tanpa_overlap_file"] = bool(all(
    len(set(df[df.lipatan_acak == g].path) & set(df[df.lipatan_acak != g].path)) == 0 for g in range(K)))
cek["acak_pct_test_yang_kalimatnya_ada_di_latih"] = round(float(np.mean(
    [df[df.lipatan_acak == g].kalimat_no.isin(df[df.lipatan_acak != g].kalimat_no).mean() for g in range(K)])) * 100, 1)
cek["syarat_minimum_terpenuhi"] = all(v for v in cek.values() if isinstance(v, bool)) \
    and cek["B_min_file_per_kelas_test_dan_latih"] >= 20
print(json.dumps(cek, indent=1))
assert cek["syarat_minimum_terpenuhi"], "SYARAT METODOLOGI TIDAK TERPENUHI: hentikan"

sidik_split = hashlib.sha256(df[["path", "lipatan_kalimat", "lipatan_acak"]].to_csv(index=False).encode()).hexdigest()[:16]

# ---- tabel distribusi ----
dist_lip = pd.crosstab(kal.lipatan_kalimat, kal.label, margins=True)
dist_file = pd.crosstab([df.lipatan_kalimat], [df.label], margins=True)
dur = df.pivot_table(index="lipatan_kalimat", columns="label", values="durasi_bersuara", aggfunc="median").round(2)
print("\nkalimat per lipatan x kelas:\n", dist_lip.to_string())
print("\nfile per lipatan x kelas:\n", dist_file.to_string())
print("\ndurasi bersuara median per lipatan x kelas:\n", dur.to_string())


# ---- baseline teks-saja (level kalimat, lipatan kalimat) ----
def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", str(s).lower())).strip()


X_txt = kal.teks.map(norm)
y_txt = kal.label.map(kls).to_numpy()
hasil_teks = {}
for nama, vec in {"char_2_5": TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
                  "kata_1_2": TfidfVectorizer(analyzer="word", ngram_range=(1, 2), sublinear_tf=True)}.items():
    pred = np.zeros(len(kal), int)
    for g in range(K):
        tr, te = (kal.lipatan_kalimat != g).to_numpy(), (kal.lipatan_kalimat == g).to_numpy()
        v = vec.fit(X_txt[tr])
        clf = LogisticRegression(max_iter=2000, class_weight="balanced").fit(v.transform(X_txt[tr]), y_txt[tr])
        pred[te] = clf.predict(v.transform(X_txt[te]))
    hasil_teks[nama] = {"balanced_accuracy": round(balanced_accuracy_score(y_txt, pred), 3),
                        "macro_f1": round(f1_score(y_txt, pred, average="macro"), 3),
                        "recall": [round(float(x), 3) for x in np.diag(confusion_matrix(y_txt, pred, normalize="true"))],
                        "cm": confusion_matrix(y_txt, pred).tolist()}
pred = np.zeros(len(kal), int)
for g in range(K):
    tr, te = (kal.lipatan_kalimat != g).to_numpy(), (kal.lipatan_kalimat == g).to_numpy()
    clf = LogisticRegression(max_iter=1000).fit(np.log(kal.loc[tr, ["n_huruf"]]), y_txt[tr])
    pred[te] = clf.predict(np.log(kal.loc[te, ["n_huruf"]]))
hasil_teks["jumlah_huruf_saja"] = {"balanced_accuracy": round(balanced_accuracy_score(y_txt, pred), 3),
                                   "macro_f1": round(f1_score(y_txt, pred, average="macro"), 3)}
print("\nbaseline teks-saja (kalimat belum pernah dilihat):", json.dumps(hasil_teks))

# ---- baseline durasi-saja per protokol ----
yv = df.label.map(kls).to_numpy()
ld = np.log(df[["durasi_bersuara"]].to_numpy())


def dur_ba(pasangan):
    ys, ps = [], []
    for tr, te in pasangan:
        c = LogisticRegression(max_iter=1000).fit(ld[tr], yv[tr])
        ys.append(yv[te])
        ps.append(c.predict(ld[te]))
    return round(balanced_accuracy_score(np.concatenate(ys), np.concatenate(ps)), 3)


P, G, R = df.penutur.to_numpy(), df.lipatan_kalimat.to_numpy(), df.lipatan_acak.to_numpy()
hasil_dur = {
    "LOSO (penutur saja)": dur_ba([(P != s, P == s) for s in sorted(set(P))]),
    "acak per file": dur_ba([(R != g, R == g) for g in range(K)]),
    "A: bebas kalimat, penutur ikut latih": dur_ba([(G != g, G == g) for g in range(K)]),
    "B: bebas kalimat + bebas penutur": dur_ba([((P != s) & (G != g), (P == s) & (G == g))
                                                 for s in sorted(set(P)) for g in range(K)]),
}
print("baseline durasi-saja (BA):", hasil_dur)

# ---- simpan ----
kol = ["path", "penutur", "gender_folder", "ch", "kalimat_no", "komponen", "label", "durasi_bersuara", "n_huruf",
       "lipatan_kalimat", "lipatan_acak", "sha256"]
df[kol].to_csv(OUT / "manifest_split.csv", index=False)
kal[["no", "label", "teks", "n_kata", "n_huruf", "komponen", "lipatan_kalimat"]].rename(
    columns={"no": "kalimat_no"}).to_csv(OUT / "kalimat_dan_kelompok.csv", index=False)
audit = {"sidik": SIDIK, "sidik_isi_split": sidik_split, "konfigurasi_split": KONF, "sha256_manifest": SHA_MANIFEST,
         "sha256_xls": SHA_XLS, "pemeriksaan": cek,
         "kalimat_per_lipatan_kelas": json.loads(dist_lip.to_json()),
         "file_per_lipatan_kelas": json.loads(dist_file.to_json()),
         "durasi_median_per_lipatan_kelas": json.loads(dur.to_json()),
         "baseline_teks_saja": hasil_teks, "baseline_durasi_saja": hasil_dur,
         "versi": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
                   "sklearn": sklearn.__version__},
         "git": subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()}
(OUT / "audit_split.json").write_text(json.dumps(audit, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
print("\nsidik isi split:", sidik_split)
