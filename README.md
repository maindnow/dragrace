# NEON 402

Rennspiel für Android: 402 Meter Beschleunigung, nachts, in Zürich, Basel, Bern, Genf und Lausanne. Du startest, schaltest im richtigen Moment und kaufst mit dem Preisgeld bessere Teile und Autos.

[![App herunterladen, Version 1.1.1, 64 MB](docs/img/download.svg)](https://github.com/maindnow/dragrace/raw/claude/neon402-v1/release/neon402-1.1.1.apk)

![Zwei Autos an der Startlinie in Genf, dahinter beleuchtete Berge](docs/img/start.jpg)

## Installieren

1. Öffne diese Seite auf dem Handy im Browser und melde dich bei GitHub an. Das Repo ist privat, ohne Anmeldung geht der Download nicht.
2. Tippe oben auf «App herunterladen» und öffne danach die Datei.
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

Die Fahrschule im Spiel zeigt dir das in einer Minute.

![Nitro im Regen in Zürich](docs/img/run.jpg)

## Inhalt

- **25 Karriererennen** in fünf Städten, 8 davon im Regen, dazu schnelle Rennen, Tagesrennen und Zeitfahren
- **10 Autos:**

| Asiatische Tuningszene | Muscle Cars |
|---|---|
| Honzu Civra RS | Chevra Camaru SS |
| Mazuro RZ-V | Fordan Mustero GT |
| Mitsura Lanza E9 | Dargo Charrok 440 |
| Toyama Suprex | Dargo Hellion SRX |
| Nizumi Skyra GT-X | |
| Honzu Aventis NS-R | |

- **Tuning:** Leistungsteile und Feinabstimmung
- **Styling:** Lack, Folien, Felgen, Anbauteile, Neonlicht und Kennzeichen
- **Sprachen:** Deutsch und Englisch

![Toyama Suprex mit Breitbau und Neonlicht in der Garage](docs/img/garage.jpg)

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

Prüfsumme der App-Datei 1.1.1 (SHA-256): `ac80f83a03457b3156b2d3e672c5d1b39e7c42d3bd9caea7d460d4061a91c150`
