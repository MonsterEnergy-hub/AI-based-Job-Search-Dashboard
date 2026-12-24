"use client";
import { useState } from "react";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { CATEGORIES, type Application } from "./types";

const day = (value: string | null, add = 0) => {
  if (!value) return "";
  const date = new Date(value); date.setDate(date.getDate() + add);
  return date.toLocaleDateString("de-CH", { day: "numeric", month: "long" });
};

export default function LifeTicker({ applications, onMove }: { applications: Application[]; onMove: (application: Application, status: string) => void }) {
  const [open, setOpen] = useState<string | null>(null);
  const category = CATEGORIES.find((item) => item.status === open);
  const rows = applications.filter((item) => item.status === open);
  const offers = applications.filter((item) => item.status === "Angebote").length;

  function hint(item: Application) {
    if (item.status === "Im Rennen") {
      const due = item.follow_up_at ? day(item.follow_up_at) : day(item.follow_up_anchor_at, 7);
      return due ? "Nachfassen am " + due : "Kein Termin zum Nachfassen";
    }
    if (item.status === "Zu kontaktieren") return item.applied_at ? "Beworben am " + day(item.applied_at) + ", jetzt nachfassen" : "Jetzt nachfassen";
    return item.job.ai_fit_score ? "Score " + item.job.ai_fit_score + "/10" : "";
  }

  return <section className="dash-card ticker" aria-label="Life Ticker">
    <div className="ticker-row"><h2>Life Ticker</h2>
      {CATEGORIES.map((item) => {
        const count = applications.filter((row) => row.status === item.status).length;
        return <button key={item.status} type="button" aria-expanded={open === item.status} className={item.status === "Zu kontaktieren" && count ? "due" : ""} onClick={() => setOpen(open === item.status ? null : item.status)}><strong>{count}</strong>{item.label}</button>;
      })}
    </div>
    {category && <div className="ticker-list">
      {rows.length === 0 ? <p className="dash-muted">{category.empty}</p> : <ul>{rows.map((item) => <li key={item.id}>
        <div><strong>{item.job.title}</strong><span>{item.job.company.name}{item.job.location ? ", " + item.job.location : ""}</span></div>
        <span className="ticker-hint">{hint(item)}</span>
        <select aria-label={"Kategorie für " + item.job.title} value={item.status} onChange={(event) => onMove(item, event.target.value)}>{CATEGORIES.map((option) => <option key={option.status} value={option.status}>{option.label}</option>)}</select>
        <a href={item.job.original_url} target="_blank" rel="noreferrer" aria-label={"Inserat öffnen: " + item.job.title}><ExternalLink size={16}/></a>
      </li>)}</ul>}
      <Link href="/bewerbungen">Notizen, Kontakte und Verlauf</Link>
    </div>}
    {offers > 0 && <p className="dash-muted ticker-offers">{offers} ältere Einträge unter «Angebote» bleiben <Link href="/bewerbungen">in der Detailansicht</Link> erhalten.</p>}
  </section>;
}
