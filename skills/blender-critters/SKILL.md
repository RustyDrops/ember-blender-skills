---
name: blender_critters
description: One-line ambient critters for Blender scenes. Use when Rusty asks for birds, a flock, or other living movement in a Blender scene from a short description. The tool lives at ~/workspace/blender-one-line-tools/06-critters/: a master prompt carrying the cottage bird lessons, a working bird/flock builder, and a stage for scale and flight QA.
---

# Blender Critters

The toolkit lives at `~/workspace/blender-one-line-tools/06-critters/`:
- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's line, to the builder model (Ember when available, Luna via Codex otherwise).
- `birds.py` — articulated bird with exact-loop flap keyframes and `add_flock()` on lateral arcs.
- `critter_lab.py` — stage with a door-height post and roofline for scale checks; renders flight start and mid frames.

Blender on this VM: `~/workspace/tools/blender-5.3.0-linux-x64/blender` (Cycles CPU; EEVEE crashes headless). Note for any animation code: Blender 5.3 layered actions keep fcurves on `strip.channelbags[0].fcurves`, not `action.fcurves`.

## Rules that are not negotiable

1. Flight paths cross the frame laterally, never at the camera (first cottage flock flew at the lens and read as an attack).
2. A distant critter is a silhouette with a rhythm: body, wings, exact-loop flap. Vary height, speed, size, phase.
3. Critters obey the scene's time: day birds in a night scene are a defect unless deliberate silhouettes.
4. Scale is checked against a door or roofline in the render, never by eye.

## QA gate

View the stage renders (start and mid flight, plus one close view) at full size before reporting. A bird rendered only with wings flat looks dead; the mid frame should catch a flap pose. State defects plainly; unverifiable means UNCHECKED DRAFT.
