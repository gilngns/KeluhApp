// Coba alur curhat tulisan sampai kartu hasil, ambil gambar tiap tahap. Pakai: node promo/coba-curhat.mjs
import { chromium } from 'playwright';
import { seed } from './seed.mjs';

export const CERITA = 'Minggu ini tugas numpuk terus, aku begadang tiap malam tapi tetap nggak kelar. Rasanya aku nggak pernah cukup baik, dan aku capek banget tapi nggak enak cerita ke siapa-siapa';

const b = await chromium.launch({ executablePath: process.env.CHROME || undefined });
const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
await ctx.addInitScript(seed);
await ctx.addInitScript(() => sessionStorage.setItem('keluh-ruang-splash', '1'));
const p = await ctx.newPage();
await p.goto('http://localhost:3000/ruang/index.html');
await p.waitForTimeout(1500);
await p.evaluate(() => KeluhAPI.beriPersetujuan()); // demo: persetujuan sudah diberikan sebelumnya
await p.fill('#text-input', CERITA);
p.on('console', m => m.type() === 'error' && console.log('konsol:', m.text()));
await p.press('#text-input', 'Enter');
await p.waitForTimeout(800);
await p.screenshot({ path: 'promo/c1.png' });
if (await p.isVisible('#setuju-ya')) { await p.check('#setuju-centang'); await p.click('#setuju-ya'); }
for (let i = 2; i <= 6; i++) { await p.waitForTimeout(5000); await p.screenshot({ path: `promo/c${i}.png`, fullPage: false }); }
await b.close();
