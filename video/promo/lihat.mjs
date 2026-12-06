// Ambil tangkapan layar aplikasi (HP) untuk melihat apa yang bisa direkam. Pakai: node promo/lihat.mjs [halaman...]
import { chromium } from 'playwright';
import { seed } from './seed.mjs';

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await ctx.addInitScript(seed);
await ctx.addInitScript(() => sessionStorage.setItem('keluh-ruang-splash', '1'));
const p = await ctx.newPage();
const hal = process.argv.slice(2);
for (const h of hal.length ? hal : ['beranda.html', 'statistik.html', 'index.html']) {
  await p.goto('http://localhost:3000/ruang/' + h);
  await p.waitForTimeout(3500);
  await p.screenshot({ path: `promo/lihat-${h.replace('.html', '')}.png` });
}
// Posisi (tengah x, tengah y, lebar, tinggi) bar suara & item nav, piksel CSS: dipakai index.html untuk match cut
console.log(JSON.stringify(await p.evaluate(() => {
  const r = (e) => { const q = e.getBoundingClientRect(); return [Math.round(q.left + q.width / 2), Math.round(q.top + q.height / 2), Math.round(q.width), Math.round(q.height)]; };
  const btn = document.getElementById('btn-voice-toggle');
  const bars = btn ? [...btn.querySelectorAll('*')].filter((e) => { const q = e.getBoundingClientRect(); return q.width > 4 && q.width < 20 && q.height > 10; }).map(r) : [];
  const nav = [...document.querySelectorAll('#nav-bawah a, #nav-bawah button')].map((e) => [e.textContent.trim().slice(-10), ...r(e)]);
  return { bars, nav };
})));
await b.close();
