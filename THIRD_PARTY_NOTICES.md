# Third-Party Software Evaluation

This file tracks upstream projects reviewed for possible reuse. Listing a project does not mean its code has been copied into this repository.

| Project | URL | Observed license | Potential use | Decision |
|---|---|---|---|---|
| ats-scrapers | https://github.com/kalil0321/ats-scrapers | MIT (upstream LICENSE inspected) | Unified ATS schemas, board discovery and adapter coverage | Used as an architectural reference. No upstream code copied. Optional scraper extras include browser/stealth components; CareerOS deliberately does not install or use those extras. |
| freehire | https://github.com/strelov1/freehire | MIT (GitHub repository metadata) | ATS/company career-page discovery, normalization, deduplication and source catalogue patterns | Reference for data model and discovery architecture; no code copied yet. Go stack is not a direct fit for the current Python backend. |
| Dossier | https://github.com/AienTech/dossier | AGPL-3.0 (GitHub repository metadata) | Product/UX reference for job profile and tailored resumes | Reference only; no direct code copied pending copyleft review. |
| Job Forager | https://github.com/nipunsomani/job-forager | No SPDX license detected in repository metadata | Job-source and ranking ideas | Reference only; no code reuse until explicit license is verified. |
| OpenResume | https://github.com/DionataNunesGarcia/openresume | No SPDX license detected in repository metadata | Resume schema and ATS export ideas | Reference only; no code reuse until explicit license is verified. |
| Job Tracker | https://github.com/mquadros/job-tracker | MIT (GitHub repository metadata) | Application pipeline and dashboard concepts | Candidate for selective reuse after file-level license/dependency review. |
| PostCSS | https://github.com/postcss/postcss | MIT | Transitive CSS processing dependency pulled in through Next.js and frontend tooling | Explicit npm override to `^8.5.35` to avoid the vulnerable `<=8.5.22` range reported by CI. Re-check upstream advisories on future upgrades. |
| Savee | https://savee.com/ | Proprietary service; Terms of Service | Moodboard inspiration for curation, visual discovery, tags and search | Inspiration only. No Savee content/assets copied; no scraping. Terms prohibit copying the service and copying/storing/redistributing Savee content without rights from the original rights holder. |
| MotionSites.ai | https://www.motionsites.ai/ | Proprietary service with content-specific usage rights under published Terms of Use (last updated 2026-11-22) | Dashboard layout, information hierarchy, visual treatments and motion patterns; specific prompts/source code where access and terms allow | Design reference. Terms §5 permit copying/modifying prompt text and source code into own projects, but prohibit redistributing the prompt/source code itself. Only reuse items actually available under the applicable free/paid access rights after code, license, dependency and security review. No MotionSites code copied yet. |

| actions/checkout | https://github.com/actions/checkout | MIT (upstream LICENSE inspected) | Repository checkout in GitHub Actions | Used via immutable commit `3d3c42e5aac5ba805825da76410c181273ba90b1` (v7.0.1); no source code vendored. |
| actions/setup-python | https://github.com/actions/setup-python | MIT (upstream LICENSE inspected) | Select Python runtime in CI | Used via immutable commit `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` (v7.1.0); no source code vendored. |
| actions/setup-node | https://github.com/actions/setup-node | MIT (upstream LICENSE inspected) | Select Node.js runtime in CI | Used via immutable commit `8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce` (v7.2.0); no source code vendored. |
| actions/upload-artifact | https://github.com/actions/upload-artifact | MIT (upstream LICENSE inspected) | Upload generated source ZIP from CI | Used via immutable commit `cf430e030ddbb5b0abf93d22962f4752f3646cd9` (v7.0.2); no source code vendored. |

## Implementierungsentscheidung

The first public-source adapters are implemented directly against the documented public Greenhouse, Lever and Ashby JSON endpoints. This keeps the local Python backend small and avoids pulling in browser automation or stealth dependencies. The adapters use a fixed host allowlist, bounded HTTP timeouts, no redirect-following and explicit access-status logging. They do not bypass logins, CAPTCHAs, bot protection or rate limits.

### Übernommener Code: weitere Karriereseiten (24.12.2026)

`backend/app/services/ats_sources.py` enthält angepasste Teile aus:

- **ats-job-feeds** 0.1.0, https://github.com/CodePlaysItself/ats-job-feeds, Commit `f6366b7ee8601e435059d60d47ef2ef98436dcc1`, MIT, Copyright (c) 2026 Datafjord
- **ats-jobs-examples**, https://github.com/wiks-sq/ats-jobs-examples, Commit `7419e794a5f5db4f3f908deeff5f5bb199d2973b`, MIT, Copyright (c) 2026 wiks-sq

Übernommen: Feed-Adressen und Feldzuordnung für Workable, SmartRecruiters, Recruitee, Personio und Teamtailor. Geändert: `httpx` statt `requests`, feste Host-Freigabe, keine Weiterleitungen, Grössenlimit, XML ohne DTD, nur https-Links. Nicht übernommen: automatische Seitenerkennung. Beide Quelldateien wurden vollständig gelesen; keine neuen Abhängigkeiten, keine Installationsskripte.

> The above copyright notices and this permission notice apply to the adapted portions:
>
> Permission is hereby granted, free of charge, to any person obtaining a copy
> of this software and associated documentation files (the "Software"), to deal
> in the Software without restriction, including without limitation the rights
> to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
> copies of the Software, and to permit persons to whom the Software is
> furnished to do so, subject to the following conditions:
> 
> The above copyright notice and this permission notice shall be included in all
> copies or substantial portions of the Software.
> 
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
> IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
> FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
> AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
> LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
> SOFTWARE.

## Verbindliche Prüfregeln vor jeder Übernahme

1. **Quelle und Wartung:** Originalrepository, verantwortliche Maintainer, Release-Historie, letzte Aktivität, Issue-/Security-Hinweise und Herkunft des konkreten Commits prüfen.
2. **Lizenz:** Lizenzdatei am exakten Commit lesen; SPDX-Angabe allein genügt nicht. Kompatibilität mit privater und später möglicher kommerzieller Verteilung prüfen. Copyright- und Lizenzhinweise erhalten.
3. **Malware-/Supply-Chain-Risiko:** Bekannte Advisories und CVEs mit OSV/GitHub Advisory Database prüfen; Paket- und transitive Abhängigkeiten auditieren (pip-audit/OSV für Python, npm audit/OSV für Node). Installationsskripte, obfuskierte Dateien, unerwartete Netzwerkzugriffe, Typosquatting, verdächtige Binaries und kompromittierte Releases prüfen. Prüfsummen, Signaturen und Provenance verifizieren, soweit verfügbar.
4. **Isolierte Prüfung:** Unbekannte Pakete oder Skripte zunächst in einer isolierten Umgebung und mit minimalen Rechten untersuchen. Keine ungeprüften curl-pipe-shell- oder vergleichbaren Installationsmuster.
5. **Entscheidung:** Bei ungeklärten Warnungen, fehlender Lizenz oder nicht nachvollziehbarer Herkunft nicht integrieren. Sicherheits-Scanner können Risiken reduzieren, aber Malware-Freiheit nicht garantieren.
6. **Qualität:** API, Wartbarkeit, Testabdeckung, Barrierefreiheit, Performance und Kompatibilität mit macOS/Windows prüfen. Nur tatsächlich benötigte Komponenten aufnehmen und Abhängigkeiten pinnen.
7. **Dokumentation:** Projekt, URL, Commit/Version, Lizenz, Prüfergebnis, hinzugefügte Abhängigkeiten und Integrationsentscheidung hier eintragen.

- Keine Anti-Detection-, Stealth- oder CAPTCHA-Bypass-Komponenten verwenden.
- Keine Codeübernahme aus Repositories ohne eindeutig kompatible Lizenz.
- Keine grosse Copy/Paste-Übernahme ohne Datei-für-Datei-Prüfung.
- Security-Prüfung vor jedem grösseren Dependency-Update wiederholen.


## Design-Referenzen (Prüfstand 23.12.2026)

### Savee
- Savee Terms of Service: https://savee.com/terms/
- Die Bedingungen untersagen Scraping/Extraktion ohne schriftliche Erlaubnis, das Kopieren des Dienstes und das Kopieren oder Weiterverteilen von Savee-Inhalten. Die Plattform erklärt ausdrücklich, dass ein grosser Teil der gespeicherten Bilder/Videos von Dritten stammt und Savee diese Rechte nicht lizenzieren kann.
- CareerOS verwendet Savee ausschliesslich als abstrakte visuelle Inspirationsquelle (kuratierte Sammlungen, klare Suche, Tags und visuelle Gruppierung). Keine Medien, Screenshots, Texte, UI-Bestandteile oder Marken werden übernommen.

### MotionSites.ai
- Terms of Use: https://www.motionsites.ai/terms (auf der Seite als zuletzt aktualisiert am 22. November 2026 ausgewiesen).
- §5 gestattet das Kopieren und Modifizieren von Prompttext und Quellcode in eigenen Projekten sowie das Veröffentlichen/Verkaufen der daraus erstellten Websites/Apps. Nicht gestattet ist die Weitergabe bzw. Veröffentlichung des Prompttexts oder Quellcodes selbst. Die Website, Vorlagenbibliothek, Texte, Hintergründe, Designs und Marken bleiben geschützt (§6).
- Die Vorlage Hirewise wird auf MotionSites als Premium gekennzeichnet. Kostenpflichtige Vorlagen werden nicht ohne entsprechende Zugangsberechtigung genutzt. Die Vorlagen Vineyard Ops und Haven sind auf ihren Detailseiten als Free gekennzeichnet; ihre Codes werden trotzdem erst nach tatsächlichem Abruf und technischer Prüfung übernommen.
- Aktuell wurde kein MotionSites-Quellcode in CareerOS übernommen. Bislang sind nur abstrakte Designideen als Referenz dokumentiert.
- Vor einer konkreten Codeübernahme erneut die aktuell gültigen Bedingungen und den Status des betreffenden Templates prüfen; erforderliche Copyright-Hinweise erhalten und keine Rohvorlage weiterverteilen.


## Dokumenttext-Extraktion
- **pypdf** — BSD-3-Clause; wird lokal zur Textextraktion aus PDF-Dateien verwendet. Es werden keine PDF-Inhalte an den Paketautor oder einen externen Dienst übertragen.
- **python-docx** — MIT; wird lokal zur Textextraktion aus DOCX-Dateien verwendet. Makrohaltige DOCM-Dateien werden nicht akzeptiert.
- Beide Bibliotheken werden über die Backend-Abhängigkeiten installiert und durch den CI-Python-Abhängigkeitsaudit geprüft. Versionsbereiche sind in `backend/requirements.txt` festgelegt.
