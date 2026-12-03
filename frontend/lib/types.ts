export type EmotionKey = "neutral" | "happy" | "sad" | "angry" | "fear" | "disgust" | "surprise";

export interface TimelinePoint {
  t: number;
  stress: number;
  emotion: EmotionKey;
  silent: boolean;
}

export interface VocalResult {
  stress: number;
  emotions: Record<EmotionKey, number>;
  dominant: EmotionKey;
  dominant_label: string;
  timeline: TimelinePoint[];
  source: "model" | "heuristic";
  /** Detik suara yang dianalisis (hening di awal/akhir sudah dipotong). */
  duration: number;
  /** Detik hening di awal yang dipotong; `timeline[].t` relatif ke audio terpotong, tambah offset untuk waktu rekaman. */
  offset: number;
  /** Panjang rekaman asli (detik). */
  recorded: number;
  /** Panjang jendela analisis per titik grafik (detik). */
  window: number;
}

export interface Transcript {
  text: string;
  segments: { start: number; end: number; text: string }[];
  language: string | null;
}

export interface Finding {
  distortion: string;
  name: string;
  short: string;
  question: string;
  quote: string;
  start: number;
  end: number;
  explanation: string;
  reframe: string;
  source: "llm" | "pattern";
}

export interface Reframe {
  source: "llm" | "fallback";
  summary: string;
  text_negativity: number;
  findings: Finding[];
  reflection_question: string;
  small_step: string;
  risk: boolean;
  spend_shield: { trigger: string; alternative: string } | null;
}

export type Level = "rendah" | "sedang" | "tinggi";

/** Rem jeda belanja impulsif (backend/app/scoring.py: spend_shield). */
export interface SpendShield {
  level: Level;
  active: boolean;
  pause_minutes: number;
  trigger: string;
  alternative: string;
  questions: string[];
}

export interface Mirror {
  vocal: number;
  text: number;
  gap: number;
  kind: "voice_higher" | "words_higher" | "aligned_high" | "aligned_low" | "aligned";
  vocal_level: Level;
  text_level: Level;
  insight: string;
  /** Skor Stres Akhir = 0,20 × suara + 0,80 × kata */
  final: number;
  final_level: Level;
  weights: { voice: number; text: number };
  shield: SpendShield;
}

export interface Support {
  title: string;
  message: string;
  contacts: { name: string; value: string; href: string }[];
}

export interface AnalyzeResponse {
  vocal: VocalResult;
  transcript: Transcript;
  crisis: boolean;
  support: Support | null;
}

export interface ReframeResponse {
  reframe: Reframe;
  mirror: Mirror;
  crisis: boolean;
  support: Support | null;
}

/** "Pesan untukmu": balasan singkat dari teman, dibacakan ElevenLabs atau F5-TTS lokal. Teks & suara tiba bersamaan. */
export type VoiceStatus = "none" | "writing" | "speaking" | "ready" | "text_only" | "failed" | "off";

export interface VoiceState {
  status: VoiceStatus;
  /** kosong sampai suaranya siap (atau pasti tidak ada suara) */
  sentences: { emosi: "sedih" | "netral" | "hangat" | "senang"; text: string }[];
  /** berapa kalimat yang sudah bersuara (untuk progres) */
  ready: number;
  total: number;
}

export interface EmotionMetrics {
  accuracy: number;
  macro_f1: number;
  cv: string;
  cv_folds?: number;
  n_speakers: number;
  n_files?: number;
  datasets?: string[];
  augment?: boolean;
  labels?: string[];
  confusion?: number[][];
  per_class_f1?: Record<string, number>;
  compared?: Record<string, { accuracy: number; macro_f1: number }>;
  cross_lingual_id?: CrossLingual;
}

export interface LangScore {
  accuracy: number;
  macro_f1: number;
  n_test: number;
}

/** Uji pada suara berbahasa Indonesia (lihat backend/ml/train_emotion.py). */
export interface CrossLingual {
  datasets: string[];
  n_files: number;
  n_speakers: number;
  labels: string[];
  chance: number;
  en_only: LangScore;
  combined: LangScore | null;
}

export interface About {
  emotion: { source: "model" | "heuristic"; model_name?: string; trained_at?: string; n_features?: number; metrics?: EmotionMetrics };
  features: { count: number; version: string };
  whisper: { model: string; compute: string };
  llm: { model: string; online: boolean };
  tts?: { model: string; online: boolean };
  session_ttl_minutes: number;
  distortions: { id: string; name: string; short: string; question: string }[];
}
