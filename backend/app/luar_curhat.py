from __future__ import annotations

import re

from .safety import crisis_signal

BALASAN = ("Kalau soal itu aku belum bisa bantu, aku cuma bisa nemenin kamu cerita soal yang kamu rasain. "
           "Lagi ada yang kepikiran? Ceritain aja.")
AJAK = "Aku dengerin. Boleh ceritain lebih lengkap, lagi kenapa?"
MIN_KATA = 5

_KATA = re.compile(r"\w+")

_PERASAAN = re.compile(
    r"\b(capek|cape|capai|lelah|letih|sedih|cemas|khawatir|was-was|takut|kesel|kesal|sebel|sebal|marah|emosi|stres|"
    r"stress|pusing|bingung|galau|kecewa|sendirian|kesepian|sepi|nangis|menangis|overthinking|insecure|minder|malu|"
    r"bersalah|nyesel|menyesal|putus|patah hati|kangen|rindu|nggak kuat|gak kuat|ga kuat|tertekan|depresi|burnout|"
    r"muak|bosen|bosan|hampa|kosong|senang|seneng|bahagia|lega|bangga|gugup|deg-degan|panik|trauma|sakit hati|"
    r"benci|iri|cemburu|bete|badmood|mood|ngerasa|merasa|rasanya|perasaan|kepikiran|mikirin|beban|berat|"
    r"nggak bisa tidur|susah tidur|insomnia|begadang|dimarahin|dimarahi|diomelin|dijauhin|dibully|dihina|"
    r"disalahin|diputusin|ditinggal|diselingkuhi|ditolak|gagal|nggak lulus|telat|semangat|males|malas|"
    r"(nggak|gak|ga|enggak|tidak) (tau|tahu) (harus|mesti|cara|gimana|lagi))\b", re.I)
_DIRI = re.compile(r"\b(aku|gue|gua|gw|guwe|saya|ane)\b|\b\w{3,}ku\b", re.I)
_HIDUP = re.compile(
    r"\b(temen|teman|kawan|sahabat|pacar|mantan|gebetan|crush|mama|mamah|papa|papah|ibu|ayah|bapak|ortu|nyokap|"
    r"bokap|kakak|adik|abang|keluarga|bos|atasan|rekan kerja|dosen|guru|senior|pasangan|suami|istri|tetangga|"
    r"kerjaan|kantor|kuliah|kampus|sekolah|kelas|tugas|ujian|nilai|ipk|skripsi|sidang|deadline|lembur|gaji|"
    r"utang|hutang|duit|uang|kos|kosan|rumah|hidup|masa depan|hubungan|nikah|lulus|kerja)\b", re.I)

_MINTA = re.compile(
    r"\b(bisa(kah)?|tolong|coba|boleh|minta)\b(\s+\w+){0,4}?\s+"
    r"(bikin|bikinin|buatin|buatkan|membuat|membuatkan|tulisin|tuliskan|nulisin|jelasin|jelaskan|menjelaskan|"
    r"terjemahin|terjemahkan|hitung|hitungin|kerjain|kerjakan|ngerjain|carikan|cariin|nyariin|rekomendasiin|"
    r"rekomendasikan|ringkasin|rangkumin|rangkum|ringkas|koreksi|perbaiki|benerin|desainin|coding|ngoding|"
    r"generate|kasih (tau|tahu) (cara|resep|rumus))\b", re.I)
_PERINTAH = re.compile(
    r"^\W*(bikinin|buatin|buatkan|tulisin|tuliskan|jelasin|jelaskan|terjemahin|terjemahkan|hitungin|kerjain|"
    r"kerjakan|carikan|cariin|rekomendasiin|rekomendasikan|ringkasin|rangkumin|koreksi|benerin|desainin)\b", re.I)
_TANYA = re.compile(
    r"\b(apa itu|apa bedanya|apa arti|artinya apa|gimana cara|bagaimana cara|gimana caranya|caranya gimana|"
    r"caranya gmn|cara\s+\w+|resep|rumus|rekomendasi|translate|terjemahan|siapa (itu|presiden|penemu)|"
    r"berapa (harga|hasil|jumlah|jarak|lama))\b", re.I)


def jumlah_kata(teks: str) -> int:
    return len(_KATA.findall(teks or ""))


def bukan_curhat(teks: str) -> bool:
    teks = (teks or "").strip()
    if not teks or crisis_signal(teks):
        return False
    if _PERASAAN.search(teks):
        return False
    bercerita = bool(_DIRI.search(teks) or _HIDUP.search(teks))
    if _MINTA.search(teks) or _PERINTAH.search(teks):
        return True
    if _TANYA.search(teks):
        return not bercerita
    return not bercerita
