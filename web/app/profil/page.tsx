"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, CheckCircle2, LoaderCircle, Save } from "lucide-react";
import { apiRequest } from "../../lib/api";

export default function ProfilePage() {
  const [form, setForm] = useState({
    full_name: "",
    professional_summary: "",
    skills: "",
    interests: "",
    values: "",
    location: "",
    work_model: "Offen",
    employment_percent: "80–100 %",
    target_roles: "",
    preferred_industries: "",
    exclude_terms: "",
    salary_expectation: "",
    search_language: "Deutsch und Englisch",
  });
  const [status, setStatus] = useState<"loading" | "ready" | "saving" | "saved" | "error">("loading");
  const [message, setMessage] = useState("");

  useEffect(() => {
    apiRequest<{
      full_name?: string | null;
      professional_summary?: string | null;
      skills?: Array<string | { name?: string }>;
      interests?: string[];
      values?: string[];
      preferences?: {
        location?: string;
        work_model?: string;
        employment_percent?: string;
        target_roles?: string[];
        preferred_industries?: string[];
        exclude_terms?: string[];
        salary_expectation?: string;
        search_language?: string;
      };
    } | null>("/profile")
      .then((data) => {
        if (data) setForm({
          full_name: data.full_name ?? "",
          professional_summary: data.professional_summary ?? "",
          skills: (data.skills ?? []).map((item) => typeof item === "string" ? item : item.name ?? "").join(", "),
          interests: (data.interests ?? []).join(", "),
          values: (data.values ?? []).join(", "),
          location: data.preferences?.location ?? "",
          work_model: data.preferences?.work_model ?? "Offen",
          employment_percent: data.preferences?.employment_percent ?? "80–100 %",
          target_roles: (data.preferences?.target_roles ?? []).join(", "),
          preferred_industries: (data.preferences?.preferred_industries ?? []).join(", "),
          exclude_terms: (data.preferences?.exclude_terms ?? []).join(", "),
          salary_expectation: data.preferences?.salary_expectation ?? "",
          search_language: data.preferences?.search_language ?? "Deutsch und Englisch",
        });
        setStatus("ready");
      })
      .catch((error: unknown) => {
        setStatus("error");
        setMessage(error instanceof Error ? error.message : "Profil konnte nicht geladen werden.");
      });
  }, []);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setStatus("saving");
    setMessage("");
    const payload = {
      full_name: form.full_name || null,
      professional_summary: form.professional_summary || null,
      skills: form.skills.split(",").map((v) => v.trim()).filter(Boolean),
      interests: form.interests.split(",").map((v) => v.trim()).filter(Boolean),
      values: form.values.split(",").map((v) => v.trim()).filter(Boolean),
      preferences: {
        location: form.location,
        work_model: form.work_model,
        employment_percent: form.employment_percent,
        target_roles: form.target_roles.split(",").map((v) => v.trim()).filter(Boolean),
        preferred_industries: form.preferred_industries.split(",").map((v) => v.trim()).filter(Boolean),
        exclude_terms: form.exclude_terms.split(",").map((v) => v.trim()).filter(Boolean),
        salary_expectation: form.salary_expectation,
        search_language: form.search_language,
      },
      change_note: "Karriereprofil über die Benutzeroberfläche aktualisiert",
    };
    try {
      await apiRequest("/profile", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      }, { errorMessage: "Speichern fehlgeschlagen." });
      setStatus("saved");
      setMessage("Dein Profil wurde lokal gespeichert.");
    } catch (error) {
      setStatus("error");
      setMessage(error instanceof Error ? error.message : "Speichern nicht möglich.");
    }
  }

  return (
    <main className="profile-page">
      <Link href="/" className="back-link"><ArrowLeft size={16} /> Zurück zum Dashboard</Link>
      <div className="profile-intro"><span className="eyebrow">DEIN FUNDAMENT</span><h1>Dein Karriereprofil</h1><p>Wir beginnen mit den wichtigsten Informationen. Du kannst dein Profil jederzeit ergänzen und verfeinern.</p></div>
      <form className="profile-form" onSubmit={saveProfile}>
        <section className="form-section"><span className="eyebrow">01 / BERUFLICHER HINTERGRUND</span><h2>Was sollten wir über dich wissen?</h2>
          <label>Dein Name<input value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} placeholder="Vor- und Nachname" /></label>
          <label>Beruflicher Überblick<textarea rows={5} value={form.professional_summary} onChange={(e) => setForm({ ...form, professional_summary: e.target.value })} placeholder="Erzähle kurz von deiner Erfahrung, deinen bisherigen Rollen und dem, was dich auszeichnet." /></label>
          <label>Deine Kompetenzen <span className="field-hint">Mit Komma trennen</span><input value={form.skills} onChange={(e) => setForm({ ...form, skills: e.target.value })} placeholder="z. B. Projektmanagement, Beratung, Kommunikation" /></label>
        </section>
        <section className="form-section"><span className="eyebrow">02 / WAS DIR WICHTIG IST</span><h2>Was gibt dir Energie?</h2>
          <label>Interessen und bevorzugte Aufgaben <span className="field-hint">Mit Komma trennen</span><textarea rows={3} value={form.interests} onChange={(e) => setForm({ ...form, interests: e.target.value })} placeholder="Welche Themen, Aufgaben und Tätigkeiten interessieren dich?" /></label>
          <label>Deine beruflichen Werte <span className="field-hint">Mit Komma trennen</span><input value={form.values} onChange={(e) => setForm({ ...form, values: e.target.value })} placeholder="z. B. Vertrauen, Sinn, Zusammenarbeit, Autonomie" /></label>
        </section>
        <section className="form-section"><span className="eyebrow">03 / DEINE RAHMENBEDINGUNGEN</span><h2>Wie möchtest du arbeiten?</h2>
          <label>Bevorzugter Arbeitsort<input value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} placeholder="z. B. Zürich und Umgebung" /></label>
          <div className="form-columns"><label>Arbeitsmodell<select value={form.work_model} onChange={(e) => setForm({ ...form, work_model: e.target.value })}><option>Offen</option><option>Remote</option><option>Hybrid</option><option>Vor Ort</option></select></label><label>Gewünschtes Pensum<select value={form.employment_percent} onChange={(e) => setForm({ ...form, employment_percent: e.target.value })}><option>80–100 %</option><option>60–80 %</option><option>40–60 %</option><option>20–40 %</option><option>Flexibel</option></select></label></div>
        </section>
        <section className="form-section"><span className="eyebrow">04 / DEINE SUCHRICHTUNG</span><h2>Wonach sollen wir Ausschau halten?</h2>
          <label>Wunschpositionen und alternative Jobtitel <span className="field-hint">Mit Komma trennen</span><input value={form.target_roles} onChange={(e) => setForm({ ...form, target_roles: e.target.value })} placeholder="z. B. Projektleitung, Operations, Kundenberatung" /></label>
          <label>Bevorzugte Branchen <span className="field-hint">Mit Komma trennen</span><input value={form.preferred_industries} onChange={(e) => setForm({ ...form, preferred_industries: e.target.value })} placeholder="z. B. Bildung, Gesundheit, öffentliche Verwaltung" /></label>
          <label>Begriffe oder Tätigkeiten, die wir ausschliessen sollen <span className="field-hint">Mit Komma trennen</span><input value={form.exclude_terms} onChange={(e) => setForm({ ...form, exclude_terms: e.target.value })} placeholder="z. B. Kaltakquise, Schichtarbeit" /></label>
          <div className="form-columns"><label>Gehaltsvorstellung<input value={form.salary_expectation} onChange={(e) => setForm({ ...form, salary_expectation: e.target.value })} placeholder="Optional" /></label><label>Suchsprachen<select value={form.search_language} onChange={(e) => setForm({ ...form, search_language: e.target.value })}><option>Deutsch und Englisch</option><option>Deutsch</option><option>Englisch</option><option>Französisch und Deutsch</option><option>Mehrsprachig / offen</option></select></label></div>
        </section>
        <div className="form-footer"><p>{message && <span className={status === "error" ? "status-error" : "status-success"}>{status === "saved" && <CheckCircle2 size={15} />} {message}</span>}</p><button className="primary-button" type="submit" disabled={status === "loading" || status === "saving"}>{status === "saving" ? <LoaderCircle size={16} className="spin" /> : <Save size={16} />} Profil lokal speichern</button></div>
      </form>
    </main>
  );
}
