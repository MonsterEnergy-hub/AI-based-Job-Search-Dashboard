"use client";
import { useState } from "react";
import { Copy, ExternalLink } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { errorText } from "./types";

/** Privates Claude-Artefakt; ohne Freigabe kann es nur die Besitzerin oder der Besitzer öffnen. */
export const VERSION_B_URL = "https://claude.ai/artifact/AEn5KiAr6c4viTz6NEHW1H";

export default function VersionB() {
  const [data, setData] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  async function prepare() {
    setError(""); setMessage("");
    try { setData(JSON.stringify(await apiRequest<unknown>("/assistant/version-b-export"), null, 2)); }
    catch (reason) { setError(errorText(reason, "Die Daten konnten nicht vorbereitet werden.")); }
  }
  async function copy() {
    try { await navigator.clipboard.writeText(data); setMessage("Kopiert. Füge die Daten in Version B unter Zahnrad → Daten aus Version A ein."); }
    catch { setError("Kopieren nicht möglich. Markiere den Text von Hand."); }
  }
  return <section className="dash-card version-b">
    <h2>Version B läuft in Claude</h2>
    <p>Dasselbe Dashboard als Claude-Artefakt, auf jedem Gerät mit deiner Anmeldung. Anfragen zählen zum Kontingent deines Claude-Abos. Deine Daten liegen dort online bei Claude statt nur auf diesem Computer.</p>
    <a className="dash-primary" href={VERSION_B_URL} target="_blank" rel="noreferrer">Version B öffnen <ExternalLink size={16}/></a>
    <h3>Daten von A nach B übernehmen</h3>
    <p>Die Versionen gleichen sich nicht automatisch ab. Du kannst eine bereinigte Kopie ansehen und selbst übertragen. Lies sie durch, bevor du sie einfügst.</p>
    {data ? <><textarea readOnly rows={12} value={data} aria-label="Bereinigte Daten für Version B"/><button type="button" className="dash-primary" onClick={() => void copy()}><Copy size={16}/> Geprüft, kopieren</button></>
      : <button type="button" className="dash-secondary" onClick={() => void prepare()}>Daten vorbereiten</button>}
    {message && <p className="dash-notice" role="status">{message}</p>}{error && <p className="dash-error" role="alert">{error}</p>}
  </section>;
}
