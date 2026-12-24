# Sicherer manueller UX-Test unter Windows

Dieser Ablauf startet den PR-Branch mit einem **eigenen leeren Datenordner und einem eigenen Windows-Schlüsselbund-Namensraum**. Er soll verhindern, dass Tests das bisherige CareerOS-Profil oder die produktiv gespeicherten KI-Schlüssel verändern.

## 1. Lokale Änderungen schützen und Test-Branch holen

In PowerShell ausführen:

```powershell
$ErrorActionPreference = "Stop"
$Git = "C:\Program Files\Git\cmd\git.exe"
$Repo = "C:\Users\Startklar\AI-based-Job-search"
$Branch = "feature/ux-onboarding-settings-ikigai"

Set-Location $Repo
$changes = & $Git status --porcelain
if ($LASTEXITCODE -ne 0) { throw "Git-Status konnte nicht gelesen werden." }
if ($changes) {
    throw "Es gibt lokale Änderungen. Nicht umschalten: zuerst sichern oder committen."
}

& $Git fetch origin
if ($LASTEXITCODE -ne 0) { throw "Git-Fetch fehlgeschlagen." }

& $Git show-ref --verify --quiet "refs/heads/$Branch"
if ($LASTEXITCODE -eq 0) {
    & $Git switch $Branch
    if ($LASTEXITCODE -ne 0) { throw "Wechsel auf den Test-Branch fehlgeschlagen." }
    & $Git pull --ff-only origin $Branch
    if ($LASTEXITCODE -ne 0) { throw "Der Test-Branch konnte nicht fast-forward aktualisiert werden." }
} else {
    & $Git switch --track "origin/$Branch"
    if ($LASTEXITCODE -ne 0) { throw "Der Remote-Test-Branch konnte nicht ausgecheckt werden." }
}

& $Git log -1 --oneline
if ($LASTEXITCODE -ne 0) { throw "Commit-Prüfung fehlgeschlagen." }
```

## 2. Isolierte Testumgebung starten

Im selben PowerShell-Fenster ausführen. Diese Variablen gelten nur für dieses Fenster und seine gestarteten Prozesse; es werden keine dauerhaften Windows-Umgebungsvariablen verändert.

```powershell
$env:CAREEROS_DATA_DIR = Join-Path $env:LOCALAPPDATA "CareerOS-UX-Test"
$env:CAREEROS_KEYRING_SERVICE = "careeros-ux-test"
Remove-Item Env:OPENAI_API_KEY, Env:ANTHROPIC_API_KEY, Env:GEMINI_API_KEY -ErrorAction SilentlyContinue

New-Item -ItemType Directory -Force -Path $env:CAREEROS_DATA_DIR | Out-Null
.start-windows.bat
```

Der erste Start legt im Ordner `%LOCALAPPDATA%\CareerOS-UX-Test` eine frische Testdatenbank und einen eigenen Dokumentenordner an. Die KI-Schlüssel werden unter dem separaten Schlüsselbund-Namen `careeros-ux-test` gespeichert. Bestehende CareerOS-Daten und produktive Schlüsselbund-Einträge unter `careeros` bleiben dadurch getrennt.

Wenn das Dashboard geöffnet ist, für den Test nur synthetische Daten verwenden. Keine echten Bewerbungsunterlagen oder persönlichen Dokumente in die Testinstanz importieren.

## 3. Testaufgaben

1. **Karrierepfad:** `http://127.0.0.1:3000/karrierepfad` öffnen. Beispieldaten eintragen, vor/zurück wechseln und abschliessen. Prüfen, dass anschliessend die KI-Onboarding-Seite erscheint.
2. **Ikigai:** Alle vier Reflexionsfelder ausfüllen. Prüfen, ob die Fragen verständlich sind und nicht wie ein Test oder eine Diagnose wirken.
3. **KI-Links:** ChatGPT, Claude und Gemini öffnen. Browser-Link und technische CareerOS-API-Verbindung müssen klar unterschieden sein.
4. **Verbindungsstatus:** Ohne echten API-Schlüssel prüfen, ob „Nicht verbunden“ verständlich ist. Für einen Reset-Test kann optional ein ausdrücklich ungültiger Testwert wie `ux-reset-test-key-123456` gespeichert werden. Die anschliessende API-Prüfung muss dann erwartungsgemäss fehlschlagen; es darf kein Status „Verbindung geprüft“ erscheinen. Niemals einen echten privaten Schlüssel mit uns teilen.
5. **Text einfügen:** Unter Einstellungen → Master-Wissen einen synthetischen Beispieltext per Strg+V und über die Zwischenablage-Schaltfläche einfügen, ändern und speichern.
6. **Navigation:** Von Dashboard, Jobs, Bewerbungen, Recherche und Master-Wissen die Einstellungen oben rechts öffnen.
7. **Reset:** In den Einstellungen exakt `EINSTELLUNGEN ZURÜCKSETZEN` eingeben. Prüfen, dass die Einstellungen zurückgesetzt, KI-Freigaben aufgehoben und Test-Schlüssel aus dem separaten Test-Schlüsselbund entfernt wurden. Die Testdatenbank darf bestehen bleiben; die persönliche Hauptdatenbank wird nicht berührt.

## 4. Ergebnis notieren

Für jeden Schritt festhalten:
- **OK** – Aufgabe ohne Hilfe erledigt.
- **Unklar** – Beschriftung, Status oder nächste Aktion war nicht verständlich.
- **Fehler** – Funktion reagiert nicht oder zeigt ein falsches Ergebnis.

Bei einem Problem bitte die Seite, die genaue Aktion und den angezeigten Fehlertext notieren. Keine API-Schlüssel, persönlichen Dokumente oder vertraulichen Bewerbungsdaten in Screenshots oder Rückmeldungen aufnehmen.

## 5. Testinstanz beenden

CareerOS im PowerShell-Fenster mit `Ctrl+C` beenden. Danach in demselben Fenster:

```powershell
Remove-Item Env:CAREEROS_DATA_DIR -ErrorAction SilentlyContinue
Remove-Item Env:CAREEROS_KEYRING_SERVICE -ErrorAction SilentlyContinue
```

Die Testdaten bleiben im Ordner `%LOCALAPPDATA%\CareerOS-UX-Test` und können bei einem weiteren Test wiederverwendet werden. Die normale CareerOS-Instanz verwendet weiterhin ihren bisherigen Standard-Datenordner und den Schlüsselbund-Namen `careeros`.
