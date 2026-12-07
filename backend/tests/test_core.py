import io
import json
import subprocess
import wave

import numpy as np
import pytest

from app import audio, distortions, features, llm, reframe, safety, scoring
from app.emotion import EmotionModel, stress_from_probs
from app.sessions import SessionStore

SR = 16_000


def voice_like(seconds=4.0, f0=180.0, vibrato=0.0, seed=0):
    """Sinyal 'mirip suara': harmonik dengan amplitudo bergelombang seperti suku kata."""
    rng = np.random.default_rng(seed)
    t = np.arange(int(seconds * SR)) / SR
    f = f0 * (1 + vibrato * np.sin(2 * np.pi * 5 * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    y = sum(np.sin(k * phase) / k for k in range(1, 8))
    env = 0.5 + 0.5 * np.sin(2 * np.pi * 3 * t) ** 2
    return (0.3 * y * env + 0.005 * rng.normal(size=t.size)).astype(np.float32)


def wav_bytes(y):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
    return buf.getvalue()


# ----------------------------------------------------------------- audio/features
def test_decode_roundtrip_via_ffmpeg():
    y = voice_like(2.0)
    out = audio.decode_bytes(wav_bytes(y))
    assert abs(out.size - y.size) < 50
    assert np.corrcoef(out[: y.size], y[: out.size])[0, 1] > 0.99


def test_decode_webm_opus_like_browser():
    y = voice_like(2.0)
    webm = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", "-c:a", "libopus", "-f", "webm", "pipe:1"],
        input=wav_bytes(y), capture_output=True, check=True).stdout
    out = audio.decode_bytes(webm)
    assert 1.8 < audio.duration(out) < 2.2


def _encode(y, fmt_args):
    return subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "wav", "-i", "pipe:0", *fmt_args, "pipe:1"],
                          input=wav_bytes(y), capture_output=True, check=True).stdout


def test_decode_safari_style_mp4():
    # Safari merekam audio/mp4 (AAC); versi fragmented bisa dibuat lewat pipe
    m4a = _encode(voice_like(3.0), ["-c:a", "aac", "-movflags", "frag_keyframe+empty_moov", "-f", "mp4"])
    assert 2.8 < audio.duration(audio.decode_bytes(m4a)) < 3.2


def test_decode_garbage_raises():
    with pytest.raises(audio.AudioError):
        audio.decode_bytes(b"bukan audio sama sekali")


def test_trim_silence():
    y = np.concatenate([np.zeros(SR), voice_like(1.0), np.zeros(SR)])
    t = audio.trim_silence(y)
    assert 0.9 < t.size / SR < 1.2


def test_feature_vector_shape_and_determinism():
    y = voice_like(3.0)
    a, b = features.extract(y), features.extract(y)
    assert a.shape == (features.N_FEATURES,) == (len(features.FEATURE_NAMES),)
    assert np.allclose(a, b) and np.isfinite(a).all()


def test_pitch_tracker_accuracy():
    for f0 in (110.0, 180.0, 260.0):
        track = features.pitch_track(voice_like(2.0, f0=f0).astype(np.float64))
        v = track[track > 0]
        assert v.size > 0.5 * track.size
        assert abs(np.median(v) - f0) / f0 < 0.05, (f0, np.median(v))


def test_vibrato_raises_pitch_std():
    flat = dict(zip(features.FEATURE_NAMES, features.extract(voice_like(3, vibrato=0.0))))
    shaky = dict(zip(features.FEATURE_NAMES, features.extract(voice_like(3, vibrato=0.15))))
    assert shaky["f0_std"] > flat["f0_std"] * 3


def test_mfcc_matches_scipy_reference_energy():
    # c0 MFCC harus naik jika sinyal lebih keras
    quiet = features.extract(voice_like(2) * 0.1)
    loud = features.extract(voice_like(2))
    assert loud[0] > quiet[0]


def test_segments_cover_audio():
    segs = list(features.segments(np.zeros(SR * 10), seconds=3.0))
    assert segs[0][0] == 0 and len(segs) >= 5
    assert all(s.size == 3 * SR for _, s in segs)
    assert len(list(features.segments(np.zeros(SR * 2)))) == 1


# ----------------------------------------------------------------- emotion
def test_heuristic_emotion_without_model(tmp_path):
    m = EmotionModel(path=tmp_path / "missing.joblib")
    r = m.analyze(voice_like(9.0)).to_dict()
    assert r["source"] == "heuristic"
    assert 0 <= r["stress"] <= 100
    assert abs(sum(r["emotions"].values()) - 1) < 1e-3
    assert len(r["timeline"]) >= 4


def test_stress_weights_order():
    assert stress_from_probs({"fear": 1.0}) > stress_from_probs({"sad": 1.0}) > stress_from_probs({"neutral": 1.0})


# ----------------------------------------------------------------- distortions
TRANSCRIPT = ("Hari ini aku capek banget. Aku selalu gagal di setiap presentasi. "
              "Pasti dosen mikir aku bodoh. Aku emang bodoh dan nggak berguna. "
              "Seharusnya aku bisa lebih baik dari ini. Besok pasti ditolak lagi.")


def test_pattern_detector_finds_expected():
    ids = {f["distortion"] for f in distortions.detect(TRANSCRIPT)}
    assert {"overgeneralization", "labeling", "should_statements", "fortune_telling"} <= ids


def test_pattern_offsets_are_exact():
    for f in distortions.detect(TRANSCRIPT):
        assert TRANSCRIPT[f["start"]: f["end"]] == f["quote"]


def test_mind_reading_beats_labeling_in_same_sentence():
    f = distortions.detect("Pasti dosen mikir aku bodoh.")
    assert f[0]["distortion"] == "mind_reading"


def test_negativity_not_saturated_on_short_text():
    assert 50 < distortions.text_negativity("Hari ini aku capek banget. Aku selalu gagal. Aku bodoh.") <= 95


def test_neutral_text_has_no_findings():
    assert distortions.detect("Tadi aku makan siang sama teman, lalu lanjut mengerjakan tugas.") == []


def test_negativity_understands_negation():
    assert distortions.text_negativity("Semua orang nggak suka sama aku.") > distortions.text_negativity(
        "Semua orang suka sama aku.")
    assert distortions.text_negativity("Aku nggak sedih kok.") < distortions.text_negativity("Aku sedih.")


def test_negativity_ordering():
    assert distortions.text_negativity(TRANSCRIPT) > distortions.text_negativity(
        "Aku senang dan lega, hari ini lancar dan bersyukur sekali.")


# ----------------------------------------------------------------- reframe
def test_anchor_exact_and_fuzzy():
    s, e, txt = reframe.anchor("pasti dosen mikir aku bodoh", TRANSCRIPT)
    assert TRANSCRIPT[s:e].lower() == "pasti dosen mikir aku bodoh"
    s, e, txt = reframe.anchor("aku memang bodoh dan nggak berguna", TRANSCRIPT)  # parafrase kecil
    assert "bodoh" in txt
    assert reframe.anchor("kalimat yang tidak ada sama sekali di sana", TRANSCRIPT) is None


def test_build_result_drops_hallucinated_quotes_and_bad_ids():
    llm = {
        "summary": "Kamu sedang lelah.",
        "text_negativity": 80,
        "findings": [
            {"quote": "Aku selalu gagal di setiap presentasi.", "distortion": "overgeneralization",
             "explanation": "x", "reframe": "Aku pernah presentasi dengan baik."},
            {"quote": "Kalimat karangan LLM", "distortion": "labeling", "explanation": "x", "reframe": "y"},
            {"quote": "Besok pasti ditolak lagi.", "distortion": "tidak_ada", "explanation": "x", "reframe": "y"},
        ],
        "reflection_question": "Apa buktinya?",
        "small_step": "Jalan kaki 10 menit.",
        "risk": False,
    }
    r = reframe.build_result(TRANSCRIPT, llm)
    assert r["source"] == "llm"
    quotes = [f["quote"] for f in r["findings"]]
    assert "Kalimat karangan LLM" not in quotes
    assert r["findings"][0]["name"] and r["findings"][0]["question"]
    assert any(f["source"] == "llm" for f in r["findings"])
    assert len(r["findings"]) <= reframe.MAX_FINDINGS
    starts = [f["start"] for f in r["findings"]]
    assert starts == sorted(starts)


def test_build_result_fallback_without_llm():
    r = reframe.build_result(TRANSCRIPT, None)
    assert r["source"] == "fallback" and r["findings"] and r["small_step"]


def test_analyze_survives_ollama_down(monkeypatch):
    import urllib.error

    def down(*a, **k):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(llm, "post_ollama", down)
    r = reframe.analyze(TRANSCRIPT)
    assert r["source"] == "fallback"


def test_parse_json_with_code_fence():
    assert reframe.parse_json('```json\n{"a": 1}\n```') == {"a": 1}


def test_schema_is_valid_json():
    json.dumps(reframe.SCHEMA)
    assert set(reframe.SCHEMA["properties"]["findings"]["items"]["properties"]["distortion"]["enum"]) == set(
        distortions.BY_ID)


# ----------------------------------------------------------------- safety/scoring/session
def test_crisis_signal():
    assert safety.crisis_signal("kadang aku pengen mati aja")
    assert safety.crisis_signal("Aku nggak mau hidup lagi")
    assert not safety.crisis_signal("tugasnya bikin aku mati gaya, tapi aman kok")


def test_mirror_kinds():
    assert scoring.mirror(80, 30)["kind"] == "voice_higher"
    assert scoring.mirror(20, 70)["kind"] == "words_higher"
    assert scoring.mirror(75, 70)["kind"] == "aligned_high"
    assert scoring.mirror(20, 25)["kind"] == "aligned_low"


def test_final_score_follows_proposal_formula():
    assert scoring.final_score(50, 80) == 0.2 * 50 + 0.8 * 80
    m = scoring.mirror(30, 90)
    assert m["final"] == 78.0 and m["final_level"] == "tinggi"
    assert m["weights"] == {"voice": 0.2, "text": 0.8}


def test_feelings_only_come_from_the_list():
    llm = {**reframe.EXAMPLE_OUTPUT, "feelings": ["kecewa", "galau", "kecewa", "cemas"]}
    assert reframe.build_result(reframe.EXAMPLE_TRANSCRIPT, llm)["feelings"] == ["kecewa", "cemas"]
    assert reframe.build_result(reframe.EXAMPLE_TRANSCRIPT, None)["feelings"] == []
    assert "feelings" in reframe.SCHEMA["required"] and "spend_shield" not in reframe.SCHEMA["properties"]


def test_topics_must_be_written_in_the_story_and_are_normalised():
    teks = "Temen kosku berisik lagi tadi malam. Aku jadi telat ngerjain tugas kelompok. Dosennya juga galak."
    t = reframe.topics(["temen kosku", "tugas kelompok", "pacar", "dosennya", "aku"], teks)
    assert t == ["temen kos", "tugas kelompok"]  # "pacar" tidak disebut: karangan model dibuang; maksimal dua
    teks2 = "Tadi malam aku capek. Dosennya galak."
    assert reframe.topics(["malam", "capek", "Dosennya"], teks2) == ["dosen"]  # kata waktu & perasaan bukan topik
    assert reframe.topics(["berisik"], "Teman kosanku berisik.") == ["temen kos", "berisik"]  # orang didahulukan
    assert reframe.topics(["dosen", "skripsi"], "Dosen pembimbingku nolak skripsiku.") == ["dosen pembimbing", "skripsi"]
    assert reframe.topics(["kerja kelompok yang bikin pusing"], teks2) == ["dosen"] and reframe.topics("x", "Aku bosen.") == []
    assert reframe.topics(["teman kos"], "Kosanku bocor.") == []  # harus tertulis persis, bukan mirip
    llm = {**reframe.EXAMPLE_OUTPUT}
    assert reframe.build_result(reframe.EXAMPLE_TRANSCRIPT, llm)["topics"] == ["dosen", "tugas"]
    assert reframe.build_result(reframe.EXAMPLE_TRANSCRIPT, None)["topics"] == ["dosen"]  # Ollama mati: orangnya saja
    krisis = reframe.build_result("Aku pengen mati aja gara-gara dosen.", {**llm, "topics": ["dosen"], "risk": True})
    assert krisis["topics"] == []


def test_session_store_ttl_and_wipe(monkeypatch):
    import app.sessions as S
    st = SessionStore(ttl=10, max_sessions=2)
    a = st.create(); a.transcript = {"text": "rahasia"}
    assert st.get(a.id) is a
    assert st.delete(a.id) and a.transcript is None and st.get(a.id) is None
    b = st.create()
    now = S.time.time()
    monkeypatch.setattr(S.time, "time", lambda: now + 11)
    assert st.get(b.id) is None


def test_session_store_evicts_oldest():
    st = SessionStore(ttl=100, max_sessions=2)
    a, b, c = st.create(), st.create(), st.create()
    assert len(st) == 2 and st.get(a.id) is None and st.get(c.id) is c


def test_fewshot_examples_are_consistent():
    for text, ex in reframe.FEWSHOT:
        for f in ex["findings"]:
            assert f["quote"] in text
            assert f["distortion"] in distortions.BY_ID
            assert len(f["reframe"]) >= 15 and len(f["explanation"]) >= 10
        assert set(ex) == set(reframe.SCHEMA["required"])


def test_hints_are_sent_once_per_sentence():
    msg = reframe.build_user_message("Pasti dosen mikir aku bodoh.", distortions.detect("Pasti dosen mikir aku bodoh."))
    assert msg.count("kata pemicu") == 1 and "mind_reading" in msg


def test_reframe_pronoun_follows_user():
    assert reframe.user_pronoun("Gue capek. Gue emang beban.") == "gue"
    assert reframe.user_pronoun("Aku capek banget hari ini.") == "aku"
    assert reframe.match_pronoun("Saya masih belajar, dan gue bisa.", "aku") == "Aku masih belajar, dan aku bisa."
    assert reframe.match_pronoun("Aku lolos seleksi.", "gue") == "Gue lolos seleksi."
    assert reframe.match_pronoun("Ilmu sayap itu nyata.", "aku") == "Ilmu sayap itu nyata."  # bukan kata utuh


def test_anchor_splits_merged_quote():
    t = "Temen-temen grup diem aja pas aku cerita. Mereka pasti nganggep ceritaku nggak penting."
    s, e, txt = reframe.anchor("Teman-teman grup diem aja pas aku cerita. Mereka pasti nganggep ceritaku nggak penting.", t)
    assert txt.startswith("Mereka pasti nganggep")


def test_anchor_never_highlights_two_sentences():
    t = "Gue capek banget sama kerjaan. Tiap stres gue pasti belanja online terus."
    s, e, txt = reframe.anchor(t, t)  # kutipan persis tapi berisi dua kalimat
    assert txt == "Tiap stres gue pasti belanja online terus."


def test_light_text_findings_are_ignored():
    text = "Aku selalu sarapan sebelum kuliah. Pagi ini makan nasi uduk."
    flagged = {"quote": "Aku selalu sarapan sebelum kuliah.", "distortion": "overgeneralization",
               "explanation": "Kata selalu.", "reframe": "Aku tidak selalu sarapan."}
    base = {"summary": "s", "findings": [flagged], "reflection_question": "q", "small_step": "x", "risk": False}
    assert reframe.build_result(text, {**base, "text_negativity": 20})["findings"] == []
    assert reframe.build_result(text, {**base, "text_negativity": 60})["findings"]


def test_pattern_hint_rejected_by_llm_is_not_added_back():
    text = "Aku selalu sarapan sebelum kuliah. Pagi ini makan nasi uduk."
    assert distortions.detect(text)  # pola "selalu" memang terpicu
    llm = {"summary": "Pagimu tenang.", "text_negativity": 10, "findings": [],
           "reflection_question": "Apa yang kamu syukuri?", "small_step": "Minum air.", "risk": False}
    assert reframe.build_result(text, llm)["findings"] == []
    assert reframe.build_result(text, None)["findings"]  # tanpa LLM, detektor pola tetap jalan


def test_llm_payload_contains_example_and_hints(monkeypatch):
    sent = {}

    def fake_post(path, payload, timeout):
        sent.update(payload)
        return {"message": {"content": json.dumps(reframe.EXAMPLE_OUTPUT)}}

    monkeypatch.setattr(llm, "post_ollama", fake_post)
    reframe.analyze("Aku selalu gagal kalau presentasi.")
    roles = [m["role"] for m in sent["messages"]]
    assert roles == ["system"] + ["user", "assistant"] * len(reframe.FEWSHOT) + ["user"]
    assert "<petunjuk>" in sent["messages"][-1]["content"]
    assert sent["options"]["num_ctx"] >= 3072


def test_card_never_mentions_people_the_user_did_not_talk_about():
    """6 Des: cerita soal ide lomba, kartu malah bicara soal dosen (disalin dari contoh prompt)."""
    cerita = ("Aku bingung banget. NUVO itu tuh apakah bisa untuk ideasi ide untuk lomba? "
              "Cuman, temanya itu finansial, menurut lu ada idenya nggak? Aku takut ideku jelek semua.")
    llm = {
        "summary": "Kamu bingung soal ide lomba.", "text_negativity": 60, "feelings": ["bingung"], "topics": ["lomba"],
        "findings": [
            {"quote": "Cuman, temanya itu finansial, menurut lu ada idenya nggak?", "distortion": "fortune_telling",
             "explanation": "Kamu meramalkan bahwa dosen pasti punya ide.", "reframe": "Aku belum tahu."},
            {"quote": "Aku takut ideku jelek semua.", "distortion": "mind_reading",
             "explanation": "Kamu menebak isi pikiran dosen.", "reframe": "Aku belum tahu apa yang dosen pikirkan."},
            {"quote": "Aku takut ideku jelek semua.", "distortion": "fortune_telling",
             "explanation": "Kamu meramalkan semua idemu jelek sebelum dicoba.",
             "reframe": "Aku belum mencoba satu pun ide, jadi belum tahu hasilnya."},
        ],
        "reflection_question": "Apa yang dosen harapkan darimu?",
        "small_step": "Tanyakan ke dosen pembimbing soal ide lomba.",
        "risk": False,
    }
    r = reframe.build_result(cerita, llm)
    teks = " ".join([r["summary"], r["reflection_question"], r["small_step"]]
                    + [f["explanation"] + f["reframe"] for f in r["findings"]])
    assert "dosen" not in teks.lower()
    assert [f["quote"] for f in r["findings"]] == ["Aku takut ideku jelek semua."]  # pertanyaan bukan distorsi
    assert r["reflection_question"] == reframe.PERTANYAAN_UMUM and r["small_step"] == reframe.LANGKAH_UMUM
    assert r["summary"] == "Kamu bingung soal ide lomba."
    # yang memang disebut di cerita tetap boleh, dan ajakan umum menghubungi teman tetap boleh di langkah kecil
    assert not reframe.orang_karangan("Coba tanya dosenmu.", "Dosenku galak banget.")
    assert not reframe.orang_karangan("Kabari temanmu sebentar.", cerita, reframe._ORANG_UMUM)
    assert reframe.orang_karangan("Kabari temanmu sebentar.", cerita)


def test_outside_curhat_detector_is_careful():
    from app.luar_curhat import bukan_curhat
    for t in ("eh kamu bisa membuat landing page untuk ku?", "apa itu inflasi?", "gimana cara masak nasi goreng?",
              "buatin caption instagram", "tolong jelasin rumus pythagoras", "rekomendasi film dong",
              # 6 Des: lolos jadi kartu sebelum aturannya dibalik
              "cara makan bubur gmna", "cara nyuci pakaian gimana?", "cara makan bubur gmna cara nyuci pakaian gimana?",
              "ibukota australia apa", "berapa harga iphone sekarang", "bikin puisi tentang laut",
              "siapa presiden pertama indonesia", "jam berapa sekarang", "ceritain dongeng dong"):
        assert bukan_curhat(t), t
    for t in ("aku capek banget ngerjain landing page, klien marah terus", "tugasku numpuk, aku takut nggak lulus",
              "skripsiku ditolak lagi sama dosen", "aku pengen mati aja, bisa bantu bikin surat?",
              "pengen bundir aja deh", "gimana cara bundir", "cara gantung diri",
              "kamu bisa dengerin aku nggak?", "menurutmu aku harus gimana sama pacarku?",
              "kerjaanku numpuk banget minggu ini", "gue baru diputusin pacar", "mama marahin aku terus soal nilai",
              "hari ini aku nggak tau harus mulai dari mana", "aku nggak tahu cara ngomong ke ortu soal kuliah",
              # curhat berbentuk pertanyaan soal diri/hidup: jangan dikira permintaan how-to
              "gimana caranya aku hadapi dosen yang galak", "aku bingung cara mikirin masa depan sama pacarku",
              "kenapa ya kerjaanku selalu cara gitu bikin aku down", "gimana cara aku jelasin ke ortu soal kuliah"):
        assert not bukan_curhat(t), t


def test_perintah_tutup_obrolan_dikenali():
    from app import sahut
    for u in ("udahan", "stop", "aku udahan", "oke stop", "udahan ya", "yaudah stop dulu",
              "udah lega", "udahan dulu", "aku plong", "selesai", "sekian dulu"):
        assert sahut.aturan(u) == "selesai", u
    # jangan tutup kalau justru menolak, atau "stop" cuma bagian cerita
    for u in ("jangan udahan dulu", "aku belum mau udahan", "nggak usah stop",
              "aku bilang stop ke dia", "ceritanya dia tiba-tiba stop kerja"):
        assert sahut.aturan(u) != "selesai", u


def test_sapaan_dikenali_walau_ada_filler():
    from app import sahut
    for u in ("halo", "oh halo", "eh halo", "ya halo", "eh hai", "hmm halo", "selamat pagi", "halo nuvo"):
        assert sahut.aturan(u) == "sapa", u
    # tetap cerita, bukan sapaan
    for u in ("oh iya aku capek", "ya aku bingung banget", "eh tadi aku jatuh"):
        assert sahut.aturan(u) != "sapa", u
