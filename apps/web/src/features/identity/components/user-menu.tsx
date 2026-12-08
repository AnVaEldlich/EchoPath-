"use client";

import { LogOut } from "lucide-react";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";

import { useLogout } from "../api/use-session";

export function UserMenu({ displayName }: { displayName: string }) {
  const router = useRouter();
  const logout = useLogout();
  const initial = displayName.charAt(0).toUpperCase();

  return (
    <div className="flex items-center gap-2">
      <span
        aria-hidden
        className="grid size-9 place-items-center rounded-full bg-secondary font-extrabold text-secondary-foreground"
      >
        {initial}
      </span>
      <Button
        variant="ghost"
        size="icon-lg"
        aria-label="Sign out"
        disabled={logout.isPending}
        onClick={() => logout.mutate(undefined, { onSettled: () => router.replace("/login") })}
      >
        <LogOut />
      </Button>
    </div>
  );
}
