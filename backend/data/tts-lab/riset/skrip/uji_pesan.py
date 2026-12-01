import sys, time
sys.path.insert(0, ".")
from app import reframe, voice
CURHAT = {
 "tugas": "Aku telat ngumpulin tugas lagi minggu ini. Dosennya pasti udah males sama aku. Kayaknya aku emang nggak cocok kuliah di sini, semua orang bisa kok cuma aku yang ketinggalan.",
 "kerja_belanja": "Kerjaan numpuk banget hari ini, bos marah-marah terus. Capek banget. Rasanya pengen checkout semua barang di keranjang biar seneng dikit.",
 "putus": "Gue baru putus kemarin. Padahal udah tiga tahun. Gue ngerasa nggak bakal nemu orang kayak dia lagi.",
 "lega": "Hari ini presentasi aku lancar banget! Dosennya bilang bagus. Seneng sih, cuma masih agak capek karena begadang semalam.",
 "netral": "Hari ini biasa aja sih. Kuliah dua kelas, terus makan sama temen. Agak bosen aja.",
}
for nama, t in CURHAT.items():
    r = reframe.analyze(t)
    t0 = time.time()
    k = voice.compose(t, r)
    print(f"--- {nama} (neg {r['text_negativity']}, temuan {len(r['findings'])}) {time.time()-t0:.1f} dtk")
    for x in k or [["GAGAL"]]:
        print("   ", x if isinstance(x, list) else f"[{x['emosi']}] {x['teks']}")
