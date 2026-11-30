"""Training model klasifikasi emosi suara EchoMirror dari dataset publik.

Dataset yang didukung (unduh sendiri, lihat ml/README.md):
  --ravdess  folder RAVDESS Audio_Speech_Actors_01-24   (24 aktor, 8 emosi)
  --tess     folder TESS Toronto emotional speech set     (2 pembicara, 7 emosi)
  --crema    folder CREMA-D AudioWAV (opsional)           (91 aktor, 6 emosi)

Dataset Bahasa Indonesia (CC BY 4.0, Mendeley Data):
  --indowave    IndoWaveSentiment, AA-EE-II-RR.wav      (10 aktor, 5 emosi; disappointed -> sad)
  --indo-actor  subset Actor "Indonesian Emotional Speech…", {f|m}_NN_emosi.wav (2 aktor, 7 emosi)

Contoh:
  cd backend
  python -m ml.train_emotion --ravdess data/ravdess --tess data/tess --augment
  # gabungan: data Indonesia ikut dilatih, dievaluasi per pembicara
  python -m ml.train_emotion --ravdess data/ravdess --crema data/crema --indowave data/indowave --indo-actor data/indo_actor --augment
  # uji lintas bahasa murni: model final dilatih bahasa Inggris saja, diuji pada data Indonesia
  python -m ml.train_emotion --ravdess data/ravdess --crema data/crema --indowave data/indowave --indo-actor data/indo_actor --augment --test-indo

Evaluasi memakai StratifiedGroupKFold berdasarkan PEMBICARA, jadi skor yang dilaporkan
adalah performa pada suara orang yang belum pernah didengar model (lebih jujur).
Bila data Indonesia diberikan, metrics juga berisi "cross_lingual_id":
  en_only  = dilatih data Inggris saja, diuji pada seluruh data Indonesia (selalu dihitung)
  combined = mode gabungan, skor CV per pembicara khusus baris Indonesia (tidak ada pada --test-indo)
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import joblib
import numpy as np
from joblib import Parallel, delayed
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app import features  # noqa: E402
from app.audio import decode_file, peak_normalize, trim_silence  # noqa: E402
from app.config import settings  # noqa: E402

RAVDESS_MAP = {"01": "neutral", "02": "neutral", "03": "happy", "04": "sad",
               "05": "angry", "06": "fear", "07": "disgust", "08": "surprise"}
TESS_MAP = {"neutral": "neutral", "happy": "happy", "sad": "sad", "angry": "angry", "fear": "fear",
            "disgust": "disgust", "ps": "surprise", "surprised": "surprise", "surprise": "surprise"}
CREMA_MAP = {"NEU": "neutral", "HAP": "happy", "SAD": "sad", "ANG": "angry", "FEA": "fear", "DIS": "disgust"}
# IndoWaveSentiment "File Naming Guidelines": 01 neutral, 02 happy, 03 surprise, 04 disgust, 05 disappointed
INDOWAVE_MAP = {"01": "neutral", "02": "happy", "03": "surprise", "04": "disgust", "05": "sad"}
# Indonesian Emotional Speech, README §3: nama emosi ada di akhir nama file
INDO_ACTOR_MAP = {"neutral": "neutral", "happiness": "happy", "sadness": "sad", "fear": "fear",
                  "anger": "angry", "disgust": "disgust", "surprise": "surprise"}
INDO_PREFIXES = ("indowave_", "indo_actor_")

# Klip panjang (aktor Indonesia sampai 73 dtk) dipotong seperti saat serving (emotion.analyze memakai
# jendela segment_seconds). Dibatasi per file agar satu rekaman panjang tidak mendominasi data.
MAX_SEGMENTS_PER_FILE = 6


def is_indo(speaker: str) -> bool:
    return speaker.startswith(INDO_PREFIXES)


# ----------------------------------------------------------------- dataset index
def index_ravdess(root: Path):
    for p in sorted(root.rglob("*.wav")):
        parts = p.stem.split("-")
        if len(parts) != 7 or parts[1] != "01":  # 01 = speech (bukan song)
            continue
        lab = RAVDESS_MAP.get(parts[2])
        if lab:
            yield p, lab, f"ravdess_{parts[6]}"


def index_tess(root: Path):
    for p in sorted(root.rglob("*.wav")):
        tok = p.stem.lower().split("_")
        if len(tok) < 3:
            continue
        lab = TESS_MAP.get(tok[-1])
        if lab:
            yield p, lab, f"tess_{tok[0]}"


def index_crema(root: Path):
    for p in sorted(root.rglob("*.wav")):
        tok = p.stem.split("_")
        if len(tok) >= 3 and tok[2] in CREMA_MAP:
            yield p, CREMA_MAP[tok[2]], f"crema_{tok[0]}"


def index_indowave(root: Path):
    for p in sorted(root.rglob("*.wav")):
        parts = p.stem.split("-")  # aktor-emosi-intensitas-ulangan, mis. 07-03-02-03
        if len(parts) == 4 and parts[1] in INDOWAVE_MAP:
            yield p, INDOWAVE_MAP[parts[1]], f"indowave_{parts[0]}"


def index_indo_actor(root: Path):
    for p in sorted(root.rglob("*.wav")):
        tok = p.stem.split("_")  # {f|m}_{nomor}_{emosi}, mis. f_01_neutral
        if len(tok) == 3 and tok[0] in ("f", "m") and tok[2] in INDO_ACTOR_MAP:
            yield p, INDO_ACTOR_MAP[tok[2]], f"indo_actor_{tok[0]}"


# ------------------------------------------------------------------ features
def _augment(y: np.ndarray, rng: np.random.Generator) -> list[np.ndarray]:
    """Simulasi mikrofon laptop/HP: noise ringan + perubahan gain."""
    out = []
    sig = float(np.sqrt(np.mean(y**2)) + 1e-9)
    snr_db = rng.uniform(15, 30)
    noise = rng.normal(0, sig / (10 ** (snr_db / 20)), y.size)
    out.append(np.clip(y + noise, -1, 1).astype(np.float32))
    out.append(np.clip(y * rng.uniform(0.4, 0.8), -1, 1).astype(np.float32))
    return out


def chunks(y: np.ndarray, sr: int = features.SR) -> list[np.ndarray]:
    """Klip ≤ 2 jendela dipakai utuh (RAVDESS/CREMA/IndoWave); klip lebih panjang dipotong per jendela."""
    win = settings.segment_seconds
    if y.size <= 2 * win * sr:
        return [y]
    segs = [s for _, s in features.segments(y, sr, win)]
    if len(segs) > MAX_SEGMENTS_PER_FILE:
        idx = np.linspace(0, len(segs) - 1, MAX_SEGMENTS_PER_FILE).round().astype(int)
        segs = [segs[i] for i in idx]
    return segs


def _featurize(path: Path, augment: bool, seed: int):
    """Kembalikan daftar (vektor fitur, is_augmented) untuk satu file."""
    try:
        y = peak_normalize(trim_silence(decode_file(path, features.SR)))
    except Exception as exc:
        return path, None, str(exc)
    if y.size < features.SR // 4:
        return path, None, "terlalu pendek"
    rng = np.random.default_rng(seed)
    feats = []
    for seg in chunks(y):
        feats.append((features.extract(seg), False))
        if augment:
            feats += [(features.extract(a), True) for a in _augment(seg, rng)]
    return path, feats, None


def build_matrix(items, augment: bool, n_jobs: int):
    t0 = time.time()
    results = Parallel(n_jobs=n_jobs, verbose=5)(
        delayed(_featurize)(p, augment, i) for i, (p, _, _) in enumerate(items)
    )
    X, y, g, is_aug = [], [], [], []
    errors = 0
    for (path, feats, err), (_, lab, spk) in zip(results, items):
        if feats is None:
            errors += 1
            continue
        for f, aug in feats:
            X.append(f); y.append(lab); g.append(spk); is_aug.append(aug)
    print(f"Fitur: {len(X)} baris dari {len(items)} file ({errors} gagal) dalam {time.time() - t0:.0f} dtk")
    return np.asarray(X, np.float32), np.asarray(y), np.asarray(g), np.asarray(is_aug)


# ------------------------------------------------------------------ models
def candidates(seed: int):
    return {
        "random_forest": make_pipeline(
            StandardScaler(),
            RandomForestClassifier(n_estimators=300, min_samples_leaf=2, max_features="sqrt",
                                   class_weight="balanced_subsample", n_jobs=-1, random_state=seed),
        ),
        "mlp": make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(256, 128), alpha=1e-3, batch_size=128, learning_rate_init=1e-3,
                          max_iter=300, early_stopping=True, n_iter_no_change=15, random_state=seed),
        ),
    }


def cross_validate(model_factory, X, y, g, is_aug, folds: int, seed: int, verbose: bool = True):
    """CV per pembicara. Sampel augmentasi hanya dipakai di fold TRAIN, tidak pernah di TEST."""
    n_groups = len(set(g))
    k = max(2, min(folds, n_groups))
    cv = StratifiedGroupKFold(n_splits=k, shuffle=True, random_state=seed)
    y_true, y_pred, g_true = [], [], []
    for i, (tr, te) in enumerate(cv.split(X, y, g), 1):
        t0 = time.time()
        te = te[~is_aug[te]]
        m = model_factory()
        m.fit(X[tr], y[tr])
        pred = m.predict(X[te])
        y_true += list(y[te]); y_pred += list(pred); g_true += list(g[te])
        if verbose:
            print(f"    fold {i}/{k}: latih {len(tr):,} baris, uji {len(te):,} baris ({len(set(g[te]))} pembicara), "
                  f"akurasi fold {accuracy_score(y[te], pred):.3f}, {time.time() - t0:.0f} dtk", flush=True)
    return np.asarray(y_true), np.asarray(y_pred), k, np.asarray(g_true)


def lang_score(y_true, y_pred) -> dict:
    """Skor pada subset bahasa Indonesia. Macro-F1 hanya atas emosi yang ada di data uji."""
    labels = sorted(set(y_true))
    return {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_true, y_pred, labels=labels, average="macro", zero_division=0)), 4),
        "n_test": int(len(y_true)),
    }


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ravdess", type=Path)
    ap.add_argument("--tess", type=Path)
    ap.add_argument("--crema", type=Path)
    ap.add_argument("--indowave", type=Path, help="IndoWaveSentiment (Mendeley j9ytfdzy27)")
    ap.add_argument("--indo-actor", type=Path, dest="indo_actor", help="subset Actor dari Mendeley d65tc8fwcg")
    ap.add_argument("--test-indo", action="store_true",
                    help="data Indonesia TIDAK ikut dilatih; hanya dipakai menguji model bahasa Inggris")
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "models" / "emotion.joblib")
    ap.add_argument("--model", choices=["auto", "random_forest", "mlp"], default="auto")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--augment", action="store_true", help="tambah noise & gain untuk ketahanan mikrofon")
    ap.add_argument("--jobs", type=int, default=-1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--limit", type=int, default=0, help="batasi jumlah file (untuk uji cepat)")
    return ap


def parse_args(argv=None) -> argparse.Namespace:
    """Dipakai CLI dan notebook, supaya opsi keduanya sama persis."""
    return build_parser().parse_args(argv)


def collect(args) -> list[tuple[Path, str, str]]:
    """Daftar (path, label, pembicara) dari semua dataset yang diminta."""
    items = []
    if args.ravdess: items += list(index_ravdess(args.ravdess))
    if args.tess: items += list(index_tess(args.tess))
    if args.crema: items += list(index_crema(args.crema))
    if args.indowave: items += list(index_indowave(args.indowave))
    if args.indo_actor: items += list(index_indo_actor(args.indo_actor))
    if not items:
        raise ValueError("Tidak ada file audio ditemukan. Isi minimal satu dari --ravdess / --tess / --crema")
    if args.limit:
        rng = np.random.default_rng(args.seed)
        items = [items[i] for i in sorted(rng.choice(len(items), min(args.limit, len(items)), replace=False))]
    id_items = [it for it in items if is_indo(it[2])]
    if args.test_indo and (not id_items or len(id_items) == len(items)):
        raise ValueError("--test-indo butuh dataset Inggris (--ravdess/--tess/--crema) DAN Indonesia "
                         "(--indowave/--indo-actor)")
    print(f"File: {len(items)} | label: {dict(Counter(l for _, l, _ in items))} | pembicara: {len({s for *_, s in items})}")
    if id_items:
        print(f"  di antaranya Indonesia: {len(id_items)} file, {len({s for *_, s in id_items})} pembicara"
              f" ({'hanya untuk uji' if args.test_indo else 'ikut dilatih'})")
    return items


def train(args, items, X, y, g, is_aug) -> dict:
    """CV per pembicara untuk tiap kandidat, pilih terbaik, latih final, uji lintas bahasa, simpan.
    Mengembalikan isi metrics.json (juga dipakai notebook untuk grafik)."""
    id_items = [it for it in items if is_indo(it[2])]
    train_items = [it for it in items if not (args.test_indo and is_indo(it[2]))]
    indo = np.array([is_indo(s) for s in g], dtype=bool)
    tm = ~indo if args.test_indo else np.ones(len(X), dtype=bool)  # baris untuk CV + model final
    combined = bool(indo.any()) and not args.test_indo

    names = ["random_forest", "mlp"] if args.model == "auto" else [args.model]
    report = {}
    for name in names:
        t0 = time.time()
        print(f"[{name}] cross-validation per pembicara…", flush=True)
        yt, yp, k, gte = cross_validate(lambda n=name: candidates(args.seed)[n],
                                        X[tm], y[tm], g[tm], is_aug[tm], args.folds, args.seed)
        report[name] = {
            "cv_folds": k,
            "accuracy": round(float(accuracy_score(yt, yp)), 4),
            "macro_f1": round(float(f1_score(yt, yp, average="macro")), 4),
            "seconds": round(time.time() - t0, 1),
            "per_class": classification_report(yt, yp, output_dict=True, zero_division=0),
            "labels": sorted(set(yt)),
            "confusion": confusion_matrix(yt, yp, labels=sorted(set(yt))).tolist(),
        }
        print(f"[{name}] speaker-independent CV ({k} fold): acc={report[name]['accuracy']:.3f} "
              f"macro-F1={report[name]['macro_f1']:.3f}")
        if combined:
            sel = np.array([is_indo(s) for s in gte], dtype=bool)
            report[name]["combined_id"] = lang_score(yt[sel], yp[sel])
            print(f"    hanya baris Indonesia: acc={report[name]['combined_id']['accuracy']:.3f} "
                  f"macro-F1={report[name]['combined_id']['macro_f1']:.3f}")

    best = max(names, key=lambda n: report[n]["macro_f1"])
    print(f"Model terpilih: {best}. Melatih ulang pada seluruh data latih…")
    final = candidates(args.seed)[best]
    final.fit(X[tm], y[tm])

    cross = None
    if indo.any():
        test = indo & ~is_aug
        if args.test_indo:
            en_model = final  # model final memang hanya melihat data Inggris
        else:
            en_model = candidates(args.seed)[best]
            en_model.fit(X[~indo], y[~indo])
        id_labels = sorted(set(y[test].tolist()))
        cross = {
            "mode": "test_indo" if args.test_indo else "combined",
            "datasets": [n for n in ("indowave", "indo_actor") if getattr(args, n)],
            "n_files": len(id_items),
            "n_speakers": len({s for *_, s in id_items}),
            "labels": id_labels,
            "chance": round(1 / len(id_labels), 4),
            "en_only": lang_score(y[test], en_model.predict(X[test])),
            "combined": report[best]["combined_id"] if combined else None,
        }
        print(f"Lintas bahasa (latih Inggris, uji Indonesia): acc={cross['en_only']['accuracy']:.3f} "
              f"macro-F1={cross['en_only']['macro_f1']:.3f} (tebak acak ≈ {cross['chance']:.3f})")

    metrics = {
        "best": best,
        "results": report,
        "n_rows": int(tm.sum()),
        "n_files": len(train_items),
        "n_speakers": len(set(g[tm])),
        "label_counts": dict(Counter(y[tm & ~is_aug].tolist())),
        "datasets": [n for n in ("ravdess", "tess", "crema", "indowave", "indo_actor")
                     if getattr(args, n) and not (args.test_indo and n in ("indowave", "indo_actor"))],
        "augment": bool(args.augment),
        "cross_lingual_id": cross,
    }
    bundle = {
        "pipeline": final,
        "labels": list(final.classes_),
        "feature_version": features.FEATURE_VERSION,
        "feature_names": features.FEATURE_NAMES,
        "model_name": best,
        "metrics": {
            "accuracy": report[best]["accuracy"],
            "macro_f1": report[best]["macro_f1"],
            "cv": "speaker-independent",
            "cv_folds": report[best]["cv_folds"],
            "n_speakers": metrics["n_speakers"],
            "n_files": metrics["n_files"],
            "datasets": metrics["datasets"],
            "augment": metrics["augment"],
            "labels": report[best]["labels"],
            "confusion": report[best]["confusion"],
            "per_class_f1": {k: round(v["f1-score"], 4) for k, v in report[best]["per_class"].items()
                             if k in report[best]["labels"]},
            "compared": {n: {"accuracy": report[n]["accuracy"], "macro_f1": report[n]["macro_f1"]} for n in names},
            "cross_lingual_id": cross,
        },
        "trained_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, args.out, compress=3)
    args.out.with_suffix(".metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False))
    print(f"Tersimpan: {args.out} ({args.out.stat().st_size / 1e6:.1f} MB) + {args.out.with_suffix('.metrics.json').name}")
    return metrics


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        items = collect(args)
    except ValueError as exc:
        ap.error(str(exc))
    X, y, g, is_aug = build_matrix(items, args.augment, args.jobs)
    train(args, items, X, y, g, is_aug)


if __name__ == "__main__":
    main()
