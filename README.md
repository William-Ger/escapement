# Escapement

A scroll-driven 3D explanation of how a mechanical watch works, and the watch model behind it.

**Live: https://escapement.willgerstung.com**

![The watch, rendered from the Blender file](docs/images/blender-assembled_dial.jpg)

Scroll through twelve chapters, from the mainspring to the hands, then explore the movement
freely: pick any part, explode the watch, flip it over, pull the crown, slow time down to watch
the escapement work.

The watch is an original design, "Calibre G-01": hand-wound, small seconds at 6, 18,000
vibrations per hour, 17 jewels. Every tooth count and position is in `spec/movement.json`, the
gear train really divides down to one turn per hour, and the motion you see is computed from
those ratios.

![Balance chapter](docs/images/web-balance.jpg)

## Two movements

| | Page | Blender file |
|---|---|---|
| **Calibre G-01**: hand-wound, small seconds, 17 jewels | [/](https://escapement.willgerstung.com) | `blender/escapement.blend` |
| **Calibre G-02**: the same movement as a skeleton watch with a one-minute tourbillon, 19 jewels | [/tourbillon](https://escapement.willgerstung.com/tourbillon) | `blender/tourbillon.blend` |

![Skeleton tourbillon, rendered from the Blender file](docs/images/blender-tourbillon-dial.jpg)
![Tourbillon cage](docs/images/blender-tourbillon-cage.jpg)

In G-02 the escape wheel, pallet fork, balance and hairspring ride in a cage that turns once a
minute. The fourth wheel drives the cage 84:84; the escape pinion rolls round a 70-tooth wheel
that is screwed to the plate. The dial, plate and bridges are open-worked, so the cage shows from
the front through an aperture between 4 and 5 o'clock. `spec/G02.md` has the layout and the kinematics.

## The Blender model

`blender/escapement.blend` and `blender/tourbillon.blend` (Blender 5.0) each hold a whole watch and every part. Reuse it for
anything; see the licence below.

| Scene | What is in it |
|---|---|
| **Assembled** | The whole watch. One object per part (48), named by part id, one collection per group. |
| **Exploded** | The same parts lifted apart along the watch axis. |
| **Components** | Every part laid flat on its own, in blocks by group, with a name label. |

![Movement side](docs/images/blender-assembled_movement.jpg)
![Exploded](docs/images/blender-exploded.jpg)
![Components](docs/images/blender-components.jpg)

- 1 unit = 1 mm. +Z is the dial side, +X is 3 o'clock.
- Every turning part has its origin on its own axis (local Z). The stem, crown and the two stem
  pinions turn about local X.
- Materials are procedural Principled BSDF setups (Geneva stripes, perlage, circular graining,
  brushing, leather). No texture files.
- Each part is marked as an asset, so the file can be used as an asset library.
- Nothing is rigged or animated. Gear ratios and positions are in `spec/movement.json` if you
  want to drive it.

Single parts are also available as glTF in `web/public/parts/<part>.glb` (material names only,
no shading).

### Rebuilding it

The model is generated, not hand-modelled.

```
blender/run.sh blender/parts/third_wheel.py   # one part  -> web/public/parts/third_wheel.glb
blender/run.sh blender/build_blend.py         # all parts -> blender/escapement.blend + renders
CALIBRE=g02 blender/run.sh blender/parts/g02/tourbillon_cage.py   # a G-02 part -> web/public/parts/g02/
blender/run.sh blender/build_blend.py -- --g02                    # -> blender/tourbillon.blend
```

`blender/run.sh` expects Blender at `/Applications/Blender.app` (macOS); edit the path for other
systems. `blender/watchlib.py` has the shared modelling helpers (gear outlines, lathe profiles,
export). `build_blend.py` places parts using `blender/assembly.json`, which
`web/scripts/dump-pose.mjs` writes from the running web app.

## The web app

Vite, React, three.js (react-three-fiber), Framer Motion, Tailwind.

```
cd web
npm install
npm run dev        # http://127.0.0.1:5183/
```

Useful URLs while developing: `/tourbillon`, `?chapter=7`, `?beat=27`, `?explore`, `?explore&part=escape_wheel`.

| Path | |
|---|---|
| `spec/` | The movement specification every part and the simulation read from |
| `blender/` | Part scripts, the shared library, the `.blend` and its build script |
| `web/src/three/` | Rendering, materials, the movement simulation, camera rig |
| `web/src/content/` | Chapter copy and camera keyframes |
| `web/src/story/`, `web/src/ui/` | The scroll story and the explore controls |
| `web/scripts/` | Screenshot, scroll-run and frame-rate harnesses (Playwright) |

## Licence

MIT, covering the code and the model. Use either for anything; keep the copyright notice.
A link back to this repository is appreciated.

Copyright (c) 2026 William Gerstung
