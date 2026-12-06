import { readFileSync, readdirSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { compile, optimize } from "@tailwindcss/node";
import { Scanner } from "@tailwindcss/oxide";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const ruangDir = path.join(root, "public", "ruang");

const cssSource = `
@import "tailwindcss";
@custom-variant dark (&:where(.dark, .dark *));

@theme {
  --color-light-primary: #0F3875;
  --color-light-on-primary: #FFFFFF;
  --color-light-primary-container: #2D508E;
  --color-light-on-primary-container: #D8E2FF;
  --color-light-secondary: #006A62;
  --color-light-on-secondary: #FFFFFF;
  --color-light-secondary-container: #72F8E9;
  --color-light-on-secondary-container: #00201D;
  --color-light-tertiary: #20467E;
  --color-light-on-tertiary: #FFFFFF;
  --color-light-tertiary-container: #D6E3FF;
  --color-light-on-tertiary-container: #001B3E;
  --color-light-error: #BA1A1A;
  --color-light-on-error: #FFFFFF;
  --color-light-error-container: #FFDAD5;
  --color-light-on-error-container: #930009;
  --color-light-background: #F8F9FF;
  --color-light-on-background: #0B1C30;
  --color-light-surface: #F8F9FF;
  --color-light-surface-dim: #CBDBF5;
  --color-light-surface-bright: #F8F9FF;
  --color-light-surface-container-lowest: #FFFFFF;
  --color-light-surface-container-low: #EFF4FF;
  --color-light-surface-container: #E5EEFF;
  --color-light-surface-container-high: #DCE9FF;
  --color-light-surface-container-highest: #D3E4FE;
  --color-light-on-surface: #0B1C30;
  --color-light-surface-variant: #E0E2EE;
  --color-light-on-surface-variant: #434750;
  --color-light-outline: #747781;
  --color-light-outline-variant: #C4C6D2;
  --color-light-inverse-surface: #213145;
  --color-light-inverse-on-surface: #EAF1FF;
  --color-light-inverse-primary: #ADC6FF;
  --color-light-calm: #006A62;
  --color-light-on-calm: #FFFFFF;
  --color-light-calm-container: #B3FFF4;
  --color-light-on-calm-container: #00201D;
  --color-light-safe: #2D508E;
  --color-light-on-safe: #FFFFFF;
  --color-light-safe-container: #D8E2FF;
  --color-light-on-safe-container: #001A41;
  --color-light-reflect: #5E4B9E;
  --color-light-on-reflect: #FFFFFF;
  --color-light-reflect-container: #E9DDFF;
  --color-light-on-reflect-container: #23005C;
  --color-light-relief: #0F766E;
  --color-light-on-relief: #FFFFFF;
  --color-light-relief-container: #CCFBF1;
  --color-light-on-relief-container: #042F2E;

  --color-dark-primary: #ADC6FF;
  --color-dark-on-primary: #002E69;
  --color-dark-primary-container: #1E4478;
  --color-dark-on-primary-container: #D8E2FF;
  --color-dark-secondary: #51DBCD;
  --color-dark-on-secondary: #003733;
  --color-dark-secondary-container: #00504A;
  --color-dark-on-secondary-container: #B3FFF4;
  --color-dark-tertiary: #AAC7FF;
  --color-dark-on-tertiary: #002F65;
  --color-dark-tertiary-container: #20467E;
  --color-dark-on-tertiary-container: #D6E3FF;
  --color-dark-error: #FFB4AB;
  --color-dark-on-error: #690004;
  --color-dark-error-container: #930009;
  --color-dark-on-error-container: #FFDAD5;
  --color-dark-background: #0B1C30;
  --color-dark-on-background: #EAF1FF;
  --color-dark-surface: #0B1C30;
  --color-dark-surface-dim: #081526;
  --color-dark-surface-bright: #17325C;
  --color-dark-surface-container-lowest: #061120;
  --color-dark-surface-container-low: #102440;
  --color-dark-surface-container: #152D4F;
  --color-dark-surface-container-high: #18345E;
  --color-dark-surface-container-highest: #204275;
  --color-dark-on-surface: #EAF1FF;
  --color-dark-surface-variant: #434750;
  --color-dark-on-surface-variant: #B9CBE6;
  --color-dark-outline: #8E909B;
  --color-dark-outline-variant: #274570;
  --color-dark-inverse-surface: #EAF1FF;
  --color-dark-inverse-on-surface: #213145;
  --color-dark-inverse-primary: #2D508E;
  --color-dark-calm: #51DBCD;
  --color-dark-on-calm: #003733;
  --color-dark-calm-container: #00504A;
  --color-dark-on-calm-container: #B3FFF4;
  --color-dark-safe: #ADC6FF;
  --color-dark-on-safe: #002E69;
  --color-dark-safe-container: #214583;
  --color-dark-on-safe-container: #D8E2FF;
  --color-dark-reflect: #D0BCFF;
  --color-dark-on-reflect: #391E72;
  --color-dark-reflect-container: #50378A;
  --color-dark-on-reflect-container: #E9DDFF;
  --color-dark-relief: #5EEAD4;
  --color-dark-on-relief: #042F2E;
  --color-dark-relief-container: #115E59;
  --color-dark-on-relief-container: #CCFBF1;

  --radius-sm: 6px;
  --radius-md: 16px;
  --radius-lg: 20px;
  --radius-xl: 28px;
  --radius-full: 9999px;

  --spacing-gutter-xs: 4px;
  --spacing-gutter-sm: 8px;
  --spacing-gutter-md: 16px;
  --spacing-gutter-lg: 24px;
  --spacing-gutter-xl: 32px;
  --spacing-section: 40px;
  --spacing-page-margin: 16px;

  --font-display: "Newsreader", serif;
  --font-headline: "Newsreader", serif;
  --font-body: "Plus Jakarta Sans", sans-serif;
  --font-label: "Plus Jakarta Sans", sans-serif;
  --font-mono: "Source Code Pro", monospace;

  --text-display-md: 36px;
  --text-display-md--line-height: 44px;
  --text-display-md--letter-spacing: -0.5px;
  --text-display-md--font-weight: 600;

  --text-display-md-mobile: 28px;
  --text-display-md-mobile--line-height: 36px;
  --text-display-md-mobile--letter-spacing: -0.25px;
  --text-display-md-mobile--font-weight: 600;

  --text-headline-lg: 24px;
  --text-headline-lg--line-height: 32px;
  --text-headline-lg--letter-spacing: -0.2px;
  --text-headline-lg--font-weight: 600;

  --text-headline-md: 18px;
  --text-headline-md--line-height: 26px;
  --text-headline-md--letter-spacing: 0px;
  --text-headline-md--font-weight: 700;

  --text-body-lg: 16px;
  --text-body-lg--line-height: 24px;
  --text-body-lg--letter-spacing: 0px;
  --text-body-lg--font-weight: 400;

  --text-body-md: 14px;
  --text-body-md--line-height: 22px;
  --text-body-md--letter-spacing: 0px;
  --text-body-md--font-weight: 400;

  --text-label-lg: 14px;
  --text-label-lg--line-height: 20px;
  --text-label-lg--letter-spacing: 0.1px;
  --text-label-lg--font-weight: 700;

  --text-label-sm: 12px;
  --text-label-sm--line-height: 16px;
  --text-label-sm--letter-spacing: 0.2px;
  --text-label-sm--font-weight: 600;

  --text-mono-sm: 12px;
  --text-mono-sm--line-height: 16px;
  --text-mono-sm--letter-spacing: 0px;
  --text-mono-sm--font-weight: 500;

  --ease-state-change: ease-out;
  --ease-surface-enter: cubic-bezier(0.2, 0, 0, 1);
  --ease-surface-exit: cubic-bezier(0.3, 0, 1, 1);
}

@utility duration-state-change { transition-duration: 120ms; }
@utility duration-surface-enter { transition-duration: 280ms; }
@utility duration-surface-exit { transition-duration: 180ms; }
@utility rounded { border-radius: 12px; }
#text-input:focus { outline: none; box-shadow: none; }
/* Selagi font ikon (Google, ±3 MB) belum termuat, nama ikonnya ("home", "insights") jangan bocor jadi teks */
.material-symbols-outlined { display: inline-block; width: 1em; overflow: hidden; white-space: nowrap; line-height: 1; visibility: hidden; }
.ikon-siap .material-symbols-outlined:not(.invisible) { visibility: visible; }
/* Nav bawah (nav.js): selalu paling depan (z-index 45), tidak pernah ikut fade saat pindah halaman.
   Lingkaran item aktif digeser dengan transform (GPU); cincin sewarna latar membentuk lekukan. --i = urutan item aktif (0, 1, 2). */
#nav-bawah { position: fixed !important; left: 0; right: 0; bottom: 0; z-index: 45 !important; margin: 0 !important; padding: 0 !important;
  background: transparent !important; border: 0 !important; backdrop-filter: none !important; pointer-events: none; }
#nav-bawah .nav-takik { pointer-events: auto; }
/* Sebelum nav.js mengisi #nav-bawah, bar putihnya sudah tampil di frame pertama: nav tidak pernah 'muncul belakangan' saat pindah halaman */
#nav-bawah:empty { height: calc(3.5rem + env(safe-area-inset-bottom)); background: #FFFFFF !important; box-shadow: 0 -6px 20px -12px rgba(11, 33, 73, 0.22); }
.dark #nav-bawah:empty { background: #152D4F !important; }
/* Tinggi nav 3.5rem + tonjolan lingkaran Curhat (1.35rem + cincin 5px = ~5.16rem): beri ruang 5.75rem agar garis kolom ketik tidak tertimpa */
#bottom-dock { padding-bottom: calc(5.75rem + env(safe-area-inset-bottom)) !important; background: transparent !important; pointer-events: none; }
#bottom-dock > form { pointer-events: auto; }
.nav-takik { position: relative; display: grid; grid-template-columns: repeat(3, 1fr); width: 100%; height: calc(3.5rem + env(safe-area-inset-bottom));
  padding-bottom: env(safe-area-inset-bottom); background: #FFFFFF; box-shadow: 0 -6px 20px -12px rgba(11, 33, 73, 0.22); }
.dark .nav-takik { background: #152D4F; }
.takik-rel { position: absolute; top: 0; left: 0; width: calc(100% / 3); height: 0; transform: translateX(calc(var(--i, 1) * 100%));
  transition: transform 240ms cubic-bezier(0.22, 1, 0.36, 1); will-change: transform; }
.takik-bulat { position: absolute; z-index: 2; top: -1.35rem; left: 50%; width: 3rem; height: 3rem; margin-left: -1.5rem; border-radius: 999px;
  display: grid; place-items: center; color: #FFFFFF; background: linear-gradient(135deg, #0F3875, #006A62);
  box-shadow: 0 0 0 5px #F8F9FF, 0 10px 20px -8px rgba(15, 56, 117, 0.7); }
.dark .takik-bulat { background: linear-gradient(135deg, #3A68B0, #00897B); box-shadow: 0 0 0 5px #0B1C30, 0 10px 20px -8px rgba(0, 0, 0, 0.6); }
.takik-item { position: relative; z-index: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 2px;
  height: 3.5rem; padding-bottom: 0.45rem; color: #44474E; transition: color 200ms ease; }
.dark .takik-item { color: #C4C6CF; }
.takik-item .nav-ikon { width: 22px; height: 22px; transition: opacity 180ms ease; }
.takik-bulat .nav-ikon { width: 24px; height: 24px; }
.takik-item[aria-current] { color: #0F3875; }
.dark .takik-item[aria-current] { color: #AFC6FF; }
.takik-item[aria-current] .nav-ikon { opacity: 0; }
.nav-takik.tanpa-geser .takik-rel { transition: none; }
html.ketik #nav-bawah { visibility: hidden; }
html.ketik #bottom-dock { padding-bottom: 0.5rem !important; }
@media (min-width: 768px) {
  .nav-takik { padding-left: calc(50% - 21rem); padding-right: calc(50% - 21rem); }
  .takik-rel { left: calc(50% - 21rem); width: calc(42rem / 3); }
  #bottom-dock { padding-bottom: calc(6rem + env(safe-area-inset-bottom)) !important; }
}
@media (prefers-reduced-motion: reduce) { .takik-rel, .takik-item, .takik-item .nav-ikon { transition: none; } }
/* Transisi halaman ruang: hanya konten di belakang navbar yang fade keluar/masuk; #nav-bawah diam paling depan. */
html { background: #F8F9FF; } html.dark { background: #0B1C30; }
:is(body > header, body > main, #workspace) { transition: opacity 280ms cubic-bezier(0.22, 1, 0.36, 1); }
html.tunggu-aset:not(.halaman-siap) :is(body > header, body > main, #workspace) { opacity: 0; }
html.pindah-keluar :is(body > header, body > main, #workspace) { opacity: 0 !important; transition: opacity 180ms cubic-bezier(0.4, 0, 0.2, 1) !important; pointer-events: none !important; }
@media (prefers-reduced-motion: reduce) { :is(body > header, body > main, #workspace) { transition: none !important; } }
/* HP lemah (kelas hemat): kaca buram mahal saat menggulir, ganti latar padat */
.hemat .backdrop-blur { -webkit-backdrop-filter: none !important; backdrop-filter: none !important; }
`;

const scanner = new Scanner({
  sources: [{ base: ruangDir, pattern: "*.{html,js}", negated: false }],
});
const candidates = scanner.scan();

const compiler = await compile(cssSource, {
  base: root,
  onDependency: () => {},
});

const raw = compiler.build(candidates);
const optimized = optimize(raw, { minify: true });
const outPath = path.join(ruangDir, "ruang.css");
writeFileSync(outPath, optimized.code, "utf8");
console.log(`Built ${outPath} (${Buffer.byteLength(optimized.code)} bytes, ${candidates.length} candidates)`);

// Font ikon: unduh hanya ikon yang dipakai (±10 KB, bukan ±1,1 MB), penting untuk HP lemah & internet lambat.
// Daftar dibaca ulang dari html/js tiap build, jadi ikon baru otomatis ikut.
const berkas = readdirSync(ruangDir).filter((f) => /\.(html|js)$/.test(f));
const ikon = new Set(["home"]); // dipakai nav.js untuk mengecek font sudah siap
for (const f of berkas) {
  const isi = readFileSync(path.join(ruangDir, f), "utf8");
  for (const m of isi.matchAll(/material-symbols-outlined[^>]*>([a-z0-9_]+)</g)) ikon.add(m[1]);
  for (const m of isi.matchAll(/material-symbols-outlined[^']*',\s*'([a-z0-9_]+)'/g)) ikon.add(m[1]);
  for (const m of isi.matchAll(/\bikon:\s*'([a-z0-9_]+)'/g)) ikon.add(m[1]);
}
const namaIkon = [...ikon].sort().join(",");
const tautanIkon = /(family=Material\+Symbols\+Outlined:[^"&]*)(?:&amp;icon_names=[a-z0-9_,]*)?/g;
for (const f of berkas.filter((f) => f.endsWith(".html"))) {
  const p = path.join(ruangDir, f);
  const isi = readFileSync(p, "utf8");
  const baru = isi.replace(tautanIkon, `$1&amp;icon_names=${namaIkon}`);
  if (baru !== isi) writeFileSync(p, baru, "utf8");
}
console.log(`Font ikon: ${ikon.size} ikon (${namaIkon})`);
