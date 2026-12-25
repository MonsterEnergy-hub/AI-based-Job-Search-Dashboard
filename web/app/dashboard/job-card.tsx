"use client";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { CATEGORIES, type Application, type Job } from "./types";

export default function JobCard({ job, application, onCategory, onRate }: {
  job: Job; application?: Application;
  onCategory: (job: Job, status: string) => void; onRate: (job: Job, rating: number | null) => void;
}) {
  return <article className="job-result">
    <div className="job-score" aria-label={job.ai_fit_score ? "Score " + job.ai_fit_score + " von 10" : "Noch kein Score"}><strong>{job.ai_fit_score ?? "–"}</strong><span>{job.ai_fit_score ? "KI von 10" : "ohne Score"}</span></div>
    <div className="job-body">
      <h3>{job.title}</h3>
      <p className="job-where">{[job.company.name, job.location, job.employment_percent, job.work_model].filter(Boolean).join(" · ")}</p>
      {job.company.description && <p><b>Firma:</b> {job.company.description}</p>}
      {job.description && <p><b>Stelle:</b> {job.description.length > 420 ? job.description.slice(0, 420) + "…" : job.description}</p>}
      {job.ai_fit_rationale && <p><b>KI-Einschätzung zum Score:</b> {job.ai_fit_rationale}</p>}
      <fieldset className="likert"><legend>Deine Bewertung</legend><span>passt nicht</span>
        {[1, 2, 3, 4, 5].map((value) => <button key={value} type="button" aria-pressed={job.user_rating === value} aria-label={value + " von 5"} onClick={() => onRate(job, job.user_rating === value ? null : value)}>{value}</button>)}
        <span>passt sehr</span></fieldset>
      <div className="job-actions">
        <select aria-label={"Life-Ticker-Kategorie für " + job.title} value={application?.status ?? ""} onChange={(event) => event.target.value && onCategory(job, event.target.value)}>
          <option value="" disabled>In Life Ticker ablegen …</option>
          {CATEGORIES.map((item) => <option key={item.status} value={item.status}>{item.label}</option>)}
          {application?.status === "Angebote" && <option value="Angebote">Angebote</option>}
        </select>
        <a href={job.original_url} target="_blank" rel="noreferrer">Originalinserat <ExternalLink size={14}/></a>
        <Link href={"/lebenslauf?stelle=" + encodeURIComponent(job.id)}>Lebenslauf anpassen</Link>
        {job.verification_status === "Unverifiziert" && <span className="dash-muted">Noch nicht geprüft</span>}
      </div>
    </div>
  </article>;
}
