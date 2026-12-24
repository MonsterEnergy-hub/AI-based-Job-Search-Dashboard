"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Copy, ExternalLink, LoaderCircle, RefreshCw, Sparkles } from "lucide-react";
import { apiRequest } from "../../lib/api";
const platforms = [
  { id: "general", label: "Allgemeine Websuche", description: "Suchmaschinen und offene Quellen" },
  { id: "linkedin", label: "LinkedIn", description: "Jobfilter und alternative Jobtitel" },
  { id: "indeed", label: "Indeed", description: "Breite Stellenrecherche" },
  { id: "jobs_ch", label: "jobs.ch", description: "Schweizer Stellenmarkt" },
  { id: "jobscout24", label: "JobScout24", description: "Schweizer Jobangebote" },
  { id: "company_sites", label: "Unternehmensseiten", description: "Direkt bei Arbeitgebern suchen" },
];

type Prompt = { id: string; platform: string; version: number; profile_version: number; prompt_text: string; created_at: string };

export default function SearchPromptsPage() {
  const [selected, setSelected] = useState<string[]>(["general", "jobs_ch", "jobscout24", "company_sites"]);
  const [extra, setExtra] = useState("");
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [active, setActive] = useState<Prompt | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadHistory = useCallback(async () => {
    try {
      const data = await apiRequest<Prompt[]>("/search-prompts");
      setPrompts(data);
      setActive((current) => current ?? data[0] ?? null);
    } catch {
      setError("Die lokale API ist nicht erreichbar. Bitte starte zuerst das Backend.");
    }
  }, []);

  useEffect(() => { void loadHistory(); }, [loadHistory]);

  function toggle(id: string) {
    setSelected((current) => current.includes(id) ? current.filter((item) => item !== id) : [...current, id]);
  }

  async function generate() {
    if (!selected.length) { setError("Bitte mindestens eine Suchquelle auswählen."); return; }
    setBusy(true); setError(""); setNotice("");
    try {
      const fresh = await apiRequest<Prompt[]>("/search-prompts/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ platforms: selected, additional_instructions: extra || null }),
      }, { errorMessage: "Prompt konnte nicht erstellt werden." });
      setPrompts((current) => [...fresh, ...current]);
      setActive(fresh[0] ?? null);
      setNotice("Suchprompts wurden aus deinem aktuellen Profil erstellt und versioniert.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unbekannter Fehler.");
    } finally { setBusy(false); }
  }

  async function copyPrompt() {
    if (!active) return;
    try {
      await navigator.clipboard.writeText(active.prompt_text);
      setNotice("Prompt wurde in die Zwischenablage kopiert.");
    } catch { setError("Kopieren nicht möglich. Bitte den Text manuell markieren."); }
  }

  return (
    <main className="profile-page prompt-page">
      <Link href="/" className="back-link"><ArrowLeft size={16} /> Zurück zum Dashboard</Link>
      <div className="profile-intro"><span className="eyebrow">DEIN SUCHASSISTENT</span><h1>Suchprompts erstellen</h1><p>Aus deinem Karriereprofil entstehen präzise Suchaufträge für verschiedene Jobplattformen. Du kannst sie prüfen, anpassen und anschliessend selbst auf den Plattformen verwenden.</p></div>
      <section className="prompt-builder">
        <div className="prompt-builder-head"><div><span className="eyebrow">01 / QUELLEN AUSWÄHLEN</span><h2>Wo möchtest du suchen?</h2></div><Sparkles size={20} /></div>
        <div className="source-grid">{platforms.map((platform) => <label className={selected.includes(platform.id) ? "source-option selected" : "source-option"} key={platform.id}><input type="checkbox" checked={selected.includes(platform.id)} onChange={() => toggle(platform.id)} /><span><strong>{platform.label}</strong><small>{platform.description}</small></span></label>)}</div>
        <label className="extra-instructions">Zusätzliche Hinweise (optional)<textarea rows={3} value={extra} onChange={(e) => setExtra(e.target.value)} placeholder="z. B. Bitte auch kleinere Organisationen im Raum Zürich berücksichtigen." /></label>
        <button className="primary-button" type="button" disabled={busy} onClick={generate}>{busy ? <LoaderCircle className="spin" size={16} /> : <RefreshCw size={16} />} Suchprompts generieren</button>
        {error && <p className="status-error prompt-message">{error}</p>}
        {notice && <p className="status-success prompt-message">{notice}</p>}
      </section>
      <section className="prompt-results">
        <div className="prompt-list"><div className="prompt-list-head"><span className="eyebrow">VERSIONEN</span><strong>Gespeicherte Suchprompts</strong></div>
          {prompts.length === 0 && error ? <p className="status-error">{error}</p> : prompts.length === 0 ? <p className="empty-prompts">Noch keine Prompts vorhanden. Erstelle oben deinen ersten Suchauftrag.</p> : prompts.map((item) => <button type="button" className={active?.id === item.id ? "prompt-history-item active" : "prompt-history-item"} key={item.id} onClick={() => setActive(item)}><strong>{platforms.find((p) => p.id === item.platform)?.label ?? item.platform}</strong><span>Version {item.version} · Profil v{item.profile_version}</span></button>)}
        </div>
        <div className="prompt-preview"><div className="prompt-preview-head"><div><span className="eyebrow">GENERIERTER SUCHAUFTRAG</span><h2>{active ? platforms.find((p) => p.id === active.platform)?.label ?? active.platform : "Noch kein Prompt"}</h2></div>{active && <button className="secondary-button" type="button" onClick={copyPrompt}><Copy size={14} /> Kopieren</button>}</div>
          {active ? <><pre>{active.prompt_text}</pre><p className="prompt-footnote">Erstellt aus Profilversion {active.profile_version}. Dieser Prompt startet keine automatische Suche und sendet keine Daten an externe Plattformen.</p></> : <div className="empty-preview">Erstelle einen Prompt, um ihn hier zu sehen.</div>}
        </div>
      </section>
      <div className="external-search-note"><ExternalLink size={16} /><p>Die eigentliche Suche auf LinkedIn, jobs.ch oder anderen Plattformen erfolgt zunächst manuell. So bleiben Login, CAPTCHA und Zugriffsbeschränkungen vollständig unter deiner Kontrolle.</p></div>
    </main>
  );
}
