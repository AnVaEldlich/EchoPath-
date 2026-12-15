/** Only allow redirects to paths inside this app (no `//evil.com` or absolute URLs). */
export function safeNextPath(value: string | null | undefined, fallback = "/learn"): string {
  if (!value || !value.startsWith("/") || value.startsWith("//") || value.startsWith("/\\")) {
    return fallback;
  }
  return value;
}
