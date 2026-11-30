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
  duration: number;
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
}

export interface Mirror {
  vocal: number;
  text: number;
  gap: number;
  kind: "voice_higher" | "words_higher" | "aligned_high" | "aligned_low" | "aligned";
  vocal_level: string;
  text_level: string;
  insight: string;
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
  session_ttl_minutes: number;
  distortions: { id: string; name: string; short: string; question: string }[];
}
