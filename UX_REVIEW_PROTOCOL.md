# CareerOS — UX-Prüfprotokoll und Nutzertestplan

## Zweck

Dieses Protokoll macht die gestalterische und inhaltliche Qualitätssicherung nachvollziehbar. Die Perspektiven sind strukturierte Prüflinsen, keine Behauptung, dass externe Psychologinnen, Psychologen oder unabhängige Senior-Experten tatsächlich an der Entwicklung beteiligt waren. Eine simulierte Expertenprüfung ersetzt keine empirische Studie und keinen Test mit realen Nutzern.

## Designgrundlage

- Nielsen Norman Group: [10 Usability Heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) — sichtbarer Systemstatus, Sprache der Nutzer, Kontrolle und Rückgängigmachen, Konsistenz, Fehlerprävention, Wiedererkennen statt Erinnern, Effizienz, reduzierte visuelle Überlastung, verständliche Fehlerbehandlung und Hilfe.
- Nielsen Norman Group: [Progressive Disclosure](https://www.nngroup.com/articles/progressive-disclosure/) — häufige Aufgaben zuerst zeigen; seltene und fortgeschrittene Optionen an einer klar bezeichneten Stelle anbieten.
- W3C: [WCAG 2.2](https://www.w3.org/TR/WCAG22/) — Tastaturbedienbarkeit, Fokusdarstellung, verständliche Beschriftungen, ausreichende Zielgrössen und Alternativen zu Drag-and-drop.
- Bewegungen bleiben kurz und funktional. `prefers-reduced-motion` wird respektiert; Animationen vermitteln Zustandswechsel, Hierarchie oder Feedback und sind kein Selbstzweck.
- MotionSites dient als Inspiration für ruhige Dashboard-Komposition, prägnante Typografie, gezielte Kontrastflächen und zurückhaltende Motion. Savee inspiriert die kuratierte Ordnung, visuelle Gruppierung und klare Informationshierarchie. Es werden keine fremden Assets, Markenbestandteile oder pixelgenauen Layouts kopiert.

## Prüfperspektiven

| Perspektive | Prüfabsicht | Leitfragen |
|---|---|---|
| Medienpsychologie | Wahrnehmungsaufwand, Orientierung, Vertrauen und Informationsdichte | Erkennt man die nächste Aktion? Sind Status und Risiken verständlich? Wird unnötige kognitive Belastung vermieden? |
| Berufs- und Laufbahnpsychologie | Selbstreflexion und realistische berufliche Orientierung | Werden Interessen, Stärken, Werte und Rahmenbedingungen getrennt erfasst? Vermeidet die Anwendung Diagnosen und vorschnelle Schlussfolgerungen? |
| Arbeits- und Organisationspsychologie | Arbeitsumfeld, Motivation und nachhaltige Passung | Werden Autonomie, Zusammenarbeit, Entwicklung, Stabilität und Wirkung als persönliche Präferenzen behandelt? |
| Sozialpsychologie | Teamkontext und Zusammenarbeit ohne Stereotype | Werden Teamsituationen und soziale Präferenzen reflektiert, ohne geschützte Merkmale zur Auswahl zu verwenden? |
| Kommunikationspsychologie | Verständliche, respektvolle und handlungsorientierte Sprache | Sind Schaltflächen eindeutig? Erklären Hinweise die Konsequenz und den nächsten Schritt? |
| Senior UX Research | Aufgabenablauf und beobachtbare Verständlichkeit | Finden Erstnutzer die gewünschte Funktion ohne Zuruf? Wo zögern oder irren sie? |
| Senior UX/UI und Product Design | Informationsarchitektur und visuelle Konsistenz | Sind Navigation, Abstände, Buttons, Typografie, Karten und Zustände systematisch? |
| Senior Software Development | technische Integrität und Datenfluss | Bleiben API-Verträge, Datenpersistenz, Datenschutz-Gates und bestehende Workflows intakt? |
| Accessibility | Bedienbarkeit für unterschiedliche Fähigkeiten | Funktionieren Tastatur und Fokus? Sind Kontraste, Labels, Fehlermeldungen und reduzierte Bewegung ausreichend? |
| Nutzerperspektive | tatsächlicher Nutzen und emotionale Reibung | Kann eine Person ihre Aufgabe ohne Vorwissen erledigen und versteht sie, was als Nächstes passiert? |

## Ikigai-Prüfung

Die vier Reflexionsfelder werden als offene Fragen behandelt:
1. Was gibt mir Energie und Freude?
2. Welche Fähigkeiten setze ich ein und wodurch sind sie belegt?
3. Welchen Beitrag möchte ich leisten und welche Probleme interessieren mich?
4. Welche Tätigkeiten möchte ich beruflich anbieten und wirtschaftlich tragen?

Zusätzliche Arbeitswerte und Rahmenbedingungen werden separat erfasst. Antworten sind veränderbare Präferenz- und Motivationssignale, keine Faktenbeweise, klinische Einschätzung oder Eignungsdiagnostik. Ein einzelner Wert darf keine stille Profiländerung oder automatische Jobentscheidung auslösen.

## Aufgaben für moderierte Nutzertests

Die Moderatorin / der Moderator erklärt die Oberfläche nicht vorab. Beobachtet werden Zeit bis zur ersten Aktion, Fehlklicks, Rückfragen, Abbrüche, selbstständige Korrektur und Verständnis der Rückmeldungen.

1. **Karrierepfad:** Als Erstnutzer den geführten Karrierepfad ausfüllen, einen Schritt zurückgehen, eine Angabe ändern und den Pfad abschliessen.
2. **Ikigai:** Die vier Fragen in eigenen Worten erklären und eine Antwort bearbeiten. Prüfen, ob klar ist, dass es keine Diagnose oder Bewertung ist.
3. **KI-Anbieter:** ChatGPT, Claude oder Gemini im Browser öffnen; den Unterschied zwischen Browser-Link und API-Verbindung erklären; einen API-Schlüssel nur dann hinzufügen, wenn ein Testkonto und eine sichere Testumgebung verwendet werden.
4. **Verbindungsprüfung:** Eine erfolgreiche und eine fehlgeschlagene API-Prüfung unterscheiden. Prüfen, ob Fehlermeldungen eine verständliche nächste Handlung anbieten.
5. **Einstellungen zurücksetzen:** Einen Reset mit absichtlich falscher Bestätigung versuchen, anschliessend korrekt zurücksetzen. Profil, Ikigai, Bewerbungen und Wissensdokumente müssen erhalten bleiben; verwaltete API-Schlüssel und bearbeitete Gremiums-/Regelkonfigurationen gehen auf Standard zurück; KI-Freigaben von Profil und Wissensquellen werden aufgehoben, die Inhalte bleiben erhalten.
6. **Text einfügen:** Text per Tastatur, Zwischenablage-Schaltfläche und Datei-Upload einfügen; Text vor dem Speichern ändern und die Datenschutz-Hinweise verstehen.
7. **Navigation:** Von Dashboard, Recherche, Bewerbungen und Master-Wissen die Einstellungen oben rechts öffnen und wieder zur Ausgangsseite zurückkehren.
8. **Responsive Bedienung:** Die Kernaufgaben bei schmalem Fenster und mobiler Breite erledigen.

## Technische Regression

- Frontend: TypeScript-/ESLint-Prüfung und Produktions-Build.
- Backend: bestehende Tests plus Reset-Test mit isolierter Datenbank.
- Reset darf ausschliesslich Anwendungskonfiguration und im Schlüsselbund verwaltete Provider-Schlüssel verändern. Umgebungsvariablen sind extern verwaltet und werden nicht entfernt.
- Browser-Link, gespeicherter API-Schlüssel und erfolgreicher Verbindungstest sind drei getrennte Zustände.
- Profil- und Wissensinhalte bleiben lokal; KI-Übertragungen erfolgen nicht durch das Onboarding.
- Tastaturfokus, reduzierte Bewegung, Formlabels und Fehlermeldungszustände manuell prüfen.

## Freigabekriterien

- Keine kritische Regression und keine unerwartete Datenlöschung.
- Alle Kernaufgaben sind ohne mündliche Erklärung durchführbar.
- Keine irreführende Darstellung einer automatischen Kontoanmeldung.
- Keine falsche Aussage, dass ein gespeicherter API-Schlüssel bereits erfolgreich getestet wurde.
- Keine unzugänglichen Pflichtaktionen oder ausschliesslich farblich vermittelten Status.
- Echte Nutzertests werden getrennt von simulierten Experten-Reviews dokumentiert; Probleme erhalten Schweregrad, Evidenz, Änderung und erneuten Test.
