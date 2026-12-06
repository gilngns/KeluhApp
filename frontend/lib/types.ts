// Bentuk data /api/about, dipakai halaman /tentang/.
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
  whisper: { model: string; compute: string; cloud?: string | null };
  llm: { model: string; online?: boolean; cloud?: boolean; fallback?: string };
  tts?: { model: string; online: boolean };
  session_ttl_minutes: number;
  distortions: { id: string; name: string; short: string; question: string }[];
}
