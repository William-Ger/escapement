# Calibre G-01 — build contract

An original hand-wound, small-seconds mechanical movement (the layout is in the spirit of a
big pocket-watch calibre, but every dimension here is ours). It is the subject of a scroll-driven
web explainer, so **mechanical correctness and realistic finish both matter**: a viewer will
watch each mesh turn in slow motion from 3 cm away.

`spec/movement.json` is the single source of numbers. Read it in scripts via `watchlib.SPEC`.
Do not edit it; put anything you need to publish in `spec/meta/<group>.json`.

## Frame and units

- 1 unit = 1 mm.
- **+Z = dial side, −Z = bridge / caseback side.** +X = 3 o'clock (crown), +Y = 12 o'clock,
  as seen looking at the dial. Seen from the bridge side, X is mirrored.
- Movement origin = centre arbor axis, Z = 0 at the dial-side face of the mainplate.
- The glTF exporter converts to Y-up: three.js position = (x, z, −y); a rotation about
  movement +Z is the same-signed rotation about three.js +Y.

## Authoring rules

1. **One part = one script = one GLB**: `blender/parts/<name>.py` → `web/public/parts/<name>.glb`
   (+ `<name>.json` written by `export_part`). The GLB holds one mesh named `<name>`.
2. Geometry is authored at its **true movement Z**.
3. **Rotating parts** have their rotation axis on local Z through the origin (author them at the
   origin; the runtime places them at the arbor XY from movement.json).
   **Static parts** are authored in full movement coordinates.
   **Stem-axis parts** (stem, crown, winding pinion, sliding pinion) are authored in full
   movement coordinates; they rotate about the line y = 0, z = −2.6.
4. **Gear phase convention**: at rotation 0 a tooth (wheel) or leaf (pinion) is centred on local
   +X. A wheel and pinion on one arbor both obey it. The runtime phases every mesh from this.
5. **Materials are slot names only**, from `watchlib.MATERIALS`. The runtime owns the real
   shading (finishes like Geneva stripes, perlage and snailing are runtime textures on the planar
   UVs `export_part` writes). Never bake, never add textures. Choose slots deliberately:
   brass = gilt train wheels; rhodium = plate and bridges; steel_polished = pinions, arbors,
   screws heads if not blued; blued_steel = blued screws / hands; ruby = jewels; gold = balance
   wheel, chatons, engraving fill.
6. **Edges**: nothing has a razor edge. Use the chamfer args, `bevel()`, or author the chamfer.
   Bridges get a visible polished bevel (anglage) of ~0.12 mm.
7. **Budgets**: ≤ 40k tris per part, ≤ 150k for mainplate / bridges / case middle / dial.
8. Run with `blender/run.sh blender/parts/<name>.py`. Headless only (the live Blender MCP socket
   is not yours). Renders must stay on CPU (already set in `review`).
9. `blender/watchlib.py` is shared and read-only. Group-specific helpers go in
   `blender/parts/_<group>_common.py`. If you find a watchlib bug, work around it locally and
   report it.
10. No git commits; the lead commits.

## Verification (mandatory)

- Every part: call `review(...)` and **Read your own PNGs**. Judge them as a watch photograph:
  proportions, tooth shape, chamfers catching light, nothing paper-thin, nothing blobby.
  Iterate until it would pass as a real component.
- Every group: write `blender/parts/_<group>_assembly.py` that imports your group's GLBs at their
  arbor positions (`import_part(name, at=xy)`), renders top/bottom/three-quarter views, and check
  clearances by eye and by bbox numbers. Where gears mesh, render a close-up at the mesh point.
- Report: parts built, tri counts, anything that deviates from this spec, anything a neighbour
  needs to know, and the PNG paths that best show the result.

## Z stack (mm) — see `zLevels` in movement.json

| z | what |
|---|---|
| +3.6 … +2.8 | crystal |
| +2.0 / +1.7 / +1.6 | minute hand / hour hand / seconds hand |
| +1.0 … +1.4 | dial |
| 0 … +1.0 | motion works (cannon pinion, minute wheel, hour wheel, setting wheels) |
| −1.0 … 0 | mainplate |
| −3.3 … −1.0 | train space: barrel, train wheels, escapement, balance, stem |
| −4.0 … −3.3 | bridges (barrel bridge, train bridge); balance cock is −4.0 … −3.5 |
| −4.35 … −4.0 | ratchet wheel + crown wheel, on top of the barrel bridge |
| −6.2 | caseback outer face |

## Parts and owners

**gears** — barrel (hollow drum, 78 teeth at the plate end, open towards −Z, inner radius 7.0 for
the runtime's procedural mainspring, plus a hook on the inner wall), barrel_lid, barrel_arbor
(core r 1.3 with hook, square for the ratchet wheel, reaches z −4.4), center_wheel (pinion 12 +
wheel 64 + arbor running through the plate to z +0.95 for the cannon pinion), third_wheel
(exists as a first pass: refine it), fourth_wheel (long arbor through the plate to z +1.75 for
the seconds hand), ratchet_wheel (with its screw), crown_wheel (with core + screw),
cannon_pinion (tube to z +2.1), minute_wheel (+ pinion), hour_wheel (tube to z +1.8, clears the
cannon tube), intermediate_setting_wheel, setting_wheel (long: z −1.9 … +0.35).

**escapement** — escape_wheel (15 club teeth, tip r 2.4, + 7-leaf pinion + arbor), pallet_fork
(lever, two ruby pallet stones, arbor, fork horns, guard pin), balance_wheel (rim, arms, staff,
double roller, ruby impulse jewel at r 0.9, hairspring collet; **no hairspring** — the runtime
generates it), pallet_bridge (+ its screws), balance_cock (foot in `keepOut.balanceCockFoot`, arm
to the balance axis, shock-protection jewel setting, regulator, hairspring stud, screw),
banking_pins. Publish `spec/meta/escapement.json` (see below).

**structure** — mainplate (r 18.3, z −1…0, pivot jewel holes, recesses, a stem block with the
stem bore, posts for the minute wheel and setting wheels on the dial side, dial feet holes),
barrel_bridge (covers barrel + centre + crown-wheel area; slot so the winding pinion reaches the
crown wheel), train_bridge (covers third, fourth, escape), screws_barrel_bridge,
screws_train_bridge, jewels_plate, jewels_bridges, click, click_spring. Bridges are a plate at
z −4.0…−3.3 with feet down to the mainplate (z −1.0); feet must clear every wheel. Respect
`keepOut` (balance swing cylinder, balance-cock foot, stem corridor).

**keyless** — stem, crown, winding_pinion, sliding_pinion, setting_lever, yoke, yoke_spring.
Publish `spec/meta/keyless.json` with each moving part's transform in the two states
(`wind`, `set`).

**case** — dial (with applied/printed indices, sub-seconds at 6, text as geometry), hand_hour,
hand_minute, hand_seconds (each authored pointing +Y at rotation 0, origin on its axis),
case_middle (with lugs), bezel, crystal, caseback (display back ring), caseback_crystal,
strap_top, strap_bottom (short leather stubs that leave the lugs; slot `leather`).

## Kinematics the runtime will apply (author geometry that survives it)

- Seen from the dial, hands turn clockwise = **negative** rotation about +Z.
  Centre arbor −, third +, fourth −, escape wheel **+**, barrel +. Minute wheel +, hour wheel −.
- Meshing pair A→B with centre-line angle α = atan2(B − A):
  θ_B = α + π + π/z_B − (θ_A − α)·z_A/z_B.
- Balance: θ_b(t) = A·sin(2π·2.5·t), A = 270°. θ_b = 0 is the rest position: the impulse jewel
  lies on the line from the balance axis towards the pallet arbor.
- S = sin(clamp(θ_b/β, −1, 1)·π/2), β = `engageHalfAngleDeg`.
- Fork rotation = −θ_f·S, θ_f = `forkHalfAngleDeg`. Fork rotation 0 = lever pointing straight at
  the balance axis.
- Beat index j = round(5t); d = +1 if j is even else −1; p = (1 + d·S)/2 (0→1 across each beat).
- Escape wheel rotation = φ0 + 12°·(j + smoothstep(0.25, 1, p)), φ0 = `escapePhaseDeg`.
- `spec/meta/escapement.json`: `{ forkHalfAngleDeg, engageHalfAngleDeg, impulseRadius,
  escapePhaseDeg, hairspring: { colletRadius, outerRadius, z, studAngleDeg (direction of the
  stud from the balance axis, movement frame), turns } }`. The escapement owner must render a
  strip of ≥ 8 phases across one beat using exactly these formulas and confirm no tooth passes
  through a pallet stone.
