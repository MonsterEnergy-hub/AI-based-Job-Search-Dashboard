"""Bearbeitbare Master-Prompts, die CareerOS bei Stellensuche und Lebenslauf tatsächlich verwendet.

Ausgabeformat, Belegpflicht und Datenschutz stehen fest im Code und lassen sich hier nicht abschalten.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.search_prompt import SearchPrompt

MAX_PROMPT_CHARS = 6_000

DEFAULT_PROMPTS = {
    "search": """Finde aktuell offene Stellen, die wirklich zu mir passen.

1. Zeig mir kein Inserat nochmals, das ich schon bekommen habe, auch nicht von einem anderen Portal. Andere Stellen derselben Firma und gleiche Titel anderswo sind neu.
2. Rankings zuerst: Suche zu meiner Branche oder meinem Interesse offizielle, öffentliche Rankings oder Verzeichnisse (Behörden, Verbände, anerkannte Arbeitgeberrankings). Prüfe die eigenen Karriereseiten der passenden Firmen daraus. Nenne im Hinweis das Ranking mit Jahr. Findest du keines, sag es und erfinde keines.
3. Bewerbersysteme systematisch: Suche gezielt auf Workday (myworkdayjobs.com), SuccessFactors, SmartRecruiters, Greenhouse, Lever, Ashby, Personio, Recruitee, Teamtailor und Workable.
4. Suche auch auf Jobplattformen (LinkedIn, Indeed, jobs.ch, JobScout24).
5. Setze den Schwerpunkt, den fokus nennt. Bereits bekannte Rankings und Arbeitgeber musst du nicht neu suchen.
6. Leite die Suchbegriffe aus meinem Ikigai ab, also aus Aufgaben, Stärken und Wirkung, nicht nur aus Titeln. Nutze auf LinkedIn und anderen Jobplattformen auch verwandte Jobtitel, Synonyme, englische Varianten und angrenzende Branchen.
7. Bevorzuge das Originalinserat beim Arbeitgeber.
8. Gewichte Ikigai, Kompetenzen, Region und Pensum. Meine Bewertungen von 1 bis 5 zeigen, was mir gefällt; eine tiefe Note schliesst weder die Firma noch den Jobtitel aus.
9. Bewerte streng: 9 bis 10 nur bei klarer Übereinstimmung, 1 bis 3, wenn Wesentliches fehlt.""",
    "cv": """Passe meinen Lebenslauf an genau diese Stelle an.

1. Lies das Inserat als Teamlead des Fachgebiets: Welche 5 Anforderungen entscheiden?
2. Ordne jede Station danach, wie gut sie diese Anforderungen belegt. Die relevantesten Stationen kommen nach vorne.
3. Baue relevante Stationen aus, mit Aufgaben, Wirkung und Belegen aus Arbeitszeugnissen und Lebenslauf. Kürze weniger relevante auf das Wesentliche. Lass keine Station weg und ändere keine Zeiträume.
4. Lass das Gremium nacheinander prüfen:
   - Senior Recruiter: In 10 Sekunden verständlich? Wichtige Begriffe aus dem Inserat enthalten?
   - Teamlead des Zielthemas: Überzeugen Beispiele und Tiefe fachlich?
   - Kommunikations- und Medienpsychologie: Klar, aktiv, leicht zu überfliegen?
   - Persönlichkeitspsychologie: Klingt es nach mir und passt es zu meinem Ikigai, ohne Etiketten?
   - Arbeits- und Organisationspsychologie: Passen Arbeitsweise und Umfeld zur Stelle?
   - Nach Dale Carnegie: Steht der Nutzen für den Arbeitgeber im Vordergrund, ohne Schmeichelei?
   - Nach Leil Lowndes: Macht der Einstieg neugierig und bietet er Anknüpfungspunkte fürs Gespräch?
5. Widersprechen sich die Rollen, gilt: Wahrheit vor Wirkung, Relevanz vor Vollständigkeit.
6. Fasse in der Einschätzung zusammen, was das Gremium geändert hat und welche Belege noch fehlen.""",
}


def active_prompt(db: Session, kind: str) -> str:
    """Zuletzt gespeicherte Fassung des Nutzers, sonst die Vorlage."""
    saved = db.scalar(select(SearchPrompt).where(SearchPrompt.platform == kind)
                      .order_by(SearchPrompt.version.desc(), SearchPrompt.created_at.desc()).limit(1))
    return (saved.prompt_text if saved else DEFAULT_PROMPTS[kind])[:MAX_PROMPT_CHARS]
