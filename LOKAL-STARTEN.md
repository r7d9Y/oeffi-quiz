# Öffi-Quiz auf deinem Computer starten

Du brauchst einen Browser und **Node.js mit npm**. Empfohlen: Node.js 24 LTS von [nodejs.org](https://nodejs.org/en/download). Ein Benutzerkonto, Datenbankserver oder API-Schlüssel ist nicht nötig.

## 1. ZIP entpacken

Lade das Projekt über [GitHub](https://github.com/r7d9Y/oeffi-quiz) („Code“ → „Download ZIP“) herunter, entpacke es vollständig und öffne den Ordner. Darin müssen unter anderem `package.json`, `src` und diese Anleitung liegen. Nicht direkt im ZIP arbeiten.

## 2. Node.js installieren

Installiere die LTS-Version von der offiziellen Node.js-Seite. npm ist dabei enthalten. Öffne anschließend ein neues Terminal:

- **Windows:** Projektordner im Explorer öffnen, in die Adresszeile `cmd` schreiben und Enter drücken. Das öffnet die Eingabeaufforderung direkt im Ordner.
- **macOS/Linux:** Terminal öffnen, `cd ` eingeben, den entpackten Projektordner hineinziehen und Enter drücken. Alternativ `cd "/Pfad/zum/Projektordner"` mit deinem tatsächlichen Pfad eingeben.

Prüfe die Installation:

```sh
node --version
npm --version
```

## 3. Einmalig Abhängigkeiten installieren

Im Projektordner ausführen:

```sh
npm ci
```

Dafür brauchst du eine Internetverbindung. npm installiert die im Projekt festgelegten Versionen. Der Ordner `node_modules` wird dabei automatisch erstellt.

## 4. Quiz starten

```sh
npm run dev
```

Öffne die im Terminal angezeigte Adresse im Browser, normalerweise:

**http://127.0.0.1:5173/**

Lass das Terminal während des Spielens offen. Mit **Strg+C** beendest du den Server. Beim nächsten Mal genügt `npm run dev`; `npm ci` musst du nur nach Änderungen der Abhängigkeiten erneut ausführen. `index.html` nicht per Doppelklick öffnen.

## Bedienung

- Über das Einstellungssymbol oben rechts das Gebiet wählen: **Wien**, **Ostregion** (Wien, Niederösterreich und Burgenland) oder ein anderes der **Bundesländer**.
- Beim Netz auswählen, ob nur Schnellverbindungen oder auch Bims und Busse dabei sind; in Wien gibt es zusätzlich die Nachtlinien.
- Mit `+`/`−` oder dem Mausrad zoomen, die Karte durch Ziehen verschieben.
- Standard: 3/2/1/0 Punkte je nach Fehlversuchen. Schwierig: doppelte Punkte. Lernmodus: ohne Punkte.
- Einstellungen und abgeschlossene Runden werden im jeweiligen Browser lokal gespeichert.

## Optional: fertige Version bauen und testen

```sh
npm test
npm run validate:data
npm run build
npm run preview
```

`build` erstellt den Ordner `dist`; `preview` zeigt diesen Build über die im Terminal genannte Adresse, normalerweise **http://127.0.0.1:4173/**. Der Entwicklungsserver reicht zum Spielen und Bearbeiten vollkommen aus. Python wird nur für die optionalen Daten-Generatoren in `scripts` benötigt, nicht zum Starten des Quiz.

## Falls etwas nicht funktioniert

- **„npm/node nicht gefunden“:** Node.js installieren und Terminal neu öffnen.
- **„package.json nicht gefunden“ / ENOENT:** In den entpackten Ordner wechseln, der `package.json` enthält.
- **Port 5173 belegt:** Die andere, von Vite angezeigte Adresse verwenden oder den zuvor gestarteten Server mit Strg+C beenden.
- **PowerShell blockiert npm.ps1:** Unter Windows die Eingabeaufforderung (`cmd`) verwenden oder `npm.cmd ci` und `npm.cmd run dev` ausführen. Keine Sicherheitsrichtlinie ändern nötig.
- **Installation scheitert:** Internetverbindung prüfen und die Fehlermeldung aus dem Terminal weitergeben.

Die Daten sind ein schematisches Quiznetz, keine Live-Fahrplanauskunft. Quellen und Datenstand stehen in der [README](README.md).
