"""Pesan untukmu: pesan dari hasil reframe plus kalimat pendamping, dipagari sebelum dibacakan."""
from app import voice

BERAT = {"summary": "Kamu merasa telat lagi dan aku jadi cemas. Kalimat kedua tidak dibacakan.", "text_negativity": 60,
         "risk": False, "small_step": "Kirim pesan singkat ke dosen. Lalu istirahat.",
         "findings": [{"quote": "Kayaknya aku emang nggak cocok kuliah di sini.",
                       "reframe": "Satu kali telat bukan bukti aku tidak cocok di sini. Ada hal lain yang baik."}]}
BAIK = {"summary": "Kamu lega karena lulus sidang.", "text_negativity": 10, "risk": False,
        "small_step": "Tidur lebih awal malam ini.", "findings": []}
TUGAS = "Aku telat ngumpulin tugas lagi. Kayaknya aku emang nggak cocok kuliah di sini."


def _teks(pesan):
    """Hanya kalimat inti (yang tampil di depan kartu)."""
    return [k["teks"] for k in pesan if k["inti"]]


def test_heavy_story_gives_summary_other_view_and_one_step():
    pesan = voice.susun(TUGAS, BERAT)
    assert _teks(pesan) == ["Yang aku tangkap, kamu merasa telat lagi dan kamu jadi cemas.",  # aku → kamu
                            "Tapi satu kali telat bukan bukti kamu tidak cocok di sini.",
                            "Kirim pesan singkat ke dosen."]
    assert [k["emosi"] for k in pesan if k["inti"]] == ["sedih", "netral", "hangat"]
    assert not any(k["tetap"] for k in pesan if k["inti"])  # kalimat dari curhatan tidak disimpan
    assert all(k["tetap"] for k in pesan if not k["inti"])  # sisanya kalimat tulisan tangan


def test_message_is_long_enough_to_feel_heard():
    pesan = voice.susun("Tadi aku debat sama dosen soal nilai dan aku beneran kesal, capek banget.", BERAT)
    semua = " ".join(k["teks"] for k in pesan)
    assert len(pesan) >= 8 and 350 <= len(semua) <= 900
    assert "kesal" in semua and "capek" in semua and "belajar" in semua
    assert pesan[0]["teks"] in voice.BUKA["berat"] and pesan[-1]["teks"] in voice.TUTUP["berat"]


def test_other_view_with_double_but_is_skipped():
    hasil = {**BERAT, "findings": [{"quote": "Aku telat lagi.", "reframe": "Hari ini capek, tapi itu normal."}]}
    assert not any(k["teks"].startswith("Tapi") for k in voice.susun(TUGAS, hasil))


def test_denied_feelings_are_not_claimed():
    semua = " ".join(k["teks"] for k in voice.susun("Aku nggak marah kok, cuma cerita soal hari ini.", BERAT))
    assert "kesal" not in semua and voice.TOPIK_LAIN in semua


def test_heavy_story_is_never_cheerful():
    pesan = voice.susun("Akhirnya aku lulus tapi aku emang selalu gagal.", BERAT)
    assert all(k["emosi"] != "senang" for k in pesan)


def test_good_news_frame():
    pesan = voice.susun("Aku lulus sidang!", BAIK)
    assert [k["emosi"] for k in pesan if k["inti"]] == ["senang", "netral", "hangat"]
    assert pesan[-1]["teks"] in voice.TUTUP["kabar_baik"]
    assert pesan[0]["teks"] == voice.CADANGAN["empati"]["kabar_baik"] and pesan[0]["tetap"]


def test_unsafe_or_missing_parts_are_replaced_by_fallbacks():
    buruk = {**BERAT, "summary": "Coba checkout aja barangnya.", "small_step": "Coba checkout barang itu dulu.",
             "findings": []}
    pesan = voice.susun(TUGAS, buruk)
    assert _teks(pesan) == [voice.CADANGAN["empati"]["berat"], voice.CADANGAN["saran"]]
    for ringkasan in ("Kamu pengen mati saja.", "Kamu " + "capek sekali " * 30 + "."):
        assert _teks(voice.susun(TUGAS, {**BERAT, "summary": ringkasan}))[0] == voice.CADANGAN["empati"]["berat"]


def test_shopping_urge_gets_a_pause_not_a_purchase():
    hasil = {**BERAT, "small_step": "Beli aja, kamu pantas kok."}
    pesan = voice.susun("Capek, pengen checkout semua barang di keranjang.", hasil)
    assert _teks(pesan)[-1] == voice.CADANGAN["saran_belanja"] and len(_teks(pesan)) == 2


def test_without_llm_message_still_exists():
    kosong = {"summary": "", "text_negativity": 60, "risk": False, "small_step": "", "findings": []}
    assert _teks(voice.compose(TUGAS, kosong)) == [voice.CADANGAN["empati"]["berat"], voice.CADANGAN["saran"]]


def test_never_encourages_impulse_buying():
    assert voice._dorong_belanja("Kamu nggak sendirian, coba nge-checkout barang itu dulu, ya.")
    assert voice._dorong_belanja("Beli aja, kamu pantas kok.")
    assert not voice._dorong_belanja("Keranjangnya bisa nunggu sampai besok kok.")
    assert not voice._dorong_belanja("Wajar kok kalau jadi kepikiran belanja, biar sedikit lega.")
    assert not voice._dorong_belanja("Jangan checkout dulu, tunggu sampai besok.")


def test_does_not_repeat_the_users_harsh_conclusion():
    berat = ["Dosennya pasti udah males sama aku.", "Kayaknya aku emang nggak cocok kuliah di sini"]
    assert voice._mengulang("Dosennya pasti males, dan kamu juga merasa nggak cocok kuliah di sini.", berat)
    assert not voice._mengulang("Telat sekali bukan berarti kamu nggak cocok kuliah di sini.", berat)
    assert not voice._mengulang("Coba kirim pesan singkat ke dosennya.", berat)


def test_text_cleanup():
    assert voice._rapikan("perasaanmu wajar, waktumu juga") == "Perasaan kamu wajar, waktu kamu juga."
    assert voice._rapikan("Kamu bisa ketemu ilmu baru.") == "Kamu bisa ketemu ilmu baru."
    assert voice._rapikan("[sedih] Duh… berat banget 😢") == "Duh… berat banget."
    assert voice._isian("Kalau kamu pengen mati, itu wajar.", []) is None
    assert voice._isian("x" * 200, []) is None


def test_display_text():
    assert voice.display_text("pasti nggak enak rasanya~") == "pasti nggak enak rasanya"


def test_shopping_urge_detection():
    assert voice.ada_dorongan_belanja("pengen checkout semua barang di keranjang")
    assert not voice.ada_dorongan_belanja("hari ini kuliah dua kelas")


def test_mentioning_the_fact_is_fine_but_not_the_interpretation():
    berat = ["Aku telat ngumpulin tugas lagi minggu ini, dosennya pasti udah males sama aku."]
    assert not voice._mengulang("Telat ngumpulin tugas lagi pasti bikin kamu capek.", berat)
    assert voice._mengulang("Dosennya pasti males sama kamu.", berat)
