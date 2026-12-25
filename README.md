# CareerOS

**Du suchst nicht irgendeinen Job. Du suchst den, der zu dir passt.**

Kennst du das? Zwölf offene Tabs, drei Lebenslauf-Versionen, und bei wem wolltest du nochmals nachfassen? CareerOS bringt Ordnung hinein, damit du deine Energie für das Gespräch hast, auf das es ankommt.

![CareerOS-Dashboard mit Ikigai, Suchbegriffen und Life Ticker, gefüllt mit Beispieldaten](docs/dashboard.png)

## Was du davon hast

- **Du weisst, wonach du suchst.** 50 Fragen führen dich zu deinem Ikigai und zu Suchbegriffen, die du direkt auf LinkedIn, Indeed oder jobs.ch verwendest.
- **Du erkennst schneller, was passt.** Claude sucht Stellen, auch auf Karriereseiten von Firmen, und bewertet sie von 1 bis 10 mit Begründung. Deine eigene Bewertung fliesst in die nächste Suche ein.
- **Du vergisst niemanden.** Der Life Ticker zeigt, was dich interessiert, wo du im Rennen bist und wann es Zeit ist, dich wieder zu melden: eine Woche nach der Bewerbung.
- **Du bleibst du.** CareerOS schlägt Verbesserungen für deinen Lebenslauf vor und belegt jede mit deinen Unterlagen. Du entscheidest, was hineinkommt.

## In vier Schritten startklar

1. Installiere [Python](https://www.python.org/downloads/) ab 3.11, [Node.js](https://nodejs.org/) ab 20 und [Claude Code](https://code.claude.com/docs/en/setup).
2. Führe im Terminal `claude auth login` aus und melde dich mit deinem Claude-Konto an.
3. Lade CareerOS über **Code → Download ZIP** herunter und entpacke es.
4. Starte `launch.command` (Mac) oder `start-windows.bat` (Windows).

Dein Dashboard öffnet sich unter http://127.0.0.1:3000. Fang mit dem Ikigai an, der Rest baut darauf auf. Klemmt etwas? Hier ist die [ausführliche Anleitung](INSTALLATION_MACOS.md).

## Was es kostet

CareerOS ist gratis und nutzt dein bestehendes Claude-Abo. Du brauchst keinen API-Schlüssel; Anfragen zählen zu deinem Abo-Kontingent. Diese Verbindung ist für deine persönliche Nutzung gedacht. Möchtest du CareerOS anderen als Dienst anbieten, brauchst du API-Schlüssel.

## Deine Daten gehören dir

Profil, Lebenslauf und Bewerbungen liegen auf deinem Computer. An die KI geht nur etwas, wenn du eine KI-Funktion startest. Erkannte persönliche Angaben werden vorher ersetzt, und dein Profil geht erst mit, wenn du es geprüft und freigegeben hast. Die Erkennung findet nicht alles, deshalb lohnt sich dein Blick auf die Vorschau.

## Ehrlich gesagt

CareerOS ist eine Vorschau, noch kein fertiges Produkt.

- Der Start wird auf macOS und Windows automatisch getestet, die Claude-Anbindung im Alltag noch nicht.
- Stationen im Lebenslauf je Stelle umordnen, ausbauen oder kürzen: ist geplant.
- LinkedIn und Indeed liest CareerOS nicht automatisch aus. Du bekommst Suchbegriffe und Direktlinks.
- Der Umschalter **B · Claude** führt zu einer privaten Online-Version, die nur der Besitzer öffnen kann. Den Quelltext findest du in [`version-b`](version-b/index.html).

## Was würde dir die Suche leichter machen?

Vielleicht fehlt genau die Idee, die du gerade im Kopf hast. [Schreib sie auf](../../issues/new), ein Satz genügt. Bitte ohne persönliche Daten, denn Einträge sind öffentlich.

---

**Für Neugierige:** [Entwicklung](ENTWICKLUNG.md) · [Architektur](ARCHITECTURE.md) · [Roadmap](DEVELOPMENT_ROADMAP.md) · [Spezifikation](MASTER_SPECIFICATION.md) · [Tests](TESTING.md) · [Design](DESIGN_GUIDELINES.md) · [Drittanbieter](THIRD_PARTY_NOTICES.md) · [Agenten-Regeln](AGENTS.md)
