# One-Line Effects

Add ambient effects to a Blender scene from one line: "fireflies over
the garden at dusk", "a big harvest moon", "rain, just starting".

- `CREATE_PROMPT.md` — the master prompt, carrying the cottage night
  lessons. Fireflies: soft, small, dim, varied, some elongated, never
  hard round dots, and they glow without lighting the scene. Moon: the
  whole disc clear of trees and ridges, no halo ring, a procedural maria
  and crater surface, and a matching cool light so shadows agree. Rain:
  streaks not drops, and the wet surfaces sell it more than the streaks.
- `effects.py` — working `add_fireflies()`, `add_moon()`, `add_rain()`,
  each landing in its own Effects collection.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python effects.py -- fireflies out.blend
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python effects.py -- moon out.blend
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python effects.py -- rain out.blend
```
