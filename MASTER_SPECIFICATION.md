# MASTER SPECIFICATION — AI Career Management & Job Application Dashboard

**Status:** verbindliche Produktgrundlage · **Betrieb:** lokal auf macOS · **UI:** ausschließlich Deutsch

## 1. Produktziel
Eine lokale, leicht bedienbare Karriere- und Bewerbungszentrale für eine nichttechnische Nutzerin. Das System entdeckt passende Stellen und Arbeitgeber, bewertet die Passung nachvollziehbar, verwaltet Bewerbungen und erstellt wahrheitsgetreue, stellenbezogene CV-Versionen. Es ist von Motionsites hinsichtlich Klarheit und hochwertiger visueller Ruhe inspiriert, kopiert aber weder Marke noch Gestaltung.

## 2. Nicht verhandelbare Leitlinien
- Local-first: Datenbank, Dokumente und Anwendung laufen lokal auf dem Mac. Externe KI-Aufrufe nur nach transparenter Konfiguration und Zustimmung.
- UI-Sprache Deutsch. Quelldokumente und Stellenanzeigen dürfen Deutsch oder Englisch sein. Sprache automatisch erkennen; in der Originalsprache analysieren. CV-Ausgabe standardmäßig in der Sprache des Original-CV, sofern die Nutzerin nichts anderes auswählt.
- Anbieter-Abstraktion für OpenAI GPT, Anthropic Claude und Google Gemini. Modelle und Anbieter austauschbar; Verfügbarkeit zur Laufzeit prüfen.
- Keine erfundenen Stellen, Firmenfakten, Fähigkeiten, Erfolge, Abschlüsse oder Beschäftigungszeiten.
- Keine automatische Bewerbung, E-Mail oder externe Änderung ohne ausdrückliche Freigabe.
- Keine Umgehung von CAPTCHA, Login, Bot-Schutz, Rate Limits oder anderen Zugriffsbeschränkungen.
- Keine diskriminierende Bewertung anhand geschützter Merkmale.
- Alle Scores, Lernanpassungen und KI-Änderungen begründen, versionieren und rückgängig machen können.

## 3. Hauptnavigation und UX
Linke Navigation: Dashboard, Stellenrecherche, Meine Stellen (Speichern, Im Rennen, Zu kontaktieren, Angebote, Archiviert), Unternehmen entdecken, Dokumente & Lebensläufe, Einstellungen. Eine separate Aufgabenansicht bündelt fällige und kommende Follow-ups. Vorstellungsgesprächsmanagement ist vorerst zurückgestellt. Zähler für neue Recherchetreffer, gespeicherte Stellen, aktive Bewerbungen, fällige Follow-ups und Angebote.
Arbeitsbereich: Profil, Suche, Job- und Firmenlisten, Bewerbungsprozess. Detailbereich: Quelle, Original-Link, Fakten, Fit-Erklärung, Bewertung, Notizen und Aktionen.
Dashboard: neue Stellen, interessante Firmen, aktive Bewerbungen, fällige Follow-ups, Interviews, letzter Suchlauf und eingeschränkte Quellen.
Design: ruhig, modern, hochwertig, gut lesbar, responsive, zugänglich, subtile Animationen, klare leere Zustände und verständliche Fehlermeldungen.

## 4. Ikigai-gestütztes Profil
Adaptives, dialogorientiertes Onboarding statt eines überladenen Formulars. Erfassen:
- Berufserfahrung, Rollen, Branchen, Ausbildung, Skills, Sprachen, Zertifikate, Führung, Erfolge und übertragbare Kompetenzen.
- Interessen, Motivation, bevorzugte und zu vermeidende Aufgaben, Stärken, Energiequellen und Probleme, die gelöst werden möchten.
- Werte, Kulturpräferenzen, Führungsstil, Teamstruktur, Autonomie und Entwicklung.
- Praktisches: Standort, Pendelradius, Remote/Hybrid/Vor-Ort, Pensum, Gehaltsrahmen, Starttermin, Vertragsart und Reisebereitschaft.
Profil ist editierbar und versioniert. Das System erzeugt daraus ein Suchprofil und einen Master-Suchprompt. Nutzerin prüft und genehmigt Änderungen. Keine Erhebung geschützter Merkmale zur Auswahl.

## 5. Prompt- und Suchgenerator
Erzeuge einen Master-Prompt und angepasste Suchanweisungen für LinkedIn, Indeed, jobs.ch, JobScout24, Unternehmens-Karriereseiten und weitere konfigurierte Quellen. Berücksichtige deren reale Filtermöglichkeiten. Suchbegriffe, Synonyme, alternative Titel, Branchen, Orte, Pensum, Arbeitsmodell, Skills und Ausschlüsse. Prompts anzeigen, bearbeiten, versionieren, kopieren, neu generieren und mit manueller Suche/Import verbinden.

## 6. Job Discovery
Quellen: öffentliche Job-APIs, RSS, ATS-/Karriereseiten, öffentliche Suchindizes und ausdrücklich autorisierte Integrationen. Pro Job speichern: Titel, Firma, Ort, Pensum, Arbeitsmodell, Beschreibung, Aufgaben, Anforderungen, Qualifikationen, publiziertes Gehalt, Publikationsdatum, Original-URL, Quelle, entdeckt/zuletzt geprüft und Verifikationsstatus.
Status: Verifiziert, Teilweise verifiziert, Unverifiziert, Nicht verfügbar, Duplikat, Abgelaufen. Dubletten anhand stabiler Kennung sowie Firma/Titel/Ort/URL/Beschreibung erkennen. Bereits bekannte Jobs nicht erneut als neu zeigen; Änderungen nachvollziehbar protokollieren. Tatsächliche Ausschreibung, vermuteter Personalbedarf und Initiativbewerbungs-Potenzial klar unterscheiden.

## 7. Company Discovery
Unabhängig von offenen Jobs Arbeitgeber finden. Branche, Geschäftsmodell, Produkte/Dienstleistungen, Grösse, Standorte, relevante Abteilungen, Karriereseite, belegte offene Stellen und mögliches Initiativbewerbungs-Potenzial erfassen. Firmenkultur und Werte nur als Fakten darstellen, wenn belastbare Quellen existieren. Firma darf ohne Job existieren; eine Firma kann viele Jobs haben.

## 8. Website Access Intelligence
Zugriffsstatus: Zugänglich, Teilweise zugänglich, Login erforderlich, CAPTCHA erforderlich, Rate-Limit, Bot-Schutz, Nicht verfügbar, Manuelle Aktion erforderlich. Pro Versuch Quelle, URL, Zeit, Methode, Status, Fehler, Datenumfang und Alternative protokollieren.
Bei Einschränkung: nicht umgehen. Quelle markieren, zulässige Alternativen prüfen, manuellen Suchprompt erzeugen, Seite öffnen und manuelle Übernahme via URL, Text oder Nutzereingabe ermöglichen. Dashboard zeigt Erfolgsquote, eingeschränkte Quellen, manuelle Importe, Jobs je Quelle und Duplikate.

## 9. Bewertung und transparentes Lernen
Job-Fit und Firmen-Fit separat auf einer Skala 1–10; persönliche Bewertung separat 1–5. Kriterien: Skills, Erfahrung, übertragbare Fähigkeiten, Interessen, Karriereziele, Arbeitsumfeld, belegte Kulturinformationen, praktische Rahmenbedingungen und Entwicklungspotenzial. Erkläre Stärken, Lücken, Risiken und offene Fragen. Nutzerfeedback darf Suchgewichtungen beeinflussen, aber nicht stillschweigend das Profil verändern. Keine Überanpassung nach einer einzelnen Bewertung. Änderungen begründen, versionieren und rückgängig machen.

## 10. Bewerbungsmanagement und Follow-up-System

### 10.1 Trennung von Recherche-Output und persönlicher Stellenverwaltung
- Gefundene Stellen verbleiben zunächst ausschliesslich im Recherche-Output. Sie gehören noch keiner persönlichen Stellenkategorie an.
- Erst ein ausdrücklicher manueller Klick auf **„Speichern“** übernimmt einen Treffer in die persönliche Stellenverwaltung und weist ihm die Kategorie **„Speichern“** zu.
- Nicht gespeicherte Recherchetreffer werden nicht automatisch in die persönliche Verwaltung übernommen. KI-Score, Import, Aktualisierung oder andere Automatik dürfen diese Übernahme niemals auslösen.

### 10.2 Die vier aktiven Kategorien und das Archiv
Jede persönlich übernommene Stelle hat genau einen Hauptstatus:
1. **Speichern:** persönliche Merkliste für bewusst übernommene Stellen, auf die noch keine Bewerbung eingereicht wurde. Von hier aus kann der Nutzer Details bearbeiten und den Status manuell ändern.
2. **Im Rennen:** Bewerbung wurde tatsächlich eingereicht und der Bewerbungsprozess ist noch aktiv. Der Wechsel hierher erfolgt durch eine manuelle Nutzeraktion bzw. eine ausdrücklich bestätigte Aktion „Bewerbung eingereicht“.
3. **Zu kontaktieren:** Follow-up ist fällig. Der Wechsel erfolgt automatisch eine Kalenderwoche nach Eintritt in „Im Rennen“, gerechnet ab dem letzten bestätigten Bewerbungs-/Follow-up-Ereignis.
4. **Angebote:** konkretes Vertragsangebot oder vergleichbares konkretes Angebot erhalten. Der Wechsel erfolgt ausschliesslich manuell durch den Nutzer. Positives Feedback oder eine Gesprächseinladung genügt nicht.
5. **Archiviert:** abgeschlossene Stellen. Ausschliesslich der Nutzer darf eine Stelle archivieren. Absagen, Rückzug, Stellenlöschung oder Ablauf einer Anzeige führen niemals automatisch zur Archivierung. Archivierte Einträge, Notizen, Dokumente, Bewertungen und Historie bleiben erhalten.

### 10.3 Follow-up-Fristen und Aufgaben
- Nach bestätigter Bewerbung beginnt eine Frist von sieben Kalendertagen. Danach wechselt die Stelle automatisch von „Im Rennen“ zu „Zu kontaktieren“ und erhält eine offene Follow-up-Aufgabe.
- Wochenenden und Feiertage zählen mit. Die Berechnung erfolgt anhand der lokalen Zeitzone.
- Beim Abhaken eines Follow-ups dokumentiert der Nutzer die Kontaktaufnahme. Die Stelle wechselt zurück zu „Im Rennen“; ein nächstes Fälligkeitsdatum wird **nicht automatisch** berechnet. Der Nutzer muss das nächste Follow-up-Datum manuell festlegen. Ohne manuell gesetztes Datum wird keine weitere automatische Follow-up-Aufgabe erzeugt.
- Wird ein manuelles nächstes Follow-up-Datum gesetzt, wird daraus eine Aufgabe mit diesem Fälligkeitsdatum erstellt. Die Aufgabe wird bei Fälligkeit sichtbar; sie löst keine automatische Kontaktaufnahme aus.
- Pro Bewerbung darf höchstens eine offene Follow-up-Aufgabe bestehen. Überfällige Aufgaben bleiben sichtbar, bis sie erledigt, manuell verschoben oder durch eine manuelle Statusänderung gegenstandslos werden.
- Bei manuellem Wechsel zu „Angebote“ oder „Archiviert“ werden offene Follow-up-Aufgaben beendet bzw. als nicht mehr aktiv markiert; ihre Historie bleibt erhalten.
- Eine Absage darf als Ereignis/Notiz protokolliert werden, ändert den Status aber nicht automatisch. Nur der Nutzer kann anschliessend archivieren oder einen anderen Status wählen.

### 10.4 Aufgabenübersicht und Historie
- Eine separate Ansicht **„Meine Aufgaben“** bündelt Follow-ups nach „Überfällig“, „Heute“ und „Demnächst“. Sie ist keine zusätzliche Stellenkategorie.
- Jede Stelle zeigt Status, Bewerbungsdatum, letztes bestätigtes Follow-up, nächstes manuell gesetztes Fälligkeitsdatum, Kontaktinformationen und Notizen.
- Statuswechsel, Bewerbungseinreichung, Follow-up-Erledigung, manuelle Terminsetzung und Archivierung werden mit Zeitstempel und Ereignisdetails lokal historisiert.
- Statusänderungen sind jederzeit manuell möglich. Manuelle Änderungen überschreiben keine Historie.
- KI darf Informationen zusammenfassen oder Vorschläge machen, aber niemals Bewerbungen einreichen, Kontakte aufnehmen, Status eigenmächtig auf „Angebote“ setzen oder Stellen archivieren.
- Interview-Terminverwaltung und Interviewmanagement sind vorerst ausdrücklich zurückgestellt.

### 10.5 Angebotsverwaltung
- Angebote bleiben in „Angebote“, bis der Nutzer sie manuell archiviert.
- Annahme oder Ablehnung eines Angebots führt nicht automatisch zur Archivierung.
- Optionale lokal gespeicherte Angebotsfelder: Gehalt, Pensum, Vertragsbeginn, Vertragsart, Entscheidungsfrist und Notizen.

## 11. CV-Optimierung — „OPTIMIZE MY CV“
Eingaben: Original-CV (PDF/DOCX), gespeicherter Job oder URL/eingefügter Text, optionale Zusatzdokumente. Original bleibt unverändert.
KI-Expertengremium mit Perspektiven: Senior Recruiter, Team Lead, Hiring Manager, Medienpsychologie, Kommunikationspsychologie, Persönlichkeitspsychologie, Sozialpsychologie, Arbeits-/Organisationspsychologie sowie öffentlich bekannte Kommunikationsprinzipien von Dale Carnegie und Leil Lowndes. Dies sind simulierte fachliche Perspektiven, keine tatsächliche Beteiligung der genannten Personen.
Ablauf: Dokument extrahieren, Sprache erkennen, Stellenanforderungen strukturieren, CV analysieren, übertragbare Kompetenzen ermitteln, Perspektiven getrennt bewerten, Widersprüche abgleichen, Strategie begründen, CV erzeugen und Qualitätsprüfung durchführen.
Ausgabe: ATS-freundlicher DOCX, standardmässig in CV-Originalsprache, plus Änderungsbericht mit Originalformulierung, neuer Formulierung, Grund, Perspektive und Stellenanforderung. Fehlende Anforderungen, unbekannte Fakten, Empfehlungen für Anschreiben/Interview und Rückfragen separat ausweisen. Keine Übertreibung und keine erfundenen Erfolge. Versionen vergleichen und exportieren.

## 12. KI-Provider-Architektur
Gemeinsame Schnittstelle für OpenAI, Anthropic und Gemini. Pro Anbieter API-Key, Modell, Aktivierung, Aufgabenpräferenz, Verbindungstest und Fallback konfigurierbar. Rollen können je nach Aufgabe einem Anbieter zugewiesen werden; keine feste Modellbindung. Wichtige Analysen können mehrere Anbieter vergleichen und Abweichungen zeigen. Token-/Kostenverbrauch soweit verfügbar protokollieren, vor kostspieligen Multi-Modell-Läufen warnen und sparsame Defaults verwenden. API-Schlüssel sicher lokal speichern und nie committen.

## 13. Agenten und Orchestrierung
Rollen: Career Profile, Job Research, Company Research, Search Prompt, Website Access, Job Evaluation, Learning, CV Expert Committee, Application Management, Quality Control. Zentraler Orchestrator koordiniert Aufgaben. Agenten erhalten klar definierte Eingaben, Ausgabeschemas und Qualitätskriterien. Keine unkontrollierten Datenbankmutationen, Dokumentüberschreibungen, Profiländerungen oder externen Aktionen. Kritische Änderungen benötigen Validierung und Freigabe.

## 14. Datenmodell
Kernentitäten: UserProfile, ProfileVersion, Skill, Preference, SearchProfile, SearchPrompt, ResearchSource, ResearchRun, AccessLog, Company, Job, JobRating, CompanyRating, Application, ApplicationEvent, FollowUp, Document, DocumentVersion, CVAnalysis, CVChange, AIProvider, AIUsage, Feedback, LearningAdjustment.
Beziehungen: Company 1:n Job; Application referenziert eine konkrete Job-Ausschreibung. Firmen können ohne Job existieren.

## 15. Einstellungen und Datenschutz
- **KI-Datenschutz ohne Ausnahme:** Keine identifizierenden persönlichen Daten (Name, Privatadresse, Telefonnummer, persönliche E-Mail, Geburtsdatum, amtliche Kennungen, Bankdaten oder weitere direkt/indirekt identifizierende Angaben) dürfen an externe KI-Anbieter gesendet werden. Vor jedem KI-Aufruf müssen diese lokal erkannt und durch stabile Platzhalter ersetzt werden. Nicht automatisch erkennbare persönliche Angaben müssen lokal markierbar sein. Die KI sieht ausschliesslich die bereinigte Fassung. Echte Werte bleiben lokal und werden nur nach Rückkehr der KI-Ausgabe lokal wieder eingesetzt, wenn die Nutzerin das ausdrücklich auslöst. Bei Unsicherheit, fehlender Prüfung oder verbleibenden Treffern wird die Übertragung blockiert.
- Persönliche Daten in der Oberfläche deutlich markieren und Platzhalter wie `[MEINE_ADRESSE]`, `[MEINE_TELEFONNUMMER]` und `[MEINE_E-MAIL]` anbieten, die die Nutzerin selbst ausfüllt.
- Lokale Datenverarbeitung und externe Übermittlung strikt trennen. Datenschutzprüfung erfolgt vor jeder Provider-Adapter-Grenze, nicht erst im UI.
- Netzwerkdienste standardmässig nur auf `127.0.0.1`; nie im LAN veröffentlichen. Andere Geräte im gleichen WLAN dürfen die App nicht erreichen.
- API-Authentifizierung gegen lokale fremde Prozesse ergänzen; Loopback-Bindung und CORS allein gelten nicht als vollständiger Schutz.

## 15. Einstellungen und Datenschutz
Allgemein, Provider, Suchquellen, Suchintervall, Standort-/Profilfilter, Score-Gewichte, Lernanpassungen, Erinnerungen, Export, Löschung und Backup. Datenexport und vollständige Löschmöglichkeit. Externe Übermittlung persönlicher CV-Daten transparent machen und Zustimmung einholen. Keine Schlüssel oder personenbezogenen Dokumente im Repository.

## 16. Technische Zielarchitektur
Bevorzugt: Next.js + React + TypeScript, Tailwind + shadcn/ui; Python FastAPI; SQLite; SQLAlchemy/Alembic; Playwright nur für zulässige öffentliche/autorisierten Zugriff; PDF-/DOCX-Extraktion und python-docx für DOCX-Ausgabe. Lokaler Start auf macOS mit dokumentierten Befehlen, optional Docker. Architektur darf nach technischer Prüfung angepasst werden; Gründe dokumentieren. Modular, testbar und wartbar.

## 17. Qualität und Resilienz
Tests für Datenbank, Provider, Dokumentextraktion, Deduplizierung, Scoring, DOCX, Fallbacks und Statusänderungen. Quellen, Zeitstempel und Unsicherheit sichtbar machen. Fehler nicht verschlucken. Provider- oder Quellen-Ausfall darf manuelle Workflows nicht blockieren. Backups und Export.

## 18. Entwicklungsphasen
1. Fundament: Repo, Architektur, lokaler Start, Datenbank, UI-Grundgerüst, Dokumentation.
2. Profil und Onboarding.
3. Suchprofil und Promptgenerator.
4. Jobs/Firmen-Recherche, Dedupe, Verifikation, Access Intelligence, manueller Import.
5. Scoring und Lernen.
6. Bewerbungsmanagement und Follow-ups.
7. CV-Optimierung und DOCX.
8. Multi-Provider-Orchestrierung.
9. Qualität, Sicherheit, Backup und Produktreife.
Jede Phase erhält Tests und Dokumentation. Kein Fortschritt durch blosses Mocking.

## 19. Definition of Done
Ein Feature gilt erst als fertig, wenn UI (falls erforderlich), Backend, Persistenz, Validierung, Fehlerfälle, Tests, Dokumentation und Integration funktionieren. Keine bekannten kritischen Sicherheitsprobleme. Mockdaten immer deutlich als Demo markieren. Änderungen an dieser Spezifikation begründen und dokumentieren.


## 15. Zentrale Master-Wissensbasis und Bewerbungs-Kontext
- Das Karriereprofil, Ikigai-Perspektiven, gespeicherte Likert-Bewertungen, Nutzerfeedback und freigegebene berufliche Quelldokumente bilden gemeinsam das Master-Wissen.
- Arbeitszeugnisse, CVs, Zertifikate, Projektbelege und eigene Notizen können lokal als Wissensquellen importiert werden. Unterstützte Dokumentformate: PDF, DOCX und TXT; gescannte PDFs benötigen eine lokale OCR-Vorstufe.
- Originaldateien und Originaltexte bleiben lokal. CareerOS erzeugt eine getrennte KI-Fassung, markiert erkannte persönliche Angaben gelb und ersetzt sie durch Platzhalter. Jede Quelle muss manuell geprüft und explizit freigegeben werden, bevor sie in einen KI-Kontext gelangt.
- Berufliche Arbeitgeber, Jobtitel, Stationen, Verantwortlichkeiten, Erfolge und freigegebene berufliche Links (z. B. LinkedIn-Profil) bleiben erhalten, sofern sie nicht ausdrücklich als privat markiert werden.
- Jede künftige Stellenbewertung, CV-Optimierung, Anschreiben- und Interviewvorbereitung muss den gemeinsamen Master-Kontext über `build_master_context` beziehen. Der Kontext enthält nur aktive und manuell freigegebene Quellen, das bereinigte Karriereprofil, aktive Gremiumsrollen und aktive Master-Regeln.
- Das simulierte Expertengremium und seine Rollen/Anweisungen sowie die verborgenen Master-Regeln sind in den Einstellungen editierbar. Standardrollen umfassen Recruiting, Hiring Management, Teamleitung, Arbeits-/Organisationspsychologie, Kommunikation, Karrierestrategie und Qualitätssicherung.
- Die vier Ikigai-Perspektiven und Likert-Bewertungen sind verbindliche Signale für Motivation und Präferenzen. Sie ergänzen Fakten, ersetzen aber keine Belege und dürfen das Profil nicht stillschweigend verändern.
- Keine KI-Anfrage darf Originaldokumente, unfreigegebene Quellen oder private Identifikationsdaten enthalten. Der gemeinsame Kontextvertrag ist vor jeder Provider-Integration verpflichtend zu verwenden.

- Die grundsätzliche Freigabe zur Nutzung eines verbundenen KI-Anbieters bleibt bestehen, bis der Nutzer sie manuell entkoppelt oder widerruft. Sie läuft nicht automatisch ab. Provider-Verbindung, gespeicherte Freigabe und Auslösung eines einzelnen KI-Auftrags sind getrennte Dinge. Jede kostenpflichtige oder externe KI-Aktion muss weiterhin bewusst vom Nutzer gestartet werden. Die Datenschutzprüfung, lokale PII-Redaktion und Sperre bei Unsicherheit laufen vor jeder einzelnen Übertragung erneut. Eine dauerhafte Freigabe hebt diese Schutzmassnahmen niemals auf. Änderungen an den zu übertragenden Inhalten erfordern weiterhin eine erneute Vorschau und Bestätigung für diesen konkreten Auftrag.


## Dashboard und zwei Betriebsarten (Entscheid vom 24.12.2026)
- Das Dashboard besteht aus Ikigai mit kopierbaren Suchbegriffen, Life Ticker, KI-Chat, Master-Prompt und Zahnradmenü. Diese Aufteilung ersetzt die linke Hauptnavigation aus Abschnitt 3.
- Der Life Ticker zeigt vier Kategorien: Interessiert, Im Rennen, Kontakt und Archiv. Die gespeicherten Statuswerte bleiben unverändert; bestehende «Angebote» bleiben in der Detailansicht erhalten.
- **Version A (lokal):** Claude läuft über das installierte Claude Code mit der eigenen Abo-Anmeldung. Kein API-Schlüssel; bei jeder anderen Anmeldeart wird nichts gesendet. Nur für die persönliche Nutzung.
- **Version B (Claude):** Dasselbe Dashboard als privates Claude-Artefakt. Die Daten liegen online bei Claude. Kein automatischer Abgleich; eine bereinigte Kopie überträgt der Nutzer selbst.
- Master-Regeln gelten in jedem Chat. Die Profil-Kurzfassung geht nur in der zuvor geprüften Fassung mit.
- Treffer der Websuche sind unverifiziert und erhalten erst durch eine Nutzeraktion eine Kategorie.
