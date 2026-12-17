# One-Line Critters

Add living movement to a Blender scene from one line: "a few birds
crossing the evening sky", "two rabbits by the fence".

- `CREATE_PROMPT.md` — the master prompt, carrying the cottage bird
  lessons: flight paths cross the frame and never fly at the camera, a
  distant critter is a silhouette with a rhythm, vary height speed size
  and phase, critters obey the scene's time (day birds in a night scene
  are a defect unless they are deliberate silhouettes), scale is checked
  against a door or roofline, never by eye.
- `birds.py` — the proven bird: articulated wings, exact-loop flap
  keyframes, and `add_flock()` placing birds on lateral arcs at varied
  height, speed, size, and phase.
- `critter_lab.py` — a stage with a door-height post and roofline block
  for scale checks, rendering the flight at its start and mid frames.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python critter_lab.py -- my_critters.py out/flock
```
- `ground_critters.py` — ground critters at edges: `make_rabbit`
  (listening/grazing), `make_cat` (sitting), `make_chicken`, plus the
  generic spec-driven `make_generic(spec)` with worked `SPECS` for
  frog, owl, and fox. Any new critter is a new spec, not new code.
  Idle motions loop exactly (frame N == frame 1), base at z=0.
- `ground_lab.py` — ground stage: fence line, door-height post for
  scale, low camera, renders start and mid frames.
- `NEW_CRITTER.md` — the development procedure for a species with no
  builder yet, from one line to a tested spec.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python ground_lab.py -- my_ground.py out/ground
```
