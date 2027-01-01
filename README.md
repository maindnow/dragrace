# NEON 402

Rennspiel für Android: 402 Meter Beschleunigung, nachts, in Zürich, Basel, Bern, Genf und Lausanne. Du startest, schaltest im richtigen Moment und kaufst mit dem Preisgeld bessere Teile und Autos.

[![App herunterladen, Version 1.5.1, 76 MB](docs/img/download.svg)](https://github.com/maindnow/dragrace/raw/claude/neon402-v1/release/neon402-1.5.1.apk)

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
- **Zwei Strecken ausserhalb der Städte:** Flugplatz Hochmoos und Nebelfluh-Tunnel, beide erfunden. Sie öffnen nach 10 und 12 Rennen.
- **Herausforderungen:** Nach deinen Rennen melden sich Gegner auf der Karte, zum Beispiel für ein Regenrennen, eine Serie über drei Rennen oder Auto gegen Auto.
- **Turnier:** Acht Fahrer, drei Runden. Wer verliert, scheidet aus.
- **Rennarten:** 402 Meter, 201 Meter, 1000 Meter, rollender Start und Rennen mit Vorsprung
- **Aufträge:** Zusatzziele im Rennen erhöhen das Preisgeld.
- **Scheunenfunde:** Rostige Autos restaurierst du in fünf Schritten. Sechs Oldtimer gibt es nur hier, kein Händler verkauft sie.
- **Wetter:** trocken, Regen, Nebel und Morgengrauen
- **Weitere Rennen:** schnelle Rennen, Tagesrennen und Zeitfahren
- **25 Autos:** 19 beim Händler und sechs Oldtimer

| Asiatische Tuningszene | Muscle Cars |
|---|---|
| Kitsuro Hibana | Ironvale Stormjaw |
| Shirokaze Kagero | Ironvale Duskrider |
| Tenrai Yamori | Dunmarrow Gravelhorn |
| Kitsuro Akatombo | Dunmarrow Vexhammer |
| Tenrai Kumotori | Dunmarrow Coldharrow |
| Shirokaze Amagumo | Ironvale Slagrunner |
| Shirokaze Tsumuji | Ironvale Gallowmane |
| Tenrai Oboro | Dunmarrow Bramblefang |
| Tenrai Yoarashi | Dunmarrow Nightrasp |
| Tenrai Tetsuarashi | |

| Oldtimer, nur als Scheunenfund | Baujahr |
|---|---|
| Ironvale Cindercrow | 1932 |
| Firnhart Silberfluh | 1938 |
| Dunmarrow Velvetthorn | 1950 |
| Ironvale Finnegale | 1957 |
| Firnhart Gratvogel | 1962 |
| Shirokaze Minazuki | 1967 |

- **Tuning:** Leistungsteile und Feinabstimmung
- **Styling:** Lack, Folien, Felgen, Anbauteile, Neonlicht und Kennzeichen. Oldtimer behalten ihre originale Karosserie.
- **Sprachen:** Deutsch und Englisch

![Tenrai Tetsuarashi mit Breitbau und Neonlicht in der Garage](docs/img/garage.jpg)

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

Prüfsumme der App-Datei 1.5.1 (SHA-256): `ff36fc58eeffa001f83f4bede46154fb642f6f36a5878c7a736a5f0363cb5b8b`
