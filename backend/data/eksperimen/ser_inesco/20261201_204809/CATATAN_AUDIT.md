# Catatan audit run 1 (20261201_204809) — TIDAK LAYAK sebagai bukti generalisasi

Ditambahkan 1 Des 2026 setelah audit. File lain di folder ini TIDAK diubah (catatan historis).

- Test fcim: balanced accuracy 36,8%, macro-F1 0,229; recall marah 99,5%, senang 10,9%, sedih 0%;
  95% prediksi (572/599) "marah". Kontrol "durasi saja" 52,0%. Model produksi pada file sama 34,3%.
- Model RUNTUH ke satu kelas dan kalah dari kontrol durasi. Kesimpulan otomatis notebook v1 ("model mengenali pola
  emosi") salah karena hanya melihat CI bootstrap kalimat dari satu penutur.
- `model.pt` berisi bobot EPOCH 12 (bukan 14 seperti tercetak di notebook v1): kenaikan epoch 14 (+0,0008) di bawah
  EARLY_STOP_MIN_DELTA 0,002.
- Satu penutur validasi (mdpa) → pemilihan epoch tidak stabil (val macro-F1 0,31–0,72).
- Tanpa provenans (sidik manifest, commit), tanpa LOSO, tanpa uji Opus.
- Penutur fcim sudah dilihat; hasil split tetap selanjutnya bukan bukti kemajuan.

Notebook v2 (`backend/notebooks/ser_training_inesco.ipynb`) memperbaiki semua poin di atas; evaluasi utama: LOSO
bersarang dengan ≥ 3 seed. Output asli notebook v1 ada di git commit a57e67b.
