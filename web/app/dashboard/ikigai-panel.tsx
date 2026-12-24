"use client";
import { useState } from "react";
import Link from "next/link";
import { ArrowRight, Copy, Check } from "lucide-react";
import type { Profile } from "./types";

const FIELDS = [
  { key: "love", legacy: "enjoy", label: "Was dich begeistert", x: 130, y: 78, tx: 130, ty: 42 },
  { key: "good_at", legacy: "strengths", label: "Was du gut kannst", x: 88, y: 120, tx: 50, ty: 122 },
  { key: "world_needs", legacy: "world_needs", label: "Was die Welt braucht", x: 172, y: 120, tx: 210, ty: 122 },
  { key: "paid_for", legacy: "paid_for", label: "Wofür du bezahlt wirst", x: 130, y: 162, tx: 130, ty: 206 },
] as const;
type Key = typeof FIELDS[number]["key"];

const BOARDS = [
  { name: "LinkedIn", url: (q: string, l: string) => `https://www.linkedin.com/jobs/search/?keywords=${q}&location=${l}` },
  { name: "Indeed", url: (q: string, l: string) => `https://ch.indeed.com/jobs?q=${q}&l=${l}` },
  { name: "jobs.ch", url: (q: string, l: string) => `https://www.jobs.ch/de/stellenangebote/?term=${q}&location=${l}` },
];

function asText(value: unknown): string {
  if (typeof value === "string") return value.trim();
  if (Array.isArray(value)) return value.filter((item) => typeof item === "string").join(", ");
  return "";
}

export default function IkigaiPanel({ profile, terms, location }: { profile: Profile | null; terms: string[]; location: string }) {
  const [selected, setSelected] = useState<Key>("love");
  const [copied, setCopied] = useState("");
  const result = profile?.ikigai?.synthesis?.result;
  const answers = Object.values(profile?.ikigai?.interview?.answers ?? {}).filter((value) => typeof value === "string" && value.trim()).length;
  const texts = Object.fromEntries(FIELDS.map((field) => [field.key, asText(result?.four_perspectives?.[field.key]) || asText(profile?.ikigai?.[field.legacy])]));
  const filled = Object.values(texts).some(Boolean);
  const active = FIELDS.find((field) => field.key === selected) ?? FIELDS[0];

  async function copy(term: string) {
    try { await navigator.clipboard.writeText(term); setCopied(term); setTimeout(() => setCopied(""), 1600); }
    catch { setCopied(""); }
  }

  return <section className={"dash-card ikigai-card" + (filled ? "" : " is-empty")} aria-labelledby="ikigai-title">
    <svg className="ikigai-figure" viewBox="0 0 260 240" role="img" aria-label="Vier überlappende Kreise deines Ikigai">
      {FIELDS.map((field) => <circle key={field.key} cx={field.x} cy={field.y} r="68" className={"petal petal-" + field.key + (filled && selected === field.key ? " selected" : "")}
        onClick={() => filled && setSelected(field.key)}/>)}
      {FIELDS.map((field) => <text key={field.key} x={field.tx} y={field.ty} textAnchor="middle" className="petal-label">
        {field.label.split(" ").reduce<string[]>((lines, word) => {
          const last = lines[lines.length - 1];
          if (last && (last + " " + word).length <= 11) lines[lines.length - 1] = last + " " + word; else lines.push(word);
          return lines;
        }, []).map((line, index, all) => <tspan key={line} x={field.tx} dy={index ? 12 : -(all.length - 1) * 6 + 3}>{line}</tspan>)}
      </text>)}
      <text x="130" y="124" textAnchor="middle" className="ikigai-core">Ikigai</text>
    </svg>
    <div className="ikigai-detail">
      <h2 id="ikigai-title">Dein Ikigai</h2>
      {filled ? <>
        <div className="ikigai-tabs" role="group" aria-label="Perspektive wählen">{FIELDS.map((field) => <button key={field.key} type="button" aria-pressed={selected === field.key} onClick={() => setSelected(field.key)}><i className={"dot dot-" + field.key}/>{field.label}</button>)}</div>
        <p className="ikigai-text">{texts[active.key] || "Zu dieser Perspektive gibt es noch keine Auswertung."}</p>
      </> : answers > 0 ? <>
        <p className="ikigai-text">{answers} von 50 Fragen beantwortet. {profile?.ikigai?.interview?.completed ? "Starte jetzt die Auswertung, damit dein Ikigai hier erscheint." : "Du kannst dort weitermachen, wo du aufgehört hast."}</p>
        <Link href="/ikigai-interview" className="dash-primary">{profile?.ikigai?.interview?.completed ? "Auswertung starten" : "Fragebogen fortsetzen"} <ArrowRight size={16}/></Link>
      </> : <>
        <p className="ikigai-text">Noch leer. Beantworte 50 Fragen zu Interessen, Stärken und Rahmenbedingungen wie Alter und Region. Daraus entstehen dein Ikigai und passende Suchbegriffe.</p>
        <Link href="/ikigai-interview" className="dash-primary">Fragebogen starten <ArrowRight size={16}/></Link>
      </>}
    </div>
    <div className="ikigai-terms">
      <h3>Suchbegriffe{location ? " für " + location : ""}</h3>
      {terms.length === 0 ? <p className="dash-muted">Erscheinen nach der Auswertung deines Ikigai.</p> : <ul>{terms.map((term) => <li key={term}>
        <button type="button" className="term-copy" onClick={() => void copy(term)} aria-label={term + " kopieren"}><span>{term}</span>{copied === term ? <Check size={15}/> : <Copy size={15}/>}</button>
        <span className="term-links">{BOARDS.map((board) => <a key={board.name} href={board.url(encodeURIComponent(term), encodeURIComponent(location))} target="_blank" rel="noreferrer">{board.name}</a>)}</span>
      </li>)}</ul>}
      <span className="sr-only" role="status">{copied ? copied + " kopiert" : ""}</span>
    </div>
  </section>;
}
