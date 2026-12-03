"""Bandingkan dua laporan `ml.eval_ser` (baseline vs eksperimen) TANPA inferensi: hanya membaca laporan.json.

Sebelum membandingkan, skrip memastikan kedua run setara (gagal keras bila tidak):
  - konfigurasi sama persis, kecuali `out`, `bobot_kelas`, `normalisasi`, dan `seed_model` (yang tiga terakhir
    dicetak untuk kedua run; laporan lama tanpa kunci itu dianggap `tidak`/`tidak`/seed);
  - split, jumlah baris/file, durasi produksi, file gagal, kebocoran, dan skema label sama;
  - sidik split (SHA-256 daftar file per split) sama bila kedua laporan memilikinya;
  - untuk setiap mode/split/kelompok: n_file, n_pembicara, distribusi label benar, dan jumlah baris confusion sama.

Presisi dan F1 per kelas dihitung dari confusion matrix yang tersimpan. Prediksi = argmax (tidak berubah oleh
temperature scaling). Semua angka bersifat deskriptif dari satu run per lengan; tidak ada uji signifikansi.

Contoh (dari folder backend):
  python -m ml.banding_ser --baseline data/eksperimen/eval_ser/run_utama_v1/laporan.json \
      --eksperimen data/eksperimen/eval_ser/run_class_weight_v1/laporan.json
Keluaran: <folder eksperimen>/banding_vs_<folder baseline>.{json,md}; gagal bila sudah ada (tidak menimpa).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

IZIN_BEDA_KONFIG = {"out", "bobot_kelas", "normalisasi", "seed_model"}
SAMA_PERSIS = ("skema_label", "split", "jumlah", "durasi_produksi", "file_gagal", "kebocoran")
SPLIT_URUT = ("uji_indo", "uji", "val")
FOKUS_INDO = ("dataset=inesco", "dataset=indowave", "dataset=indo_actor")


class TidakSetara(RuntimeError):
    pass


def perlakuan(lap: dict) -> dict:
    k = lap["konfigurasi"]
    return {"bobot_kelas": k.get("bobot_kelas") or "tidak", "normalisasi": k.get("normalisasi") or "tidak",
            "seed_model": k["seed"] if k.get("seed_model") is None else k["seed_model"]}


def _wajib(syarat: bool, pesan: str) -> None:
    if not syarat:
        raise TidakSetara(pesan)


def periksa_setara(a: dict, b: dict) -> list[str]:
    catatan = []
    ka, kb = a["konfigurasi"], b["konfigurasi"]
    beda = sorted(k for k in set(ka) | set(kb) if k not in IZIN_BEDA_KONFIG and ka.get(k) != kb.get(k))
    _wajib(not beda, f"konfigurasi berbeda: {[(k, ka.get(k), kb.get(k)) for k in beda]}")
    for kunci in SAMA_PERSIS:
        _wajib(a.get(kunci) == b.get(kunci), f"'{kunci}' berbeda antara baseline dan eksperimen")
    sa, sb = a.get("sidik_split"), b.get("sidik_split")
    if sa and sb:
        _wajib(sa == sb, f"sidik split berbeda: {sa} vs {sb}")
        catatan.append("sidik split (SHA-256 daftar file per split) identik")
    else:
        catatan.append("salah satu laporan tidak punya sidik_split; kesetaraan test set dibuktikan dari konfigurasi, "
                       "split, jumlah, dan label benar per kelompok (lihat di bawah)")
    _wajib(set(a["mode"]) == set(b["mode"]), "himpunan mode berbeda")
    n_kel = 0
    for mode in a["mode"]:
        ha, hb = a["mode"][mode], b["mode"][mode]
        _wajib(ha["status"] == hb["status"], f"status mode {mode} berbeda")
        if ha["status"] != "ok":
            continue
        for s in SPLIT_URUT:
            ga, gb = ha["hasil"][s]["terkalibrasi"], hb["hasil"][s]["terkalibrasi"]
            _wajib(set(ga) == set(gb), f"kelompok {mode}/{s} berbeda")
            for g in ga:
                ma, mb = ga[g], gb[g]
                for k in ("n_file", "n_pembicara", "distribusi_kelas"):
                    _wajib(ma[k] == mb[k], f"{mode}/{s}/{g}: '{k}' berbeda ({ma[k]} vs {mb[k]})")
                ra = np.asarray(ma["confusion"]["baris_benar_kolom_prediksi"]).sum(1).tolist()
                rb = np.asarray(mb["confusion"]["baris_benar_kolom_prediksi"]).sum(1).tolist()
                _wajib(ra == rb, f"{mode}/{s}/{g}: label benar (baris confusion) berbeda")
                n_kel += 1
    catatan.append(f"{n_kel} kelompok mode/split/kelompok: n_file, n_pembicara, dan label benar identik")
    pa, pb = perlakuan(a), perlakuan(b)
    for kunci in pa:
        catatan.append(f"{kunci}: baseline `{pa[kunci]}`, eksperimen `{pb[kunci]}`")
    n_beda = sum(pa[k] != pb[k] for k in pa)
    if n_beda > 1:
        catatan.append(f"PERINGATAN: {n_beda} perlakuan berbeda sekaligus; efeknya tidak bisa dipisahkan")
    return catatan


def per_kelas(m: dict) -> dict:
    """Recall/presisi/F1/support + porsi prediksi dan porsi label benar, dari confusion."""
    kelas = m["confusion"]["label"]
    C = np.asarray(m["confusion"]["baris_benar_kolom_prediksi"], dtype=float)
    n = C.sum()
    out = {}
    for c, nama in enumerate(kelas):
        tp, sup, pred = C[c, c], C[c].sum(), C[:, c].sum()
        rec = tp / sup if sup else None
        pre = tp / pred if pred else None
        if rec is None:
            f1 = None                       # kelas tidak ada di label benar
        elif pre is None or pre + rec == 0:
            f1 = 0.0                        # ada di label benar tetapi tidak pernah (benar) diprediksi
        else:
            f1 = 2 * pre * rec / (pre + rec)
        out[nama] = {"support": int(sup), "recall": _r(rec), "presisi": _r(pre), "f1": _r(f1),
                     "porsi_prediksi": _r(pred / n if n else None), "porsi_benar": _r(sup / n if n else None)}
    return out


def _r(x):
    return None if x is None else round(float(x), 4)


def _d(a, b):
    return None if a is None or b is None else round(b - a, 4)


def ringkas(m: dict) -> dict:
    ab = m.get("abstain") or {}
    return {"n_file": m["n_file"], "n_pembicara": m["n_pembicara"], "ba": m["ba"], "ba_peluang": m["ba_peluang"],
            "ba_ci95_per_pembicara": m["ba_ci95_per_pembicara"], "macro_f1": m["macro_f1"],
            "ece": m["ece"], "brier": m["brier"], "nll": m["nll"],
            "cakupan": ab.get("cakupan"), "ba_selektif": ab.get("ba_selektif"),
            "ba_abstain_dihitung_salah": ab.get("ba_abstain_dihitung_salah"),
            "n_kelas_terlayani": ab.get("n_kelas_terlayani"), "n_kelas": ab.get("n_kelas"),
            "recall_selektif": {k: v["recall_selektif"] for k, v in (ab.get("per_kelas") or {}).items()},
            "per_kelas": per_kelas(m), "confusion": m["confusion"]}


def bandingkan(a: dict, b: dict) -> dict:
    hasil = {}
    for mode in a["mode"]:
        ha, hb = a["mode"][mode], b["mode"][mode]
        if ha["status"] != "ok":
            hasil[mode] = {"status": ha["status"]}
            continue
        hm = {"T": [ha["T"], hb["T"]], "ambang": [ha["ambang"], hb["ambang"]],
              "cakupan_val": [ha["cakupan_val"], hb["cakupan_val"]], "split": {}}
        for s in SPLIT_URUT:
            ga, gb = ha["hasil"][s]["terkalibrasi"], hb["hasil"][s]["terkalibrasi"]
            ma_, mb_ = ha["hasil"][s]["mentah"], hb["hasil"][s]["mentah"]
            kel = {}
            for g in ga:
                ra, rb = ringkas(ga[g]), ringkas(gb[g])
                ra["ece_mentah"], rb["ece_mentah"] = ma_[g]["ece"], mb_[g]["ece"]
                ra["nll_mentah"], rb["nll_mentah"] = ma_[g]["nll"], mb_[g]["nll"]
                kel[g] = {"baseline": ra, "eksperimen": rb, "fokus": fokus(ra, rb)}
            mk = (ha["hasil"][s]["ringkasan_dataset"]["makro_antar_dataset"],
                  hb["hasil"][s]["ringkasan_dataset"]["makro_antar_dataset"])
            hm["split"][s] = {"kelompok": kel, "makro_antar_dataset": {"baseline": mk[0], "eksperimen": mk[1]}}
        hasil[mode] = hm
    return hasil


def fokus(ra: dict, rb: dict) -> dict:
    """Jawaban deskriptif atas 4 pertanyaan fokus (tanpa ambang keputusan)."""
    pa, pb = ra["per_kelas"], rb["per_kelas"]
    ada = [k for k in pa if pa[k]["support"]]
    d_rec = {k: _d(pa[k]["recall"], pb[k]["recall"]) for k in ada}
    return {
        "delta_recall": d_rec,
        "delta_presisi": {k: _d(pa[k]["presisi"], pb[k]["presisi"]) for k in ada},
        "delta_f1": {k: _d(pa[k]["f1"], pb[k]["f1"]) for k in ada},
        "porsi_prediksi_negatif_aktif": [pa["negatif_aktif"]["porsi_prediksi"], pb["negatif_aktif"]["porsi_prediksi"]],
        "porsi_benar_negatif_aktif": pa["negatif_aktif"]["porsi_benar"],
        "kelas_recall_turun": sorted(k for k, v in d_rec.items() if v is not None and v < 0),
        "delta_ba": _d(ra["ba"], rb["ba"]), "delta_macro_f1": _d(ra["macro_f1"], rb["macro_f1"]),
    }


# ------------------------------------------------------------------ markdown
def _f(x, n=3):
    return "–" if x is None else f"{x:.{n}f}"


def _fd(x):
    return "–" if x is None else f"{x:+.3f}"


def _ci(c):
    return "–" if not c else f"[{c[0]:.3f}; {c[1]:.3f}]"


def tulis_md(lap: dict, path: Path) -> None:
    L = [f"# Banding SER: `{lap['baseline']}` vs `{lap['eksperimen']}`", "",
         "Deskriptif, satu run per lengan, tanpa uji signifikansi. CI = bootstrap per pembicara per lengan "
         "(bukan CI selisih). Presisi/F1/porsi prediksi dihitung dari confusion yang tersimpan.", "",
         "## Kesetaraan run", ""] + [f"- {c}" for c in lap["kesetaraan"]] + [""]
    bk = lap.get("bobot_kelas_eksperimen")
    if bk and bk.get("mode") != "tidak":
        L += [f"Bobot kelas eksperimen ({bk['dihitung_dari']}): {bk['bobot_per_kelas']}; "
              f"porsi baris latih {bk['porsi_baris_latih']}.", ""]
    for mode, hm in lap["mode"].items():
        L += [f"## Mode {mode}", ""]
        if "split" not in hm:
            L += [f"Tidak dievaluasi ({hm['status']}).", ""]
            continue
        L += [f"T {_f(hm['T'][0])} → {_f(hm['T'][1])}; ambang {_f(hm['ambang'][0])} → {_f(hm['ambang'][1])}; "
              f"cakupan val {_f(hm['cakupan_val'][0])} → {_f(hm['cakupan_val'][1])} (semua dari val).", ""]
        for s in SPLIT_URUT:
            sp = hm["split"][s]
            mk = sp["makro_antar_dataset"]
            L += [f"### {mode} / {s}" + (" (OPTIMISTIS: T & ambang dipilih di sini)" if s == "val" else ""), ""]
            if mk["baseline"].get("ba") is not None:
                L += [f"BA makro antar-dataset: {_f(mk['baseline']['ba'])} → {_f(mk['eksperimen']['ba'])} "
                      f"(peluang {_f(mk['baseline']['ba_peluang'])}); BA selektif "
                      f"{_f(mk['baseline']['ba_selektif'])} → {_f(mk['eksperimen']['ba_selektif'])}.", ""]
            L += ["| kelompok | n file / spk | BA (CI) base | BA (CI) eksp | ΔBA | macro-F1 base → eksp | "
                  "ECE | Brier | NLL | cakupan | BA selektif | kelas terlayani |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
            for g, v in sp["kelompok"].items():
                a, b = v["baseline"], v["eksperimen"]
                L.append(f"| {g} | {a['n_file']} / {a['n_pembicara']} | {_f(a['ba'])} {_ci(a['ba_ci95_per_pembicara'])} | "
                         f"{_f(b['ba'])} {_ci(b['ba_ci95_per_pembicara'])} | {_fd(v['fokus']['delta_ba'])} | "
                         f"{_f(a['macro_f1'])} → {_f(b['macro_f1'])} | {_f(a['ece'])} → {_f(b['ece'])} | "
                         f"{_f(a['brier'])} → {_f(b['brier'])} | {_f(a['nll'])} → {_f(b['nll'])} | "
                         f"{_f(a['cakupan'])} → {_f(b['cakupan'])} | {_f(a['ba_selektif'])} → {_f(b['ba_selektif'])} | "
                         f"{a['n_kelas_terlayani']} → {b['n_kelas_terlayani']} / {a['n_kelas']} |")
            L.append("")
            for g, v in sp["kelompok"].items():
                if s != "uji_indo" and g != "semua":
                    continue
                a, b = v["baseline"], v["eksperimen"]
                L += [f"#### {mode} / {s} / {g} — per kelas", "",
                      "| kelas | support | recall | presisi | F1 | porsi prediksi (benar) | recall selektif |",
                      "|---|---|---|---|---|---|---|"]
                for k, pa in a["per_kelas"].items():
                    pb = b["per_kelas"][k]
                    if not pa["support"] and not pa["porsi_prediksi"] and not pb["porsi_prediksi"]:
                        continue
                    L.append(f"| {k} | {pa['support']} | {_f(pa['recall'])} → {_f(pb['recall'])} | "
                             f"{_f(pa['presisi'])} → {_f(pb['presisi'])} | {_f(pa['f1'])} → {_f(pb['f1'])} | "
                             f"{_f(pa['porsi_prediksi'])} → {_f(pb['porsi_prediksi'])} ({_f(pa['porsi_benar'])}) | "
                             f"{_f(a['recall_selektif'].get(k))} → {_f(b['recall_selektif'].get(k))} |")
                lab = a["confusion"]["label"]
                L += ["", "Confusion (baris benar, kolom prediksi; baseline → eksperimen):", "",
                      "| benar ↓ | " + " | ".join(lab) + " |", "|---" * (len(lab) + 1) + "|"]
                Ca, Cb = a["confusion"]["baris_benar_kolom_prediksi"], b["confusion"]["baris_benar_kolom_prediksi"]
                L += [f"| {lab[i]} | " + " | ".join(f"{Ca[i][j]} → {Cb[i][j]}" for j in range(len(lab))) + " |"
                      for i in range(len(lab)) if sum(Ca[i])]
                fk = v["fokus"]
                pn = fk["porsi_prediksi_negatif_aktif"]
                L += ["", f"Fokus: Δrecall positif {_fd(fk['delta_recall'].get('positif'))}, Δrecall negatif_pasif "
                      f"{_fd(fk['delta_recall'].get('negatif_pasif'))}; porsi prediksi negatif_aktif {_f(pn[0])} → "
                      f"{_f(pn[1])} (benar {_f(fk['porsi_benar_negatif_aktif'])}); kelas yang recall-nya turun: "
                      f"{', '.join(fk['kelas_recall_turun']) or 'tidak ada'}.", ""]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--baseline", type=Path, required=True, help="laporan.json run baseline")
    ap.add_argument("--eksperimen", type=Path, required=True, help="laporan.json run eksperimen")
    ap.add_argument("--out", type=Path, help="awalan berkas keluaran (tanpa ekstensi)")
    args = ap.parse_args(argv)
    a = json.loads(args.baseline.read_text(encoding="utf-8"))
    b = json.loads(args.eksperimen.read_text(encoding="utf-8"))
    awal = args.out or args.eksperimen.parent / f"banding_vs_{args.baseline.parent.name}"
    pj, pm = awal.with_suffix(".json"), awal.with_suffix(".md")
    for p in (pj, pm):
        if p.exists():
            ap.error(f"{p} sudah ada (tidak ditimpa)")
    try:
        kesetaraan = periksa_setara(a, b)
    except TidakSetara as exc:
        raise SystemExit(f"Run TIDAK setara, perbandingan dibatalkan: {exc}")
    lap = {"baseline": args.baseline.parent.name, "eksperimen": args.eksperimen.parent.name,
           "kesetaraan": kesetaraan, "bobot_kelas_eksperimen": b.get("bobot_kelas"), "mode": bandingkan(a, b)}
    pj.write_text(json.dumps(lap, indent=2, ensure_ascii=False), encoding="utf-8")
    tulis_md(lap, pm)
    print("\n".join(kesetaraan))
    print(f"Banding: {pm}")
    return lap


if __name__ == "__main__":
    main()
