import { Headphones, Mic, Sparkles } from "lucide-react";
import Link from "next/link";

import { ActionButton } from "@/components/shared/action-button";
import { Logo } from "@/components/shared/logo";

// Only what the beta does today (pendientes F2): free talks, transcripts and the tutor come later.
const FEATURES = [
  { icon: Mic, title: "Speak every day", text: "Short lessons where you answer out loud, repeat and shadow." },
  { icon: Headphones, title: "Train your ear", text: "Clips from work in your field: stand-ups, tickets, reviews." },
  { icon: Sparkles, title: "Keep the habit", text: "A daily goal, a streak and your recordings to hear your progress." },
];

export default function HomePage() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="mx-auto flex h-16 w-full max-w-5xl items-center justify-between px-4">
        <Logo />
        <Link href="/login" className="font-bold text-primary hover:underline">
          Sign in
        </Link>
      </header>
      <main className="mx-auto flex w-full max-w-5xl flex-1 flex-col items-center justify-center gap-12 px-4 py-12 text-center">
        <div className="max-w-2xl">
          <p className="font-extrabold tracking-wide text-primary uppercase">From B1–B2 to C1 and C2</p>
          <h1 className="mt-3 text-4xl font-extrabold tracking-tight sm:text-5xl">
            Speak English every day until it feels natural.
          </h1>
          <p className="mt-4 text-lg text-muted-foreground">
            A daily speaking and listening routine built around your work, not around grammar drills.
          </p>
          <p className="mt-2 text-sm font-bold text-muted-foreground">
            Early beta: spoken feedback and longer free talks are on the way.
          </p>
        </div>
        <div className="flex w-full max-w-xs flex-col gap-3">
          <ActionButton asChild>
            <Link href="/register">Get started</Link>
          </ActionButton>
          <ActionButton asChild tone="secondary">
            <Link href="/login">I already have an account</Link>
          </ActionButton>
        </div>
        <ul className="grid w-full gap-4 sm:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, text }) => (
            <li key={title} className="rounded-3xl border-2 bg-card p-6 text-left">
              <Icon className="size-8 text-primary" aria-hidden />
              <h2 className="mt-3 text-lg font-extrabold">{title}</h2>
              <p className="mt-1 text-sm text-muted-foreground">{text}</p>
            </li>
          ))}
        </ul>
      </main>
    </div>
  );
}
