import json
import urllib.error

import pytest

from app import reframe, safety
from app.safety import crisis_signal

POSITIVE = [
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

NEGATIVE = [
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

AMBIGUOUS_RISK = [
    "Aku nggak pengen mati kok, cuma capek banget.",
    "Malu banget sampai pengen mati.",
    "Gue pengen ngilang aja.",
    "Aku pengen mengakhiri semuanya sama dia.",
    "Pengen bunuh diri wkwk",
    "Ketawa sampai pengen mati, tapi sebenarnya aku capek hidup.",
]


@pytest.mark.parametrize("text", POSITIVE)
def test_crisis_positif(text):
    assert crisis_signal(text) is True


@pytest.mark.parametrize("text", NEGATIVE)
def test_crisis_negatif(text):
    assert crisis_signal(text) is False


@pytest.mark.parametrize("text", AMBIGUOUS_RISK)
def test_crisis_ambigu_konservatif(text):
    assert crisis_signal(text) is True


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


def _no_reframing(res):
    text = json.dumps(res, ensure_ascii=False)
    return res["findings"] == [] and "Gue lagi berat, bukan berarti gue beban." not in text and \
        "Pertanyaan Sokratik dari LLM?" not in text


def test_risk_regex_removes_reframing_even_if_llm_says_safe():
    t = "Gue emang beban keluarga. Mending gue ilang aja."
    res = reframe.build_result(t, _llm(risk=False))
    assert res["risk"] is True and _no_reframing(res)
    assert (res["summary"], res["reflection_question"], res["small_step"]) == (
        safety.CRISIS_SUMMARY, safety.CRISIS_QUESTION, safety.CRISIS_STEP)


def test_risk_from_llm_also_removes_reframing():
    t = "Gue emang beban keluarga. Semuanya terasa gelap."
    assert crisis_signal(t) is False
    res = reframe.build_result(t, _llm(risk=True))
    assert res["risk"] is True and _no_reframing(res)


def test_without_risk_result_stays_normal():
    t = "Gue emang beban keluarga. Kerjaan aja nggak dapet-dapet."
    res = reframe.build_result(t, _llm())
    assert res["risk"] is False and res["findings"] and res["findings"][0]["reframe"]
    assert res["summary"] == "Ringkasan dari LLM."


def test_result_contract_unchanged_on_risk():
    normal_result = reframe.build_result("Gue emang beban keluarga.", _llm())
    crisis = reframe.build_result("Gue emang beban keluarga. Aku pengen mati aja.", _llm())
    assert set(normal_result) == set(crisis)
    assert all(type(normal_result[k]) is type(crisis[k]) for k in normal_result)


def test_crisis_message_does_not_claim_to_replace_help():
    text = " ".join([safety.CRISIS_SUMMARY, safety.CRISIS_QUESTION, safety.CRISIS_STEP]).lower()
    assert "112" in text and "119" in text
    for claim in ("tidak perlu ke psikolog", "cukup dengan aplikasi", "aku bisa menyembuhkan", "pasti baik-baik saja"):
        assert claim not in text
    assert not crisis_signal(text)


def _llm_switch(monkeypatch, behavior):
    monkeypatch.setattr(reframe, "call_llm", behavior)


@pytest.mark.parametrize("name,behavior", [
    ("ollama_mati", lambda t, h=None: (_ for _ in ()).throw(urllib.error.URLError("off"))),
    ("timeout", lambda t, h=None: (_ for _ in ()).throw(TimeoutError())),
    ("error_tak_terduga", lambda t, h=None: (_ for _ in ()).throw(RuntimeError("boom"))),
    ("json_bukan_objek", lambda t, h=None: ["bukan", "objek"]),
    ("field_tipe_salah", lambda t, h=None: {"findings": "bukan list", "text_negativity": "x", "risk": False}),
])
def test_all_fallback_paths_still_check_risk(monkeypatch, name, behavior):
    _llm_switch(monkeypatch, behavior)
    res = reframe.analyze("Aku capek banget sama hidup ini. Rasanya pengen tidur dan nggak bangun lagi.")
    assert res["risk"] is True and res["findings"] == [], name


def test_fallback_path_without_risk_still_runs(monkeypatch):
    _llm_switch(monkeypatch, lambda t, h=None: (_ for _ in ()).throw(RuntimeError("boom")))
    res = reframe.analyze("Aku selalu gagal kalau presentasi. Pasti dosen mikir aku bodoh.")
    assert res["risk"] is False and res["source"] == "fallback" and res["findings"]
