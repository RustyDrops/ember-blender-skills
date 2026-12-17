---
name: blender_texture_tools
description: One-line procedural Blender materials. Use when Rusty (or a build brief) asks for a texture or surface in Blender from a short description ("weathered grey stone", "rusty iron", "mossy stucco"): the toolkit at ~/workspace/blender-texture-tools turns the line into a shader-node material from the proven Ember shader-kit library, renders a preview, and the result is QA'd at full size before it is called done. Also use it to apply a one-liner onto a named object in an existing .blend, and as the starting point when a scene build needs new surfaces.
---

# Blender Texture Tools

The toolkit lives at `~/workspace/blender-texture-tools/`:
- `materials.py` — 14 procedural builders (wood, beam, stone, stucco, shingle, brick, concrete, marble, iron, brass, glow, water, foliage, ground), extracted from the working Ember shader-kit cottage graphs, plus post-build transforms (tint, scale, roughness shift, weathering).
- `one_line.py` — the one-line interface and demo/apply runners.
- `README.md` — full word lists and the lessons.

Blender on this VM: `~/workspace/tools/blender-5.3.0-linux-x64/blender` (Cycles CPU; EEVEE crashes headless here).

## The two routes

**Generative (primary, Rusty's call Dec 17, 2026).** The point of this toolkit is creation from a description, not lookup. For any new surface, hand the builder model (Ember when her quota allows, Luna via Codex otherwise) the master prompt in `CREATE_PROMPT.md` plus the user's one line. The builder composes a fresh material from the description, renders a preview, lists its own defects, fixes them with diffs, and only then reports. The library is calibration, not a source: at most one entry consulted when stuck, never shipped as the answer to a new description. A created material that passes QA may be added to the library afterwards, labelled as created from its description.

**Library (fallback and calibration).** For a surface the library already covers exactly, or when no builder model is available, use the one-liner below.

## Make a texture from one line (library route)

```
cd ~/workspace/blender-texture-tools
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python one_line.py -- "weathered grey stone" previews/stone.png
```

Default mode builds a demo scene (bevelled cube + sphere on a ground disc), applies the material, renders a preview. A material word picks the builder, a colour word tints it, finish words (dark, polished, weathered, rusty, mossy, big, fine, glowing) adjust it. Word lists are in the README.

Apply onto an object in an existing scene instead:

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python one_line.py -- --apply scene.blend Chimney "dark stone" scene-out.blend
```

From Python (inside any Blender script): `import materials as M; mat = M.build_material('stone', tint=(0.52,0.52,0.52), weather=0.7)`.

## QA gate (not optional)

Render the preview and VIEW it at full size before reporting. State per material what actually reads and what does not. Known state at v1 (Dec 17, 2026): stone strong; wood good (banded grain); iron reads as aged metal (rust subtle); brick good after the deep-red multiply fix (slightly uniform for "old"); marble reads now via distorted-noise veins (busy, more grey-marble than sparse-veined white); stucco weakest (pale, moss reads as a flat tint, needs a patch mask). Do not present a material as done on the strength of the demo sheet alone if the target use is a close-up.

## Rules baked in from the cottage builds

1. **Texture from shaders, geometry for silhouette.** Patterns belong in the node graph.
2. **Coordinate space is a silent killer.** Masks that must hug a mesh use UV space. Object coordinates assume the mesh sits at the origin; the cottage pond rendered invisible for four rounds because its alpha mask was Object-space on an offset mesh.
3. **Tint and weathering are transforms, not rebuilds.** Edit the graph with diffs; never regenerate a whole builder to change a look.
4. **Metals weather differently.** Full weathering kills the metallic read and it turns to clay. Metals get bump plus a whisper of roughness only (already coded in build_material).
5. **Colour multiply beats ramp fiddling for stubborn washes.** When a material renders pastel under AgX despite dark stops, multiply the colour output by the deep target colour; multiplication can only darken.
6. **Veins come from noise crossings, not wave bands.** The marble wave approach produced no veins at three ramp widths; distorted noise through a narrow dark ramp band works.
7. **Check your demo rig before blaming the material.** A hot demo rig (world 0.9, 900 W key) washed every colour pastel. The rig is now calmed (0.55 / 500 / 180); if colours look wrong across the whole sheet, suspect the rig first.
8. **Trim is not structure.** Fix seating before adding trim (the chimney: flashing deleted, stack pushed up).

## Adding a material

One `make_*` function in materials.py using the helpers (`new_mat`, `coord_map`, `ramp`, `noise_node`, `bump_link`), register in `BUILDERS`, add trigger words to `KINDS` in one_line.py, render a preview, view it, then update the known-state line above.
