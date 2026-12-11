# Escapement — status (2026-12-07)

Scroll-driven 3D explainer of a mechanical watch. Runs end to end; live at https://escapement.willgerstung.com.

Run: `cd web && npm run dev -- --host 127.0.0.1` → http://127.0.0.1:5183/
Test URLs: `?beat=k` (0–52), `?chapter=n`, `?explore`, `?skipload`, `?dpr=2` (pins resolution),
`?debug=noao,noshadow,nobloom,nosmaa,nopost`.

## Layout
- `spec/movement.json`, `spec/SPEC.md` — the contract (Calibre G-01, mm, +Z = dial). `spec/meta/*.json` per group.
- `blender/watchlib.py`, `blender/parts/<part>.py`, `blender/run.sh` — one headless script per part → `web/public/parts/<part>.glb` (46 parts).
- `web/src/three/` engine (sim, rig, materials, finishes, springs, post, explore). `web/src/content/chapters.ts` + `poses.ts` = all copy and camera keyframes. `web/src/story`, `web/src/ui` = scroll story and explore UI. `web/src/state/stage.ts` + `web/src/data/parts.ts` = engine/UI contract.
- Tools in `web/scripts/`: `shot.mjs` (pose → PNG, `--fps`), `beats.mjs` + `sheet.mjs` (all-beat contact sheets), `scrollrun.mjs` (cold real-scroll run), `verify.mjs` (explore + motion probes).

## Frame rate at full Retina resolution (done 2026-12-07)
Goal: hold full resolution. Measured at 1440x900 @2x on an M4, uncapped (`web/scripts/perf.mjs`
does live interleaved A/B of render stages; `shot.mjs --fps` for single numbers):
- Bridge view 56 -> 71 fps; macro close-up with depth of field 33 -> 57 fps.
- A cold real-scroll run (`scrollrun.mjs`) now ends at pixel ratio 2 (was 1.5).
What did it: N8AO transparency passes off; depth of field forced to CSS resolution (its CoC/mask/far
buffers ignore resolutionScale); `gl.transmissionResolutionScale = 0.35` (only the jewels refract);
shadow map 2048, every other frame; quality ladder sheds AO, then bloom, then resolution.
Left on the table: AO still ~3.5 ms, shadows ~2.5 ms; a depth prepass might cut scene shading.
Not checked: whether the scroll run shed AO on the way (only final pixel ratio is reported).

## Known weak spots
- Escapement pacing: action is ~0.5 s in every 7 s at 0.03×; tie beat phase to scroll across beats 26–29.
- Time-setting: not confirmed that the hands advance when the crown is turned in the set position.
- Beat 48 copy says the hands move while they are hidden.
- Mainspring coils read as a band at small size; not inspected at full size.
- Balance staff stops short of its plate jewel; stem pilot unsupported in the set position (both hidden).
- Parts are 19 MB uncompressed.

## Search (SEO)

- `npm run build` ends with `scripts/prerender.mjs`: it writes the story as a real `<article>` into the built
  pages (in `#seo`, outside `#root`, so it survives the app mounting; with scripts on it sits behind the canvas
  and is `inert`), plus title, description, canonical, share-card tags, JSON-LD, `sitemap.xml`, `robots.txt`.
- Ten chapters have their own address (`/mainspring`, `/escapement`, …): `web/src/content/routes.ts` is the one
  table, read by the app (opens the story at that chapter), the rail (real links) and the prerender
  (`dist/<slug>.html`, served by Vercel `cleanUrls`). Add a chapter page by adding a row.
- Run the prerender only through `npm run build`; it refuses a dist that is already prerendered.
- The tourbillon (Calibre G-02, skeleton) is parked on branch `g02`, not on the live site.
