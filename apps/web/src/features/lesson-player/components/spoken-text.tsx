import { cn } from "@/lib/utils";

/** Text whose current word lights up while the audio plays (karaoke). */
export function SpokenText({
  text,
  activeIndex,
  className,
}: {
  text: string;
  activeIndex: number | null;
  className?: string;
}) {
  const words = text.trim().split(/\s+/);
  return (
    <p className={cn("leading-relaxed font-bold", className)}>
      {words.map((word, index) => (
        <span key={index}>
          <span
            className={cn(
              "rounded-md px-0.5 transition-colors",
              index === activeIndex && "bg-primary text-primary-foreground",
            )}
          >
            {word}
          </span>{" "}
        </span>
      ))}
    </p>
  );
}
