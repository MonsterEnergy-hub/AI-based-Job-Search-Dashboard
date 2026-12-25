"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "../../lib/api";
import ChatPanel from "./chat-panel";
import HeaderControls, { type Version } from "./header-controls";
import IkigaiPanel from "./ikigai-panel";
import LifeTicker from "./life-ticker";
import PromptPanel from "./prompt-panel";
import SearchRules from "./search-rules";
import VersionB from "./version-b";
import { errorText, json, type Application, type Job, type Profile, type ChatStatus, type Range } from "./types";
import "./dashboard.css";

export default function Dashboard() {
  const [version, setVersion] = useState<Version>("a");
  const [profile, setProfile] = useState<Profile | null>(null);
  const [search, setSearch] = useState<{ terms: string[]; location: string }>({ terms: [], location: "" });
  const [jobs, setJobs] = useState<Job[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [adding, setAdding] = useState(false);
  const [searchRequest, setSearchRequest] = useState(0);
  const [editRequest, setEditRequest] = useState<{ kind: "search" | "general"; at: number }>({ kind: "search", at: 0 });
  const [range, setRange] = useState<Range>({ score_min: 1, score_max: 10, rating_min: 4, rating_max: 5 });
  const [chatStatus, setChatStatus] = useState<ChatStatus | null>(null);
  useEffect(() => { apiRequest<Range>("/assistant/search-range").then(setRange).catch(() => undefined); }, []);
  const [reviewKey, setReviewKey] = useState(0);
  const [error, setError] = useState("");

  const loadJobs = useCallback(async () => setJobs(await apiRequest<Job[]>("/jobs?sort_by=ai_score")), []);
  const loadProfile = useCallback(async () => {
    const [nextProfile, nextSearch] = await Promise.all([apiRequest<Profile | null>("/profile"), apiRequest<{ terms: string[]; location: string }>("/ikigai/search-terms")]);
    setProfile(nextProfile); setSearch(nextSearch); setReviewKey((value) => value + 1);
  }, []);
  useEffect(() => {
    try { if (localStorage.getItem("careeros-version") === "b") setVersion("b"); } catch { /* Auswahl ist nur Komfort */ }
    Promise.all([loadProfile(), loadJobs(), apiRequest<Application[]>("/applications").then(setApplications)])
      .catch((reason: unknown) => setError(errorText(reason, "CareerOS konnte nicht geladen werden.")));
  }, [loadJobs, loadProfile]);

  function changeVersion(next: Version) {
    setVersion(next);
    try { localStorage.setItem("careeros-version", next); } catch { /* Auswahl ist nur Komfort */ }
  }
  async function guarded(action: () => Promise<void>) {
    setError("");
    try { await action(); } catch (reason) { setError(errorText(reason, "Die Änderung konnte nicht gespeichert werden.")); }
  }
  const move = (application: Application, status: string) => guarded(async () => {
    // Nach dem Nachfassen beginnt keine neue Wochenfrist; den nächsten Termin setzt man selbst.
    const updated = application.status === "Zu kontaktieren" && status === "Im Rennen"
      ? await apiRequest<Application>(`/applications/${application.id}/follow-up/complete`, json("POST", {}))
      : await apiRequest<Application>("/applications/" + application.id, json("PATCH", { status }));
    setApplications((current) => current.map((item) => item.id === updated.id ? updated : item));
  });
  const categorize = (job: Job, status: string) => {
    const existing = applications.find((item) => item.job_id === job.id);
    if (existing) return move(existing, status);
    return guarded(async () => {
      const created = await apiRequest<Application>("/applications", json("POST", { job_id: job.id, status }));
      setApplications((current) => [created, ...current]);
    });
  };
  const rate = (job: Job, rating: number | null) => guarded(async () => {
    const updated = await apiRequest<Job>(`/jobs/${job.id}/ratings`, json("PATCH", { ai_fit_score: job.ai_fit_score, user_rating: rating }));
    setJobs((current) => current.map((item) => item.id === job.id ? { ...item, user_rating: updated.user_rating } : item));
    setReviewKey((value) => value + 1);
  });
  const deleteIkigai = () => guarded(async () => { await apiRequest("/ikigai", { method: "DELETE" }); await loadProfile(); });
  function openPrompt(kind: "search" | "general") {
    changeVersion("a");
    setEditRequest((value) => ({ kind, at: value.at + 1 }));
  }

  // Immer nur der eine nächste Schritt.
  function nextStep() {
    if (!profile?.ikigai?.synthesis?.result) return <>Nächster Schritt: <Link href="/ikigai-interview">Ikigai ausfüllen</Link>, dann trifft die Suche besser.</>;
    if (!profile.ai_reviewed_for_context) return <>Nächster Schritt: <Link href="/einstellungen/wissen">Profil prüfen und freigeben</Link>.</>;
    if (!chatStatus) return "";
    if (!chatStatus.connected) return <>Nächster Schritt: <Link href="/einstellungen">mit Claude oder ChatGPT verbinden</Link>.</>;
    if (!chatStatus.approved) return "Nächster Schritt: Kurzfassung unten im KI-Chat unter «Stellen» ansehen und freigeben.";
    return "Alles bereit. Starte deine Suche.";
  }

  return <main className="dash">
    <header className="dash-top"><h1>CareerOS</h1>
      <HeaderControls version={version} onVersion={changeVersion} onDeleteIkigai={deleteIkigai} onEditPrompt={() => openPrompt("search")} onTemplate={() => openPrompt("general")} onAddRule={() => { changeVersion("a"); setAdding(true); }}/>
    </header>
    {error && <p className="dash-error" role="alert">{error}</p>}
    {version === "b" ? <VersionB/> : <>
      <SearchRules range={range} nextStep={nextStep()} onStart={(value) => { setRange(value); setSearchRequest((current) => current + 1); }}/>
      <IkigaiPanel profile={profile} terms={search.terms} location={search.location}/>
      <LifeTicker applications={applications} onMove={(item, status) => void move(item, status)}/>
      <div className="dash-columns">
        <ChatPanel range={range} onStatus={setChatStatus} searchRequest={searchRequest} jobs={jobs} applications={applications} reloadJobs={async () => { await Promise.all([loadJobs(), loadProfile()]); }} reviewKey={String(reviewKey)} onCategory={(job, status) => void categorize(job, status)} onRate={(job, value) => void rate(job, value)}/>
        <PromptPanel editRequest={editRequest} adding={adding} onAddingDone={() => setAdding(false)}/>
      </div>
    </>}
  </main>;
}
