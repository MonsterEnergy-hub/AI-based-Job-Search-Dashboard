"use client";

import { ChangeEvent, ReactNode, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, ClipboardPaste, FileUp, Save, ShieldCheck, Trash2, Upload } from "lucide-react";
import { apiRequest } from "../../../lib/api";

type Finding = { category: string; placeholder: string; start: number; end: number };
type KnowledgeItem = {
  id: string; title: string; source_type: string; original_filename?: string | null;
  original_content: string; ai_safe_content: string; findings: Finding[];
  tags: string[]; reviewed_for_ai: boolean; active: boolean;
};
type CommitteeMember = { role_key: string; name: string; perspective: string; instructions: string; enabled: boolean; sort_order: number };
type MasterRule = { rule_key: string; title: string; instructions: string; enabled: boolean };
type State = { items: KnowledgeItem[]; committee: CommitteeMember[]; rules: MasterRule[]; profile_reviewed_for_ai: boolean };

function highlightedText(content: string, findings: Finding[]) {
  const ordered = [...findings].sort((a, b) => a.start - b.start);
  const parts: ReactNode[] = [];
  let cursor = 0;
  for (const finding of ordered) {
    if (finding.start < cursor || finding.end > content.length) continue;
    if (finding.start > cursor) parts.push(content.slice(cursor, finding.start));
    parts.push(<mark key={finding.start} title={finding.category}>{content.slice(finding.start, finding.end)}</mark>);
    cursor = finding.end;
  }
  if (cursor < content.length) parts.push(content.slice(cursor));
  return parts;
}

export default function MasterKnowledgePage() {
  const [data, setData] = useState<State>({ items: [], committee: [], rules: [], profile_reviewed_for_ai: false });
  const [title, setTitle] = useState("");
  const [sourceType, setSourceType] = useState("employment_reference");
  const [content, setContent] = useState("");
  const [privateValues, setPrivateValues] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [pasteMessage, setPasteMessage] = useState("");

  async function refresh() {
    const result = await apiRequest<State>("/master-knowledge");
    setData(result);
  }
  useEffect(() => { void refresh().catch((e) => setError(e instanceof Error ? e.message : "Wissensbasis konnte nicht geladen werden.")); }, []);

  async function reviewProfile() {
    setBusy("profile"); setError(""); setMessage("");
    try {
      await apiRequest("/master-knowledge/profile/review", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmed_by_user: true }),
      });
      await refresh(); setMessage("Karriereprofil für den bereinigten KI-Kontext freigegeben.");
    } catch (e) { setError(e instanceof Error ? e.message : "Profilprüfung fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function pasteFromClipboard() {
    setPasteMessage("");
    try {
      const clipboardText = await navigator.clipboard.readText();
      if (!clipboardText.trim()) {
        setPasteMessage("Die Zwischenablage enthält keinen Text.");
        return;
      }
      setContent((current) => current ? current + "\n\n" + clipboardText : clipboardText);
      setPasteMessage("Text aus der Zwischenablage eingefügt. Bitte prüfe ihn vor dem Speichern.");
    } catch {
      setPasteMessage("Der Zwischenablage-Zugriff wurde nicht erlaubt. Du kannst den Text direkt in das grosse Feld einfügen.");
    }
  }

  async function addText() {
    setBusy("add"); setError(""); setMessage("");
    try {
      await apiRequest("/master-knowledge/items", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title, source_type: sourceType, content,
          private_values: privateValues.trim() ? { private: privateValues.split("\n").map((v) => v.trim()).filter(Boolean) } : {},
        }),
      });
      setTitle(""); setContent(""); setPrivateValues("");
      await refresh(); setMessage("Wissenseintrag lokal gespeichert. Bitte prüfe die markierten Stellen.");
    } catch (e) { setError(e instanceof Error ? e.message : "Speichern fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function uploadFile() {
    if (!file) return;
    setBusy("upload"); setError(""); setMessage("");
    try {
      const form = new FormData();
      form.append("title", title || file.name.replace(/\.[^.]+$/, ""));
      form.append("source_type", sourceType);
      form.append("private_values", JSON.stringify(privateValues.trim() ? { private: privateValues.split("\n").map((v) => v.trim()).filter(Boolean) } : {}));
      form.append("file", file);
      await apiRequest("/master-knowledge/items/upload", { method: "POST", body: form }, { timeoutMs: 60_000 });
      setTitle(""); setPrivateValues(""); setFile(null);
      const input = document.getElementById("master-knowledge-file") as HTMLInputElement | null;
      if (input) input.value = "";
      await refresh(); setMessage("Dokument lokal importiert. Bitte prüfe die markierten Stellen und die KI-Fassung.");
    } catch (e) { setError(e instanceof Error ? e.message : "Dokumentimport fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function review(item: KnowledgeItem) {
    setBusy(item.id); setError(""); setMessage("");
    try {
      await apiRequest(`/master-knowledge/items/${item.id}/review`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ confirmed_by_user: true }),
      });
      await refresh(); setMessage("Eintrag für die Verwendung in KI-Kontexten freigegeben.");
    } catch (e) { setError(e instanceof Error ? e.message : "Freigabe fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function toggle(item: KnowledgeItem) {
    setBusy(item.id);
    try {
      await apiRequest(`/master-knowledge/items/${item.id}/active`, {
        method: "PATCH", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ active: !item.active }),
      });
      await refresh();
    } catch (e) { setError(e instanceof Error ? e.message : "Status konnte nicht geändert werden."); }
    finally { setBusy(""); }
  }

  async function remove(item: KnowledgeItem) {
    if (!window.confirm(`„${item.title}“ wirklich aus dem lokalen Master-Wissen löschen?`)) return;
    setBusy(item.id);
    try {
      await apiRequest(`/master-knowledge/items/${item.id}`, { method: "DELETE" });
      await refresh(); setMessage("Wissenseintrag gelöscht.");
    } catch (e) { setError(e instanceof Error ? e.message : "Löschen fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  async function saveCommittee(member: CommitteeMember) {
    setBusy(member.role_key); setError(""); setMessage("");
    try {
      await apiRequest(`/master-knowledge/committee/${member.role_key}`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(member),
      });
      await refresh(); setMessage(`Gremiumsrolle „${member.name}“ gespeichert.`);
    } catch (e) { setError(e instanceof Error ? e.message : "Gremium konnte nicht gespeichert werden."); }
    finally { setBusy(""); }
  }

  async function saveRule(rule: MasterRule) {
    setBusy(rule.rule_key); setError(""); setMessage("");
    try {
      await apiRequest(`/master-knowledge/rules/${rule.rule_key}`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(rule),
      });
      await refresh(); setMessage(`Master-Regel „${rule.title}“ gespeichert.`);
    } catch (e) { setError(e instanceof Error ? e.message : "Regel konnte nicht gespeichert werden."); }
    finally { setBusy(""); }
  }

  function updateMember(index: number, patch: Partial<CommitteeMember>) {
    setData((current) => ({ ...current, committee: current.committee.map((m, i) => i === index ? { ...m, ...patch } : m) }));
  }
  function updateRule(index: number, patch: Partial<MasterRule>) {
    setData((current) => ({ ...current, rules: current.rules.map((r, i) => i === index ? { ...r, ...patch } : r) }));
  }

  return <main className="profile-page">
    <Link href="/einstellungen" className="back-link"><ArrowLeft size={16}/> Zurück zu Einstellungen</Link>
    <div className="profile-intro"><span className="eyebrow">ZENTRALE WISSENSBASIS</span><h1>Master-Wissen & KI-Gremium</h1><p>Hier verwaltest du die Wissensquellen, verborgenen Arbeitsregeln und Perspektiven des Expertengremiums. Alles wird lokal gespeichert.</p></div>

    <section className="provider-setting-card" style={{ marginBottom: 22 }}>
      <div className="profile-intro"><span className="eyebrow">00 / MASTERPROFIL</span><h2>Karriereprofil prüfen</h2><p>Das Profil fliesst erst nach deiner ausdrücklichen Freigabe in KI-Kontexte ein. Prüfe zuerst deine Angaben im Karriereprofil auf private Kontaktdaten oder andere vertrauliche Informationen. Name und genaue Strassenadresse werden lokal gehalten bzw. redigiert; deine bevorzugte Arbeitsregion darf als berufliche Präferenz erhalten bleiben.</p></div>
      <div className="provider-actions"><Link className="secondary-button" href="/profil">Karriereprofil öffnen</Link><button className="primary-button" disabled={Boolean(busy) || data.profile_reviewed_for_ai} onClick={() => void reviewProfile()}><ShieldCheck size={15}/>{busy === "profile" ? "Prüfe…" : data.profile_reviewed_for_ai ? "Profil freigegeben" : "Profil geprüft und für KI freigeben"}</button></div>
      <p className="provider-storage">{data.profile_reviewed_for_ai ? "Freigegeben. Änderungen am Karriereprofil setzen diese Freigabe automatisch zurück." : "Noch nicht freigegeben. Solange bleibt das Karriereprofil aus jedem KI-Kontext ausgeschlossen."}</p>
    </section>
    <section className="provider-setting-card">
      <div className="profile-intro"><span className="eyebrow">01 / WISSEN HINZUFÜGEN</span><h2>Lebenslauf, Arbeitszeugnisse und weitere Belege</h2><p>Importiere PDF-, DOCX- oder TXT-Dateien oder füge Text ein. Originale bleiben lokal. Für die KI wird eine getrennte, bereinigte Fassung erstellt.</p></div>
      <label className="provider-key-label">Bezeichnung<input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="z. B. Arbeitszeugnis Firma ABC 2021–2024"/></label>
      <label className="provider-key-label">Art der Quelle<select value={sourceType} onChange={(e) => setSourceType(e.target.value)}><option value="employment_reference">Arbeitszeugnis</option><option value="cv">Lebenslauf</option><option value="certificate">Zertifikat / Weiterbildung</option><option value="project">Projekt / Leistung</option><option value="ikigai">Ikigai / Motivation</option><option value="manual">Eigene Notiz</option></select></label>
      <label className="provider-key-label">Weitere private Angaben, die lokal entfernt werden sollen <span className="field-hint">Eine Angabe pro Zeile, z. B. eine private E-Mail oder eine zusätzliche Namensvariante. Diese Werte werden nicht an KI-Anbieter gesendet.</span><textarea rows={3} value={privateValues} onChange={(e) => setPrivateValues(e.target.value)} placeholder={"private.email@example.com\nPersönliche Adresse"}/></label>
      <label className="provider-key-label">Dokument auswählen<input id="master-knowledge-file" type="file" accept=".pdf,.docx,.txt,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,text/plain" onChange={(e: ChangeEvent<HTMLInputElement>) => setFile(e.target.files?.[0] ?? null)}/></label>
      <div className="provider-actions"><button className="primary-button" disabled={!file || Boolean(busy)} onClick={() => void uploadFile()}><Upload size={15}/>{busy === "upload" ? "Importiere…" : "Dokument lokal importieren"}</button></div>
      <section className="paste-workspace">
        <div className="paste-workspace-heading"><div><span className="eyebrow">TEXT DIREKT EINFÜGEN</span><h3>Deinen Text hier einfügen</h3><p>Füge Inhalte aus deinem Lebenslauf, einem Arbeitszeugnis oder einer eigenen Notiz ein. Du kannst den Text vor dem Speichern prüfen und bearbeiten.</p></div><ClipboardPaste size={22}/></div>
        <label className="provider-key-label">Textinhalt<textarea className="paste-editor" rows={10} value={content} onChange={(e) => { setContent(e.target.value); setPasteMessage(""); }} placeholder="Hier klicken und mit Strg+V (Windows) oder ⌘+V (Mac) einfügen …"/></label>
        <div className="paste-workspace-footer"><span>{content.length.toLocaleString("de-CH")} Zeichen · nur lokal bearbeitet</span><div className="provider-actions"><button type="button" className="secondary-button" onClick={() => void pasteFromClipboard()}><ClipboardPaste size={14}/> Aus Zwischenablage einfügen</button><button type="button" className="primary-button" disabled={!title.trim() || !content.trim() || Boolean(busy)} onClick={() => void addText()}><FileUp size={15}/>{busy === "add" ? "Speichere…" : "Text zum Master-Wissen hinzufügen"}</button></div></div>
        {pasteMessage && <p className="provider-storage" role="status">{pasteMessage}</p>}
      </section>
      <p className="provider-storage"><ShieldCheck size={14}/> Die Originaldatei und der Originaltext bleiben auf deinem Gerät. Die KI erhält später ausschliesslich freigegebene, bereinigte Inhalte.</p>
    </section>

    <section className="provider-setting-card" style={{ marginTop: 22 }}>
      <div className="profile-intro"><span className="eyebrow">02 / LOKALE WISSENSQUELLEN</span><h2>Prüfen und freigeben</h2><p>Gelb markierte Textstellen wurden lokal als mögliche persönliche Angaben erkannt. Kontrolliere zusätzlich den gesamten Inhalt – automatische Erkennung ist nie vollständig.</p></div>
      {data.items.length === 0 && <p className="provider-storage">Noch keine Wissensquellen hinzugefügt.</p>}
      {data.items.map((item) => <article key={item.id} style={{ borderTop: "1px solid var(--border, #ddd)", paddingTop: 18, marginTop: 18 }}>
        <div style={{ display: "flex", justifyContent: "space-between", gap: 12, alignItems: "start", flexWrap: "wrap" }}><div><h3>{item.title}</h3><p className="provider-storage">{item.original_filename || item.source_type} · {item.findings.length} erkannte Markierung(en)</p></div><span className={item.reviewed_for_ai ? "provider-state connected" : "provider-state"}>{item.reviewed_for_ai ? "Für KI freigegeben" : "Prüfung ausstehend"}</span></div>
        <h4>Original – gelb markierte mögliche persönliche Daten</h4><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", background: "var(--surface-muted, #f6f6f6)", padding: 12, borderRadius: 8, maxHeight: 260, overflow: "auto" }}>{highlightedText(item.original_content, item.findings)}</pre>
        <h4>Bereinigte Fassung für KI</h4><pre style={{ whiteSpace: "pre-wrap", overflowWrap: "anywhere", background: "var(--surface-muted, #f6f6f6)", padding: 12, borderRadius: 8, maxHeight: 220, overflow: "auto" }}>{item.ai_safe_content}</pre>
        <div className="provider-actions"><button className="primary-button" disabled={Boolean(busy) || item.reviewed_for_ai} onClick={() => void review(item)}><CheckCircle2 size={15}/>{busy === item.id ? "Prüfe…" : "Manuell geprüft und für KI freigeben"}</button><button className="secondary-button" disabled={Boolean(busy)} onClick={() => void toggle(item)}>{item.active ? "Für Bewerbungen deaktivieren" : "Für Bewerbungen aktivieren"}</button><button className="secondary-button" disabled={Boolean(busy)} onClick={() => void remove(item)}><Trash2 size={14}/> Löschen</button></div>
      </article>)}
    </section>

    <section className="provider-setting-card" style={{ marginTop: 22 }}>
      <div className="profile-intro"><span className="eyebrow">03 / EXPERTENGREMIUM</span><h2>Mitglieder und Perspektiven</h2><p>Diese Rollen sind simulierte fachliche Perspektiven, keine tatsächlichen Personen. Du kannst Rollen, Aufgaben und Aktivierung ändern.</p></div>
      {data.committee.map((member, index) => <article key={member.role_key} style={{ borderTop: "1px solid var(--border, #ddd)", paddingTop: 16, marginTop: 16 }}>
        <label className="provider-key-label">Rollenname<input value={member.name} onChange={(e) => updateMember(index, { name: e.target.value })}/></label>
        <label className="provider-key-label">Perspektive<input value={member.perspective} onChange={(e) => updateMember(index, { perspective: e.target.value })}/></label>
        <label className="provider-key-label">Verborgene Arbeitsanweisung<textarea rows={4} value={member.instructions} onChange={(e) => updateMember(index, { instructions: e.target.value })}/></label>
        <label style={{ display: "flex", alignItems: "center", gap: 8, margin: "10px 0" }}><input type="checkbox" checked={member.enabled} onChange={(e) => updateMember(index, { enabled: e.target.checked })}/> Rolle im Gremium aktiv</label>
        <button className="secondary-button" disabled={Boolean(busy)} onClick={() => void saveCommittee(member)}><Save size={14}/> Rolle speichern</button>
      </article>)}
    </section>

    <section className="provider-setting-card" style={{ marginTop: 22 }}>
      <div className="profile-intro"><span className="eyebrow">04 / MASTER-PROMPTS</span><h2>Verborgene Master-Regeln</h2><p>Diese Regeln steuern die spätere Analyse und Bewerbungserstellung. Änderungen werden lokal gespeichert.</p></div>
      {data.rules.map((rule, index) => <article key={rule.rule_key} style={{ borderTop: "1px solid var(--border, #ddd)", paddingTop: 16, marginTop: 16 }}>
        <label className="provider-key-label">Regelname<input value={rule.title} onChange={(e) => updateRule(index, { title: e.target.value })}/></label>
        <label className="provider-key-label">Arbeitsanweisung<textarea rows={5} value={rule.instructions} onChange={(e) => updateRule(index, { instructions: e.target.value })}/></label>
        <label style={{ display: "flex", alignItems: "center", gap: 8, margin: "10px 0" }}><input type="checkbox" checked={rule.enabled} onChange={(e) => updateRule(index, { enabled: e.target.checked })}/> Regel aktiv</label>
        <button className="secondary-button" disabled={Boolean(busy)} onClick={() => void saveRule(rule)}><Save size={14}/> Regel speichern</button>
      </article>)}
    </section>
    {message && <p className="status-success">{message}</p>}
    {error && <p className="status-error">{error}</p>}
    <p className="provider-security-note"><ShieldCheck size={16}/> Noch gibt es keine fertigen KI-Bewerbungsworkflows. Diese Wissensbasis, Regeln und Gremiumsrollen sind die verbindliche lokale Grundlage, die jeder künftige Bewerbungsworkflow verwenden muss. Nicht freigegebene Quellen werden nicht in den KI-Kontext aufgenommen.</p>
  </main>;
}
