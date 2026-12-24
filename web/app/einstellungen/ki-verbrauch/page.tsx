"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, RefreshCw } from "lucide-react";
import { apiRequest } from "../../../lib/api";

type Group = { task: string; provider: string; model: string; requests: number; input_tokens: number; output_tokens: number; cached_input_tokens: number; cache_write_tokens: number; estimated_input_tokens: number; average_duration_ms: number; total_duration_ms: number; cost_estimate_usd: number | null; priced_requests: number };
type Summary = { period_days: number; requests: number; reported_input_tokens: number; reported_output_tokens: number; cached_input_tokens: number; cache_write_tokens: number; estimated_input_tokens: number; average_duration_ms: number; groups: Group[]; cost_estimate_usd: number | null; priced_requests: number; unpriced_requests: number; cost_note: string };

const number = (value: number) => new Intl.NumberFormat("de-CH").format(value);
const usd = (value: number) => new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", maximumFractionDigits: 4 }).format(value);
const taskName: Record<string, string> = { job_evaluation: "Stellenbewertung", cv_optimization: "CV-Optimierung" };

export default function AIUsagePage() {
  const [data, setData] = useState<Summary | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function load() {
    setBusy(true); setError("");
    try { setData(await apiRequest<Summary>("/ai-usage/summary?days=30")); }
    catch (err) { setError(err instanceof Error ? err.message : "KI-Verbrauch konnte nicht geladen werden."); }
    finally { setBusy(false); }
  }
  useEffect(() => { void load(); }, []);
  return <main className="profile-page">
    <Link href="/einstellungen" className="back-link"><ArrowLeft size={16}/> Zurück zu den Einstellungen</Link>
    <div className="profile-intro"><span className="eyebrow">LOKALE AUSWERTUNG</span><h1>KI-Verbrauch & Effizienz</h1><p>Tokenstatistik der letzten 30 Tage. Es werden ausschliesslich aggregierte Nutzungszahlen lokal gespeichert – keine Prompts, Dokumentinhalte oder API-Schlüssel.</p></div>
    <div className="provider-actions"><button className="secondary-button" disabled={busy} onClick={() => void load()}><RefreshCw size={14}/> Aktualisieren</button></div>
    {error && <p className="status-error">{error}</p>}
    {data && <>
      <div className="provider-settings" style={{ marginTop: 18 }}>
        <section className="provider-setting-card"><span className="eyebrow">ANFRAGEN</span><h2>{number(data.requests)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">INPUT-TOKENS (GEMELDET)</span><h2>{number(data.reported_input_tokens)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">OUTPUT-TOKENS (GEMELDET)</span><h2>{number(data.reported_output_tokens)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">CACHE-READ TOKENS</span><h2>{number(data.cached_input_tokens)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">CACHE-WRITE TOKENS</span><h2>{number(data.cache_write_tokens)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">GESCHÄTZTE INPUT-TOKENS</span><h2>{number(data.estimated_input_tokens)}</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">Ø ANTWORTZEIT</span><h2>{(data.average_duration_ms / 1000).toFixed(1)} s</h2></section>
        <section className="provider-setting-card"><span className="eyebrow">BEKANNTE API-KOSTEN (USD)</span><h2>{data.cost_estimate_usd === null ? "–" : usd(data.cost_estimate_usd)}</h2><p className="provider-storage">{number(data.priced_requests)} von {number(data.requests)} Anfragen mit bekanntem Preis</p></section>
      </div>
      <section className="provider-setting-card" style={{ marginTop: 18 }}>
        <h2>Verbrauch nach Aufgabe und Modell</h2>
        {data.groups.length === 0 ? <p>Noch keine gemessenen KI-Anfragen vorhanden.</p> : <div style={{ overflowX: "auto" }}><table style={{ width: "100%", borderCollapse: "collapse", textAlign: "left" }}><thead><tr><th>Aufgabe</th><th>Anbieter / Modell</th><th>Anfragen</th><th>Input</th><th>Output</th><th>Cache Read</th><th>Cache Write</th><th>Ø Dauer</th><th>Kosten (USD)</th></tr></thead><tbody>{data.groups.map((item) => <tr key={item.task + item.provider + item.model}><td>{taskName[item.task] ?? item.task}</td><td>{item.provider} / {item.model}</td><td>{number(item.requests)}</td><td>{number(item.input_tokens || item.estimated_input_tokens)}</td><td>{number(item.output_tokens)}</td><td>{number(item.cached_input_tokens)}</td><td>{number(item.cache_write_tokens)}</td><td>{(item.average_duration_ms / 1000).toFixed(1)} s</td><td>{item.cost_estimate_usd === null ? "–" : usd(item.cost_estimate_usd)}</td></tr>)}</tbody></table></div>}
        <p className="provider-storage">{data.cost_note}</p>
      </section>
    </>}
  </main>;
}
