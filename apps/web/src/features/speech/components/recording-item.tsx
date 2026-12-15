"use client";

import { Download, Loader2, Play, Share2, Trash2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api";

import { type Recording, fetchRecordingUrl, useDeleteRecording } from "../api/use-recordings";

const TYPE_LABELS: Record<string, string> = {
  listen_and_repeat: "Listen and repeat",
  shadowing: "Shadowing",
  speak_prompt: "Speaking prompt",
  listen_and_answer: "Listen and answer",
};

function clock(seconds: number) {
  const whole = Math.round(seconds);
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}

function day(iso: string) {
  return new Intl.DateTimeFormat("en", { dateStyle: "medium" }).format(new Date(iso));
}

function failure(error: unknown) {
  return error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
}

function saveAs(url: string) {
  // The URL answers with "attachment", so the browser saves it and stays on this page.
  const link = document.createElement("a");
  link.href = url;
  link.rel = "noopener";
  document.body.append(link);
  link.click();
  link.remove();
}

/** One saved recording: listen, download, share or delete it. */
export function RecordingItem({ recording }: { recording: Recording }) {
  const [url, setUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState<"play" | "download" | "share" | null>(null);
  const [confirming, setConfirming] = useState(false);
  const remove = useDeleteRecording();

  const play = async () => {
    setBusy("play");
    try {
      setUrl((await fetchRecordingUrl(recording.id)).url);
    } catch (error) {
      toast.error(failure(error));
    } finally {
      setBusy(null);
    }
  };

  const download = async () => {
    setBusy("download");
    try {
      saveAs((await fetchRecordingUrl(recording.id, true)).url);
    } catch (error) {
      toast.error(failure(error));
    } finally {
      setBusy(null);
    }
  };

  const share = async () => {
    setBusy("share");
    try {
      const { url: fileUrl, filename } = await fetchRecordingUrl(recording.id);
      const file = new File([await (await fetch(fileUrl)).blob()], filename, { type: recording.mime_type });
      if (navigator.canShare?.({ files: [file] })) {
        await navigator.share({ files: [file], title: recording.title });
      } else {
        // This browser cannot hand a file to other apps: give it to the learner instead.
        saveAs((await fetchRecordingUrl(recording.id, true)).url);
        toast.message("Sharing isn't available in this browser, so the file was downloaded.");
      }
    } catch (error) {
      if (!(error instanceof DOMException && error.name === "AbortError")) toast.error(failure(error));
    } finally {
      setBusy(null);
    }
  };

  const subtitle = [recording.exercise_type ? TYPE_LABELS[recording.exercise_type] : null, recording.prompt]
    .filter(Boolean)
    .join(" · ");

  return (
    <li className="flex flex-col gap-3 rounded-2xl border-2 bg-card p-4">
      <div className="flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="truncate font-extrabold">{recording.title}</h3>
          {subtitle ? <p className="line-clamp-2 text-sm text-muted-foreground">{subtitle}</p> : null}
          <p className="mt-1 text-xs font-bold text-muted-foreground">
            {day(recording.created_at)} · {clock(recording.duration_seconds)}
            {recording.retain_until ? ` · Deleted on ${day(recording.retain_until)}` : ""}
          </p>
        </div>
        <div className="flex shrink-0 items-center gap-1">
          {!url ? (
            <Button
              variant="secondary"
              size="icon-lg"
              aria-label={`Listen to ${recording.title}`}
              disabled={busy !== null}
              onClick={() => void play()}
            >
              {busy === "play" ? <Loader2 className="animate-spin" /> : <Play />}
            </Button>
          ) : null}
          <Button
            variant="ghost"
            size="icon-lg"
            aria-label={`Download ${recording.title}`}
            disabled={busy !== null}
            onClick={() => void download()}
          >
            {busy === "download" ? <Loader2 className="animate-spin" /> : <Download />}
          </Button>
          <Button
            variant="ghost"
            size="icon-lg"
            aria-label={`Share ${recording.title}`}
            disabled={busy !== null}
            onClick={() => void share()}
          >
            {busy === "share" ? <Loader2 className="animate-spin" /> : <Share2 />}
          </Button>
          <Button
            variant="ghost"
            size="icon-lg"
            aria-label={`Delete ${recording.title}`}
            disabled={remove.isPending}
            onClick={() => setConfirming(true)}
          >
            <Trash2 />
          </Button>
        </div>
      </div>

      {url ? (
        <audio
          src={url}
          controls
          autoPlay
          className="w-full"
          onError={() => {
            setUrl(null); // the link expired: the next Play asks for a fresh one
            toast.error("We couldn't play that recording. Try again.");
          }}
        />
      ) : null}

      {confirming ? (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-muted p-3">
          <p className="text-sm font-bold">Delete this recording for good?</p>
          <div className="flex gap-2">
            <Button variant="ghost" size="lg" onClick={() => setConfirming(false)}>
              Keep it
            </Button>
            <Button
              variant="destructive"
              size="lg"
              disabled={remove.isPending}
              onClick={() =>
                remove.mutate(recording.id, {
                  onSuccess: () => toast.success("Recording deleted"),
                  onError: (error) => {
                    setConfirming(false);
                    toast.error(failure(error));
                  },
                })
              }
            >
              {remove.isPending ? <Loader2 className="animate-spin" /> : null}
              Delete
            </Button>
          </div>
        </div>
      ) : null}
    </li>
  );
}
