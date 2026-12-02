import pandas as pd, numpy as np, difflib, itertools, sys
from pathlib import Path
S = Path(sys.argv[1])
k = pd.read_csv(S / "kalimat.csv")
m = pd.read_csv("data/inesco/manifest.csv")
print("manifest:", len(m), "| status:", m.status.str[:5].value_counts().to_dict())
ok = m[m.status == "ok"].copy()
ok["kalimat_no"] = ok.kalimat_no.astype(int)
kode = {"anger": "Anger", "happiness": "Happiness", "sadness": "Sadness"}
j = ok.merge(k, left_on="kalimat_no", right_on="no", how="left", validate="many_to_one")
print("file tanpa kalimat di xls:", int(j.teks.isna().sum()))
print("label nama file == tipe xls:", bool((j.emosi.map(kode) == j.tipe).all()))
print("penutur dari folder == prefix nama:", bool((j.path.str.split("/").str[-1].str[:4] == j.penutur).all()))
print("gender folder:", j.groupby("penutur").gender_folder.unique().to_dict())
ct = j.groupby(["penutur", "kalimat_no"]).size()
print("file per (penutur, kalimat): nilai unik", ct.value_counts().to_dict())
per_kal = j.groupby("kalimat_no").penutur.nunique()
print("kalimat dengan 4 penutur:", int((per_kal == 4).sum()), "| 3 penutur:", list(per_kal[per_kal == 3].index), "| <3:", int((per_kal < 3).sum()))
print("kalimat 1..600 terwakili:", per_kal.index.min(), per_kal.index.max(), len(per_kal))
print("emosi per kalimat_no (maks):", j.groupby("kalimat_no").emosi.nunique().max())
# durasi bersuara per kalimat antar penutur: korelasi
pv = j.pivot_table(index="kalimat_no", columns="penutur", values="durasi_bersuara")
print("\nkorelasi durasi bersuara antar penutur (kalimat sama):\n", pv.corr().round(3).to_string())
acak = pv.apply(lambda s: s.sample(frac=1, random_state=0).to_numpy())
print("kontrol (urutan diacak):", round(float(np.corrcoef(pv.fcim.fillna(pv.fcim.mean()), acak.fyat.fillna(acak.fyat.mean()))[0, 1]), 3))
pv["n_huruf"] = k.set_index("no").n_huruf
print("korelasi durasi vs jumlah huruf teks:", pv.corr()["n_huruf"].drop("n_huruf").round(3).to_dict())
# korelasi dalam kelas (agar bukan efek beda kelas)
pv["tipe"] = k.set_index("no").tipe
for tp, g in pv.groupby("tipe"):
    print(f"  dalam {tp}: r(fcim,fyat)={g.fcim.corr(g.fyat):.3f} r(mbaz,mdpa)={g.mbaz.corr(g.mdpa):.3f} r(dur rata, huruf)={g[['fcim','fyat','mbaz','mdpa']].mean(1).corr(g.n_huruf):.3f}")
print("\ndurasi bersuara median per penutur x emosi:\n", j.pivot_table(index="penutur", columns="emosi", values="durasi_bersuara", aggfunc="median").round(2).to_string())
# kemiripan teks antar kalimat
t = k.teks.astype(str).str.lower().str.replace(r"[^\w\s]", "", regex=True).str.split().str.join(" ").tolist()
mir = []
for a, b in itertools.combinations(range(len(t)), 2):
    if abs(len(t[a]) - len(t[b])) > 0.3 * max(len(t[a]), len(t[b]), 1): continue
    r = difflib.SequenceMatcher(None, t[a], t[b]).ratio()
    if r >= 0.8: mir.append((k.no[a], k.no[b], k.tipe[a], k.tipe[b], round(r, 2), t[a], t[b]))
mir = pd.DataFrame(mir, columns=["no_a", "no_b", "tipe_a", "tipe_b", "rasio", "teks_a", "teks_b"])
print("\npasangan teks mirip (rasio >= 0,8):", len(mir), "| lintas emosi:", int((mir.tipe_a != mir.tipe_b).sum()))
print(mir.to_string(index=False))
mir.to_csv(S / "teks_mirip.csv", index=False)
j.to_csv(S / "manifest_gabung.csv", index=False)
