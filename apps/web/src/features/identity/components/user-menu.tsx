"use client";

import { LogOut } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";

import { useLogout } from "../api/use-session";
import { Avatar } from "./avatar";

export function UserMenu({ displayName, avatarUrl }: { displayName: string; avatarUrl?: string | null }) {
  const router = useRouter();
  const logout = useLogout();

  return (
    <div className="flex items-center gap-2">
      <Link
        href="/profile"
        aria-label="Your profile"
        className="rounded-full outline-none hover:ring-2 hover:ring-primary focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        <Avatar name={displayName} src={avatarUrl} className="size-9" />
      </Link>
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
