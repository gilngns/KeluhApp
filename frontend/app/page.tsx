"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Dashboard from "@/components/Dashboard";
import ProcessingStage from "@/components/ProcessingStage";
import RecordStage from "@/components/RecordStage";
import * as api from "@/lib/api";
import type { Mirror, Reframe, Support, Transcript, VocalResult } from "@/lib/types";
import { MIN_SECONDS } from "@/lib/useRecorder";

type Stage = "record" | "processing" | "result" | "ended";

interface Result {
  sessionId: string;
  /** naik setiap analisis kata selesai (termasuk "coba lagi") → pesan untukmu dimuat ulang */
  reframeRun: number;
  createdAt: Date;
  vocal: VocalResult;
  transcript: Transcript;
  reframe: Reframe | null;
  mirror: Mirror | null;
  reframeError: string | null;
  crisis: boolean;
  support: Support | null;
}

export default function Home() {
  const [stage, setStage] = useState<Stage>("record");
  const [notice, setNotice] = useState<string | null>(null);
  const [result, setResult] = useState<Result | null>(null);
  const [ending, setEnding] = useState(false);
  const sessionRef = useRef<string | null>(null);

  // Tutup tab = akhiri sesi (best effort; TTL server tetap jadi pengaman)
  useEffect(() => {
    const onHide = () => {
      if (sessionRef.current) api.endSession(sessionRef.current, { keepalive: true }).catch(() => undefined);
    };
    window.addEventListener("pagehide", onHide);
    return () => window.removeEventListener("pagehide", onHide);
  }, []);

  const ensureSession = async (fresh = false) => {
    if (!sessionRef.current || fresh) sessionRef.current = (await api.createSession()).session_id;
    return sessionRef.current;
  };

  const runReframe = useCallback(async (sid: string) => {
    setResult((r) => (r ? { ...r, reframeError: null } : r));
    try {
      const res = await api.reframe(sid);
      setResult((r) =>
        r
          ? {
              ...r,
              reframe: res.reframe,
              mirror: res.mirror,
              crisis: r.crisis || res.crisis,
              support: res.support ?? r.support,
              reframeRun: r.reframeRun + 1,
            }
          : r,
      );
    } catch (e) {
      const msg = e instanceof api.ApiError ? e.message : "Analisis pola pikir gagal.";
      setResult((r) => (r ? { ...r, reframeError: msg } : r));
    }
  }, []);

  const onRecorded = useCallback(
    async (blob: Blob, seconds: number) => {
      if (seconds < MIN_SECONDS) {
        setNotice(`Rekamannya baru ${Math.round(seconds)} detik. Coba ceritakan sedikit lebih panjang, minimal ${MIN_SECONDS} detik.`);
        return;
      }
      setNotice(null);
      setStage("processing");
      try {
        let sid = await ensureSession();
        let res: Awaited<ReturnType<typeof api.analyze>>;
        try {
          res = await api.analyze(sid, blob);
        } catch (e) {
          if (e instanceof api.ApiError && e.status === 404) {
            sid = await ensureSession(true); // sesi kedaluwarsa -> buat baru
            res = await api.analyze(sid, blob);
          } else throw e;
        }
        setResult({
          sessionId: sid,
          reframeRun: 0,
          createdAt: new Date(),
          vocal: res.vocal,
          transcript: res.transcript,
          reframe: null,
          mirror: null,
          reframeError: null,
          crisis: res.crisis,
          support: res.support,
        });
        setStage("result");
        window.scrollTo({ top: 0 });
        void runReframe(sid);
      } catch (e) {
        setNotice(
          e instanceof api.ApiError
            ? e.message
            : !navigator.onLine
              ? "Kamu sedang offline. Analisis butuh koneksi ke server EchoMirror, jadi coba lagi saat internet tersambung."
              : "Rekaman gagal diproses. Coba sekali lagi.",
        );
        setStage("record");
      }
    },
    [runReframe],
  );

  const endSession = async () => {
    setEnding(true);
    try {
      if (sessionRef.current) await api.endSession(sessionRef.current);
    } catch {
      /* server akan tetap menghapus saat TTL habis */
    }
    sessionRef.current = null;
    setResult(null);
    setEnding(false);
    setStage("ended");
    window.scrollTo({ top: 0 });
  };

  return (
    <main className="mx-auto w-full max-w-6xl px-5 pb-16 md:px-8">
      {stage === "record" && <RecordStage onRecorded={onRecorded} notice={notice} />}
      {stage === "processing" && <ProcessingStage />}
      {stage === "result" && result && (
        <Dashboard
          {...result}
          ending={ending}
          onRetryReframe={() => sessionRef.current && runReframe(sessionRef.current)}
          onRecordAgain={() => {
            setResult(null);
            setStage("record");
          }}
          onEnd={endSession}
        />
      )}
      {stage === "ended" && (
        <section className="mx-auto max-w-lg py-20 text-center">
          <h1 className="font-display text-4xl font-semibold tracking-[-0.02em] text-ink">Sesi selesai</h1>
          <p className="mt-4 text-lg leading-relaxed text-ink-soft">
            Rekaman suara, transkrip, dan hasil analisismu sudah dihapus dari server. Yang tersisa hanya file yang kamu unduh sendiri
            dan catatan ringan di browser ini (waktu dan skor, tanpa isi cerita).
          </p>
          <button type="button" onClick={() => setStage("record")} className="btn-primary mt-8">
            Mulai sesi baru
          </button>
        </section>
      )}
    </main>
  );
}
