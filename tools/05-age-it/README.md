# Age It

Weather a scene from one line, in either direction, and grow what time
would grow. Three layers:

- `age_it.py` — the surface pass. A transform, not a rebuild: it inserts a
  desaturate, dirt-in-the-recesses (pointiness plus noise), roughness and
  bump chain in front of each material's existing colour, protects
  metals, and refuses to double-apply. Direction comes from the line:
  "lightly worn", "ten years abandoned", "ancient ruin" age it;
  "like new", "restored", "freshly built" run the same chain backwards
  (tone and polish up, roughness down, no dirt added). Honest limit: the
  restore direction polishes a clean scene; it cannot un-bake ageing that
  is already inside a material's own graph.
- `grow.py` — the growth layer. It IDENTIFIES the scene's elements first
  (ground, walls, roofs, plants, with scenery like mountains and smoke
  excluded) and prints the list, then grows real geometry into a new
  "Growth" collection: moss patches on up-facing surfaces, grass tufts at
  bases and on open ground, ivy vines climbing the biggest walls with
  leaves along them. Seeded, so runs reproduce. Existing objects and
  materials are never edited.
- `CREATE_PROMPT.md` — the judgment layer: how wood, stone, metal, and
  plaster actually age, for reviewing both passes.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python age_it.py -- "ten years abandoned" aged.blend
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python age_it.py -- "like new" restored.blend
~/workspace/tools/blender-5.3.0-linux-x64/blender -b aged.blend --python grow.py -- "ten years abandoned" grown.blend
```

Lessons baked in, from the texture work: weathering is a transform on a
good material, patches not tints, and metals weather differently or they
read as clay.
