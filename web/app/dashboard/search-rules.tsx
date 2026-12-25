"use client";
import { useEffect, useState } from "react";
import { Search } from "lucide-react";
import { apiRequest } from "../../lib/api";
import { errorText, json } from "./types";

type Range = { score_min: number; score_max: number; rating_min: number; rating_max: number };
const SCALES = [
  { label: "Score der Stelle", hint: "Nur Treffer in diesem Bereich (1 = nein, 10 = sehr gut)", from: "score_min", to: "score_max", top: 10 },
  { label: "Meine Bewertung", hint: "So bewertete Stellen dienen als Vorbild (1 bis 5)", from: "rating_min", to: "rating_max", top: 5 },
] as const;

export default function SearchRules({ onStartSearch }: { onStartSearch: () => void }) {
  const [range, setRange] = useState<Record<keyof Range, string>>({ score_min: "1", score_max: "10", rating_min: "4", rating_max: "5" });
  const [error, setError] = useState("");
  const asText = (value: Range) => ({ score_min: String(value.score_min), score_max: String(value.score_max), rating_min: String(value.rating_min), rating_max: String(value.rating_max) });
  useEffect(() => { apiRequest<Range>("/assistant/search-range").then((value) => setRange(asText(value))).catch(() => undefined); }, []);

  async function start() {
    setError("");
    const value = { score_min: Number(range.score_min), score_max: Number(range.score_max), rating_min: Number(range.rating_min), rating_max: Number(range.rating_max) };
    if (value.score_min > value.score_max || value.rating_min > value.rating_max) { setError("«von» darf nicht grösser sein als «bis»."); return; }
    try {
      await apiRequest("/assistant/search-range", json("PUT", value));
      onStartSearch();
    } catch (reason) { setError(errorText(reason, "Die Bereiche konnten nicht gespeichert werden.")); }
  }

  return <form className="dash-card search-rules" aria-labelledby="rules-title" onSubmit={(event) => { event.preventDefault(); void start(); }}>
    <h2 id="rules-title">Suchregeln</h2>
    {SCALES.map((scale) => <fieldset key={scale.label}>
      <legend>{scale.label}</legend>
      <div className="range-row">
        {[scale.from, scale.to].map((key, index) => <label key={key}>{index ? "bis" : "von"}
          <input type="number" required min={1} max={scale.top} step={1} value={range[key]} aria-label={scale.label + (index ? " bis" : " von")}
            onChange={(event) => setRange({ ...range, [key]: event.target.value })}/></label>)}
      </div>
      <p className="dash-muted">{scale.hint}</p>
    </fieldset>)}
    <button type="submit" className="dash-primary"><Search size={16}/> Suche im Chat starten</button>
    {error && <p className="dash-error" role="alert">{error}</p>}
  </form>;
}
