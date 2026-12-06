// Data contoh untuk demo (bukan data pengguna): 9 cerita dalam 7 hari terakhir, format sama dengan hasil.js.
export function seed() {
  if (sessionStorage.getItem('demo-seed')) return;
  sessionStorage.setItem('demo-seed', '1');
  const jam = 3600e3, hari = 24 * jam;
  const now = Date.now();
  const awal = new Date(now); awal.setHours(0, 0, 0, 0);
  const isi = [
    [6, 20, 62, ['capek'], ['kuliah']],
    [5, 21, 55, ['cemas'], ['kuliah']],
    [5, 13, 30, ['lega'], ['teman']],
    [4, 22, 68, ['capek', 'tertekan'], ['kuliah']],
    [3, 19, 40, ['bingung'], ['keluarga']],
    [2, 20, 58, ['capek'], ['kuliah']],
    [1, 16, 25, ['senang'], ['teman']],
    [1, 21, 45, ['kecewa'], ['keluarga']],
    [0, 9, 35, ['lega'], ['kuliah']],
  ];
  const momen = isi.map(([h, j, f, p, k]) => ({ t: awal.getTime() - h * hari + j * jam, final: f, d: 38, p, k }));
  localStorage.setItem('keluh-app.momen.v1', JSON.stringify(momen));
  localStorage.setItem('keluh-theme', 'light');
}
