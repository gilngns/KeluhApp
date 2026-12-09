
const PREF_KEY = "keluh-app.suara";
const FEMALE_HINT = /damayanti|gadis|female|wanita|perempuan|siti|ayu|indah|ratna/i;

export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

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

export function chosenVoice(): SpeechSynthesisVoice | undefined {
  const voices = localIndonesianVoices();
  const pref = preferredVoiceURI();
  return (
    voices.find((v) => v.voiceURI === pref) ??
    voices.find((v) => FEMALE_HINT.test(v.name)) ??
    voices[0]
  );
}

export function onVoicesChanged(cb: () => void): () => void {
  if (!canSpeak()) return () => undefined;
  window.speechSynthesis.addEventListener("voiceschanged", cb);
  return () => window.speechSynthesis.removeEventListener("voiceschanged", cb);
}

export function speak(text: string, onEnd?: () => void): void {
  if (!canSpeak()) return;
  const voice = chosenVoice();
  if (!voice) {
    onEnd?.();
    return;
  }
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.voice = voice;
  u.lang = voice.lang;
  u.rate = 0.95;
  u.pitch = 1;
  u.onend = () => onEnd?.();
  u.onerror = () => onEnd?.();
  window.speechSynthesis.speak(u);
}
