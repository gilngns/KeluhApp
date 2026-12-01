"""Perkiraan emosi pengguna (kata + suara). Hasilnya perkiraan: harus jujur soal ketidakpastian."""
from app import affect


def test_text_cues_per_class():
    assert affect.perkirakan("Aku seneng banget, akhirnya lulus juga!")["label"] == "senang"
    assert affect.perkirakan("Aku kesel banget sama dia, nyebelin parah.")["label"] == "marah"
    assert affect.perkirakan("Aku takut banget besok sidang, deg-degan terus.")["label"] == "cemas"
    assert affect.perkirakan("Aku sedih, rasanya kesepian banget.")["label"] == "sedih"


def test_negation_flips_positive_words():
    out = affect.perkirakan("Aku nggak senang sama sekali hari ini.")
    assert out["label"] != "senang"


def test_voice_alone_is_not_trusted():
    out = affect.perkirakan("Tadi aku makan siang di kantin.", {"emotions": {"angry": 0.8, "neutral": 0.2}})
    assert not (out["label"] == "marah" and out["pasti"])


def test_voice_supports_but_does_not_overturn_words():
    vok = {"emotions": {"sad": 0.7, "neutral": 0.3}}
    assert affect.perkirakan("Lega banget akhirnya diterima kerja!", vok)["label"] == "senang"


def test_heavy_reframe_suppresses_happy():
    out = affect.perkirakan("Akhirnya selesai, tapi aku merasa gagal.", None,
                            {"text_negativity": 70, "findings": [{"quote": "aku merasa gagal"}]})
    assert out["label"] != "senang"


def test_no_signal_means_uncertain_neutral():
    out = affect.perkirakan("", None)
    assert out["label"] == "netral" and out["kata"] is None and out["suara"] is None


def test_voice_alone_never_makes_it_certain():
    out = affect.perkirakan("Hari ini aku ke kampus terus pulang.", {"emotions": {"sad": 0.95, "neutral": 0.05}})
    assert out["pasti"] is False
