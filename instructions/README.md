# Alien Tree: building instructions

**[index.html](index.html)** is the instruction booklet in the MOC Pipeline format. It is one self-contained file of about 23 MB.

- **Front pages:** a cover, a colour key, a full parts inventory (3,486 pieces in 136 lots), then a contents page with links to the start of each section.
- **One step per screen,** 183 steps. Each has a large step number, the section name, a progress bar, and a pale-blue callout box listing every new part with its quantity, part ID and colour name. New parts are outlined in red, and a red "turn the model" note appears when the view changes.
- **Navigation:** pages snap into place as you scroll. The ← / Contents / → buttons are plain links, so it works in the pipeline app's preview with scripts off. Opened on its own, the arrow keys and space bar also page through it.
- **Layout:** on an iPad in landscape the parts sit beside the picture; in portrait or on a phone they stack above it.

**[alien-tree-instructions.pdf](alien-tree-instructions.pdf)** is a printable version, two steps per page.

Build order:
1. Island base: frame, rock walls, hidden deck, rim, moss and path, rock chips.
2. Trunk core.
3. Braided strands.
4. Inner limbs.
5. Leaf platforms 1–10, each followed by its own leaves and lanterns.
6. Ferns, crystals, flowers and dangling roots.

## How it's made

The booklet is generated from `model/alien-tree.ldr`, so it stays in step with the model.

```
python3 tools/instructions/stepper.py model/alien-tree.ldr instructions/steps.json        # build order + step split + cameras
node    tools/instructions/glrender.js three.min.js viewer/model.json instructions/steps.json RENDERS  # WebGL renders (~6 min)
python3 tools/instructions/booklet_html.py LDRAWDIR model/alien-tree.ldr instructions/steps.json RENDERS instructions/index.html
python3 tools/instructions/booklet.py LDRAWDIR model/alien-tree.ldr instructions/steps.json RENDERS OUT    # optional print layout
node    tools/instructions/make_pdf.js OUT alien-tree-instructions.pdf
```

`three.min.js` comes from `npm install three@0.128.0`. The renders use headless Chromium (Playwright) with SwiftShader.

## Before building from these

These instructions come from the v0.2 model, which hasn't been checked in Studio. Three things to know (details in `docs/build_v0.2_notes.md`):
- Four of the limb ends meet their platform at an angle, so they need angled Technic connectors.
- The strands need extra ties to the core.
- The organic pieces (curly shoots, ferns, root tails, lantern chains) are placed by eye.
