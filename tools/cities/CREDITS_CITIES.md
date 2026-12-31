# Credits – Städte

**Buildings, streets and water: © OpenStreetMap contributors (ODbL)** – https://www.openstreetmap.org/copyright
Tiles: **OpenFreeMap © OpenMapTiles, data © OpenStreetMap contributors (ODbL)** – https://openfreemap.org (planet 2026-12-27, zoom 14, cached in `data/*.pbf`).
The ODbL asks for a visible attribution in the app (e.g. in the credits screen).

| City | Real street | Own changes |
|---|---|---|
| Zürich | Pfingstweidstrasse → Hardbrücke | Prime Tower moved from s = 721 to 462 m and closer to the street; stone viaduct, Grossmünster placed freely; the Uetliberg is an invented shape (`tools/terrain`) |
| Basel | Westquaistrasse, Rhine harbour Kleinhüningen | silos, containers, cranes, barges and 34 m halls in storage gaps are invented; skyline placed freely |
| Bern | Gerechtigkeitsgasse → Kramgasse → Marktgasse | Zytglogge at its real position along the street but beside the lane; Käfigturm at the end; Minster and Bundeshaus moved into view |
| Genf | Quai Wilson → Quai du Mont-Blanc | Jet d'Eau moved into view (true height 140 m); boats invented |
| Lausanne | Rue de Genève (Flon) | 250 m covered section invented; cathedral hill moved behind the end of the street |

Straightened: every footprint is moved rigidly from the curved street onto a straight line; the first row is pulled to a common building line.
Heights: OSM values where present. Most buildings only have the tile default of 5 m; these get an invented, plausible height (seeded random). Facade kinds, colours, balconies, shops and roofs are invented too.
Landmarks, trees, vehicles and the leaf texture are own models (Python code in this folder), simplified, without logos or emblems.
