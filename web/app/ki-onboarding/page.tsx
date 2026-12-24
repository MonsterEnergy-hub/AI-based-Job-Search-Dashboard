"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, CheckCircle2, ExternalLink, KeyRound, LoaderCircle, ShieldCheck, Sparkles, Unplug } from "lucide-react";
import { apiRequest } from "../../lib/api";

type ProviderId = "openai" | "anthropic" | "gemini";
type ProviderState = { id: ProviderId; name: string; connected: boolean; storage: string };
type ProviderMeta = {
  id: ProviderId; name: string; short: string; description: string;
  appUrl: string; keyUrl: string; appLabel: string;
};

const providerMeta: ProviderMeta[] = [
  { id: "openai", name: "ChatGPT / OpenAI", short: "OpenAI", description: "ChatGPT im Browser öffnen oder einen OpenAI-API-Schlüssel für CareerOS einrichten.", appUrl: "https://chatgpt.com/", keyUrl: "https://platform.openai.com/api-keys", appLabel: "ChatGPT öffnen" },
  { id: "anthropic", name: "Claude", short: "Anthropic", description: "Claude im Browser öffnen oder einen Anthropic-API-Schlüssel für CareerOS einrichten.", appUrl: "https://claude.ai/", keyUrl: "https://console.anthropic.com/settings/keys", appLabel: "Claude öffnen" },
  { id: "gemini", name: "Google Gemini", short: "Gemini", description: "Gemini im Browser öffnen oder einen Gemini-API-Schlüssel für CareerOS einrichten.", appUrl: "https://gemini.google.com/app", keyUrl: "https://aistudio.google.com/app/apikey", appLabel: "Gemini öffnen" },
];

export default function AIOnboardingPage() {
  const router = useRouter();
  const [providers, setProviders] = useState<ProviderState[]>([]);
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [verified, setVerified] = useState<Record<string, boolean>>({});
  const [busy, setBusy] = useState("");
  const [messages, setMessages] = useState<Record<string, { text: string; success: boolean }>>({});
  const [error, setError] = useState("");

  async function refresh() {
    try { setProviders(await apiRequest<ProviderState[]>("/providers")); setError(""); }
    catch (err) { setError(err instanceof Error ? err.message : "Die Verbindungsübersicht konnte nicht geladen werden."); }
  }
  useEffect(() => { void refresh(); }, []);

  async function connectAndVerify(provider: ProviderMeta) {
    const key = (keys[provider.id] ?? "").trim();
    if (key.length < 12) {
      setMessages((current) => ({ ...current, [provider.id]: { text: "Bitte einen gültigen API-Schlüssel eingeben.", success: false } }));
      return;
    }
    setBusy(provider.id); setError("");
    try {
      await apiRequest("/providers/" + provider.id, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: key }),
      });
      setKeys((current) => ({ ...current, [provider.id]: "" }));
      const result = await apiRequest<{ success: boolean; message: string }>("/providers/" + provider.id + "/test", { method: "POST" }, { timeoutMs: 20_000 });
      setVerified((current) => ({ ...current, [provider.id]: result.success }));
      setMessages((current) => ({ ...current, [provider.id]: { text: result.message, success: result.success } }));
      await refresh();
    } catch (err) {
      setVerified((current) => ({ ...current, [provider.id]: false }));
      setMessages((current) => ({ ...current, [provider.id]: { text: err instanceof Error ? err.message : "Verbindung konnte nicht eingerichtet werden.", success: false } }));
    } finally { setBusy(""); }
  }

  async function test(provider: ProviderMeta) {
    setBusy(provider.id); setError("");
    try {
      const result = await apiRequest<{ success: boolean; message: string }>("/providers/" + provider.id + "/test", { method: "POST" }, { timeoutMs: 20_000 });
      setVerified((current) => ({ ...current, [provider.id]: result.success }));
      setMessages((current) => ({ ...current, [provider.id]: { text: result.message, success: result.success } }));
    } catch (err) {
      setVerified((current) => ({ ...current, [provider.id]: false }));
      setMessages((current) => ({ ...current, [provider.id]: { text: err instanceof Error ? err.message : "Verbindungstest fehlgeschlagen.", success: false } }));
    } finally { setBusy(""); }
  }

  async function disconnect(provider: ProviderMeta) {
    setBusy(provider.id);
    try {
      await apiRequest("/providers/" + provider.id, { method: "DELETE" });
      setVerified((current) => ({ ...current, [provider.id]: false }));
      setMessages((current) => ({ ...current, [provider.id]: { text: "Die lokale API-Verbindung wurde getrennt.", success: true } }));
      await refresh();
    } catch (err) {
      setMessages((current) => ({ ...current, [provider.id]: { text: err instanceof Error ? err.message : "Trennen fehlgeschlagen.", success: false } }));
    } finally { setBusy(""); }
  }

  return <main className="profile-page ai-onboarding-page">
    <Link href="/"><span className="back-link"><ArrowLeft size={16}/> Zum Dashboard</span></Link>
    <div className="career-path-hero ai-onboarding-hero">
      <div className="career-path-hero-copy"><span className="eyebrow">DEIN NÄCHSTER SCHRITT</span><h1>Welche KI möchtest du mit CareerOS verbinden?</h1><p>Wähle den Anbieter, den du bereits nutzt. Du kannst ihn zuerst im Browser öffnen oder hier die technische Verbindung zu CareerOS einrichten.</p></div>
      <div className="career-path-ornament" aria-hidden="true"><Sparkles size={27}/><span>Deine Wahl</span></div>
    </div>
    <div className="ai-onboarding-notice"><ShieldCheck size={18}/><div><strong>Du entscheidest, was verbunden wird.</strong><p>Ein Browser-Link öffnet den KI-Dienst, meldet CareerOS aber nicht automatisch an. Für die Integration benötigt CareerOS einen API-Schlüssel. Er wird lokal im Betriebssystem-Schlüsselbund gespeichert. API-Nutzung kann separat kostenpflichtig sein.</p></div></div>
    <div className="ai-provider-grid">
      {providerMeta.map((provider) => {
        const status = providers.find((item) => item.id === provider.id);
        const result = messages[provider.id];
        const isBusy = busy === provider.id;
        return <section className="ai-provider-card" key={provider.id}>
          <div className="ai-provider-card-head"><div className={"ai-provider-mark mark-" + provider.id}>{provider.short[0]}</div><div><span className="eyebrow">KI-ANBIETER</span><h2>{provider.name}</h2></div><span className={"provider-state " + (verified[provider.id] ? "connected" : "")}>{verified[provider.id] ? "Verbindung geprüft" : status?.connected ? "Schlüssel hinterlegt" : "Noch nicht verbunden"}</span></div>
          <p>{provider.description}</p>
          <div className="ai-provider-links"><a className="secondary-button" href={provider.appUrl} target="_blank" rel="noreferrer"><ExternalLink size={14}/>{provider.appLabel}</a><a href={provider.keyUrl} target="_blank" rel="noreferrer">API-Zugang erstellen <ExternalLink size={12}/></a></div>
          <label className="provider-key-label">API-Schlüssel sicher hinterlegen<input type="password" autoComplete="off" value={keys[provider.id] ?? ""} onChange={(event) => setKeys((current) => ({ ...current, [provider.id]: event.target.value }))} placeholder="API-Schlüssel hier einfügen"/></label>
          <div className="provider-actions"><button className="primary-button" type="button" disabled={isBusy || (keys[provider.id] ?? "").trim().length < 12} onClick={() => void connectAndVerify(provider)}>{isBusy ? <LoaderCircle className="spin" size={15}/> : <KeyRound size={15}/>} Verbinden und prüfen</button>
            {status?.connected && <><button className="secondary-button" type="button" disabled={isBusy} onClick={() => void test(provider)}><ShieldCheck size={14}/> Erneut prüfen</button><button className="secondary-button" type="button" disabled={isBusy} onClick={() => void disconnect(provider)}><Unplug size={14}/> Trennen</button></>}
          </div>
          {result && <p className={result.success ? "status-success provider-feedback" : "status-error provider-feedback"} role="status">{result.success && <CheckCircle2 size={14}/>} {result.text}</p>}
          {status?.connected && <p className="provider-storage">Gespeichert in: {status.storage}. {verified[provider.id] ? "Die API war beim letzten Test erreichbar." : "Der gespeicherte Schlüssel wurde in dieser Sitzung noch nicht erfolgreich geprüft."}</p>}
        </section>;
      })}
    </div>
    {error && <p className="status-error">{error}</p>}
    <div className="ai-onboarding-footer"><button className="secondary-button" type="button" onClick={() => router.push("/")}>Jetzt nicht verbinden</button><button className="primary-button" type="button" onClick={() => router.push("/einstellungen")}>Zu den Einstellungen <ArrowRight size={15}/></button></div>
  </main>;
}
