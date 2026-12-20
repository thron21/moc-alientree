# Alien Tree: building instructions

**[index.html](index.html)** is the interactive instructions page, laid out like the Mountain Base set. Open it with `viewer.js`, `model.json` and `img/` beside it; it needs a local web server or GitHub Pages, not `file://`.

- **Layout:** 29 numbered steps grouped into Island base, Trunk, Canopy and Ground detail. Each step has an overview picture and is split into lettered sub-steps of up to 14 pieces, 352 sub-steps in all.
- **Sub-step card:** the picture shows earlier pieces in pale blue-grey, new pieces in full colour, and a red box where they go. Beside it is a tick list with one row per piece: thumbnail, name, part ID, colour, and placement (direction from the trunk, studs out, plates up). **Show** outlines that piece on the picture. Ticks are saved in the browser.
- **3D view:** a button on every sub-step opens the build so far in full-screen 3D (three.js). Drag to turn, pinch to zoom. Earlier pieces are faded, this sub-step is in colour, and the next piece to place glows yellow. **Tick piece** ticks it and moves on; **Prev** and **Next** step through the whole build.
- **Parts list:** the full list is at the end.

Other versions:
- **[booklet.html](booklet.html):** the earlier MOC Pipeline booklet, one self-contained file, one step per screen, 183 steps.
- **[alien-tree-instructions.pdf](alien-tree-instructions.pdf):** a printable version, two steps per page.

## How it's made

The pages are generated from `model/alien-tree.ldr`, so they stay in step with the model.

```
python3 tools/instructions/stepper3d.py model/alien-tree.ldr instructions/substeps.json     # steps, sub-steps, cameras
node    tools/instructions/glrender3d.js three.min.js viewer/model.json instructions/substeps.json RENDERS   # ~25 min
python3 tools/instructions/book3d.py LDRAWDIR model/alien-tree.ldr instructions/substeps.json RENDERS instructions
cp tools/instructions/viewer3d.js instructions/viewer.js; cp viewer/model.json instructions/
```

Each sub-step is rendered in three passes:
- colour;
- part IDs, which give the edge lines;
- the new pieces only, which give the red box and the per-piece outlines (so a piece hidden behind others still shows where it goes).

`three.min.js` comes from `npm install three@0.128.0`, and the renders use headless Chromium (Playwright) with SwiftShader. The page itself loads three.js 0.160.0 from jsDelivr.

The older booklet and PDF come from `stepper.py`, `glrender.js`, `booklet_html.py`, `booklet.py` and `make_pdf.js`.

## Before building from these

These instructions come from the v0.2 model, which hasn't been checked in Studio. Three things to know (details in `docs/build_v0.2_notes.md`):
- Four of the limb ends meet their platform at an angle, so they need angled Technic connectors.
- The strands need extra ties to the core.
- The organic pieces (curly shoots, ferns, root tails, lantern chains) are placed by eye.
