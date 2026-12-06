// Rekam layar aplikasi asli (ukuran HP, 2x) lewat screencast Chrome, lalu sampel ulang ke JPEG 30fps di promo/klip/<nama>/.
// Butuh: backend :8000 + `python -m http.server 3000` di frontend/public. Pakai: node promo/rekam.mjs [nama...]
// (recordVideo Playwright tidak dipakai: dengan deviceScaleFactor 2 isinya hanya mengisi seperempat bingkai.)
import { chromium } from 'playwright';
import { mkdirSync, rmSync, writeFileSync } from 'node:fs';
import { seed } from './seed.mjs';

const W = 390, H = 844, URL = 'http://localhost:3000/ruang/', FPS = 30;
const CERITA = 'Minggu ini tugas numpuk terus, aku begadang tiap malam tapi tetap nggak kelar. Rasanya aku nggak pernah cukup baik';

const KLIP = {
  'curhat-diam': async (p) => { await p.goto(URL + 'index.html'); await p.waitForTimeout(5000); },
  'curhat-ketik': async (p) => {
    await p.goto(URL + 'index.html');
    await p.evaluate(() => KeluhAPI.beriPersetujuan()); // demo: persetujuan sudah diberikan sebelumnya
    await p.waitForTimeout(1500);
    await p.click('#text-input');
    await p.keyboard.type(CERITA, { delay: 28 });
    await p.waitForTimeout(400);
    await p.press('#text-input', 'Enter');
    await p.waitForSelector('text=Yang aku tangkap', { timeout: 60000 });
    await p.waitForTimeout(3000);
  },
  'beranda': async (p) => {
    await p.goto(URL + 'beranda.html');
    await p.waitForTimeout(3500);
    await p.mouse.wheel(0, 500); await p.waitForTimeout(2500);
  },
  'statistik': async (p) => {
    await p.goto(URL + 'statistik.html');
    await p.waitForTimeout(3000);
    for (let i = 0; i < 6; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(300); }
    await p.waitForTimeout(1500);
  },
  'napas': async (p) => {
    await p.goto(URL + 'beranda.html');
    await p.waitForTimeout(1500);
    await p.click('text=Mulai napas');
    await p.waitForTimeout(9000);
  },
};

const b = await chromium.launch();
const pilih = process.argv.slice(2);
for (const [nama, gerak] of Object.entries(KLIP)) {
  if (pilih.length && !pilih.includes(nama)) continue;
  const ctx = await b.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
  await ctx.addInitScript(seed);
  await ctx.addInitScript(() => sessionStorage.setItem('keluh-ruang-splash', '1'));
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  const frames = []; // [detik, jpeg]
  cdp.on('Page.screencastFrame', ({ data, metadata, sessionId }) => {
    frames.push([metadata.timestamp, Buffer.from(data, 'base64')]);
    cdp.send('Page.screencastFrameAck', { sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: W * 2, maxHeight: H * 2, everyNthFrame: 1 });
  await gerak(p);
  const akhir = Date.now() / 1000; // timestamp screencast juga detik sejak epoch
  await cdp.send('Page.stopScreencast');
  await ctx.close();

  // Screencast hanya mengirim frame saat layar berubah: ulangi frame terakhir untuk mengisi celah.
  const out = `promo/klip/${nama}`;
  rmSync(out, { recursive: true, force: true });
  mkdirSync(out, { recursive: true });
  const t0 = frames[0][0], tl = frames[frames.length - 1][0];
  const t1 = akhir > tl && akhir - tl < 30 ? akhir : tl; // layar diam di akhir tetap ikut terekam
  let j = 0, n = 0;
  for (let t = t0; t <= t1; t += 1 / FPS) {
    while (j + 1 < frames.length && frames[j + 1][0] <= t) j++;
    writeFileSync(`${out}/${String(++n).padStart(4, '0')}.jpg`, frames[j][1]);
  }
  console.log(nama, n, 'frame');
}
await b.close();
