"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, CheckCircle2, CircleHelp, LoaderCircle, Sparkles } from "lucide-react";
import { apiRequest } from "../../lib/api";

type Profile = {
  full_name?: string | null;
  professional_summary?: string | null;
  work_history?: Array<string | { description?: string; title?: string; employer?: string }>;
  education?: Array<string | { description?: string; qualification?: string; institution?: string }>;
  skills?: Array<string | { name?: string }>;
  languages?: Array<string | { name?: string }>;
  interests?: string[];
  values?: string[];
  preferences?: Record<string, unknown>;
  ikigai?: Record<string, unknown>;
  likert_assessments?: Array<{ dimension?: string; value?: number }>;
} | null;

type FormState = {
  full_name: string;
  professional_summary: string;
  work_history: string;
  education: string;
  skills: string;
  languages: string;
  interests: string;
  values: string;
  location: string;
  work_model: string;
  employment_percent: string;
  target_roles: string;
  preferred_industries: string;
  salary_expectation: string;
  what_i_love: string;
  what_i_am_good_at: string;
  what_world_needs: string;
  what_can_be_paid_for: string;
  preferred_environment: string;
};

const initial: FormState = {
  full_name: "", professional_summary: "", work_history: "", education: "",
  skills: "", languages: "", interests: "", values: "", location: "",
  work_model: "Offen", employment_percent: "80–100 %", target_roles: "",
  preferred_industries: "", salary_expectation: "", what_i_love: "",
  what_i_am_good_at: "", what_world_needs: "", what_can_be_paid_for: "",
  preferred_environment: "",
};

const steps = [
  { title: "Dein bisheriger Weg", eyebrow: "01 / ERFAHRUNG", description: "Wir beginnen mit dem, was du bereits mitbringst." },
  { title: "Was dich antreibt", eyebrow: "02 / INTERESSEN", description: "Welche Aufgaben und Themen geben dir Energie?" },
  { title: "Dein persönliches Ikigai", eyebrow: "03 / VIER PERSPEKTIVEN", description: "Verbinde Freude, Stärken, Beitrag und berufliche Tragfähigkeit." },
  { title: "So möchtest du arbeiten", eyebrow: "04 / WERTE & RAHMEN", description: "Was muss eine passende Arbeit im Alltag erfüllen?" },
  { title: "Deine nächste Richtung", eyebrow: "05 / ZIELE", description: "Formuliere eine erste, veränderbare Suchrichtung." },
];

function splitList(value: string) {
  return value.split(/[,\n;]/).map((item) => item.trim()).filter(Boolean);
}
function textFromEntries(value: Array<string | { description?: string; title?: string; qualification?: string; employer?: string; institution?: string }> | undefined) {
  return (value ?? []).map((item) => {
    if (typeof item === "string") return item;
    return String(item.description ?? item.title ?? item.qualification ?? item.employer ?? item.institution ?? "");
  }).filter(Boolean).join("\n");
}
function listFromUnknown(value: unknown) {
  return Array.isArray(value) ? value.map((item) => typeof item === "string" ? item : String((item as { name?: string })?.name ?? "")).filter(Boolean).join(", ") : "";
}

export default function CareerPathPage() {
  const router = useRouter();
  const [step, setStep] = useState(0);
  const [form, setForm] = useState<FormState>(initial);
  const [originalProfile, setOriginalProfile] = useState<Profile>(null);
  const [signals, setSignals] = useState({ autonomy: 3, collaboration: 3, learning: 3, stability: 3, impact: 3 });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest<Profile>("/profile").then((profile) => {
      if (!profile) return;
      setOriginalProfile(profile);
      const preferences = profile.preferences ?? {};
      const ikigai = profile.ikigai ?? {};
      setForm({
        ...initial,
        full_name: profile.full_name ?? "",
        professional_summary: profile.professional_summary ?? "",
        work_history: textFromEntries(profile.work_history),
        education: textFromEntries(profile.education),
        skills: listFromUnknown(profile.skills),
        languages: listFromUnknown(profile.languages),
        interests: (profile.interests ?? []).join(", "),
        values: (profile.values ?? []).join(", "),
        location: String(preferences.location ?? ""),
        work_model: String(preferences.work_model ?? "Offen"),
        employment_percent: String(preferences.employment_percent ?? "80–100 %"),
        target_roles: Array.isArray(preferences.target_roles) ? preferences.target_roles.join(", ") : "",
        preferred_industries: Array.isArray(preferences.preferred_industries) ? preferences.preferred_industries.join(", ") : "",
        salary_expectation: String(preferences.salary_expectation ?? ""),
        what_i_love: String(ikigai.what_i_love ?? ""),
        what_i_am_good_at: String(ikigai.what_i_am_good_at ?? ""),
        what_world_needs: String(ikigai.what_world_needs ?? ""),
        what_can_be_paid_for: String(ikigai.what_can_be_paid_for ?? ""),
        preferred_environment: String(ikigai.preferred_environment ?? ""),
      });
      const assessments = profile.likert_assessments ?? [];
      setSignals((current) => Object.fromEntries(
        Object.entries(current).map(([dimension, fallback]) => [
          dimension,
          assessments.find((item) => item.dimension === dimension)?.value ?? fallback,
        ]),
      ) as typeof signals);
    }).catch((err: unknown) => {
      setError(err instanceof Error ? err.message : "Dein bisheriges Profil konnte nicht geladen werden.");
    }).finally(() => setLoading(false));
  }, []);

  const progress = useMemo(() => ((step + 1) / steps.length) * 100, [step]);
  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  async function complete() {
    setSaving(true); setError(""); setMessage("");
    const payload = {
      full_name: form.full_name.trim() || null,
      professional_summary: form.professional_summary.trim() || null,
      work_history: originalProfile && form.work_history === textFromEntries(originalProfile.work_history)
        ? originalProfile.work_history ?? []
        : form.work_history.split(/\r?\n/).map((description) => description.trim()).filter(Boolean).map((description) => ({ description })),
      education: originalProfile && form.education === textFromEntries(originalProfile.education)
        ? originalProfile.education ?? []
        : form.education.split(/\r?\n/).map((description) => description.trim()).filter(Boolean).map((description) => ({ description })),
      skills: originalProfile && form.skills === listFromUnknown(originalProfile.skills) ? originalProfile.skills ?? [] : splitList(form.skills),
      languages: originalProfile && form.languages === listFromUnknown(originalProfile.languages) ? originalProfile.languages ?? [] : splitList(form.languages),
      interests: splitList(form.interests),
      values: splitList(form.values),
      preferences: {
        ...(originalProfile?.preferences ?? {}),
        location: form.location.trim(),
        work_model: form.work_model,
        employment_percent: form.employment_percent,
        target_roles: splitList(form.target_roles),
        preferred_industries: splitList(form.preferred_industries),
        salary_expectation: form.salary_expectation.trim(),
        career_path_completed: true,
      },
      ikigai: {
        ...(originalProfile?.ikigai ?? {}),
        what_i_love: form.what_i_love.trim(),
        what_i_am_good_at: form.what_i_am_good_at.trim(),
        what_world_needs: form.what_world_needs.trim(),
        what_can_be_paid_for: form.what_can_be_paid_for.trim(),
        preferred_environment: form.preferred_environment.trim(),
        reflection_note: "Persönliche Reflexionssignale, keine Diagnose und kein objektiver Eignungstest.",
      },
      likert_assessments: [
        ...(originalProfile?.likert_assessments ?? []).filter((item) => !Object.prototype.hasOwnProperty.call(signals, item.dimension ?? "")),
        ...Object.entries(signals).map(([dimension, value]) => ({ dimension, value, interpretation: "Persönliche Präferenz, keine psychologische Diagnose." })),
      ],
      change_note: "Geführter Karrierepfad mit Ikigai-Reflexion abgeschlossen",
    };
    try {
      await apiRequest("/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }, { timeoutMs: 20_000, errorMessage: "Dein Karrierepfad konnte nicht gespeichert werden." });
      setMessage("Dein Karrierepfad wurde lokal gespeichert. Als Nächstes kannst du deinen KI-Anbieter auswählen.");
      router.push("/ki-onboarding");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Speichern fehlgeschlagen. Deine Eingaben bleiben auf dieser Seite erhalten.");
      setSaving(false);
    }
  }

  return <main className="profile-page career-path-page">
    <Link href="/" className="back-link"><ArrowLeft size={16}/> Zurück zum Dashboard</Link>
    <div className="career-path-hero">
      <div className="career-path-hero-copy">
        <span className="eyebrow">DEIN PERSÖNLICHER KARRIEREPFAD</span>
        <h1>Finde heraus, was wirklich zu dir passt.</h1>
        <p>In fünf überschaubaren Schritten entsteht ein Profil aus Erfahrung, Interessen, Werten und realistischen beruflichen Rahmenbedingungen. Du kannst jede Angabe später ändern.</p>
      </div>
      <div className="career-path-ornament" aria-hidden="true"><Sparkles size={27}/><span>Dein Weg</span></div>
    </div>

    <section className="career-step-shell" aria-labelledby="career-step-title">
      <div className="career-progress-meta"><span>Schritt {step + 1} von {steps.length}</span><span>{Math.round(progress)} %</span></div>
      <div className="career-progress-track" role="progressbar" aria-valuenow={Math.round(progress)} aria-valuemin={0} aria-valuemax={100}><span style={{ width: progress + "%" }}/></div>
      <div className="career-step-heading"><div><span className="eyebrow">{steps[step].eyebrow}</span><h2 id="career-step-title">{steps[step].title}</h2><p>{steps[step].description}</p></div><span className="career-step-index">0{step + 1}</span></div>

      {loading ? <div className="career-loading"><LoaderCircle className="spin" size={20}/> Dein vorhandenes Profil wird geladen …</div> : <>
        {step === 0 && <div className="career-form-grid">
          <label>Wie dürfen wir dich nennen?<input value={form.full_name} onChange={(e) => update("full_name", e.target.value)} placeholder="Dein Name (optional)"/></label>
          <label className="career-field-wide">Erzähl kurz von deinem beruflichen Weg<textarea rows={4} value={form.professional_summary} onChange={(e) => update("professional_summary", e.target.value)} placeholder="Welche Rollen, Erfahrungen oder Projekte haben dich geprägt? Was kannst du besonders gut?"/></label>
          <label>Berufserfahrung <span className="field-hint">Eine Station pro Zeile · Rolle, Arbeitgeber und Zeitraum</span><textarea rows={4} value={form.work_history} onChange={(e) => update("work_history", e.target.value)} placeholder={"z. B. Projektleitung, Beispiel AG, 2021–2024\nKundenberatung, Muster GmbH, 2018–2021"}/></label>
          <label>Ausbildung und Weiterbildungen <span className="field-hint">Eine Angabe pro Zeile</span><textarea rows={4} value={form.education} onChange={(e) => update("education", e.target.value)} placeholder="Abschlüsse, Zertifikate oder relevante Weiterbildungen"/></label>
          <label>Deine Fähigkeiten <span className="field-hint">Mit Komma trennen</span><textarea rows={3} value={form.skills} onChange={(e) => update("skills", e.target.value)} placeholder="z. B. Projektmanagement, Beratung, Analyse"/></label>
          <label>Sprachen <span className="field-hint">Mit Komma trennen</span><input value={form.languages} onChange={(e) => update("languages", e.target.value)} placeholder="Deutsch, Englisch, Französisch"/></label>
        </div>}

        {step === 1 && <div className="career-reflection">
          <div className="career-prompt-card"><span>REFLEXION 01</span><h3>Was gibt dir Energie?</h3><p>Denke an konkrete Tätigkeiten, nicht nur an Jobtitel. Bei welchen Aufgaben vergisst du die Zeit oder gehst mit einem guten Gefühl nach Hause?</p></div>
          <label>Interessen und Aufgaben, die du gerne machst<textarea rows={5} value={form.interests} onChange={(e) => update("interests", e.target.value)} placeholder="Beschreibe Themen, Tätigkeiten oder Probleme, mit denen du dich gerne beschäftigst."/></label>
          <label>Was möchtest du in deiner nächsten beruflichen Phase mehr oder weniger tun?<textarea rows={4} value={form.what_i_love} onChange={(e) => update("what_i_love", e.target.value)} placeholder="Mehr davon … / Weniger davon …"/></label>
        </div>}

        {step === 2 && <div className="ikigai-grid">
          <article className="ikigai-question ikigai-love"><span>01 · FREUDE</span><h3>Was du liebst</h3><p>Welche Tätigkeiten oder Themen möchtest du gern regelmässig in deinem Alltag haben?</p><textarea rows={4} value={form.what_i_love} onChange={(e) => update("what_i_love", e.target.value)} placeholder="Was macht dir wirklich Freude?"/></article>
          <article className="ikigai-question ikigai-strength"><span>02 · STÄRKEN</span><h3>Worin du gut bist</h3><p>Welche Fähigkeiten setzt du sicher ein? Welche Rückmeldungen oder Erfahrungen belegen das?</p><textarea rows={4} value={form.what_i_am_good_at} onChange={(e) => update("what_i_am_good_at", e.target.value)} placeholder="Stärken, Kompetenzen und konkrete Beispiele …"/></article>
          <article className="ikigai-question ikigai-contribution"><span>03 · BEITRAG</span><h3>Was dir wichtig ist</h3><p>Welche Herausforderungen möchtest du mit deiner Arbeit angehen? Wem oder was soll deine Arbeit nützen?</p><textarea rows={4} value={form.what_world_needs} onChange={(e) => update("what_world_needs", e.target.value)} placeholder="Welche Wirkung oder welchen Beitrag möchtest du leisten?"/></article>
          <article className="ikigai-question ikigai-work"><span>04 · BERUFLICHE TRAGFÄHIGKEIT</span><h3>Wofür du bezahlt werden möchtest</h3><p>Welche deiner Fähigkeiten oder Leistungen möchtest du beruflich anbieten und weiterentwickeln?</p><textarea rows={4} value={form.what_can_be_paid_for} onChange={(e) => update("what_can_be_paid_for", e.target.value)} placeholder="Welche Aufgaben sollen Teil deiner bezahlten Arbeit sein?"/></article>
          <p className="ikigai-note"><CircleHelp size={15}/> Es gibt hier keine richtige Antwort. Ikigai ist eine Reflexionshilfe, kein wissenschaftlicher Persönlichkeitstest und keine Diagnose. Deine Antworten sind persönliche Signale, die du jederzeit ändern kannst.</p>
        </div>}

        {step === 3 && <div className="career-reflection">
          <label>Welche Arbeitswerte sind dir wichtig? <span className="field-hint">Mit Komma trennen</span><textarea rows={3} value={form.values} onChange={(e) => update("values", e.target.value)} placeholder="z. B. Vertrauen, Sinn, Autonomie, Zusammenarbeit, Stabilität"/></label>
          <label>In welchem Umfeld kannst du gut arbeiten?<textarea rows={3} value={form.preferred_environment} onChange={(e) => update("preferred_environment", e.target.value)} placeholder="z. B. klare Ziele, respektvolle Zusammenarbeit, Gestaltungsspielraum …"/></label>
          <div className="career-signal-panel"><div><span className="eyebrow">DEINE PERSÖNLICHEN PRIORITÄTEN</span><h3>Wie wichtig sind dir diese Aspekte?</h3><p>Die Skala hilft bei der späteren Suche. Sie ist keine psychologische Messung.</p></div>
            {([["autonomy","Selbstständigkeit und Gestaltungsspielraum"],["collaboration","Zusammenarbeit im Team"],["learning","Lernen und Entwicklung"],["stability","Planbarkeit und Stabilität"],["impact","Sichtbarer Beitrag und Wirkung"]] as const).map(([key,label])=><label className="career-range" key={key}><span>{label}</span><strong>{signals[key]} / 5</strong><input type="range" min="1" max="5" step="1" value={signals[key]} onChange={(e)=>setSignals(current=>({...current,[key]:Number(e.target.value)}))}/><small><span>Weniger wichtig</span><span>Sehr wichtig</span></small></label>)}
          </div>
        </div>}

        {step === 4 && <div className="career-form-grid">
          <label>Welche Rollen oder Aufgaben möchtest du prüfen? <span className="field-hint">Mit Komma trennen</span><textarea rows={3} value={form.target_roles} onChange={(e) => update("target_roles", e.target.value)} placeholder="Wunschpositionen, alternative Jobtitel oder Aufgaben"/></label>
          <label>Welche Branchen interessieren dich? <span className="field-hint">Mit Komma trennen</span><textarea rows={3} value={form.preferred_industries} onChange={(e) => update("preferred_industries", e.target.value)} placeholder="Auch mehrere Richtungen sind möglich"/></label>
          <label>Bevorzugte Region<input value={form.location} onChange={(e) => update("location", e.target.value)} placeholder="z. B. Zürich und Umgebung"/></label>
          <label>Arbeitsmodell<select value={form.work_model} onChange={(e) => update("work_model", e.target.value)}><option>Offen</option><option>Remote</option><option>Hybrid</option><option>Vor Ort</option></select></label>
          <label>Gewünschtes Pensum<select value={form.employment_percent} onChange={(e) => update("employment_percent", e.target.value)}><option>80–100 %</option><option>60–80 %</option><option>40–60 %</option><option>20–40 %</option><option>Flexibel</option></select></label>
          <label>Gehaltsrahmen (optional)<input value={form.salary_expectation} onChange={(e) => update("salary_expectation", e.target.value)} placeholder="z. B. Jahreslohn oder offen"/></label>
          <div className="career-review-note career-field-wide"><CheckCircle2 size={17}/><div><strong>Du behältst die Kontrolle.</strong><p>Deine Angaben werden lokal gespeichert. Sie werden nicht automatisch an einen KI-Anbieter übertragen. Eine KI-Freigabe erfolgt erst separat und nach deiner Datenschutzprüfung.</p></div></div>
        </div>}
      </>}

      {error && <p className="status-error" role="alert">{error}</p>}
      {message && <p className="status-success" role="status">{message}</p>}
      <div className="career-step-actions">
        <button type="button" className="secondary-button" onClick={() => setStep((current) => Math.max(0, current - 1))} disabled={step === 0 || saving}><ArrowLeft size={15}/> Zurück</button>
        {step < steps.length - 1
          ? <button type="button" className="primary-button" onClick={() => { setError(""); setStep((current) => Math.min(steps.length - 1, current + 1)); }} disabled={loading}><span>Weiter</span><ArrowRight size={15}/></button>
          : <button type="button" className="primary-button" onClick={() => void complete()} disabled={saving || loading}>{saving ? <LoaderCircle className="spin" size={16}/> : <CheckCircle2 size={16}/>} Karrierepfad abschliessen</button>}
      </div>
    </section>
    <p className="career-path-footnote">Du kannst den Karrierepfad jederzeit in deinem Profil weiterentwickeln. Es gibt keine Bewertung und keinen Zeitdruck.</p>
  </main>;
}
