"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, LoaderCircle, Save, Sparkles, ShieldCheck } from "lucide-react";
import { apiRequest } from "../../lib/api";
import "./ikigai-interview.css";

type SynthesisResult = {
  executive_summary: string;
  recurring_patterns: { pattern: string; evidence: string; interpretation: string }[];
  four_perspectives: Record<string, string>;
  tensions_and_questions: { tension: string; why_it_matters: string; question: string }[];
  career_directions: {
    title: string; rationale: string; role_examples: string[]; industries: string[];
    fit_signals: string[]; gaps_and_uncertainties: string[]; "30_day_experiment": string;
  }[];
  work_environment: string[];
  non_negotiables: string[];
  next_steps: string[];
  confidence: "low" | "medium" | "high";
};
type IkigaiInterview = {
  answers?: Record<string, string>;
  demographics?: Record<string, string>;
  current_step?: number;
  completed?: boolean;
  [key: string]: unknown;
};
type IkigaiData = {
  interview?: IkigaiInterview;
  synthesis?: { result?: SynthesisResult | null; [key: string]: unknown } | null;
  [key: string]: unknown;
};
type Profile = {
  full_name?: string | null;
  professional_summary?: string | null;
  work_history?: unknown[];
  education?: unknown[];
  skills?: unknown[];
  languages?: unknown[];
  interests?: string[];
  values?: string[];
  preferences?: Record<string, unknown>;
  ikigai?: IkigaiData | null;
  likert_assessments?: unknown[];
};
type PreviewResponse = {
  payload: Record<string, unknown>;
  notice: string;
  review_token: string;
  excluded_fields: string[];
};
type SynthesisResponse = { synthesis: SynthesisResult };

type Question = { group: string; title: string; prompt: string; hint?: string };

const questions: Question[] = [
  { group: "Was dich begeistert", title: "Begeisterung", prompt: "Welche Tätigkeiten, Themen oder Erlebnisse begeistern dich so sehr, dass du dabei die Zeit vergisst?", hint: "Denk an Beruf, Freizeit, Lernen und persönliche Projekte." },
  { group: "Was dich begeistert", title: "Flow-Momente", prompt: "Bei welchen Aufgaben kommst du in einen Flow-Zustand und möchtest am liebsten gar nicht mehr aufhören?" },
  { group: "Was dich begeistert", title: "Neugier", prompt: "Über welche Themen informierst du dich freiwillig, auch wenn dich niemand dazu auffordert?" },
  { group: "Was dich begeistert", title: "Lernwünsche", prompt: "Was würdest du gerne lernen oder ausprobieren, wenn Zeit und Geld keine Rolle spielten?" },
  { group: "Was dich begeistert", title: "Energie", prompt: "Welche Tätigkeiten geben dir Energie – und welche rauben sie dir?" },
  { group: "Was dich begeistert", title: "Brancheninteresse", prompt: "Welche Branchen, Märkte oder gesellschaftlichen Entwicklungen interessieren dich besonders – und weshalb?" },
  { group: "Was dich begeistert", title: "Freiwilliger Einsatz", prompt: "Wofür engagierst du dich freiwillig oder würdest du dich gerne engagieren?" },
  { group: "Deine Stärken", title: "Stärken", prompt: "Was kannst du besonders gut? Welche Fähigkeiten würdest du als deine grössten Stärken bezeichnen?" },
  { group: "Deine Stärken", title: "Andere fragen dich", prompt: "Wobei bitten dich andere Menschen regelmässig um Hilfe oder Rat?" },
  { group: "Deine Stärken", title: "Erworbene Fähigkeiten", prompt: "Welche Fähigkeiten hast du dir durch Ausbildung, Beruf, Projekte oder Lebenserfahrung angeeignet?" },
  { group: "Deine Stärken", title: "Selbstvertrauen", prompt: "Bei welchen Aufgaben bist du sicher, dass du ein gutes Ergebnis liefern kannst?" },
  { group: "Deine Stärken", title: "Arbeitsweisen", prompt: "Was liegt dir besonders: organisieren, analysieren, kreativ gestalten, kommunizieren, verkaufen, Probleme lösen oder Menschen führen? Beschreibe Beispiele." },
  { group: "Deine Stärken", title: "Herausforderungen", prompt: "Welche schwierigen Situationen hast du bereits erfolgreich gemeistert – und was sagt das über deine Fähigkeiten aus?" },
  { group: "Deine Stärken", title: "Leichtigkeit", prompt: "Was fällt dir leicht, obwohl andere es oft als schwierig empfinden?" },
  { group: "Deine Stärken", title: "Persönliche Eigenschaften", prompt: "Welche persönlichen Eigenschaften helfen dir im Arbeitsleben besonders? Welche können dich manchmal auch bremsen?" },
  { group: "Werte und Motivation", title: "Wichtige Werte", prompt: "Welche drei bis fünf Werte müssen in deinem Berufsleben spürbar sein?" },
  { group: "Werte und Motivation", title: "Arbeitgeber-Erwartung", prompt: "Was muss ein Arbeitgeber oder eine berufliche Rolle dir unbedingt bieten, damit du langfristig zufrieden bist?" },
  { group: "Werte und Motivation", title: "Motivatoren", prompt: "Wie wichtig sind dir Einkommen, Anerkennung, Freiheit, Sicherheit, Verantwortung, Einfluss, Kreativität und Sinn? Was steht an erster Stelle?" },
  { group: "Werte und Motivation", title: "Autonomie", prompt: "Wie viel Selbstständigkeit, Flexibilität und Entscheidungsspielraum brauchst du?" },
  { group: "Werte und Motivation", title: "Fach- oder Führungslaufbahn", prompt: "Möchtest du eher Menschen führen, fachlich tief arbeiten oder beides verbinden? Warum?" },
  { group: "Werte und Motivation", title: "Arbeitsgegenstand", prompt: "Arbeitest du lieber mit Menschen, Daten, Ideen, Produkten oder Prozessen? Was daran liegt dir?" },
  { group: "Werte und Motivation", title: "Sichtbarkeit", prompt: "Arbeitest du lieber im Hintergrund oder stehst du gerne im direkten Austausch und sichtbar im Vordergrund?" },
  { group: "Werte und Motivation", title: "Zukunftsbild", prompt: "Wie sieht dein ideales Leben in zehn Jahren aus – beruflich und privat?" },
  { group: "Werte und Motivation", title: "Nicht verhandelbar", prompt: "Was möchtest du für keinen Job und kein Gehalt opfern?" },
  { group: "Was die Welt braucht", title: "Probleme erkennen", prompt: "Welche Probleme in Gesellschaft, Wirtschaft oder Umwelt beschäftigen dich besonders?" },
  { group: "Was die Welt braucht", title: "Verbesserung", prompt: "In welchen Bereichen würdest du gerne etwas verbessern oder verändern?" },
  { group: "Was die Welt braucht", title: "Menschen unterstützen", prompt: "Welche Menschen, Gruppen oder Organisationen möchtest du mit deiner Arbeit unterstützen?" },
  { group: "Was die Welt braucht", title: "Gestalten", prompt: "Was würdest du gerne erschaffen, ermöglichen oder verändern?" },
  { group: "Was die Welt braucht", title: "Positive Wirkung", prompt: "Welchen positiven Einfluss möchtest du durch deine Arbeit hinterlassen?" },
  { group: "Was die Welt braucht", title: "Wirkungsfelder", prompt: "Welche sozialen, wirtschaftlichen oder ökologischen Themen sind dir besonders wichtig?" },
  { group: "Wofür du bezahlt werden kannst", title: "Marktfähige Stärken", prompt: "Für welche deiner Fähigkeiten oder Leistungen könnten Unternehmen oder Kunden heute bezahlen?" },
  { group: "Wofür du bezahlt werden kannst", title: "Konkrete Tätigkeiten", prompt: "Welche konkreten Aufgaben oder Dienstleistungen könntest du dir beruflich vorstellen?" },
  { group: "Wofür du bezahlt werden kannst", title: "Arbeitsform", prompt: "Was passt zu dir: Anstellung, Selbstständigkeit oder eine Kombination? Weshalb?" },
  { group: "Wofür du bezahlt werden kannst", title: "Unternehmen und Branchen", prompt: "Welche Arten von Unternehmen oder Branchen würdest du gerne kennenlernen?" },
  { group: "Wofür du bezahlt werden kannst", title: "Wertschöpfung", prompt: "Was reizt dich am meisten: Produkte entwickeln, Dienstleistungen erbringen, führen, verkaufen oder Strategien gestalten?" },
  { group: "Wofür du bezahlt werden kannst", title: "Einkommensziel", prompt: "Welches jährliche Bruttoeinkommen strebst du an? Was ist dein Minimum und was wäre dein Wunschziel?" },
  { group: "Wofür du bezahlt werden kannst", title: "Einsatzbereitschaft", prompt: "Wie viel zusätzliche Zeit, Pendeln, Umzug oder internationale Arbeit würdest du für eine passende Chance in Kauf nehmen?" },
  { group: "Dein ideales Arbeitsleben", title: "Idealer Arbeitstag", prompt: "Wie sieht ein idealer Arbeitstag für dich aus – vom Start bis zum Feierabend?" },
  { group: "Dein ideales Arbeitsleben", title: "Arbeitsumfeld", prompt: "Arbeitest du lieber in einem kleinen Team, einem grossen Unternehmen oder unabhängig? Was passt zu dir?" },
  { group: "Dein ideales Arbeitsleben", title: "Mobilität", prompt: "Wie viel Reisetätigkeit, internationale Zusammenarbeit und Ortsgebundenheit wünschst du dir?" },
  { group: "Dein ideales Arbeitsleben", title: "Kontakt", prompt: "Wie viel Kontakt mit Kunden, Partnern und Kollegen ist ideal für dich?" },
  { group: "Dein ideales Arbeitsleben", title: "Rollenanteil", prompt: "Wie gerne übernimmst du Projektleitung, Teamführung, Konzeptarbeit oder operative Umsetzung? Ordne diese Tätigkeiten ein." },
  { group: "Dein ideales Arbeitsleben", title: "Must-haves und No-gos", prompt: "Was sind deine drei wichtigsten Must-haves – und welche drei Dinge möchtest du im Arbeitsalltag unbedingt vermeiden?" },
  { group: "Dein ideales Arbeitsleben", title: "Tätigkeitsmix", prompt: "Welche drei konkreten Tätigkeiten sollten den grössten Teil deiner Arbeitszeit ausmachen, damit dein Arbeitsalltag langfristig erfüllend ist?" },
  { group: "Vertiefung", title: "Gehalt oder Leidenschaft", prompt: "Wenn du zwischen sehr hohem Gehalt und einer Aufgabe wählen müsstest, die dich begeistert: Wie würdest du abwägen?" },
  { group: "Vertiefung", title: "Finanzielle Freiheit", prompt: "Was würdest du beruflich oder privat anders machen, wenn deine finanzielle Sicherheit bereits gewährleistet wäre?" },
  { group: "Vertiefung", title: "Vorbilder", prompt: "Welche drei Menschen bewunderst du – persönlich oder öffentlich – und welche Eigenschaften oder Entscheidungen schätzt du an ihnen?" },
  { group: "Vertiefung", title: "Inspiration", prompt: "Welche berufliche Rolle oder welcher Lebensstil inspiriert dich? Was genau möchtest du davon übernehmen?" },
  { group: "Vertiefung", title: "Lieblings- und ungeliebte Aufgaben", prompt: "Welche täglichen Aufgaben möchtest du häufiger übernehmen – und welche möglichst selten oder gar nicht mehr?" },
  { group: "Vertiefung", title: "Stolz in fünf Jahren", prompt: "Worauf möchtest du in fünf Jahren stolz zurückblicken können? Woran würdest du merken, dass du beruflich richtig unterwegs bist?" },
];

const demographics = [
  { key: "age_range", label: "Alter / Altersgruppe", placeholder: "Freiwillig, z. B. 30–39" },
  { key: "region", label: "Wohnort / Region", placeholder: "z. B. Zürich und Umgebung" },
  { key: "current_situation", label: "Aktuelle berufliche Situation", placeholder: "z. B. angestellt, in Neuorientierung, Studium, selbstständig" },
  { key: "education_context", label: "Ausbildung und Weiterbildungen", placeholder: "Abschlüsse, Fachrichtungen, laufende Weiterbildungen" },
  { key: "experience_context", label: "Berufserfahrung", placeholder: "Jahre, Rollen, relevante Branchen" },
  { key: "languages_context", label: "Sprachen und Niveau", placeholder: "z. B. Deutsch C2, Englisch B2" },
  { key: "mobility_context", label: "Mobilität und internationale Bereitschaft", placeholder: "Pendeln, Umzug, Reisen, Ausland" },
  { key: "life_context", label: "Lebensumstände, die beruflich berücksichtigt werden sollen", placeholder: "Freiwillig: z. B. Betreuungsaufgaben, gewünschte Planbarkeit oder andere Rahmenbedingungen" },
] as const;

const emptyAnswers = () => Object.fromEntries(questions.map((_, i) => ["q" + String(i + 1).padStart(2, "0"), ""])) as Record<string, string>;
const perspectiveLabels: Record<string, string> = {
  love: "Was dich begeistert",
  good_at: "Was du gut kannst",
  world_needs: "Was die Welt braucht",
  paid_for: "Wofür du bezahlt werden kannst",
};

export default function IkigaiInterviewPage() {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>(emptyAnswers);
  const [context, setContext] = useState<Record<string, string>>({});
  const [step, setStep] = useState(-1);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [provider, setProvider] = useState("claude_code");
  const [models, setModels] = useState<string[]>([]);
  const [model, setModel] = useState("");
  const [preview, setPreview] = useState<PreviewResponse | null>(null);
  const [consent, setConsent] = useState(false);
  const [synthesis, setSynthesis] = useState<SynthesisResult | null>(null);
  const [synthesisBusy, setSynthesisBusy] = useState(false);
  const [synthesisError, setSynthesisError] = useState("");

  useEffect(() => {
    apiRequest<Profile | null>("/profile").then((data) => {
      setProfile(data);
      setSynthesis(data?.ikigai?.synthesis?.result ?? null);
      const interview = data?.ikigai?.interview ?? {};
      setContext({ ...(interview.demographics ?? {}) });
      // «Neu ausfüllen»: Die bisherigen Antworten bleiben gespeichert, bis neu gespeichert wird.
      if (new URLSearchParams(window.location.search).has("neu")) return;
      setAnswers({ ...emptyAnswers(), ...(interview.answers ?? {}) });
      const savedStep = Number(interview.current_step);
      if (Number.isInteger(savedStep) && savedStep >= -1 && savedStep < questions.length) setStep(savedStep);
    }).catch((e: unknown) => setError(e instanceof Error ? e.message : "Profil konnte nicht geladen werden."))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    setModels([]); setModel(""); setPreview(null); setConsent(false);
    apiRequest<{ models: string[]; recommendation?: { model?: string | null } }>(`/providers/${provider}/models`)
      .then((data) => { setModels(data.models ?? []); setModel(data.recommendation?.model ?? data.models?.[0] ?? ""); })
      .catch(() => setModels([]));
  }, [provider]);

  const answeredCount = useMemo(() => Object.values(answers).filter((v) => v.trim()).length, [answers]);
  const progress = step < 0 ? 0 : Math.round(((step + 1) / questions.length) * 100);
  const current = questions[Math.max(0, step)];

  async function persist(nextStep = step, final = false) {
    setSaving(true); setError(""); setNotice("");
    const nextIkigai = {
      ...(profile?.ikigai ?? {}),
      synthesis: null,
      interview: {
        ...(profile?.ikigai?.interview ?? {}),
        schema_version: 1,
        answers,
        demographics: context,
        current_step: nextStep,
        completed: final,
        question_count: questions.length,
        updated_at: new Date().toISOString(),
      },
    };
    const payload = {
      full_name: profile?.full_name ?? null,
      professional_summary: profile?.professional_summary ?? null,
      work_history: (profile?.work_history ?? []).map((item) => typeof item === "string" ? { description: item } : item),
      education: (profile?.education ?? []).map((item) => typeof item === "string" ? { description: item } : item),
      skills: profile?.skills ?? [],
      languages: profile?.languages ?? [],
      interests: profile?.interests ?? [],
      values: profile?.values ?? [],
      preferences: profile?.preferences ?? {},
      ikigai: nextIkigai,
      likert_assessments: profile?.likert_assessments ?? [],
      change_note: final ? "Ikigai-Interview abgeschlossen" : "Ikigai-Interview Entwurf gespeichert",
    };
    try {
      const saved = await apiRequest<Profile>("/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }, { timeoutMs: 20000, errorMessage: "Deine Antworten konnten nicht gespeichert werden." });
      setProfile(saved);
      setSynthesis(null);
      setNotice(final ? "Dein Interview ist gespeichert. Du kannst jetzt eine redigierte KI-Vorschau erstellen." : "Entwurf sicher im Karriereprofil gespeichert.");
      setPreview(null); setConsent(false);
      return true;
    } catch (e) {
      setError(e instanceof Error ? e.message : "Speichern fehlgeschlagen.");
      return false;
    } finally {
      setSaving(false);
    }
  }

  async function goNext() {
    const next = Math.min(questions.length - 1, step + 1);
    if (await persist(next)) setStep(next);
  }

  async function finish() {
    const missing = questions.findIndex((_, i) => !answers["q" + String(i + 1).padStart(2, "0")].trim());
    if (missing >= 0) {
      setError("Bitte beantworte alle 50 Fragen. Wenn etwas noch offen ist, kannst du das genau so notieren.");
      setStep(missing);
      return;
    }
    if (await persist(questions.length - 1, true)) setNotice("Alle 50 Antworten sind im Karriereprofil gespeichert. Die KI-Synthese kann jetzt separat freigegeben werden.");
  }

  async function makePreview() {
    setSynthesisBusy(true); setSynthesisError(""); setPreview(null); setConsent(false);
    try {
      const result = await apiRequest<PreviewResponse>("/ikigai/synthesis/preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ provider, model }) }, { timeoutMs: 20000, errorMessage: "Vorschau fehlgeschlagen." });
      setPreview(result);
    } catch (e) { setSynthesisError(e instanceof Error ? e.message : "Vorschau fehlgeschlagen."); }
    finally { setSynthesisBusy(false); }
  }

  async function runSynthesis() {
    if (!preview?.review_token || !consent) return;
    setSynthesisBusy(true); setSynthesisError("");
    try {
      const result = await apiRequest<SynthesisResponse>("/ikigai/synthesis/run", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ provider, model, review_token: preview.review_token, confirmed_by_user: true }) }, { timeoutMs: 200000, errorMessage: "KI-Auswertung fehlgeschlagen." });
      setSynthesis(result.synthesis); setPreview(null); setConsent(false);
    } catch (e) { setSynthesisError(e instanceof Error ? e.message : "KI-Auswertung fehlgeschlagen."); }
    finally { setSynthesisBusy(false); }
  }

  const setAnswer = (value: string) => {
    const key = "q" + String(step + 1).padStart(2, "0");
    setAnswers((old) => ({ ...old, [key]: value }));
  };

  return <main className="ikigai-page">
    <header className="ikigai-topbar">
      <Link href="/" className="ikigai-back"><ArrowLeft size={16}/> Dashboard</Link>
      <span className="ikigai-brand"><Sparkles size={17}/> CAREEROS / IKIGAI</span>
      <span className="ikigai-save-state">{saving ? <><LoaderCircle className="ikigai-spin" size={14}/> Speichert …</> : "Privater Profilentwurf"}</span>
    </header>
    <section className="ikigai-intro">
      <span className="ikigai-kicker">PERSÖNLICHE ORIENTIERUNG · 50 FRAGEN</span>
      <h1>Verstehe, was dich antreibt.<br/><em>Und wohin es dich führen kann.</em></h1>
      <p>Ein strukturiertes Gespräch über Interessen, Stärken, Werte, Beitrag und dein ideales Arbeitsleben. Antworte in deinem Tempo – du kannst jederzeit pausieren und später fortfahren.</p>
      <div className="ikigai-stats"><strong>{answeredCount}<span> / 50 beantwortet</span></strong><span>7 Themenfelder</span><span>Jederzeit änderbar</span></div>
    </section>
    <section className="ikigai-panel">
      {loading ? <div className="ikigai-loading"><LoaderCircle className="ikigai-spin"/> Profil wird geladen …</div> : <>
        <div className="ikigai-progress-head"><span>{step < 0 ? "VOR DEM INTERVIEW" : "FRAGE " + (step + 1) + " / 50"}</span><span>{progress}%</span></div>
        <div className="ikigai-progress"><span style={{ width: progress + "%" }}/></div>
        {step === -1 ? <div className="ikigai-question">
          <span className="ikigai-section-label">KONTEXT · FREIWILLIGE ANGABEN</span>
          <h2>Welche Rahmenbedingungen soll deine Karriereplanung berücksichtigen?</h2>
          <p>Diese Angaben helfen, Vorschläge realistisch einzuordnen. Alter und Lebensumstände sind freiwillig. Lass Felder leer, die du nicht teilen möchtest.</p>
          <div className="ikigai-context-grid">
            {demographics.map((item) => <label key={item.key}>{item.label}<input value={context[item.key] ?? ""} onChange={(e) => setContext((old) => ({ ...old, [item.key]: e.target.value }))} placeholder={item.placeholder}/></label>)}
          </div>
          <div className="ikigai-privacy-note">Deine Antworten bleiben zunächst in deinem lokalen CareerOS-Profil. Eine Übertragung an einen KI-Anbieter erfolgt nicht automatisch, sondern erst nach einer separaten Vorschau und deiner Freigabe.</div>
        </div> : <div className="ikigai-question">
          <span className="ikigai-section-label">{current.group.toUpperCase()} · {String(step + 1).padStart(2, "0")}</span>
          <h2>{current.title}</h2>
          <p>{current.prompt}</p>
          <textarea autoFocus rows={7} value={answers["q" + String(step + 1).padStart(2, "0")]} onChange={(e) => setAnswer(e.target.value)} placeholder={current.hint ?? "Schreib frei heraus. Stichworte oder ausführliche Gedanken – beides ist willkommen."}/>
          <span className="ikigai-hint">Es gibt keine richtigen oder falschen Antworten. Konkrete Beispiele helfen später, Muster zu erkennen.</span>
        </div>}
        <div className="ikigai-actions">
          <button className="ikigai-secondary" type="button" onClick={() => setStep((s) => Math.max(-1, s - 1))} disabled={step === -1 || saving}><ArrowLeft size={16}/> Zurück</button>
          <button className="ikigai-secondary" type="button" onClick={() => void persist()} disabled={saving}><Save size={15}/> Entwurf speichern</button>
          {step < questions.length - 1 ? <button className="ikigai-primary" type="button" onClick={() => void goNext()} disabled={saving}>{step === -1 ? "Interview starten" : "Nächste Frage"} <ArrowRight size={16}/></button> : <button className="ikigai-primary" type="button" onClick={() => void finish()} disabled={saving}><Check size={16}/> Interview abschliessen</button>}
        </div>
        {error && <p className="ikigai-error" role="alert">{error}</p>}
        {notice && <p className="ikigai-notice" role="status">{notice}</p>}
        {step >= 0 && <div className="ikigai-footer-nav"><button type="button" onClick={() => setStep(0)} disabled={saving}>Zur ersten Frage</button><span>Du kannst Antworten jederzeit über Zurück ändern.</span><button type="button" onClick={() => setStep(questions.length - 1)} disabled={saving}>Zur letzten Frage</button></div>}
      </>}
    </section>

    {profile?.ikigai?.interview?.completed && <section className="ikigai-panel ikigai-synthesis-panel">
      <span className="ikigai-kicker">NÄCHSTER SCHRITT · KI-SYNTHESE</span>
      <h2 className="ikigai-synthesis-title">Aus Antworten werden berufliche Perspektiven.</h2>
      <p>Die KI erkennt Muster, Zielkonflikte und mögliche berufliche Richtungen. Altersgruppe, Region, Ausbildung, Erfahrung, Sprachen und Mobilität können nach Prüfung in die Auswertung einfliessen; privater Freitext zu Lebensumständen bleibt lokal.</p>
      <div className="ikigai-provider-row">
        <label>KI-Anbieter<select value={provider} onChange={(e) => setProvider(e.target.value)}><option value="claude_code">Claude (dein Abo)</option><option value="openai">OpenAI</option><option value="anthropic">Claude (API)</option><option value="gemini">Gemini</option></select></label>
        <label>Modell<select value={model} onChange={(e) => setModel(e.target.value)} disabled={!models.length}><option value="">Kein Modell verfügbar</option>{models.map((item) => <option key={item} value={item}>{item}</option>)}</select></label>
      </div>
      {!models.length && <p className="ikigai-hint">Verbinde zuerst einen Anbieter unter Einstellungen → KI-Verbindungen.</p>}
      <div className="ikigai-actions"><button className="ikigai-primary" type="button" onClick={() => void makePreview()} disabled={synthesisBusy || !model}><ShieldCheck size={16}/> Redigierte Vorschau erstellen</button></div>
      {preview && <div className="ikigai-preview">
        <h3>Prüfe genau, was übertragen wird</h3>
        <p>{preview.notice}</p>
        <p className="ikigai-excluded">Bleibt lokal: {(preview.excluded_fields ?? []).join(" · ")}</p>
        <pre>{JSON.stringify(preview.payload, null, 2)}</pre>
        <label className="ikigai-consent"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)}/> Ich habe die Vorschau geprüft und willige ein, genau diese redigierten Daten einmalig an den ausgewählten KI-Anbieter zu übertragen.</label>
        <button className="ikigai-primary" type="button" onClick={() => void runSynthesis()} disabled={!consent || synthesisBusy}>Auswertung jetzt starten <ArrowRight size={16}/></button>
      </div>}
      {synthesisBusy && <p className="ikigai-notice"><LoaderCircle className="ikigai-spin" size={14}/> KI-Auswertung läuft …</p>}
      {synthesisError && <p className="ikigai-error" role="alert">{synthesisError}</p>}
      {synthesis && <div className="ikigai-result">
        <h3>Deine persönliche Ikigai-Auswertung</h3>
        <p className="ikigai-result-summary">{synthesis.executive_summary}</p>
        <h4>Die vier Perspektiven</h4>
        <div className="ikigai-perspectives">{Object.entries(synthesis.four_perspectives ?? {}).map(([key, value]) => <article key={key}><strong>{perspectiveLabels[key] ?? key}</strong><p>{String(value)}</p></article>)}</div>
        <h4>Wiederkehrende Muster</h4>
        {(synthesis.recurring_patterns ?? []).map((item, index) => <article className="ikigai-insight" key={index}><strong>{item.pattern}</strong><p>{item.interpretation}</p><small>Bezug: {item.evidence}</small></article>)}
        <h4>Mögliche berufliche Richtungen</h4>
        {(synthesis.career_directions ?? []).map((item, index) => <article className="ikigai-direction" key={index}><span>RICHTUNG {index + 1}</span><h5>{item.title}</h5><p>{item.rationale}</p><p><strong>Rollen:</strong> {(item.role_examples ?? []).join(", ")}</p><p><strong>Branchen:</strong> {(item.industries ?? []).join(", ")}</p><p><strong>Passungssignale:</strong> {(item.fit_signals ?? []).join("; ")}</p><p><strong>Offene Lücken:</strong> {(item.gaps_and_uncertainties ?? []).join("; ")}</p><p><strong>30-Tage-Experiment:</strong> {item["30_day_experiment"]}</p></article>)}
        <h4>Passendes Arbeitsumfeld</h4><ul>{(synthesis.work_environment ?? []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ul><h4>Deine nicht verhandelbaren Punkte</h4><ul>{(synthesis.non_negotiables ?? []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ul><h4>Spannungen und offene Fragen</h4>
        {(synthesis.tensions_and_questions ?? []).map((item, index) => <p key={index}><strong>{item.tension}:</strong> {item.why_it_matters} {item.question}</p>)}
        <h4>Deine nächsten Schritte</h4><ol>{(synthesis.next_steps ?? []).map((item: string, index: number) => <li key={index}>{item}</li>)}</ol>
        <p className="ikigai-hint">Einschätzungssicherheit: {synthesis.confidence}. Diese Auswertung ist eine Arbeitshypothese auf Basis deiner Antworten, keine Diagnose oder endgültige Berufszuweisung.</p>
      </div>}
    </section>}

    <p className="ikigai-disclaimer">Ikigai dient hier als Reflexionsmodell, nicht als Diagnose oder objektiver Eignungstest. Deine Angaben bestimmen nicht automatisch, welche Berufe dir offenstehen.</p>
  </main>;
}
