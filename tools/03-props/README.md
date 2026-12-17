# One-Line Props

Create a Blender prop from one line: "old stone wishing well with a
wooden roof", "rusty lantern on a post".

- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's line,
  to the builder model. Surfaces come from the texture prompt in
  `../01-textures/`.
- `prop_lab.py` — a stage that renders any prop from three views: front,
  side, and a low camera at the base, where floating parts and bad joins
  show up.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python prop_lab.py -- my_prop.py out/prop
```

Lessons baked in, from the shader-kit cottage chimney: joins are modelled
not stacked, ground contact is designed, trim comes after seating and
never hides a gap, and the low camera tells the truth.
