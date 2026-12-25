"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowUp, Plus, Search, MessageCircle } from "lucide-react";
import { apiRequest } from "../../lib/api";
import JobCard from "./job-card";
import RichText from "./rich-text";
import { errorText, json, type Application, type Job } from "./types";

type Line = { role: "user" | "assistant"; content: string };
type Provider = { id: string; name: string; connected: boolean; message?: string };
type Context = { available: boolean; context: unknown; digest: string | null };
type Conversation = { id: string; title: string };

export default function ChatPanel({ jobs, applications, reloadJobs, onCategory, onRate, reviewKey }: {
  jobs: Job[]; applications: Application[]; reloadJobs: () => Promise<void>; reviewKey: string;
  onCategory: (job: Job, status: string) => void; onRate: (job: Job, rating: number | null) => void;
}) {
  const [mode, setMode] = useState<"chat" | "search">("chat");
  const [providers, setProviders] = useState<Provider[] | null>(null);
  const [provider, setProvider] = useState("claude_code");
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [context, setContext] = useState<Context | null>(null);
  const [approved, setApproved] = useState<string | null>(null);
  const [found, setFound] = useState<string[]>([]);
  const scroller = useRef<HTMLDivElement>(null);

  const subscription = providers?.find((item) => item.id === "claude_code");
  const useProfile = Boolean(approved && context?.digest === approved);

  useEffect(() => {
    apiRequest<Provider[]>("/providers", {}, { timeoutMs: 25_000 }).then((rows) => {
      setProviders(rows);
      const connected = rows.find((item) => item.connected);
      if (connected) setProvider(connected.id);
    }).catch(() => setProviders([]));
    apiRequest<Conversation[]>("/assistant/conversations").then(setConversations).catch(() => setConversations([]));
  }, []);
  useEffect(() => {
    apiRequest<Context>("/assistant/context").then(setContext).catch(() => setContext(null));
  }, [reviewKey]);
  useEffect(() => {
    let current = true;
    setModels([]); setModel("");
    if (!providers?.find((item) => item.id === provider)?.connected) return;
    apiRequest<{ models: string[]; recommendation?: { model?: string | null } }>(`/providers/${provider}/models?task=chat`, {}, { timeoutMs: 25_000 })
      .then((data) => { if (current) { setModels(data.models); setModel(data.recommendation?.model ?? data.models[0] ?? ""); } })
      .catch((reason: unknown) => { if (current) setError(errorText(reason, "Modelle konnten nicht geladen werden.")); });
    return () => { current = false; };
  }, [provider, providers]);
  // Nur im Chatfenster scrollen, nie die ganze Seite: Chat ans Ende, Stellenliste zum besten Treffer.
  useEffect(() => { const box = scroller.current; if (box) box.scrollTop = mode === "chat" ? box.scrollHeight : 0; }, [lines, busy, mode, found]);

  async function openConversation(id: string) {
    setError(""); setMode("chat");
    if (!id) { setConversationId(null); setLines([]); return; }
    try {
      const detail = await apiRequest<{ messages: Line[] }>("/assistant/conversations/" + id);
      setConversationId(id); setLines(detail.messages);
    } catch (reason) { setError(errorText(reason, "Chat konnte nicht geladen werden.")); }
  }

  async function sendChat(text: string) {
    let id = conversationId;
    if (!id) { id = (await apiRequest<{ id: string }>("/assistant/conversations", { method: "POST" })).id; setConversationId(id); }
    setLines((current) => [...current, { role: "user", content: text }]); setInput("");
    try {
      const result = await apiRequest<{ answer: string }>("/assistant/chat", json("POST", {
        provider, model, conversation_id: id, messages: [{ role: "user", content: text }], context_digest: useProfile ? approved : null,
      }), { timeoutMs: 200_000 });
      setLines((current) => [...current, { role: "assistant", content: result.answer }]);
      setConversations(await apiRequest<Conversation[]>("/assistant/conversations"));
    } catch (reason) { setLines((current) => current.slice(0, -1)); setInput(text); throw reason; }
  }

  async function searchJobs(text: string) {
    const result = await apiRequest<{ job_ids: string[]; new: number; known: number; note: string }>("/assistant/job-search",
      json("POST", { query: text, model, context_digest: approved }), { timeoutMs: 440_000 });
    await reloadJobs(); setFound(result.job_ids);
    setNote([result.new === 0 ? "Keine neuen Stellen gefunden." : result.new === 1 ? "1 neue Stelle." : result.new + " neue Stellen.", result.known ? result.known + " bereits gezeigte ausgeblendet." : "", result.note].filter(Boolean).join(" "));
  }

  async function submit() {
    const text = input.trim();
    if (!text || !model || busy) return;
    setBusy(true); setError(""); setNote("");
    try { if (mode === "chat") await sendChat(text); else await searchJobs(text); }
    catch (reason) { setError(errorText(reason, "Die Anfrage ist fehlgeschlagen.")); }
    finally { setBusy(false); }
  }

  const known = new Map(applications.map((item) => [item.job_id, item]));
  const shown = found.length ? found.map((id) => jobs.find((job) => job.id === id)).filter((job): job is Job => Boolean(job))
    : jobs.filter((job) => !known.has(job.id)).slice(0, 10);
  const searchBlocked = mode === "search" && (!subscription?.connected || provider !== "claude_code" || !useProfile);

  return <section className="dash-card chat" aria-labelledby="chat-title">
    <header className="chat-head"><h2 id="chat-title">KI-Chat</h2>
      <div className="segmented" role="group" aria-label="Modus">
        <button type="button" aria-pressed={mode === "chat"} onClick={() => setMode("chat")}><MessageCircle size={15}/> Chat</button>
        <button type="button" aria-pressed={mode === "search"} onClick={() => setMode("search")}><Search size={15}/> Stellen</button>
      </div>
    </header>
    <div className="chat-options">
      <select aria-label="KI-Verbindung" value={provider} onChange={(event) => { setProvider(event.target.value); setError(""); }}>{(providers ?? []).map((item) => <option key={item.id} value={item.id} disabled={!item.connected}>{item.name}{item.connected ? "" : " (nicht verbunden)"}</option>)}</select>
      <select aria-label="Modell" value={model} onChange={(event) => setModel(event.target.value)} disabled={!models.length}>{models.length ? models.map((item) => <option key={item}>{item}</option>) : <option value="">Kein Modell</option>}</select>
      {mode === "chat" && <><select aria-label="Früherer Chat" value={conversationId ?? ""} onChange={(event) => void openConversation(event.target.value)}><option value="">Neuer Chat</option>{conversations.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}</select>
        <button type="button" className="icon-button" aria-label="Neuen Chat beginnen" onClick={() => void openConversation("")}><Plus size={17}/></button></>}
    </div>
    {providers && !subscription?.connected && <p className="dash-notice">{subscription?.message ?? "Die lokale API ist nicht erreichbar."} <Link href="/einstellungen">Verbindung ansehen</Link></p>}

    <div className="chat-scroll" aria-live="polite" ref={scroller}>
      {mode === "chat" ? <>
        {lines.length === 0 && !busy && <p className="chat-empty">Frag zum Beispiel: «Welche Rolle passt zu meinen Stärken?»</p>}
        {lines.map((line, index) => <div key={index} className={"bubble " + line.role}>{line.role === "assistant" ? <RichText text={line.content}/> : line.content}</div>)}
      </> : <>
        {shown.length === 0 && !busy && <p className="chat-empty">Beschreibe unten, was du suchst. Die Treffer erscheinen hier mit Score, Link und Life-Ticker-Auswahl.</p>}
        {!found.length && shown.length > 0 && <p className="dash-muted">Gefundene Stellen, die du noch nicht abgelegt hast</p>}
        {shown.map((job) => <JobCard key={job.id} job={job} application={known.get(job.id)} onCategory={onCategory} onRate={onRate}/>)}
      </>}
      {busy && <p className="dash-muted">{mode === "chat" ? "Claude antwortet …" : "Claude durchsucht das Web. Das kann einige Minuten dauern …"}</p>}
    </div>

    {note && <p className="dash-notice" role="status">{note}</p>}
    {error && <p className="dash-error" role="alert">{error}</p>}
    <details className="context-check"><summary>{useProfile ? "Profil wird mitgesendet" : mode === "search" ? "Für die Suche zuerst Profil freigeben" : "Profil wird nicht mitgesendet"}</summary>
      {context?.available ? <><p className="dash-muted">Höchstens diese bereinigte Kurzfassung geht mit deiner Anfrage mit, bei der Stellensuche nur ein Teil davon. Neue Stellenbewertungen (Titel, Firma, Note) kommen automatisch dazu. Prüfe, ob noch etwas Persönliches darin steht.</p><pre>{JSON.stringify(context.context, null, 2)}</pre>
        <label><input type="checkbox" checked={useProfile} onChange={(event) => setApproved(event.target.checked ? context.digest : null)}/> Geprüft, mitsenden</label></>
        : <p className="dash-muted">Gib zuerst dein Karriereprofil unter <Link href="/einstellungen/wissen">Master-Wissen</Link> frei.</p>}
    </details>
    <form className="chat-form" onSubmit={(event) => { event.preventDefault(); void submit(); }}>
      <textarea rows={2} aria-label={mode === "chat" ? "Nachricht" : "Suchauftrag"} value={input} maxLength={mode === "chat" ? 8000 : 600} onChange={(event) => setInput(event.target.value)}
        onKeyDown={(event) => { if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) { event.preventDefault(); if (!searchBlocked) void submit(); } }}
        placeholder={mode === "chat" ? "Nachricht an Claude" : "z. B. Projektleitung Bildung, Zürich, 80 bis 100 Prozent"}/>
      <button type="submit" className="dash-primary" aria-label={mode === "chat" ? "Senden" : "Stellen suchen"} disabled={busy || !input.trim() || !model || searchBlocked}>{mode === "chat" ? <ArrowUp size={18}/> : <Search size={18}/>}</button>
    </form>
  </section>;
}
