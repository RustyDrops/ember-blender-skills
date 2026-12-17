---
name: blender_effects
description: One-line ambient effects for Blender scenes. Use when Rusty asks for fireflies, a moon, rain, smoke, or mist in a Blender scene. The tool lives at ~/workspace/blender-one-line-tools/07-effects/: a master prompt carrying the cottage night-scene failure lessons, plus working add_fireflies, add_moon, and add_rain builders.
---

# Blender Effects

The toolkit lives at `~/workspace/blender-one-line-tools/07-effects/`:
- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's line, to the builder model (Ember when available, Luna via Codex otherwise).
- `effects.py` — `add_fireflies()` (soft sprites, varied, drifting low), `add_moon()` (full clear disc, procedural maria/craters, matching cool light, no halo), `add_rain()` (slanted looping streaks). Each lands in its own Effects collection.

Blender on this VM: `~/workspace/tools/blender-5.3.0-linux-x64/blender` (Cycles CPU; EEVEE crashes headless). Blender 5.3 layered actions keep fcurves on `strip.channelbags[0].fcurves`.

## Rules that are not negotiable

1. Fireflies are never hard round dots: soft falloff, small, dim, varied size and brightness, some elongated. They glow; they do not light the scene.
2. The moon shows its whole disc, clear of trees and ridges from the scene's real camera, with NO halo ring (the first cottage moon had an eclipse ring and was half-hidden; both were defects).
3. Rain is streaks, not drops, and the wet surfaces sell it more than the streaks do.
4. Smoke and mist stay thin and break up; a solid column or uniform fog box flattens the scene.

## QA gate

View the effect rendered in the scene at full size before reporting, phone size first (does it read in one glance without shouting), then close (soft edges, nothing clipped, light agreeing with sources). State defects plainly; unverifiable means UNCHECKED DRAFT.
