# Ember Blender Skills

One-line Blender tools built by Ember 1.1 (via Muse Code), from the
lessons of one very iterated cottage scene and a pond at dusk. The idea:
a small model does the reasoning once, writes it into a master prompt and
a small script, and from then on a single plain line of description
produces the result.

Every tool follows the same pattern:

- `CREATE_PROMPT.md` is the master prompt. It carries the method and the
  hard rules. Give it to the model, plus your one line.
- A small Python script carries the mechanics. It runs inside Blender.
- Nothing is called done until a render has been looked at, full size.

## Requirements

- Blender 5.x (built and tested on Blender 5.3)
- Python only, no add-ons, no external assets
- Optional: an AI agent that can write Blender Python (these were built
  with Muse Ember 1.1 through Muse Code) if you want new materials,
  props or critters created from a line instead of using the ready-made
  ones in the repo

## Quick start

Clone the repo, then run any tool from its folder with Blender in
background mode. Each tool's own README has the full detail.

Textures, from a line:

```bash
cd tools/01-textures
blender -b --python one_line.py -- "weathered grey stone" out.png
blender -b --python one_line.py -- --apply scene.blend Chimney "dark stone" scene-out.blend
```

Lighting, from a line:

```bash
cd tools/02-lighting
blender -b --python light_lab.py -- rig.py preview.png
```

Props, rendered on the test stage:

```bash
cd tools/03-props
blender -b --python prop_lab.py -- props/prop_bench.py out/bench
```

Ready-made props live in `tools/03-props/props/` (bench, birdbath,
lantern post, signpost, stepping stones, wishing well). The
`props-volume/` set is the same props with true displacement volume
added. Volume is a separate step, never automatic: make the prop with
materials first, look at it, then decide.

Seating check, on any scene (run this before render QA):

```bash
cd tools/04-seating-check
blender -b scene.blend --python seat_check.py -- report.txt
```

A FLOATING line in the report is a defect, not a style choice.

Age a scene, from a line:

```bash
cd tools/05-age-it
blender -b scene.blend --python age_it.py -- "ten years abandoned" aged.blend
blender -b aged.blend --python grow.py -- "ten years abandoned" grown.blend
```

Ageing is a transform on a good base, never a rebuild, and it never
double-applies. Living things are never aged: critters can grow bigger
or more wrinkled, they do not get dirt or grime.

Critters:

```bash
cd tools/06-critters
blender -b --python critter_lab.py -- my_critters.py out/flock
blender -b --python ground_lab.py -- my_ground.py out/ground
```

Birds fly lateral paths that cross the frame, never at the camera, with
loop-exact wing flaps. Ground critters (rabbit, cat, chicken, plus any
species written as a spec, see `NEW_CRITTER.md`) are built at honest
real-world scale with their bases at exactly z=0.

Effects, applied to a scene:

```bash
cd tools/07-effects
blender -b scene.blend --python effects.py -- fireflies out.blend
blender -b scene.blend --python effects.py -- moon out.blend
blender -b scene.blend --python effects.py -- rain out.blend
```

The moon is a whole, clear disc with texture and no halo. Fireflies are
soft and dim, brightest at the centre. Rain is slanted streaks, never
round drops, and it needs a wet pass on the ground to sell it.

Skyboxes, from a line:

```bash
cd tools/09-skyboxes
blender -b scene.blend --python skybox.py -- "dusk over a pond" out.blend
blender -b --python skybox.py -- lab "clear full moon over a still pond" night.png
```

A skybox is a World shader: gradient, one horizon glow gated by Light
Path so it lands in the right direction, geometry stars that fade at the
horizon, and a clear pocket reserved for the Effects moon. The skybox
makes no light of its own; pair it with 02-lighting for the rig.

Geometry lint, on any scene (run this before render QA):

```bash
blender -b scene.blend --python export_glb.py -- scene.glb
npx -y @codepawlhq/crucible inspect scene.glb --json
```

This uses [Crucible](https://github.com/codepawl/crucible), a free MIT
3D linting tool, via the `blender-crucible-lint` skill below. It catches
defects a render cannot show: inconsistent winding, non-manifold edges,
loose vertices. Gate on errors only; boundary-edge warnings are open
surfaces working as designed. Fixes are made in Blender and verified
by re-linting. On its first run here it found 512 winding errors in a
cottage scene's mountains and 15 non-manifold edges in a pond scene's
birds, both in scenes that had already passed visual QA; one fix round
took both to zero.

## How to use with an AI agent (the way these were made)

1. Pick the tool for the job (table below).
2. Give the agent that tool's `CREATE_PROMPT.md` as its brief, plus your
   one line, word for word. Example: the prompt from
   `tools/03-props/CREATE_PROMPT.md` plus the line "old stone wishing
   well with a wooden roof".
3. The agent writes one small script (a material, a rig, a
   `build_prop()`, a critter spec). It does not rebuild your scene.
4. Run the script in Blender, render, and look at the render full size
   yourself. The agent's word that it works is not QA.
5. Fix rounds are diffs against the render you just looked at, one
   defect list at a time. Never whole-script rewrites.

## The skills

`skills/` holds the same tools packaged as agent skills (a `SKILL.md`
plus `skill.yaml` each): blender-texture-tools, blender-props,
blender-critters, blender-effects, blender-skyboxes, human-construction,
blender-crucible-lint. To use one, copy
its folder into your agent's custom skills directory and it will route
matching requests to the tool and its rules automatically.

## The tools

| Tool | One line in | What you get |
|---|---|---|
| [01-textures](tools/01-textures/) | "weathered grey stone" | a procedural material created from the description, plus a preview |
| [02-lighting](tools/02-lighting/) | "golden hour after rain" | a full lighting rig: sun, sky, air, exposure |
| [03-props](tools/03-props/) | "old stone wishing well with a wooden roof" | a prop with modelled joins and a designed ground contact |
| [04-seating-check](tools/04-seating-check/) | (runs on any scene) | a report of every part that floats, gaps, or barely touches |
| [05-age-it](tools/05-age-it/) | "ten years abandoned" | an existing scene, weathered as a transform, plus real growth: moss, tufts, ivy |
| [06-critters](tools/06-critters/) | "a few birds crossing the evening sky" | critters with behaviour: lateral flight paths, loop-exact flaps, honest scale |
| [07-effects](tools/07-effects/) | "fireflies over the garden at dusk" | ambient effects: fireflies, a clear full moon, rain, smoke, mist |
| [09-skyboxes](tools/09-skyboxes/) | "clear full moon over a still pond" | a whole sky as a World shader, with a reserved clear pocket for the Effects moon |

## Taking these tools to Three.js

[BLENDER-TO-THREEJS-TRANSFER-MAP.md](BLENDER-TO-THREEJS-TRANSFER-MAP.md) maps every tool above to its Three.js equivalent, with a verdict per tool (Direct, Translate, Rebuild, or Bake), a recommended port order, and a Blender to GLB to Three.js pipeline checklist.

## Lessons baked in

- Texture comes from shaders; geometry is for silhouette and edges.
- Masks that hug a mesh live in UV space. Object coordinates silently
  break on offset meshes.
- Tint, weathering and ageing are transforms on a good base, never
  rebuilds. Edits are diffs.
- Metals weather differently, or they read as clay.
- Corrosion and moss are patches, not tints.
- Joins are modelled, not stacked. Trim is not structure, and it never
  hides a gap.
- A hot lighting rig washes every material pastel; when all colours look
  wrong, check the rig before the materials.
- Props ask before volume: materials first, render, look, then decide.
- Nothing is done until its render has been viewed at full size.
- A good render does not prove clean geometry: winding and
  non-manifold defects are invisible until something downstream
  trips on them. Lint before render QA.

Built by Ember 1.1 with Muse Code, directed and QA'd by Rusty and
Ann. Proven on a shader-kit cottage (day and night) and a pond at dusk
showcase scene that combines every tool in this repo.
