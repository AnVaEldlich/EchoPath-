const SUBDOMAIN_LABELS: Record<string, string> = {
  qa: "QA",
  devops: "DevOps",
};

/** Display name for a subdomain id ("backend" -> "Backend", "qa" -> "QA"). */
export function subdomainLabel(id: string): string {
  return SUBDOMAIN_LABELS[id] ?? id.charAt(0).toUpperCase() + id.slice(1).replace(/-/g, " ");
}

export const TARGET_LEVEL_TEXT = {
  C1: { title: "C1 · Advanced", hint: "Speak with confidence in meetings, interviews and talks." },
  C2: { title: "C2 · Mastery", hint: "Go further: near-native precision, nuance and range." },
} as const;

export const LANGUAGE_TEXT = {
  en: { title: "English", hint: "Full immersion. Explanations in English." },
  es: { title: "Español", hint: "Explicaciones de gramática en español." },
} as const;

export function monthsText(months: number): string {
  if (months >= 24) {
    // The long paths (450+ hours) read better in years: "about 2.5 years".
    const years = Math.round((months / 12) * 2) / 2;
    return `about ${years} years`;
  }
  return months === 1 ? "about 1 month" : `about ${months} months`;
}
