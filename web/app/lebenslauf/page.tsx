"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, BookOpen, CheckCircle2, FileText, RefreshCw, Save, ShieldCheck, Sparkles } from "lucide-react";
import { API_BASE_URL, apiRequest } from "../../lib/api";

type ProviderId = "openai" | "anthropic" | "gemini" | "claude_code";
type Provider = { id: ProviderId; name: string; connected: boolean; storage: string };
type CVSource = { id: string; title: string; active: boolean; reviewed_for_ai: boolean; created_at: string };
type Suggestion = { section: string; original_text: string; proposed_text: string; rationale: string; evidence: string[]; kind?: string };
type Preview = { payload: Record<string, unknown>; findings: { category: string; placeholder: string }[]; review_digest: string; review_token: string; provider: string; model: string; requires_manual_confirmation: boolean; notice: string };
type Draft = { id: string; source_item_id: string; source_title: string; target_role: string; provider: string; model: string; summary: string; suggestions: Suggestion[]; created_at: string; updated_at: string };
type ExportPreview = { draft_id: string; source_title: string; target_role: string; placeholders: { placeholder: string; category: string }[]; can_restore_private_data: boolean; notice: string };

const providerNames: Record<ProviderId, string> = { claude_code: "Claude (dein Abo)", openai: "OpenAI", anthropic: "Claude (API)", gemini: "Google Gemini" };
const findingNames: Record<string, string> = { email: "E-Mail", phone: "Telefonnummer", swiss_ahv: "AHV-Nummer", iban: "IBAN", street_address: "Strassenadresse", postal_address: "Postadresse", name: "Name", manual_personal: "Private Angabe" };

export default function CVOptimizationPage() {
  const [sources, setSources] = useState<CVSource[]>([]);
  const [providers, setProviders] = useState<Provider[]>([]);
  const [drafts, setDrafts] = useState<Draft[]>([]);
  const [sourceId, setSourceId] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [provider, setProvider] = useState<ProviderId | "">("");
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [manualName, setManualName] = useState("");
  const [privateValues, setPrivateValues] = useState("");
  const [preview, setPreview] = useState<Preview | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [activeDraftId, setActiveDraftId] = useState("");
  const [exportPreview, setExportPreview] = useState<ExportPreview | null>(null);
  const [acceptedSuggestions, setAcceptedSuggestions] = useState<number[]>([]);
  const [restorePrivateData, setRestorePrivateData] = useState(false);
  const [busy, setBusy] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const activeDraft = useMemo(() => drafts.find((draft) => draft.id === activeDraftId) ?? null, [drafts, activeDraftId]);
  const availableProviders = providers.filter((item) => item.connected);

  async function refreshLocalData() {
    const [sourceData, providerData, draftData] = await Promise.all([
      apiRequest<CVSource[]>("/cv-optimization/sources"),
      apiRequest<Provider[]>("/providers").then((rows) => rows.filter((item) => String(item.id) !== "codex")),
      apiRequest<Draft[]>("/cv-optimization/drafts"),
    ]);
    setSources(sourceData);
    setProviders(providerData);
    setDrafts(draftData);
    if (!sourceId && sourceData.length) setSourceId(sourceData[0].id);
    if (!provider && providerData.some((item) => item.connected)) setProvider(providerData.find((item) => item.connected)!.id);
  }

  useEffect(() => {
    const jobId = new URLSearchParams(window.location.search).get("stelle");
    if (jobId) apiRequest<{ id: string; title: string; description: string | null; company: { name: string } }[]>("/jobs").then((jobs) => {
      const job = jobs.find((item) => item.id === jobId);
      if (!job) throw new Error();
      setTargetRole((job.title + " bei " + job.company.name).slice(0, 250)); setJobDescription(job.description ?? "");
    }).catch(() => setError("Die Stelle konnte nicht geladen werden. Trage sie bitte von Hand ein."));
    void refreshLocalData().catch((err: unknown) => setError(err instanceof Error ? err.message : "Lokale Daten konnten nicht geladen werden."));
  }, []);

  useEffect(() => {
    setModels([]); setModel(""); setPreview(null); setConfirmed(false);
    if (!provider) return;
    setBusy("models");
    apiRequest<{ models: string[]; recommendation?: { model: string | null; quality_tier: string; reason: string } }>(`/providers/${provider}/models?task=cv_optimization`, {}, { timeoutMs: 20_000 })
      .then((data) => { setModels(data.models); if (data.models.length) setModel(data.recommendation?.model ?? data.models[0]); })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : "Modellliste konnte nicht geladen werden."))
      .finally(() => setBusy(""));
  }, [provider]);

  function clearPreview() { setPreview(null); setConfirmed(false); }

  async function createPreview() {
    if (!sourceId || !targetRole.trim() || !provider || !model) return;
    setBusy("preview"); setError(""); setMessage(""); clearPreview();
    try {
      const data = await apiRequest<Preview>("/cv-optimization/preview", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_item_id: sourceId, target_role: targetRole.trim(),
          target_job_description: jobDescription, provider, model,
          manual_name: manualName.trim(),
          manual_private_values: privateValues.split(/\r?\n/).map((value) => value.trim()).filter(Boolean),
        }),
      }, { timeoutMs: 30_000 });
      setPreview(data);
    } catch (err) { setError(err instanceof Error ? err.message : "Vorschau konnte nicht erstellt werden."); }
    finally { setBusy(""); }
  }

  async function runOptimization() {
    if (!preview || !confirmed || !preview.review_token) return;
    setBusy("run"); setError(""); setMessage("");
    try {
      const draft = await apiRequest<Draft>("/cv-optimization/run", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          source_item_id: sourceId, target_role: targetRole.trim(),
          target_job_description: jobDescription, provider, model,
          manual_name: manualName.trim(),
          manual_private_values: privateValues.split(/\r?\n/).map((value) => value.trim()).filter(Boolean),
          review_token: preview.review_token, confirmed_by_user: true,
        }),
      }, { timeoutMs: 200_000 });
      setDrafts((current) => [draft, ...current.filter((item) => item.id !== draft.id)]);
      setActiveDraftId(draft.id); setPreview(null); setConfirmed(false);
      setMessage("CV-Vorschläge wurden lokal gespeichert. Prüfe und bearbeite jeden Vorschlag vor der Übernahme.");
    } catch (err) { setError(err instanceof Error ? err.message : "CV-Optimierung fehlgeschlagen."); }
    finally { setBusy(""); }
  }

  function updateDraft(patch: Partial<Draft>) {
    if (!activeDraft) return;
    setDrafts((current) => current.map((item) => item.id === activeDraft.id ? { ...item, ...patch } : item));
  }

  function updateSuggestion(index: number, patch: Partial<Suggestion>) {
    if (!activeDraft) return;
    updateDraft({ suggestions: activeDraft.suggestions.map((item, i) => i === index ? { ...item, ...patch } : item) });
  }

  async function saveDraft() {
    if (!activeDraft) return;
    setBusy("save"); setError(""); setMessage("");
    try {
      const saved = await apiRequest<Draft>(`/cv-optimization/drafts/${activeDraft.id}`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ summary: activeDraft.summary, suggestions: activeDraft.suggestions }),
      });
      setDrafts((current) => current.map((item) => item.id === saved.id ? saved : item));
      setMessage("Deine Änderungen wurden lokal gespeichert.");
    } catch (err) { setError(err instanceof Error ? err.message : "Entwurf konnte nicht gespeichert werden."); }
    finally { setBusy(""); }
  }

  useEffect(() => {
    let cancelled = false;
    setExportPreview(null);
    setAcceptedSuggestions([]);
    setRestorePrivateData(false);
    if (!activeDraftId) return () => { cancelled = true; };
    apiRequest<ExportPreview>(`/cv-optimization/drafts/${activeDraftId}/export-preview`)
      .then((data) => { if (!cancelled) setExportPreview(data); })
      .catch((err: unknown) => { if (!cancelled) setError(err instanceof Error ? err.message : "DOCX-Vorschau konnte nicht geladen werden."); });
    return () => { cancelled = true; };
  }, [activeDraftId]);

  async function exportDocx() {
    if (!activeDraft || !exportPreview) return;
    setBusy("export"); setError(""); setMessage("");
    const controller = new AbortController();
    const timeoutId = window.setTimeout(() => controller.abort(), 60_000);
    try {
      const savedDraft = await apiRequest<Draft>(`/cv-optimization/drafts/${activeDraft.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ summary: activeDraft.summary, suggestions: activeDraft.suggestions }),
      });
      setDrafts((current) => current.map((item) => item.id === savedDraft.id ? savedDraft : item));
      const response = await fetch(`${API_BASE_URL}/cv-optimization/drafts/${savedDraft.id}/export`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" },
        cache: "no-store",
        signal: controller.signal,
        body: JSON.stringify({
          accepted_suggestion_indices: acceptedSuggestions,
          restore_private_data: restorePrivateData,
          confirmed_by_user: true,
          confirmed_private_data_restore: restorePrivateData,
        }),
      });
      if (!response.ok) {
        let detail = `DOCX-Export fehlgeschlagen (HTTP ${response.status}).`;
        try {
          const payload = await response.json() as { detail?: string };
          if (payload.detail) detail = payload.detail;
        } catch { /* Keep the HTTP fallback message. */ }
        throw new Error(detail);
      }
      const blob = await response.blob();
      const objectUrl = window.URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      const disposition = response.headers.get("content-disposition") ?? "";
      const encodedName = disposition.match(/filename\\*=UTF-8''([^;]+)/i)?.[1];
      anchor.href = objectUrl;
      anchor.download = encodedName ? decodeURIComponent(encodedName) : "CareerOS_Lebenslauf.docx";
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      window.setTimeout(() => window.URL.revokeObjectURL(objectUrl), 1000);
      setMessage(restorePrivateData
        ? "DOCX lokal erstellt. Die ausgewählten Vorschläge und die ausdrücklich freigegebenen persönlichen Angaben wurden eingesetzt."
        : "DOCX lokal erstellt. Nicht freigegebene persönliche Angaben bleiben als Platzhalter erhalten.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "DOCX-Export fehlgeschlagen.");
    } finally { window.clearTimeout(timeoutId); setBusy(""); }
  }

  const selectedSource = sources.find((item) => item.id === sourceId);

  return <main className="profile-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="profile-intro"><span className="eyebrow">BEWERBUNGSDOKUMENTE</span><h1>Lebenslauf optimieren</h1><p>Verbessere deinen bestehenden Lebenslauf gezielt für eine Stelle – mit belegten Fakten aus deinem gesamten freigegebenen Master-Wissen.</p></div>

    <section className="provider-setting-card cv-optimization-card">
      <div className="profile-intro"><span className="eyebrow">01 / AUSGANGSBASIS</span><h2>Lebenslauf und Zielrolle</h2><p>Der Ausgangslebenslauf muss unter Master-Wissen importiert, lokal geprüft und für KI freigegeben sein. Arbeitszeugnisse, Projekte und dein freigegebenes Karriereprofil werden ergänzend berücksichtigt.</p></div>
      <label className="provider-key-label">Freigegebener Lebenslauf
        <select value={sourceId} onChange={(event) => { setSourceId(event.target.value); clearPreview(); }}>
          <option value="">Lebenslauf auswählen</option>
          {sources.map((item) => <option key={item.id} value={item.id}>{item.title}{!item.active ? " · deaktiviert" : !item.reviewed_for_ai ? " · noch nicht freigegeben" : ""}</option>)}
        </select>
      </label>
      {sources.length === 0 && <p className="provider-storage">Noch kein CV importiert. <Link href="/einstellungen/wissen">Im Master-Wissen Lebenslauf hinzufügen</Link>.</p>}
      {selectedSource && (!selectedSource.active || !selectedSource.reviewed_for_ai) && <p className="status-error">Dieser Lebenslauf ist nicht aktiv oder noch nicht für KI freigegeben. Bitte prüfe ihn zuerst unter <Link href="/einstellungen/wissen">Master-Wissen</Link>.</p>}
      <label className="provider-key-label">Zielposition<input value={targetRole} onChange={(event) => { setTargetRole(event.target.value); clearPreview(); }} maxLength={250} placeholder="z. B. Senior Marketing Manager"/></label>
      <label className="provider-key-label">Stellenbeschreibung <span className="field-hint">Füge am besten das ganze Inserat ein; die Kurzfassung aus der Suche reicht oft nicht. Der Text wird lokal auf persönliche Angaben geprüft.</span><textarea rows={7} value={jobDescription} onChange={(event) => { setJobDescription(event.target.value); clearPreview(); }} maxLength={30000} placeholder="Füge hier die Stellenbeschreibung ein …"/></label>
      <label className="provider-key-label">KI-Anbieter und Modell
        <div className="ai-evaluation-selects">
          <select value={provider} onChange={(event) => setProvider(event.target.value as ProviderId)}><option value="">Anbieter wählen</option>{availableProviders.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select>
          <select value={model} onChange={(event) => setModel(event.target.value)} disabled={!models.length || busy === "models"}><option value="">{busy === "models" ? "Modelle laden …" : "Modell wählen"}</option>{models.map((item) => <option key={item} value={item}>{item}</option>)}</select>
        </div>
      </label>
      {availableProviders.length === 0 && <p className="provider-storage">Noch kein KI-Anbieter verbunden. <Link href="/einstellungen">Unter Einstellungen verbinden</Link>.</p>}
      <label className="provider-key-label">Dein vollständiger Name <span className="field-hint">Pflicht, wenn er nicht bereits im Karriereprofil oder in den privaten Angaben des Master-Wissens hinterlegt ist. Diese Zuordnung bleibt lokal und wird vor einer KI-Übertragung redigiert.</span><input value={manualName} onChange={(event) => { setManualName(event.target.value); clearPreview(); }} maxLength={200} placeholder="Vorname Nachname"/></label>
      <label className="provider-key-label">Weitere private Angaben lokal markieren <span className="field-hint">Optional, eine Angabe pro Zeile, z. B. private Telefonnummer oder zusätzliche Adresse. Diese Werte bleiben lokal.</span><textarea rows={3} value={privateValues} onChange={(event) => { setPrivateValues(event.target.value); clearPreview(); }} placeholder={"Private Telefonnummer\nZusätzliche private Adresse"}/></label>
      <div className="provider-actions"><button className="primary-button" disabled={!selectedSource?.active || !selectedSource.reviewed_for_ai || !targetRole.trim() || !provider || !model || busy !== ""} onClick={() => void createPreview()}><RefreshCw size={15}/>{busy === "preview" ? "Bereite Vorschau vor …" : "Datenschutz-Vorschau erstellen"}</button></div>
    </section>

    {preview && <section className="provider-setting-card cv-optimization-card">
      <div className="profile-intro"><span className="eyebrow">02 / FREIGABE</span><h2>Redigierte Daten prüfen</h2><p>Die KI erhält nur die hier angezeigte Fassung. Die Originaldatei und persönliche Zuordnungen bleiben lokal.</p></div>
      <div className="ai-preview-summary"><strong><ShieldCheck size={15}/> Lokale Datenschutzprüfung</strong><span>{preview.findings.length} erkannte Angabe(n) ersetzt</span></div>
      {preview.findings.length > 0 && <div className="ai-placeholder-list">{preview.findings.map((item, index) => <span key={index}>{findingNames[item.category] ?? "Private Angabe"}: {item.placeholder}</span>)}</div>}
      <p className="provider-storage">{preview.notice}</p>
      <details><summary>Vollständige Daten ansehen, die übertragen würden</summary><pre className="cv-preview-json">{JSON.stringify(preview.payload, null, 2)}</pre></details>
      <label className="ai-confirm-label"><input type="checkbox" checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)}/> Ich habe die vollständige redigierte Vorschau geprüft und bestätige die einmalige Übertragung an {providerNames[provider as ProviderId]}.</label>
      <button className="primary-button" disabled={!confirmed || busy !== ""} onClick={() => void runOptimization()}><Sparkles size={15}/>{busy === "run" ? "Optimiere Lebenslauf …" : "CV-Optimierung starten"}</button>
    </section>}

    {activeDraft && <section className="provider-setting-card cv-optimization-card">
      <div className="profile-intro"><span className="eyebrow">03 / LOKALER ENTWURF</span><h2>Vorschläge prüfen und bearbeiten</h2><p>Jeder Vorschlag zeigt den bisherigen Text, die optimierte Fassung und die konkreten Belege. Änderungen werden erst nach deinem Speichern lokal übernommen.</p></div>
      <p className="provider-storage">{activeDraft.source_title} · {activeDraft.target_role} · {activeDraft.provider} / {activeDraft.model}</p>
      <label className="provider-key-label">Gesamteinschätzung<textarea rows={3} value={activeDraft.summary} onChange={(event) => updateDraft({ summary: event.target.value })}/></label>
      {activeDraft.suggestions.length === 0 && <p>Die KI hat keine belegbare Textverbesserung gefunden. Es wurden keine unbelegten Vorschläge erzeugt.</p>}
      {activeDraft.suggestions.map((item, index) => <article className="cv-suggestion" key={index}>
        <div className="cv-suggestion-head"><strong>{index + 1}. {item.section}</strong><span>Beleg vorhanden</span></div>
        <label className="ai-confirm-label"><input type="checkbox" checked={acceptedSuggestions.includes(index)} onChange={(event) => setAcceptedSuggestions((current) => event.target.checked ? [...current, index] : current.filter((value) => value !== index))}/> Diesen Vorschlag in den DOCX-Lebenslauf übernehmen</label>
        <label className="provider-key-label">{item.kind === "station_order" ? "Bisherige Reihenfolge" : "Bisheriger Text"}<textarea rows={3} readOnly={item.kind === "station_order"} value={item.original_text} onChange={(event) => updateSuggestion(index, { original_text: event.target.value })}/></label>
        <label className="provider-key-label">{item.kind === "station_order" ? "Neue Reihenfolge (Zeilen nur verschieben, nicht umbenennen)" : "Optimierter Vorschlag"}<textarea rows={4} value={item.proposed_text} onChange={(event) => updateSuggestion(index, { proposed_text: event.target.value })}/></label>
        <p><strong>Warum?</strong> {item.rationale}</p>
        <div className="cv-evidence"><strong>Belege aus dem Master-Wissen</strong>{item.evidence.map((quote, quoteIndex) => <blockquote key={quoteIndex}>{quote}</blockquote>)}</div>
      </article>)}
      <button className="primary-button" disabled={busy !== ""} onClick={() => void saveDraft()}><Save size={15}/>{busy === "save" ? "Speichere …" : "Änderungen lokal speichern"}</button>
      <p className="provider-storage">Dies ist eine bearbeitbare Vorschlagsfassung. Vor dem DOCX-Export werden deine aktuellen Änderungen lokal gespeichert. Übernimm nur Aussagen, die du inhaltlich bestätigen kannst.</p>
    </section>}


    {activeDraft && exportPreview && <section className="provider-setting-card cv-optimization-card">
      <div className="profile-intro"><span className="eyebrow">04 / DOCX-EXPORT</span><h2>Lebenslauf als Word-Dokument erstellen</h2><p>Nur die oben ausdrücklich ausgewählten Vorschläge werden übernommen. Der Export wird vollständig lokal erstellt; die Originaldatei bleibt unverändert.</p></div>
      <p className="provider-storage">{exportPreview.notice}</p>
      <div className="cv-evidence"><strong>Erkannte Platzhalter</strong>
        {exportPreview.placeholders.length === 0
          ? <p>In diesem Ausgangs-CV sind keine gespeicherten Platzhalter vorhanden.</p>
          : <div className="ai-placeholder-list">{exportPreview.placeholders.map((item) => <span key={item.placeholder}>{findingNames[item.category] ?? "Private Angabe"}: {item.placeholder}</span>)}</div>}
      </div>
      <label className="ai-confirm-label"><input type="checkbox" checked={restorePrivateData} disabled={!exportPreview.can_restore_private_data || exportPreview.placeholders.length === 0} onChange={(event) => setRestorePrivateData(event.target.checked)}/> Ich bestätige ausdrücklich, dass CareerOS die lokal gespeicherten persönlichen Angaben (z. B. Name, E-Mail und Telefonnummer) in dieses DOCX einsetzen darf.</label>
      {restorePrivateData && <p className="status-warning">Das heruntergeladene Word-Dokument enthält anschliessend deine echten persönlichen Angaben. Teile es nur über einen sicheren Kanal.</p>}
      {!exportPreview.can_restore_private_data && exportPreview.placeholders.length > 0 && <p className="status-error">Die lokale Zuordnung ist unvollständig. Aus Sicherheitsgründen können die Platzhalter nicht automatisch ersetzt werden; der Export mit Platzhaltern bleibt möglich.</p>}
      <p className="provider-storage">{acceptedSuggestions.length} von {activeDraft.suggestions.length} Vorschlägen ausgewählt. Nicht ausgewählte Vorschläge bleiben unberücksichtigt.</p>
      <button className="primary-button" disabled={busy !== "" || (restorePrivateData && !exportPreview.can_restore_private_data)} onClick={() => void exportDocx()}><FileText size={15}/>{busy === "export" ? "Erstelle DOCX …" : "DOCX lokal erstellen"}</button>
      <p className="provider-storage">Das DOCX verwendet ein sauberes, editierbares Layout auf Basis des ausgelesenen CV-Textes. Das ursprüngliche Seitenlayout und die Formatierung der Quelldatei werden nicht 1:1 übernommen.</p>
    </section>}

    {drafts.length > 0 && <section className="provider-setting-card cv-optimization-card">
      <div className="profile-intro"><span className="eyebrow">GESPEICHERTE ENTWÜRFE</span><h2>Frühere CV-Optimierungen</h2></div>
      <div className="cv-draft-list">{drafts.map((draft) => <button key={draft.id} className={draft.id === activeDraftId ? "cv-draft-item active" : "cv-draft-item"} onClick={() => setActiveDraftId(draft.id)}><span><strong>{draft.target_role}</strong><small>{draft.source_title} · {new Date(draft.created_at).toLocaleString("de-CH")}</small></span><FileText size={16}/></button>)}</div>
    </section>}

    {message && <p className="status-success">{message}</p>}
    {error && <p className="status-error">{error}</p>}
  </main>;
}
