import type { Metadata } from "next";

export const metadata: Metadata = { title: "Lesson" };

export default function LessonLayout({ children }: LayoutProps<"/lesson/[id]">) {
  return <div className="flex min-h-dvh flex-1 flex-col">{children}</div>;
}
