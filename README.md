# NEON 402

Rennspiel für Android: 402 Meter Beschleunigung, nachts, in Zürich, Basel, Bern, Genf und Lausanne. Du startest, schaltest im richtigen Moment und kaufst mit dem Preisgeld bessere Teile und Autos.

[![App herunterladen, Version 1.3.1, 67 MB](docs/img/download.svg)](https://github.com/maindnow/dragrace/raw/claude/neon402-v1/release/neon402-1.3.1.apk)

![Zwei Autos an der Startlinie in Genf, dahinter beleuchtete Berge](docs/img/start.jpg)

## Installieren

1. Öffne diese Seite auf dem Handy im Browser und tippe oben auf «App herunterladen».
2. Öffne danach die Datei.
3. Erlaube deinem Browser beim ersten Mal, Apps zu installieren.

Neue Versionen installierst du über die alte, der Spielstand bleibt erhalten.

- **Voraussetzung:** Android 10 oder neuer
- **Internet:** nur für den Download nötig, das Spiel läuft offline
- **Stand:** am Computer getestet, der Test auf einem echten Pixel 9 Pro steht noch aus

## Spielen

1. **Reifen aufwärmen:** Halte rechts das Gas und drück dann links «Fertig».
2. **Starten:** Halte die Nadel im grünen Bereich. Bei Grün drückst du links «Start».
3. **Schalten:** Drück links «Schalten», sobald die Nadel das Grüne erreicht.
4. **Nitro:** Halte den Knopf gedrückt für einen kurzen, starken Schub.

Bei einem Fehlstart beginnt das Rennen kurz darauf neu, wieder mit dem Aufwärmen.

Die Fahrschule im Spiel zeigt dir das in einer Minute.

![Nitro im Regen in Zürich](docs/img/run.jpg)

## Inhalt

- **Karriere ohne Ende:** 25 Rennen pro Saison in fünf Städten. Die Gegner der nächsten Saison richten sich nach deinem schnellsten Auto.
- **Herausforderungen:** Nach deinen Rennen melden sich Gegner auf der Karte, zum Beispiel für ein Regenrennen, eine Serie über drei Rennen oder Auto gegen Auto.
- **Weitere Rennen:** schnelle Rennen, Tagesrennen und Zeitfahren
- **14 Autos:**

| Asiatische Tuningszene | Muscle Cars |
|---|---|
| Kitsuro Hibana | Ironvale Stormjaw |
| Shirokaze Kagero | Ironvale Duskrider |
| Tenrai Yamori | Dunmarrow Gravelhorn |
| Kitsuro Akatombo | Dunmarrow Vexhammer |
| Tenrai Kumotori | Dunmarrow Coldharrow |
| Shirokaze Amagumo | Ironvale Slagrunner |
| Shirokaze Tsumuji | |
| Tenrai Oboro | |

- **Tuning:** Leistungsteile und Feinabstimmung
- **Styling:** Lack, Folien, Felgen, Anbauteile, Neonlicht und Kennzeichen
- **Sprachen:** Deutsch und Englisch

![Kitsuro Akatombo mit Breitbau und Neonlicht in der Garage](docs/img/garage.jpg)

## Video

Wie das Spiel entstanden ist, in 41 Sekunden: [Hochformat 9:16](media/neon402-story-9x16.mp4) und [Feed 4:5](media/neon402-post-4x5.mp4). Die Skripte dazu liegen in [tools/film](tools/film/README.md).

## Entwickeln

Technik: TypeScript, Three.js (WebGL2) und eine Android-Hülle in Kotlin. Der Aufbau steht in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), Quellen und Lizenzen in [docs/CREDITS.md](docs/CREDITS.md).

```bash
npm install
npm run dev
npx vitest run
```

App bauen:

```bash
tools/android/build.sh
```

Dafür braucht es das Android SDK und einen eigenen Signaturschlüssel (`tools/android/keystore.sh`). Schlüssel und Passwörter gehören nicht ins Repo.

Prüfsumme der App-Datei 1.3.1 (SHA-256): `4e389cae73af93b2dc1013c55c63d946c20b8a0057696b4c8e952b2ff633fb9f`
