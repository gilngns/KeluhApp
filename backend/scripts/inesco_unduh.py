"""Unduh INESCO (Mendeley Data, DOI 10.17632/hzrznx3xs5.1, CC BY 4.0) dari sumber resmi, dengan verifikasi SHA-256.

    cd backend
    python -m scripts.inesco_unduh            # unduh / lanjutkan, lalu tulis manifest
    python -m scripts.inesco_unduh --periksa  # hanya verifikasi file yang sudah ada

- Daftar file, nama folder, dan SHA-256 diambil dari API publik resmi data.mendeley.com (bukan mirror).
- Struktur asli dipertahankan: data/inesco/INESCO Dataset/{Female,Male}/<penutur>/<file>.wav, file lain di tempat
  aslinya. data/ diabaikan git, jadi dataset tidak pernah ikut di-commit.
- File ditulis ke .part dulu dan baru diganti nama setelah SHA-256 cocok; file yang sudah benar dilewati.
- Tidak menyentuh dataset lain di data/.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

API = "https://data.mendeley.com/public-api/datasets/hzrznx3xs5"
TUJUAN = Path("data/inesco")
UA = {"User-Agent": "Mozilla/5.0 (EchoMirror research download)"}


def ambil_json(url: str):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:  # noqa: S310
        return json.loads(r.read().decode())


def jalur_folder(folders: list[dict]) -> dict[str, Path]:
    by_id = {f["id"]: f for f in folders}

    def path(fid: str) -> Path:
        f = by_id[fid]
        return (path(f["parent_id"]) if f.get("parent_id") in by_id else Path()) / f["name"]

    return {fid: path(fid) for fid in by_id}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            h.update(blok)
    return h.hexdigest()


def unduh(item: dict, dst: Path, periksa_saja: bool) -> tuple[str, str]:
    harap = item["content_details"]["sha256_hash"]
    if dst.exists() and sha256(dst) == harap:
        return "ada", dst.name
    if periksa_saja:
        return "hilang" if not dst.exists() else "rusak", dst.name
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.name + ".part")
    for coba in range(4):
        try:
            req = urllib.request.Request(item["content_details"]["download_url"], headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r, part.open("wb") as f:  # noqa: S310
                while blok := r.read(1 << 20):
                    f.write(blok)
            if sha256(part) == harap:
                part.replace(dst)
                return "diunduh", dst.name
        except OSError:
            pass
        time.sleep(2 * (coba + 1))
    part.unlink(missing_ok=True)
    return "gagal", dst.name


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--periksa", action="store_true", help="hanya verifikasi, tidak mengunduh")
    ap.add_argument("--jobs", type=int, default=6)
    a = ap.parse_args()

    meta = ambil_json(API)
    lisensi = (meta.get("data_licence") or {}).get("short_name") or (meta.get("data_licence") or {}).get("name")
    if lisensi != "CC BY 4.0":
        sys.exit(f"BERHENTI: lisensi di API adalah {lisensi!r}, bukan 'CC BY 4.0' seperti hasil audit.")
    folders = jalur_folder(ambil_json(f"{API}/folders/{meta['version']}"))
    TUJUAN.mkdir(parents=True, exist_ok=True)
    (TUJUAN / "_api_dataset.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")

    rencana = [(f, TUJUAN / folders.get(f.get("folder_id"), Path()) / f["filename"]) for f in meta["files"]]
    hasil: dict[str, list[str]] = {}
    with ThreadPoolExecutor(a.jobs) as ex:
        futs = [ex.submit(unduh, f, dst, a.periksa) for f, dst in rencana]
        for i, fut in enumerate(as_completed(futs), 1):
            status, nama = fut.result()
            hasil.setdefault(status, []).append(nama)
            if i % 200 == 0 or i == len(futs):
                print(f"{i}/{len(futs)} " + ", ".join(f"{k} {len(v)}" for k, v in sorted(hasil.items())), flush=True)

    with (TUJUAN / "manifest_api.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["path", "ukuran_byte", "sha256_api", "status"])
        ok = set(hasil.get("ada", []) + hasil.get("diunduh", []))
        for f, dst in rencana:
            w.writerow([dst.relative_to(TUJUAN).as_posix(), f["size"], f["content_details"]["sha256_hash"],
                        "ok" if dst.name in ok else "tidak_ada"])
    print("\nRingkasan:", {k: len(v) for k, v in hasil.items()})
    for k in ("gagal", "hilang", "rusak"):
        if hasil.get(k):
            print(f"{k}: {hasil[k][:20]}")


if __name__ == "__main__":
    main()
