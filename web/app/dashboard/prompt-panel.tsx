"use client";
import { useEffect, useState } from "react";
import { Check, Copy } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { errorText, json, type Prompt } from "./types";

export default function PromptPanel({ adding, onAddingDone }: { adding: boolean; onAddingDone: () => void }) {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [activeId, setActiveId] = useState("");
  const [text, setText] = useState("");
  const [rule, setRule] = useState({ title: "", instructions: "" });
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const active = prompts.find((item) => item.id === activeId);
  const changed = Boolean(text.trim()) && text !== (active?.prompt_text ?? "");

  function show(prompt?: Prompt) { setActiveId(prompt?.id ?? ""); setText(prompt?.prompt_text ?? ""); }
  useEffect(() => {
    apiRequest<Prompt[]>("/search-prompts").then((rows) => { const general = rows.filter((row) => row.platform === "general"); setPrompts(general); show(general[0]); })
      .catch((reason: unknown) => setError(errorText(reason, "Master-Prompt konnte nicht geladen werden.")));
  }, []);

  async function run(action: () => Promise<string>) {
    setBusy(true); setError(""); setMessage("");
    try { setMessage(await action()); } catch (reason) { setError(errorText(reason, "Das hat nicht geklappt.")); } finally { setBusy(false); }
  }
  const store = (prompt: Prompt) => { setPrompts((current) => [prompt, ...current]); show(prompt); };
  const generate = () => run(async () => {
    const [fresh] = await apiRequest<Prompt[]>("/search-prompts/generate", json("POST", { platforms: ["general"] }), { timeoutMs: 30_000 });
    store(fresh); return "Aus deinem aktuellen Profil und deinen Regeln erstellt.";
  });
  const save = () => run(async () => { store(await apiRequest<Prompt>("/search-prompts", json("POST", { platform: "general", prompt_text: text }))); return "Als neue Version gespeichert."; });
  const copy = () => run(async () => { try { await navigator.clipboard.writeText(text); return "Kopiert."; } catch { throw new Error("Kopieren nicht möglich. Markiere den Text von Hand."); } });
  const addRule = () => run(async () => {
    await apiRequest("/master-knowledge/rules", json("POST", rule));
    setRule({ title: "", instructions: "" }); onAddingDone();
    return "Regel gespeichert. Der Chat hält sich ab sofort daran; erstelle den Prompt neu, damit sie auch dort steht.";
  });

  return <section className="dash-card prompt" id="master-prompt" aria-labelledby="prompt-title">
    <header className="chat-head"><h2 id="prompt-title">Master-Prompt</h2>
      {prompts.length > 0 && <select aria-label="Version" value={activeId} onChange={(event) => show(prompts.find((item) => item.id === event.target.value))}>{prompts.map((item) => <option key={item.id} value={item.id}>Version {item.version}</option>)}</select>}
    </header>
    {adding && <form className="rule-form" onSubmit={(event) => { event.preventDefault(); void addRule(); }}>
      <label>Neue Regel<input autoFocus required maxLength={200} value={rule.title} onChange={(event) => setRule({ ...rule, title: event.target.value })} placeholder="z. B. Pensum"/></label>
      <label>Was gilt immer?<textarea required rows={3} value={rule.instructions} onChange={(event) => setRule({ ...rule, instructions: event.target.value })} placeholder="z. B. Zeig mir nur Stellen ab 80 Prozent."/></label>
      <div className="button-row"><button className="dash-primary" disabled={busy}>Regel speichern</button><button type="button" className="dash-secondary" onClick={onAddingDone}>Abbrechen</button></div>
    </form>}
    <textarea id="master-prompt-text" className="prompt-text" aria-label="Master-Prompt bearbeiten" value={text} onChange={(event) => { setText(event.target.value); setMessage(""); }} placeholder="Noch kein Master-Prompt. Erstelle ihn aus deinem Profil oder schreib deinen eigenen."/>
    <div className="button-row">
      <button type="button" className="dash-primary" disabled={!text.trim() || busy} onClick={() => void copy()}>{message === "Kopiert." ? <Check size={16}/> : <Copy size={16}/>} Kopieren</button>
      {changed && <button type="button" className="dash-secondary" disabled={busy || text.trim().length < 20} onClick={() => void save()}>Änderung speichern</button>}
      <button type="button" className="dash-secondary" disabled={busy} onClick={() => void generate()}>{prompts.length ? "Neu erstellen" : "Erstellen"}</button>
    </div>
    {message && <p className="dash-notice" role="status">{message}</p>}{error && <p className="dash-error" role="alert">{error}</p>}
  </section>;
}
