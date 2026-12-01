// Pembaca suara browser (Web Speech Synthesis).
//
// PRIVASI: hanya memakai suara yang diproses di perangkat (`localService === true`). Suara "online"
// (mis. "Google Bahasa Indonesia" di Chrome laptop, "Microsoft Gadis Online (Natural)" di Edge) mengirim
// teks ke server Google/Microsoft, padahal teks yang dibacakan bisa berisi kutipan curhatan. Jadi suara
// online tidak pernah dipakai; bila tidak ada suara Indonesia lokal, tombol dengar disembunyikan.

const PREF_KEY = "echomirror.suara";
// Nama suara perempuan Indonesia yang umum (iOS/macOS: Damayanti; beberapa Android/Windows memakai nama lain).
const FEMALE_HINT = /damayanti|gadis|female|wanita|perempuan|siti|ayu|indah|ratna/i;

export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

/** Suara Bahasa Indonesia yang diproses di perangkat ini. */
export function localIndonesianVoices(): SpeechSynthesisVoice[] {
  if (!canSpeak()) return [];
  return window.speechSynthesis
    .getVoices()
    .filter((v) => v.localService && v.lang.toLowerCase().replace("_", "-").startsWith("id"));
}

export function preferredVoiceURI(): string | null {
  try {
    return window.localStorage.getItem(PREF_KEY);
  } catch {
    return null;
  }
}

export function setPreferredVoice(uri: string | null) {
  try {
    if (uri) window.localStorage.setItem(PREF_KEY, uri);
    else window.localStorage.removeItem(PREF_KEY);
  } catch {
    /* abaikan */
  }
}

/** Pilihan pengguna bila ada; jika tidak, utamakan suara perempuan lokal; jika tidak ada, suara lokal pertama. */
export function chosenVoice(): SpeechSynthesisVoice | undefined {
  const voices = localIndonesianVoices();
  const pref = preferredVoiceURI();
  return (
    voices.find((v) => v.voiceURI === pref) ??
    voices.find((v) => FEMALE_HINT.test(v.name)) ??
    voices[0]
  );
}

/** Daftar suara dimuat asinkron di banyak browser: panggil cb setiap daftarnya berubah. */
export function onVoicesChanged(cb: () => void): () => void {
  if (!canSpeak()) return () => undefined;
  window.speechSynthesis.addEventListener("voiceschanged", cb);
  return () => window.speechSynthesis.removeEventListener("voiceschanged", cb);
}

export function speak(text: string, onEnd?: () => void): void {
  if (!canSpeak()) return;
  const voice = chosenVoice();
  if (!voice) {
    onEnd?.(); // tanpa suara lokal: jangan biarkan browser memakai suara online
    return;
  }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.voice = voice;
  u.lang = voice.lang;
  u.rate = 0.95; // sedikit lebih pelan: lebih menenangkan
  u.pitch = 1;
  u.onend = () => onEnd?.();
  u.onerror = () => onEnd?.();
  window.speechSynthesis.speak(u);
}

export function stopSpeaking(): void {
  if (canSpeak()) window.speechSynthesis.cancel();
}
