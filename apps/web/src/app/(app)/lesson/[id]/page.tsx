import { Suspense } from "react";

import { LoadingScreen } from "@/components/shared/status-screens";
import { TodayProgress } from "@/features/gamification/components/today-progress";
import { LessonPlayer } from "@/features/lesson-player/components/lesson-player";

async function Lesson({ params }: { params: PageProps<"/lesson/[id]">["params"] }) {
  const { id } = await params;
  return <LessonPlayer key={id} lessonId={id} celebration={<TodayProgress />} />;
}

export default function LessonPage({ params }: PageProps<"/lesson/[id]">) {
  // The lesson id is request data: stream it behind a fallback instead of blocking the route.
  return (
    <Suspense fallback={<LoadingScreen />}>
      <Lesson params={params} />
    </Suspense>
  );
}
