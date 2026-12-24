"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BriefcaseBusiness, CalendarClock, ExternalLink, History, Plus, Save, Search, CheckCircle2 } from "lucide-react";
import { apiRequest } from "../../lib/api";

const STATUSES = ["Speichern", "Im Rennen", "Zu kontaktieren", "Angebote", "Archiviert"] as const;
type Status = typeof STATUSES[number];
type Application = {
  id: string; job_id: string; status: Status; notes: string | null;
  contact_name: string | null; contact_role: string | null; contact_email: string | null;
  applied_at: string | null; follow_up_at: string | null; follow_up_anchor_at: string | null;
  last_follow_up_at: string | null; updated_at: string;
  job: { id: string; title: string; location: string | null; original_url: string; ai_fit_score: number | null; user_rating: number | null; company: { name: string } };
};
type Event = { id: string; from_status: string | null; to_status: string; note: string | null; created_at: string };
type Draft = { notes: string; contact_name: string; contact_role: string; contact_email: string; follow_up_date: string };
type FollowUpDraft = { note: string; next_date: string };

const GROUPS: { title: Status; description: string }[] = [
  { title: "Speichern", description: "Deine persönliche Merkliste – noch keine Bewerbung eingereicht." },
  { title: "Im Rennen", description: "Bewerbungen, die aktiv verfolgt werden." },
  { title: "Zu kontaktieren", description: "Follow-ups, die du manuell erledigen solltest." },
  { title: "Angebote", description: "Konkrete Vertrags- oder vergleichbare Angebote." },
  { title: "Archiviert", description: "Von dir abgeschlossene Stellen – nichts wird automatisch archiviert." },
];

function dateInputValue(value: string | null): string {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (part: number) => String(part).padStart(2, "0");
  return date.getFullYear() + "-" + pad(date.getMonth()+1) + "-" + pad(date.getDate());
}
function formatDate(value: string | null): string {
  return value ? new Date(value).toLocaleDateString("de-CH") : "Nicht festgelegt";
}

export default function ApplicationsPage() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [query, setQuery] = useState("");
  const [status, setStatus] = useState<Status | "Alle">("Alle");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [events, setEvents] = useState<Record<string, Event[]>>({});
  const [expandedEvents, setExpandedEvents] = useState<string | null>(null);
  const [drafts, setDrafts] = useState<Record<string, Draft>>({});
  const [followUpDrafts, setFollowUpDrafts] = useState<Record<string, FollowUpDraft>>({});
  const [saving, setSaving] = useState<string | null>(null);

  const loadApplications = useCallback(async () => {
    setLoading(true); setError("");
    try {
      const data = await apiRequest<Application[]>("/applications");
      setApplications(data);
      setDrafts(Object.fromEntries(data.map(item => [item.id, {
        notes: item.notes ?? "", contact_name: item.contact_name ?? "", contact_role: item.contact_role ?? "",
        contact_email: item.contact_email ?? "", follow_up_date: dateInputValue(item.follow_up_at),
      }])));
      setFollowUpDrafts(Object.fromEntries(data.map(item => [item.id, { note: "", next_date: "" }])));
    } catch (err) { setError(err instanceof Error ? err.message : "Stellen konnten nicht geladen werden."); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void loadApplications(); }, [loadApplications]);

  const filtered = useMemo(() => applications.filter(item =>
    (status === "Alle" || item.status === status) &&
    (!query.trim() || (item.job.title + " " + item.job.company.name + " " + (item.job.location ?? "")).toLocaleLowerCase("de").includes(query.trim().toLocaleLowerCase("de")))
  ), [applications, query, status]);

  async function changeStatus(item: Application, nextStatus: Status) {
    setError(""); setNotice("");
    try {
      const updated = await apiRequest<Application>("/applications/" + item.id, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: nextStatus, event_note: "Status manuell in CareerOS geändert." }),
      });
      setApplications(current => current.map(value => value.id === item.id ? updated : value));
      setNotice("Status auf „" + nextStatus + "“ gesetzt.");
    } catch (err) { setError(err instanceof Error ? err.message : "Status konnte nicht geändert werden."); }
  }

  async function saveDetails(item: Application) {
    const draft = drafts[item.id]; if (!draft) return;
    setSaving(item.id); setError(""); setNotice("");
    try {
      const updated = await apiRequest<Application>("/applications/" + item.id, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          notes: draft.notes || null, contact_name: draft.contact_name || null,
          contact_role: draft.contact_role || null, contact_email: draft.contact_email || null,
          follow_up_at: draft.follow_up_date ? new Date(draft.follow_up_date + "T12:00:00").toISOString() : null,
        }),
      });
      setApplications(current => current.map(value => value.id === item.id ? updated : value));
      setNotice("Änderungen lokal gespeichert.");
    } catch (err) { setError(err instanceof Error ? err.message : "Änderungen konnten nicht gespeichert werden."); }
    finally { setSaving(null); }
  }

  async function completeFollowUp(item: Application) {
    const draft = followUpDrafts[item.id] ?? { note: "", next_date: "" };
    setSaving(item.id); setError(""); setNotice("");
    try {
      const updated = await apiRequest<Application>("/applications/" + item.id + "/follow-up/complete", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          note: draft.note || null,
          next_follow_up_at: draft.next_date ? new Date(draft.next_date + "T12:00:00").toISOString() : null,
        }),
      });
      setApplications(current => current.map(value => value.id === item.id ? updated : value));
      setFollowUpDrafts(current => ({ ...current, [item.id]: { note: "", next_date: "" } }));
      setNotice(draft.next_date ? "Follow-up erledigt. Dein nächster Termin wurde gespeichert." : "Follow-up erledigt. Es gibt keine automatische nächste Erinnerung.");
    } catch (err) { setError(err instanceof Error ? err.message : "Follow-up konnte nicht abgeschlossen werden."); }
    finally { setSaving(null); }
  }

  async function toggleEvents(item: Application) {
    if (expandedEvents === item.id) { setExpandedEvents(null); return; }
    setExpandedEvents(item.id);
    try {
      const data = await apiRequest<Event[]>("/applications/" + item.id + "/events");
      setEvents(current => ({ ...current, [item.id]: data }));
    } catch (err) { setError(err instanceof Error ? err.message : "Verlauf konnte nicht geladen werden."); }
  }

  function updateDraft(id: string, field: keyof Draft, value: string) {
    setDrafts(current => ({ ...current, [id]: { ...(current[id] ?? { notes:"",contact_name:"",contact_role:"",contact_email:"",follow_up_date:"" }), [field]: value } }));
  }

  const dueTasks = applications.filter(item => item.status === "Zu kontaktieren");
  const activeCount = applications.filter(item => item.status !== "Archiviert").length;

  return <main className="profile-page applications-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="profile-intro"><span className="eyebrow">DEIN BEWERBUNGS-COCKPIT</span><h1>Meine Stellen</h1><p>Deine persönliche Auswahl, Bewerbungen und Follow-ups an einem Ort. Recherchetreffer werden erst nach deinem Klick auf „Speichern“ übernommen.</p></div>
    <div className="application-metrics">
      {GROUPS.map(group => <button key={group.title} className={status===group.title?"application-metric active":"application-metric"} onClick={()=>setStatus(status===group.title?"Alle":group.title)}><strong>{applications.filter(item=>item.status===group.title).length}</strong><span>{group.title}</span></button>)}
      <div className="application-metric"><strong>{activeCount}</strong><span>Aktiv gesamt</span></div>
    </div>
    <section className="follow-up-summary">
      <div><span className="eyebrow">MEINE AUFGABEN</span><h2>Zu kontaktieren <span>{dueTasks.length}</span></h2><p>Fällige Follow-ups. Nach dem Abhaken bestimmst du selbst, ob und wann du erneut nachfasst.</p></div>
      {dueTasks.length>0 && <ul>{dueTasks.slice(0,4).map(item=><li key={item.id}><strong>{item.job.company.name}</strong><span>{item.job.title} · fällig seit {formatDate(item.follow_up_at)}</span></li>)}</ul>}
    </section>
    <div className="application-toolbar">
      <label className="application-search"><Search size={15}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Stelle, Unternehmen oder Ort suchen"/></label>
      <label className="application-status-filter">Kategorie<select value={status} onChange={e=>setStatus(e.target.value as Status|"Alle")}><option value="Alle">Alle Kategorien</option>{STATUSES.map(value=><option key={value}>{value}</option>)}</select></label>
      <Link href="/jobs" className="secondary-button"><Plus size={14}/> Stellen entdecken</Link>
    </div>
    {error && <p className="status-error">{error}</p>}{notice && <p className="status-success">{notice}</p>}
    {loading && <p className="empty-prompts">Deine Stellen werden geladen …</p>}
    {!loading && applications.length===0 && <div className="jobs-empty"><BriefcaseBusiness size={25}/><strong>Deine persönliche Stellenliste ist noch leer</strong><p>Übernimm interessante Recherchetreffer manuell über „Speichern“.</p><Link href="/jobs" className="primary-button">Stellen entdecken</Link></div>}
    {!loading && filtered.length===0 && applications.length>0 && <div className="jobs-empty"><Search size={22}/><strong>Keine passenden Stellen</strong><p>Ändere den Suchbegriff oder die Kategorie.</p></div>}
    {!loading && filtered.length>0 && <div className="application-board">{GROUPS.filter(group=>status==="Alle"||group.title===status).map(group=>{
      const items=filtered.filter(item=>item.status===group.title);
      return <section className="application-lane" key={group.title}>
        <header><div><span className="eyebrow">KATEGORIE</span><h2>{group.title}</h2><p>{group.description}</p></div><span className="application-count">{items.length}</span></header>
        {items.length===0 && <p className="application-lane-empty">Noch keine Einträge</p>}
        {items.map(item=>{
          const draft=drafts[item.id]??{notes:"",contact_name:"",contact_role:"",contact_email:"",follow_up_date:""};
          const followDraft=followUpDrafts[item.id]??{note:"",next_date:""};
          return <article className="application-card" key={item.id}>
            <div className="application-card-top"><span>{item.job.company.name}</span><a href={item.job.original_url} target="_blank" rel="noreferrer" aria-label="Originalanzeige öffnen"><ExternalLink size={13}/></a></div>
            <h3>{item.job.title}</h3>{item.job.location&&<p className="application-location">{item.job.location}</p>}
            <div className="application-score-row">{item.job.ai_fit_score!==null&&<span>KI-Passung <strong>{item.job.ai_fit_score}/10</strong></span>}{item.job.user_rating!==null&&<span>Deine Bewertung <strong>{item.job.user_rating}/5</strong></span>}</div>
            {item.applied_at&&<p className="application-date">Beworben am {formatDate(item.applied_at)}</p>}
            {item.last_follow_up_at&&<p className="application-date">Zuletzt kontaktiert am {formatDate(item.last_follow_up_at)}</p>}
            {item.follow_up_at&&<p className="application-follow-up"><CalendarClock size={13}/> Nächstes Follow-up: {formatDate(item.follow_up_at)}</p>}
            <label className="application-status-label">Kategorie manuell ändern<select value={item.status} onChange={e=>changeStatus(item,e.target.value as Status)}>{STATUSES.map(value=><option key={value}>{value}</option>)}</select></label>
            {item.status==="Zu kontaktieren"&&<div className="follow-up-complete">
              <strong>Follow-up dokumentieren</strong>
              <label>Was ist passiert? <textarea rows={2} value={followDraft.note} onChange={e=>setFollowUpDrafts(current=>({...current,[item.id]:{...followDraft,note:e.target.value}}))} placeholder="z. B. HR telefonisch erreicht, Rückmeldung nächste Woche …"/></label>
              <label>Nächstes Follow-up (optional) <input type="date" value={followDraft.next_date} onChange={e=>setFollowUpDrafts(current=>({...current,[item.id]:{...followDraft,next_date:e.target.value}}))}/></label>
              <button className="primary-button" onClick={()=>completeFollowUp(item)} disabled={saving===item.id}><CheckCircle2 size={14}/> {saving===item.id?"Speichert …":"Follow-up abhaken"}</button>
              <small>Ohne neues Datum wird keine weitere Erinnerung geplant. Die Stelle kehrt nach dem Abhaken zu „Im Rennen“ zurück.</small>
            </div>}
            <details className="application-details"><summary>Notizen, Kontakt & Termin</summary>
              <label>Notizen<textarea rows={3} value={draft.notes} onChange={e=>updateDraft(item.id,"notes",e.target.value)} placeholder="Gesprächsnotizen, offene Fragen, nächste Schritte …"/></label>
              <div className="application-contact-grid">
                <label>Kontaktperson<input value={draft.contact_name} onChange={e=>updateDraft(item.id,"contact_name",e.target.value)} placeholder="Name"/></label>
                <label>Funktion<input value={draft.contact_role} onChange={e=>updateDraft(item.id,"contact_role",e.target.value)} placeholder="z. B. Recruiting"/></label>
                <label>E-Mail<input type="email" value={draft.contact_email} onChange={e=>updateDraft(item.id,"contact_email",e.target.value)} placeholder="kontakt@unternehmen.ch"/></label>
                <label>Nächstes Follow-up<input type="date" value={draft.follow_up_date} onChange={e=>updateDraft(item.id,"follow_up_date",e.target.value)}/></label>
              </div>
              <button className="secondary-button application-save" onClick={()=>saveDetails(item)} disabled={saving===item.id}><Save size={13}/>{saving===item.id?"Speichert …":"Lokal speichern"}</button>
            </details>
            <button className="application-history-button" onClick={()=>toggleEvents(item)}><History size={13}/>{expandedEvents===item.id?"Verlauf schliessen":"Verlauf ansehen"}</button>
            {expandedEvents===item.id&&<ol className="application-timeline">{(events[item.id]??[]).map(event=><li key={event.id}><strong>{event.to_status}</strong><span>{new Date(event.created_at).toLocaleString("de-CH")}</span>{event.note&&<p>{event.note}</p>}</li>)}</ol>}
          </article>;
        })}
      </section>;
    })}</div>}
    <p className="application-privacy-note"><CalendarClock size={13}/> Deine Stellen, Kontakte, Notizen und Erinnerungen bleiben lokal. CareerOS versendet keine Nachrichten automatisch.</p>
  </main>;
}
