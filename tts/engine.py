"""Personality engine EchoMirror — suara "teman perempuan yang tahu kondisi".

Naskah ditulis LLM (lihat PERSONA) dengan SATU tag emosi per kalimat, lalu dibacakan F5-TTS Indonesia
memakai referensi suara yang sesuai emosinya: ikut lirih saat cerita berat, biasa saat memberi saran,
hangat saat menutup, dan senang HANYA untuk kabar baik.

Pakai dari kode (server.py memakai ini):
    engine = PersonalityEngine()                      # muat model sekali (±5 dtk, GPU ±0,8 GB)
    for k in parse_naskah(naskah_bertag):
        wav, sr = engine.potongan(k)                  # satu kalimat siap diputar (sudah termasuk jeda sesudahnya)
    wav, sr = engine.bacakan(naskah_bertag)           # seluruh pesan sekaligus

CLI (dari folder tts/):
    .venv\\Scripts\\python.exe engine.py demo
    .venv\\Scripts\\python.exe engine.py "[sedih] Aku ikut sedih. [hangat] Aku di sini, ya."

Struktur folder:
    model/   f5_tts_indo_v2.pt + vocab.txt  (Eempostor/F5-TTS-INDO-FINETUNE-V2, CC BY-NC 4.0) — unduh_model.py
             lokasi lain: ECHO_TTS_MODEL_DIR
    suara/   netral|senang|sedih .wav + .txt (aktris "f", Indonesian Emotional Speech, CC BY 4.0 — lihat SUMBER.md)
    contoh/  hasil demo

PRIVASI: naskah berasal dari curhatan pengguna. F5 mencetak gen_text ke stdout → dibungkam (_senyap). Tidak ada
yang ditulis ke disk kecuali demo CLI dan referensi suara yang sudah dibersihkan (suara/_bersih/).
"""
from __future__ import annotations

import contextlib
import io
import os
import re
import sys
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf
import torch
import torchaudio


# torchaudio>=2.9 memuat audio lewat torchcodec yang butuh DLL FFmpeg (tidak ada di ffmpeg "static" Windows).
# Referensi kita WAV biasa, jadi cukup dibaca soundfile. Harus dipasang SEBELUM f5_tts diimpor.
def _load_with_soundfile(path, *args, **kwargs):
    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return torch.from_numpy(data.T.copy()), sr


torchaudio.load = _load_with_soundfile
from f5_tts.api import F5TTS  # noqa: E402

HERE = Path(__file__).resolve().parent
MODEL_DIR = Path(os.environ.get("ECHO_TTS_MODEL_DIR") or HERE / "model")
_STDOUT_LOCK = threading.Lock()


@contextlib.contextmanager
def _senyap():
    """F5 mencetak teks yang dibacakan (bagian dari curhatan) ke stdout; jangan sampai masuk log."""
    with _STDOUT_LOCK, contextlib.redirect_stdout(io.StringIO()):
        yield

# =============================================================================================================
# 1. PERSONA — prompt untuk LLM yang menulis naskah suara
# =============================================================================================================
PERSONA = """Kamu teman perempuan yang tulus dan santai. Bukan konselor, bukan robot, bukan penghibur yang selalu ceria.
Tulis pesan suara 3–6 kalimat (di bawah 60 kata) dengan "aku–kamu" dan bahasa sehari-hari yang wajar.
Awali SETIAP kalimat dengan satu tag emosi suara, dipilih sesuai isi cerita pengguna:
  [sedih]  ikut merasakan hal yang berat (kehilangan, kecewa, ribut, merasa gagal). Kalimat pendek & lembut.
  [netral] menyebut inti masalah atau memberi saran kecil yang realistis.
  [hangat] menenangkan atau menutup ("aku di sini", "pelan-pelan aja").
  [senang] HANYA bila pengguna menceritakan hal baik (berhasil, lega, kabar gembira).
Aturan: cerita berat dibuka dengan [sedih]; jangan pakai [senang] untuk cerita sedih atau marah; maksimal satu
ekspresi lisan (duh, eh, wah, sih, kok) per kalimat; JANGAN akhiri kalimat dengan partikel "ya" (suara jadi
janggal); jangan menggurui; jangan bercanda soal masalahnya; jangan istilah Inggris (tidak bisa diucapkan benar).
Gaya lisan: tulis "perasaan kamu", bukan "perasaanmu" (akhiran -mu sering tertelan). Jangan beri koma sebelum
"kok"/"sih" ("wajar kok", bukan "wajar, kok"). Boleh "…" untuk berhenti sejenak sesudah seruan ("Duh… pasti berat"),
dan "~" di akhir kalimat empati yang diucapkan pelan & menggantung ("pasti nggak enak rasanya~"). Maksimal satu
"…" dan satu "~" per pesan."""

# =============================================================================================================
# 2. SETELAN — ubah di sini untuk menyetel suara
# =============================================================================================================
@dataclass(frozen=True)
class Emosi:
    suara: str     # file referensi di suara/ (tanpa ekstensi)
    speed: float   # `speed` bawaan F5: 1.0 = tempo alami rekaman referensi
    jeda: float    # jeda setelah kalimat, detik
    cfg: float     # cfg_strength F5: lebih rendah = lebih lepas, tapi bisa kurang jelas (uji: 1.5 mulai cadel)
    gabung: bool = True  # boleh digabung dengan kalimat berikutnya jadi satu tarikan napas


# v6 — KEMBALI KE v3 (versi yang disetujui pendengar: "yang emosi udah oke"), plus perbaikan kecil yang terbukti perlu.
# Pelajaran v4–v5: mengunci durasi tiap kalimat (fix_duration), noise gate, dan memangkas jeda membuat ritme F5 rusak
# ("kek orang gagu"). F5 menentukan ritme & tekanan kata dari durasi total, jadi biarkan ia memakai tempo alaminya.
# Perbaikan yang dipertahankan:
# - senang: referensi f_48+f_14 (kalem). Referensi v3 (f_45+f_29) terlalu cepat → chipmunk.
# - sedih: referensi f_14, klip sedih paling pelan (10 huruf/dtk). v3 (f_37+f_58, 19 huruf/dtk) membocorkan
#   "sia-sia aja". speed > 1 karena rekamannya sangat pelan (tanpa ini kalimat sedih terasa tersendat).
# - Whisper hanya dipakai untuk menolak hasil yang bocor/terulang/kehilangan kata ingkar, BUKAN mengatur tempo.
EMOSI: dict[str, Emosi] = {
    "sedih": Emosi("sedih", speed=1.20, jeda=0.45, cfg=2.0, gabung=False),
    "netral": Emosi("netral", speed=1.00, jeda=0.30, cfg=2.0),
    "hangat": Emosi("netral", speed=0.95, jeda=0.34, cfg=2.0),
    # senang: rekamannya cepat (19 huruf/dtk) → diperlambat. cfg 2,5 = pelafalan lebih patuh pada teks. Uji 6 seed
    # "lulus sidang" (dua 's' berdempet sering melebur jadi "lulus hidang"): 0,70/2,0 → 1/6 benar; 0,80/2,5 → 4/6.
    "senang": Emosi("senang", speed=0.80, jeda=0.26, cfg=2.5),
    # Eksperimen E (ekspresi.py): seruan senang ("Wah, selamat!"). Referensi f_35 + f_45 diawali "Wah", rentang nada
    # 8–10 semiton (senang D ±4–5). Hanya dipakai bila naskah memakai [seru]; perilaku tag D tidak berubah.
    "seru": Emosi("seru", speed=0.85, jeda=0.28, cfg=2.5),
}
EMOSI_DEFAULT = "netral"   # untuk kalimat tanpa tag / tag tak dikenal
PARTIKEL_DIBUANG = ("ya",)  # partikel penutup yang diucapkan F5 dengan nada janggal ("selamat ya!" → "selamat!")
NFE_STEP = 32              # langkah sampling F5 (32 = kualitas standar; 16 lebih cepat, sedikit kasar)
SEED = 7                   # tetap → kalimat sama selalu terdengar sama
PELAN_BILA_TERPOTONG = 0.95  # ujung kalimat terpotong → percobaan berikutnya sedikit lebih pelan (durasi lebih lega)
# v3 dikeluhkan "berhenti di tengah jalan" (jeda 0,4–0,6 dtk di tengah kalimat). Hanya jeda > 0,4 dtk yang dipendekkan,
# jeda wajar dibiarkan. (v4 memangkas sampai 0,18 dtk → tersentak-sentak / "gagu".)
JEDA_DALAM_MAKS = 0.4
# "Duh… pasti nggak enak rasanya~" — tanda yang boleh ditulis LLM untuk gaya bicara teman:
JEDA_ELIPSIS = 0.6         # "…" = berhenti sejenak (menghela). Koma biasa terlalu singkat untuk ini.
PELAN_EKOR = 0.85          # "~" di akhir kalimat = diucapkan lebih pelan & menggantung (bukan menutup tegas)
# Koma sebelum partikel membuat partikelnya terucap terpisah ("wajar. kok.") — orang bilang "wajar kok".
PARTIKEL_MENEMPEL = ("kok", "sih", "deh", "dong", "kan")
AMBANG_HENING_DB = -40     # di bawah ini dianggap hening (untuk memotong awal/akhir & mendeteksi jeda panjang)
# Tidak ada noise gate: gate 10 ms meredam konsonan lirih (s, h, f) & penutupan p/t/k → suara terputus-putus.
# Derau ("kresek") sudah dibersihkan di referensi (_bersihkan_derau), itu cukup.
PERCOBAAN_MAKS = 4        # maksimal versi per kalimat (hanya untuk kalimat yang gagal diperiksa)
# Pemeriksa mandiri: tiap kalimat didengar ulang Whisper. Menangkap kata yang bocor dari referensi
# (terukur: "…sia-sia aja" muncul di depan kalimat sedih), tertelan, atau terulang.
VERIFIKASI = True
WHISPER_PEMERIKSA = "small"
KECOCOKAN_MIN = 0.85      # skor F1 kata (Whisper vs naskah). Whisper sendiri kadang salah dengar kata gaul,
                           # jadi 1,0 tidak realistis; kebocoran/kata hilang biasanya menjatuhkan skor < 0,7
# Pernyataan diakhiri nada TURUN (yakin, menenangkan). Nada naik di akhir terdengar seperti bertanya
# ("Kamu nggak sendirian?") — terukur lewat tanda tanya di transkrip Whisper & kontur nada ujung.
NAIK_MAKS_ST = 2.0
# MATI (1 Des): dipaksa turun malah terdengar seperti orang presentasi, bukan teman yang mendengarkan.
# Nada ujung yang sedikit naik/menggantung justru bagian dari kesan hangat. Hasil v6 (B) yang dipilih pengguna.
CEK_NADA_TANYA = False
BATAS_GABUNG = 70         # kalimat ber-emosi sama digabung sampai segini (v3; lebih panjang → F5 melompati kata)
BATAS_KALIMAT = 110        # kalimat lebih panjang dipotong di koma terdekat
KALIMAT_PENDEK = 30        # kalimat sependek ini menempel ke kalimat sebelumnya bila suaranya sama
VOLUME = 0.9               # puncak amplitudo hasil akhir
HENING_UJUNG_REF = 0.2     # detik hening di akhir referensi (F5 menghitung tempo dari panjang referensi, jadi singkat saja)


# =============================================================================================================
# 3. NASKAH — dari teks bertag ke daftar kalimat siap dibacakan
# =============================================================================================================
@dataclass
class Kalimat:
    emosi: str
    teks: str
    pelan: float = 1.0          # pengali speed ("~" di akhir)
    # "…" tetap di teks; F5 membacanya sebagai koma, lalu jeda di posisi itu diperpanjang (_perpanjang_jeda).
    # (Seruan dipisah jadi potongan sendiri TIDAK bisa: F5 menghasilkan desis −47 dB untuk teks "Duh" saja.)


_TAG = re.compile(r"\[(\w+)\]")


def _bersihkan(teks: str) -> str:
    # elipsis TIDAK dibaca F5 (diucapkan aneh) → dipecah jadi potongan + jeda di parse_naskah
    teks = re.sub(r"\s*(…|\.{2,})\s*", " … ", teks)
    # "cukup, ya." → "cukup." | "selamat ya!" → "selamat!" | "banget ya rasanya" → "banget rasanya"
    # "Makasih ya, udah mau cerita" → "Makasih udah mau cerita" (komanya ikut dibuang, kalau tidak: "Makasih. udah")
    # Tidak tersentuh: kata di awal kalimat ("Ya ampun", "Ya,") dan kata lain yang mengandungnya ("iya", "kaya").
    for p in PARTIKEL_DIBUANG:
        teks = re.sub(rf"(?<=\w)\s+\b{p}\b\s*,\s*(?=\w)", " ", teks, flags=re.I)         # "X ya, Y" → "X Y"
        teks = re.sub(rf"(?<=\w)(,?\s+)\b{p}\b(?=\s*([.!?,~…]|$))", "", teks, flags=re.I)  # di akhir klausa
        teks = re.sub(rf"(?<=\w)\s+\b{p}\b(?=\s+\w)", "", teks, flags=re.I)              # di tengah kalimat
    for p in PARTIKEL_MENEMPEL:                                                          # "wajar, kok." → "wajar kok."
        teks = re.sub(rf"(?<=\w),\s*(?=\b{p}\b\s*[.!?~…]?)", " ", teks, flags=re.I)
    teks = re.sub(r"\s+", " ", teks).strip(" ,")
    return re.sub(r"\s*…\s*", "… ", teks).strip()


def _potong_panjang(teks: str) -> list[str]:
    if len(teks) <= BATAS_KALIMAT:
        return [teks]
    tengah = len(teks) // 2
    koma = [m.start() for m in re.finditer(r",\s", teks)]
    if not koma:
        return [teks]
    i = min(koma, key=lambda k: abs(k - tengah))
    return _potong_panjang(teks[: i + 1].strip()) + _potong_panjang(teks[i + 1:].strip())


def parse_naskah(naskah: str, gabung: bool = True) -> list[Kalimat]:
    """'[sedih] A. [netral] B.' (satu baris atau banyak baris) → [Kalimat]. Tag tak dikenal → netral.
    gabung=False: tiap kalimat dibacakan sendiri (dipakai server agar kalimat tetap bisa disimpan di cache)."""
    bagian = _TAG.split(naskah)
    pasangan = [(EMOSI_DEFAULT, bagian[0])] + list(zip(bagian[1::2], bagian[2::2]))
    hasil: list[Kalimat] = []
    for tag, teks in pasangan:
        emosi = tag.lower() if tag.lower() in EMOSI else EMOSI_DEFAULT
        for kal in re.split(r"(?<=[.!?~])\s+", _bersihkan(teks)):
            for potong in _potong_panjang(kal.strip()):
                if not potong:
                    continue
                pelan = PELAN_EKOR if potong.endswith("~") else 1.0
                potong = potong.rstrip("~ ") + ("." if potong.endswith("~") else "")
                baru = Kalimat(emosi, potong, pelan=pelan)
                if not hasil or not gabung:
                    hasil.append(baru)
                    continue
                prev = hasil[-1]
                if pelan != 1.0 or prev.pelan != 1.0:   # kalimat "~" dibaca sendiri (speed berbeda)
                    hasil.append(baru)
                    continue
                sesuara = EMOSI[prev.emosi].gabung and EMOSI[prev.emosi].suara == EMOSI[emosi].suara
                # kalimat sangat pendek ("Perasaanmu wajar, kok.") dibaca F5 terburu-buru & tidak jelas bila
                # sendirian → boleh digabung dengan tetangga bersuara sama walau melewati BATAS_GABUNG
                pendek = len(potong) < KALIMAT_PENDEK or len(prev.teks) < KALIMAT_PENDEK
                batas = BATAS_KALIMAT if pendek else BATAS_GABUNG
                muat = len(prev.teks) + len(potong) < batas
                sama_emosi = prev.emosi == emosi and EMOSI[emosi].gabung
                if muat and (sama_emosi or (pendek and sesuara)):
                    prev.teks += " " + potong
                else:
                    hasil.append(baru)
    return hasil


# =============================================================================================================
# 4. ENGINE
# =============================================================================================================
def _sambung(a: np.ndarray, b: np.ndarray, sr: int, ms: float = 15) -> np.ndarray:
    """Sambung dua potongan dengan crossfade singkat (tanpa loncatan sampel)."""
    n = min(len(a), len(b), int(ms / 1000 * sr))
    if n == 0:
        return np.concatenate([a, b])
    ramp = np.linspace(0, 1, n, dtype=np.float32)
    return np.concatenate([a[:-n], a[-n:] * (1 - ramp) + b[:n] * ramp, b[n:]])


def _rapikan(y: np.ndarray, sr: int) -> np.ndarray:
    """Buang hening awal/akhir dan perpendek jeda yang terlalu panjang di tengah kalimat (dengan crossfade)."""
    hop = int(0.01 * sr)
    n = len(y) // hop
    if n < 3:
        return y
    y = y[: n * hop].astype(np.float32)
    rms = np.sqrt(np.mean(y.reshape(n, hop) ** 2, axis=1) + 1e-12)
    bersuara = 20 * np.log10(rms / (rms.max() + 1e-12)) > AMBANG_HENING_DB
    idx = np.flatnonzero(bersuara)
    if idx.size == 0:
        return y[:0]
    mulai, akhir = max(0, idx[0] - 2), min(n, idx[-1] + 4)       # sisakan 20–40 ms agar konsonan tidak terpotong
    # potong jeda panjang di tengah: sisakan JEDA_DALAM_MAKS, sambung dengan crossfade
    maks, potongan, awal, i = int(JEDA_DALAM_MAKS / 0.01), [], mulai, mulai
    while i < akhir:
        if bersuara[i]:
            i += 1
            continue
        j = i
        while j < akhir and not bersuara[j]:
            j += 1
        if j - i > maks:
            potongan.append(y[awal * hop:(i + maks // 2) * hop])
            awal = j - maks // 2
        i = j
    potongan.append(y[awal * hop:akhir * hop])
    out = potongan[0]
    for p in potongan[1:]:
        out = _sambung(out, p, sr)
    fade_in, fade_out = min(len(out), int(0.012 * sr)), min(len(out), int(0.04 * sr))
    out[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    out[len(out) - fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)
    return out


def _perpanjang_jeda(y: np.ndarray, sr: int, posisi: list[float]) -> np.ndarray:
    """Panjangkan jeda di tempat '…' menjadi JEDA_ELIPSIS. posisi = letak '…' sebagai rasio panjang teks (0–1);
    dipilih celah sunyi terdekat dengan perkiraan waktunya, lalu hening disisipkan di titik tersunyinya."""
    hop = int(0.01 * sr)
    n = len(y) // hop
    if n < 10:
        return y
    rms = np.sqrt(np.mean(y[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms / (rms.max() + 1e-12))
    sunyi = db < -30                                          # celah antarkata tidak pernah benar-benar hening
    # hanya di antara suara pertama & terakhir yang jelas (awal rekaman sering berisi tarikan napas lirih)
    jelas = np.flatnonzero(db > -20)
    if jelas.size < 2:
        return y
    awal, akhir = int(jelas[0]), int(jelas[-1])
    celah, i = [], awal
    while i < akhir:
        if sunyi[i]:
            j = i
            while j < akhir and sunyi[j]:
                j += 1
            if j - i >= 3:                                    # ≥ 30 ms
                celah.append((i, j))
            i = j
        i += 1
    sisip = []
    for r in posisi:
        if not celah:
            break
        a, b = min(celah, key=lambda c: abs((c[0] + c[1]) / 2 - (awal + r * (akhir - awal))))
        celah.remove((a, b))
        tambah = JEDA_ELIPSIS - (b - a) * 0.01
        if tambah > 0:
            sisip.append(((a + int(np.argmin(rms[a:b]))) * hop, int(tambah * sr)))
    for titik, panjang in sorted(sisip, reverse=True):
        y = _sambung(_sambung(y[:titik], np.zeros(panjang, np.float32), sr, ms=8), y[titik:], sr, ms=8)
    return y


def _bersihkan_derau(src: Path, dst: Path) -> None:
    """Spectral gating sederhana pada rekaman referensi: F5 meniru tekstur derau referensi ("kresek")."""
    import librosa

    y, sr = sf.read(str(src), dtype="float32")
    S = librosa.stft(y, n_fft=1024, hop_length=256)
    mag, fase = np.abs(S), np.angle(S)
    energi = mag.mean(axis=0)
    profil = np.median(mag[:, energi <= np.percentile(energi, 15)], axis=1, keepdims=True)  # bagian tersenyap
    bersih = np.maximum(mag - 1.5 * profil, 0.08 * mag)                                    # sisakan sedikit, cegah "musical noise"
    out = librosa.istft(bersih * np.exp(1j * fase), hop_length=256, length=len(y))
    out = out / (np.abs(out).max() + 1e-6) * 0.95
    # Hening di ujung referensi: tanpa ini F5 bisa "membocorkan" kata terakhir referensi ke awal hasil
    # (terukur: "…sia-sia aja" muncul sebagai "mainisi aja aja" di depan kalimat sedih).
    sf.write(str(dst), np.concatenate([out, np.zeros(int(HENING_UJUNG_REF * sr), np.float32)]), sr)


# Ejaan lisan yang setara (Whisper menulis bebas: "nggak"/"gak", "kalo"/"kalau") — disamakan sebelum dibandingkan
_SETARA = {"nggak": "gak", "ngga": "gak", "enggak": "gak", "ga": "gak", "kalo": "kalau", "tau": "tahu",
           "liat": "lihat", "dengarnya": "dengernya", "aja": "saja", "udah": "sudah", "kayak": "kaya"}


def _kata(teks: str) -> list[str]:
    kata = re.sub(r"[^\w\s]", " ", teks.lower().replace("-", " ")).split()
    return [_SETARA.get(k, k) for k in kata]


def _nada_akhir(y: np.ndarray, sr: int) -> float:
    """Perubahan nada (semiton) di ujung ucapan: 150 ms terakhir vs 300 ms sebelumnya. > 0 = naik."""
    import librosa

    y16 = librosa.resample(y[-int(1.5 * sr):].astype(np.float32), orig_sr=sr, target_sr=16000)
    f0, v, prob = librosa.pyin(y16, fmin=120, fmax=500, sr=16000, frame_length=1024, hop_length=160)
    idx = np.flatnonzero(v & (prob > 0.5) & np.isfinite(f0))
    if len(idx) < 30:
        return 0.0
    st = 12 * np.log2(f0[idx] / 100)
    return float(np.median(st[-15:]) - np.median(st[-45:-15]))


def _nada_bertanya(naskah: str, dengar: str, naik_st: float) -> bool:
    """Pernyataan yang terdengar seperti pertanyaan (nada naik di akhir) — tidak meyakinkan untuk kalimat penghibur.
    Tanda: nada ujung naik > NAIK_MAKS_ST; atau Whisper menulis '?' di TENGAH (kalimat dalam yang naik); atau '?' di
    ujung sementara nadanya tidak turun. Whisper kadang menebak '?' dari isi ("Kamu nggak sendirian?") walau nadanya
    jelas turun (terukur −3 st), jadi '?' di ujung saja tidak cukup."""
    if naskah.rstrip().endswith("?"):
        return False
    if naik_st > NAIK_MAKS_ST:
        return True
    tanya_naskah, d = naskah.count("?"), dengar.rstrip()
    tengah = d[:-1].count("?") if d.endswith("?") else d.count("?")
    return tengah > tanya_naskah or (d.endswith("?") and naik_st > -1.0)


_INGKAR = {"gak", "tidak", "tak", "bukan", "jangan", "belum", "nggak"}


def _ingkar_hilang(naskah: str, dengar: str) -> int:
    """Jumlah kata ingkar di naskah yang tidak terdengar (hilangnya membalik makna kalimat)."""
    r, h = _kata(naskah), _kata(dengar)
    return sum(max(0, r.count(w) - h.count(w)) for w in _INGKAR)


class _Pemeriksa:
    """Whisper (CPU int8) untuk mendengar ulang hasil TTS dan menilai kecocokannya dengan naskah."""

    def __init__(self):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(WHISPER_PEMERIKSA, device="cpu", compute_type="int8", cpu_threads=4)

    def kecocokan(self, audio: np.ndarray, sr: int, teks: str) -> tuple[float, int, str]:
        """→ (F1 kata, sisipan kata asing terpanjang = tanda kebocoran/pengulangan, teks terdengar)"""
        import difflib

        import librosa

        y16 = librosa.resample(audio.astype(np.float32), orig_sr=sr, target_sr=16000)
        segmen, _ = self.model.transcribe(y16, language="id", beam_size=1, vad_filter=False,
                                          condition_on_previous_text=False)
        dengar = " ".join(s.text for s in segmen).strip()
        r, h = _kata(teks), _kata(dengar)
        if not r or not h:
            return 0.0, 0, dengar
        # salah eja Whisper pada kata PANJANG ("kranjangnya" vs "keranjangnya") bukan salah ucap → dianggap sama.
        # Kata pendek tetap harus persis: "sedang"≠"sidang", "selama"≠"selamat" adalah salah ucap sungguhan.
        h = [(difflib.get_close_matches(w, r, n=1, cutoff=0.9) or [w])[0] if len(w) >= 9 else w for w in h]
        sm = difflib.SequenceMatcher(None, r, h)
        blok = sm.get_matching_blocks()
        cocok = sum(b.size for b in blok)
        presisi, recall = cocok / len(h), cocok / len(r)      # presisi turun bila ada kata bocor/terulang
        # kebocoran: sisipan ≥2 kata yang tidak ada di naskah, di MANA PUN (terukur: "Kedengarannya sia-sia aja,
        # kerjaan…"). Salah dengar Whisper biasanya 1↔1 kata, jadi hanya kelebihan kata yang dihitung.
        bocor = max((j2 - j1) - (i2 - i1) for op, i1, i2, j1, j2 in sm.get_opcodes()
                    if op in ("insert", "replace")) if any(op in ("insert", "replace")
                                                           for op, *_ in sm.get_opcodes()) else 0
        return (2 * presisi * recall / (presisi + recall) if cocok else 0.0), max(0, bocor), dengar


class PersonalityEngine:
    def __init__(self, device: str | None = None):
        device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        ckpt, vocab = MODEL_DIR / "f5_tts_indo_v2.pt", MODEL_DIR / "vocab.txt"
        if not ckpt.exists() or not vocab.exists():
            raise FileNotFoundError(f"Model TTS tidak ada di {MODEL_DIR}. Jalankan: python unduh_model.py")
        with _senyap():
            self.tts = F5TTS(model="F5TTS_v1_Base", ckpt_file=str(ckpt), vocab_file=str(vocab), device=device)
        self.device = device
        self._ref: dict[str, tuple[str, str, float]] = {}
        (HERE / "suara/_bersih").mkdir(exist_ok=True)
        for e in {e.suara for e in EMOSI.values()}:
            asli, bersih = HERE / f"suara/{e}.wav", HERE / f"suara/_bersih/{e}.wav"
            if not bersih.exists() or bersih.stat().st_mtime < asli.stat().st_mtime:
                _bersihkan_derau(asli, bersih)        # dibuat sekali, diperbarui bila rekaman asli diganti
            teks = asli.with_suffix(".txt").read_text(encoding="utf-8").strip()
            self._ref[e] = (str(bersih), teks, sf.info(str(bersih)).duration)
        self.pemeriksa = _Pemeriksa() if VERIFIKASI else None
        self.log: list[str] = []   # catatan pemeriksaan kalimat terakhir (untuk debug/demo)

    def _kalimat(self, k: Kalimat) -> tuple[np.ndarray, int]:
        """Satu kalimat dengan tempo alami F5. Seed lain hanya dicoba bila Whisper mendengar kata bocor/terulang,
        kata ingkar hilang, atau kata banyak yang tertelan — ritmenya sendiri tidak diutak-atik."""
        e = EMOSI[k.emosi]
        ref_wav, ref_teks, _ = self._ref[e.suara]
        terbaik, skor_terbaik, sr, speed = None, float("inf"), 24000, e.speed * k.pelan
        # seruan satu kata ("Duh", "Wah") tidak bisa diperiksa Whisper dengan andal → versi pertama dipakai
        periksa = self.pemeriksa if len(k.teks.encode("utf-8")) >= 10 else None
        teks_f5 = k.teks.replace("…", ",")
        for p in range(PERCOBAAN_MAKS if periksa else 1):
            with _senyap():
                wav, sr, _ = self.tts.infer(ref_file=ref_wav, ref_text=ref_teks, gen_text=teks_f5,
                                            nfe_step=NFE_STEP, cfg_strength=e.cfg, speed=speed, seed=SEED + p,
                                            remove_silence=False, show_info=lambda *_: None)
            mentah = np.asarray(wav, dtype=np.float32)
            ekor = mentah[-int(0.05 * sr):]
            terpotong = 20 * np.log10(np.sqrt(np.mean(ekor ** 2)) / (np.abs(mentah).max() + 1e-9) + 1e-9) > -24
            rapi = _rapikan(mentah, sr)
            tempo = len(k.teks) / max(len(rapi) / sr, 1e-3)
            cocok, bocor, dengar = (periksa.kecocokan(rapi, sr, k.teks) if periksa else (1.0, 0, ""))
            # kata ingkar yang hilang membalik makna ("pasti nggak enak" → "pasti enak") — kesalahan paling fatal
            ingkar = _ingkar_hilang(k.teks, dengar) if periksa else 0
            naik = _nada_akhir(rapi, sr)
            bertanya = CEK_NADA_TANYA and bool(periksa) and _nada_bertanya(k.teks, dengar, naik)
            skor = (3.0 * ingkar + 2 * (1 - cocok) + (1.5 if bocor >= 2 else 0.0) + (1.0 if bertanya else 0.0)
                    + (0.3 if terpotong else 0.0))
            self.log.append(f"[{k.emosi}] percobaan {p + 1}: cocok {cocok:.2f}{f', BOCOR {bocor} kata' if bocor >= 2 else ''}"
                            f"{', INGKAR HILANG' if ingkar else ''}, {tempo:.1f} huruf/dtk, ujung {naik:+.1f} st"
                            f"{' NADA BERTANYA' if bertanya else ''}{', terpotong' if terpotong else ''} | {dengar}")
            if skor < skor_terbaik:
                terbaik, skor_terbaik = rapi, skor
            if (cocok >= KECOCOKAN_MIN and bocor < 2 and not ingkar and not bertanya
                    and (not terpotong or cocok >= 0.95)):
                break
            if terpotong:
                speed *= PELAN_BILA_TERPOTONG
        if "…" in k.teks:
            terbaik = _perpanjang_jeda(terbaik, sr, [m.start() / len(k.teks) for m in re.finditer("…", k.teks)])
        return terbaik, sr

    def potongan(self, k: Kalimat) -> tuple[np.ndarray, int]:
        """Satu kalimat + jeda sesudahnya, untuk dikirim satu per satu (pesan mulai diputar sebelum semuanya jadi).
        Tanpa normalisasi per kalimat: kerasnya keluaran F5 sudah mirip (−19…−23 dB RMS), jadi kalimat sedih tetap
        lebih lirih. Hanya puncak di atas 0,95 yang diturunkan (referensi senang kadang > 1,0)."""
        self.log.clear()
        wav, sr = self._kalimat(k)
        puncak = float(np.abs(wav).max()) if len(wav) else 0.0
        if puncak > 0.95:
            wav = wav * (0.95 / puncak)
        return np.concatenate([wav, np.zeros(int(EMOSI[k.emosi].jeda * sr), np.float32)]), sr

    def bacakan(self, naskah: str) -> tuple[np.ndarray, int]:
        audio, sr = np.zeros(0, np.float32), 24000
        for k in parse_naskah(naskah):
            potong, sr = self._kalimat(k)
            audio = potong if not len(audio) else _sambung(audio, potong, sr, ms=10)
            audio = np.concatenate([audio, np.zeros(int(EMOSI[k.emosi].jeda * sr), np.float32)])
        if not len(audio):
            return audio, sr
        return audio / (np.abs(audio).max() + 1e-6) * VOLUME, sr

    def bacakan_segmen(self, segmen) -> tuple[np.ndarray, int]:
        """Eksperimen E: segmen dari ekspresi.rencanakan() (pengelompokan & jeda sudah ditentukan di sana).
        Tanpa normalisasi per segmen (lihat potongan()); hanya puncak > 0,95 yang diturunkan di akhir."""
        audio, sr = np.zeros(0, np.float32), 24000
        for s in segmen:
            self.log.clear()
            wav, sr = self._kalimat(Kalimat(s.gaya, s.teks, pelan=s.pelan))
            audio = wav if not len(audio) else _sambung(audio, wav, sr, ms=10)
            audio = np.concatenate([audio, np.zeros(int(s.jeda * sr), np.float32)])
        puncak = float(np.abs(audio).max()) if len(audio) else 0.0
        return (audio * (0.95 / puncak) if puncak > 0.95 else audio), sr

    def simpan(self, naskah: str, path: str | Path) -> float:
        audio, sr = self.bacakan(naskah)
        sf.write(str(path), audio, sr)
        return len(audio) / sr


# =============================================================================================================
# 5. DEMO
# =============================================================================================================
DEMO = {
    "keluarga": "[sedih] Aku ikut sedih dengernya. [sedih] Ribut sama keluarga itu berat, apalagi kalau kamu ngerasa "
                "nggak didengerin. [netral] Perasaan kamu wajar kok. [netral] Mungkin kasih jeda dulu, sebelum ngobrol "
                "lagi sama mereka. [hangat] Kamu nggak sendirian, ya.",
    "presentasi": "[sedih] Duh… pasti nggak enak rasanya~ [netral] Tapi satu presentasi yang kurang lancar, "
                  "bukan berarti kamu gagal. [netral] Malam ini istirahat dulu aja. [hangat] Besok kita lihat lagi "
                  "pelan-pelan, ya.",
    "kerjaan_belanja": "[netral] Makasih ya, udah mau cerita. [sedih] Kedengarannya kerjaan lagi numpuk banget, sampai "
                       "kamu capek. [netral] Wajar kok kalau jadi kepikiran belanja, biar sedikit lega. [netral] Tapi "
                       "tunggu sebentar, ya. Ambil napas dulu, pelan-pelan. [hangat] Keranjangnya bisa nunggu sampai "
                       "besok, kok.",
    "kabar_baik": "[senang] Wah, selamat ya! Akhirnya kamu lulus sidang! [netral] Wajar kalau sekarang badanmu masih "
                  "capek, kemarin kamu udah kerja keras banget. [hangat] Malam ini istirahat yang cukup, ya. Kamu "
                  "pantas dapetin itu.",
}


def main(argv: list[str]) -> None:
    t0 = time.time()
    engine = PersonalityEngine()
    print(f"model dimuat di {engine.device} ({time.time() - t0:.1f} dtk)")
    out_dir = HERE / "contoh"
    out_dir.mkdir(exist_ok=True)
    jobs = DEMO.items() if (not argv or argv[0] == "demo") else [("naskah", " ".join(argv))]
    for nama, naskah in jobs:
        for k in parse_naskah(naskah):
            print(f"  [{k.emosi:<6}] {k.teks}")
        t0 = time.time()
        out = out_dir / f"emosi_{nama}.wav"
        engine.log.clear()
        durasi = engine.simpan(naskah, out)
        for baris in engine.log:
            print("    " + baris)
        print(f"{out.name}: {durasi:.1f} dtk audio, dibuat {time.time() - t0:.1f} dtk\n")


if __name__ == "__main__":
    main(sys.argv[1:])
