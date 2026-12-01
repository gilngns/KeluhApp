"""Katalog distorsi kognitif (CBT) berbahasa Indonesia + detektor cadangan berbasis pola.

Detektor pola dipakai bila Ollama tidak tersedia / timeout, dan juga untuk
"menjangkarkan" kutipan LLM ke posisi karakter yang benar di transkrip.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Distortion:
    id: str
    name: str
    short: str
    question: str  # pertanyaan Sokratik untuk reframing
    patterns: tuple[str, ...]
    cue: str = ""  # ciri pembeda singkat, dipakai di prompt LLM


CATALOG: tuple[Distortion, ...] = (
    Distortion(
        "catastrophizing", "Katastrofisasi",
        "Membayangkan skenario terburuk seolah pasti terjadi.",
        "Apa kemungkinan paling realistis, bukan yang paling buruk? Kalau pun terjadi, apa yang masih bisa kamu lakukan?",
        (r"\bhancur\b", r"\bberantakan semua", r"\bkiamat\b", r"\btamat(lah)? riwayat", r"\bgak (akan )?bisa (di)?perbaiki",
         r"\bnggak (akan )?bisa (di)?perbaiki", r"\bsemuanya (bakal|akan) (gagal|hancur|rusak)", r"\bmasa depan(ku| gue| aku)? (suram|gelap|hancur)",
         r"\bbencana\b", r"\bhidup(ku| gue| aku)? (tamat|hancur|berakhir)", r"\bgak ada harapan", r"\bnggak ada harapan", r"\btidak ada harapan"),
        cue='membesar-besarkan akibat ("hancur", "tamat", "nggak ada harapan").',
    ),
    Distortion(
        "all_or_nothing", "Pikiran Hitam-Putih",
        "Melihat sesuatu hanya sebagai sempurna atau gagal total.",
        "Adakah wilayah abu-abu di antara 'sempurna' dan 'gagal total'? Berapa persen yang sebenarnya sudah berjalan baik?",
        (r"\bgagal total\b", r"\bsia-sia\b", r"\bpercuma\b", r"\bsama sekali (gak|nggak|tidak|tak)\b", r"\bsempurna atau\b",
         r"\bkalau (gak|nggak|tidak) sempurna\b", r"\bsemuanya (salah|jelek|buruk)\b"),
        cue='hanya dua pilihan ekstrem ("percuma", "gagal total", "sia-sia").',
    ),
    Distortion(
        "overgeneralization", "Generalisasi Berlebihan",
        "Menarik kesimpulan umum dari satu atau sedikit kejadian.",
        "Apakah ini benar-benar 'selalu' terjadi? Bisakah kamu ingat satu kali saat hal itu tidak terjadi?",
        (r"\bselalu\b", r"\bselamanya\b", r"\b(gak|nggak|tidak|tak|ga) pernah\b", r"\bsetiap kali\b", r"\bsemua orang\b",
         r"\btiap kali\b", r"\bterus-terusan\b", r"\blagi-lagi\b", r"\bgak ada yang\b", r"\bnggak ada yang\b", r"\btidak ada yang\b"),
        cue='kata "selalu", "nggak pernah", "semua orang", "setiap kali".',
    ),
    Distortion(
        "mind_reading", "Membaca Pikiran",
        "Yakin tahu apa yang orang lain pikirkan tanpa bukti.",
        "Bukti apa yang kamu punya tentang isi pikiran mereka? Apa penjelasan lain yang mungkin?",
        (r"\b(mereka|dia|orang-orang|semua orang) pasti (mikir|berpikir|nganggep|menganggap|benci|kesel|kecewa|ilfeel)",
         r"\bpasti (dia|mereka) (mikir|berpikir|nganggep|menganggap|benci|kecewa)", r"\b(dia|mereka) (pasti )?(diam-diam )?(benci|ngetawain|menertawakan)",
         r"\bpasti dianggap\b", r"\bpasti diomongin\b",
         r"\b(dia|mereka|doi) (pasti )?(udah |sudah )?(ilfeel|ilfil|bosen|bosan|muak|males|malas) (sama|dengan|ke) (aku|gue|saya)",
         r"\bpasti \w+ (mikir|berpikir|nganggep|menganggap|ngira|mengira)\b",
         r"\b(mikir|berpikir|nganggep|menganggap|ngira|mengira) (aku|gue|gw|saya)( ini)? (bodoh|aneh|payah|lebay|caper|gak becus|nggak becus|tidak becus|lemah)"),
        cue='menebak isi pikiran ORANG LAIN ("dia pasti mikir/nganggep aku…").',
    ),
    Distortion(
        "fortune_telling", "Meramal Masa Depan",
        "Memprediksi hasil negatif seolah sudah pasti.",
        "Apa yang membuatmu yakin hasilnya pasti buruk? Pernahkah ramalan seperti ini meleset sebelumnya?",
        (r"\bpasti (gagal|ditolak|jelek|buruk|kalah|dimarahin|dimarahi|gak lolos|nggak lolos|tidak lolos|gak lulus|nggak lulus|tidak lulus|dipecat|diputusin)",
         r"\b(bakal|akan) (gagal|ditolak|kalah|sendirian)", r"\bgak (bakal|akan) (berhasil|lolos|bisa)\b",
         r"\bnggak (bakal|akan) (berhasil|lolos|bisa)\b", r"\btidak akan (berhasil|lolos|bisa)\b", r"\bujung-ujungnya\b"),
        cue='yakin hasil MASA DEPAN pasti buruk ("pasti gagal", "nggak bakal lolos").',
    ),
    Distortion(
        "labeling", "Pelabelan Diri",
        "Memberi cap negatif pada diri sendiri dari satu perilaku.",
        "Apakah satu kejadian ini benar-benar mendefinisikan siapa dirimu seutuhnya? Apa yang akan kamu katakan pada sahabat yang mengalami hal sama?",
        (r"\b(aku|gue|gw|saya|ku) (ini )?(memang |emang )?(bodoh|goblok|tolol|bego|payah|gagal|pecundang|beban|gak berguna|nggak berguna|tidak berguna|sampah|lemah|jelek|gak becus|nggak becus|tidak becus)",
         r"\b(dasar )?(aku|gue|saya) (orang )?(yang )?gagal\b", r"\bbeban (keluarga|orang tua|ortu)\b"),
        cue='cap untuk DIRI SENDIRI ("aku bodoh", "aku gagal", "aku nggak becus").',
    ),
    Distortion(
        "should_statements", "Pernyataan “Harus”",
        "Menuntut diri dengan aturan kaku 'harus/seharusnya'.",
        "Siapa yang membuat aturan 'harus' ini? Bagaimana kalau diganti menjadi 'aku ingin' atau 'akan lebih baik jika'?",
        (r"\bseharusnya (aku|gue|saya|ku)\b", r"\bharusnya (aku|gue|saya|ku)\b", r"\b(aku|gue|saya) harus(nya)? (bisa|sempurna|kuat|selalu)",
         r"\bgak boleh (gagal|salah|nangis|lemah)", r"\bnggak boleh (gagal|salah|nangis|lemah)", r"\btidak boleh (gagal|salah|menangis|lemah)"),
        cue='tuntutan kaku pada diri ("harusnya aku…", "nggak boleh salah").',
    ),
    Distortion(
        "personalization", "Personalisasi",
        "Menyalahkan diri atas hal yang di luar kendali.",
        "Faktor apa saja di luar dirimu yang ikut berperan? Berapa persen yang benar-benar tanggung jawabmu?",
        (r"\bgara-gara (aku|gue|saya)\b", r"\bsalah(ku| gue| aku| saya)\b", r"\bini semua salah (aku|gue|saya|ku)",
         r"\bkarena (aku|gue|saya) (semuanya|mereka|dia)\b", r"\bsemua salahku\b"),
        cue='menyalahkan diri atas hal di luar kendali ("gara-gara aku", "salahku").',
    ),
    Distortion(
        "emotional_reasoning", "Penalaran Emosional",
        "Menganggap perasaan sebagai bukti fakta.",
        "Perasaan itu nyata, tapi apakah ia fakta? Apa bukti objektif yang mendukung dan yang menentang?",
        (r"\b(aku|gue|saya) (ngerasa|merasa) (bodoh|gagal|gak berguna|tidak berguna|nggak berguna),? (berarti|jadi|pasti)",
         r"\brasanya .{0,30}berarti\b", r"\bkarena (aku|gue|saya) (ngerasa|merasa) .{0,30}(berarti|pasti)"),
        cue='perasaan dijadikan bukti ("aku ngerasa…, berarti…").',
    ),
    Distortion(
        "discounting_positive", "Mengabaikan Hal Positif",
        "Menolak atau mengecilkan pencapaian dan hal baik.",
        "Pencapaian kecil apa yang hari ini kamu abaikan? Kalau orang lain yang melakukannya, apakah kamu akan menganggapnya berarti?",
        (r"\bcuma (kebetulan|untung|hoki)\b", r"\bitu (gak|nggak|tidak) (ada )?(artinya|berarti|dihitung)\b",
         r"\bsiapa (aja|saja) juga bisa\b", r"\bbukan apa-apa\b", r"\bcuma beruntung\b"),
        cue='mengecilkan keberhasilan ("cuma kebetulan", "siapa aja bisa").',
    ),
)

BY_ID: dict[str, Distortion] = {d.id: d for d in CATALOG}
_COMPILED = [(d, [re.compile(p, re.IGNORECASE) for p in d.patterns]) for d in CATALOG]

_SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+|\n+")


def split_sentences(text: str) -> list[tuple[int, int, str]]:
    """Kembalikan (start, end, kalimat) dengan offset karakter terhadap `text`."""
    out = []
    pos = 0
    for part in _SENT_SPLIT.split(text):
        if not part:
            continue
        start = text.find(part, pos)
        if start < 0:
            continue
        end = start + len(part)
        pos = end
        s = part.strip()
        if s:
            lead = len(part) - len(part.lstrip())
            out.append((start + lead, start + lead + len(s), s))
    return out


def detect(text: str) -> list[dict]:
    """Deteksi berbasis pola. Satu temuan per (kalimat, distorsi)."""
    found = []
    for start, end, sent in split_sentences(text):
        for d, pats in _COMPILED:
            m = next((p.search(sent) for p in pats if p.search(sent)), None)
            if m:
                found.append({
                    "distortion": d.id,
                    "quote": sent,
                    "start": start,
                    "end": end,
                    "trigger": m.group(0),
                    "source": "pattern",
                })
    return found


# ----------------------------------------------------------------- negativitas teks
_NEG = (
    "capek", "cape", "lelah", "stres", "stress", "sedih", "kesal", "kesel", "marah", "takut", "cemas", "khawatir",
    "panik", "pusing", "kecewa", "sakit", "sendiri", "kesepian", "hancur", "gagal", "benci", "malu", "bingung",
    "tertekan", "burnout", "muak", "frustrasi", "frustasi", "nangis", "menangis", "putus asa", "overthinking",
    "insecure", "galau", "down", "hampa", "kosong", "berat", "susah", "sulit", "ribet", "deadline", "telat",
    "dimarahin", "dimarahi", "ditolak", "gelisah", "gugup", "minder", "bodoh", "bego", "payah", "beban",
)
_POS = (
    "senang", "bahagia", "lega", "tenang", "syukur", "bersyukur", "bangga", "semangat", "seru", "asik", "asyik",
    "berhasil", "lancar", "nyaman", "damai", "suka", "cinta", "sayang", "terima kasih", "makasih", "baik", "membaik",
    "lumayan", "puas", "happy", "excited", "optimis", "harapan",
)


_NEGATION = r"(?:nggak|enggak|ngga|gak|ga|tidak|tak|bukan|kurang|belum)"


def _count(words: tuple[str, ...], low: str) -> int:
    return sum(len(re.findall(r"\b" + re.escape(w) + r"\b", low)) for w in words)


def _count_negated(words: tuple[str, ...], low: str) -> int:
    """Kata yang didahului kata ingkar, mis. "nggak suka", "tidak tenang", "belum lega"."""
    return sum(len(re.findall(rf"\b{_NEGATION}\s+(?:terlalu\s+|begitu\s+|terus\s+)?{re.escape(w)}\b", low))
               for w in words)


def text_negativity(text: str) -> float:
    """Skor 0–100 seberapa negatif isi kata-kata (lexicon sederhana, paham kata ingkar)."""
    low = text.lower()
    pos_negated, neg_negated = _count_negated(_POS, low), _count_negated(_NEG, low)
    # "nggak suka" = negatif; "nggak sedih" tidak dihitung ke mana pun
    neg = _count(_NEG, low) - neg_negated + pos_negated
    pos = _count(_POS, low) - pos_negated
    n_words = max(1, len(low.split()))
    # rasio kata emosi negatif per 100 kata, diredam oleh kata positif
    if not (neg or pos):
        return 30.0
    density = 100.0 * (neg - 0.6 * pos) / n_words  # kata negatif bersih per 100 kata
    score = 30.0 + 4.0 * density
    return float(max(0.0, min(95.0, score)))
