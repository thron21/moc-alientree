# Alien Tree: building instructions

**[alien-tree-instructions.pdf](alien-tree-instructions.pdf)**: 98 pages, 183 steps, 3,486 pieces (LDraw build v0.2).

| Pages | Contents |
|---|---|
| 1 | Cover |
| 2 | Build overview: section index and four views |
| 3–94 | Steps 1–183, two per page |
| 95–98 | Parts list |

Build order:
1. Island base: frame, rock walls, hidden deck, rim, moss and path, rock chips (steps 1–39).
2. Trunk core (40).
3. Braided strands (45).
4. Inner limbs (63).
5. Leaf platforms 1–10, each followed by its own leaves and lanterns (70–177).
6. Ferns, crystals, flowers and dangling roots (178–183).

## How it's made

The instructions are generated from `model/alien-tree.ldr`, so they stay in step with the model.

```
python3 tools/instructions/stepper.py model/alien-tree.ldr instructions/steps.json        # build order + step split
node    tools/instructions/glrender.js three.min.js viewer/model.json instructions/steps.json RENDERS  # WebGL renders
python3 tools/instructions/booklet.py LDRAWDIR model/alien-tree.ldr instructions/steps.json RENDERS OUT
node    tools/instructions/make_pdf.js OUT alien-tree-instructions.pdf
```

`three.min.js` comes from `npm install three@0.128.0`. The renders use headless Chromium (Playwright) with SwiftShader. A full run takes about 12 minutes.

## Before building from these

These instructions come from the v0.2 model, which hasn't been checked in Studio. Three things to know (details in `docs/build_v0.2_notes.md`):
- Four of the limb ends meet their platform at an angle, so they need angled Technic connectors.
- The strands need extra ties to the core.
- The organic pieces (curly shoots, ferns, root tails, lantern chains) are placed by eye.
