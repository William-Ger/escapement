# Escapement — status (2026-12-07)

Scroll-driven 3D explainer of a mechanical watch. Runs end to end; committed locally (no remote).

Run: `cd web && npm run dev -- --host 127.0.0.1` → http://127.0.0.1:5183/
Test URLs: `?beat=k` (0–52), `?chapter=n`, `?explore`, `?skipload`, `?dpr=2` (pins resolution),
`?debug=noao,noshadow,nobloom,nosmaa,nopost`.

## Layout
- `spec/movement.json`, `spec/SPEC.md` — the contract (Calibre G-01, mm, +Z = dial). `spec/meta/*.json` per group.
- `blender/watchlib.py`, `blender/parts/<part>.py`, `blender/run.sh` — one headless script per part → `web/public/parts/<part>.glb` (46 parts).
- `web/src/three/` engine (sim, rig, materials, finishes, springs, post, explore). `web/src/content/chapters.ts` + `poses.ts` = all copy and camera keyframes. `web/src/story`, `web/src/ui` = scroll story and explore UI. `web/src/state/stage.ts` + `web/src/data/parts.ts` = engine/UI contract.
- Tools in `web/scripts/`: `shot.mjs` (pose → PNG, `--fps`), `beats.mjs` + `sheet.mjs` (all-beat contact sheets), `scrollrun.mjs` (cold real-scroll run), `verify.mjs` (explore + motion probes).

## In progress: frame rate at full Retina resolution (uncommitted)
William was disappointed the resolution steps down. Measured at 1440×900 @2x, bridge view:
baseline 56 fps (p95 35 ms) → 65 fps (p95 17 ms) after:
- `post.tsx`: N8AO `autoDetectTransparency = false`, `transparencyAware = false` (it was re-rendering the scene twice per frame); AO samples 12 → 6, denoise 4 → 3.
- `Scene.tsx`: shadow map 4096 → 2048, updated every other frame.
- `WatchCanvas.tsx`: quality ladder now sheds AO, then bloom, then resolution.
Still to do: read the four-view fps run (`review/perf/`), compare AO look before/after by eye, run
`scrollrun.mjs` to see which rung a cold scroll settles on, then commit. Remaining cost: AO pass
(82 fps without it), composer overhead (127 fps with no post at all).

## Known weak spots
- Escapement pacing: action is ~0.5 s in every 7 s at 0.03×; tie beat phase to scroll across beats 26–29.
- Time-setting: not confirmed that the hands advance when the crown is turned in the set position.
- Beat 48 copy says the hands move while they are hidden.
- Mainspring coils read as a band at small size; not inspected at full size.
- Balance staff stops short of its plate jewel; stem pilot unsupported in the set position (both hidden).
- Parts are 19 MB uncompressed (compress before deploy). Not deployed.
- Design libraries: shadcn + one Aceternity idea used; the other five not consulted.
