"use client";
import { useEffect, useState, type ReactNode } from "react";
import { Search } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { errorText, json, type Range } from "./types";

const SCALES = [
  { label: "Score der Stelle", hint: "1 = nein, 10 = sehr gut. Andere Treffer werden eingeklappt.", from: "score_min", to: "score_max", top: 10 },
  { label: "Meine Bewertung", hint: "So bewertete Stellen dienen der Suche als Vorbild.", from: "rating_min", to: "rating_max", top: 5 },
] as const;
const asText = (value: Range) => ({ score_min: String(value.score_min), score_max: String(value.score_max), rating_min: String(value.rating_min), rating_max: String(value.rating_max) });

export default function SearchRules({ range, nextStep, onStart }: { range: Range; nextStep: ReactNode; onStart: (range: Range) => void }) {
  const [draft, setDraft] = useState(asText(range));
  const [error, setError] = useState("");
  useEffect(() => { setDraft(asText(range)); }, [range]);

  async function start() {
    setError("");
    const value = { score_min: Number(draft.score_min), score_max: Number(draft.score_max), rating_min: Number(draft.rating_min), rating_max: Number(draft.rating_max) };
    if (value.score_min > value.score_max || value.rating_min > value.rating_max) { setError("«von» darf nicht grösser sein als «bis»."); return; }
    try {
      await apiRequest("/assistant/search-range", json("PUT", value));
      onStart(value);
    } catch (reason) { setError(errorText(reason, "Die Bereiche konnten nicht gespeichert werden.")); }
  }

  return <form className="dash-card search-rules" aria-label="Suchregeln" onSubmit={(event) => { event.preventDefault(); void start(); }}>
    {SCALES.map((scale) => <fieldset key={scale.label} title={scale.hint}>
      <legend className="sr-only">{scale.label}</legend>
      <div className="range-row"><strong aria-hidden="true">{scale.label}</strong>
        {[scale.from, scale.to].map((key, index) => <label key={key}>{index ? "bis" : "von"}
          <input type="number" required min={1} max={scale.top} step={1} value={draft[key]} aria-label={scale.label + (index ? " bis" : " von")}
            onChange={(event) => setDraft({ ...draft, [key]: event.target.value })}/></label>)}
      </div>
    </fieldset>)}
    <button type="submit" className="dash-primary"><Search size={16}/> Suche im Chat starten</button>
    <p className="next-step" role="status">{nextStep}</p>
    {error && <p className="dash-error" role="alert">{error}</p>}
  </form>;
}
