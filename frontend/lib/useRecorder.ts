"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export const TARGET_SECONDS = 45;
export const MAX_SECONDS = 60;
export const MIN_SECONDS = 5;
export const WARN_SECONDS = 50; // mulai beri tahu bahwa batas sudah dekat

export type RecorderState = "idle" | "requesting" | "recording" | "denied" | "unsupported";

function pickMime(): string | undefined {
  const types = ["audio/webm;codecs=opus", "audio/webm", "audio/ogg;codecs=opus", "audio/mp4"];
  return types.find((t) => typeof MediaRecorder !== "undefined" && MediaRecorder.isTypeSupported(t));
}

/**
 * Perekam audio browser (MediaRecorder + Web Audio AnalyserNode).
 * `levelRef` berisi energi suara 0–1 yang diperbarui tiap frame — dibaca langsung oleh
 * visual riak air tanpa memicu re-render React.
 */
export function useRecorder(onDone: (blob: Blob, seconds: number, autoStopped: boolean) => void) {
  const [state, setState] = useState<RecorderState>("idle");
  const [elapsed, setElapsed] = useState(0);
  const levelRef = useRef(0);

  const rec = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const ctx = useRef<AudioContext | null>(null);
  const raf = useRef<number>(0);
  const startedAt = useRef(0);
  const deadline = useRef<number | undefined>(undefined);
  const autoStopped = useRef(false);
  const chunks = useRef<Blob[]>([]);
  const doneRef = useRef(onDone);
  doneRef.current = onDone;

  const cleanup = useCallback(() => {
    cancelAnimationFrame(raf.current);
    clearTimeout(deadline.current);
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    ctx.current?.close().catch(() => undefined);
    ctx.current = null;
    levelRef.current = 0;
  }, []);

  // Komponen ditutup di tengah rekaman = batal. Lepas handler dulu: mematikan mikrofon menghentikan
  // MediaRecorder, yang tanpa ini akan ikut mengirim rekaman yang tidak jadi dikirim pengguna.
  useEffect(
    () => () => {
      const r = rec.current;
      if (r) r.onstop = r.ondataavailable = null;
      chunks.current = [];
      cleanup();
    },
    [cleanup],
  );

  const stop = useCallback(() => {
    const r = rec.current;
    if (r && r.state !== "inactive") r.stop();
  }, []);

  const stopAtLimit = useCallback(() => {
    if (rec.current?.state !== "recording") return;
    autoStopped.current = true;
    stop();
  }, [stop]);

  const start = useCallback(async () => {
    if (typeof window === "undefined" || !navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setState("unsupported");
      return;
    }
    setState("requesting");
    try {
      // AGC & noise suppression dimatikan agar dinamika nada asli (fitur vokal) tidak diratakan browser
      stream.current = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: true, noiseSuppression: false, autoGainControl: false },
      });
    } catch {
      setState("denied");
      return;
    }

    const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    ctx.current = new AC();
    const analyser = ctx.current.createAnalyser();
    analyser.fftSize = 1024;
    ctx.current.createMediaStreamSource(stream.current).connect(analyser);
    const buf = new Float32Array(analyser.fftSize);

    const mime = pickMime();
    const r = new MediaRecorder(stream.current, mime ? { mimeType: mime } : undefined);
    chunks.current = [];
    r.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
    r.onstop = () => {
      const seconds = (performance.now() - startedAt.current) / 1000;
      const blob = new Blob(chunks.current, { type: r.mimeType || mime || "audio/webm" });
      chunks.current = [];
      cleanup();
      setState("idle");
      doneRef.current(blob, seconds, autoStopped.current);
    };
    rec.current = r;
    r.start(250);
    startedAt.current = performance.now();
    autoStopped.current = false;
    // Pengatur waktu tersendiri: requestAnimationFrame berhenti di tab latar, jadi tidak bisa jadi satu-satunya batas
    deadline.current = window.setTimeout(stopAtLimit, MAX_SECONDS * 1000);
    setElapsed(0);
    setState("recording");

    let lastTick = 0;
    const loop = () => {
      analyser.getFloatTimeDomainData(buf);
      let sum = 0;
      for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i];
      const rms = Math.sqrt(sum / buf.length);
      // halus: naik cepat, turun pelan
      const target = Math.min(1, rms * 6);
      levelRef.current += (target - levelRef.current) * (target > levelRef.current ? 0.5 : 0.08);
      const now = performance.now();
      const secs = (now - startedAt.current) / 1000;
      if (now - lastTick > 200) {
        lastTick = now;
        setElapsed(secs);
      }
      if (secs >= MAX_SECONDS) {
        stopAtLimit();
        return;
      }
      raf.current = requestAnimationFrame(loop);
    };
    raf.current = requestAnimationFrame(loop);
  }, [cleanup, stopAtLimit]);

  return { state, elapsed, levelRef, start, stop };
}
