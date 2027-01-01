# NEON 402 – Architektur

Android-Drag-Race-Spiel über 402 m. Three.js/WebGL2 + TypeScript, native Kotlin-Hülle, Assets aus Blender (bpy) und Poly Haven (CC0).
Läuft als Android-App, ein Browser-Betrieb ist kein Ziel.
Autos: Muscle Cars und asiatische Tuning-Szene. Kulissen: Zürich, Basel, Bern, Genf, Lausanne. Währung: CHF.
Zielgerät: Pixel 9 Pro (Tensor G4, Mali-G715, 1280×2856, 120 Hz), Querformat, 60 fps.

| Ordner | Inhalt | Regel |
|---|---|---|
| `src/core/types.ts` | gemeinsamer Vertrag | Änderungen nur additiv und abgestimmt |
| `src/sim` | Physik, Tuning, Wirtschaft, Karriere, KI | reines TypeScript, ohne DOM und Three.js, deterministisch, getestet |
| `src/render` | Three.js-Ansicht (`View`) | kennt nur `core/types` |
| `src/audio` | Motor-Synthese, Effekte, Musik (`GameAudio`) | kennt nur `core/types` |
| `src/ui` | Menüs, Garage, HUD (HTML/CSS) | kennt `core/types` und `src/sim` |
| `src/main.ts`, `src/game.ts` | Ablaufsteuerung | verbindet alle Module |
| `tools/` | Asset-Erzeugung (Python) | reproduzierbar |
| `android/` | Kotlin-Hülle | lädt `dist/` aus den App-Assets |

## Budget pro Bild (Rennen, Stufe «high»)
≤ 200 Draw Calls, ≤ 450 000 Dreiecke, ≤ 350 MB GPU-Speicher, App ≤ 120 MB.

## Vertrag: Autos – `public/assets/cars/<CarId>.glb`
- Meter, +Y oben, Front zeigt nach **-Z**, Ursprung am Boden in der Mitte zwischen den Achsen. Keine Skalierung auf Knoten.
- Leere Knoten: `wheel_FL|FR|RL|RR` (Radmitte, `extras: {radius, width}`), `exhaust_L|R`, `headlight_L|R`, `taillight_L|R`, `plate_R`, `driver_head`.
- Fester Körper unter `body`. Tauschteile: `part_<slot>_<n>` mit slot ∈ bumperF, bumperR, skirt, hood, spoiler, wide und n = 0…PART_COUNTS-1 (0 = Serie). Genau eines pro Slot ist sichtbar. Fehlt ein Serienteil (z. B. kein Spoiler), gibt es einen leeren Knoten.
- `part_wide_1` trägt `extras: { trackOffset, trackOffsetRear, tireScale }`: So weit rücken die Räder vorne und hinten unter den Breitbau. `tests/render/poke.mjs` prüft, dass kein Reifen vorsteht.
- Materialnamen: `Paint`, `PaintSecondary`, `Glass`, `GlassDark`, `Trim` (matt schwarz), `Gloss` (Klavierlack), `Chrome`, `Carbon`, `HeadlightGlass`, `HeadlightEmit`, `TailGlass`, `TailEmit`, `SignalEmit`, `Interior`, `InteriorAccent`, `Underbody`, `Plate`, `Grille`.
- Wenig Texturen: Materialien setzt der Renderer per Name. Gebackene Umgebungsverdeckung liegt als Vertex-Attribut `_AO` (float, 0…1) vor.
- ≤ 90 000 Dreiecke inkl. aller Tauschteile, Meshes je Knoten und Material zusammengefasst. LOD: `<CarId>_lod.glb` ≤ 12 000 Dreiecke.
- Meshopt-komprimiert (`EXT_meshopt_compression`) via `gltf-transform`.

## Vertrag: Räder – `public/assets/cars/wheels.glb`
Knoten `rim_0`…`rim_7` (käuflich) und `rim_8`…`rim_12` (nur Serienräder, Zuordnung `STOCK_RIM` in `src/render/car.ts`) (Materialien `Rim`, `RimDark`, `Chrome`), `tire`, `disc`, `caliper` (`Caliper`). Achse = X, Aussenseite = +X, Aussenradius Reifen 1.0, Breite 0.7 (Renderer skaliert). Felgenradius 0.70 des Reifens.

## Vertrag: Umgebung – `public/assets/env/`
Beschrieben in `public/assets/env/manifest.json`: `hdri`, `textures`, `props` (GLB) mit Pfad, Massen, Dreieckszahl, Quelle, Lizenz.

## Vertrag: Städte – `public/assets/env/cities/<TrackId>.glb` + `<TrackId>.json`
- Strasse gerade entlang -Z, Start bei z = 0, Ziel bei z = -402.336, Auslauf bis z = -750, Vorlauf bis z = +60. Fahrbahnmitte x = 0, zwei Spuren bei x = ±2.2, Fahrbahn |x| ≤ 6.5 bleibt frei (Fahrbahn selbst baut der Renderer).
- Gebäude aus echten OpenStreetMap-Grundrissen (ODbL), Wahrzeichen als eigene Modelle. Knoten: `near_*` (≤ 25 m zur Strasse, detailliert), `mid_*`, `skyline_*`, `landmark_*`, in Abschnitten von 100 m für Frustum Culling.
- Materialnamen: `Facade_<art>`, `Windows` (Emission), `Roof`, `Stone`, `GlassTower`, `Water`, `Foliage`, `LightWarm`, `LightCold`, `Metal`. UV in Metern, der Renderer kachelt Texturen aus `env/textures`.
- JSON: Lampen, Schilder, Bäume, Tram-Oberleitungen, Absperrungen, Zuschauer als Instanzlisten `{prop, pos, rotY, scale}`, dazu Wasserflächen, Nebel, Lichtstimmung.
- ≤ 180 000 Dreiecke sichtbar je Stadt, ≤ 40 Draw Calls.

## Vertrag: Gelände, Himmel, Fassaden
- `env/terrain/<TrackId>.bin` (`NTR1`, JSON-Kopf, Indizes, Punkte, Dorflichter) und `<TrackId>.webp` (Normale x/z, Abfluss, Mondlicht mit Schlagschatten). Erzeugt von `tools/terrain/build.py`: Rauschen, Tropfen-Erosion, verschachtelte Ringe 20/40/80 m mit stufenlosem Übergang, fest um die Strecke. Unsichtbare Dreiecke fallen weg. Die Formen sind erfunden und erinnern nur an die echte Silhouette.
- Reihenfolge: `tools/cities/build.py <stadt>` zuerst (schreibt die Verdecker nach `$CITY_SCRATCH`), dann `tools/terrain/build.py <stadt>`.
- `tunnel` und `airfield` haben kein GLB: `src/render/tunnel.ts` und `airfield.ts` bauen sie beim Laden für jede Distanz aus Code, der Baukasten dazu steht in `sites.ts`. Fels und Gras macht `tools/env/ground.py` (eigene Arbeit, CC0). Am Start und im Tunnel zeichnet `track.ts` nur, was man sehen kann.
- `splat.webp`: Fels, Wiese, Wald, Schnee. Gemischt nach Neigung, Höhe und Abfluss (`src/render/terrain.ts`).
- `src/render/sky.ts`: Rayleigh-/Mie-Einfachstreuung mit Dämmerung und Mond, beim Laden in eine 48×24-Tabelle gerechnet. Dieselbe Tabelle färbt Himmel, Dunst, Umgebungslicht des Geländes und über die Umgebungssonde Lack und nasse Strasse. Die Mondrichtung steht im Gelände-Kopf. Der Schatten auf der Strasse kommt von den Lampen, nicht vom Mond.
- `env/cities/facades.bin` (`tools/cities/wfc.py`): 6 Stile × 64×64 Fassadenmodule per Wave Function Collapse. Shader (`FACADE_FS`) und `building.py` lesen dieselben Zellen.
- Lichtprüfung: `dev/render.html?scene=race&bench=1` (Graukugel 18 %, Chromkugel, weisse Fläche).

## Effekte rund ums Rennen (`src/render/extras.ts`)
- `post.ts`/`fx.ts`: Stossdiamanten in der Lachgasflamme, Abstand und Helligkeit folgen dem Flaschendruck (`nitroLeft`).
- `aero.ts`: Randwirbel am Heckflügel (ab etwa 170 km/h), Gischtwirbel, Dampfstoss bei Nässe. Wird nach dem Composite gezeichnet, Verdeckung über die Szenentiefe.
- `debris.ts`: Hütchen, Reifen, Becher, Papier mit Jolt Physics (WASM, ein Thread, erst ab Stufe «medium», nachgeladen). Nur Bild: liest die Autozustände, schreibt nie in `src/sim`. Ein fester Block über beiden Spuren (|x| < 5 m) hält alles am Rand. Lädt das WASM nicht, stehen die Gegenstände still.
- `walkers.ts`: einige Zuschauer gehen auf festen Bahnen. Ein Navigationsnetz (Recast) ist dafür nicht nötig.

## Lizenzen
Jedes fremde Asset steht in `docs/CREDITS.md` (Quelle, Urheber, Lizenz). Erlaubt: CC0, CC-BY, OFL, MIT/Apache/BSD.
