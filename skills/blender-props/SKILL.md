---
name: blender_props
description: One-line props for Blender scenes, with procedural materials. Use when Rusty asks for a prop from a short description. The tool lives at ~/workspace/blender-one-line-tools/03-props/: a master prompt, a 3-view stage (prop_lab.py), and surfaces from ../01-textures/. Builder route: Ember 1.1 via Muse Code on VM1.
---

# Blender Props

The toolkit lives at `~/workspace/blender-one-line-tools/03-props/`:
- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's one line, to the builder (Ember 1.1 via Muse Code on VM1, `muse-ember-1.1`; Luna via Codex only if Rusty routes it there).
- `prop_lab.py` — stage that renders any prop script (must define `build_prop()`) from front, side, and a LOW camera at the base.
- Surfaces come from `../01-textures/CREATE_PROMPT.md`.
- Seating QA: `../04-seating-check/seat_check.py` on a saved .blend of the prop.

Blender on this VM: `~/workspace/tools/blender-5.3.0-linux-x64/blender` (Cycles CPU).

## Workflow (Rusty's call, 2026-12-17)

1. **Make the prop with materials first.** Geometry for silhouette, joins modelled not stacked, ground contact designed, every hero surface a procedural material (signal, ramp with dark in recesses, bump and roughness from the same signal). No flat single-colour hero surfaces.
2. **Render and QA before reporting.** prop_lab front / side / low, viewed at full size by Ann herself; seat checker run, with its known blind spot stated (it flags purpose-suspended and hollow parts as FLOATING; cross-check those against the renders). Report defects plainly.
3. **Then ask: would you like volume added?** Volume means true relief: material displacement (or geometry) so grooves, mortar, grain actually indent / bulge instead of reading as colour and bump only. It is a separate, optional step because it costs: longer renders (the well went ~3 min to ~8 min for three views) and a bigger .blend (164 KB to 262 KB). Never add volume unasked, and never present colour-only relief as volume.
4. Nothing posts anywhere; Rusty approves the exact version.

## Lessons already paid for (wishing well, 2026-12-17)

- Posts (or any part) must not run down the outside face of another part where it gets cut by it: a post ends at the rim top with a hidden socket, never down the stone side.
- Displacement direction is checkable and was shipped inverted once: mortar bulged out like icing instead of sinking. Verify in the LOW view which side of the signal is high before calling it done.
- Blender 5.3 node inputs are keyed by display names WITH spaces ("Detail Scale", "Brick Width", "Mortar Size"). Identifier-style keys crash the script.
- Stone from bare Voronoi reads as dimpled blobs; coursed stone needs a Brick signal with dark mortar recesses.
- A builder's "QA passed" is not QA. Ann renders and views herself.
- Volume payoff, measured 2026-12-17 on five scene props (lantern post, signpost, birdbath, bench, stepping stones): displacement earns its render time on structured relief (well mortar, stepping-stone rims) and is mostly wasted on mottled noise stone and plain wood, where 9 mm of relief barely shows at render size. When asking the volume question, name which props have structured relief worth carving and which would gain little.
- Bench orientation: the bench prop's back faces the prop_lab front camera (seat faces +Y); rotate 180 to face a path, or yaw it toward its focal point when assembling a scene.
