from app import voice

HEAVY = {"summary": "Kamu merasa telat lagi dan aku jadi cemas. Kalimat kedua tidak dibacakan.", "text_negativity": 60,
         "risk": False, "small_step": "Kirim pesan singkat ke dosen. Lalu istirahat.",
         "findings": [{"quote": "Kayaknya aku emang nggak cocok kuliah di sini.",
                       "reframe": "Satu kali telat bukan bukti aku tidak cocok di sini. Ada hal lain yang baik."}]}
BAIK = {"summary": "Kamu lega karena lulus sidang.", "text_negativity": 10, "risk": False,
        "small_step": "Tidur lebih awal malam ini.", "findings": []}
TASK = "Aku telat ngumpulin tugas lagi. Kayaknya aku emang nggak cocok kuliah di sini."


def _text(message):
    return [k["text"] for k in message if k["gist"]]


def test_heavy_story_gives_summary_other_view_and_one_step():
    message = voice.assemble(TASK, HEAVY)
    assert _text(message) == ["Yang aku tangkap, kamu merasa telat lagi dan kamu jadi cemas.",
                            "Tapi satu kali telat bukan bukti kamu tidak cocok di sini.",
                            "Kirim pesan singkat ke dosen."]
    assert [k["emotion"] for k in message if k["gist"]] == ["sedih", "netral", "hangat"]
    assert not any(k["fixed"] for k in message if k["gist"])
    assert all(k["fixed"] for k in message if not k["gist"])


def test_message_is_long_enough_to_feel_heard():
    message = voice.assemble("Tadi aku debat sama dosen soal nilai dan aku beneran kesal, capek banget.", HEAVY)
    everything = " ".join(k["text"] for k in message)
    assert len(message) >= 8 and 350 <= len(everything) <= 900
    assert "kesal" in everything and "capek" in everything and "belajar" in everything
    assert message[0]["text"] in voice.OPEN["berat"] and message[-1]["text"] in voice.CLOSE["berat"]


def test_other_view_with_double_but_is_skipped():
    result = {**HEAVY, "findings": [{"quote": "Aku telat lagi.", "reframe": "Hari ini capek, tapi itu normal."}]}
    assert not any(k["text"].startswith("Tapi") for k in voice.assemble(TASK, result))


def test_denied_feelings_are_not_claimed():
    everything = " ".join(k["text"] for k in voice.assemble("Aku nggak marah kok, cuma cerita soal hari ini.", HEAVY))
    assert "kesal" not in everything and voice.OTHER_TOPIC in everything


def test_heavy_story_is_never_cheerful():
    message = voice.assemble("Akhirnya aku lulus tapi aku emang selalu gagal.", HEAVY)
    assert all(k["emotion"] != "senang" for k in message)


def test_good_news_frame():
    message = voice.assemble("Aku lulus sidang!", BAIK)
    assert [k["emotion"] for k in message if k["gist"]] == ["senang", "netral", "hangat"]
    assert message[-1]["text"] in voice.CLOSE["kabar_baik"]
    assert message[0]["text"] == voice.FALLBACK["empati"]["kabar_baik"] and message[0]["fixed"]


def test_unsafe_or_missing_parts_are_replaced_by_fallbacks():
    bad_frame = {**HEAVY, "summary": "Coba checkout aja barangnya.", "small_step": "Coba checkout barang itu dulu.",
             "findings": []}
    message = voice.assemble(TASK, bad_frame)
    assert _text(message) == [voice.FALLBACK["empati"]["berat"], voice.FALLBACK["suggestion"]]
    for summary in ("Kamu pengen mati saja.", "Kamu " + "capek sekali " * 30 + "."):
        assert _text(voice.assemble(TASK, {**HEAVY, "summary": summary}))[0] == voice.FALLBACK["empati"]["berat"]


def test_shopping_urge_gets_a_pause_not_a_purchase():
    result = {**HEAVY, "small_step": "Beli aja, kamu pantas kok."}
    message = voice.assemble("Capek, pengen checkout semua barang di keranjang.", result)
    assert _text(message)[-1] == voice.FALLBACK["saran_belanja"] and len(_text(message)) == 2


def test_without_llm_message_still_exists():
    empty = {"summary": "", "text_negativity": 60, "risk": False, "small_step": "", "findings": []}
    assert _text(voice.compose(TASK, empty)) == [voice.FALLBACK["empati"]["berat"], voice.FALLBACK["suggestion"]]


def test_never_encourages_impulse_buying():
    assert voice._shopping_urge("Kamu nggak sendirian, coba nge-checkout barang itu dulu, ya.")
    assert voice._shopping_urge("Beli aja, kamu pantas kok.")
    assert not voice._shopping_urge("Keranjangnya bisa nunggu sampai besok kok.")
    assert not voice._shopping_urge("Wajar kok kalau jadi kepikiran belanja, biar sedikit lega.")
    assert not voice._shopping_urge("Jangan checkout dulu, tunggu sampai besok.")


def test_does_not_repeat_the_users_harsh_conclusion():
    heavy = ["Dosennya pasti udah males sama aku.", "Kayaknya aku emang nggak cocok kuliah di sini"]
    assert voice._repeats("Dosennya pasti males, dan kamu juga merasa nggak cocok kuliah di sini.", heavy)
    assert not voice._repeats("Telat sekali bukan berarti kamu nggak cocok kuliah di sini.", heavy)
    assert not voice._repeats("Coba kirim pesan singkat ke dosennya.", heavy)


def test_text_cleanup():
    assert voice._tidy("perasaanmu wajar, waktumu juga") == "Perasaan kamu wajar, waktu kamu juga."
    assert voice._tidy("Kamu bisa ketemu ilmu baru.") == "Kamu bisa ketemu ilmu baru."
    assert voice._tidy("[sedih] Duh… berat banget 😢") == "Duh… berat banget."
    assert voice._fields("Kalau kamu pengen mati, itu wajar.", []) is None
    assert voice._fields("x" * 200, []) is None


def test_display_text():
    assert voice.display_text("pasti nggak enak rasanya~") == "pasti nggak enak rasanya"


def test_shopping_urge_detection():
    assert voice.has_shopping_urge("pengen checkout semua barang di keranjang")
    assert not voice.has_shopping_urge("hari ini kuliah dua kelas")


def test_mentioning_the_fact_is_fine_but_not_the_interpretation():
    heavy = ["Aku telat ngumpulin tugas lagi minggu ini, dosennya pasti udah males sama aku."]
    assert not voice._repeats("Telat ngumpulin tugas lagi pasti bikin kamu capek.", heavy)
    assert voice._repeats("Dosennya pasti males sama kamu.", heavy)
