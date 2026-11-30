"""Parser dataset & pemotongan klip di ml/train_emotion.py (tanpa audio asli)."""
import numpy as np

from app import features
from ml import train_emotion as T


def _touch(root, *names):
    for n in names:
        p = root / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"")


def test_index_indowave(tmp_path):
    _touch(tmp_path, "01-01-01-01.wav", "07-03-02-03.wav", "02-05-01-02.wav", "bukan-format.wav",
           "IndoWaveSentiment File Naming Guidelines.pdf")
    got = {p.name: (lab, spk) for p, lab, spk in T.index_indowave(tmp_path)}
    assert got == {
        "01-01-01-01.wav": ("neutral", "indowave_01"),
        "07-03-02-03.wav": ("surprise", "indowave_07"),
        "02-05-01-02.wav": ("sad", "indowave_02"),  # disappointed -> sad
    }


def test_index_indo_actor_ignores_mfcc(tmp_path):
    _touch(tmp_path, "Actor/f/01/f_01_neutral.wav", "Actor/m/05/m_60_anger.wav",
           "Actor/m/02/m_03_happiness.wav", "Actor/MFCC/actor_npy/npy_files/f_01_neutral.npy")
    got = sorted((p.name, lab, spk) for p, lab, spk in T.index_indo_actor(tmp_path))
    assert got == [
        ("f_01_neutral.wav", "neutral", "indo_actor_f"),
        ("m_03_happiness.wav", "happy", "indo_actor_m"),
        ("m_60_anger.wav", "angry", "indo_actor_m"),
    ]
    assert all(T.is_indo(s) for *_, s in got) and not T.is_indo("crema_1001")


def test_long_clips_are_cut_like_serving():
    sr = features.SR
    assert len(T.chunks(np.zeros(4 * sr, np.float32))) == 1  # klip pendek dipakai utuh
    segs = T.chunks(np.zeros(73 * sr, np.float32))  # aktor terpanjang 73 dtk
    assert len(segs) == T.MAX_SEGMENTS_PER_FILE
    assert all(s.size == int(T.settings.segment_seconds * sr) for s in segs)


def test_lang_score_uses_only_present_labels():
    s = T.lang_score(np.array(["happy", "sad", "sad"]), np.array(["happy", "sad", "angry"]))
    assert s["n_test"] == 3 and abs(s["accuracy"] - 2 / 3) < 1e-3
    assert abs(s["macro_f1"] - (1.0 + 2 / 3) / 2) < 1e-3  # "angry" tidak ikut dirata-rata
