"""Uji alur API lengkap. Whisper & Ollama di-mock agar bisa jalan di CI tanpa model besar."""
import urllib.error
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app import llm, main, reframe, voice  # noqa: E402
from test_core import voice_like, wav_bytes  # noqa: E402
from test_consent import new_session  # noqa: E402


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "_warmup", lambda: None)
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Aku selalu gagal. Pasti dosen mikir aku bodoh.", "language": "id",
        "segments": [{"start": 0.5, "end": 2.0, "text": "Aku selalu gagal."}]})

    def down(*a, **k):
        raise urllib.error.URLError("off")

    monkeypatch.setattr(llm, "post_ollama", down)
    with TestClient(main.app) as c:
        yield c


def test_times_are_relative_to_original_recording(client):
    import numpy as np

    sr = 16_000
    y = np.concatenate([np.zeros(2 * sr, np.float32), voice_like(5)])  # diam 2 dtk dulu, lalu bicara
    sid = new_session(client)
    body = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(y), "audio/wav")}).json()
    v = body["vocal"]
    assert 1.8 <= v["offset"] <= 2.1 and abs(v["recorded"] - 7.0) < 0.1
    assert v["offset"] + v["duration"] <= v["recorded"] + 0.05 and v["window"] == 3.0
    assert body["transcript"]["segments"][0]["start"] == round(0.5 + v["offset"], 2)


def test_full_flow(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0 <= body["vocal"]["stress"] <= 100 and body["transcript"]["text"]

    r = client.post(f"/api/sessions/{sid}/reframe")
    assert r.status_code == 200
    out = r.json()
    assert out["reframe"]["source"] == "fallback" and out["reframe"]["findings"]
    assert out["mirror"]["kind"]
    m = out["mirror"]
    assert abs(m["final"] - (0.2 * m["vocal"] + 0.8 * m["text"])) < 0.2
    assert "shield" not in m

    got = client.get(f"/api/sessions/{sid}")
    assert got.json()["reframe"] is not None
    assert got.headers["cache-control"] == "no-store"  # data sesi tidak boleh di-cache (PWA/proxy)
    assert client.delete(f"/api/sessions/{sid}").json()["deleted"] is True
    assert client.get(f"/api/sessions/{sid}").status_code == 404


def test_rejects_short_and_garbage(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(1)), "audio/wav")})
    assert r.status_code == 422
    r = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.webm", b"xx", "audio/webm")})
    assert r.status_code == 400


def test_reframe_requires_analysis(client):
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 409


def test_unknown_session(client):
    assert client.post("/api/sessions/nope/reframe").status_code == 404


def test_about(client):
    a = client.get("/api/about").json()
    assert a["features"]["count"] > 50 and len(a["distortions"]) == 10


def _analyze(client) -> str:
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", wav_bytes(voice_like(6)), "audio/wav")})
    return sid


def _wait_voice(client, sid: str, until=("ready", "text_only", "failed", "off")) -> dict:
    import time

    for _ in range(100):
        v = client.get(f"/api/sessions/{sid}/voice").json()
        if v["status"] in until:
            return v
        time.sleep(0.02)
    raise AssertionError(f"status pesan suara macet di {v['status']}")


def _wav(n: int) -> bytes:
    import io
    import wave

    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(b"\x01\x00" * n)
    return buf.getvalue()


def test_voice_message_text_and_audio_arrive_together_and_are_wiped(client, monkeypatch):
    import wave
    import io

    kalimat = [{"emosi": "sedih", "teks": "Aku ikut sedih dengernya.", "tetap": True},
               {"emosi": "hangat", "teks": "Aku di sini~", "tetap": False}]
    monkeypatch.setattr(voice, "compose", lambda transcript, result: kalimat)
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    spoken = []
    monkeypatch.setattr(voice, "tts_speak", lambda k: spoken.append(k) or _wav(100))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "ready" and v["ready"] == v["total"] == 2
    assert [s["text"] for s in v["sentences"]] == ["Aku ikut sedih dengernya.", "Aku di sini"]  # "~" tidak tampil
    assert [k["tetap"] for k in spoken] == [True, False]  # hanya kalimat baku boleh di-cache layanan suara
    audio = client.get(f"/api/sessions/{sid}/voice/audio")
    assert audio.headers["content-type"] == "audio/wav" and audio.headers["cache-control"] == "no-store"
    with wave.open(io.BytesIO(audio.content)) as w:
        assert w.getnframes() == 200  # dua kalimat jadi satu audio utuh
    client.delete(f"/api/sessions/{sid}")
    assert client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404


def test_voice_text_comes_first_and_audio_follows(client, monkeypatch):
    import threading

    gate = threading.Event()
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emosi": "netral", "teks": "Makasih udah cerita."},
                                                        {"emosi": "hangat", "teks": "Aku di sini."}])
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    monkeypatch.setattr(voice, "tts_speak", lambda k: gate.wait(5) and _wav(10))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid, until=("speaking",))
    assert len(v["sentences"]) == 2 and client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404
    gate.set()
    assert _wait_voice(client, sid)["status"] == "ready"


def test_voice_falls_back_to_text_when_tts_is_down(client, monkeypatch):
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emosi": "netral", "teks": "Makasih udah cerita."},
                                                        {"emosi": "hangat", "teks": "Aku di sini."}])
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "text_only" and len(v["sentences"]) == 2 and v["ready"] == 0


def test_no_voice_message_on_crisis(client, monkeypatch):
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Aku capek hidup, rasanya pengen mati aja.", "language": "id", "segments": []})
    called = []
    monkeypatch.setattr(voice, "compose", lambda t, r: called.append(1) or [])
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off" and not called


def test_crisis_reframe_has_no_reframing_cards(client, monkeypatch):
    # Ungkapan tidak langsung (bukan "pengen mati") + Ollama mati: risiko tetap terdeteksi di /analyze dan /reframe,
    # dan respons /reframe tidak membawa kartu reframing apa pun untuk ditampilkan atau dibacakan.
    monkeypatch.setattr(main.transcriber, "transcribe", lambda y: {
        "text": "Gue emang beban keluarga. Gue udah nggak kuat, mending gue ilang aja.", "language": "id", "segments": []})
    sid = new_session(client)
    from test_core import voice_like, wav_bytes as _wav_bytes  # noqa: PLC0415
    a = client.post(f"/api/sessions/{sid}/analyze", files={"audio": ("a.wav", _wav_bytes(voice_like(5)), "audio/wav")}).json()
    assert a["crisis"] is True and a["support"]
    out = client.post(f"/api/sessions/{sid}/reframe").json()
    assert out["crisis"] is True and out["support"] and out["reframe"]["risk"] is True
    assert out["reframe"]["findings"] == []
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off"


def test_voice_message_survives_without_llm_and_tts(client):
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "text_only" and len(v["sentences"]) >= 2  # kalimat cadangan, tampil sebagai teks


def test_text_only_flow(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku emang selalu gagal, nggak ada gunanya nyoba."})
    assert r.status_code == 200 and r.json()["vocal"] is None and r.json()["transcript"]["text"]
    out = client.post(f"/api/sessions/{sid}/reframe").json()
    m = out["mirror"]
    assert m["kind"] == "text_only" and m["vocal"] is None and m["final"] == m["text"]


def test_typed_story_never_makes_a_voice_message(client, monkeypatch):
    """Orang yang mengetik biasanya sedang tidak bisa bersuara: tidak ada pesan suara, kredit ElevenLabs tidak terpakai."""
    called = []
    monkeypatch.setattr(voice, "compose", lambda t, r: called.append(1) or [])
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek banget sama kerjaan, bos marah terus tiap hari."})
    client.post(f"/api/sessions/{sid}/reframe")
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off" and not called


def test_text_needs_consent_and_content(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "halo"}).status_code == 403
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "... "}).status_code == 422
    assert client.post(f"/api/sessions/{sid}/text", json={"text": "a" * 4001}).status_code == 422


def test_text_crisis_gets_support(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek hidup, rasanya pengen mati aja."}).json()
    assert r["crisis"] is True and r["support"]


def _sahut(client, sid):
    return client.post(f"/api/sessions/{sid}/sahut", files={"audio": ("a.wav", wav_bytes(voice_like(3)), "audio/wav")})


def _ucapan(monkeypatch, teks):
    monkeypatch.setattr(main.sahut.penyalin, "transcribe", lambda y, *a: {"text": teks, "segments": []})


def _model(monkeypatch, *jawaban):
    """Model obrolan tiruan: menjawab berurutan; yang diterimanya dicatat."""
    antre, dikirim = list(jawaban), []

    def post(path, payload, timeout):
        dikirim.append(payload)
        return {"message": {"content": antre.pop(0) if len(antre) > 1 else antre[0]}}
    monkeypatch.setattr(llm, "post_ollama", post)
    return dikirim


def test_nuvo_answers_freely_and_remembers_the_conversation(client, monkeypatch):
    dikirim = _model(monkeypatch, "Nuvo: Waduh, **di depan kelas**? 😢 Pasti nyesek ya")
    sid = new_session(client)
    _ucapan(monkeypatch, "Halo Nuvo")
    sapa = _sahut(client, sid).json()
    assert sapa["clips"] == ["hai"] and not dikirim  # sapaan: rekaman, tanpa model dan tanpa kredit
    _ucapan(monkeypatch, "Dosenku marah di depan kelas.")
    r = _sahut(client, sid).json()
    assert r["text"] == "Waduh, di depan kelas? Pasti nyesek ya." and r["clips"] == [] and r["voice"] is False
    assert dikirim[-1]["model"] == main.settings.chat_model
    assert [p["content"] for p in dikirim[-1]["messages"][1:]] == ["Halo Nuvo", sapa["text"],
                                                                   "Dosenku marah di depan kelas."]
    assert [g[0] for g in main.store.get(sid).giliran] == ["Dosenku marah di depan kelas."]  # sapaan bukan cerita


@pytest.mark.parametrize("ucapan, klip", [("Hai.", "hai"), ("Nuvo?", "panggil"), ("Halo, apakah aku boleh cerita?", "boleh")])
def test_greetings_play_a_recording_and_cost_nothing(client, monkeypatch, ucapan, klip):
    _ucapan(monkeypatch, ucapan)
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: pytest.fail("model tidak perlu dipanggil"))
    monkeypatch.setattr(main.sahut, "suara", lambda *a: pytest.fail("kredit suara tidak boleh terpakai"))
    r = _sahut(client, new_session(client)).json()
    assert r["clips"] == [klip] and r["text"] and r["voice"] is False


def test_nuvo_follows_the_way_the_user_talks(client, monkeypatch):
    dikirim = _model(monkeypatch, "Oke.")
    sid = new_session(client)
    _ucapan(monkeypatch, "Aku lagi bingung.")
    _sahut(client, sid)
    assert 'panggil dia "kamu"' in dikirim[-1]["messages"][0]["content"]
    for ucapan in ("Gue kesel sama dosen.", "Padahal udah begadang."):  # sekali pakai gue, seterusnya ikut
        _ucapan(monkeypatch, ucapan)
        _sahut(client, sid)
        assert 'panggil dia "lo"' in dikirim[-1]["messages"][0]["content"]


def _bunyi(detik):
    return b"\x10\x27" * int(24_000 * detik)  # sampel keras (10000)


def _hening(detik):
    return bytes(int(24_000 * detik) * 2)


def test_free_answer_is_streamed_once_by_elevenlabs_with_only_its_text(client, monkeypatch):
    _model(monkeypatch, "Wah, selamat ya!")
    dikirim = []
    monkeypatch.setattr(main.sahut.voice, "tts_ready", lambda: True)

    def alir(body, timeout):
        dikirim.append(body)
        yield _bunyi(0.5)
    monkeypatch.setattr(main.sahut.voice, "alirkan_audio", alir)
    _ucapan(monkeypatch, "Aku keterima magang!")
    sid = new_session(client)
    r = _sahut(client, sid).json()
    assert r["text"] == "Wah, selamat ya!" and r["voice"] is True and not dikirim  # teks tidak menunggu suara
    s = client.get(f"/api/sessions/{sid}/sahut/suara")
    assert s.status_code == 200 and s.content.startswith(_bunyi(0.5))
    assert dikirim[0]["text"] == "[happily] Wah, selamat ya! [pause]" and "magang" not in str(dikirim)
    assert client.get(f"/api/sessions/{sid}/sahut/suara").status_code == 404 and len(dikirim) == 1  # kredit tidak terulang


def test_failed_voice_is_reported_so_the_browser_can_fall_back(client, monkeypatch):
    _model(monkeypatch, "Wah, selamat ya!")
    monkeypatch.setattr(main.sahut.voice, "tts_ready", lambda: True)

    def mati(body, timeout):
        raise OSError("kuota habis")
        yield b""
    monkeypatch.setattr(main.sahut.voice, "alirkan_audio", mati)
    _ucapan(monkeypatch, "Aku keterima magang!")
    sid = new_session(client)
    assert _sahut(client, sid).json()["voice"] is True
    assert client.get(f"/api/sessions/{sid}/sahut/suara").status_code == 502


@pytest.mark.parametrize("ukuran", [777, 4096, 100_000])
def test_streamed_voice_keeps_pauses_but_drops_the_long_silent_tail(ukuran):
    asli = _bunyi(0.4) + _hening(0.8) + _bunyi(0.4) + _hening(2.0)
    potongan = (asli[i:i + ukuran] for i in range(0, len(asli), ukuran))  # ukuran ganjil memotong sampel di tengah
    hasil = b"".join(main.sahut._pangkas_ekor(potongan))
    assert hasil == _bunyi(0.4) + _hening(0.8) + _bunyi(0.4) + _hening(0.35)


def _cicil(client, sid, balas=False):
    return client.post(f"/api/sessions/{sid}/sahut/cicil" + ("?balas=true" if balas else ""),
                       files={"audio": ("a.wav", wav_bytes(voice_like(3)), "audio/wav")})


def test_speech_is_transcribed_early_and_the_prepared_answer_counts_only_when_taken(client, monkeypatch):
    dikirim = _model(monkeypatch, "Waduh, kok bisa?")
    monkeypatch.setattr(main.sahut, "detik_diam", lambda y: 0.0)
    sid = new_session(client)
    disalin = []
    monkeypatch.setattr(main.sahut.penyalin, "transcribe", lambda y, *a: disalin.append(1) or {"text": "Dosenku marah", "segments": []})
    # masih bicara: cukup diukur diamnya, tidak disalin (hemat GPU dan jatah Groq)
    assert _cicil(client, sid).json() == {"user": "", "draf": None, "diam": 0.0} and not dikirim and not disalin
    lama = _cicil(client, sid, balas=True).json()["draf"]
    s = main.store.get(sid)
    assert not s.giliran and not s.obrolan  # belum tentu selesai bicara
    _ucapan(monkeypatch, "Dosenku marah di depan kelas.")
    baru = _cicil(client, sid, balas=True).json()["draf"]
    assert client.post(f"/api/sessions/{sid}/sahut/pakai?draf={lama}").status_code == 409
    r = client.post(f"/api/sessions/{sid}/sahut/pakai?draf={baru}").json()
    assert r["user"] == "Dosenku marah di depan kelas." and r["text"] == "Waduh, kok bisa?"
    assert len(s.giliran) == 1 and s.obrolan == [(r["user"], r["text"])]
    assert client.post(f"/api/sessions/{sid}/sahut/pakai?draf={baru}").status_code == 409  # sekali pakai


def test_the_server_notices_silence_and_keeps_the_draft_while_the_words_stay_the_same(client, monkeypatch):
    dikirim = _model(monkeypatch, "Waduh, kok bisa?")
    monkeypatch.setattr(main.sahut, "detik_diam", lambda y: 1.9)  # browser mengira masih bicara (bising)
    sid = new_session(client)
    _ucapan(monkeypatch, "Dosenku marah.")
    satu, dua = _cicil(client, sid).json(), _cicil(client, sid).json()
    assert satu["diam"] == 1.9 and satu["draf"] and dua["draf"] == satu["draf"]
    assert client.post(f"/api/sessions/{sid}/sahut/pakai?draf={dua['draf']}").json()["text"] == "Waduh, kok bisa?"
    assert len(dikirim) == 1


def test_nuvo_asks_about_the_last_story_once_when_the_device_sends_it(client, monkeypatch):
    dikirim = _model(monkeypatch, "Wah, syukurlah.")
    sid = new_session(client)
    ingat = client.post(f"/api/sessions/{sid}/ingat", json={"text": "Kamu cemas soal presentasi besok.", "kapan": "kemarin"})
    assert ingat.json() == {"ok": True}
    _ucapan(monkeypatch, "Hai Nuvo.")
    r = _sahut(client, sid).json()  # sapaan biasanya rekaman; kali ini kalimat tetap yang menanyakan kabarnya
    assert r["text"] == "Hai, ketemu lagi! Kemarin kamu cemas soal presentasi besok. Sekarang gimana rasanya?"
    assert r["clips"] == [] and not dikirim
    _ucapan(monkeypatch, "Hai lagi.")
    assert _sahut(client, sid).json()["clips"]  # sekali saja; sesudahnya sapaan kembali ke rekaman


def test_a_story_first_is_followed_instead_of_the_old_one(client, monkeypatch):
    _model(monkeypatch, "Kenapa sama dosen kamu?")
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/ingat", json={"text": "Kamu cemas soal presentasi.", "kapan": "kemarin"})
    _ucapan(monkeypatch, "Dosenku galak banget tadi di kelas.")
    assert _sahut(client, sid).json()["text"] == "Kenapa sama dosen kamu?"
    _ucapan(monkeypatch, "Halo.")
    assert "presentasi" not in _sahut(client, sid).json()["text"]


def test_memory_needs_consent_and_a_known_time(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/ingat", json={"text": "x", "kapan": "kemarin"}).status_code == 403
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/ingat", json={"text": "x", "kapan": "tahun lalu"}).status_code == 422


def test_early_speech_needs_consent_too(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert _cicil(client, sid, balas=True).status_code == 403


def test_a_heavy_story_is_never_read_cheerfully():
    naskah = main.sahut.naskah
    assert naskah("Pantesan kamu capek.", "Aku lulus tapi capek banget.").startswith("[softly]")
    assert naskah("Hai juga!", "Halo.").startswith("[warmly]")


def test_long_or_unsafe_answers_are_trimmed_or_replaced():
    panjang = main.sahut.bersihkan("Iya, aku ngerti. " * 40)
    assert panjang and len(panjang) <= main.sahut.MAKS_HURUF
    assert main.sahut.bersihkan("Ya udah, mati aja.") is None
    assert main.sahut.bersihkan("😀") is None


def test_model_down_falls_back_to_recorded_lines_without_repeating_and_silence_gets_none(client, monkeypatch):
    def mati(*a, **k):
        raise OSError("mati")
    monkeypatch.setattr(llm, "post_ollama", mati)
    sid = new_session(client)
    _ucapan(monkeypatch, "Jadi kemarin itu begini.")
    assert [_sahut(client, sid).json()["clips"] for _ in range(2)] == [["r-biasa-1", "t-umum-1"], ["r-biasa-2", "t-umum-2"]]
    _ucapan(monkeypatch, "Hai.")
    assert _sahut(client, sid).json()["clips"] == ["hai"]
    _ucapan(monkeypatch, "...")
    assert _sahut(client, new_session(client)).json()["user"] == ""


def test_finishing_analyses_the_whole_conversation_and_makes_no_voice_message(client, monkeypatch):
    sid = new_session(client)
    _model(monkeypatch, "Hmm, aku dengerin.")
    _ucapan(monkeypatch, "Halo Nuvo")
    _sahut(client, sid)
    assert client.post(f"/api/sessions/{sid}/selesai").status_code == 422  # baru menyapa
    _ucapan(monkeypatch, "Aku capek banget sama tugas.")
    _sahut(client, sid)
    _ucapan(monkeypatch, "Temanku juga nggak bantu.")
    _sahut(client, sid)
    r = client.post(f"/api/sessions/{sid}/selesai")
    assert r.status_code == 200, r.text
    assert r.json()["transcript"]["text"] == "Aku capek banget sama tugas. Temanku juga nggak bantu."
    assert r.json()["vocal"]["stress"] is not None
    assert client.post(f"/api/sessions/{sid}/selesai").status_code == 200  # boleh diulang
    monkeypatch.setattr(main.reframe, "analyze", lambda teks: reframe.build_result(teks, None))
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 200
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off"


def test_saying_enough_ends_the_conversation(client, monkeypatch):
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: pytest.fail("penutup memakai rekaman"))
    _ucapan(monkeypatch, "Udah lega kok.")
    r = _sahut(client, new_session(client)).json()
    assert r["clips"] == ["selesai"] and r["done"] is True
    assert main.sahut.aturan("Aku belum lega.") is None


def test_refusing_to_talk_is_not_a_request_to_talk():
    assert main.sahut.aturan("Aku nggak mau cerita.") is None
    assert main.sahut.aturan("Terus dia cerita ke temennya.") is None


def test_greetings_have_recordings():
    # balasan susunan (r-*, t-*) boleh belum direkam: browser menampilkannya sebagai tulisan
    suara = Path(__file__).resolve().parents[2] / "frontend" / "public" / "suara"
    for nama in ("hai", "hai-lagi", "panggil", "kabar", "boleh", "dengerin", "siapa", "makasih"):
        assert (suara / f"{nama}.mp3").is_file(), nama


def test_quick_reply_needs_consent_and_stops_on_crisis(client, monkeypatch):
    assert _sahut(client, client.post("/api/sessions").json()["session_id"]).status_code == 403
    _ucapan(monkeypatch, "Rasanya pengen mati aja.")
    r = _sahut(client, new_session(client)).json()
    assert r["crisis"] is True and r["support"] and not r["text"] and r["done"] is True


def test_requests_outside_curhat_get_a_short_reply_without_the_model(client, monkeypatch):
    """6 Des: "bisa bikin landing page?" dijadikan kartu refleksi. Sekarang dibalas singkat, model tidak dipanggil."""
    monkeypatch.setattr(main.reframe, "analyze", lambda t: (_ for _ in ()).throw(AssertionError("model terpanggil")))
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "eh kamu bisa membuat landing page untuk ku?"}).json()
    assert r["luar_curhat"] is True and "cerita" in r["balasan"]
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 409  # tidak ada cerita untuk dianalisis
    # cerita yang menyebut hal teknis tetap curhat
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek banget ngerjain landing page, klien marah terus."}).json()
    assert not r.get("luar_curhat") and r["transcript"]["text"]


def test_crisis_card_does_not_wait_for_the_model(client, monkeypatch):
    """6 Des: kartu krisis muncul sesudah ±10 dtk menunggu model, padahal isinya tetap. Kini langsung."""
    monkeypatch.setattr(main.reframe, "analyze", lambda t: (_ for _ in ()).throw(AssertionError("model terpanggil")))
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek banget, rasanya pengen mati aja."})
    r = client.post(f"/api/sessions/{sid}/reframe").json()
    assert r["crisis"] is True and r["support"] and r["reframe"]["findings"] == []
    assert "EchoMirror" not in str(r)


def test_short_text_is_asked_for_more_once_by_the_server(client):
    """6 Des: "cara makan bubur gmna" dijawab "ceritain lebih lengkap", lalu digabung jadi kartu. Kini server yang
    memutuskan: tulisan pendek diminta cerita sekali, yang di luar curhat tidak pernah diminta."""
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "cara makan bubur gmna"}).json()
    assert r["luar_curhat"] is True
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku capek"}).json()
    assert r["pendek"] is True and r["transcript"] is None
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku capek", "sudah_diajak": True}).json()
    assert not r.get("pendek") and r["transcript"]["text"] == "aku capek"
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku pengen mati aja"}).json()  # krisis tidak ditunda
    assert r["crisis"] is True and r["transcript"]["text"]
