# AGENTS.md — Arbeitsregeln für Coding Agents

## Verbindliche Grundlage
Vor jeder Änderung MASTER_SPECIFICATION.md, ARCHITECTURE.md und DEVELOPMENT_ROADMAP.md lesen. Die Master Specification ist die Produktquelle der Wahrheit.

## Arbeitsweise
- Repository und bestehenden Code zuerst inspizieren; keine Dateien oder Funktionen erfinden, ohne den Ist-Zustand zu prüfen.
- In kleinen, überprüfbaren vertikalen Schritten implementieren. Keine grossen ungetesteten Umbauten.
- Vorhandene funktionierende Module nicht unnötig ersetzen.
- Nach jedem Schritt passende Tests ausführen und Ergebnisse dokumentieren.
- Architekturentscheidungen und Abweichungen in ARCHITECTURE.md festhalten.
- UI-Texte ausschliesslich Deutsch; Quellinhalte dürfen Deutsch oder Englisch sein.
- Keine Fake-Ergebnisse als echte Jobs oder Firmen ausgeben. Seed-/Mockdaten sichtbar kennzeichnen.
- Keine erfundenen CV-Fakten. Originaldokumente nie überschreiben.
- Keine CAPTCHA-/Login-/Anti-Bot-/Rate-Limit-Umgehung.
- Keine automatische Bewerbung, E-Mail, Profiländerung oder sonstige externe Aktion ohne explizite Nutzerfreigabe.
- API-Keys, CVs, private Daten, lokale Datenbanken und .env-Dateien niemals committen.
- Datenbankzugriffe validieren; Agentenausgaben über kontrollierte Backend-Funktionen persistieren.
- Fehler, Unsicherheiten, Quellen und Zeitstempel sichtbar machen.
- Datenschutz: externe Übermittlung persönlicher Dokumente transparent machen und Zustimmung einholen.
- Keine personenbezogenen Identifikatoren an KI-Anbieter senden. Vor jedem externen KI-Aufruf muss `app.services.privacy` verwendet werden; Provider-Payloads dürfen nur manuell geprüfte, bereinigte Texte enthalten. Nicht automatisch erkannte Namen/Adressen müssen explizit markierbar sein. Bei fehlender Prüfung oder erkannten Restdaten abbrechen (fail closed).
- Niemals die Platzhalter-Rückauflösung oder echte persönliche Werte in Provider-Payloads aufnehmen. Die Rückauflösung erfolgt ausschliesslich lokal und nur nach Nutzeraktion.
- Frontend und Backend ausschliesslich an `127.0.0.1` binden. Keine `0.0.0.0`-/LAN-Bindung. Änderungen an Startskripten müssen die Loopback-Regel mit Tests absichern.
- Loopback-Bindung schützt andere WLAN-Geräte, nicht vor Schadsoftware oder Prozessen desselben lokalen Benutzerkontos. Vor Produktfreigabe zusätzliche lokale API-Authentifizierung implementieren.

## Branch-, Pull-Request- und Merge-Regeln
- Neue Features und grössere Änderungen in kurzen, thematisch klar abgegrenzten Branches entwickeln und über Pull Requests nach `main` übernehmen.
- `main` soll jederzeit den letzten integrierten, CI-geprüften Stand enthalten; unfertige oder nicht getestete Änderungen gehören nicht direkt in `main`.
- Ein Pull Request darf erst gemergt werden, wenn die relevanten CI-Prüfungen erfolgreich sind, die Änderung fachlich geprüft wurde und erforderliche manuelle Plattformtests dokumentiert sind.
- Grosse oder Major-Abhängigkeitsupdates einzeln bzw. in klar abgegrenzten Gruppen prüfen. Nicht mehrere Major-Upgrades allein aufgrund eines grünen CI-Laufs übernehmen.
- Einen Branch erst löschen, nachdem sein Pull Request erfolgreich in `main` gemergt wurde. Offene, fehlgeschlagene, blockierte oder noch nicht geprüfte Branches bleiben bestehen.
- Nach dem Merge den Stand von `main` erneut prüfen und die Branches der tatsächlich gemergten Pull Requests löschen. Niemals den Default-Branch `main` löschen.

## Design-Referenzen und Nutzungsrechte
- Savee (https://savee.com/) ist eine Inspirationsquelle für kuratierte visuelle Sammlungen, Tags, Suche und klare Informationshierarchie. Nur abstrakte Designprinzipien übernehmen; keine Savee-Inhalte, Bilder, Medien, Marken oder Website-Bestandteile kopieren oder scrapen.
- MotionSites (https://www.motionsites.ai/) ist eine Quelle für Dashboard-, Layout- und Motion-Inspiration. Konkreten Quellcode oder Prompts nur übernehmen, wenn der jeweilige Inhalt tatsächlich zugänglich ist und die für diesen Inhalt geltende Lizenz bzw. MotionSites-Nutzungsberechtigung die Nutzung erlaubt. Kostenpflichtige Inhalte nicht als kostenlos behandeln.
- MotionSites erlaubt gemäss den zum Prüfzeitpunkt veröffentlichten Nutzungsbedingungen das Kopieren und Verändern von Prompttext und Quellcode für eigene Projekte, untersagt aber die Weitergabe/Weiterveröffentlichung des Prompttexts oder Quellcodes selbst. Die Rechte gelten nur für Inhalte, auf die der jeweilige Nutzer rechtmässig Zugriff hat. Vor jeder Übernahme konkrete Lizenz, Planstatus, Bedingungen und Code prüfen.
- Bei übernommenem Code notwendige Copyright-/Lizenzhinweise erhalten; Herkunft, konkrete Vorlage, Datum, Umfang der Übernahme und Änderungen in THIRD_PARTY_NOTICES.md dokumentieren.
- Keine Marken, Screenshots, Bildmaterial, Schriften, Videos oder sonstigen Assets aus Referenzseiten in CareerOS übernehmen, solange dafür keine separate ausdrückliche Lizenz vorliegt.
- Gestalterische Inspiration ist keine Erlaubnis zur pixelgenauen Nachbildung. CareerOS behält eigene Informationsarchitektur, Texte, Komponenten und Markenidentität.

## Open-Source-Code und Drittanbieter-Abhängigkeiten
- Kostenlose und quelloffene Lösungen bevorzugen, wenn Qualität, Sicherheit, Lizenz und Wartbarkeit passen. Keine unnötigen kostenpflichtigen Abhängigkeiten einführen.
- Vor Übernahme Lizenzdatei und Abhängigkeiten prüfen; niemals Code aus Repositories ohne klar identifizierte, kompatible Lizenz kopieren.
- Bei Copyleft-Lizenzen (z. B. AGPL) vor direkter Übernahme Lizenzfolgen prüfen. Im Zweifel nur als Inspiration/Referenz nutzen und keinen Code kopieren.
- Herkunft, Version/Commit, Lizenz, Zweck und Entscheidung in THIRD_PARTY_NOTICES.md dokumentieren.
- Repository-Herkunft, Maintainer, Release-Historie, offene Security Advisories und bekannte CVEs prüfen.
- Abhängigkeiten und transitive Abhängigkeiten vor Installation prüfen. Für Python bevorzugt pip-audit/OSV, für Node.js npm audit/OSV und Lockfile-Prüfung einsetzen.
- Auf verdächtige Installationsskripte, Typosquatting, ungewöhnliche Netzwerkzugriffe, obfuskierte Payloads, kompromittierte Releases und nicht nachvollziehbare Binaries achten. Prüfsummen/Signaturen und Provenance verifizieren, sofern verfügbar.
- Keine unbekannten Skripte, vorkompilierten Binaries oder Installationsbefehle ungeprüft ausführen. Neue Pakete möglichst zuerst in isolierter Umgebung und mit minimalen Rechten prüfen.
- Sicherheitsprüfungen reduzieren das Risiko, garantieren aber keine Malware-Freiheit. Bei nicht klärbaren Warnungen nicht integrieren, bis die Ursache bewertet ist.
- Keine grossen unkritischen Copy/Paste-Übernahmen. Bevorzugt klar abgegrenzte, getestete Adapter oder Konzepte.
- Bestehende Abhängigkeiten kontrolliert, mit Tests und Release Notes aktualisieren.
- Paketmanager-Lockfiles pflegen; keine unpinnbaren Direkt-URLs oder Git-Branches als Produktionsabhängigkeit verwenden.

## Definition of Done
Implementierung, Persistenz, Fehlerbehandlung, Tests, Dokumentation und Integration müssen funktionieren. Ein UI-Prototyp allein ist kein fertiges Feature.


## Master-Wissensbasis und KI-Kontext
- Neue Bewerbungs-, CV-, Job-Fit- oder Gremiums-KI-Workflows müssen den Kontext ausschliesslich über `app.services.master_knowledge.build_master_context` zusammenstellen.
- Niemals `original_content`, private Zusatzwerte oder unfreigegebene Quellen an externe KI-Provider übergeben. Nur aktive, manuell freigegebene `ai_safe_content`-Einträge dürfen berücksichtigt werden.
- Änderungen an Gremiumsrollen und Master-Regeln bleiben lokale Datenbankdaten; keine persönlichen Inhalte in GitHub-Commits oder Logs.
- Ikigai- und Likert-Daten sind Präferenz-/Motivationssignale, keine Faktenbeweise. Keine stille Profiländerung aufgrund einzelner Bewertungen.
- Arbeitszeugnisse, CVs und Zertifikate lokal importieren; PDF/DOCX-Parsing begrenzen und gescannte PDFs ohne lokale OCR nicht als erfolgreich extrahiert ausgeben.

- Das Karriereprofil darf nur in KI-Kontexte gelangen, wenn `ai_reviewed_for_context` gesetzt ist. Jede Profiländerung muss die Freigabe zurücksetzen; keine Umgehung dieses Gates.
