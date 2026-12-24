# CareerOS — Design Direction

## Visuelle Leitidee
CareerOS soll sich wie ein hochwertiges persönliches Karriere-Cockpit anfühlen: ruhig, fokussiert, vertrauenswürdig und menschlich. Die Oberfläche priorisiert Lesbarkeit und schnelle Orientierung statt dekorativer Effekte. Das bestehende Evergreen-/Salbei-Farbsystem bleibt die erkennbare Markenbasis.

## Referenzprinzipien
- **Savee:** kuratierte visuelle Ordnung, klare Such- und Filtermöglichkeiten, Tags als Orientierung und ruhige Präsentation vieler Einträge. Keine Savee-Assets oder UI-Kopien übernehmen.
- **MotionSites:** moderne Dashboard-Komposition, bewusst gesetzte Kontrastflächen, prägnante Typografie, grosse aber zurückhaltende Kennzahlen, hochwertige Karten und sparsame Animationen. Konkrete Vorlagen oder Code nur gemäss den dokumentierten Nutzungsrechten und nach technischer Sicherheitsprüfung übernehmen.

## Gestalterische Regeln
- **Farbwelt:** warmes Off-White als Arbeitsfläche, tiefes Evergreen für Navigation und primäre Aktionen, Salbei/Mint für positive Zustände, dunkles Graphit für Text. Farbe signalisiert Status; sie ist nicht nur Dekoration.
- **Typografie:** klare Hierarchie aus Seitentitel, Abschnittstitel, Kartenüberschrift und Metadaten. Zahlen und Statuswerte dürfen visuell hervortreten; Fliesstext bleibt gut lesbar.
- **Layout:** konsistentes Raster, grosszügige Abstände, stabile Seitenbreite, klare Sidebar und eine responsiv nutzbare Inhaltsfläche. Wichtige Aktionen bleiben erwartbar und erreichbar.
- **Karten:** subtile Linien und Schatten, klare Gruppierung, differenzierte Dichte. Job- und Firmenkarten priorisieren Rolle/Name, Passung, Ort, Quelle und Aktualität.
- **Interaktion:** kleine Hover-/Focus-Zustände und kurze Übergänge; Animationen unterstützen Orientierung und Feedback. Keine dauerhaft bewegten Hintergründe, kein unnötiger 3D-Effekt in datenintensiven Ansichten.
- **Barrierefreiheit:** sichtbare Tastatur-Fokuszustände, ausreichender Kontrast, semantische Bedienelemente, reduzierte Bewegung bei `prefers-reduced-motion`, keine Statusinformation ausschliesslich über Farbe.
- **Datenvertrauen:** Quellen, Aktualität, Verifikation, Unsicherheit und Offline-Zustand werden verständlich und unaufdringlich dargestellt.
- **KI-Bewertungen:** KI-Fit (1–10) und persönliche Bewertung (1–5) sind visuell und semantisch klar getrennt. Ein Score wird nie nur über Farbe vermittelt; Begründung, Belege, Konfidenz, Lücken und offene Fragen bleiben erreichbar. Die Datenschutzvorschau zeigt Platzhalter und erkannte Kategorien, nicht die ursprünglichen privaten Werte.
- **Freigabe-UX:** Die grundsätzliche Provider-Freigabe bleibt bestehen, bis der Nutzer sie manuell entkoppelt oder widerruft; sie läuft nicht automatisch ab. Provider-Verbindung und Auftragsauslösung sind getrennt. Anbieter, Modell, zu übertragender Inhalt und mögliche Kosten müssen vor jedem Auftrag erkennbar sein. Jede einzelne externe KI-Aktion wird bewusst gestartet und erfordert eine aktuelle inhaltsbezogene Datenschutzprüfung/Bestätigung. Die PII-Redaktion wird unabhängig von der dauerhaften Freigabe bei jedem Aufruf erneut ausgeführt.
- **Bewerbungsprozess:** Recherche-Output und persönliche Stellenverwaltung sind strikt getrennt. Nur ein manueller Klick auf „Speichern“ übernimmt einen Recherchetreffer in die persönliche Kategorie „Speichern“. Die Kategorien sind „Speichern“, „Im Rennen“, „Zu kontaktieren“, „Angebote“ und „Archiviert“. Sieben Arbeitstage in „Im Rennen“ führen zu „Zu kontaktieren“; nach dem Abhaken eines Follow-ups wird das nächste Datum manuell gesetzt. Nur der Nutzer darf Angebote zuordnen und archivieren; Absagen lösen keine automatische Archivierung aus. Eine separate Aufgabenansicht gruppiert Follow-ups nach „Überfällig“, „Heute“ und „Demnächst“. Historie, Notizen, Kontakte und Follow-ups sind direkt an der jeweiligen Stelle erreichbar. Keine Statusfarbe ohne Textlabel, keine automatische externe Aktion.
- **Deutsch zuerst:** sämtliche UI-Texte sind Deutsch; externe Job-/Firmendaten können Deutsch oder Englisch bleiben.

## Abgrenzung
CareerOS kopiert keine geschützten Marken, Screenshots, Bildwelten, Schriftdateien, Texte oder pixelgenauen Layouts der Referenzseiten. Abstrakte Gestaltungsprinzipien dürfen in eine eigenständige CareerOS-Oberfläche übersetzt werden. Für konkrete Quellcodeübernahmen gelten AGENTS.md und THIRD_PARTY_NOTICES.md.

## Umsetzungshinweis
Bestehende grüne, helle Oberfläche schrittweise verfeinern, nicht pauschal durch ein dunkles Dashboard ersetzen. Jede visuelle Änderung muss responsiv, funktional, barrierearm und mit der lokalen/offline-fähigen Nutzung vereinbar bleiben.
