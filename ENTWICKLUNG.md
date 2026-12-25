# Entwicklung und technische Details

Die Einführung für Nutzerinnen und Nutzer steht im [README](README.md).

## Architektur und Datenschutz
CareerOS ist eine **Local-First-Desktop-Anwendung mit internetabhängigen Funktionen**:
- Persönliche Daten (Bewerbungen, Lebensläufe, Dokumente, Notizen, Suchverläufe und Datenbank) werden lokal im benutzerspezifischen Anwendungsdatenordner gespeichert (macOS: `~/Library/Application Support/CareerOS`, Windows: `%LOCALAPPDATA%\CareerOS\CareerOS`).
- KI-Anfragen werden nur für ausdrücklich gestartete KI-Funktionen an den ausgewählten Anbieter übertragen.
- Stellen- und Unternehmensrecherche sowie Provider-Verbindungstests benötigen Internet.
- Die Oberfläche zeigt den Status der lokalen API-Verbindung laufend an. Bei fehlender Verbindung sollen Online-Funktionen verständlich als nicht verfügbar gekennzeichnet werden. Lokal gespeicherte Inhalte bleiben erhalten und sollen weiterhin einsehbar sein.
- GitHub enthält den Quellcode und technische Dokumentation, nicht die persönlichen Laufzeitdaten. Das Repository ist öffentlich; persönliche Daten gehören deshalb nie hinein.
- API-Schlüssel werden im lokalen Betriebssystem-Schlüsselbund gespeichert und gehören weder ins Repository noch in Backups des Quellcodes.
- Personenbezogene Identifikatoren dürfen niemals an externe KI-Anbieter gesendet werden. Eine lokale Datenschutzprüfung ersetzt erkannte E-Mail-Adressen, Telefonnummern, Schweizer AHV-Nummern, IBANs und erkennbare Adressmuster durch Platzhalter. Weitere persönliche Werte wie Namen oder individuelle Adressen können zusätzlich lokal markiert werden. In der KI-Stellenbewertung lassen sich solche Werte direkt vor der Vorschau zeilenweise eingeben; sie werden nur lokal zum Redigieren verwendet und weder gespeichert noch an den KI-Anbieter übertragen.
- Die bereinigte Fassung benötigt eine manuelle Prüfung; bei fehlender Prüfung oder erkannten Restdaten muss die KI-Übertragung blockiert werden. Die automatische Erkennung ist nicht vollständig. Die grundsätzliche Provider-Freigabe bleibt bestehen, bis sie manuell entkoppelt oder widerrufen wird; sie läuft nicht automatisch ab. Jede einzelne KI-Aktion wird weiterhin bewusst gestartet und erhält vor Übertragung eine inhaltsbezogene Datenschutzvorschau und Bestätigung. CV- und Bewerbungsschreiben-Generierung folgen später.
- Frontend und Backend laufen nur auf `127.0.0.1`, nicht auf einer LAN-Adresse. Andere Geräte im gleichen WLAN sollen dadurch keine Verbindung herstellen können. Das schützt nicht gegen Schadsoftware auf demselben Computer.

## Technologie
- Frontend: Next.js, React, TypeScript
- Backend: Python, FastAPI
- Datenhaltung: SQLite (lokal)
- KI-Anbieter: Claude über das eigene Abo (Claude Code), OpenAI, Anthropic und Google Gemini über API-Schlüssel

## Lokaler Entwicklungsstart

Voraussetzungen: Python 3.11+, Node.js 20+.

Backend:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install --require-hashes -r requirements.lock
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Frontend (zweites Terminal):
```bash
cd web
npm ci
npm run dev
```

## Dependency-Lockfiles aktualisieren

Die Lockfiles gehören ins Repository und werden zusammen mit Änderungen an den direkten Abhängigkeiten aktualisiert.

Frontend:
```bash
cd web
npm install --package-lock-only --ignore-scripts --no-audit --no-fund
npm ci
```

Python-Lockfile (mit Python 3.11 als niedrigster unterstützter Version generieren):
```bash
cd backend
python3 -m pip install --upgrade pip
python3 -m pip install pip-tools==7.7.0
python3 -m piptools compile --resolver=backtracking --generate-hashes --output-file=requirements.lock requirements.txt
python3 -m pip install --require-hashes -r requirements.lock
```

Nach einer Abhängigkeitsänderung müssen Lockfile, Audit und CI gemeinsam geprüft werden. Direkte Paketversionen werden in `package.json` bzw. `backend/requirements.txt` gepflegt; installiert wird aus den Lockfiles.

Dashboard: http://127.0.0.1:3000  
Healthcheck: http://127.0.0.1:8000/api/health

## Aktueller Funktionsstand
- Deutschsprachiges Dashboard und Karriereprofil mit lokaler Speicherung und Profilversionierung
- Suchpräferenzen für Zielrollen, Branchen, Ausschlüsse, Region, Pensum, Arbeitsmodell und Suchsprachen
- Suchprompt-Generator für allgemeine Websuche, LinkedIn, Indeed, jobs.ch, JobScout24 und Unternehmens-Karriereseiten
- Unternehmen manuell erfassen und Dubletten anhand normalisiertem Namen vermeiden
- Öffentliche Stellen-Feeds von Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio und Teamtailor abrufen; Stellen werden dedupliziert und Unternehmen zugeordnet
- Zugriffsprotokoll mit Kennzeichnung von Einschränkungen (z. B. HTTP 403/429)
- KI-Verbindungen für OpenAI, Claude und Gemini mit lokalem Schlüsselbund und Verbindungstest
- Erklärbare KI-Stellenbewertung (1–10) mit dynamischer Modellauswahl, freigegebenem Master-Wissen, Ikigai/Likert-Signalen und früheren persönlichen Bewertungen; persönliche Bewertung (1–5) bleibt unabhängig
- Erste lokale Bewerbungs-Pipeline; verbindliche Zielstruktur: Recherche-Output mit manueller Übernahme in „Speichern“, danach „Im Rennen“, „Zu kontaktieren“, „Angebote“ und manuelles „Archiviert“; eine Woche bis zum ersten Follow-up, nächste Fälligkeit manuell festgelegt
- Datenschutz-Vorschau, automatische und manuell ergänzbare lokale PII-Redaktion, manuelle Bestätigung und einmalige Freigabe vor jeder providerbasierten Stellenbewertung

Die providerbasierte KI-Stellenbewertung und die evidenzbasierte CV-Optimierung inklusive lokalem DOCX-Export sind umgesetzt. Die KI-Verbrauchsseite erfasst Provider-Token, Cache-Tokens und Laufzeit; weitere Effizienzoptimierungen werden schrittweise ergänzt. Die CV-Funktion bewahrt standardmässig die Sprache des Ausgangs-CV, nutzt freigegebenes Master-Wissen und verlangt wortgetreue Belege für jede vorgeschlagene Änderung. Vorschläge bleiben lokal editierbar. Ein DOCX-Export übernimmt nur ausdrücklich ausgewählte Vorschläge; persönliche Platzhalter bleiben standardmässig bestehen und können erst nach einer separaten ausdrücklichen Bestätigung lokal ersetzt werden. Vor der KI-Übertragung muss der vollständige Name aus dem lokalen Karriereprofil/Master-Wissen stammen oder ausdrücklich im CV-Formular eingegeben werden. Die redigierte CV-Fassung und die lokale Platzhalter-Zuordnung werden am Entwurf lokal gespeichert; die privaten Werte werden nie an die KI übertragen oder über die API-Vorschau ausgegeben. Das DOCX wird aus dem ausgelesenen Text in einem sauberen Layout neu aufgebaut; das Seitenlayout der Originaldatei wird nicht 1:1 übernommen. Provider-Aufrufe erfordern weiterhin eine vollständige redigierte Vorschau und eine einmalige, inhaltsbezogene Bestätigung. Breit angelegte Company Discovery, automatische OS-Follow-up-Erinnerungen, Interview-Terminverwaltung und Anschreiben-Optimierung sind noch in Entwicklung. Der ATS-Import unterstützt nur die genannten öffentlichen Jobboard-URLs und umgeht keine Zugangsbeschränkungen. Eine vollständige Liste der enthaltenen und noch nicht enthaltenen Funktionen steht im [Testhandbuch](TESTING.md).

## Datenschutzregeln für Entwicklung und Releases
- Niemals persönliche Dokumente, lokale SQLite-Datenbanken, Uploads, API-Schlüssel oder lokale Konfiguration committen.
- `.gitignore` schützt die üblichen Laufzeitdateien; vor jedem Release zusätzlich den Paketinhalt prüfen.
- ZIP-Dateien enthalten nur Anwendungscode und notwendige Installationsdateien, keine Nutzerdaten oder Geheimnisse.
- Releases und Installationspakete werden getrennt für macOS und Windows erstellt und auf den Zielsystemen getestet.
- Die geplante Endnutzer-Version soll Node.js und Python mitliefern bzw. in die Anwendung einbetten, sodass keine manuelle Installation erforderlich ist.

## Master-Wissen, Arbeitszeugnisse und Gremium
Unter **Einstellungen → Master-Wissen & KI-Gremium verwalten** lassen sich Lebensläufe, Arbeitszeugnisse, Zertifikate, Projektbelege und eigene Notizen lokal als Wissensquellen hinzufügen (PDF, DOCX, TXT oder eingefügter Text). Originale bleiben auf dem Gerät; mögliche persönliche Identifikationsdaten werden lokal markiert und in der KI-Fassung durch Platzhalter ersetzt. Jede Quelle muss manuell geprüft und freigegeben werden. Auf derselben Seite können die simulierten Gremiumsrollen und verborgenen Master-Regeln angepasst werden. Der gemeinsame Kontextdienst `build_master_context` wird bereits vom Suchprompt-Generator und der KI-Stellenbewertung genutzt. Die Stellenbewertung berücksichtigt zusätzlich bis zu 30 frühere persönliche Stellenbewertungen als Präferenzsignale. Die CV-Optimierung nutzt denselben freigegebenen Master-Kontext und dieselbe lokale Datenschutzprüfung; jeder Provider-Aufruf verlangt eine separate Vorschau und Bestätigung.

Das Karriereprofil selbst wird erst nach einer separaten manuellen Freigabe in KI-Kontexte aufgenommen; Änderungen daran setzen die Freigabe zurück. Die bevorzugte Arbeitsregion kann als berufliche Präferenz erhalten bleiben, präzise Privatadressen werden redigiert.
