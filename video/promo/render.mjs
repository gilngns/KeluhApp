// Render promo/index.html jadi video.
//   node promo/render.mjs probe 0.8 2.2 ...   -> promo/probe/t-<detik>.png
//   node promo/render.mjs                     -> promo/out/keluh-promo.mp4 (60fps, 3 subframe/frame, blur gerak via tmix)
import { chromium } from 'playwright';
import { execFileSync } from 'node:child_process';
import { mkdirSync, rmSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const FPS = 60, SUB = [-1 / 240, 0, 1 / 240], DUR = 28;
const [mode, ...rest] = process.argv.slice(2);

const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
p.on('pageerror', (e) => console.log('galat halaman:', e.message));
await p.goto(pathToFileURL(resolve('promo/index.html')).href);
await p.evaluate(() => window.ready);

if (mode === 'probe') {
  mkdirSync('promo/probe', { recursive: true });
  for (const s of rest) {
    await p.evaluate((t) => window.seek(t), Number(s));
    await p.screenshot({ path: `promo/probe/t-${s}.png` });
  }
} else {
  const dir = 'promo/out/frames';
  rmSync(dir, { recursive: true, force: true });
  mkdirSync(dir, { recursive: true });
  const total = DUR * FPS;
  let n = 0;
  for (let f = 0; f < total; f++) {
    for (const d of SUB) {
      await p.evaluate((t) => window.seek(t), f / FPS + d);
      await p.screenshot({ path: `${dir}/${String(n++).padStart(5, '0')}.jpg`, type: 'jpeg', quality: 92 });
    }
    if (f % 120 === 0) console.log(`frame ${f}/${total}`);
  }
  // tmix merata-ratakan 3 subframe (t-, t, t+); ambil tiap frame ke-3 jadi 60fps
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS * 3), '-i', `${dir}/%05d.jpg`,
    '-vf', "tmix=frames=3,select='eq(mod(n\\,3)\\,2)',setpts=N/(60*TB)", '-r', '60',
    '-c:v', 'libx264', '-crf', '16', '-preset', 'slow', '-pix_fmt', 'yuv420p', 'promo/out/keluh-promo.mp4']);
  console.log('selesai: promo/out/keluh-promo.mp4');
}
await b.close();
