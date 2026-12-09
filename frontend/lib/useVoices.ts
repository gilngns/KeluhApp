"use client";

import { useEffect, useState } from "react";
import { canSpeak, chosenVoice, localIndonesianVoices, onVoicesChanged } from "./speech";

export function useVoices() {
  const [state, setState] = useState<{ supported: boolean; voices: SpeechSynthesisVoice[]; current?: SpeechSynthesisVoice }>({
    supported: false,
    voices: [],
  });

  useEffect(() => {
    const update = () => setState({ supported: canSpeak(), voices: localIndonesianVoices(), current: chosenVoice() });
    update();
    return onVoicesChanged(update);
  }, []);

  return { ...state, refresh: () => setState({ supported: canSpeak(), voices: localIndonesianVoices(), current: chosenVoice() }) };
}
