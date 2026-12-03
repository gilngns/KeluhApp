// On-device speech-to-text: Whisper via transformers.js (WASM) in a worker. Audio never leaves the device.
// Messages in:  { type: 'load' } | { type: 'transcribe', id, audio: Float32Array (16 kHz mono) }
// Messages out: { type: 'ready' } | { type: 'progress', pct } | { type: 'status', text } | { type: 'result', id, text } | { type: 'error', id?, message }
import { pipeline } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2';

const MODEL = 'onnx-community/whisper-base'; // downloaded once then cached by the browser
let loading = null;
let lastPct = -1;

// GPU fp16 makes the encoder faster; without f16 fall back to q8 wasm (~77 MB instead of ~136 MB fp32).
async function options() {
  const adapter = navigator.gpu && (await navigator.gpu.requestAdapter().catch(() => null));
  if (!adapter || !adapter.features.has('shader-f16')) return { device: 'wasm', dtype: 'q8' };
  return {
    device: { encoder_model: 'webgpu', decoder_model_merged: 'wasm' },
    dtype: { encoder_model: 'fp16', decoder_model_merged: 'q8' },
  };
}

function reportProgress(p) {
  if (!p) return;
  if (p.status === 'progress_total' && typeof p.progress === 'number') {
    const pct = Math.min(99, Math.max(0, Math.round(p.progress)));
    if (pct !== lastPct) {
      lastPct = pct;
      postMessage({ type: 'progress', pct });
    }
  } else if (p.status === 'ready') {
    postMessage({ type: 'status', text: 'Menyiapkan pengenal suara…' });
  }
}

function load() {
  if (!loading) {
    postMessage({ type: 'status', text: 'Mengunduh pengenal suara…' });
    loading = options().then((opts) => pipeline('automatic-speech-recognition', MODEL, {
      ...opts,
      progress_callback: reportProgress,
    })).then(async (pipe) => {
      postMessage({ type: 'status', text: 'Memanaskan pengenal suara…' });
      // the first run compiles GPU shaders (~4 s); do it on silence now so the first live caption is quick
      await pipe(new Float32Array(16000), { language: 'indonesian', task: 'transcribe' });
      postMessage({ type: 'ready' });
      return pipe;
    }).catch((err) => {
      loading = null; // allow a retry next time (e.g. was offline)
      throw err;
    });
  }
  return loading;
}

onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.type === 'load') {
      await load();
    } else if (m.type === 'transcribe') {
      const pipe = await load();
      const longAudio = m.audio.length > 16000 * 25;
      const out = await pipe(m.audio, {
        language: 'indonesian',
        task: 'transcribe',
        chunk_length_s: longAudio ? 20 : 0,
        stride_length_s: longAudio ? 4 : 0,
        temperature: 0,
        repetition_penalty: 1.15,
        no_repeat_ngram_size: 3,
        max_new_tokens: m.live ? 48 : 160,
      });
      // Whisper sometimes emits sound tags like "[Musik]" or "(tertawa)"; they are not speech
      const text = (out.text || '').replace(/\[[^\]]*\]|\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim();
      // tanpa huruf/angka (mis. "...") = tidak ada ucapan yang tertangkap
      postMessage({ type: 'result', id: m.id, text: /[\p{L}\p{N}]/u.test(text) ? text : '' });
    }
  } catch (err) {
    postMessage({ type: 'error', id: m.id, message: String((err && err.message) || err) });
  }
};
