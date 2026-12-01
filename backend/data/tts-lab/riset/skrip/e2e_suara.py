"""Uji end-to-end: curhatan (dibuat TTS) -> analyze -> reframe -> pesan untukmu (teks+suara bersamaan) -> hapus sesi."""
import io
import json
import sys
import time
import urllib.error
import urllib.request

import numpy as np
import soundfile as sf

API, TTS = "http://127.0.0.1:8000", "http://127.0.0.1:8100"
OUT = sys.argv[1]
CURHAT = {
    "tugas": [
        "Aku telat ngumpulin tugas lagi minggu ini.",
        "Dosennya pasti udah males sama aku.",
        "Kayaknya aku emang nggak cocok kuliah di sini.",
    ],
    "belanja": [
        "Kerjaan numpuk banget hari ini, bos marah-marah terus.",
        "Capek banget rasanya, dari tadi pengen checkout barang di keranjang biar seneng.",
    ],
}


def req(url, data=None, method=None, headers=None, timeout=300):
    r = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return resp.status, resp.headers, resp.read()


def tunggu(url, cek, batas=240):
    t0 = time.time()
    while time.time() - t0 < batas:
        try:
            if cek(json.loads(req(url, timeout=5)[2])):
                return time.time() - t0
        except Exception:
            pass
        time.sleep(1)
    raise SystemExit(f"timeout: {url}")


print(f"layanan suara siap ({tunggu(TTS + '/health', lambda j: j['ready']):.0f} dtk)")
tunggu(API + "/api/health", lambda j: j["ok"])
print(f"kalimat baku tersimpan ({tunggu(TTS + '/health', lambda j: j['cached'] >= 15, 900):.0f} dtk)", flush=True)

for nama, kalimat in CURHAT.items():
    bagian = []
    for k in kalimat:
        _, _, wav = req(TTS + "/speak", json.dumps({"naskah": f"[sedih] {k}"}).encode(), "POST",
                        {"Content-Type": "application/json"})
        y, sr = sf.read(io.BytesIO(wav), dtype="float32")
        bagian.append(y)
    buf = io.BytesIO()
    sf.write(buf, np.concatenate(bagian), sr, format="WAV", subtype="PCM_16")

    sid = json.loads(req(API + "/api/sessions", b"", "POST")[2])["session_id"]
    batas = "----echo"
    body = (f"--{batas}\r\nContent-Disposition: form-data; name=\"audio\"; filename=\"a.wav\"\r\n"
            f"Content-Type: audio/wav\r\n\r\n").encode() + buf.getvalue() + f"\r\n--{batas}--\r\n".encode()
    print(f"\n=== {nama}")
    t0 = time.time()
    an = json.loads(req(f"{API}/api/sessions/{sid}/analyze", body, "POST",
                        {"Content-Type": f"multipart/form-data; boundary={batas}"})[2])
    print(f"analyze {time.time() - t0:.1f} dtk | {an['transcript']['text']}")
    t0 = time.time()
    rf = json.loads(req(f"{API}/api/sessions/{sid}/reframe", b"", "POST")[2])
    print(f"reframe {time.time() - t0:.1f} dtk | temuan {[f['distortion'] for f in rf['reframe']['findings']]}")

    t0, lalu = time.time(), None
    while True:
        v = json.loads(req(f"{API}/api/sessions/{sid}/voice")[2])
        if (v["status"], v["ready"]) != lalu:
            print(f"  +{time.time() - t0:5.1f} dtk  {v['status']}  {v['ready']}/{v['total']}  teks: {len(v['sentences'])}")
            lalu = (v["status"], v["ready"])
        if v["status"] in ("ready", "text_only", "failed", "off"):
            break
        time.sleep(0.3)
    print(f"SKELETON {time.time() - t0:.1f} dtk setelah reframe")
    for s in v["sentences"]:
        print(f"   [{s['emosi']}] {s['text']}")
    if v["status"] == "ready":
        _, h, wav = req(f"{API}/api/sessions/{sid}/voice/audio")
        assert h["Cache-Control"] == "no-store" and h["Content-Type"] == "audio/wav"
        full, sr = sf.read(io.BytesIO(wav), dtype="float32")
        out = OUT.replace(".wav", f"_{nama}.wav")
        sf.write(out, full, sr)
        print(f"audio {len(full) / sr:.1f} dtk -> {out}")
    req(f"{API}/api/sessions/{sid}", method="DELETE")
    try:
        req(f"{API}/api/sessions/{sid}/voice/audio")
        print("GAGAL: audio masih ada setelah sesi dihapus")
    except urllib.error.HTTPError as e:
        print(f"setelah sesi dihapus: voice/audio -> {e.code}")
