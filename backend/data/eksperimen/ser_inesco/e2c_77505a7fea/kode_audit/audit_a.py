import pandas as pd, numpy as np, re, collections, sys
from pathlib import Path
S = Path(sys.argv[1])
c = pd.read_csv(S / "sheet_600 Sentences.csv")
t = c.pivot(index="baris", columns="kolom", values="nilai")
t.columns = [str(x) for x in t.iloc[0]]; t = t.iloc[1:]
t = t.rename(columns={"NO": "no", "SENTENCES (INDONESIAN)": "teks", "TYPE OF EXPRESSION": "tipe"})
print("baris xls:", len(t), "| kolom:", list(t.columns))
t["no"] = t["no"].astype(float)
print("no bulat semua:", bool((t.no % 1 == 0).all()), "| unik:", t.no.nunique(), "| min/maks:", t.no.min(), t.no.max(), "| 1..600 lengkap:", set(t.no.astype(int)) == set(range(1, 601)))
t["no"] = t.no.astype(int)
print("tipe:", t.tipe.value_counts().to_dict())
for tp, g in t.groupby("tipe"):
    print(f"  {tp}: no {g.no.min()}-{g.no.max()} n={len(g)} kontigu={g.no.max()-g.no.min()+1==len(g)}")
t["teks_norm"] = t.teks.astype(str).str.lower().str.strip().str.replace(r"[^\w\s]", "", regex=True).str.replace(r"\s+", " ", regex=True)
dup = t[t.duplicated("teks_norm", keep=False)].sort_values("teks_norm")
print("\nteks duplikat (setelah normalisasi):", len(dup))
print(dup[["no", "tipe", "teks"]].to_string(index=False)[:3000])
lint = dup.groupby("teks_norm").tipe.nunique()
print("teks yang sama dengan >1 tipe emosi:", int((lint > 1).sum()))
t["n_kata"] = t.teks_norm.str.split().str.len(); t["n_huruf"] = t.teks_norm.str.replace(" ", "").str.len()
print("\npanjang teks per tipe:\n", t.groupby("tipe")[["n_kata", "n_huruf"]].describe().round(1).to_string())
# kata khas per kelas
kata = {tp: collections.Counter(w for s in g.teks_norm for w in set(s.split())) for tp, g in t.groupby("tipe")}
for tp, cnt in kata.items():
    print(f"\n{tp}: 15 kata teratas (jumlah kalimat):", cnt.most_common(15))
semua = set().union(*kata.values())
eksklusif = {tp: sum(1 for w in cnt if all(w not in kata[o] for o in kata if o != tp)) for tp, cnt in kata.items()}
print("\nkosakata per tipe:", {tp: len(c_) for tp, c_ in kata.items()}, "| kata eksklusif:", eksklusif)
# contoh acak per tipe
rng = np.random.default_rng(0)
for tp, g in t.groupby("tipe"):
    print(f"\ncontoh {tp}:", list(g.teks.iloc[rng.choice(len(g), 8, replace=False)]))
t[["no", "tipe", "teks", "n_kata", "n_huruf"]].to_csv(S / "kalimat.csv", index=False)
