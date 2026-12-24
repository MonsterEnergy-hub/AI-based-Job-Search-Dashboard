# Development Roadmap

## Dashboard A/B — offen
- [ ] Version A mit echter Claude-Abo-Anmeldung auf macOS und Windows testen (Chat, Websuche)
- [ ] Lebenslauf: Stationen je Zielstelle umordnen, ausbauen und kürzen, inklusive DOCX-Export
- [ ] Lernsignale aus 1–5-Bewertungen auch in den Suchgewichten automatisch vorschlagen

## Aktueller Stand
- Next.js-Oberfläche, FastAPI, SQLite-Konfiguration, versioniertes Karriereprofil sowie Company-/Job-Import-API sind angelegt.
- Profilmaske erfasst beruflichen Überblick, Kompetenzen, Interessen, Werte, Zielrollen und Rahmenbedingungen.
- Promptgenerator erzeugt quellenbezogene Suchaufträge aus dem gespeicherten Profil und versioniert diese.
- Öffentliche ATS-Adapter für Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio und Teamtailor importieren Stellen; Zugriffsergebnisse werden protokolliert.
- KI-Provider-Grundlage für OpenAI, Anthropic und Gemini inklusive lokaler Schlüsselverwaltung ist vorhanden.
- GitHub Actions prüft Backend-Tests, Dependency-Audits und Frontend-Build.
- README und [TESTING.md](TESTING.md) grenzen die aktuelle Preview und ihre manuellen Testfälle voneinander ab.

## Preview 0.1 — dokumentierten Funktionsumfang testbar machen

**Ziel:** Eine technisch begleitete Preview bereitstellen, die genau den in der README aufgeführten Funktionsumfang enthält. Diese Preview ist noch kein fertiges Produkt und kein Installer für nichttechnische Nutzer.

Enthaltener Umfang:
- Karriereprofil lokal speichern und wieder laden
- Suchprompts generieren, versionieren und kopieren
- Unternehmen manuell erfassen und Dubletten vermeiden
- öffentliche Greenhouse-, Lever- und Ashby-Feeds importieren und Zugriffsergebnisse protokollieren
- OpenAI-, Anthropic- und Gemini-Verbindung im lokalen Betriebssystem-Schlüsselbund verwalten und testen

Freigabe-Gate für Preview 0.1:
- [x] Funktionsumfang und bekannte Grenzen in README dokumentiert
- [x] Manuelles Testhandbuch mit reproduzierbaren Testfällen und Fehlerbericht-Vorlage erstellt
- [x] Installationshinweise und tatsächliche Speicherorte der lokalen Daten dokumentiert
- [x] Frontend-Lockfile `web/package-lock.json` einchecken; CI und Startprozess verwenden reproduzierbares `npm ci`
- [x] Python-Abhängigkeiten mit `pip-compile` inklusive Hashes sperren; CI und Startskripte installieren mit `--require-hashes`
- [ ] Automatisierte Frontend-UI-Tests ergänzen; Backend-API- und Sicherheits-Regressionstests decken Profil, Promptgenerator, ATS, Dubletten und Provider ab
- [ ] Manuelle Smoke-Tests auf einem echten macOS-System durchführen und dokumentieren
- [ ] Manuelle Smoke-Tests auf einem echten Windows-System durchführen und dokumentieren
- [ ] Neustart, lokale Persistenz, Internetunterbruch und Schlüsselbund auf beiden Systemen prüfen
- [ ] ZIP-Inhalt vor dem Testversand auf Nutzerdaten, Datenbanken, Schlüssel und lokale Konfiguration prüfen
- [ ] Eine versionierte Preview mit Commit-SHA, bekannten Einschränkungen und Tester-Anleitung veröffentlichen

**Wichtig:** Der aktuelle GitHub-Workflow erzeugt ein Quellcode-ZIP. Es benötigt weiterhin Python 3.11+ und Node.js 20+. Es ist kein selbständiger Installer. Technische Tester können die Preview damit prüfen; für nichttechnische externe Tester braucht es später ein gebündeltes Programm.

## Weg von der Preview zur Endnutzer-Version

1. **Stabilisierung:** Preview 0.1 anhand des README-Umfangs testen, reproduzierbare Abhängigkeiten schaffen und Datenverlust-/Fehlerfälle beheben.
2. **Datensicherheit:** Backup, Wiederherstellung, Export und vollständige Löschung implementieren und testen, bevor persönliche CVs und Bewerbungsdaten produktiv verwendet werden.
3. **Bewerbungsworkflow:** Manuelle Job-Erfassung, Statuspipeline, Ereignishistorie, Kontakte, Notizen, Interviews und Follow-ups ergänzen.
4. **Bewertung und Lernen:** Erklärbare Job-/Firmen-Scores sowie reversible persönliche Bewertungen und Lernanpassungen ergänzen.
5. **KI-Funktionen:** Modellkonfiguration, echte Job-/Firmenanalyse und transparente Bestätigung vor externen Dokumentübermittlungen implementieren.
6. **CV-Workflow:** PDF/DOCX-Extraktion, Sprachdetektion, wahrheitsgeprüfte CV-Optimierung, Änderungsbericht und DOCX-Export ergänzen.
7. **Produktpaket:** macOS- und Windows-Anwendung mit eingebetteter Laufzeit, signierten Installern, Update- und Deinstallationsstrategie bereitstellen und auf beiden Plattformen testen.

Eine nichttechnische Beta ist erst sinnvoll, wenn das gebündelte Paket ohne manuelle Python-/Node-Installation funktioniert und Installation, Update, Datenübernahme und Deinstallation auf macOS und Windows geprüft sind.

## Phase 1 — Fundament
- [x] Produktanforderungen und Agentenregeln dokumentieren
- [x] Architektur und Phasen festlegen
- [x] Frontend-/Backend-Grundgerüst
- [x] SQLite-Konfiguration und Healthcheck
- [x] Lokale macOS- und Windows-Startskripte erstellt (End-to-End-Test auf Zielsystemen noch offen)
- [x] CI und Basistests angelegt
- [x] Sichtbarer Status der lokalen API-Verbindung (wird automatisch regelmässig geprüft); weitere Offline-Fehlerzustände bleiben offen
- [x] Standard-Datenpfade in benutzerspezifische OS-Verzeichnisse verlagert; Update-/Deinstallationsschutz noch auf Zielsystemen testen
- [x] Lokale API mit Host-, CORS- und Cross-Site-Prüfungen härten; Authentifizierung gegen andere lokale Prozesse bleibt bewusst nicht implementiert

## Phase 2 — Karriereprofil (Grundversion)
- [x] Profil-Datenstruktur, API und Versionierung
- [x] Erste Profilmaske
- [x] Zielrollen, Branchen, Ausschlüsse und Rahmenbedingungen
- [ ] Adaptives dialogorientiertes Onboarding
- [ ] Vollständige Berufshistorie, Ausbildung, Zertifikate und Erfolge
- [ ] Freigabe- und Rückgängig-Workflow

## Phase 3 — Suchprofil und Promptgenerator (Grundversion)
- [x] Suchaufträge aus dem Profil ableiten
- [x] Prompts für allgemeine Suche, LinkedIn, Indeed, jobs.ch, JobScout24 und Unternehmensseiten
- [x] Promptversionen speichern und Verlauf anzeigen
- [x] Prompts kopieren
- [ ] Prompts bearbeiten und Änderungen speichern
- [ ] Plattformen direkt öffnen und manuelle Suchläufe protokollieren

## Phase 4 — Recherche (Grundversion)
- [x] Öffentliche ATS-Adapter für Greenhouse, Lever und Ashby
- [x] Unternehmen unabhängig von Stellen erfassen
- [x] Stellen normalisieren und URL-Dubletten vermeiden
- [x] Zugriffsbeschränkungen erkennen und protokollieren
- [x] Quellenaktivität anzeigen
- [ ] Weitere ATS-Plattformen und Schweizer Quellen
- [ ] Company Discovery ohne offene Vakanz
- [ ] Umfassende Verifikation, Aktualitätsprüfung und Suchlaufplanung
- [ ] Manueller Import aus URL und eingefügter Stellenbeschreibung

## Phase 5 — Fit und Feedback
- [x] Erklärbarer KI-Job-Fit-Score (1–10) mit Begründung, Stärken, Lücken, Risiken, Belegen und offenen Fragen
- [ ] Separater Firmen-Fit-Score (1–10)
- [x] Persönliche 1–5 Bewertung unabhängig vom KI-Score
- [x] Frühere persönliche Bewertungen als begrenztes Präferenzsignal (max. 30 Einträge) in der Job-Bewertung
- [ ] Transparente, reversible Lernanpassungen mit eigener Versionierung

## Phase 6 — Bewerbungen
- [ ] Recherche-Output strikt von persönlicher Stellenverwaltung trennen; Übernahme ausschliesslich per manuellem „Speichern“-Klick
- [ ] Verbindliche Statuspipeline: Speichern, Im Rennen, Zu kontaktieren, Angebote, Archiviert
- [ ] Statusregeln: nur manuelle Übernahme/Bewerbungsbestätigung/Angebotszuordnung/Archivierung; keine automatische Archivierung bei Absagen
- [x] Einwöchige Frist von Im Rennen nach Zu kontaktieren
- [ ] Follow-up-Abhaken setzt zurück auf Im Rennen; nächstes Fälligkeitsdatum wird manuell festgelegt
- [ ] Aufgabenübersicht Überfällig/Heute/Demnächst, Statushistorie und lokale Erinnerungen
- [x] Eine Bewerbung pro gespeicherter Stelle, Dubletten werden verhindert
- [x] Lokale Notizen, Kontaktperson und Kontakt-E-Mail
- [ ] Interviewmanagement (bewusst zurückgestellt; nicht Teil des aktuellen Umfangs)
- [ ] Freizugebende E-Mail- und Nachrichtentwürfe; Versand bleibt immer manuell

## Phase 7 — CV-Optimierung
- [ ] PDF/DOCX-Extraktion und Sprachdetektion
- [ ] Expertengremium und strukturierte Analyse
- [ ] Wahrheitsprüfung und Änderungsbericht
- [ ] DOCX-Export und Versionen

## Phase 8 — KI-Provider
- [x] Provider-Grundlage für OpenAI, Anthropic und Gemini
- [x] API-Schlüssel im lokalen System-Schlüsselbund speichern
- [x] Provider-Verbindungsstatus und Verbindungstest-API
- [x] Deutsche Einstellungsseite zum Verbinden, Testen und Trennen
- [x] Dynamische Modelllisten und tatsächliche KI-Aufgabe: erklärbare Job-Fit-Bewertung
- [ ] Dauerhafte, manuell widerrufbare Provider-Freigabe; keine automatische Ablaufzeit
- [ ] Vor jeder einzelnen Übertragung aktuelle redigierte Vorschau, manuelle Prüfung und ausdrückliche Auftragsbestätigung
- [ ] Fallback, Kosten-/Tokenprotokoll und Modellvergleich
- [ ] Weitere KI-Aufgaben: Company Fit, CV-Analyse, CV-Generierung und Anschreiben

## Phase 9 — Datenschutz, Qualität und Releases
- [ ] Frontend-Lockfile (`web/package-lock.json`) einchecken und CI auf reproduzierbare `npm ci`-Installationen umstellen
- [x] Designrichtung und Lizenzregeln für externe Inspirationsquellen dokumentieren; erste dezente UI-Verfeinerungen umsetzen
- [ ] Backup, Wiederherstellung, Export und Löschung
- [ ] Accessibility, Fehlerzustände und UX-Polish
- [ ] End-to-End-Tests auf macOS und Windows
- [ ] Geprüfte Paketinhalte ohne Nutzerdaten oder Geheimnisse
- [ ] Endnutzer-Pakete ohne manuelle Python-/Node-Installation
- [ ] Signierte, plattformspezifische Installer und Update-Strategie

## Arbeitsprinzip
Jede Phase wird in kleine Inkremente zerlegt. Keine Phase gilt als abgeschlossen, solange Tests, Persistenz, Fehlerbehandlung und Dokumentation fehlen. Priorität ist ein tatsächlich lokal startbares, datenschutzbewusstes Produkt statt eines reinen UI-Demos. Das Repository bleibt bis zu einer ausdrücklichen späteren Entscheidung privat.
