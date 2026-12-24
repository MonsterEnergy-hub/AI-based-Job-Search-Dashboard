# CareerOS – Testhandbuch

Dieses Handbuch beschreibt den aktuellen lokalen Entwicklungs- und Abnahmestand. Externe KI-Tests können API-Kosten verursachen und sind deshalb optional; die automatisierten Tests verwenden Mock-Antworten und senden keine persönlichen Daten an Provider.

## 1. Voraussetzungen und Start

- Python 3.11 oder neuer
- Node.js 20 oder neuer
- Internet beim ersten Start für Paketinstallation; später zusätzlich für KI-Anbieter, Modelllisten, ATS-Importe und Recherche

macOS: Im Projektordner `./launch.command` ausführen.
Windows: `start-windows.bat` doppelklicken.
Manueller Start und Fehlerdiagnose: [INSTALLATION_MACOS.md](INSTALLATION_MACOS.md).

Die Startskripte binden Backend und Frontend ausschliesslich an `127.0.0.1`. Die GitHub-Actions-Workflows prüfen den macOS- und Windows-Start mit Smoke-Tests. Windows wird mit PowerShell 5.1 und 7 geprüft; der Test startet den echten Einstieg `start-windows.bat`, der das Skript vor dem Start selbst auf Syntaxfehler prüft.

## 2. Aktuelle Funktionsbereiche

- Karriereprofil mit Zielrollen, Präferenzen, Ikigai und Likert-Signalen.
- Lokale Master-Wissensbasis für CVs, Arbeitszeugnisse, Projekte und manuelle Inhalte; editierbares KI-Gremium und Master-Regeln.
- Suchprompt-Generator sowie öffentliche Greenhouse-, Lever- und Ashby-Importe.
- Bewerbungsmanagement mit den Statusgruppen Speichern, Im Rennen, Zu kontaktieren, Angebote und manuell Archiviert.
- Separate KI-Passungsbewertung (1–10) und persönliche Bewertung (1–5).
- KI-Verbindungen zu OpenAI, Anthropic und Gemini, dynamische Modelllisten, Datenschutzvorschau und einmalige Freigabe je Provider-Anfrage.
- Evidenzbasierte CV-Optimierung in der Sprache des Ausgangs-CV, lokale Entwurfsbearbeitung und DOCX-Export mit ausdrücklich bestätigter Wiederherstellung persönlicher Platzhalter.
- Lokale Backups, Wiederherstellung, Export und Datenlöschung.
- Lokale KI-Verbrauchsstatistik ohne Speicherung von Prompts, Dokumentinhalten oder API-Schlüsseln.

## 3. Automatisierte KI-Effizienz-Prüfungen

Die neun Effizienzpunkte werden mit folgenden Schutzmechanismen umgesetzt und getestet:

1. **Gemeinsame Prompt-Orchestrierung:** einheitliche Prompt-Aufbereitung und Tokenbudgets für Stellenbewertung und CV-Optimierung.
2. **Lokale Kontextauswahl:** freigegebene Master-Wissensquellen werden anhand der Zielrolle/Stellenbeschreibung lokal nach Relevanz ausgewählt.
3. **Keine pauschale Vollübertragung:** das vollständige Quelldokument bleibt lokal; an den Provider gehen die vollständigen für die Aufgabe nötigen Kerninformationen plus wortgetreue relevante Wissensauszüge.
4. **Prompt-Caching:** stabile Profil-/Gremiums-/Regelpräfixe werden von dynamischen Stellen- und CV-Daten getrennt. Anthropic erhält für ausreichend grosse stabile Präfixe einen expliziten ephemeren Cache-Marker; OpenAI nutzt unterstütztes automatisches Prefix-Caching; Gemini nutzt best-effort implizites Caching. Cache-Treffer werden nicht garantiert.
5. **Qualitätsorientierte Modellwahl:** die Modell-Empfehlung priorisiert leistungsfähige Modellfamilien; sie wählt nicht standardmässig das billigste Modell. Die manuelle Modellwahl bleibt möglich.
6. **Messung:** Provider, Modell, Aufgabe, Input-/Output-/Cache-Tokens und Laufzeit werden lokal aggregiert. Versionierte Standardpreise für exakt erkannte Anthropic-Modelle werden als USD-Schätzung erfasst. Andere Provider und unbekannte Modell-/Cache-Abrechnungsfälle bleiben ohne Kostenschätzung.
7. **Keine blinde Kürzung:** Tokenbudgets werden vor dem Provider-Aufruf geprüft. Bei Überschreitung wird die Anfrage blockiert, statt Belege still zu entfernen.
8. **Qualitätsbenchmark:** synthetische, nicht personenbezogene Testdaten prüfen, dass wichtige Belege in der ausgewählten Wissensbasis erhalten bleiben. Das ist ein Retrieval-/Evidence-Coverage-Test, kein Ersatz für einen späteren kontrollierten Live-A/B-Test mit freigegebenen Testdaten.
9. **Datenschutz bleibt bindend:** lokale PII-Redaktion, vollständige Vorschau, ausdrückliche Zustimmung, einmalige Digest-Freigabe und lokale Speicherung bleiben vor jedem Provider-Aufruf bestehen.

## 4. Manuelle Abnahme

### A. Start und lokale Speicherung
- [ ] Startskript erkennt Python- und Node-Versionen korrekt.
- [ ] Backend-Healthcheck unter `http://127.0.0.1:8000/api/health` antwortet.
- [ ] Dashboard unter `http://127.0.0.1:3000` öffnet sich.
- [ ] Nach Beenden und erneutem Start sind lokale Profildaten vorhanden.
- [ ] Ein Startfehler zeigt eine verständliche Meldung und beendet keine fremden Prozesse.

### B. Karriereprofil und Master-Wissen
- [ ] Profil mit synthetischen Testdaten speichern und neu laden.
- [ ] CV, Arbeitszeugnis und Projektdokument hochladen.
- [ ] Datenschutzprüfung und manuelle Freigabe jeder Wissensquelle testen.
- [ ] Nicht freigegebene bzw. deaktivierte Quellen werden nicht an KI-Aufgaben übergeben.
- [ ] Gremiumsmitglieder und Master-Regeln ändern; neue Vorschau muss die aktuellen Regeln verwenden.

### C. Stellenbewertung
- [ ] Teststelle importieren und öffnen.
- [ ] Provider und Modell auswählen; die qualitätsorientierte Empfehlung wird vorausgewählt.
- [ ] Redigierte Vorschau prüfen; private Kennungen dürfen nicht enthalten sein.
- [ ] Vorschau bestätigen und KI-Bewertung starten.
- [ ] KI-Fit 1–10 und persönliche Bewertung 1–5 bleiben getrennt.
- [ ] Eine geänderte Stelle oder Wissensbasis macht eine alte Freigabe ungültig.
- [ ] Dieselbe Freigabe kann nicht ein zweites Mal verwendet werden.

### D. CV-Optimierung
- [ ] Einen freigegebenen CV als Quelle wählen und Zielrolle angeben.
- [ ] Prüfen, dass die Sprache des Ausgangs-CV erhalten bleibt.
- [ ] Belege müssen wortgetreu aus CV oder freigegebenem Master-Wissen stammen.
- [ ] Unbelegte oder erfundene Fakten dürfen nicht als Vorschlag erscheinen.
- [ ] Vorschläge lokal bearbeiten und speichern.
- [ ] DOCX mit Platzhaltern exportieren.
- [ ] Persönliche Daten nur nach separater ausdrücklicher Bestätigung wiederherstellen.

### E. KI-Effizienz und Datenschutz
- [ ] Für identische stabile Profile/Gremien-/Regelkontexte bleibt der stabile Prompt-Präfix gleich; Stellen- und CV-Daten bleiben im dynamischen Teil.
- [ ] Anthropic-Cache-Marker wird nur bei ausreichend grossem stabilen Präfix gesetzt.
- [ ] Provider-Usage mit Cache-Tokens wird korrekt normalisiert; fehlende Usage wird als Schätzung gekennzeichnet.
- [ ] Eine Eingabe oberhalb des Tokenbudgets wird blockiert und nicht gekürzt oder gesendet.
- [ ] Retrieval-Benchmark erhält alle als kritisch markierten synthetischen Belege.
- [ ] Dashboard zeigt Nutzungsdaten nach Aufgabe, Provider und Modell.
- [ ] Datenbank und API-Antworten enthalten keine Prompt- oder Dokumentinhalte und keine API-Schlüssel.
- [ ] Unbekannte Modellpreise führen zu keiner erfundenen Kostenangabe; die Anzeige weist aus, wie viele Anfragen tatsächlich bepreist werden konnten.

### F. Offline-Verhalten und Netzwerkgrenze
- [ ] Internet trennen: lokale Daten bleiben einsehbar.
- [ ] Provider-/Recherche-Aufruf zeigt einen verständlichen Verbindungsfehler.
- [ ] Von einem zweiten Gerät im WLAN ist `127.0.0.1` des Rechners nicht erreichbar.
- [ ] Neustart und Backup/Wiederherstellung erhalten lokale Daten.

## 5. Grenzen der Tests

- CI-Mocks prüfen API-Verträge, Datenvalidierung, Datenschutz und Fehlerpfade, nicht die tatsächliche Qualität eines konkreten Provider-Modells.
- Prompt-Caching ist provider- und modellabhängig. Ein Cache-Marker bzw. stabiler Präfix garantiert keinen Cache-Treffer.
- Modellpreise und Tarifdetails können sich ändern. Eine Kostenschätzung ist nur zulässig, wenn Modell-ID, Abrechnungsart und alle nötigen Tokenzähler exakt abgedeckt sind.
- Die Windows-/macOS-Smoke-Tests sind automatisierte Runner-Tests. Ein abschliessender Test auf deinem eigenen Laptop bleibt vor der Freigabe der lokalen Version nötig.


### G. CareerOS UX-Redesign, Karrierepfad und Einstellungen
- [ ] Geführten Karrierepfad mit neuen und bereits vorhandenen Profildaten öffnen; vorhandene Daten müssen vorausgefüllt bleiben.
- [ ] Alle fünf Schritte vor- und zurückgehen; Eingaben dürfen beim Wechsel nicht verloren gehen.
- [ ] Vier Ikigai-Felder ausfüllen und speichern; sie müssen im Profil unter `ikigai` lokal erhalten bleiben.
- [ ] Prüfen, dass Ikigai-Fragen als Reflexion und nicht als Diagnose/Eignungstest beschrieben werden.
- [ ] Nach erfolgreichem Abschluss direkt auf der KI-Onboarding-Seite landen.
- [ ] ChatGPT-, Claude- und Gemini-Links öffnen den jeweiligen Browserdienst. Sie dürfen nicht als bereits mit CareerOS verbunden dargestellt werden.
- [ ] API-Schlüssel über den lokalen Schlüsselbund verbinden und Verbindungstest ausführen; ein gespeicherter, aber ungeprüfter Schlüssel muss anders bezeichnet sein als eine erfolgreich getestete Verbindung.
- [ ] Auf Dashboard und Unterseiten den Einstellungen-Zugang oben rechts öffnen.
- [ ] Text im Master-Wissen per Tastatur, Zwischenablage-Schaltfläche und Datei-Upload hinzufügen; Zeichenzahl, Status und Datenschutz-Hinweis prüfen.
- [ ] Einstellungen mit falscher Bestätigung zurücksetzen: keine Änderung darf erfolgen.
- [ ] Einstellungen mit korrekter Bestätigung zurücksetzen: verwaltete Schlüsselbund-Einträge sowie Gremiumsrollen und Master-Regeln werden auf Standard gesetzt.
- [ ] Nach dem Einstellungs-Reset müssen Karriereprofil, Ikigai, Bewerbungen und Master-Wissensdokumente unverändert vorhanden sein; Profil- und Dokumentfreigaben für KI müssen aufgehoben sein und vor einer neuen Übertragung erneut bestätigt werden.
- [ ] API-Schlüssel aus Umgebungsvariablen werden als extern verwaltet angezeigt und durch den Reset nicht entfernt.
- [ ] Responsive Layout, Tastaturfokus, sichtbare Statusmeldungen und reduzierte Animationen bei `prefers-reduced-motion` prüfen.

Automatisierte Regression für den Backend-Reset: `python -m pytest backend/tests/test_settings.py`. Für das Frontend werden TypeScript-/ESLint-Prüfung und Produktions-Build durch den CI-Workflow ausgeführt. Moderierte Tests mit echten Personen sind separat zu protokollieren; sie werden durch CI oder simulierte Expertenperspektiven nicht ersetzt.
