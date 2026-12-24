# CareerOS – lokale Installation und Start

CareerOS läuft lokal auf deinem Computer. Die Oberfläche wird unter `http://127.0.0.1:3000` geöffnet; die API ist unter `http://127.0.0.1:8000` erreichbar. Beide Dienste binden ausschliesslich an `127.0.0.1` und sind nicht für andere Geräte im WLAN freigegeben.

## Voraussetzungen

- Python 3.11 oder neuer
- Node.js 20 oder neuer
- Internetverbindung beim ersten Start für die Installation der Abhängigkeiten
- Internetverbindung für KI-Anbieter, Modelllisten, ATS-Importe und externe Recherche

Die Startskripte richten die projektlokale Python-Umgebung und die Frontend-Abhängigkeiten automatisch ein. Python und Node.js müssen derzeit noch separat installiert sein. Die Skripte installieren keine systemweiten Laufzeiten.

## macOS

1. Repository bzw. Quellcode-ZIP auf den Mac laden und entpacken.
2. Terminal öffnen und in den CareerOS-Hauptordner wechseln.
3. Einmalig das Startskript ausführbar machen:
   ```bash
   chmod +x launch.command
   ```
4. CareerOS starten:
   ```bash
   ./launch.command
   ```
5. Das Dashboard öffnet sich automatisch unter `http://127.0.0.1:3000`. Das Terminal geöffnet lassen. Mit `Ctrl+C` beendest du CareerOS.

Beim ersten Start werden `backend/.venv` und – falls noch nicht vorhanden – `web/node_modules` eingerichtet. Danach baut das Skript die Oberfläche, startet die lokale API, prüft beide Health-Endpunkte und öffnet erst dann das Dashboard. Bei einem Fehler zeigt das Terminal die Ursache.

## Windows

1. Repository bzw. Quellcode-ZIP auf den PC laden und entpacken.
2. Im CareerOS-Hauptordner `start-windows.bat` doppelklicken.
3. Das Skript prüft Python und Node.js, richtet die projektlokalen Abhängigkeiten ein, baut das Dashboard und startet beide Dienste.
4. Das Dashboard öffnet sich unter `http://127.0.0.1:3000`. Das Startfenster geöffnet lassen. Mit `Ctrl+C` beendest du CareerOS und die gestarteten Dienste.

Bei Startproblemen liegen Diagnoseprotokolle im CareerOS-Hauptordner: `backend-start.log`, `backend-error.log`, `frontend-start.log` und `frontend-error.log`.

## Manueller Start (Alternative)

Falls du lieber zwei Terminalfenster verwendest, beginne in beiden Fenstern im CareerOS-Hauptordner.

Backend:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install --require-hashes -r requirements.lock
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend im zweiten Terminal:
```bash
cd web
npm ci
npm run build
npm run start
```

Unter Windows verwendest du im Backend diese Befehle (eine Aktivierung der Umgebung ist nicht nötig):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.lock
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Im Frontend-Terminal bleiben `npm ci`, `npm run build` und `npm run start` gleich.

## KI-Anbieter verbinden

In CareerOS unter «Einstellungen» → «KI-Verbindungen» einen API-Schlüssel von OpenAI, Anthropic oder Google Gemini hinterlegen und den Verbindungstest ausführen. Die Schlüssel werden im lokalen Betriebssystem-Schlüsselbund gespeichert und nicht an das Frontend, die SQLite-Datenbank oder GitHub zurückgegeben.

Ein ChatGPT-, Claude- oder Google-Web-Abo ist nicht automatisch API-Guthaben. Die Anbieter können separate API-Abrechnung verlangen. KI-Anfragen werden nur nach der jeweiligen Vorschau und deiner ausdrücklichen Bestätigung gesendet.

## Lokale Daten und Backups

Persönliche Daten bleiben im benutzerspezifischen Anwendungsdatenordner:

- macOS: `~/Library/Application Support/CareerOS`
- Windows: `%LOCALAPPDATA%\CareerOS\CareerOS`

Dazu gehören SQLite-Datenbank und lokale Dokumente. Verwende unter «Einstellungen» die lokale Backup- und Wiederherstellungsfunktion, bevor du grössere Updates durchführst. Quellcode-ZIPs enthalten keine persönlichen Laufzeitdaten oder API-Schlüssel.

## Datenschutz und Grenzen

- Frontend und Backend sind nur an `127.0.0.1` gebunden. Das schützt vor Zugriff von anderen Geräten im lokalen Netzwerk, nicht vor Schadsoftware oder anderen Prozessen auf demselben Computer.
- KI-Anfragen benötigen Internet und übertragen ausschliesslich die nach lokaler Datenschutzprüfung redigierte Vorschau, die du ausdrücklich freigibst.
- Master-Wissen, Profil, Dokumente und Bewerbungsdaten bleiben lokal gespeichert.
- Token- und Nutzungsstatistiken werden lokal gespeichert. Kosten werden nur ausgewiesen, wenn für das konkrete Modell eine verifizierte Preisregel hinterlegt ist; unbekannte Preise werden nicht geschätzt.
- Die aktuellen Startskripte sind lokale Installationshilfen, noch keine eigenständigen Installer ohne Python-/Node.js-Laufzeit.

Weitere Funktions- und Abnahmetests: [TESTING.md](TESTING.md).
