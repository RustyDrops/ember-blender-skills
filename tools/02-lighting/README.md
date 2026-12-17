# One-Line Lighting

Create a complete Blender lighting rig from one line: "golden hour after
rain", "moonlit, thin cloud", "stormy noon".

- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's line,
  to the builder model. It creates the rig from the description; there are
  no presets to look up.
- `light_lab.py` — a neutral test scene (plaster cube, sphere, post, wall
  on plain ground) so a rig can be judged on light alone.

Run a rig script against the lab:

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python light_lab.py -- rig.py preview.png
```

Lessons baked in, from the shader-kit cottage: exposure discipline (a hot
rig washes every material pastel under AgX), the moment tints everything
including shadows and ground, night is not day turned down, and one key
light carries the scene.
