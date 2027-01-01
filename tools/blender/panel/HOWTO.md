# Building a car with the panel kit

Feature lines → smooth shells → panels cut out with real gaps → lamps, parts, export. Reference: `cars/kumotori` (finished, all tuning parts).
`cars/slagrunner` is a rough stock body (fastback, slot front, no tuning parts, never exported): a start, not a finished car.

## 1. Files

One package per car, nobody edits another car's files. **The kit (`panel/*.py`) is shared: do not change it while others are building.** If you need something
new, write it in your own car's package first and name it in your report.

```
panel/cars/<id>/__init__.py   empty
panel/cars/<id>/shape.py      curves only -> S (a Form)
panel/cars/<id>/build.py      build() -> PanelCar: cut lines, panels, lamps, furniture; optional FINISH = dict(ao_floor=[...]);
                              INSTALLED = True once the car may replace the one in public/
panel/cars/<id>/tuning.py     part_*_1..3 and part_wide_1
```

The old `tools/blender/cars/<id>.py` stays as the source for outlines and lamp positions. Without `INSTALLED = True` a full panel build stops before it writes;
with it, the old builder refuses to overwrite the car. The list of panel-built cars is read from these lines (`panel_built()` in `panel/__init__.py`), there is no shared file to edit.

| Kit file | Content |
|---|---|
| `form.py` | `STANCE`, `Form`: rings, wheel blisters, body, cabin |
| `car.py` | `PanelCar`, `Skin`: cut lines, doors, glass house, openings, lamps, mirrors, plates, exhausts, floor, cabin, export |
| `tuning.py` | `push`, `edge_blade`, `canard`, `strakes`, `scoop`, `louvres`, `ducktail`, `wing`, `flares` |
| `details.py` | ducts, grille bars, lamp rings, tips, wheel houses |
| `surf.py`, `sheet.py`, `kit.py` | shells, panel cutter, mirroring, reduction, LOD |
| `quick.py`, `preview.py`, `views.py`, `clip.py` | fast preview, Blender render, cameras, tyre check |

## 2. Setup

Environment as in `tools/blender/README.md`, plus `WHEELS=<raw wheels.glb>` (written by `wheels.py` to `$NEON_SCRATCH/raw`).
**Every agent needs its own `NEON_SCRATCH`** (with `raw/` and `node/` in it), its own dev server port **and its own Vite `cacheDir`**: with linked `node_modules` two servers
share `.vite`, and the page then hangs with "504 Outdated Optimize Dep". A small config outside the repository that spreads `vite.config.ts` and sets `root` and `cacheDir` is enough.
Set `PYTHONDONTWRITEBYTECODE=1`.

## 3. Steps

1. Copy the closest car. Read `wheelbase`, `wheelRadius` in `src/sim/cars.ts` and the outlines in the old `cars/<id>.py`.
2. `shape.py`: plan `XP`, bows, shoulder `YSH`, top lines, rings, `S.arches()`, `S.body()`, `S.cabin()`. Panels can wait: get the proportions right first.
3. `build.py`: cut lines, doors, side panels, glass house, nose, tail, furniture. Preview raw after each block.
4. `tuning.py`, then check every part, lowered and wide.
5. Full build, game images, checks (section 7).

### Ring numbers (fixed, the kit relies on them)

0 underside · 1/2 lip and sill edge · 3 lower crease · 4/5 bumper shelf = character line on the doors · 6 waist crease · 7 shoulder (height comes from `top`).
`t = k` is ring k, `k ± .1` its crease. Door bottom t = 2, bumper top t = 5, bonnet and boot above 6. `u` runs nose → tail. A line you do not want keeps its
ring with the offset of the plain surface (`LINE = 0`).

### Stance (`Form(..., drop=, wedge=, ...)`, defaults in `STANCE`)

| Key | Default | Meaning |
|---|---|---|
| `drop` | .040 | roof lower (m) |
| `rake` | 1.10 | screens flatter by this factor |
| `wedge` | .9 | degrees nose down, tail up; only for heights that go through `S.yl` / `S.wedged` |
| `crest` | (.046, .078) | muscle over the wheels: ring 6 pushed out, front and rear |
| `crest_len` | (.50, .72, .78, .60) | its run: front wheel → nose, front wheel → door, rear wheel → door, rear wheel → tail |
| `shelf` | (.012, .030) | shoulder pulled in above it, makes the ledge visible from the race camera |
| `rise` | .016 | crease and shoulder (`S.hips`) climb over the wheels |
| `haunch` | .012 | whole body wider at the rear axle; half of it leaves the doors |
| `tuck` | (.020, .045) | lower bumper corners pulled in |
| `kick` | .030 | boot edge up; only for heights that go through `S.kicked(f, z_end)` |
| `flare` | (.016, .020) | arch lip stands out |
| `flush` | .002 | tyre inside the arch edge |
| `splitter`, `brow` | .052, .026 | stock blade, dark band over the lamps |

The track is computed (`S.TRACK`, at the arch edge from 25 to 155 degrees), do not set it. Curves in `shape.py` are the plain car *without* stance: if you copy old numbers, do not lower the roof twice.
The muscle is a **crease with a shelf, not a bulge**: wide soft blisters (`arches("soft")`) read as glowing blobs in the garage light. Keep RA − R at 30 mm, more looks like a lifted car.

### Options that keep the cars apart

Pick a different mix per car, and never the same mix twice within a group.

| What | Where | Choices |
|---|---|---|
| Character line | `y4, y5, LINE = S.belt(nose, tail, line)` | `mid`, `low`, `high`, `wedge`, `none`, or four heights |
| Arch shape | `S.arches(kind)` | `lip`, `round`, `square`, `box` (with `flare=(.035, .045)` or more), `soft`; `pw=` overrides the squareness |
| Roof line | `S.cabin(**CABIN[name], XB=, XT=)` | `notch`, `fastback`, `hatch`, `mid`; override single values |
| Mirror | `c.mirrors(pos, foot, kind=)` | `wedge`, `aero` (90s), `bullet` (round, `shell="Chrome"`), `boxy` (80s) |
| Door handle | `c.door_handle(kind, z0, z1, y)` | `flush`, `flap`, `pull`, `none`; subtract the returned region from the door |
| Front openings | `c.intakes(skin, n, ...)` → mouth, ducts | 0 closed, 1 mouth, 2 corner ducts, 3 mouth and ducts |
| Lamp angle | `hood["low"]` and the top edge of the lamp region | inner end lower than the outer end = scowl; put the light blade right under `c.brow` |
| Muscle | `crest`, `crest_len`, `shelf` | long and strong for muscle cars, short for light ones, near zero for the boxy 80s |

`lip`, `mid`, `notch`, `wedge` mirror, `flap` and 3 intakes are on kumotori; `round`, `none`, `fastback`, `bullet`, `pull` on slagrunner. The others were only built on bare test bodies:
the edge of `box` arches is still slightly jagged in close-ups, and with `high` or `wedge` the tail value given to `S.belt` has to be raised too, or the rear bumper line drops off behind the wheel.


### Settings that matter most

- `hh` / `hs`: crease radii. Main creases 15–25 mm wide in total; below 3 mm half width they alias at race distance.
- `BULGE` 10–16 mm crown of the flank. Flat flanks look like cardboard.
- `cabin(zw, zb, ys, YR, XB, XT)`: base and slope of the screens, heights of the three rings, roof line, widths.
- `cut_lines(hood, lid, foot)`: `hood["low"]` lets the bonnet edge dip between lamps and grille; `lid["drop"]` runs the lid down between the lamps.
- `foot["dlo_r"]`: z where the rear pillar root starts.

## 4. Body types

All of these were built as test bodies with the kit. Numbers fit a car of about kumotori size.

- **Coupé with boot**: kumotori.
- **Fastback**: `zb=(2.10, 2.45)`, `ys=(.84, 1.045, 1.215)`, roof line held high until the top of the screen, `hr=(.16, .15, .14)`, cabin `zn=(-.60, 1.25)`. See slagrunner, also for the slot front and louvres.
- **Hatchback**: short tail (`zn=(-2.0, 1.80)`), `zb=(1.80, .62)`, cabin `zn=(-.6, 1.50)`, `YR` and `XT` carried to z 1.7; lid only a strip: `front` 1.865, `z1` 1.895, `drop=(.45, .78)`,
  `shelf=.10`, `dlo_r=1.50`. The test body still printed the roof warning (−22 mm at z 1.43), so hold the roof a little higher there. Draw the tailgate joint on the pillar with `c.C.groove("body", uv)`: along u at t = 2.05 and down at `c.UBL - .05`.
- **Four doors**: give `c.doors()` three lines. The last one leans forward below the waist to clear the arch. One blacked pillar where the doors meet, plus a `groove` there.
- **Mid-engine**: `zw=(-1.00, 2.10)`, `zb=(1.10, 2.4)`, `ys=(.84, 1.03, 1.17)`, cabin `zn=(-.9, .7)`, bonnet rear at −1.12, lid front at 1.18 without `drop`, `ua=.70`, `dlo_r=.70`, bonnet creases end at −1.12,
  `cabin(rear=None, seat=-.02, dash=(-.60, .84))`. Side intake: `B.side([...], 5, .02)` as a hole in `QUART` plus `B.opening`. Engine cover: hole in the lid plus `BC.opening` and `louvres`.
- **Pop-up lamps**: `POP = BC.top([...], ur=(0, .85), tr=(7.9, 12.5))`, then `BC.panel(HOOD.difference(POP))` and `BC.panel(POP)`. Keep a visible light (slim bar in the bumper): the lids do not move.
- **Slim lamps**: a narrow region between t = 5 and 6.1, `opening` + `ribbon` / `light_bar` + `brow`, `lens` on top. Hidden lamps: same, behind `blades`.

## 5. Tuning parts

Names and number of parts come from `src/sim/styling.ts`. Empty nodes are added automatically.

- Carbon is projected from the position in the shader and flickers where a panel turns a corner (bonnet lip). Cut that strip off and give it `Gloss` with a hidden seam, see `part_hood_2` in kumotori.
- Cut variants from a pushed skin: `k = c.variant(push(c, profile, down=...))`, then the same function as for the stock part on `k`. The push is zero at shut lines and arches, so gaps stay shut.
- Make parts differ in **silhouette** (jaw, blade, wing height), not in small slots: the race camera sees the rear from 7 m.
- `flares(c, front=, rear=, offset=(f, r), tyre=1.15)` writes `trackOffset`, `trackOffsetRear`, `tireScale` for the renderer. Rule: flare ≥ offset + tyre width × (tireScale − 1) / 2.
- The renderer lowers the body by up to 75 mm while the wheels stay. `clip.py` tests exactly that.

## 6. Fast preview

```bash
python3 panel/build.py <id> raw                                                    # about 30 s, writes $NEON_SCRATCH/raw/<id>.glb
python3 panel/quick.py $NEON_SCRATCH/raw/<id>.glb out.jpg f34,r34,side,front clay 2 1000x480   # seconds
PARTS=bumperF=2,wide=1 LOW=1 python3 panel/quick.py ... arch,arch2,race zebra,paint
python3 panel/preview.py $NEON_SCRATCH/raw/<id>.glb prefix f34,r34 clay --size 1400x700         # Blender, 20 s and more per image
```

Modes `clay`, `zebra`, `paint`; cameras in `views.py`. Zebra lines must run without steps over panel gaps. Previews do not show the game's glass and lighting, so look at the
finished car in the game too (`dev/render.html`, garage and race).

## 7. Checks

```bash
# in tools/blender
python3 panel/build.py <id>                       # reduced GLB + LOD into public/assets/cars
node validate_cars.mjs <id>
python3 panel/clip.py $NEON_SCRATCH/raw/<id>.glb  # needs a fresh raw build; every combination of wide, bumpers and sills, high and lowered
# in the repository root
node tests/render/poke.mjs http://127.0.0.1:<port>/   # dev server running, needs playwright; cars are listed in the file
npx tsc --noEmit && npx vitest run tests/render
```

Limits: 90 000 triangles with all parts, LOD 12 000, about 900 kB. The default `finish(limit=78500)` lands just below 900 000 bytes for kumotori. To save more, cut vertices: honeycomb pitch, bolts, lamp rings.
The poke test only covers the car at normal height. Lowered tyres sit inside the arch there, which it counts as a failure; use `clip.py` for that.
Run `clip.py` on a fresh `raw` build. A full build leaves its reduced mesh under the same name, and there rays along the arch edge graze the hidden inner lip: a few single points (wide, low) that are not contact.

## 8. Mistakes already made

- **`GlassDark` is turned into see-through glass** by `openScreens` in `src/render/car.ts`. Use `Gloss` for anything dark, `Glass` only for screens.
- **Two skins 2 mm apart** (pad on a large flat panel) show through after the reduction. Cut a hole and set the piece in.
- **Roof below the top cabin ring** (fastbacks): glass and pillars shoot off into space. The kit prints `!! roof only … mm`; lower `ys[2]` or raise `YR`.
- **A step in a shape function** ruins the normals. Use `smooth`, `softmax0` or `Line`, never `np.where` with a jump.
- **`inv … worst … mm`** in the log: a cut line lies partly off the surface. Harmless only for the cowl below the windscreen; otherwise move the line.
- **Mesh lines across crease rows** give jagged reflections; `_feats` stops 0.13 before a row. Keep that for lines of your own.
- **Paint and glass are one-sided.** Call `c.linings()` last, otherwise you look through the car.
- **Lamps or tips stick out**: `back=` is the depth behind the skin; on a strongly curved nose start at 1.3 × the radius.
- **Recess with a slanted back** cuts the plate: use `flat=True` or `flat=z`.
- **Openings vanish** in the baked occlusion: list them in `FINISH["ao_floor"]`.
- **Fewer than 4.5 mm gap or painted gap walls** make shut lines dotted at distance. Keep the default.
- **Bumper height**: ring 5 is both the bumper top and the door line. If the nose needs it low, give `yl` a different nose value, not a different ring.
- `mathutils` can only be imported after `bpy`. `cmd | tail; echo $?` shows the status of `tail`.

## 9. Grouping (18 cars, four agents)

Shared shapes are in one group; do the first car of a group completely, then derive the others.

| Group | Cars | Start from | Shared |
|---|---|---|---|
| A classic long bonnet | slagrunner, gravelhorn, stormjaw, gallowmane, bramblefang | slagrunner | round arches, slot or recessed grille, round or hidden lamps, chrome pull handles |
| B American, modern and 80s | duskrider, vexhammer, nightrasp, coldharrow | kumotori, high waist | slab flanks, slit or stacked lamps, light bars |
| C all-wheel drive and hatches | yoarashi, tetsuarashi, yamori, oboro, hibana | kumotori | square arches, vents, four-door (yamori) and hatch (hibana, oboro) |
| D light and low Japanese | tsumuji, kagero, akatombo, amagumo | kumotori | small or round bodies, pop-up lamps, mid-engine (amagumo) |

gallowmane (1967 long-bonnet fastback racer), bramblefang (1969 wide-hipped short-deck coupé), nightrasp (2022 slit lamps, very high waist), yoarashi (1989 boxy turbo coupé, `pw` 3–4) and
tetsuarashi (2011 heavy coupé, angular canopy) need their id, wheelbase and wheel radius in `src/sim/cars.ts` and in the list of `tests/render/poke.mjs` before the game can load them.

Everything is fictional: an archetype, never a copy. No real badges, grille graphics, lamp signatures or stripe patterns. If someone would name a real model from one detail, change that detail.
