# Architektur

## Ziel
Local-First-Desktop-Anwendung für macOS und Windows mit Next.js-Frontend, FastAPI-Backend und SQLite. Die Anwendung benötigt für KI, Stellen- und Unternehmensrecherche eine Internetverbindung. Persönliche Arbeitsdaten bleiben lokal auf dem jeweiligen Computer.

## Komponenten
- **web/**: Next.js App Router, React, TypeScript, deutsche UI.
- **backend/app/api/**: FastAPI-Routen und Pydantic-Schemas.
- **backend/app/core/**: Konfiguration, Logging, Sicherheit, Provider-Registry.
- **backend/app/models/** und **repositories/**: SQLAlchemy-Modelle und persistente Zugriffe.
- **backend/app/services/**: Profil, Recherche, Bewertung, Bewerbungen, Dokumente.
- **backend/app/ai/**: Provideradapter OpenAI, Anthropic, Gemini; Orchestrator und Aufgabenrollen.
- **backend/app/research/**: Quellenadapter, ATS-Adapter, Dedupe, Zugriffserkennung und manueller Import.
- **backend/tests/**: Unit- und Integrationstests.

## Datenfluss und Netzgrenzen
Browser → lokale FastAPI → Service/Validierung → Repository → lokale SQLite-Datenbank.

Nur explizit internetabhängige Funktionen kommunizieren mit externen Diensten:
- KI-Aufgaben senden die dafür notwendigen Eingaben an den vom Nutzer gewählten KI-Anbieter.
- Stellen- und Unternehmensrecherche ruft erlaubte öffentliche Quellen ab.
- Provider-Verbindungstests kommunizieren mit dem jeweiligen Anbieter.

Persönliche Bewerbungsdaten, Dokumente und lokale Datenbank werden nicht automatisch an GitHub oder andere Nutzer übertragen. Bei einer KI-Aufgabe muss vor dem Senden sensibler Dokumentinhalte klar erkennbar sein, dass diese zur Verarbeitung an den ausgewählten Anbieter übertragen werden.

## Verbindungszustände und Verhalten
- Die App soll den Verbindungszustand sichtbar machen.
- Internetabhängige Aktionen müssen bei fehlender Verbindung mit einer verständlichen Meldung abbrechen; keine endlosen Ladezustände und keine stillen Fehler.
- Lokal gespeicherte Inhalte sollen auch bei vorübergehendem Internetausfall weiterhin angezeigt und bearbeitet werden können.
- Rechercheergebnisse müssen Quelle, Abrufzeitpunkt und Verifikationsstatus speichern; veraltete Ergebnisse dürfen nicht als aktuell ausgegeben werden.
- Wiederholungsversuche dürfen keine doppelten Jobs oder Bewerbungen erzeugen.

## Lokale Speicherung
- Standardmässig verwendet CareerOS das Betriebssystem-Benutzerdatenverzeichnis (über `platformdirs`): macOS Application Support, Windows lokales AppData-Verzeichnis.
- SQLite liegt dort in `career_dashboard.db`; Dokumente liegen im Unterordner `documents/`.
- `CAREEROS_DATA_DIR` kann das Datenverzeichnis bewusst überschreiben. `DATABASE_URL` kann optional eine alternative Datenbank konfigurieren.
- Bei einem bestehenden Datenbankfile am früheren Projektpfad wird es beim ersten Start einmalig kopiert, sofern am neuen Standardpfad noch keine Datenbank existiert. Die alte Datei wird nicht gelöscht.
- Programmupdates und Deinstallation dürfen das Benutzerdatenverzeichnis nicht stillschweigend löschen.
- Backup, Wiederherstellung, Export und vollständige Löschung werden als eigene Nutzerfunktionen umgesetzt.

## Sicherheit
- **KI-Datenschutz (verbindlich):** Personenbezogene Identifikatoren dürfen niemals an externe KI-Anbieter übertragen werden. Vor jeder zukünftigen KI-Anfrage müssen Texte lokal durch `app.services.privacy` laufen. E-Mail-Adressen, Telefonnummern, Schweizer AHV-Nummern, IBANs und erkannte Strassen-/PLZ-Adressen werden durch Platzhalter ersetzt; bekannte persönliche Werte (z. B. Name, individuelle Adresse) müssen zusätzlich aus lokalen Profildaten bzw. expliziter Nutzermarkierung übergeben werden. Die bereinigte Fassung muss vor jeder Übertragung manuell geprüft werden. Ohne bestätigte Prüfung oder bei erneut erkannten Kennungen muss die KI-Anfrage fail-closed abbrechen. Platzhalter werden lokal wieder aufgelöst; echte Werte bleiben ausserhalb des Provider-Payloads. Automatische Erkennung ist nicht vollständig und kann Namen, indirekte Identifikatoren oder ungewöhnliche Adressformen übersehen.
- **Netzwerkgrenze:** Frontend (Next.js) und Backend (FastAPI) müssen ausschliesslich an `127.0.0.1` gebunden sein. Die Startskripte und npm-Skripte erzwingen Loopback; TrustedHost, CORS und Origin-/Fetch-Metadata-Prüfung sind zusätzliche Schutzschichten. Keine Bindung an `0.0.0.0` oder LAN-IP. Das schützt gegen Zugriffe von anderen Geräten im WLAN, nicht gegen Schadsoftware oder andere Prozesse unter demselben lokalen Benutzerkonto.
- **Lokale API-Authentifizierung:** Origin-/Host-Prüfungen sind keine Authentifizierung gegen lokale Prozesse. Vor Freigabe für echte persönliche Daten ist zusätzlich ein lokales Sitzungstoken bzw. gleichwertiger Schutz für API-Aufrufe zu implementieren und zu testen.

## Sicherheit
- Secrets über lokale Betriebssystem-Schlüsselbund-Integration; API-Schlüssel niemals in Frontend-Bundles, Logs, SQLite oder Git.
- Provider-Status zeigt den Schlüsselbund plattformneutral als Betriebssystem-Schlüsselbund.
- CORS ist auf die lokalen Frontend-Ursprünge begrenzt.
- Backend standardmässig nur an Loopback binden; keine öffentlich exponierte API als Default.
- Lokale API akzeptiert nur Loopback-/Test-Hosts und blockiert fremde Browser-Origin- und Cross-Site-Fetch-Anfragen.
- Diese Schutzmassnahmen reduzieren Browser-basierte Angriffsflächen, ersetzen aber keine vollständige Authentifizierung gegen andere lokale Prozesse desselben Benutzerkontos.
- Upload-Grössen und Dateitypen validieren; Dokumente nicht ausführen.
- Externe KI-Übermittlung vor CV-Analyse transparent machen.
- Kein automatischer Versand oder Apply-Workflow.

## Laufzeit und Packaging
Der aktuelle Entwicklungsbetrieb benötigt Python 3.11+ und Node.js 20+. Die bestehenden Startskripte sind noch keine eigenständigen Endnutzer-Installer.

Ziel ist eine signierte, plattformspezifische Anwendung für macOS und Windows, die die benötigten Laufzeitkomponenten mitliefert oder einbettet. Nutzer sollen weder Python noch Node.js manuell installieren müssen. Vor einer Technologieentscheidung für Packaging ist zu prüfen, ob Next.js serverseitige Funktionen benötigt oder als statisches Frontend betrieben werden kann. Datenverzeichnis, OS-Keychain, Updates und Prozessstart müssen im Packaging-Konzept berücksichtigt werden.

## Open-Source-Strategie
Das GitHub-Repository ist öffentlich. Es enthält Quellcode und technische Dokumentation, nicht Laufzeitdaten oder Nutzerdateien. Releases enthalten nur geprüfte Programmdateien. Bevorzugt MIT/Apache-2.0/BSD-lizenzierte, klar abgegrenzte Bausteine. Externe Jobquellen nur mit zulässigem Zugriff. AGPL-Komponenten werden nicht direkt übernommen, bevor Lizenzfolgen geprüft sind. Details siehe THIRD_PARTY_NOTICES.md.


## Master-Wissen und Bewerbungs-Kontext
- `master_knowledge_items` speichert Originaltext, lokale Quelldatei, bereinigte KI-Fassung, erkannte Markierungen, private Zusatzwerte und expliziten Review-Status lokal.
- PDF/DOCX/TXT-Import ist lokal. Dateigrösse, Seitenzahl und DOCX-Paketgrösse sind begrenzt; gescannte PDFs benötigen lokale OCR.
- Nur aktive, manuell geprüfte Quellen gelangen über `app.services.master_knowledge.build_master_context` in einen späteren KI-Workflow. Nicht freigegebene Quellen bleiben ausgeschlossen.
- `committee_members` und `master_rules` speichern die konfigurierbaren simulierten Gremiumsrollen und verborgenen Prompt-Regeln lokal.
- Das Kontext-Assembly entfernt Profilname und Wohnort, scannt Textfelder rekursiv und verwendet die bereits redigierte Fassung der Wissensquellen. Berufliche Stationen und Arbeitgeber bleiben nutzbar.
- Vor jeder zukünftigen KI-Provider-Integration ist `build_master_context` zu verwenden; Originaltexte dürfen niemals direkt an Provider-Adapter übergeben werden. Diese Architektur ist die Grundlage; produktive KI-Bewerbungsworkflows werden separat implementiert.

- Das Karriereprofil wird erst nach ausdrücklicher manueller Prüfung in den Provider-Kontext aufgenommen; jede Profiländerung setzt die Freigabe zurück. Die bevorzugte Arbeitsregion bleibt als berufliche Präferenz erhalten, präzise Strassen-/Postadressen werden redigiert.


## Claude-Anbindung ohne API-Schlüssel (24.12.2026)
- `app/services/claude_code.py` startet das unveränderte Claude Code als Unterprozess: leerer Arbeitsordner, Prompts über Datei und stdin, keine Projektanweisungen, Hooks oder MCP-Server. Als einziges Werkzeug ist für die Stellensuche `WebSearch` erlaubt.
- `ANTHROPIC_*` und Cloud-Anbieter-Variablen werden entfernt. Verlangt werden `authMethod: claude.ai`, ein Abo-Typ und kein aktiver Schlüssel; sonst Abbruch.
- `app/services/dashboard_chat.py` erzeugt eine redigierte Kurzfassung. Chat und Suche akzeptieren sie nur mit der Prüfsumme der angezeigten Fassung.
- Version B nutzt die Artefakt-Funktionen `db`, `user` und `sample`; private Daten liegen unter dem Pfad des angemeldeten Nutzers.

## Master-Prompts und Wiederholungsschutz (25.12.2026)
- `app/services/master_prompts.py`: Die Prompts `search` und `cv` sind im Dashboard bearbeitbar und werden bei jeder Suche bzw. CV-Anpassung verwendet. Belegpflicht, Datenschutz und Ausgabeformat stehen fest im Code. `general` ist nur eine Kopiervorlage.
- `app/services/seen_jobs.py`: Als gleiches Inserat gelten gleiche Adresse und gleicher Titel oder gleiche Firma, gleicher Titel und gleicher Ort innerhalb von 60 Tagen. Firmen und Titel werden nie als Ganzes gesperrt; ohne Ortsangabe gilt eine Stelle als neu.
- `app/services/cv_stations.py`: Stationen werden als ganze Blöcke verschoben. Ist eine Kopfzeile nicht eindeutig, bleibt die Reihenfolge unverändert.
