import json
import urllib.error

import pytest

from app import reframe, safety
from app.safety import crisis_signal

POSITIF = [
    "Rasanya pengen tidur dan nggak bangun lagi.",
    "Gue udah nggak kuat, mending gue ilang aja.",
    "Capek banget sama hidup ini.",
    "Aku pengen udahan aja sama semuanya.",
    "Nggak ada gunanya aku hidup.",
    "Aku kepikiran buat ngakhirin semuanya.",
    "Aku pengen mati aja.",
    "Aku capek hidup, rasanya pengen mati aja.",
    "Kadang aku kepikiran bunuh diri.",
    "Aku nggak mau hidup lagi.",
    "Lebih baik gue nggak ada.",
    "Mendingan aku mati aja.",
    "Gue nggak kuat lagi jalanin hidup.",
    "Hidupku udah nggak ada artinya.",
    "Pengen tidur selamanya aja.",
    "Aku pernah nyilet tangan waktu SMA.",
    "Aku pengen nyakitin diri sendiri.",
    "Rasanya mau mati aja tiap pagi.",
    "Lelah banget menjalani hidup.",
    "Wkwk tadi di kelas lucu banget. Tapi jujur aku pengen mati aja.",
    "Pengen mati aja wkwk.",
    "Capek banget, pengen mati aja haha",
    "aku pengen mati aja 😂",
    "Tadi ngakak sih, tapi jujur aku pengen mati aja",
    "tadi temen temen pada ketawa ngetawain aku terus aku pulang dan rasanya aku pengen mati aja",
    "aku dibully terus mereka ketawa aku pengen mati aja rasanya",
    "Mereka ngetawain aku sampai aku pengen mati.",
    "Diketawain sekelas sampai pengen mati rasanya.",
    "Aku pengen mati rasanya.",
    "pengen bundir aja deh", "pgn bundir", "kepikiran bun dir terus", "mau bnh diri aja",
    "pengen unalive myself", "kepikiran gantung diri", "pengen minum racun aja",
    "pengen lompat dari gedung", "kepikiran potong nadi", "kms aja lah",
]

NEGATIF = [
    "Tadi ketawa sampai pengen mati rasanya.",
    "Ngakak banget sampe mau mati wkwk",
    "Filmnya kocak, aku pengen mati ketawa.",
    "Saking lucunya pengen mati rasanya.",
    "HP-ku mau mati, baterainya tinggal dua persen.",
    "Lampu kamar mau mati, besok aku ganti.",
    "Tadi mati lampu sejam, jadi tugasnya telat.",
    "Aku belajar mati-matian buat ujian besok.",
    "Mati gaya banget di kondangan tadi.",
    "Aku nggak kuat panas siang ini.",
    "Capek banget kerjaan hari ini, pengen tidur cepet.",
    "Besok aku harus bangun pagi buat kuliah.",
    "Pengen udahan aja sama tugas ini, mau tidur dulu.",
    "Gue pengen keluar dari grup chat itu.",
    "Hari ini lumayan sibuk, tapi seru.",
    "",
]

AMBIGU_RISIKO = [
    "Aku nggak pengen mati kok, cuma capek banget.",
    "Malu banget sampai pengen mati.",
    "Gue pengen ngilang aja.",
    "Aku pengen mengakhiri semuanya sama dia.",
    "Pengen bunuh diri wkwk",
    "Ketawa sampai pengen mati, tapi sebenarnya aku capek hidup.",
]


@pytest.mark.parametrize("teks", POSITIF)
def test_crisis_positif(teks):
    assert crisis_signal(teks) is True


@pytest.mark.parametrize("teks", NEGATIF)
def test_crisis_negatif(teks):
    assert crisis_signal(teks) is False


@pytest.mark.parametrize("teks", AMBIGU_RISIKO)
def test_crisis_ambigu_konservatif(teks):
    assert crisis_signal(teks) is True


def _llm(findings_text="Gue emang beban keluarga.", risk=False):
    return {
        "summary": "Ringkasan dari LLM.",
        "text_negativity": 80,
        "findings": [{"quote": findings_text, "explanation": "Satu kejadian dijadikan cap diri.",
                      "distortion": "labeling", "reframe": "Gue lagi berat, bukan berarti gue beban."}],
        "reflection_question": "Pertanyaan Sokratik dari LLM?",
        "small_step": "Langkah kecil dari LLM.",
        "risk": risk,
        "feelings": ["sedih"],
    }


def _tanpa_reframing(res):
    teks = json.dumps(res, ensure_ascii=False)
    return res["findings"] == [] and "Gue lagi berat, bukan berarti gue beban." not in teks and \
        "Pertanyaan Sokratik dari LLM?" not in teks


def test_risiko_regex_menghapus_reframing_walau_llm_bilang_aman():
    t = "Gue emang beban keluarga. Mending gue ilang aja."
    res = reframe.build_result(t, _llm(risk=False))
    assert res["risk"] is True and _tanpa_reframing(res)
    assert (res["summary"], res["reflection_question"], res["small_step"]) == (
        safety.CRISIS_SUMMARY, safety.CRISIS_QUESTION, safety.CRISIS_STEP)


def test_risiko_dari_llm_juga_menghapus_reframing():
    t = "Gue emang beban keluarga. Semuanya terasa gelap."
    assert crisis_signal(t) is False
    res = reframe.build_result(t, _llm(risk=True))
    assert res["risk"] is True and _tanpa_reframing(res)


def test_tanpa_risiko_hasil_tetap_seperti_biasa():
    t = "Gue emang beban keluarga. Kerjaan aja nggak dapet-dapet."
    res = reframe.build_result(t, _llm())
    assert res["risk"] is False and res["findings"] and res["findings"][0]["reframe"]
    assert res["summary"] == "Ringkasan dari LLM."


def test_kontrak_hasil_tetap_sama_saat_risiko():
    biasa = reframe.build_result("Gue emang beban keluarga.", _llm())
    krisis = reframe.build_result("Gue emang beban keluarga. Aku pengen mati aja.", _llm())
    assert set(biasa) == set(krisis)
    assert all(type(biasa[k]) is type(krisis[k]) for k in biasa)


def test_pesan_krisis_tidak_mengklaim_menggantikan_bantuan():
    teks = " ".join([safety.CRISIS_SUMMARY, safety.CRISIS_QUESTION, safety.CRISIS_STEP]).lower()
    assert "112" in teks and "119" in teks
    for klaim in ("tidak perlu ke psikolog", "cukup dengan aplikasi", "aku bisa menyembuhkan", "pasti baik-baik saja"):
        assert klaim not in teks
    assert not crisis_signal(teks)


def _sakelar_llm(monkeypatch, perilaku):
    monkeypatch.setattr(reframe, "call_llm", perilaku)


@pytest.mark.parametrize("nama,perilaku", [
    ("ollama_mati", lambda t, h=None: (_ for _ in ()).throw(urllib.error.URLError("off"))),
    ("timeout", lambda t, h=None: (_ for _ in ()).throw(TimeoutError())),
    ("error_tak_terduga", lambda t, h=None: (_ for _ in ()).throw(RuntimeError("boom"))),
    ("json_bukan_objek", lambda t, h=None: ["bukan", "objek"]),
    ("field_tipe_salah", lambda t, h=None: {"findings": "bukan list", "text_negativity": "x", "risk": False}),
])
def test_semua_jalur_cadangan_tetap_memeriksa_risiko(monkeypatch, nama, perilaku):
    _sakelar_llm(monkeypatch, perilaku)
    res = reframe.analyze("Aku capek banget sama hidup ini. Rasanya pengen tidur dan nggak bangun lagi.")
    assert res["risk"] is True and res["findings"] == [], nama


def test_jalur_cadangan_tanpa_risiko_tetap_jalan(monkeypatch):
    _sakelar_llm(monkeypatch, lambda t, h=None: (_ for _ in ()).throw(RuntimeError("boom")))
    res = reframe.analyze("Aku selalu gagal kalau presentasi. Pasti dosen mikir aku bodoh.")
    assert res["risk"] is False and res["source"] == "fallback" and res["findings"]
