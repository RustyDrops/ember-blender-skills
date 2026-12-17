# NEW_CRITTER.md — creating a critter that has no builder yet

Procedure for a future run that gets a one-line description of an animal
the tool cannot build yet ("a duck by the pond", "a hedgehog under the
bush", "a mouse in the skirting"). Follow the steps in order. The point
of the tool is ANY critter from one line: the rabbit/cat/chicken
builders in `ground_critters.py` are a starter library, not the product.

## (a) Name the signature read

Write down the 1–2 features that identify the animal at distance, in
one sentence. Ears, tails and heads carry the read; spend the modelling
effort there, not on surface detail. Examples:

- frog: wide squat body, big eyes on top of the head, no tail
- owl: round body, big head facing forward with ear tufts
- fox: pointed ears, long pointed snout, long bushy tail with pale tip
- (worked in code: `SPECS["frog"]`, `SPECS["owl"]`, `SPECS["fox"]`)

## (b) Get its real size and set scale from that

Look up (or recall defensibly) the real animal's body length / height,
and design in metres at `scale=1.0`. Check rough plausibility: rabbit
body ~0.35 m, sitting cat ~0.45 m, chicken ~0.4 m, frog ~0.2 m,
owl ~0.35 m, fox body ~0.7 m. Scale is only ever checked against the
door post (2.1 m) in the render, never against the grid.

## (c) Lay out a body plan as a parts list mapped to primitives

List every part as a scaled sphere / cube / cone / cylinder, parented to
a root empty, forward = +Y (birds.py convention). Give each part a
location and size in metres. Keep it low-poly and few-parts: body,
head, the signature parts from (a), legs/feet, tail if any. Everything
must end with firm ground contact — feet, folded legs, haunches or the
body base touching z=0 exactly. Nothing floats; nothing hovers unless
the species flies (then it gets a flight path, not a perch).

## (d) Choose ONE gesture

One clear gesture beats ten details: head down grazing, ears up
listening, sitting still at the path edge, standing proud with tail up.
Write it in the spec's `gesture` field so the intent survives.

## (e) Choose ground/flight contact and edge placement

Ground critters live at edges: fence lines, path borders, under bushes,
the pond margin — never centre stage. Flight-path critters cross the
frame laterally (see birds.py / CREATE_PROMPT.md). Place with
`add_ground_group(specs, frames=..., seed=...)` at the edge coordinates,
varied heading.

## (f) Choose one subtle idle motion with an exact loop

Pick ONE animated part (ears, head, tail tip), ONE axis, a few degrees
(3–8°), a whole number of cycles over frames 1..N. Use the same
construction as `birds.flap()` / `ground_critters._idle()`: key at
quarter points across the whole interval and reuse the first key's
angle at frame N, so rotation at frame N == rotation at frame 1 within
0.001°, with no long holds. A critter frozen mid-pose in both renders
looks dead; a loop that pops at the wrap is equally wrong.

## (g) Write it as a spec for make_generic first

Add the animal as a NEW SPEC ONLY — no new builder code:

```python
SPECS["hedgehog"] = {
    "species": "hedgehog", "pose": "squat", "body_length_m": 0.25,
    "body": {"radii": (0.09, 0.125, 0.07)},
    "head": {"radii": (0.055, 0.06, 0.05),
             "snout": {"kind": "pointed", "length_m": 0.07, "radius_m": 0.028},
             "ears": {"kind": "round", "length_m": 0.035},
             "eyes": {"style": "side", "radius_m": 0.011}},
    "tail": {"kind": "none"},
    "legs": {"count": 4, "length_m": 0.05, "stance_m": 0.12, "radius_m": 0.014},
    "colours": {"body": (0.42, 0.34, 0.24), "accent": (0.30, 0.24, 0.18),
                "pale": (0.72, 0.66, 0.56)},
    "gesture": "low snuffling stance, snout pointed at the ground",
    "idle": {"part": "head", "axis": "x", "degrees": 4, "cycles": 6},
}
```

Spec fields: `pose` (`standing|sitting|perched|squat`), `body_length_m`
or `height_m`, `body.radii`, `head.radii`, `head.snout.kind`
(`pointed|long|beak|round|none`), `head.ears.kind`
(`pointed|long|tufts|horns|round|none`), `head.eyes.style`
(`side|front|top`), `tail.kind`
(`long|bushy|curled|short|feathers|none`) with `length_m`/
`thickness_m`, `legs{count,length_m,stance_m,radius_m,folded_back}`,
`wings`, `colours`/`colors` (`body`, `accent`, `pale`), `idle`
(`part`, `axis`, `degrees`, `cycles`), and `parts` — an escape hatch of
extra primitive parts (`kind`, `loc`, `radii|size|radius+depth`, `rot`
in degrees, `parent: body|head`, `mat`) for anything the named fields
cannot express. Build it with `make_generic(spec, name, mat, scale,
frames)` or place it via `add_ground_group([{"kind": "hedgehog",
"at": (x, y)}], ...)`.

Only if the spec genuinely cannot express the animal (a body plan the
pose branches and `parts` cannot reach) add a dedicated builder —
mirroring `make_rabbit`/`make_cat`/`make_chicken` in style — and say in
DONE.txt why the spec was not enough.

## (h) QA: render against the door post

Render on the stage (`blender -b --python ground_lab.py -- your_script.py
out_prefix`, or `critter_lab.py` for flyers) at frame 1 and a mid frame,
plus one close view. Check, in this order:

1. **Contact** — base at z=0, no floating, no sinking; feet/haunches read.
2. **Read** — the signature from (a) identifies the animal at scene distance.
3. **Scale** — against the 2.1 m door post, not the grid.
4. **Gesture** — the one gesture from (d) is legible in at least one render.
5. **Loop wrap** — rotation at frame N == frame 1 (within 0.001°), motion
   present mid-interval, no holds, no pop.

List defects, fix with diffs, render again. Report in DONE.txt terms:
API used, measured size at scale 1.0, gesture, idle motion and how the
loop wraps exactly, and `py_compile` result. Do not claim render QA you
did not do.
