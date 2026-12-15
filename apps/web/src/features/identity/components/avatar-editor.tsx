"use client";

import { Camera, Loader2 } from "lucide-react";
import { useRef } from "react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { ApiError, type Schemas } from "@/lib/api";
import { ImageError } from "@/lib/image/square-image";

import { useChangeAvatar, useRemoveAvatar } from "../api/use-avatar";
import { Avatar } from "./avatar";

function messageOf(error: unknown) {
  if (error instanceof ApiError || error instanceof ImageError || error instanceof Error) return error.message;
  return "We couldn't update your photo.";
}

/** Profile photo with a camera button to pick a new one and a link to remove it. */
export function AvatarEditor({ user }: { user: Schemas["UserOut"] }) {
  const input = useRef<HTMLInputElement>(null);
  const change = useChangeAvatar();
  const remove = useRemoveAvatar();
  const busy = change.isPending || remove.isPending;

  const onPick = (file: File | undefined) => {
    if (!file) return;
    change.mutate(file, {
      onSuccess: () => toast.success("Photo updated"),
      onError: (error) => toast.error(messageOf(error)),
    });
  };

  return (
    <div className="flex flex-col items-center gap-1">
      <div className="relative">
        <Avatar
          name={user.display_name}
          src={user.avatar_url}
          className="size-20 text-3xl shadow-[0_4px_0_var(--color-border)]"
        />
        <button
          type="button"
          aria-label={user.avatar_url ? "Change your photo" : "Add a photo"}
          disabled={busy}
          onClick={() => input.current?.click()}
          className="absolute -right-1 -bottom-1 grid size-9 place-items-center rounded-full border-2 border-background bg-primary text-primary-foreground shadow-sm outline-none focus-visible:ring-4 focus-visible:ring-ring/50 disabled:opacity-70"
        >
          {change.isPending ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Camera className="size-4" aria-hidden />}
        </button>
        <input
          ref={input}
          type="file"
          accept="image/*"
          className="sr-only"
          tabIndex={-1}
          aria-hidden
          onChange={(event) => {
            onPick(event.target.files?.[0]);
            event.target.value = ""; // picking the same file again must fire a change
          }}
        />
      </div>
      {user.avatar_url ? (
        <Button
          variant="link"
          size="xs"
          disabled={busy}
          onClick={() =>
            remove.mutate(undefined, {
              onSuccess: () => toast.success("Photo removed"),
              onError: (error) => toast.error(messageOf(error)),
            })
          }
        >
          Remove photo
        </Button>
      ) : null}
    </div>
  );
}
