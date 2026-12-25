# CareerOS

**Du suchst nicht irgendeinen Job. Du suchst den, der zu dir passt.**

Kennst du das? Zwölf offene Tabs, drei Lebenslauf-Versionen, und bei wem wolltest du nochmals nachfassen? CareerOS bringt Ordnung hinein, damit du deine Energie für das Gespräch hast, auf das es ankommt.

![CareerOS-Dashboard mit Ikigai, Suchbegriffen und Life Ticker, gefüllt mit Beispieldaten](docs/dashboard.png)

## Was du davon hast

- **Du weisst, wonach du suchst.** 50 Fragen führen dich zu deinem Ikigai und zu Suchbegriffen, die du direkt auf LinkedIn, Indeed oder jobs.ch verwendest.
- **Du siehst immer den nächsten Schritt.** Unter den beiden Skalen steht genau eine Aufgabe: Ikigai ausfüllen, Profil freigeben, Abo verbinden oder suchen.
- **Du erkennst schneller, was passt.** Claude oder ChatGPT sucht Stellen, auch mit verwandten Begriffen, und schätzt jeden Treffer von 1 bis 10 mit Begründung ein. Das ist eine KI-Einschätzung, keine Messung. Deine eigene Bewertung fliesst in die nächste Suche ein.
- **Du bestimmst den Rahmen, ohne etwas zu verlieren.** Ganz oben tippst du ein, welchen Score (1 bis 10) du sehen willst und welche deiner Bewertungen (1 bis 5) als Vorbild dienen. Treffer ausserhalb des Bereichs bleiben gespeichert und lassen sich aufklappen.
- **Deine Suche lernt Arbeitgeber kennen.** CareerOS merkt sich gefundene Rankings und Firmen und setzt bei jeder Suche einen anderen Schwerpunkt. Karriereseiten auf Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio und Teamtailor liest es direkt, ohne KI und ohne Tokens. Diese Treffer haben noch keinen Score.
- **Du redest mit deiner Suche.** «Suche im Chat starten» schickt deine Suchregeln an Claude oder ChatGPT. Die Treffer stehen im Chat, und du fragst direkt nach: vergleichen, aussortieren, nachhaken. Du kopierst nichts hin und her. Deine Suchregeln änderst du über das Zahnrad.
- **Du vergisst niemanden.** Der Life Ticker zeigt, was dich interessiert, wo du im Rennen bist und wann es Zeit ist, dich wieder zu melden: eine Woche nach der Bewerbung.
- **Du bleibst du.** CareerOS passt deinen Lebenslauf an jede Stelle an: Stationen umordnen, ausbauen, kürzen. Jeder Vorschlag ist mit deinen Unterlagen belegt. Du entscheidest, was hineinkommt.

## Installieren: Befehle zum Kopieren

Öffne das Terminal und füge die Blöcke **einzeln** ein. Warte jeweils, bis wieder die Eingabezeile erscheint. Claude braucht ein Pro-Abo oder höher. ChatGPT ist freiwillig.

Du brauchst **Claude Code**, ein kleines Programm auf deinem Computer. Die Claude-App ist nicht nötig. Claude Code im Web genügt nicht, weil CareerOS nur mit dem Programm auf deinem Computer sprechen kann. Konto und Abo sind dieselben.

### Mac (App «Terminal»)

**1. Einmalig vorbereiten:** Installiere [Python](https://www.python.org/downloads/) ab 3.11 und [Node.js](https://nodejs.org/) (LTS) mit ihren Installationsprogrammen. Dann:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Schliesse das Terminal, öffne es neu und melde dich an (siehe [Anmelden](#anmelden-so-klappt-es)):

```bash
claude auth login
```

Meldet das Terminal `command not found: claude`, führe das aus und versuche die Anmeldung nochmals:

```bash
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

**2. CareerOS herunterladen und starten.** Auf dem Desktop entsteht der Ordner `CareerOS` mit der ZIP-Datei und allen entpackten Dateien:

```bash
mkdir -p ~/Desktop/CareerOS && cd ~/Desktop/CareerOS
curl -L -o careeros.zip https://github.com/MonsterEnergy-hub/AI-based-Job-Search-Dashboard/archive/refs/heads/main.zip
tar -xf careeros.zip --strip-components=1
bash launch.command
```

**Jedes weitere Mal:**

```bash
cd ~/Desktop/CareerOS && bash launch.command
```

**Nur für ChatGPT** (danach Terminal neu öffnen, «Sign in with ChatGPT» wählen):

```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

```bash
codex login
```

### Windows (App «PowerShell»)

**1. Einmalig vorbereiten.** Den letzten Befehl brauchst du, weil Windows `claude` sonst oft nicht findet.

```powershell
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
irm https://claude.ai/install.ps1 | iex
[Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path","User") + ";$HOME\.local\bin", "User")
```

Schliesse PowerShell, öffne es neu und melde dich an (siehe [Anmelden](#anmelden-so-klappt-es)):

```powershell
claude auth login
```

Kommt «Die Benennung "claude" wurde nicht … erkannt», ist Claude Code nicht installiert. Führe `irm https://claude.ai/install.ps1 | iex` nochmals aus und lies die Meldung.

**2. CareerOS herunterladen und starten.** Auf dem Desktop entsteht der Ordner `CareerOS` mit der ZIP-Datei und allen entpackten Dateien:

```powershell
$ordner = Join-Path ([Environment]::GetFolderPath("Desktop")) "CareerOS"
New-Item -ItemType Directory -Force $ordner | Out-Null
cd $ordner
Invoke-WebRequest -Uri https://github.com/MonsterEnergy-hub/AI-based-Job-Search-Dashboard/archive/refs/heads/main.zip -OutFile careeros.zip
tar.exe -xf careeros.zip --strip-components=1
.\start-windows.bat
```

**Jedes weitere Mal:**

```powershell
cd (Join-Path ([Environment]::GetFolderPath("Desktop")) "CareerOS")
.\start-windows.bat
```

**Nur für ChatGPT** («Sign in with ChatGPT» wählen):

```powershell
npm.cmd install -g @openai/codex
codex.cmd login
```

### Anmelden: so klappt es

1. Nach `claude auth login` öffnet sich der Browser. Melde dich an und klicke auf «Autorisieren».
2. Zeigt der Browser einen Code, kopiere ihn **ganz** (mit dem `#` in der Mitte), füge ihn bei `Paste code here` ein und drücke Enter. Gib den Code niemandem weiter.
3. Füge erst danach den nächsten Block ein. Sonst landen deine Befehle im Code-Feld. Passiert das, brich mit `Ctrl+C` ab.
4. Prüfen: `claude auth status` zeigt `"loggedIn": true`.

### Danach

Dein Profil und deine Bewerbungen liegen nicht im Ordner `CareerOS`, sondern im [Anwendungsdatenordner](#deine-daten-gehören-dir) deines Computers. Wird dein Desktop mit iCloud oder OneDrive synchronisiert, nimm besser einen Ordner ausserhalb, sonst werden beim Installieren Tausende Dateien hochgeladen.

Der erste Start dauert einige Minuten, auch wenn scheinbar nichts passiert. Fertig ist es bei `CareerOS läuft unter http://127.0.0.1:3000`, dann öffnet sich dein Dashboard. Lass das Terminal offen, mit `Ctrl+C` beendest du CareerOS. Fang mit dem Ikigai an, der Rest baut darauf auf. Klemmt etwas? Hier ist die [ausführliche Anleitung](INSTALLATION_MACOS.md), Technisches steht im [Anhang](#anhang-technische-details).

## Was es kostet

CareerOS ist gratis. Für die KI-Funktionen nutzt es dein bezahltes Claude-Abo (Pro oder höher) oder, für Chat und Stellensuche, dein ChatGPT-Abo, ganz ohne API-Schlüssel. Ikigai-Auswertung und Lebenslauf laufen vorerst nur mit Claude. Anfragen zählen zu deinem Abo-Kontingent. Diese Verbindung ist für deine persönliche Nutzung gedacht. Möchtest du CareerOS anderen als Dienst anbieten, brauchst du API-Schlüssel.

## Deine Daten gehören dir

Profil, Lebenslauf und Bewerbungen liegen auf deinem Computer (Mac: `~/Library/Application Support/CareerOS`, Windows: `%LOCALAPPDATA%\CareerOS\CareerOS`). An die KI geht nur etwas, wenn du eine KI-Funktion startest. Erkannte persönliche Angaben werden vorher ersetzt, und dein Profil geht erst mit, wenn du es geprüft und freigegeben hast. Die Freigabe gilt, bis sich die Kurzfassung ändert. Die Erkennung findet nicht alles, deshalb lohnt sich dein Blick auf die Vorschau.

## Ehrlich gesagt

CareerOS ist eine Vorschau, noch kein fertiges Produkt.

- Der Start wird auf macOS und Windows automatisch getestet, die Verbindungen zu Claude und ChatGPT noch nicht mit echten Konten.
- LinkedIn und Indeed liest CareerOS nicht automatisch aus. Du bekommst Suchbegriffe und Direktlinks.
- Version B hat die Score-Felder, ChatGPT, die ausgeblendeten Treffer und das Firmengedächtnis nicht.
- Der Umschalter **B · Claude** führt zu einer privaten Online-Version, die nur der Besitzer öffnen kann. Den Quelltext findest du in [`version-b`](version-b/index.html).

## Was Ikigai ist, und was nicht

**Der Fragebogen in CareerOS ist kein offizieller oder wissenschaftlich geprüfter psychologischer Test.** Die 50 Fragen sind eine eigene Reflexionshilfe. Sie stellen keine Diagnose und sagen keine Eignung voraus.

*Ikigai* ist ein japanischer Begriff für das, was das Leben lebenswert macht. Als Grundlagenwerk gilt das Buch der Psychiaterin Mieko Kamiya (1966). Eine einheitliche wissenschaftliche Definition gibt es nicht (Sartore et al., 2023).

Das bekannte Bild mit vier Kreisen stammt **nicht** aus Japan. Andrés Zuzunaga (2011) zeichnete es als Modell für den Lebenssinn («Propósito»), Marc Winn (2014) setzte das Wort *Ikigai* in die Mitte. CareerOS nutzt dieses Bild, weil es beim Nachdenken über Berufswege hilft.

Wer Ikigai messen will, findet mit der Ikigai-9 eine geprüfte Kurzskala (Imai et al., 2012), auch auf Deutsch (Hajek et al., 2024). CareerOS verwendet sie nicht.

### Quellen

Die Angaben zu Kamiya und Zuzunaga stützen sich auf Sekundärquellen.

- Hajek, A., Imai, T., Zwar, L., & König, H.-H. (2024). Translation and validation of the German version of the Ikigai-9. *Societies, 14*(3), Article 39. https://doi.org/10.3390/soc14030039
- Imai, T., Osada, H., & Nishimura, Y. (2012). Ikigai ishiki shakudo (Ikigai-9) no shinraisei to datousei no kentou [The reliability and validity of a new scale for measuring the concept of ikigai (Ikigai-9)]. *Japanese Journal of Public Health, 59*(7), 433–439. https://doi.org/10.11236/jph.59.7_433
- Kamiya, M. (1966). *Ikigai ni tsuite* [Über das Ikigai]. Misuzu Shobō.
- Sartore, M., Buisine, S., Ocnarescu, I., & Joly, L.-R. (2023). An integrated cognitive-motivational model of ikigai (purpose in life) in the workplace. *Europe's Journal of Psychology, 19*(4), 387–400. https://doi.org/10.5964/ejop.9943
- Winn, M. (2014, May 14). *What's your ikigai?* The View Inside Me. https://theviewinside.me/what-is-your-ikigai/
- Zuzunaga, A. (2011). *Propósito* [Diagramm]. Cosmograma. https://www.cosmograma.com/proposito.php

## Was würde dir die Suche leichter machen?

Vielleicht fehlt genau die Idee, die du gerade im Kopf hast. [Schreib sie auf](../../issues/new), ein Satz genügt. Bitte ohne persönliche Daten, denn Einträge sind öffentlich.

## Anhang: technische Details

Für alle, die es genau wissen wollen. Klicke auf ein Thema, um es aufzuklappen.

<details>
<summary><strong>Architektur und Datenschutz</strong></summary>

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

</details>

<details>
<summary><strong>Technologie</strong></summary>

- Frontend: Next.js, React, TypeScript
- Backend: Python, FastAPI
- Datenhaltung: SQLite (lokal)
- KI-Anbieter: Claude über das eigene Abo (Claude Code), ChatGPT über das eigene Abo (Codex CLI); OpenAI, Anthropic und Google Gemini über API-Schlüssel
- Bei ChatGPT entfernt CareerOS alle Werkzeuge ausser der Websuche. Ein [automatischer Test](.github/workflows/codex-sandbox.yml) prüft wöchentlich mit der neuesten Codex-Version, ob das noch gilt.

</details>

<details>
<summary><strong>Aktueller Funktionsstand</strong></summary>

- Deutschsprachiges Dashboard und Karriereprofil mit lokaler Speicherung und Profilversionierung
- Suchpräferenzen für Zielrollen, Branchen, Ausschlüsse, Region, Pensum, Arbeitsmodell und Suchsprachen
- Suchprompt-Generator für allgemeine Websuche, LinkedIn, Indeed, jobs.ch, JobScout24 und Unternehmens-Karriereseiten
- Kompaktes Gedächtnis für Rankings und Arbeitgeber, drei wechselnde Suchschwerpunkte, direkter Abruf unterstützter Karriereseiten (höchstens 4 Seiten und 5 Stellen je Suche)
- Die 8 Gewichte unter **Einstellungen → Suche** gelten für die Einzelbewertung unter «Jobs», nicht für den Score der Dashboard-Suche
- Unternehmen manuell erfassen und Dubletten anhand normalisiertem Namen vermeiden
- Öffentliche Stellen-Feeds von Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio und Teamtailor abrufen; Stellen werden dedupliziert und Unternehmen zugeordnet
- Zugriffsprotokoll mit Kennzeichnung von Einschränkungen (z. B. HTTP 403/429)
- KI-Verbindungen für OpenAI, Claude und Gemini mit lokalem Schlüsselbund und Verbindungstest
- Erklärbare KI-Stellenbewertung (1–10) mit dynamischer Modellauswahl, freigegebenem Master-Wissen, Ikigai/Likert-Signalen und früheren persönlichen Bewertungen; persönliche Bewertung (1–5) bleibt unabhängig
- Erste lokale Bewerbungs-Pipeline; verbindliche Zielstruktur: Recherche-Output mit manueller Übernahme in „Speichern“, danach „Im Rennen“, „Zu kontaktieren“, „Angebote“ und manuelles „Archiviert“; eine Woche bis zum ersten Follow-up, nächste Fälligkeit manuell festgelegt
- Datenschutz-Vorschau, automatische und manuell ergänzbare lokale PII-Redaktion, manuelle Bestätigung und einmalige Freigabe vor jeder providerbasierten Stellenbewertung

</details>

<details>
<summary><strong>Lebenslauf und KI im Detail</strong></summary>

Die providerbasierte KI-Stellenbewertung und die evidenzbasierte CV-Optimierung inklusive lokalem DOCX-Export sind umgesetzt. Die KI-Verbrauchsseite erfasst Provider-Token, Cache-Tokens und Laufzeit; weitere Effizienzoptimierungen werden schrittweise ergänzt. Die CV-Funktion bewahrt standardmässig die Sprache des Ausgangs-CV, nutzt freigegebenes Master-Wissen und verlangt wortgetreue Belege für jede vorgeschlagene Änderung. Vorschläge bleiben lokal editierbar. Ein DOCX-Export übernimmt nur ausdrücklich ausgewählte Vorschläge; persönliche Platzhalter bleiben standardmässig bestehen und können erst nach einer separaten ausdrücklichen Bestätigung lokal ersetzt werden. Vor der KI-Übertragung muss der vollständige Name aus dem lokalen Karriereprofil/Master-Wissen stammen oder ausdrücklich im CV-Formular eingegeben werden. Die redigierte CV-Fassung und die lokale Platzhalter-Zuordnung werden am Entwurf lokal gespeichert; die privaten Werte werden nie an die KI übertragen oder über die API-Vorschau ausgegeben. Das DOCX wird aus dem ausgelesenen Text in einem sauberen Layout neu aufgebaut; das Seitenlayout der Originaldatei wird nicht 1:1 übernommen. Provider-Aufrufe erfordern weiterhin eine vollständige redigierte Vorschau und eine einmalige, inhaltsbezogene Bestätigung. Breit angelegte Company Discovery, automatische OS-Follow-up-Erinnerungen, Interview-Terminverwaltung und Anschreiben-Optimierung sind noch in Entwicklung. Der ATS-Import unterstützt nur die genannten öffentlichen Jobboard-URLs und umgeht keine Zugangsbeschränkungen. Eine vollständige Liste der enthaltenen und noch nicht enthaltenen Funktionen steht im [Testhandbuch](TESTING.md).

</details>

<details>
<summary><strong>Master-Wissen, Arbeitszeugnisse und Gremium</strong></summary>

Unter **Einstellungen → Master-Wissen & KI-Gremium verwalten** lassen sich Lebensläufe, Arbeitszeugnisse, Zertifikate, Projektbelege und eigene Notizen lokal als Wissensquellen hinzufügen (PDF, DOCX, TXT oder eingefügter Text). Originale bleiben auf dem Gerät; mögliche persönliche Identifikationsdaten werden lokal markiert und in der KI-Fassung durch Platzhalter ersetzt. Jede Quelle muss manuell geprüft und freigegeben werden. Auf derselben Seite können die simulierten Gremiumsrollen und verborgenen Master-Regeln angepasst werden. Der gemeinsame Kontextdienst `build_master_context` wird bereits vom Suchprompt-Generator und der KI-Stellenbewertung genutzt. Die Stellenbewertung berücksichtigt zusätzlich bis zu 30 frühere persönliche Stellenbewertungen als Präferenzsignale. Die CV-Optimierung nutzt denselben freigegebenen Master-Kontext und dieselbe lokale Datenschutzprüfung; jeder Provider-Aufruf verlangt eine separate Vorschau und Bestätigung.

Das Karriereprofil selbst wird erst nach einer separaten manuellen Freigabe in KI-Kontexte aufgenommen; Änderungen daran setzen die Freigabe zurück. Die bevorzugte Arbeitsregion kann als berufliche Präferenz erhalten bleiben, präzise Privatadressen werden redigiert.

</details>

<details>
<summary><strong>Lokaler Entwicklungsstart</strong></summary>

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

Dashboard: http://127.0.0.1:3000  
Healthcheck: http://127.0.0.1:8000/api/health

</details>

<details>
<summary><strong>Dependency-Lockfiles aktualisieren</strong></summary>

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

</details>

<details>
<summary><strong>Datenschutzregeln für Entwicklung und Releases</strong></summary>

- Niemals persönliche Dokumente, lokale SQLite-Datenbanken, Uploads, API-Schlüssel oder lokale Konfiguration committen.
- `.gitignore` schützt die üblichen Laufzeitdateien; vor jedem Release zusätzlich den Paketinhalt prüfen.
- ZIP-Dateien enthalten nur Anwendungscode und notwendige Installationsdateien, keine Nutzerdaten oder Geheimnisse.
- Releases und Installationspakete werden getrennt für macOS und Windows erstellt und auf den Zielsystemen getestet.
- Die geplante Endnutzer-Version soll Node.js und Python mitliefern bzw. in die Anwendung einbetten, sodass keine manuelle Installation erforderlich ist.

</details>

<details>
<summary><strong>Projektstatus</strong></summary>

CareerOS eignet sich für eine technisch begleitete Vorschau mit Testdaten und ist noch keine fertige Endnutzer-Version. Automatische Prüfungen starten die App auf macOS und Windows; Tests auf echten Geräten stehen noch aus. Python und Node.js müssen separat installiert sein.

</details>

### Weitere Dokumente

[Architektur](ARCHITECTURE.md) · [Roadmap](DEVELOPMENT_ROADMAP.md) · [Spezifikation](MASTER_SPECIFICATION.md) · [Tests](TESTING.md) · [Design](DESIGN_GUIDELINES.md) · [Drittanbieter](THIRD_PARTY_NOTICES.md) · [Agenten-Regeln](AGENTS.md)
