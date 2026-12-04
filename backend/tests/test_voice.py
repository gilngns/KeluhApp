"""Pesan untukmu: kerangka tetap + dua isian LLM yang dipagari sebelum dibacakan."""
from app import voice

BERAT = {"summary": "", "text_negativity": 60, "risk": False, "small_step": "Kirim pesan ke dosen.",
         "findings": [{"quote": "Kayaknya aku emang nggak cocok kuliah di sini.",
                       "reframe": "Satu kali telat bukan bukti aku tidak cocok di sini. Ada hal lain yang baik."}]}
BAIK = {"summary": "", "text_negativity": 10, "risk": False, "small_step": "", "findings": []}
TUGAS = "Aku telat ngumpulin tugas lagi. Kayaknya aku emang nggak cocok kuliah di sini."


def _teks(pesan):
    return [k["teks"] for k in pesan]


def test_heavy_story_frame_uses_validated_reframe():
    llm = {"jenis": "berat", "empati": "Telat lagi pasti bikin kesel banget.", "saran": "Coba kirim pesan ke dosennya."}
    pesan = voice.susun(TUGAS, BERAT, llm)
    assert [k["emosi"] for k in pesan] == ["sedih", "sedih", "netral", "netral", "hangat"]
    assert pesan[1]["teks"] == "Telat lagi pasti bikin kesel banget."
    assert pesan[2]["teks"] == "Tapi satu kali telat bukan bukti kamu tidak cocok di sini."  # aku → kamu
    assert "senang" not in [k["emosi"] for k in pesan]


def test_heavy_story_is_never_cheerful_even_if_llm_says_good_news():
    pesan = voice.susun(TUGAS, BERAT, {"jenis": "kabar_baik", "empati": "Wah, keren banget!", "saran": "Rayakan."})
    assert pesan[0]["emosi"] == "sedih" and all(k["emosi"] != "senang" for k in pesan)


def test_good_news_frame():
    llm = {"jenis": "kabar_baik", "empati": "Wah, selamat! Presentasi kamu lancar!", "saran": "Malam ini tidur cepat."}
    pesan = voice.susun("Presentasiku lancar banget hari ini!", BAIK, llm)
    assert [k["emosi"] for k in pesan] == ["senang", "netral", "hangat"]


def test_unsafe_llm_parts_are_replaced_by_fallbacks():
    llm = {"jenis": "berat", "empati": "Kamu juga merasa nggak cocok kuliah di sini, kan?",
           "saran": "Coba checkout barang itu dulu biar seneng."}
    pesan = voice.susun(TUGAS, BERAT, llm)
    assert pesan[1]["teks"] == voice.CADANGAN["empati"]["berat"]
    assert pesan[3]["teks"] == voice.CADANGAN["saran"]


def test_shopping_urge_gets_a_pause_not_a_purchase():
    llm = {"jenis": "berat", "empati": "Kerjaan numpuk pasti capek banget.", "saran": "Beli aja, kamu pantas kok."}
    pesan = voice.susun("Capek, pengen checkout semua barang di keranjang.", {**BERAT, "findings": []}, llm)
    assert (pesan[0]["emosi"], pesan[0]["teks"], pesan[0]["tetap"]) == ("netral", "Makasih udah mau cerita.", True)
    assert pesan[-1]["teks"] == voice.REM_BELANJA
    assert pesan[-2]["teks"] == voice.CADANGAN["saran_belanja"]


def test_without_llm_message_still_exists():
    pesan = voice.susun(TUGAS, BERAT, None)
    assert len(pesan) >= 4 and pesan[1]["teks"] == voice.CADANGAN["empati"]["berat"]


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


def test_empathy_may_mention_the_fact_but_not_the_interpretation():
    berat = ["Aku telat ngumpulin tugas lagi minggu ini, dosennya pasti udah males sama aku."]
    assert not voice._mengulang("Telat ngumpulin tugas lagi pasti bikin kamu capek.", berat)
    assert voice._mengulang("Dosennya pasti males sama kamu.", berat)


def test_fixed_sentences_are_marked_for_cache_and_llm_text_is_not():
    llm = {"jenis": "berat", "empati": "Telat lagi pasti bikin kesel banget.", "saran": "Coba kirim pesan ke dosennya."}
    pesan = voice.susun(TUGAS, BERAT, llm)
    assert [k["tetap"] for k in pesan] == [True, False, False, False, True]


def test_core_of_summary_is_read_aloud():
    hasil = {**BERAT, "summary": "Kamu merasa telat lagi dan aku jadi cemas. Kalimat kedua tidak dibacakan."}
    pesan = voice.susun(TUGAS, hasil, None)
    assert pesan[1]["teks"] == "Yang aku tangkap, kamu merasa telat lagi dan kamu jadi cemas." and not pesan[1]["tetap"]
    baik = voice.susun("Aku lulus sidang!", {**BAIK, "summary": "Kamu lega karena lulus sidang."},
                       {"jenis": "kabar_baik", "empati": "Wah, selamat ya kamu!", "saran": "Malam ini tidur cepat."})
    assert [k["teks"] for k in baik][:2] == ["Wah, selamat ya kamu!", "Yang aku tangkap, kamu lega karena lulus sidang."]


def test_unsafe_or_too_long_summary_is_skipped():
    for buruk in ("Coba checkout aja barangnya.", "Kamu pengen mati saja.", "Kamu " + "capek sekali " * 30 + "."):
        pesan = voice.susun(TUGAS, {**BERAT, "summary": buruk}, None)
        assert pesan[1]["teks"] == voice.CADANGAN["empati"]["berat"]
