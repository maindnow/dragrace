# Film

Skripte hinter den beiden Videos in `media/`. Sie laufen in einer Kopie des Projekts, damit das Spiel unverändert bleibt.

1. In der Kopie `film.patch` anwenden, `audio.html` nach `dev/` und `vite.config.mjs` als `film.config.mjs` ins Hauptverzeichnis legen. Vite mit dieser Datei auf Port 5199 starten.
2. `render.mjs full 1 <Szene …>` rendert die 3D-Szenen aus `shots.mjs` nach `f/`.
3. `game.mjs` nimmt das echte Spiel mit Anzeigen auf (gebautes Spiel auf Port 4201).
4. `audio.mjs` rendert die Motoren nach `a/`, `mix.py` mischt den Ton.
5. `comp.mjs 916|45 video <Teil> <Teile>` setzt Bild und Text zusammen, ffmpeg fügt Teile und Ton aneinander.

Die Aufnahmen der Vorschlagsseite (`f/page/`) liegen nicht im Repo.
