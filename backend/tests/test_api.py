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
    y = np.concatenate([np.zeros(2 * sr, np.float32), voice_like(5)])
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
    assert got.headers["cache-control"] == "no-store"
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

    sentence = [{"emotion": "sedih", "text": "Aku ikut sedih dengernya.", "fixed": True},
               {"emotion": "hangat", "text": "Aku di sini~", "fixed": False}]
    monkeypatch.setattr(voice, "compose", lambda transcript, result: sentence)
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    spoken = []
    monkeypatch.setattr(voice, "tts_speak", lambda k: spoken.append(k) or _wav(100))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid)
    assert v["status"] == "ready" and v["ready"] == v["total"] == 2
    assert [s["text"] for s in v["sentences"]] == ["Aku ikut sedih dengernya.", "Aku di sini"]
    assert [k["fixed"] for k in spoken] == [True, False]
    audio = client.get(f"/api/sessions/{sid}/voice/audio")
    assert audio.headers["content-type"] == "audio/wav" and audio.headers["cache-control"] == "no-store"
    with wave.open(io.BytesIO(audio.content)) as w:
        assert w.getnframes() == 200
    client.delete(f"/api/sessions/{sid}")
    assert client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404


def test_voice_text_comes_first_and_audio_follows(client, monkeypatch):
    import threading

    gate = threading.Event()
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emotion": "netral", "text": "Makasih udah cerita."},
                                                        {"emotion": "hangat", "text": "Aku di sini."}])
    monkeypatch.setattr(voice, "tts_ready", lambda: True)
    monkeypatch.setattr(voice, "tts_speak", lambda k: gate.wait(5) and _wav(10))
    sid = _analyze(client)
    client.post(f"/api/sessions/{sid}/reframe")
    v = _wait_voice(client, sid, until=("speaking",))
    assert len(v["sentences"]) == 2 and client.get(f"/api/sessions/{sid}/voice/audio").status_code == 404
    gate.set()
    assert _wait_voice(client, sid)["status"] == "ready"


def test_voice_falls_back_to_text_when_tts_is_down(client, monkeypatch):
    monkeypatch.setattr(voice, "compose", lambda t, r: [{"emotion": "netral", "text": "Makasih udah cerita."},
                                                        {"emotion": "hangat", "text": "Aku di sini."}])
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
    assert v["status"] == "text_only" and len(v["sentences"]) >= 2


def test_text_only_flow(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku emang selalu gagal, nggak ada gunanya nyoba."})
    assert r.status_code == 200 and r.json()["vocal"] is None and r.json()["transcript"]["text"]
    out = client.post(f"/api/sessions/{sid}/reframe").json()
    m = out["mirror"]
    assert m["kind"] == "text_only" and m["vocal"] is None and m["final"] == m["text"]


def test_typed_story_never_makes_a_voice_message(client, monkeypatch):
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


def _reply(client, sid):
    return client.post(f"/api/sessions/{sid}/reply", files={"audio": ("a.wav", wav_bytes(voice_like(3)), "audio/wav")})


def _utterance(monkeypatch, text):
    monkeypatch.setattr(main.talk.quick_transcriber, "transcribe", lambda y, *a: {"text": text, "segments": []})


def _model(monkeypatch, *answer):
    backlog, sent = list(answer), []

    def post(path, payload, timeout):
        sent.append(payload)
        return {"message": {"content": backlog.pop(0) if len(backlog) > 1 else backlog[0]}}
    monkeypatch.setattr(llm, "post_ollama", post)
    return sent


def test_nuvo_answers_freely_and_remembers_the_conversation(client, monkeypatch):
    sent = _model(monkeypatch, "Nuvo: Waduh, **di depan kelas**? 😢 Pasti nyesek ya")
    sid = new_session(client)
    _utterance(monkeypatch, "Halo Nuvo")
    greet_resp = _reply(client, sid).json()
    assert greet_resp["clips"] == ["hai"] and not sent
    _utterance(monkeypatch, "Dosenku marah di depan kelas.")
    r = _reply(client, sid).json()
    assert r["text"] == "Waduh, di depan kelas? Pasti nyesek ya." and r["clips"] == [] and r["voice"] is False
    assert sent[-1]["model"] == main.settings.chat_model
    assert [p["content"] for p in sent[-1]["messages"][1:]] == ["Halo Nuvo", greet_resp["text"],
                                                                   "Dosenku marah di depan kelas."]
    assert [g[0] for g in main.store.get(sid).turns] == ["Dosenku marah di depan kelas."]


@pytest.mark.parametrize("utterance, clip", [("Hai.", "hai"), ("Nuvo?", "panggil"), ("Halo, apakah aku boleh cerita?", "boleh")])
def test_greetings_play_a_recording_and_cost_nothing(client, monkeypatch, utterance, clip):
    _utterance(monkeypatch, utterance)
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: pytest.fail("model tidak perlu dipanggil"))
    monkeypatch.setattr(main.talk, "speak", lambda *a: pytest.fail("kredit suara tidak boleh terpakai"))
    r = _reply(client, new_session(client)).json()
    assert r["clips"] == [clip] and r["text"] and r["voice"] is False


def test_nuvo_follows_the_way_the_user_talks(client, monkeypatch):
    sent = _model(monkeypatch, "Oke.")
    sid = new_session(client)
    _utterance(monkeypatch, "Aku lagi bingung.")
    _reply(client, sid)
    assert 'panggil dia "kamu"' in sent[-1]["messages"][0]["content"]
    for utterance in ("Gue kesel sama dosen.", "Padahal udah begadang."):
        _utterance(monkeypatch, utterance)
        _reply(client, sid)
        assert 'panggil dia "lo"' in sent[-1]["messages"][0]["content"]


def _sound(secs):
    return b"\x10\x27" * int(24_000 * secs)


def _silence(secs):
    return bytes(int(24_000 * secs) * 2)


def test_free_answer_is_streamed_once_by_elevenlabs_with_only_its_text(client, monkeypatch):
    _model(monkeypatch, "Wah, selamat ya!")
    sent = []
    monkeypatch.setattr(main.talk.voice, "tts_ready", lambda: True)

    def flow(body, timeout):
        sent.append(body)
        yield _sound(0.5)
    monkeypatch.setattr(main.talk.voice, "stream_audio", flow)
    _utterance(monkeypatch, "Aku keterima magang!")
    sid = new_session(client)
    r = _reply(client, sid).json()
    assert r["text"] == "Wah, selamat ya!" and r["voice"] is True and not sent
    s = client.get(f"/api/sessions/{sid}/reply/voice")
    assert s.status_code == 200 and s.content.startswith(_sound(0.5))
    assert sent[0]["text"] == "[happily] Wah, selamat ya! [pause]" and "magang" not in str(sent)
    assert client.get(f"/api/sessions/{sid}/reply/voice").status_code == 404 and len(sent) == 1


def test_failed_voice_is_reported_so_the_browser_can_fall_back(client, monkeypatch):
    _model(monkeypatch, "Wah, selamat ya!")
    monkeypatch.setattr(main.talk.voice, "tts_ready", lambda: True)

    def offline(body, timeout):
        raise OSError("kuota habis")
        yield b""
    monkeypatch.setattr(main.talk.voice, "stream_audio", offline)
    _utterance(monkeypatch, "Aku keterima magang!")
    sid = new_session(client)
    assert _reply(client, sid).json()["voice"] is True
    assert client.get(f"/api/sessions/{sid}/reply/voice").status_code == 502


@pytest.mark.parametrize("size", [777, 4096, 100_000])
def test_streamed_voice_keeps_pauses_but_drops_the_long_silent_tail(size):
    orig = _sound(0.4) + _silence(0.8) + _sound(0.4) + _silence(2.0)
    chunks = (orig[i:i + size] for i in range(0, len(orig), size))
    result = b"".join(main.talk._trim_tail(chunks))
    assert result == _sound(0.4) + _silence(0.8) + _sound(0.4) + _silence(0.35)


def _early(client, sid, chat=False):
    return client.post(f"/api/sessions/{sid}/reply/early" + ("?reply=true" if chat else ""),
                       files={"audio": ("a.wav", wav_bytes(voice_like(3)), "audio/wav")})


def test_speech_is_transcribed_early_and_the_prepared_answer_counts_only_when_taken(client, monkeypatch):
    sent = _model(monkeypatch, "Waduh, kok bisa?")
    monkeypatch.setattr(main.talk, "trailing_silence", lambda y: 0.0)
    sid = new_session(client)
    copied = []
    monkeypatch.setattr(main.talk.quick_transcriber, "transcribe", lambda y, *a: copied.append(1) or {"text": "Dosenku marah", "segments": []})
    assert _early(client, sid).json() == {"user": "", "draft": None, "silence": 0.0} and not sent and not copied
    prev = _early(client, sid, chat=True).json()["draft"]
    s = main.store.get(sid)
    assert not s.turns and not s.chat_log
    _utterance(monkeypatch, "Dosenku marah di depan kelas.")
    fresh = _early(client, sid, chat=True).json()["draft"]
    assert client.post(f"/api/sessions/{sid}/reply/commit?draft={prev}").status_code == 409
    r = client.post(f"/api/sessions/{sid}/reply/commit?draft={fresh}").json()
    assert r["user"] == "Dosenku marah di depan kelas." and r["text"] == "Waduh, kok bisa?"
    assert len(s.turns) == 1 and s.chat_log == [(r["user"], r["text"])]
    assert client.post(f"/api/sessions/{sid}/reply/commit?draft={fresh}").status_code == 409


def test_the_server_notices_silence_and_keeps_the_draft_while_the_words_stay_the_same(client, monkeypatch):
    sent = _model(monkeypatch, "Waduh, kok bisa?")
    monkeypatch.setattr(main.talk, "trailing_silence", lambda y: 1.9)
    sid = new_session(client)
    _utterance(monkeypatch, "Dosenku marah.")
    one, two = _early(client, sid).json(), _early(client, sid).json()
    assert one["silence"] == 1.9 and one["draft"] and two["draft"] == one["draft"]
    assert client.post(f"/api/sessions/{sid}/reply/commit?draft={two['draft']}").json()["text"] == "Waduh, kok bisa?"
    assert len(sent) == 1


def test_nuvo_asks_about_the_last_story_once_when_the_device_sends_it(client, monkeypatch):
    sent = _model(monkeypatch, "Wah, syukurlah.")
    sid = new_session(client)
    recall_resp = client.post(f"/api/sessions/{sid}/remember", json={"text": "Kamu cemas soal presentasi besok.", "when": "kemarin"})
    assert recall_resp.json() == {"ok": True}
    _utterance(monkeypatch, "Hai Nuvo.")
    r = _reply(client, sid).json()
    assert r["text"] == "Hai, ketemu lagi! Kemarin kamu cemas soal presentasi besok. Sekarang gimana rasanya?"
    assert r["clips"] == [] and not sent
    _utterance(monkeypatch, "Hai lagi.")
    assert _reply(client, sid).json()["clips"]


def test_a_story_first_is_followed_instead_of_the_old_one(client, monkeypatch):
    _model(monkeypatch, "Kenapa sama dosen kamu?")
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/remember", json={"text": "Kamu cemas soal presentasi.", "when": "kemarin"})
    _utterance(monkeypatch, "Dosenku galak banget tadi di kelas.")
    assert _reply(client, sid).json()["text"] == "Kenapa sama dosen kamu?"
    _utterance(monkeypatch, "Halo.")
    assert "presentasi" not in _reply(client, sid).json()["text"]


def test_memory_needs_consent_and_a_known_time(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert client.post(f"/api/sessions/{sid}/remember", json={"text": "x", "when": "kemarin"}).status_code == 403
    sid = new_session(client)
    assert client.post(f"/api/sessions/{sid}/remember", json={"text": "x", "when": "tahun lalu"}).status_code == 422


def test_early_speech_needs_consent_too(client):
    sid = client.post("/api/sessions").json()["session_id"]
    assert _early(client, sid, chat=True).status_code == 403


def test_a_heavy_story_is_never_read_cheerfully():
    script = main.talk.script
    assert script("Pantesan kamu capek.", "Aku lulus tapi capek banget.").startswith("[softly]")
    assert script("Hai juga!", "Halo.").startswith("[warmly]")


def test_long_or_unsafe_answers_are_trimmed_or_replaced():
    length = main.talk.clean("Iya, aku ngerti. " * 40)
    assert length and len(length) <= main.talk.MAX_CHARS
    assert main.talk.clean("Ya udah, mati aja.") is None
    assert main.talk.clean("😀") is None


def test_model_down_falls_back_to_recorded_lines_without_repeating_and_silence_gets_none(client, monkeypatch):
    def offline(*a, **k):
        raise OSError("mati")
    monkeypatch.setattr(llm, "post_ollama", offline)
    sid = new_session(client)
    _utterance(monkeypatch, "Jadi kemarin itu begini.")
    assert [_reply(client, sid).json()["clips"] for _ in range(2)] == [["r-biasa-1", "t-umum-1"], ["r-biasa-2", "t-umum-2"]]
    _utterance(monkeypatch, "Hai.")
    assert _reply(client, sid).json()["clips"] == ["hai"]
    _utterance(monkeypatch, "...")
    assert _reply(client, new_session(client)).json()["user"] == ""


def test_finishing_analyses_the_whole_conversation_and_makes_no_voice_message(client, monkeypatch):
    sid = new_session(client)
    _model(monkeypatch, "Hmm, aku dengerin.")
    _utterance(monkeypatch, "Halo Nuvo")
    _reply(client, sid)
    assert client.post(f"/api/sessions/{sid}/finish").status_code == 422
    _utterance(monkeypatch, "Aku capek banget sama tugas.")
    _reply(client, sid)
    _utterance(monkeypatch, "Temanku juga nggak bantu.")
    _reply(client, sid)
    r = client.post(f"/api/sessions/{sid}/finish")
    assert r.status_code == 200, r.text
    assert r.json()["transcript"]["text"] == "Aku capek banget sama tugas. Temanku juga nggak bantu."
    assert r.json()["vocal"]["stress"] is not None
    assert client.post(f"/api/sessions/{sid}/finish").status_code == 200
    monkeypatch.setattr(main.reframe, "analyze", lambda text: reframe.build_result(text, None))
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 200
    assert client.get(f"/api/sessions/{sid}/voice").json()["status"] == "off"


def test_saying_enough_ends_the_conversation(client, monkeypatch):
    monkeypatch.setattr(llm, "post_ollama", lambda *a, **k: pytest.fail("penutup memakai rekaman"))
    _utterance(monkeypatch, "Udah lega kok.")
    r = _reply(client, new_session(client)).json()
    assert r["clips"] == ["selesai"] and r["done"] is True
    assert main.talk.intent("Aku belum lega.") is None


def test_refusing_to_talk_is_not_a_request_to_talk():
    assert main.talk.intent("Aku nggak mau cerita.") is None
    assert main.talk.intent("Terus dia cerita ke temennya.") is None


def test_greetings_have_recordings():
    speak = Path(__file__).resolve().parents[2] / "frontend" / "public" / "suara"
    for name in ("hai", "hai-lagi", "panggil", "kabar", "boleh", "dengerin", "siapa", "makasih"):
        assert (speak / f"{name}.mp3").is_file(), name


def test_quick_reply_needs_consent_and_stops_on_crisis(client, monkeypatch):
    assert _reply(client, client.post("/api/sessions").json()["session_id"]).status_code == 403
    _utterance(monkeypatch, "Rasanya pengen mati aja.")
    r = _reply(client, new_session(client)).json()
    assert r["crisis"] is True and r["support"] and not r["text"] and r["done"] is True


def test_requests_off_topic_get_a_short_reply_without_the_model(client, monkeypatch):
    monkeypatch.setattr(main.reframe, "analyze", lambda t: (_ for _ in ()).throw(AssertionError("model terpanggil")))
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "eh kamu bisa membuat landing page untuk ku?"}).json()
    assert r["offtopic"] is True and "cerita" in r["replyText"]
    assert client.post(f"/api/sessions/{sid}/reframe").status_code == 409
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek banget ngerjain landing page, klien marah terus."}).json()
    assert not r.get("offtopic") and r["transcript"]["text"]


def test_crisis_card_does_not_wait_for_the_model(client, monkeypatch):
    monkeypatch.setattr(main.reframe, "analyze", lambda t: (_ for _ in ()).throw(AssertionError("model terpanggil")))
    sid = new_session(client)
    client.post(f"/api/sessions/{sid}/text", json={"text": "Aku capek banget, rasanya pengen mati aja."})
    r = client.post(f"/api/sessions/{sid}/reframe").json()
    assert r["crisis"] is True and r["support"] and r["reframe"]["findings"] == []
    assert "EchoMirror" not in str(r)


def test_short_text_is_asked_for_more_once_by_the_server(client):
    sid = new_session(client)
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "cara makan bubur gmna"}).json()
    assert r["offtopic"] is True
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku capek"}).json()
    assert r["shortClip"] is True and r["transcript"] is None
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku capek", "invited": True}).json()
    assert not r.get("shortClip") and r["transcript"]["text"] == "aku capek"
    r = client.post(f"/api/sessions/{sid}/text", json={"text": "aku pengen mati aja"}).json()
    assert r["crisis"] is True and r["transcript"]["text"]
