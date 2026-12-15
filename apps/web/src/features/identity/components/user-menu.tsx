"use client";

import { LogOut } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Button } from "@/components/ui/button";

import { useLogout } from "../api/use-session";

export function UserMenu({ displayName }: { displayName: string }) {
  const router = useRouter();
  const logout = useLogout();
  const initial = displayName.charAt(0).toUpperCase();

  return (
    <div className="flex items-center gap-2">
      <Link
        href="/profile"
        aria-label="Your profile"
        className="grid size-9 place-items-center rounded-full bg-secondary font-extrabold text-secondary-foreground outline-none hover:ring-2 hover:ring-primary focus-visible:ring-3 focus-visible:ring-ring/50"
      >
        {initial}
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
