---
name: blender_crucible_lint
description: Lint Blender scene geometry with Crucible before render QA. Use on any built Ember Blender scene or prop, after seating and overlap checks, to catch hidden mesh defects a render cannot show: inconsistent winding, non-manifold edges, loose vertices, degenerate faces, duplicate vertices. Fixes are made in Blender, never in Crucible; Crucible is the checker.
---

# Blender Crucible Lint

Crucible is a free, MIT 3D linting tool: https://github.com/codepawl/crucible
Tested here 2026-12-18, version 0.28.0, on this VM (Node v24, needs 20.19+).
It inspects GLB files, so the gate is: export the .blend to GLB, lint,
fix in Blender, re-export, re-lint. Same slot in the pipeline as the
seating check and the overlap check: before render QA.

## Run it

Export (modifiers applied, geometry is what gets linted):

```bash
cat > /tmp/export_glb.py <<'PY'
import bpy, sys
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_apply=True)
PY
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python /tmp/export_glb.py -- scene.glb
```

Lint (JSON, per-object counts):

```bash
npx -y @codepawlhq/crucible inspect scene.glb --json
```

## How to read it, the gate

- Gate on ERRORS only: inconsistent-winding, non-manifold-edge,
  non-manifold-vertex, degenerate-face, duplicate-vertex, loose-vertex.
  Any error count above 0 on an object is a defect to fix or to name
  and accept explicitly.
- Do NOT gate on `--strict`. Strict also fails on warnings, and the
  boundary-edge warning fires on almost every normal open surface
  (clothes, hair, grass and foliage cards, open terrain banks). Those
  are open by design. Only treat boundary edges as a defect when the
  part is meant to be a closed solid (then its volume reads `none`).
- Report per object, not just totals: the defect list goes back to the
  builder as exact object names plus counts, one fix round, diffs only.

## Fixes happen in Blender, not in Crucible

- inconsistent-winding: recalculate normals outward / flip the winding
  faces on the named objects only.
- non-manifold edges: fix the joins on the named objects (extra faces
  on an edge, or parts fused where they should only touch).
- loose-vertex: delete loose. Degenerate / duplicate: clean by distance.
- Crucible's own MCP fix-and-export path was tested 2026-12-18 and is
  NOT the fix route: it downscales textures by default (2048 to 512),
  bloats the file (a 4.5 MB desk came back 10.4 MB), is slow on large
  textured assets, and its MCP server needs a Chrome binary (on this
  VM, point `--browser` at the Playwright Chromium in
  `~/.cache/ms-playwright/`). Use it to inspect via MCP if wanted;
  never ship its re-export as the fixed asset.

## Evidence, 2026-12-18 (this is why the gate exists)

These defects are invisible in a normal render; all three scenes had
already passed visual QA.

- One-line well prop v2: completely clean, 0 errors, closed volume.
- Shader-kit cottage v7: 512 inconsistent-winding errors, all in the
  three mountain meshes (180 / 176 / 156). Ember fix round in Blender
  took them to 0, verified by re-lint.
- Showcase pond v3: 15 non-manifold edges, 3 in each of the five bird
  bodies. Ember fix round took them to 0, verified by re-lint.
- Lint pulled-in assets too, and label them as such: the MPFB hero
  woman's 20 winding errors were in a MakeHuman clothing asset the
  script imported, not in geometry Ember built. Provenance first,
  then the defect count.

## QA gate

A lint pass is a count, not a render: state the before and after
counts per object in the report. The fixed scene still goes through
the normal render QA afterwards; lint-clean does not mean it looks
right, and a good render does not mean it is lint-clean.
