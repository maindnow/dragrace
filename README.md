# NEON 402

Android-Rennspiel: 402 Meter Beschleunigung, nachts, in fünf Schweizer Städten. Zehn Autos aus der asiatischen Tuningszene und amerikanische Muscle Cars.

- Technik: TypeScript, Three.js (WebGL2), Android-Hülle in Kotlin
- Aufbau: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Quellen und Lizenzen: [docs/CREDITS.md](docs/CREDITS.md)

## Installieren

Die signierte App für Android ab Version 10: [release/neon402-1.1.1.apk](release/neon402-1.1.1.apk) (64 MB).

## Entwickeln

    npm install
    npm run dev
    npx vitest run

## App bauen

    tools/android/build.sh

Dafür braucht es das Android SDK und einen eigenen Signaturschlüssel (`tools/android/keystore.sh`). Schlüssel und Passwörter gehören nicht ins Repo.
