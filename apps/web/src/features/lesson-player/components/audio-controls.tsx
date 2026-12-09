"use client";

import { Snail, Square, Volume2 } from "lucide-react";

import type { Player } from "@/lib/audio/use-player";
import { cn } from "@/lib/utils";

import { type AudioSpec } from "../exercises/types";
import { SpokenText } from "./spoken-text";

type AudioControlsProps = {
  player: Player;
  audio: AudioSpec;
  url: string | null;
  /** Show the transcript (always after checking, so every audio has its text). */
  showText: boolean;
  slowRate?: number;
};

/** Big speaker button plus a slow replay, with the transcript when it may be shown. */
export function AudioControls({ player, audio, url, showText, slowRate = 0.7 }: AudioControlsProps) {
  const source = { ...audio, url };
  return (
    <div className="flex flex-col items-center gap-4">
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={() => (player.playing ? player.stop() : player.play(source))}
          aria-label={player.playing ? "Stop audio" : "Play audio"}
          className="grid size-20 place-items-center rounded-3xl bg-primary text-primary-foreground shadow-[0_5px_0_var(--color-primary-shadow)] transition-transform outline-none focus-visible:ring-4 focus-visible:ring-ring/50 active:translate-y-1 active:shadow-none"
        >
          {player.playing ? <Square className="size-8" aria-hidden /> : <Volume2 className="size-10" aria-hidden />}
        </button>
        <button
          type="button"
          onClick={() => player.play(source, slowRate)}
          aria-label="Play slowly"
          className={cn(
            "grid size-14 place-items-center rounded-2xl border-2 bg-card text-primary shadow-[0_4px_0_var(--color-border)] transition-transform outline-none focus-visible:ring-4 focus-visible:ring-ring/50 active:translate-y-1 active:shadow-none",
          )}
        >
          <Snail className="size-7" aria-hidden />
        </button>
      </div>
      {showText ? (
        <SpokenText text={audio.text} activeIndex={player.wordIndex} className="text-center text-lg" />
      ) : null}
    </div>
  );
}
