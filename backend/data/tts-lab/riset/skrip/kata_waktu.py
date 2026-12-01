import sys, numpy as np, soundfile as sf, librosa
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")
for f in sys.argv[1:]:
    y, sr = sf.read(f, dtype="float32"); y = librosa.resample(y, orig_sr=sr, target_sr=16000)
    segs, _ = m.transcribe(y, language="id", word_timestamps=True, beam_size=5)
    print(f.split("/")[-1])
    print("  " + " ".join(f"{w.word.strip()}[{w.start:.1f}-{w.end:.1f}]" for s in segs for w in s.words))
