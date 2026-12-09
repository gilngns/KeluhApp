"use client";

import { useEffect, useState } from "react";

interface InstallEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

type EarlyWindow = Window & { __keluhPasang?: InstallEvent };

export type InstallStatus = "installed" | "available" | "ios" | "manual" | "unknown";
export type PromptRequest = { fromStartStory?: boolean; phoneOnly?: boolean };

let deferred: InstallEvent | null = null;
let installedNow = false;
let captured = false;
const listeners = new Set<() => void>();
const promptListeners = new Set<(req: PromptRequest) => void>();
const notify = () => listeners.forEach((f) => f());

function peekEarlyPrompt(): InstallEvent | null {
  if (typeof window === "undefined") return null;
  return (window as EarlyWindow).__keluhPasang ?? null;
}

function clearEarlyPrompt() {
  if (typeof window !== "undefined") {
    (window as EarlyWindow).__keluhPasang = undefined;
  }
}

export function hasInstallPrompt(): boolean {
  return Boolean(deferred || peekEarlyPrompt());
}

export function isMobileDevice(): boolean {
  if (typeof window === "undefined") return false;
  const ua = navigator.userAgent;
  return (
    window.matchMedia("(hover: none) and (pointer: coarse)").matches ||
    /android|iphone|ipad|ipod/i.test(ua) ||
    (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1)
  );
}

export function isLocalHost(): boolean {
  return typeof window !== "undefined" && /^(localhost|127\.0\.0\.1|\[::1\])$/.test(window.location.hostname);
}

export function openInstallAlert(req: PromptRequest = {}) {
  promptListeners.forEach((fn) => fn(req));
}

export function onInstallAlert(fn: (req: PromptRequest) => void) {
  promptListeners.add(fn);
  return () => {
    promptListeners.delete(fn);
  };
}

export function captureInstallEvents() {
  if (captured) return;
  captured = true;
  const awal = peekEarlyPrompt();
  if (awal) {
    deferred = awal;
    notify();
  }
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferred = e as InstallEvent;
    notify();
  });
  window.addEventListener("appinstalled", () => {
    deferred = null;
    clearEarlyPrompt();
    installedNow = true;
    notify();
  });
  window.addEventListener(
    "click",
    (e) => {
      const a = (e.target as Element | null)?.closest?.('a[href^="/ruang/"]');
      if (!a) return;
      if (!isMobileDevice() && !isLocalHost()) {
        e.preventDefault();
        e.stopImmediatePropagation();
        openInstallAlert({ phoneOnly: true });
        return;
      }
      if (!isMobileDevice() || a.getAttribute("href") !== "/ruang/index.html" || a.hasAttribute("data-bypass-install") || installedNow || isStandalone() || e.ctrlKey || e.metaKey || e.shiftKey) {
        return;
      }
      e.preventDefault();
      e.stopImmediatePropagation();
      const ev = deferred || peekEarlyPrompt();
      if (!ev) {
        openInstallAlert({ fromStartStory: true });
        return;
      }
      deferred = null;
      clearEarlyPrompt();
      notify();
      ev.prompt()
        .then(() => ev.userChoice)
        .then(({ outcome }) => {
          if (outcome === "accepted") {
            installedNow = true;
            notify();
            location.href = "/ruang/index.html";
          } else {
            openInstallAlert({ fromStartStory: true });
          }
        })
        .catch(() => {
          openInstallAlert({ fromStartStory: true });
        });
    },
    true,
  );
}

function isStandalone() {
  return (
    window.matchMedia("(display-mode: standalone), (display-mode: fullscreen)").matches ||
    (navigator as Navigator & { standalone?: boolean }).standalone === true
  );
}

function isIos() {
  const ua = navigator.userAgent;
  return /iphone|ipad|ipod/i.test(ua) || (/macintosh/i.test(ua) && navigator.maxTouchPoints > 1);
}

function status(): InstallStatus {
  if (installedNow || isStandalone()) return "installed";
  if (deferred || peekEarlyPrompt()) return "available";
  if (isIos()) return "ios";
  return "manual";
}

export function useInstall() {
  const [s, setS] = useState<InstallStatus>("unknown");
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const update = () => setS(status());
    update();
    setIsMobile(isMobileDevice());
    listeners.add(update);
    return () => {
      listeners.delete(update);
    };
  }, []);

  const install = async () => {
    const ev = deferred || peekEarlyPrompt();
    if (!ev) return false;
    deferred = null;
    clearEarlyPrompt();
    await ev.prompt();
    const { outcome } = await ev.userChoice;
    if (outcome === "accepted") installedNow = true;
    notify();
    return outcome === "accepted";
  };

  return { status: s, install, isMobile };
}
