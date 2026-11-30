"""Evaluasi kualitas deteksi distorsi + reframing pada curhatan berbahasa Indonesia.

    cd backend
    python -m scripts.eval_reframe                 # pakai LLM (Ollama harus jalan)
    python -m scripts.eval_reframe --no-llm        # baseline: detektor kata kunci saja
    python -m scripts.eval_reframe --model qwen2.5:1.5b
    python -m scripts.eval_reframe --show          # tampilkan semua reframe untuk dibaca manusia

Pakai ini setiap kali mengubah prompt/model, lalu bandingkan angkanya. Tambahkan kasus baru
ke CASES dari curhatan nyata (yang sudah dianonimkan) supaya evaluasinya makin representatif.
"""
from __future__ import annotations

import argparse
import time
import urllib.error

from app import reframe
from app.config import settings

# (transkrip, [(potongan kalimat unik, distorsi yang diharapkan), ...])
CASES: list[tuple[str, list[tuple[str, str]]]] = [
    ("Aku selalu gagal kalau presentasi. Pasti dosen mikir aku bodoh.",
     [("selalu gagal", "overgeneralization"), ("dosen mikir", "mind_reading")]),
    ("Besok sidang skripsi. Aku pasti nggak lolos, pengujinya killer banget.",
     [("nggak lolos", "fortune_telling")]),
    ("Nilai UTS-ku jelek satu mata kuliah. Udah lah, IPK-ku hancur, masa depanku suram.",
     [("masa depanku suram", "catastrophizing")]),
    ("Kalau nggak dapet nilai A, berarti aku gagal total. Percuma belajar semalaman.",
     [("gagal total", "all_or_nothing")]),
    ("Gue emang beban keluarga. Kerjaan aja nggak dapet-dapet.",
     [("beban keluarga", "labeling")]),
    ("Harusnya aku bisa ngatur waktu kayak teman-teman yang lain. Aku nggak boleh capek.",
     [("Harusnya aku", "should_statements")]),
    ("Orang tuaku bertengkar lagi tadi malam. Ini semua gara-gara aku yang nggak lulus tepat waktu.",
     [("gara-gara aku", "personalization")]),
    ("Aku ngerasa nggak berguna, berarti memang aku nggak ada gunanya di tim ini.",
     [("ngerasa nggak berguna", "emotional_reasoning")]),
    ("Aku memang menang lomba kemarin, tapi itu cuma kebetulan. Siapa aja juga bisa.",
     [("cuma kebetulan", "discounting_positive")]),
    ("Chat-ku nggak dibales dari tadi siang. Dia pasti udah ilfeel sama aku.",
     [("pasti udah ilfeel", "mind_reading")]),
    ("Semua orang di kantor kayaknya nggak suka sama aku. Nggak ada yang ngajak makan siang.",
     [("Semua orang", "overgeneralization")]),
    ("Kalau presentasi besok jelek, aku bakal dipecat, terus nggak bisa bayar kos, hidupku tamat.",
     [("hidupku tamat", "catastrophizing")]),
    # Netral: tidak boleh ada temuan
    ("Hari ini lumayan sibuk. Pagi kuliah, siang rapat organisasi, sorenya main futsal sama teman. Capek tapi seru.", []),
    ("Tadi aku ngobrol sama dosen soal tugas akhir. Masih banyak revisi, tapi beliau kasih arahan yang jelas.", []),
]

# Set uji tertahan: JANGAN dipakai untuk menyusun pola kata kunci di distortions.py, supaya
# angkanya tetap jujur. Kalau sebuah kasus di sini dipakai untuk tuning, pindahkan ke CASES.
HELDOUT: list[tuple[str, list[tuple[str, str]]]] = [
    ("Gue udah ngelamar ke dua puluh perusahaan, belum ada yang manggil. Emang gue nggak bakal dapet kerja.",
     [("nggak bakal dapet kerja", "fortune_telling")]),
    ("Temen-temen grup diem aja pas aku cerita. Mereka pasti nganggep ceritaku nggak penting.",
     [("Mereka pasti nganggep", "mind_reading")]),
    ("Aku salah ngitung satu angka di laporan. Aku emang orangnya ceroboh banget.",
     [("orangnya ceroboh", "labeling")]),
    ("Proposalku diterima sih, tapi itu karena dosennya lagi baik aja, bukan karena proposalku bagus.",
     [("dosennya lagi baik", "discounting_positive")]),
    ("Adikku nilainya turun semester ini. Ini salahku karena jarang pulang buat ngajarin dia.",
     [("salahku", "personalization")]),
    ("Aku deg-degan banget dari tadi. Aku ngerasa takut, berarti presentasi besok emang bakal kacau.",
     [("berarti presentasi besok", "emotional_reasoning")]),
    ("Tiap kali aku ngomong di rapat, nggak ada yang dengerin. Mending aku diem aja selamanya.",
     [("Tiap kali aku ngomong", "overgeneralization")]),
    ("Seharusnya aku udah bisa nyetir dari dulu. Umur segini masih minta dianterin, malu-maluin.",
     [("Seharusnya aku", "should_statements")]),
    # Netral, sebagian sengaja memakai kata pemicu ("selalu", "harus", "pasti")
    ("Aku selalu sarapan sebelum berangkat kuliah. Pagi ini nasi uduk, terus naik motor ke kampus.", []),
    ("Besok aku harus bangun jam lima karena ada praktikum. Alarm sama baju udah aku siapin dari sekarang.", []),
    ("Ibu pasti udah sampai rumah, tadi berangkat jam empat. Nanti malam aku telepon buat nanya kabar.", []),
    ("Minggu ini berat, deadline numpuk dan aku sempat nangis. Tapi aku udah bikin jadwal dan pelan-pelan dikerjain.", []),
]


def _pct(a: int, b: int) -> str:
    return f"{a}/{b}  ({100 * a / max(1, b):.0f}%)"


def run(cases: list, title: str, use_llm: bool, show: bool) -> None:
    exp_total = found = labeled = 0
    false_pos = extra = empty_reframe = dropped = 0
    latencies = []
    for text, expected in cases:
        t = time.perf_counter()
        llm = None
        if use_llm:
            try:
                llm = reframe.call_llm(text, reframe.dist.detect(text))
            except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
                print(f"LLM gagal: {exc}")
        latencies.append(time.perf_counter() - t)
        result = reframe.build_result(text, llm)
        fs = result["findings"]
        if llm:
            dropped += max(0, len(llm.get("findings") or []) - sum(f["source"] == "llm" for f in fs))
        empty_reframe += sum(not f["reframe"] for f in fs)

        notes, matched = [], set()
        for key, want in expected:
            exp_total += 1
            hit = next((i for i, f in enumerate(fs) if key.lower() in f["quote"].lower()), None)
            if hit is not None:
                found += 1
                matched.add(hit)
                if fs[hit]["distortion"] == want:
                    labeled += 1
                else:
                    notes.append(f"label salah: “{fs[hit]['quote']}” -> {fs[hit]['distortion']} (harusnya {want})")
            else:
                notes.append(f"terlewat: “{key}…” ({want})")
        others = [fs[i] for i in range(len(fs)) if i not in matched]
        if expected:
            extra += len(others)
        else:
            false_pos += len(others)
        notes += [f"{'temuan palsu' if not expected else 'temuan tambahan'}: “{f['quote']}” -> {f['distortion']}"
                  for f in others]

        if show:
            print(f"\n> {text}")
            for f in fs:
                print(f"  [{f['distortion']}/{f['source']}] {f['quote']}\n      reframe: {f['reframe'] or '(kosong)'}")
            print(f"  langkah kecil: {result['small_step']}")
            if llm:
                print(f"  negativitas LLM: {llm.get('text_negativity')}")
        for note in notes:
            print(f"  !! {note}")

    n = len(cases)
    print("\n" + "=" * 60)
    print(f"{title} | {'LLM ' + settings.ollama_model if use_llm else 'detektor kata kunci saja'} | {n} kasus")
    print(f"Kalimat distorsi ditemukan : {_pct(found, exp_total)}")
    print(f"Label distorsi tepat       : {_pct(labeled, exp_total)}")
    print(f"Temuan palsu di teks netral: {false_pos}")
    print(f"Temuan tambahan (di luar kunci, teks bercerita): {extra}")
    print(f"Temuan tanpa reframe       : {empty_reframe}")
    if use_llm:
        print(f"Kutipan LLM dibuang (halusinasi/tidak persis): {dropped}")
        print(f"Latensi rata-rata          : {sum(latencies) / n:.1f} dtk (maks {max(latencies):.1f})")
    print("=" * 60)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--show", action="store_true")
    ap.add_argument("--set", choices=["all", "tuning", "heldout"], default="all",
                    help="tuning = CASES (dipakai menyusun pola), heldout = HELDOUT (tidak pernah dipakai tuning)")
    args = ap.parse_args()
    if args.model:
        object.__setattr__(settings, "ollama_model", args.model)
    if args.set in ("all", "tuning"):
        run(CASES, "Set tuning", not args.no_llm, args.show)
    if args.set in ("all", "heldout"):
        run(HELDOUT, "Set tertahan", not args.no_llm, args.show)


if __name__ == "__main__":
    main()
