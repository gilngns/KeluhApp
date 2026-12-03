// On-device speech-to-text: Whisper via transformers.js (WASM) in a worker. Audio never leaves the device.
// Messages in:  { type: 'load' } | { type: 'transcribe', id, audio: Float32Array (16 kHz mono) }
// Messages out: { type: 'ready' } | { type: 'result', id, text } | { type: 'error', id?, message }
import { pipeline } from 'https://cdn.jsdelivr.net/npm/@huggingface/transformers@4.3.2';

const MODEL = 'onnx-community/whisper-base'; // downloaded once then cached by the browser
let loading = null;

// GPU makes the heavy encoder ~realtime; the small decoder stays on CPU. No WebGPU -> all CPU (slower).
async function options() {
  const adapter = navigator.gpu && (await navigator.gpu.requestAdapter().catch(() => null));
  if (!adapter) return { device: 'wasm', dtype: 'q8' }; // ~77 MB
  return {
    device: { encoder_model: 'webgpu', decoder_model_merged: 'wasm' },
    dtype: { encoder_model: adapter.features.has('shader-f16') ? 'fp16' : 'fp32', decoder_model_merged: 'q8' }, // ~95 MB (fp16)
  };
}

function load() {
  if (!loading) {
    loading = options().then((opts) => pipeline('automatic-speech-recognition', MODEL, opts)).then(async (pipe) => {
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
      const out = await pipe(m.audio, { language: 'indonesian', task: 'transcribe', chunk_length_s: 30, stride_length_s: 5 });
      // Whisper sometimes emits sound tags like "[Musik]" or "(tertawa)"; they are not speech
      const text = (out.text || '').replace(/\[[^\]]*\]|\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim();
      // tanpa huruf/angka (mis. "...") = tidak ada ucapan yang tertangkap
      postMessage({ type: 'result', id: m.id, text: /[\p{L}\p{N}]/u.test(text) ? text : '' });
    }
  } catch (err) {
    postMessage({ type: 'error', id: m.id, message: String((err && err.message) || err) });
  }
};
