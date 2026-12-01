"""Personality engine v3 (lab): teman yang TAHU KONDISI — emosi suara dipilih per kalimat sesuai isi cerita.

    .venv\\Scripts\\python.exe personality_engine.py

Prinsip: tidak semua kalimat diceriakan. Teman yang baik ikut lirih saat kamu sedih, biasa saja saat memberi saran,
dan baru ikut senang kalau memang ada kabar baik.

Lapisan:
  1. PERSONA  — aturan untuk LLM: tulis naskah dan beri SATU tag emosi per kalimat: [sedih] [netral] [hangat] [senang].
  2. EMOSI    — tiap tag punya referensi suara aktris, kecepatan, dan jeda sendiri. SETEL DI SINI.
  3. plan()   — baca naskah bertag → potongan siap dibacakan.
  4. render() — F5-TTS per potongan, disambung jeda.

Suara: aktris "f", Indonesian Emotional Speech (Amalia dkk., 2026, Mendeley Data, CC BY 4.0).
"""
import re
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio


def _load_with_soundfile(path, *args, **kwargs):
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return torch.from_numpy(data.T.copy()), sr


torchaudio.load = _load_with_soundfile  # torchcodec butuh DLL FFmpeg; WAV cukup dibaca soundfile
from f5_tts.api import F5TTS  # noqa: E402

HERE = Path(r"c:/Users/NITRO 5/Downloads/echomirror/echomirror/backend/data/tts-lab")
OUT = HERE / "contoh/banding"

# 1. Persona (calon prompt LLM) ---------------------------------------------------------------------------
PERSONA = """Kamu teman perempuan yang tulus dan santai. Bukan konselor, bukan robot, bukan penghibur yang selalu ceria.
Tulis pesan suara 3–6 kalimat (di bawah 60 kata) dengan "aku–kamu" dan bahasa sehari-hari yang wajar.
Awali SETIAP kalimat dengan satu tag emosi suara, dipilih sesuai isi cerita pengguna:
  [sedih]  ikut merasakan hal yang berat (kehilangan, kecewa, ribut, merasa gagal). Kalimat pendek & lembut.
  [netral] menyebut inti masalah atau memberi saran kecil yang realistis.
  [hangat] menenangkan atau menutup ("aku di sini", "pelan-pelan aja").
  [senang] HANYA bila pengguna menceritakan hal baik (berhasil, lega, kabar gembira).
Aturan: cerita berat dibuka dengan [sedih]; jangan pakai [senang] untuk cerita sedih atau marah; maksimal satu
ekspresi lisan (duh, eh, wah, sih, kok, ya) per kalimat; jangan menggurui; jangan bercanda soal masalahnya."""

# Contoh keluaran yang benar (nanti ditulis LLM dari curhatan)
NASKAH = {
    "keluarga": """
        [sedih] Aku ikut sedih dengernya.
        [sedih] Ribut sama keluarga itu berat, apalagi kalau kamu ngerasa nggak didengerin.
        [netral] Perasaanmu wajar, kok.
        [netral] Mungkin kasih jeda dulu, sebelum ngobrol lagi sama mereka.
        [hangat] Kamu nggak sendirian, ya.""",
    "presentasi": """
        [sedih] Duh, pasti nggak enak banget ya rasanya.
        [netral] Tapi satu presentasi yang kurang lancar, bukan berarti kamu gagal.
        [netral] Malam ini istirahat dulu aja.
        [hangat] Besok kita lihat lagi pelan-pelan, ya.""",
    "kerjaan_belanja": """
        [netral] Makasih ya, udah mau cerita.
        [sedih] Kedengarannya kerjaan lagi numpuk banget, sampai kamu capek.
        [netral] Wajar kok kalau jadi kepikiran belanja, biar sedikit lega.
        [netral] Tapi tunggu sebentar, ya. Ambil napas dulu, pelan-pelan.
        [hangat] Keranjangnya bisa nunggu sampai besok, kok.""",
    "kabar_baik": """
        [senang] Wah, selamat ya! Akhirnya kamu lulus sidang!
        [netral] Wajar kalau sekarang badanmu masih capek, kemarin kamu udah kerja keras banget.
        [hangat] Malam ini istirahat yang cukup, ya. Kamu pantas dapetin itu.""",
}


# 2. Emosi suara — SETEL DI SINI ----------------------------------------------------------------------------
@dataclass(frozen=True)
class Emosi:
    ref: str       # rekaman referensi (folder ref/)
    speed: float   # kecepatan bicara
    jeda: float    # jeda setelah kalimat (detik)
    cfg: float     # cfg_strength F5 (lebih rendah = lebih lepas, tapi bisa kurang jelas)


EMOSI = {
    "sedih": Emosi("ref_G_sedih", 0.92, 0.45, 2.0),
    "netral": Emosi("ref_D_santai", 1.00, 0.30, 2.0),
    "hangat": Emosi("ref_D_santai", 0.95, 0.34, 2.0),
    "senang": Emosi("ref_F_senang", 1.04, 0.26, 2.0),
}


# 3. Rencana -------------------------------------------------------------------------------------------------
@dataclass
class Chunk:
    emosi: str
    text: str


def plan(script: str) -> list[Chunk]:
    chunks: list[Chunk] = []
    for line in script.strip().splitlines():
        m = re.match(r"\s*\[(\w+)\]\s*(.+)", line)
        if not m:
            continue
        emo = m.group(1).lower() if m.group(1).lower() in EMOSI else "netral"
        text = re.sub(r"\s*(…|\.\.\.)\s*", ", ", m.group(2)).strip(", ")
        # dua kalimat pendek berturut-turut dengan emosi sama digabung, maksimal 70 karakter (batas aman F5)
        if chunks and chunks[-1].emosi == emo and len(chunks[-1].text) + len(text) < 70:
            chunks[-1].text += " " + text
        else:
            chunks.append(Chunk(emo, text))
    return chunks


# 4. Render --------------------------------------------------------------------------------------------------
def _ref(name: str) -> tuple[str, str]:
    return str(HERE / f"ref/{name}.wav"), (HERE / f"ref/{name}.txt").read_text(encoding="utf-8").strip()


def render(tts: F5TTS, chunks: list[Chunk], out: Path) -> float:
    parts, sr = [], 24000
    for c in chunks:
        e = EMOSI[c.emosi]
        ref_wav, ref_text = _ref(e.ref)
        wav, sr, _ = tts.infer(ref_file=ref_wav, ref_text=ref_text, gen_text=c.text, nfe_step=32,
                               cfg_strength=e.cfg, speed=e.speed, seed=7, remove_silence=False,
                               show_info=lambda *a: None)
        parts += [np.asarray(wav, dtype=np.float32), np.zeros(int(e.jeda * sr), np.float32)]
    full = np.concatenate(parts)
    full = full / (np.abs(full).max() + 1e-6) * 0.9
    sf.write(str(out), full, sr)
    return len(full) / sr


def load_tts() -> F5TTS:
    return F5TTS(model="F5TTS_v1_Base", ckpt_file=str(HERE / "model/f5_tts_indo_v2.pt"),
                 vocab_file=str(HERE / "model/vocab.txt"), device="cuda")


def main():
    tts = load_tts()
    for key, script in NASKAH.items():
        chunks = plan(script)
        for c in chunks:
            print(f"  [{c.emosi:<6}] {c.text}")
        t0 = time.time()
        out = OUT / f"A_v3_disetujui_{key}.wav"
        print(f"{out.name}: {render(tts, chunks, out):.1f} dtk audio, dibuat {time.time() - t0:.1f} dtk\n")


if __name__ == "__main__":
    main()

