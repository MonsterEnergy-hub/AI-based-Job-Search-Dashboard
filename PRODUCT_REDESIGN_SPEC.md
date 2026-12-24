# CareerOS – Produkt- und UX-Neuausrichtung

Status: Umsetzungsgrundlage für `feat/careeros-ai-workspace-ikigai`  
Basis: `main` nach PR #44

## Produktziel

CareerOS wird zu einer persönlichen KI-Arbeitsoberfläche für berufliche Orientierung und Stellensuche. Das Dashboard ist der zentrale Arbeitsbereich: Der Nutzer bleibt dort, steuert Suchregeln, arbeitet mit dem KI-Chat und sieht die Ergebnisse. Bestehende Daten und Bewerbungsstände müssen erhalten bleiben.

## 1. Ikigai-Interview und Profil

### Ablauf
- Ein Fragebogen mit Einzelfragen im Interviewmodus; pro Schritt eine Frage, mit Fortschritt, Zurück/Weiter, Entwurfsspeicherung und späterer Fortsetzung.
- Alle Antworten werden strukturiert im bestehenden Karriereprofil gespeichert. Nicht nur ein flüchtiger Chatverlauf.
- Die Antworten werden nach Abschluss erst nach redigierter Vorschau und ausdrücklicher Einwilligung an den ausgewählten, tatsächlich verbundenen KI-Anbieter übergeben. Beruflich relevante Kontextangaben können nach Prüfung einbezogen werden; privater Freitext zu Lebensumständen bleibt lokal.
- Die KI erstellt ein begründetes Profil, kennzeichnet Unsicherheiten und stellt bei unklaren oder widersprüchlichen Antworten gezielte Rückfragen.
- Profil und Auswertung bleiben editierbar und versioniert. Die KI darf Präferenzen nicht unbemerkt überschreiben.

### Inhalt
Die 50 vom Nutzer gelieferten Fragen bilden die inhaltliche Grundlage. Nummerierungsfehler in der Vorlage werden in der UI korrigiert, ohne Fragen stillschweigend zu streichen. Thematische Gruppen:
1. Was begeistert dich? (Interessen)
2. Was kannst du gut? (Stärken)
3. Was ist dir wichtig? (Werte und Motivation)
4. Was braucht die Welt? (Beitrag)
5. Wofür könntest du bezahlt werden? (berufliche Möglichkeiten)
6. Dein ideales Arbeitsleben (Zukunftsbilder)
7. Vertiefung (Entscheidungspräferenzen und Rückblick)

### Demografische und Lebenskontext-Angaben
- Alter bzw. Altersgruppe (freiwillig)
- Wohnort/Region
- Ausbildung und Weiterbildungen
- Berufserfahrung und aktuelle berufliche Situation
- Sprachen
- Mobilität, Pendelbereitschaft und internationale Bereitschaft
- Familiäre Rahmenbedingungen und weitere Lebensumstände, soweit freiwillig und für berufliche Möglichkeiten relevant

Sensible Angaben sind freiwillig, zweckgebunden und jederzeit korrigierbar. Nur notwendige Angaben werden in KI-Anfragen übernommen.

### Auswertung (alle sechs Bereiche)
1. Persönliches Ikigai-Profil
2. Stärken- und Interessenprofil
3. Passende Branchen und Berufsfelder
4. Konkrete Jobtitel und Karrierewege
5. Entwicklungsschritte und Qualifikationslücken
6. Abgleich mit realen Stellenangeboten

Ikigai wird als Reflexionsmodell verwendet, nicht als psychometrische Diagnose oder objektiver Eignungstest.

## 2. Zentrales Dashboard / KI-Arbeitsbereich

- Klick auf KI-Assistent öffnet den zentralen Arbeitsbereich innerhalb des Dashboards; kein unnötiger Seitenwechsel.
- Das Dashboard bleibt der übergeordnete Ort. Der Hauptbereich enthält Chat, Suchsteuerung, Prompt-Auswahl und Stellen-Output.
- Der Chat nutzt den tatsächlich verbundenen Provider und liefert echte Backend-Antworten. Chatnachrichten werden ausdrücklich gesendet; lokale Profil- und Master-Wissensdaten werden nicht automatisch angehängt.
- Chatverläufe werden dauerhaft in der lokalen SQLite-Datenbank gespeichert, sind einzeln wieder aufrufbar und werden nach Aktualität gelistet.
- Für neue KI-Anfragen werden nur die letzten zehn Nachrichten des ausgewählten Gesprächs übertragen; ältere Nachrichten bleiben lokal gespeichert. Kein kompletter Verlauf wird bei jeder Nachricht erneut übertragen.
- Gesprächstitel werden aus der ersten Nachricht abgeleitet; die Historie ist auf 100 Gespräche in der Dashboard-Liste und 200 Nachrichten pro Gespräch begrenzt. Einzelne Chatverläufe können im Dashboard gelöscht werden.
- Langzeitverlauf: Eine lokale, extraktive Zusammenfassung wird fortlaufend in SQLite gehalten. Sie wird ohne zusätzlichen Provider-Aufruf erstellt und gemeinsam mit den letzten zehn Nachrichten als begrenzter Kontext verwendet.
- Jeder Chat kann aus dem Dashboard als Markdown-Datei exportiert werden; die Datei enthält Titel, Zeitstempel, lokale Verlaufskondensation und den gespeicherten Nachrichtenverlauf.
- Die SQLite-Spalte `summary` wird bei bestehenden Installationen additiv migriert; vorhandene Chats und Nutzerdaten bleiben erhalten.
- Recherche und Unternehmen sind in den zentralen Dashboard-Arbeitsbereich übernommen: Unternehmen anlegen, öffentliche ATS-Feeds importieren und letzte Quellenaktivitäten einsehen.
- Die alten Einstiegsrouten `/recherche` und `/unternehmen` leiten nach der Funktionsmigration auf das Dashboard um.

- Die Suchparameter sind direkt im Dashboard über Slider/Controls editierbar und persistent:
  - Ikigai-Passung
  - Fachliche Fähigkeiten und Erfahrung
  - Unternehmenswerte und Kultur
  - Gehalt
  - Standort/Pendeldistanz
  - Remote-/Arbeitsmodell
  - Branche/Tätigkeitsfeld
  - Entwicklungsmöglichkeiten/Karrierepotenzial
- Gewichte werden validiert und sowohl in der Prompt-Erstellung als auch im gewichteten Stellenranking berücksichtigt. Die UI zeigt, wenn die Gewichtung verändert wurde.
- Die KI bewertet acht Suchkriterien separat auf 1–5; das Ranking kombiniert diese Werte mit den persistenten Gewichten.
- Wiederkehrende Muster aus hoch und tief bewerteten Stellen werden als Vorschläge gezeigt. Eine Übernahme in die Suchgewichte benötigt eine ausdrückliche Nutzeraktion.

## 3. Master-Prompts

- Die bisherige Funktion „Suchprompts erstellen“ wird in den KI-Arbeitsbereich integriert.
- Beim Öffnen erscheint eine Auswahl gespeicherter bzw. neu generierter Master-Prompt-Vorlagen.
- Vorlagen berücksichtigen Karriereprofil, kompakte Ikigai-Synthese (statt jedes Mal das Rohinterview vollständig einzufügen), Suchhistorie der letzten 15 bewerteten/analysierten Stellen, Nutzerbewertungen, Kriterien-Scores und aktuell eingestellte Suchgewichte. Freigegebene Master-Wissensquellen bleiben über die bestehende Profil-/Wissensfreigabe geschützt.
- Nutzer kann eine Vorlage auswählen, vollständig ansehen und kopieren.
- Zurück führt ins Dashboard; dort kann der Nutzer den Prompt selbst in den Chat einfügen.
- Die bestehende Versionierung und Profilversionsreferenz der Suchprompts bleiben erhalten.
- Die Slider müssen die nächste Prompt-Generierung tatsächlich beeinflussen, nicht nur optisch reagieren.

## 4. Stellen- und Unternehmensbewertung

Für jede Stelle werden getrennt dargestellt:
- Unternehmens-Fit (Unternehmenskultur, Werte, Umfeld und Ziele)
- Stellen-Fit (Aufgaben, Anforderungen, Erfahrung und Fähigkeiten)
- Ikigai-Fit (Interessen, Stärken, Werte und gewünschter Beitrag)
- Persönliche Nutzerbewertung von 1 bis 5
- nachvollziehbarer Gesamtrang mit Begründung und Unsicherheiten

Ranking: Die Kombination der Kriterien soll die passendsten Stellen priorisieren. Gewichte sind nutzersteuerbar; keine willkürlichen oder nicht erklärten Scores.

### Lernen aus Nutzerfeedback
- Nutzerbewertungen von 1 bis 5 werden pro Stelle gespeichert.
- Ähnliche Stellenbeschreibungen und Aufgabenmuster werden verglichen.
- Wiederkehrende Präferenzen werden als Vorschläge sichtbar gemacht.
- Profiländerungen benötigen Bestätigung oder eine explizite Nutzeraktion.
- Keine stille Profilumschreibung und keine automatische Gleichsetzung von KI-Fit mit persönlicher Präferenz.

## 5. Status und Ergebnisdarstellung

Bestehende Statuswerte exakt beibehalten:
- Archiviert
- Im Rennen
- Kontaktieren
- Interessant

Keine zusätzlichen Statuswerte ohne gesonderte Freigabe. Vorhandene Bewerbungsdaten bleiben erhalten.

Stellenkarte zeigt, soweit vorhanden:
- Rang
- Unternehmen und konkrete Stelle getrennt
- Unternehmens-Fit, Stellen-Fit und Ikigai-Fit
- Begründung, Stärken, Lücken und Unsicherheiten
- Gehalt und Arbeitsmodell, falls belegt
- Original-Link zur konkreten Stellenanzeige
- bestehender Status und Nutzerbewertung

## 6. Navigation und Funktionskonsolidierung

- „Potenzielle Möglichkeiten“ wird in den zentralen KI-Arbeitsbereich integriert.
- „Suchprompts erstellen“ / Master-Prompt-Auswahl wird integriert.
- „Stellen recherchieren“ bzw. „Optimale Stellenrecherche“ wird entfernt, sofern die Funktion redundant ist; zuerst Funktionen und Datenfluss migrieren, danach Navigation/Route entfernen.
- „Unternehmen entdecken“ wird in die Recherche konkreter Stellen integriert. Unternehmensinformationen werden bei Stellen mitgeführt, nicht als isolierter Parallelbereich.
- Bewerbungen und bestehende Status-/Historien-Daten bleiben erhalten.
- Der Dashboard-Bereich „Deine Schritte“ wird durch den tatsächlichen Stellen-Output ersetzt.

## 7. Design

Richtung: Modern AI + Editorial.
- Klare Typografie und starke Informationshierarchie.
- Hochwertige, ruhige Flächen und gut lesbare Datenvisualisierung.
- Subtile, zweckmässige Animationen; Reduced Motion beachten.
- Einheitliche Komponenten, responsive und barrierearm.
- Inspiration aus frei nutzbaren Open-Source-Designsystemen und Komponenten; Lizenzen beachten, keine ungeprüfte Übernahme.
- Keine rein dekorativen Controls: Jeder Slider, Button und Status muss eine echte Funktion haben.

## 8. Sicherheits-, Datenschutz- und Qualitätsanforderungen

- Bestehende Daten und Bewerbungen nicht löschen oder migrieren, ohne explizite, getestete Migration.
- Keine API-Schlüssel, persönlichen Daten oder vollständigen Chatverläufe in Logs.
- KI-Übertragungen transparent machen und bestehende Review-/Redaktions-/Freigabeprozesse respektieren.
- Demografische und familiäre Angaben sind freiwillig und minimiert zu verwenden.
- Jede KI-Bewertung muss belegbare Informationen von Annahmen trennen.
- Bestehende lokale Daten-/Keyring-Isolation und Reset-Funktion nicht beeinträchtigen.

## 9. Akzeptanztests

1. Ikigai-Interview zeigt alle gelieferten Fragen einzeln, mit Fortschritt und Zurück-Funktion.
2. Ein Zwischenstand kann verlassen und später fortgesetzt werden.
3. Antworten werden im Karriereprofil versioniert gespeichert.
4. Abschlussauswertung wird nur nach transparenter Freigabe an einen verbundenen Provider gesendet.
5. Ergebnis enthält alle sechs Auswertungsbereiche und Unsicherheiten.
6. Dashboard-Assistent bleibt im Dashboard-Kontext.
7. Slider sind persistent und verändern tatsächlich die generierten Master-Prompts.
8. Prompt-Auswahl unterstützt Anzeigen, Kopieren und Zurück zum Dashboard.
9. Ranking zeigt Unternehmens-, Stellen- und Ikigai-Fit getrennt.
10. 1–5 Nutzerbewertungen bleiben nach Reload erhalten und können ausgewertet werden.
11. Bestehende Statuswerte bleiben exakt erhalten.
12. Bestehende Bewerbungen, Jobs, Profilinhalte und Einstellungen bleiben erhalten.
13. Entfernte Navigationspunkte sind erst nach erfolgreicher Funktionsmigration entfernt.
14. Keyboard-Navigation, Responsive-Layouts und Reduced Motion sind geprüft.
15. Backend- und Frontend-Tests sowie manueller Windows-Smoke-Test sind erfolgreich.

## 10. Umsetzungsreihenfolge

1. Bestandsaufnahme der Datenmodelle, API-Routen, Jobsuche, Prompt-Generierung und Statuswerte.
2. Ikigai-Fragen-/Antwortschema und persistente Interview-API.
3. KI-Auswertung mit Providerwahl, Datenschutzvorschau und expliziter Freigabe.
4. Dashboard-Arbeitsbereich und persistente Suchgewichte.
5. Prompt-Auswahl und echte Gewichtungsintegration.
6. Getrennte Fit-Scores, Ranking und Feedback-Lernsignale.
7. Navigation konsolidieren und redundante Seiten erst danach entfernen.
8. Designsystem und Responsive-/Accessibility-Überarbeitung.
9. Regression, Datenerhalt, Windows- und macOS-Smoke-Tests.

## Offene technische Grenze
Die aktuelle API bietet Profilverwaltung, Providerverwaltung, Jobbewertung, consent-gesteuerte Ikigai-Synthese, persistenten Dashboard-Chat, getrennte Fit-Scores und gewichtetes Stellenranking. Chatnachrichten liegen lokal in SQLite; für Provider-Aufrufe wird nur ein begrenztes Fenster der letzten zehn Nachrichten verwendet. Master-Prompts nutzen die kompakte Ikigai-Synthese und eine begrenzte Auswahl früherer Stellenbewertungen. Präferenzmuster werden aus wiederholten Bewertungen abgeleitet und nur nach ausdrücklicher Bestätigung übernommen. Die vollständige Migration der redundanten Navigationsbereiche bleibt offen.
