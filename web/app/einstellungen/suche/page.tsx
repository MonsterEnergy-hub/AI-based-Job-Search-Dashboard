"use client";
import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, Search, Target } from "lucide-react";
import { apiRequest } from "../../../lib/api";
import "../../assistant-workspace.css";

type Profile = Record<string, unknown> & { preferences?: Record<string, unknown> | null };
type CompanySummary = { id:string; name:string; website_url?:string|null; career_url?:string|null; industry?:string|null };
type ImportResult = { source_type:string; status:string; jobs_found:number; jobs_imported:number; jobs_skipped:number; message:string };
type SourceLog = { id:string; source_type:string; requested_url:string; status:string; jobs_found:number; jobs_imported:number; message?:string|null; created_at:string };
const criteria = [
  ["ikigai","Ikigai-Passung","Interessen, Werte und Sinn"],["skills","Fähigkeiten & Erfahrung","Kompetenzen und bisherige Erfolge"],
  ["culture","Unternehmenswerte & Kultur","Arbeitsumfeld und Führungsstil"],["salary","Gehalt","Vergütung und Entwicklung"],
  ["location","Standort & Pendeldistanz","Region und Erreichbarkeit"],["work_model","Remote & Arbeitsmodell","Flexibilität und Präsenz"],
  ["industry","Branche & Tätigkeitsfeld","Aufgaben und Themen"],["growth","Entwicklungspotenzial","Lernen und Karriereperspektive"],
] as const;
type Weights = Record<(typeof criteria)[number][0], number>;
type PreferenceInsight = {
  ready: boolean;
  high_rating_count: number;
  low_rating_count: number;
  message: string;
  insights: { criterion: string; high_rating_average: number; low_rating_average: number; difference: number; suggested_weight: number }[];
  suggested_weights: Partial<Weights> | null;
};
const defaults: Weights = { ikigai:5, skills:5, culture:4, salary:3, location:3, work_model:3, industry:4, growth:4 };

export default function SearchSettingsPage() {
  const [profile,setProfile] = useState<Profile|null>(null);
  const [weights,setWeights] = useState<Weights>(defaults);
  const [error,setError] = useState("");
  const [notice,setNotice] = useState("");
  const [companies,setCompanies] = useState<CompanySummary[]>([]);
  const [sourceLogs,setSourceLogs] = useState<SourceLog[]>([]);
  const [companyName,setCompanyName] = useState("");
  const [companyWebsite,setCompanyWebsite] = useState("");
  const [companyCareer,setCompanyCareer] = useState("");
  const [companyIndustry,setCompanyIndustry] = useState("");
  const [importCompany,setImportCompany] = useState("");
  const [importUrl,setImportUrl] = useState("");
  const [importResult,setImportResult] = useState<ImportResult|null>(null);
  const [sourceBusy,setSourceBusy] = useState(false);
  const [insights,setInsights] = useState<PreferenceInsight|null>(null);

  useEffect(() => {
    apiRequest<Profile|null>("/profile").then(p => { setProfile(p); const saved=p?.preferences?.search_weights; if(saved&&typeof saved==="object") setWeights({...defaults,...saved as Partial<Weights>}); })
      .catch((e:unknown)=>setError(e instanceof Error?e.message:"Einstellungen konnten nicht geladen werden."));
    apiRequest<CompanySummary[]>("/companies").then(setCompanies).catch(()=>setCompanies([]));
    apiRequest<SourceLog[]>("/research/logs").then(setSourceLogs).catch(()=>setSourceLogs([]));
    apiRequest<PreferenceInsight>("/jobs/preferences/insights").then(setInsights).catch(()=>setInsights(null));
  },[]);

  async function saveCompany(event:FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSourceBusy(true); setError(""); setNotice("");
    try {
      await apiRequest<CompanySummary>("/companies",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({name:companyName,website_url:companyWebsite||null,career_url:companyCareer||null,industry:companyIndustry||null})});
      setNotice("Unternehmen gespeichert."); setCompanyName("");setCompanyWebsite("");setCompanyCareer("");setCompanyIndustry("");
      setCompanies(await apiRequest<CompanySummary[]>("/companies"));
    } catch(e) {setError(e instanceof Error?e.message:"Unternehmen konnte nicht gespeichert werden.");}
    finally {setSourceBusy(false);}
  }
  async function importATS(event:React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSourceBusy(true); setError("");setImportResult(null);
    try {
      const result=await apiRequest<ImportResult>("/research/ats/import",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({company_name:importCompany,career_url:importUrl})});
      setImportResult(result);setNotice(result.message);
      apiRequest<SourceLog[]>("/research/logs").then(setSourceLogs).catch(()=>undefined);
      setCompanies(await apiRequest<CompanySummary[]>("/companies"));
    } catch(e) {setError(e instanceof Error?e.message:"Stellenquelle konnte nicht importiert werden.");}
    finally {setSourceBusy(false);}
  }
  async function saveWeights(next:Weights) {
    setWeights(next);
    if(!profile) return;
    try {
      await apiRequest("/profile",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({...profile,preferences:{...(profile.preferences??{}),search_weights:next},change_note:"Suchgewichtung im KI-Dashboard angepasst"})});
      setProfile(current=>current?{...current,preferences:{...(current.preferences??{}),search_weights:next}}:current);
    } catch(e) { setError(e instanceof Error?e.message:"Suchgewichtung konnte nicht gespeichert werden."); }
  }

  return <main className="profile-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="profile-intro"><h1>Suche und Gewichtung</h1><p>Lege fest, was bei der Stellensuche zählt, und pflege eigene Quellen.</p></div>
        <section className="assistant-panel"><div className="assistant-panel-heading"><h2>Was zählt für dich?</h2><Target size={19}/></div><p className="assistant-muted">1 = gering, 5 = sehr hoch. Eine Änderung hebt die KI-Freigabe deines Profils auf; bestätige sie danach unter Master-Wissen neu.</p>
            {insights && <div className="assistant-learning">
              <div><span className="eyebrow">LERNEN AUS DEINEN BEWERTUNGEN</span><strong>{insights.ready?"Wiederkehrende Präferenzsignale":"Präferenzmuster werden aufgebaut"}</strong></div>
              <p>{insights.message}</p>
              {insights.ready && insights.suggested_weights && <><div className="assistant-learning-counts"><span>{insights.high_rating_count} hohe Bewertungen (4–5)</span><span>{insights.low_rating_count} tiefe Bewertungen (1–2)</span></div><div className="assistant-learning-list">{insights.insights.slice(0,3).map(item=><div key={item.criterion}><span>{criteria.find(([key])=>key===item.criterion)?.[1]??item.criterion}</span><strong>+{item.difference.toFixed(1)}</strong></div>)}</div><button className="assistant-secondary" onClick={()=>void saveWeights({...weights,...insights.suggested_weights})}>Vorgeschlagene Gewichte übernehmen</button></>}
            </div>}
            <details><summary>8 Gewichte für die Einzelbewertung unter «Jobs»</summary><p className="assistant-muted">Der Score der Suche im Dashboard ist eine Einschätzung der KI und wird nicht aus diesen Reglern berechnet.</p>
            {criteria.map(([key,label,hint])=><label className="weight-control" key={key}><span><strong>{label}</strong><small>{hint}</small></span><span className="weight-input"><input type="range" min="1" max="5" step="1" value={weights[key]} onChange={e=>setWeights(current=>({...current,[key]:Number(e.target.value)}))} onMouseUp={()=>void saveWeights(weights)} onTouchEnd={()=>void saveWeights(weights)} onKeyUp={()=>void saveWeights(weights)}/><b>{weights[key]}</b></span></label>)}
            </details>
          </section>
        <section className="assistant-panel assistant-source-hub">
          <div className="assistant-panel-heading"><div><span className="eyebrow">RECHERCHE & UNTERNEHMEN</span><h2>Quellen direkt im Arbeitsbereich</h2></div><Search size={19}/></div>
          <p className="assistant-muted">Unternehmen pflegen und öffentliche ATS-Stellenfeeds importieren – ohne in einen separaten Bereich zu wechseln.</p>
          <div className="assistant-source-grid">
            <form onSubmit={saveCompany}>
              <h3>Unternehmen hinzufügen</h3>
              <input required value={companyName} onChange={e=>setCompanyName(e.target.value)} placeholder="Unternehmensname"/>
              <input value={companyWebsite} onChange={e=>setCompanyWebsite(e.target.value)} placeholder="Website (optional)"/>
              <input value={companyCareer} onChange={e=>setCompanyCareer(e.target.value)} placeholder="Karriereseite (optional)"/>
              <input value={companyIndustry} onChange={e=>setCompanyIndustry(e.target.value)} placeholder="Branche (optional)"/>
              <button className="assistant-secondary" disabled={sourceBusy||!companyName.trim()}>Unternehmen speichern</button>
            </form>
            <form onSubmit={importATS}>
              <h3>Stellenquelle importieren</h3>
              <input required value={importCompany} onChange={e=>setImportCompany(e.target.value)} placeholder="Unternehmen"/>
              <input required type="url" value={importUrl} onChange={e=>setImportUrl(e.target.value)} placeholder="Öffentliche ATS-/Karriere-Feed-URL"/>
              <button className="assistant-primary" disabled={sourceBusy||!importCompany.trim()||!importUrl.trim()}>{sourceBusy?"Quelle wird geprüft …":"Öffentliche Stellen importieren"}</button>
              {importResult&&<p className="assistant-footnote">{importResult.status}: {importResult.jobs_imported} importiert, {importResult.jobs_skipped} bereits vorhanden.</p>}
            </form>
          </div>
          <div className="assistant-company-strip"><strong>{companies.length} Unternehmen im lokalen Profil</strong>{companies.slice(0,8).map(company=><span key={company.id}>{company.name}{company.industry?" · "+company.industry:""}</span>)}</div>
          <div className="assistant-source-logs"><strong>Letzte Quellenaktivität</strong>{sourceLogs.slice(0,5).map(log=><div key={log.id}><span>{log.source_type} · {log.status}</span><small>{log.jobs_imported} importiert · {new Date(log.created_at).toLocaleString("de-CH")}</small></div>)}{sourceLogs.length===0&&<small>Noch keine Importvorgänge.</small>}</div>
          <p className="assistant-footnote">Unterstützt: Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio und Teamtailor. Zugriffssperren, Login-Schranken oder Rate-Limits werden nicht umgangen.</p>
        </section>
      {notice&&<p className="assistant-notice">{notice}</p>}{error&&<p className="assistant-error">{error}</p>}
  </main>;
}
