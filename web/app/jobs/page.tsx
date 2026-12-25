"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ExternalLink, Search, BriefcaseBusiness, ShieldCheck, Sparkles, RefreshCw } from "lucide-react";
import { apiRequest } from "../../lib/api";

type Provider = { id: "openai" | "anthropic" | "gemini" | "claude_code"; name: string; connected: boolean; storage: string };
type Job = {
  id: string; title: string; location: string | null; employment_percent: string | null;
  work_model: string | null; description: string | null; original_url: string; source_name: string;
  verification_status: string; discovered_at: string; ai_fit_score: number | null; ranking_score: number | null; rank: number | null;
  ai_fit_rationale: string | null; ai_fit_details: { company_fit_score?: number; job_fit_score?: number; ikigai_fit_score?: number; company_fit_rationale?: string; job_fit_rationale?: string; ikigai_fit_rationale?: string; strengths?: string[]; gaps?: string[]; risks?: string[]; evidence?: string[]; unknowns?: string[]; recommendation?: string; confidence?: string } | null;
  ai_fit_provider: string | null; ai_fit_model: string | null; ai_fit_evaluated_at: string | null;
  user_rating: number | null; company: { name: string; industry?: string | null; description?: string | null; website_url?: string | null; career_url?: string | null; locations?: string[] };
};
const confidenceLabels: Record<string, string> = { low: "Gering", medium: "Mittel", high: "Hoch" };
const findingLabels: Record<string, string> = {
  email: "E-Mail-Adresse", phone: "Telefonnummer", swiss_ahv: "AHV-Nummer",
  iban: "IBAN", street_address: "Strassenadresse", postal_address: "Postadresse",
  name: "Name", manual_personal: "Zusätzliche private Angabe",
};

type Preview = {
  payload: Record<string, unknown>; findings: { category: string; placeholder: string }[];
  review_digest: string; review_token: string | null; profile_review_required: boolean; career_context_required: boolean; provider: string; model: string;
  requires_manual_confirmation: boolean; notice: string;
};
type EvaluationResult = {
  ai_fit_score: number; ai_fit_rationale: string; ai_fit_details: Job["ai_fit_details"];
  ai_fit_provider: string; ai_fit_model: string; ai_fit_evaluated_at: string; user_rating: number | null;
};
type ApplicationSummary = { job_id: string };

function JobEvaluationPanel({ job, providers, onEvaluated }: { job: Job; providers: Provider[]; onEvaluated: (id: string, result: EvaluationResult) => void }) {
  const available = providers.filter((provider) => provider.connected);
  const [provider, setProvider] = useState<Provider["id"] | "">((available[0]?.id ?? ""));
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [manualPrivateValuesText, setManualPrivateValuesText] = useState("");
  const manualPrivateValues = manualPrivateValuesText.split(/\r?\n/).map(value=>value.trim()).filter(Boolean);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState<"models" | "preview" | "evaluate" | "">("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState(false);

  useEffect(() => {
    if (!provider) {
      const firstConnected = providers.find(item => item.connected);
      if (firstConnected) setProvider(firstConnected.id);
    }
  }, [providers, provider]);

  useEffect(() => {
    setPreview(null); setConfirmed(false); setModels([]); setModel("");
    if (!provider) return;
    setBusy("models"); setMessage(""); setError(false);
    apiRequest<{ models: string[]; recommendation?: { model: string | null; quality_tier: string; reason: string } }>(`/providers/${provider}/models?task=job_evaluation`, {}, { timeoutMs: 20_000 })
      .then((data) => { setModels(data.models); if (data.models.length) setModel(data.recommendation?.model ?? data.models[0]); })
      .catch((err: unknown) => { setError(true); setMessage(err instanceof Error ? err.message : "Modellliste konnte nicht geladen werden."); })
      .finally(() => setBusy(""));
  }, [provider]);

  async function createPreview() {
    if (!provider || !model) return;
    setBusy("preview"); setMessage(""); setError(false); setPreview(null); setConfirmed(false);
    try {
      const data = await apiRequest<Preview>(`/jobs/${job.id}/ai-evaluation/preview`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, model, manual_private_values: manualPrivateValues }),
      }, { timeoutMs: 25_000 });
      setPreview(data);
      if (data.profile_review_required) {
        setError(true); setMessage("Dein Karriereprofil ist noch nicht für KI freigegeben. Bitte prüfe es zuerst unter Einstellungen → Master-Wissen.");
      } else if (data.career_context_required) {
        setError(true); setMessage("Für eine sinnvolle Passungsbewertung braucht CareerOS ein freigegebenes Karriereprofil oder mindestens eine freigegebene Wissensquelle.");
      }
    } catch (err) {
      setError(true); setMessage(err instanceof Error ? err.message : "Vorschau konnte nicht erstellt werden.");
    } finally { setBusy(""); }
  }

  async function runEvaluation() {
    if (!preview || !confirmed || preview.profile_review_required || preview.career_context_required || !preview.review_token) return;
    setBusy("evaluate"); setMessage(""); setError(false);
    try {
      const result = await apiRequest<EvaluationResult>(`/jobs/${job.id}/ai-evaluation`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ provider, model, manual_private_values: manualPrivateValues, review_token: preview.review_token, confirmed_by_user: true }),
      }, { timeoutMs: 200_000 });
      onEvaluated(job.id, result);
      setMessage("KI-Bewertung gespeichert. Deine persönliche Bewertung wurde nicht verändert.");
      setPreview(null); setConfirmed(false);
    } catch (err) {
      setError(true); setMessage(err instanceof Error ? err.message : "KI-Bewertung fehlgeschlagen.");
    } finally { setBusy(""); }
  }

  return <div className="ai-evaluation-panel">
    <div className="ai-evaluation-heading"><div><span className="eyebrow">TRANSPARENTE KI-ANALYSE</span><strong>Unternehmen, Stelle und Ikigai getrennt bewerten</strong></div><ShieldCheck size={18}/></div>
    {available.length === 0 ? <p className="ai-evaluation-note">Noch kein KI-Anbieter verbunden. Verbinde OpenAI, Claude oder Gemini zuerst unter <Link href="/einstellungen">Einstellungen</Link>.</p> : <>
      <div className="ai-evaluation-selects">
        <label>KI-Anbieter<select value={provider} onChange={e=>setProvider(e.target.value as Provider["id"])}>{available.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        <label>Modell<select value={model} onChange={e=>{setModel(e.target.value);setPreview(null);setConfirmed(false);}} disabled={busy==="models" || models.length===0}><option value="">{busy==="models"?"Modelle werden geladen …":"Modell wählen"}</option>{models.map(item=><option key={item} value={item}>{item}</option>)}</select></label>
      </div>
      <p className="ai-evaluation-note">Es entstehen nur dann API-Kosten, wenn du nach Prüfung der Vorschau ausdrücklich auf «KI-Bewertung starten» klickst.</p>
      <label className="ai-manual-redaction">Zusätzliche private Angaben lokal markieren <span>Optional · eine Angabe pro Zeile</span><textarea value={manualPrivateValuesText} onChange={e=>{setManualPrivateValuesText(e.target.value);setPreview(null);setConfirmed(false);}} placeholder={"Zum Beispiel:\nVorname Nachname\nMeine private Strasse 12\nPersönliche Kennung"} rows={3}/><small>Diese Angaben werden nur auf deinem Gerät zum Ersetzen durch Platzhalter verwendet. Sie werden nicht an den KI-Anbieter übertragen.</small></label>
      <button className="secondary-button" onClick={createPreview} disabled={!provider || !model || busy!==""}><RefreshCw size={13} className={busy==="preview"?"spin":""}/> {busy==="preview"?"Vorschau wird lokal vorbereitet …":"Redigierte Datenvorschau erstellen"}</button>
      {preview && <div className="ai-preview">
        <div className="ai-preview-summary"><strong><ShieldCheck size={14}/> Lokale Datenschutzprüfung</strong><span>{preview.findings.length} erkannte Angaben durch Platzhalter ersetzt</span></div>
        {preview.profile_review_required && <p className="status-error">Das Karriereprofil muss zuerst manuell freigegeben werden.</p>}
        {preview.career_context_required && <p className="status-error">Bitte lege zuerst ein Karriereprofil oder freigegebene Wissensquellen an.</p>}
        <p className="ai-evaluation-note">{preview.notice}</p>
        {preview.findings.length>0 && <div className="ai-placeholder-list">{preview.findings.map((finding,index)=><span key={index}>{findingLabels[finding.category] ?? "Persönliche Angabe"}: {finding.placeholder}</span>)}</div>}
        <details><summary>Vollständige Daten ansehen, die übertragen würden</summary><pre>{JSON.stringify(preview.payload,null,2)}</pre></details>
        <label className="ai-confirm-label"><input type="checkbox" checked={confirmed} onChange={e=>setConfirmed(e.target.checked)} disabled={preview.profile_review_required || preview.career_context_required}/> Ich habe die vollständige redigierte Vorschau geprüft und bestätige die einmalige Übertragung an {providers.find(item=>item.id===provider)?.name}.</label>
        <button className="primary-button" onClick={runEvaluation} disabled={!confirmed || busy!=="" || preview.profile_review_required || preview.career_context_required || !preview.review_token}><Sparkles size={14}/> {busy==="evaluate"?"Bewertung läuft …":"KI-Bewertung starten"}</button>
      </div>}
    </>}
    {message && <p className={error?"status-error":"status-success"}>{message}</p>}
  </div>;
}

export default function JobsPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [query, setQuery] = useState("");
  const [minAi, setMinAi] = useState("1");
  const [maxAi, setMaxAi] = useState("10");
  const [minUser, setMinUser] = useState("1");
  const [maxUser, setMaxUser] = useState("5");
  const [sortBy, setSortBy] = useState("weighted_fit");
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [errorMessage, setErrorMessage] = useState("");
  const [activeEvaluation, setActiveEvaluation] = useState<string | null>(null);
  const [applicationJobIds, setApplicationJobIds] = useState<string[]>([]);
  const [addingApplication, setAddingApplication] = useState<string | null>(null);
  const [applicationFeedback, setApplicationFeedback] = useState<Record<string, string>>({});

  useEffect(() => { apiRequest<Provider[]>("/providers").then((rows) => setProviders(rows.filter((item) => String(item.id) !== "codex"))).catch(()=>setProviders([])); }, []);
  useEffect(() => {
    apiRequest<ApplicationSummary[]>("/applications")
      .then(data => setApplicationJobIds(data.map(item => item.job_id)))
      .catch(() => setApplicationJobIds([]));
  }, []);

  async function addJobToApplications(job: Job) {
    setAddingApplication(job.id);
    setApplicationFeedback(current => ({ ...current, [job.id]: "" }));
    try {
      await apiRequest("/applications", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ job_id: job.id, status: "Speichern" }),
      });
      setApplicationJobIds(current => [...current, job.id]);
      setApplicationFeedback(current => ({ ...current, [job.id]: "In deine persönliche Merkliste übernommen." }));
    } catch (err) {
      setApplicationFeedback(current => ({ ...current, [job.id]: err instanceof Error ? err.message : "Konnte nicht übernommen werden." }));
    } finally { setAddingApplication(null); }
  }
  useEffect(() => {
    const params = new URLSearchParams();
    if (query.trim()) params.set("q", query.trim());
    if (minAi !== "1") params.set("min_ai_score", minAi);
    if (maxAi !== "10") params.set("max_ai_score", maxAi);
    if (minUser !== "1") params.set("min_user_rating", minUser);
    if (maxUser !== "5") params.set("max_user_rating", maxUser);
    if (sortBy !== "weighted_fit") params.set("sort_by", sortBy);
    setStatus("loading");
    apiRequest<Job[]>(`/jobs?${params.toString()}`)
      .then((data) => { setJobs(data); setStatus("ready"); })
      .catch((error: unknown) => {
        setErrorMessage(error instanceof Error ? error.message : "Stellen konnten nicht geladen werden.");
        setStatus("error");
      });
  }, [query, minAi, maxAi, minUser, maxUser, sortBy]);

  async function updatePersonalRating(job: Job, value: string) {
    try {
      const updated = await apiRequest<Job>(`/jobs/${job.id}/ratings`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ai_fit_score: job.ai_fit_score, user_rating: value ? Number(value) : null }),
      });
      setJobs(current=>current.map(item=>item.id===job.id?updated:item));
    } catch(err) { setErrorMessage(err instanceof Error?err.message:"Bewertung konnte nicht gespeichert werden."); }
  }

  function applyEvaluation(id: string, result: EvaluationResult) {
    setJobs(current=>current.map(item=>item.id===id?{
      ...item, ai_fit_score:result.ai_fit_score, ai_fit_rationale:result.ai_fit_rationale,
      ai_fit_details:result.ai_fit_details, ai_fit_provider:result.ai_fit_provider,
      ai_fit_model:result.ai_fit_model, ai_fit_evaluated_at:result.ai_fit_evaluated_at, user_rating:result.user_rating,
    }:item));
    setActiveEvaluation(null);
  }

  return <main className="profile-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="profile-intro"><span className="eyebrow">DEINE MÖGLICHKEITEN</span><h1>Potenzielle Stellen</h1><p>Dein persönliches Job-Cockpit: Vergleiche berufliche Passung, prüfe die Begründung und entscheide selbst, welche Chancen du weiterverfolgst.</p></div>
    <div className="job-toolbar"><div className="job-search"><Search size={15}/><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Nach Position, Unternehmen oder Ort suchen"/></div><span className="job-total">{jobs.length} Stellen</span></div>
    <section className="job-rating-filters">
      <div className="job-rating-filter-head"><div><span className="eyebrow">GEZIELTE STELLENSUCHE</span><h2>Bewertungsbereiche</h2></div><span className="muted">Beide Skalen unabhängig einstellen</span></div>
      <div className="job-rating-filter-grid">
        <div className="job-rating-control"><strong>KI-Passung <span>1–10</span></strong><label>Von <select value={minAi} onChange={e=>setMinAi(e.target.value)}>{Array.from({length:10},(_,i)=><option key={i+1}>{i+1}</option>)}</select></label><label>Bis <select value={maxAi} onChange={e=>setMaxAi(e.target.value)}>{Array.from({length:10},(_,i)=><option key={i+1}>{i+1}</option>)}</select></label></div>
        <div className="job-rating-control"><strong>Meine Bewertung <span>1–5</span></strong><label>Von <select value={minUser} onChange={e=>setMinUser(e.target.value)}>{Array.from({length:5},(_,i)=><option key={i+1}>{i+1}</option>)}</select></label><label>Bis <select value={maxUser} onChange={e=>setMaxUser(e.target.value)}>{Array.from({length:5},(_,i)=><option key={i+1}>{i+1}</option>)}</select></label></div>
        <label className="job-sort-control">Sortieren nach<select value={sortBy} onChange={e=>setSortBy(e.target.value)}><option value="weighted_fit">Meine Gewichtung</option><option value="newest">Neueste zuerst</option><option value="ai_score">Höchste KI-Gesamtpassung</option><option value="user_rating">Meine höchste Bewertung</option></select></label>
      </div>
      <p>Beispiel: KI 7–10 und eigene Bewertung 4–5. Nicht bewertete Stellen werden ausgeblendet, sobald du für die jeweilige Skala einen engeren Bereich wählst.</p>
    </section>
    {status === "loading" && <p className="empty-prompts">Stellen werden geladen …</p>}
    {status === "error" && <p className="status-error">{errorMessage}</p>}
    {status === "ready" && jobs.length === 0 && <div className="jobs-empty"><BriefcaseBusiness size={24}/><strong>Noch keine passenden Stellen</strong><p>Importiere öffentliche ATS-Stellen oder erfasse ein Angebot manuell.</p><Link href="/recherche" className="primary-button">Stellenquellen verbinden</Link></div>}
    <div className="job-list">{jobs.map((job) => <article className="job-card" key={job.id}>
      <div className="job-card-top"><span className="job-source">{job.rank ? "RANG " + job.rank + " · " : ""}{job.source_name}{job.ranking_score !== null ? " · " + job.ranking_score + "/100" : ""}</span><span className="job-verification">{job.verification_status}</span></div>
      <section className="job-company-section"><span>UNTERNEHMEN</span><strong>{job.company.name}</strong>{job.company.industry && <small>{job.company.industry}</small>}{job.company.description && <p>{job.company.description.slice(0,220)}{job.company.description.length>220?"…":""}</p>}{job.company.website_url && <a href={job.company.website_url} target="_blank" rel="noreferrer">Unternehmenswebsite <ExternalLink size={12}/></a>}</section>
      <section className="job-position-section"><span>STELLE</span><h2>{job.title}</h2><div className="job-meta">{job.location && <span>{job.location}</span>}{job.employment_percent && <span>{job.employment_percent}</span>}{job.work_model && <span>{job.work_model}</span>}</div></section>
      <div className="job-rating-row"><span>KI-Passung: <b>{job.ai_fit_score === null ? "Noch nicht bewertet" : `${job.ai_fit_score}/10`}</b></span><label>Meine Bewertung <select value={job.user_rating ?? ""} onChange={e=>updatePersonalRating(job,e.target.value)}><option value="">Offen</option>{[1,2,3,4,5].map(n=><option key={n} value={n}>{n}/5</option>)}</select></label></div>
      {job.ai_fit_rationale && <div className="ai-saved-result"><div className="ai-saved-score"><strong>{job.ai_fit_score}/10</strong><span>KI-Passung</span><div className="ai-score-meter" role="meter" aria-label="KI-Passung von 1 bis 10" aria-valuemin={1} aria-valuemax={10} aria-valuenow={job.ai_fit_score ?? 1} aria-valuetext={`${job.ai_fit_score} von 10`}><span style={{width:`${(job.ai_fit_score ?? 0)*10}%`}}/></div><small>Skala 1–10</small></div><div><div className="job-fit-breakdown">{([["Unternehmens-Fit",job.ai_fit_details?.company_fit_score,job.ai_fit_details?.company_fit_rationale],["Stellen-Fit",job.ai_fit_details?.job_fit_score,job.ai_fit_details?.job_fit_rationale],["Ikigai-Fit",job.ai_fit_details?.ikigai_fit_score,job.ai_fit_details?.ikigai_fit_rationale]] as const).map(([label,score,reason])=><section key={label}><span>{label}</span><strong>{score ?? "–"}/5</strong><small>{reason ?? "Noch keine separate Begründung verfügbar."}</small></section>)}</div><strong>Warum diese Gesamtbewertung?</strong><p>{job.ai_fit_rationale}</p><small>{job.ai_fit_provider} · {job.ai_fit_model} · Konfidenz: {confidenceLabels[job.ai_fit_details?.confidence ?? ""] ?? "Nicht angegeben"}{job.ai_fit_evaluated_at ? ` · ${new Date(job.ai_fit_evaluated_at).toLocaleString("de-CH")}` : ""}</small></div></div>}
      {job.ai_fit_details && <details className="ai-details"><summary>Stärken, Lücken und Empfehlungen ansehen</summary><div className="ai-detail-grid">{(["strengths","gaps","risks","evidence","unknowns"] as const).map(key=><div key={key}><strong>{{strengths:"Stärken",gaps:"Entwicklungslücken",risks:"Risiken",evidence:"Belege",unknowns:"Offene Fragen"}[key]}</strong><ul>{(job.ai_fit_details?.[key]??[]).map((item,index)=><li key={index}>{item}</li>)}</ul></div>)}</div>{job.ai_fit_details.recommendation && <p>{job.ai_fit_details.recommendation}</p>}</details>}
      {job.description && <p className="job-description">{job.description.slice(0,260)}{job.description.length>260?"…":""}</p>}
      <div className="job-card-footer"><small>Erfasst am {new Date(job.discovered_at).toLocaleDateString("de-CH")}</small><a href={job.original_url} target="_blank" rel="noreferrer">Originalanzeige öffnen <ExternalLink size={13}/></a></div>
      <div className="job-ai-action"><button className="secondary-button" onClick={()=>setActiveEvaluation(activeEvaluation===job.id?null:job.id)}><Sparkles size={14}/>{job.ai_fit_score===null?"KI-Passung berechnen":"KI-Bewertung aktualisieren"}</button>{applicationJobIds.includes(job.id) ? <Link href="/bewerbungen" className="secondary-button"><BriefcaseBusiness size={14}/>In Bewerbungen ansehen</Link> : <button className="secondary-button" onClick={()=>addJobToApplications(job)} disabled={addingApplication===job.id}><BriefcaseBusiness size={14}/>{addingApplication===job.id?"Wird gespeichert …":"Speichern"}</button>}</div>
      {applicationFeedback[job.id] && <p className="application-feedback">{applicationFeedback[job.id]}</p>}
      {activeEvaluation===job.id && <JobEvaluationPanel job={job} providers={providers} onEvaluated={applyEvaluation}/>}
    </article>)}</div>
  </main>;
}
