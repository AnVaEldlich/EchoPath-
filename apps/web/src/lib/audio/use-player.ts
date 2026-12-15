"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/** What to play: a recorded file when there is one, otherwise the browser voice (ADR 0008). */
export type AudioSource = { text: string; voice: string; url?: string | null };

const WORDS_PER_SECOND = 2.5;

/** "en-US-AvaNeural" -> "en-US". */
export function localeOf(voice: string) {
  return voice.split("-").slice(0, 2).join("-");
}

/** Character offset where each word starts. */
export function wordStarts(text: string) {
  return Array.from(text.matchAll(/\S+/g), (match) => match.index);
}

/** Index of the word that contains `charIndex`. */
export function wordAt(starts: number[], charIndex: number) {
  let index = 0;
  while (index + 1 < starts.length && starts[index + 1] <= charIndex) index += 1;
  return index;
}

function pickVoice(lang: string) {
  const voices = window.speechSynthesis.getVoices();
  const same = voices.filter((voice) => voice.lang.replace("_", "-").toLowerCase() === lang.toLowerCase());
  return (
    same.find((voice) => /natural|online|google/i.test(voice.name)) ??
    same[0] ??
    voices.find((voice) => voice.lang.toLowerCase().startsWith(lang.slice(0, 2).toLowerCase()))
  );
}

type Session = { stop: () => void; keep?: unknown };

/**
 * Plays exercise audio and reports which word is being spoken (for karaoke highlighting) and
 * how many seconds were listened to (the basis of the listening hours).
 */
export function usePlayer({ onListened }: { onListened?: (seconds: number) => void } = {}) {
  const [playing, setPlaying] = useState(false);
  const [wordIndex, setWordIndex] = useState<number | null>(null);
  const session = useRef<Session | null>(null);
  const onListenedRef = useRef(onListened);

  useEffect(() => {
    onListenedRef.current = onListened;
  });

  useEffect(() => {
    // Chrome loads the voice list lazily; asking early makes it ready for the first play.
    if ("speechSynthesis" in window) window.speechSynthesis.getVoices();
    return () => session.current?.stop();
  }, []);

  const stop = useCallback(() => session.current?.stop(), []);

  const play = useCallback((source: AudioSource, rate = 1) => {
    session.current?.stop();
    const starts = wordStarts(source.text);
    const startedAt = performance.now();
    let finished = false;
    let sawBoundary = false;

    const finish = () => {
      if (finished) return;
      finished = true;
      window.clearInterval(estimate);
      session.current = null;
      setPlaying(false);
      setWordIndex(null);
      onListenedRef.current?.((performance.now() - startedAt) / 1000);
    };
    // Not every voice reports word boundaries: estimate the word from the elapsed time.
    const perWord = 1 / (WORDS_PER_SECOND * rate);
    const estimate = window.setInterval(() => {
      if (sawBoundary) return;
      const elapsed = (performance.now() - startedAt) / 1000;
      setWordIndex(Math.min(starts.length - 1, Math.floor(elapsed / perWord)));
    }, 120);

    setPlaying(true);
    setWordIndex(0);

    if (source.url) {
      const audio = new Audio(source.url);
      audio.playbackRate = rate;
      audio.onended = finish;
      audio.onerror = finish;
      session.current = {
        stop: () => {
          audio.pause();
          finish();
        },
      };
      audio.play().catch(finish);
      return;
    }
    if (!("speechSynthesis" in window)) {
      finish();
      return;
    }
    const utterance = new SpeechSynthesisUtterance(source.text);
    utterance.lang = localeOf(source.voice);
    utterance.rate = rate;
    const voice = pickVoice(utterance.lang);
    if (voice) utterance.voice = voice;
    utterance.onboundary = (event) => {
      if (event.name && event.name !== "word") return;
      sawBoundary = true;
      setWordIndex(wordAt(starts, event.charIndex));
    };
    utterance.onend = finish;
    utterance.onerror = finish;
    // `keep` holds the utterance: Chrome drops events of utterances that get garbage collected.
    session.current = {
      keep: utterance,
      stop: () => {
        window.speechSynthesis.cancel();
        finish();
      },
    };
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(utterance);
  }, []);

  return { play, stop, playing, wordIndex };
}

export type Player = ReturnType<typeof usePlayer>;
