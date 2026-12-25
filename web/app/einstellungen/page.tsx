"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BookOpen, CheckCircle2, Download, ExternalLink, KeyRound, LoaderCircle, Plug, RotateCcw, ShieldCheck, Trash2, Unplug, Upload } from "lucide-react";
import { API_BASE_URL, apiRequest } from "../../lib/api";
type Provider = { message?: string; id: string; name: string; connected: boolean; storage: string };
type Feedback = { provider: string; message: string; success: boolean } | null;
type ProviderActionResponse = { message: string; success: boolean };

export default function SettingsPage() {
  const [providers, setProviders] = useState<Provider[]>([]);
  const [verified, setVerified] = useState<Record<string, boolean>>({});
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [busy, setBusy] = useState("");
  const [feedback, setFeedback] = useState<Feedback>(null);
  const [error, setError] = useState("");
  const [dataBusy, setDataBusy] = useState("");
  const [dataMessage, setDataMessage] = useState("");
  const [deleteConfirmation, setDeleteConfirmation] = useState("");
  const [settingsConfirmation, setSettingsConfirmation] = useState("");
  const [settingsBusy, setSettingsBusy] = useState(false);
  const [settingsMessage, setSettingsMessage] = useState("");

  const subscription = providers.find((provider) => provider.id === "claude_code");
  const chatgpt = providers.find((provider) => provider.id === "codex");

  async function refresh() {
    try {
      setProviders(await apiRequest<Provider[]>("/providers"));
      setError("");
    } catch (error) { setError(error instanceof Error ? error.message : "Verbindungsstatus konnte nicht geladen werden."); }
  }
  useEffect(() => { void refresh(); }, []);

  async function action(id: string, kind: "connect" | "test" | "disconnect") {
    setBusy(id + kind); setFeedback(null); setError("");
    try {
      const data = await apiRequest<ProviderActionResponse>(`/providers/${id}${kind === "test" ? "/test" : ""}`, {
        method: kind === "connect" ? "PUT" : kind === "disconnect" ? "DELETE" : "POST",
        headers: { "Content-Type": "application/json" },
        ...(kind === "connect" ? { body: JSON.stringify({ api_key: keys[id] ?? "" }) } : {}),
      }, { errorMessage: "Aktion fehlgeschlagen." });
      setFeedback({ provider: id, message: data.message, success: data.success });
      setVerified((current) => ({ ...current, [id]: kind === "test" ? data.success : false }));
      if (kind === "connect") setKeys((current) => ({ ...current, [id]: "" }));
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Aktion fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function resetSettings() {
    if (settingsConfirmation !== "EINSTELLUNGEN ZURÜCKSETZEN") return;
    setSettingsBusy(true); setSettingsMessage(""); setError("");
    try {
      const result = await apiRequest<{ message: string; environment_providers_retained: string[]; keyring_providers_not_cleared: string[] }>("/settings/reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmation: settingsConfirmation }),
      });
      setSettingsConfirmation("");
      setVerified({});
      await refresh();
      const retained = result.environment_providers_retained.length
        ? " Über Umgebungsvariablen konfigurierte Schlüssel bleiben bestehen: " + result.environment_providers_retained.join(", ") + "."
        : "";
      const failed = result.keyring_providers_not_cleared.length
        ? " Nicht sicher entfernbar bzw. nicht überprüfbar im Schlüsselbund: " + result.keyring_providers_not_cleared.join(", ") + "."
        : "";
      setSettingsMessage(result.message + retained + failed + " Profil, Ikigai, Bewerbungen und Wissensdokumente bleiben erhalten. KI-Freigaben müssen vor einer erneuten Übertragung neu erteilt werden.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Einstellungen konnten nicht zurückgesetzt werden.");
    } finally { setSettingsBusy(false); }
  }

  async function downloadData(kind: "backup" | "export") {
    setDataBusy(kind); setDataMessage(""); setError("");
    try {
      const response = await fetch(API_BASE_URL + "/data/" + kind, { cache: "no-store" });
      if (!response.ok) throw new Error("Download fehlgeschlagen (HTTP " + response.status + ").");
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = kind === "backup" ? "careeros-backup.zip" : "careeros-export.zip";
      anchor.click();
      URL.revokeObjectURL(url);
      setDataMessage(kind === "backup" ? "Backup wurde erstellt." : "Datenexport wurde erstellt.");
    } catch (err) { setError(err instanceof Error ? err.message : "Download fehlgeschlagen."); }
    finally { setDataBusy(""); }
  }

  async function restoreData(file?: File) {
    if (!file) return;
    setDataBusy("restore"); setDataMessage(""); setError("");
    try {
      const body = new FormData(); body.append("file", file);
      const result = await apiRequest<{ message: string }>("/data/restore", { method: "POST", body }, { timeoutMs: 60_000 });
      setDataMessage(result.message);
    } catch (err) { setError(err instanceof Error ? err.message : "Wiederherstellung fehlgeschlagen."); }
    finally { setDataBusy(""); }
  }

  async function deleteData() {
    if (deleteConfirmation !== "ALLE DATEN LÖSCHEN") return;
    if (!window.confirm("Wirklich alle lokal gespeicherten CareerOS-Daten und Schlüsselbund-Einträge löschen? Dieser Schritt kann nicht rückgängig gemacht werden.")) return;
    setDataBusy("delete"); setDataMessage(""); setError("");
    try {
      const result = await apiRequest<{ message: string }>("/data/all", {
        method: "DELETE", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmation: deleteConfirmation }),
      });
      setDataMessage(result.message); setDeleteConfirmation("");
      await refresh();
    } catch (err) { setError(err instanceof Error ? err.message : "Löschung fehlgeschlagen."); }
    finally { setDataBusy(""); }
  }

  return <main className="profile-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="profile-intro"><span className="eyebrow">PERSÖNLICHE KONFIGURATION</span><h1>Einstellungen</h1><p>Verwalte deine KI-Verbindungen, prüfe die Erreichbarkeit und passe die lokale Konfiguration an. Die Schlüssel werden im Betriebssystem-Schlüsselbund gespeichert.</p></div>
    <div className="provider-actions" style={{ marginBottom: 20 }}><Link className="secondary-button" href="/einstellungen/wissen"><BookOpen size={15}/> Master-Wissen & KI-Gremium verwalten</Link><Link className="secondary-button" href="/einstellungen/ki-verbrauch">KI-Verbrauch & Effizienz</Link></div>
    <section className="provider-setting-card" style={{ marginBottom: 20 }}>
      <div className="provider-setting-top"><div className="provider-logo">C</div><div className="provider-setting-info"><h2>Claude mit deinem Abo</h2><p>Nutzt das auf diesem Computer installierte Claude Code. Kein API-Schlüssel, keine API-Kosten. Nur für deine persönliche Nutzung.</p></div><span className={subscription?.connected ? "provider-state connected" : "provider-state"}>{subscription?.connected ? "Verbunden" : "Nicht verbunden"}</span></div>
      <p className="provider-storage">{subscription?.message ?? "Status wird geladen …"}</p>
      {!subscription?.connected && <p className="provider-storage">Einrichten: 1. Claude Code installieren. 2. Im Terminal «claude auth login» ausführen und mit deinem Claude-Konto anmelden. 3. Hier prüfen.</p>}
      <div className="provider-actions"><button className="secondary-button" disabled={busy === "claude_codetest"} onClick={() => void action("claude_code", "test")}><Plug size={14}/> Verbindung prüfen</button></div>
      {feedback?.provider === "claude_code" && <p className={feedback.success ? "status-success provider-feedback" : "status-error provider-feedback"}>{feedback.message}</p>}
    </section>
    <section className="provider-setting-card" style={{ marginBottom: 20 }}>
      <div className="provider-setting-top"><div className="provider-logo">O</div><div className="provider-setting-info"><h2>ChatGPT mit deinem Abo</h2><p>Nutzt das auf diesem Computer installierte Codex CLI für Chat und Stellensuche. Kein API-Schlüssel, keine API-Kosten. Nur für deine persönliche Nutzung.</p></div><span className={chatgpt?.connected ? "provider-state connected" : "provider-state"}>{chatgpt?.connected ? "Verbunden" : "Nicht verbunden"}</span></div>
      <p className="provider-storage">{chatgpt?.message ?? "Status wird geladen …"}</p>
      {!chatgpt?.connected && <p className="provider-storage">Einrichten: 1. Codex CLI installieren. 2. Im Terminal «codex login» ausführen und «Sign in with ChatGPT» wählen. 3. Hier prüfen.</p>}
      <div className="provider-actions"><button className="secondary-button" disabled={busy === "codextest"} onClick={() => void action("codex", "test")}><Plug size={14}/> Verbindung prüfen</button></div>
      {feedback?.provider === "codex" && <p className={feedback.success ? "status-success provider-feedback" : "status-error provider-feedback"}>{feedback.message}</p>}
    </section>
    <div className="provider-settings">
      {[
        { id: "openai", name: "OpenAI", detail: "GPT-Modelle für Analyse, Strukturierung und Recherche.", appUrl: "https://chatgpt.com/", keyUrl: "https://platform.openai.com/api-keys", appLabel: "ChatGPT öffnen" },
        { id: "anthropic", name: "Claude (API)", detail: "Claude-Modelle für lange Dokumente und Textarbeit.", appUrl: "https://claude.ai/", keyUrl: "https://console.anthropic.com/settings/keys", appLabel: "Claude öffnen" },
        { id: "gemini", name: "Google Gemini", detail: "Gemini-Modelle für zusätzliche Perspektiven und Analysen.", appUrl: "https://gemini.google.com/app", keyUrl: "https://aistudio.google.com/app/apikey", appLabel: "Gemini öffnen" },
      ].map((item) => {
        const provider = providers.find((p) => p.id === item.id);
        const isBusy = busy.startsWith(item.id);
        return <section className="provider-setting-card" key={item.id}>
          <div className="provider-setting-top"><div className="provider-logo">{item.name === "OpenAI" ? "O" : item.id === "anthropic" ? "C" : "G"}</div><div className="provider-setting-info"><h2>{item.name}</h2><p>{item.detail}</p></div><span className={provider?.connected ? "provider-state connected" : "provider-state"}>{provider?.connected ? verified[item.id] ? "Verbindung geprüft" : "Schlüssel hinterlegt" : "Nicht verbunden"}</span></div>
          <div className="provider-card-links"><a className="secondary-button" href={item.appUrl} target="_blank" rel="noreferrer"><ExternalLink size={14}/> {item.appLabel}</a><a href={item.keyUrl} target="_blank" rel="noreferrer">API-Zugang erstellen <ExternalLink size={12}/></a></div>
          <label className="provider-key-label">API-Schlüssel<input type="password" autoComplete="off" value={keys[item.id] ?? ""} onChange={(e) => setKeys((current) => ({ ...current, [item.id]: e.target.value }))} placeholder={provider?.connected ? "Neuen Schlüssel eingeben, um ihn zu ersetzen" : "API-Schlüssel hier einfügen"} /></label>
          <div className="provider-actions"><button className="primary-button" disabled={isBusy || (keys[item.id] ?? "").length < 12} onClick={() => void action(item.id, "connect")}>{isBusy ? <LoaderCircle size={15} className="spin"/> : <KeyRound size={15}/>} Sicher verbinden</button>{provider?.connected && <><button className="secondary-button" disabled={isBusy} onClick={() => void action(item.id, "test")}><Plug size={14}/> Verbindung testen</button><button className="secondary-button" disabled={isBusy} onClick={() => void action(item.id, "disconnect")}><Unplug size={14}/> Trennen</button></>}</div>
          {feedback?.provider === item.id && <p className={feedback.success ? "status-success provider-feedback" : "status-error provider-feedback"}>{feedback.success && <CheckCircle2 size={14}/>} {feedback.message}</p>}
          {provider?.connected && <p className="provider-storage"><ShieldCheck size={13}/> Gespeichert in: {provider.storage}</p>}
        </section>;
      })}
    </div>
    {error && <p className="status-error">{error}</p>}
    <p className="provider-security-note"><ShieldCheck size={16}/> Schlüssel werden nie an das Frontend zurückgegeben und nicht in der SQLite-Datenbank oder im Git-Repository gespeichert. Die Verbindung prüft nur den API-Zugang; Nutzung und Kosten hängen vom jeweiligen Anbieter-Konto ab.</p>

    <section className="settings-reset-card">
      <div className="settings-reset-heading"><div><span className="eyebrow">KONFIGURATION</span><h2>Einstellungen auf Standard zurücksetzen</h2><p>Setzt gespeicherte KI-Verbindungen sowie bearbeitete Gremiumsrollen und Master-Regeln zurück. Profil, Ikigai, Bewerbungen und Wissensdokumente bleiben erhalten. Deaktivierte Wissensquellen werden wieder aktiviert, ihre KI-Freigaben aber aufgehoben und müssen vor einer erneuten Übertragung bestätigt werden.</p></div><RotateCcw size={22}/></div>
      <label className="provider-key-label">Zur Bestätigung exakt EINSTELLUNGEN ZURÜCKSETZEN eingeben
        <input value={settingsConfirmation} onChange={(event) => setSettingsConfirmation(event.target.value)} autoComplete="off" placeholder="EINSTELLUNGEN ZURÜCKSETZEN"/>
      </label>
      <button className="secondary-button" disabled={settingsBusy || settingsConfirmation !== "EINSTELLUNGEN ZURÜCKSETZEN"} onClick={() => void resetSettings()}>
        {settingsBusy ? <LoaderCircle size={15} className="spin"/> : <RotateCcw size={14}/>} {settingsBusy ? "Setze Einstellungen zurück …" : "Einstellungen zurücksetzen"}
      </button>
      <p className="provider-storage">API-Schlüssel aus Umgebungsvariablen können nicht aus der App heraus gelöscht werden. Diese bleiben bestehen und werden nach dem Zurücksetzen separat angezeigt.</p>
      {settingsMessage && <p className="status-success" role="status">{settingsMessage}</p>}
    </section>

    <section className="provider-setting-card" style={{ marginTop: 28 }}>
      <div className="profile-intro"><span className="eyebrow">LOKALE DATEN</span><h2>Backup, Export und Löschung</h2><p>Deine Bewerbungs- und Profildaten bleiben auf diesem Gerät. Backups enthalten keine API-Schlüssel.</p></div>
      <div className="provider-actions">
        <button className="primary-button" disabled={Boolean(dataBusy)} onClick={() => void downloadData("backup")}><Download size={15}/> {dataBusy === "backup" ? "Erstelle Backup…" : "Backup herunterladen"}</button>
        <button className="secondary-button" disabled={Boolean(dataBusy)} onClick={() => void downloadData("export")}><Download size={15}/> {dataBusy === "export" ? "Exportiere…" : "Daten exportieren"}</button>
        <label className="secondary-button" style={{ display: "inline-flex", alignItems: "center", gap: 8, cursor: dataBusy ? "not-allowed" : "pointer", opacity: dataBusy ? 0.6 : 1 }}><Upload size={14}/> {dataBusy === "restore" ? "Stelle wieder her…" : "Backup wiederherstellen"}<input type="file" accept=".zip,application/zip" disabled={Boolean(dataBusy)} onChange={(event) => { void restoreData(event.target.files?.[0]); event.currentTarget.value = ""; }} style={{ display: "none" }}/></label>
      </div>
      <p className="provider-storage">Backup: wiederherstellbare SQLite-Datenbank plus Dokumentenordner. Export: tabellarische JSON-Daten plus Dokumente. Wiederherstellen ersetzt die vorhandenen lokalen Daten.</p>
      <div style={{ borderTop: "1px solid var(--border, #ddd)", marginTop: 18, paddingTop: 18 }}>
        <h3><Trash2 size={16}/> Alle lokalen Daten löschen</h3>
        <p>Entfernt Datenbankinhalte, gespeicherte Dokumente und API-Schlüssel aus dem Betriebssystem-Schlüsselbund. Vorher ein Backup herunterladen, wenn du etwas behalten möchtest.</p>
        <label className="provider-key-label">Zur Bestätigung exakt ALLE DATEN LÖSCHEN eingeben<input value={deleteConfirmation} onChange={(event) => setDeleteConfirmation(event.target.value)} autoComplete="off" placeholder="ALLE DATEN LÖSCHEN"/></label>
        <button className="secondary-button" disabled={Boolean(dataBusy) || deleteConfirmation !== "ALLE DATEN LÖSCHEN"} onClick={() => void deleteData()}><Trash2 size={14}/> {dataBusy === "delete" ? "Lösche Daten…" : "Unwiderruflich löschen"}</button>
        <p className="provider-storage">API-Schlüssel, die über Umgebungsvariablen bereitgestellt werden, müssen separat in der jeweiligen System-/Shell-Konfiguration entfernt werden.</p>
      </div>
    </section>
    {dataMessage && <p className="status-success">{dataMessage}</p>}
    {error && <p className="status-error">{error}</p>}
  </main>;
}
