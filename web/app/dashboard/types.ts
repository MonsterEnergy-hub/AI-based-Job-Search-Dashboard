export type Synthesis = {
  executive_summary?: string;
  four_perspectives?: Record<string, string>;
  career_directions?: { title?: string }[];
};
export type Profile = {
  full_name?: string | null;
  ai_reviewed_for_context?: boolean;
  ikigai?: ({
    interview?: { answers?: Record<string, string>; completed?: boolean };
    synthesis?: { result?: Synthesis | null } | null;
  } & Record<string, unknown>) | null;
};
export type Job = {
  id: string; title: string; location: string | null; employment_percent: string | null; work_model: string | null;
  description: string | null; original_url: string; source_name: string; verification_status: string;
  ai_fit_score: number | null; ai_fit_rationale: string | null; user_rating: number | null; discovered_at: string;
  company: { name: string; description?: string | null };
};
export type Application = {
  id: string; job_id: string; status: string; applied_at: string | null; follow_up_at: string | null;
  follow_up_anchor_at: string | null; job: Job;
};
export type Range = { score_min: number; score_max: number; rating_min: number; rating_max: number };
export type ChatStatus = { connected: boolean; approved: boolean };
export type Prompt = { id: string; platform: string; version: number; prompt_text: string; created_at: string };

/** Bezeichnungen im Life Ticker und die dazugehörigen gespeicherten Statuswerte. */
export const CATEGORIES = [
  { label: "Interessiert", status: "Speichern", empty: "Lege eine Stelle hier ab, um sie dir zu merken." },
  { label: "Im Rennen", status: "Im Rennen", empty: "Hier stehen Stellen, auf die du dich beworben hast." },
  { label: "Kontakt", status: "Zu kontaktieren", empty: "Eine Woche nach der Bewerbung erscheint die Stelle hier zum Nachfassen." },
  { label: "Archiv", status: "Archiviert", empty: "Abgeschlossene Stellen legst du selbst hier ab." },
] as const;

export const json = (method: string, body: unknown): RequestInit => ({
  method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
});
export const errorText = (error: unknown, fallback: string) => error instanceof Error ? error.message : fallback;
