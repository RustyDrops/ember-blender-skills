# One-Line Skyboxes

Build a whole sky from one line: "clear full moon over a still pond",
"dusk, last amber in the west, deep blue overhead", "storm rolling in".

- `CREATE_PROMPT.md` — the master prompt, carrying the pond and cottage
  lessons: gradient first, horizon glow in one azimuth only, glow gated
  by Light Path so it colours the camera's sky more than it lights the
  scene, one source per reflection (skybox owns background and glow,
  Effects owns the moon disc and moonlight, directions must agree), a
  reserved clear pocket for the moon, stars that fade at the horizon,
  broken cloud bands, and dark ground haze below the horizon.
- `skybox.py` — `parse_line()` turns the line into a SkySpec (zenith,
  horizon, glow colour/azimuth/width, stars, clouds, strength, moon
  pocket), `build_sky()` applies it as a World shader, and
  `add_stars()` places geometry stars on a dome (shader stars failed
  nine viewed versions; see CREATE_PROMPT). No disc, no directional
  light: that is the Effects tool's job, on purpose.
- `sky_lab()` in the same file — a neutral stage (reflective water
  disc, silhouette rim, camera, one sun agreeing with the glow) so a
  sky can be judged on gradient, glow and reflection alone.

```
~/workspace/tools/blender-5.3.0-linux-x64/blender -b scene.blend --python skybox.py -- "dusk over a pond" out.blend
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python skybox.py -- lab "clear full moon over a still pond" night.png
~/workspace/tools/blender-5.3.0-linux-x64/blender -b --python skybox.py -- lab "dusk, last amber in the west, deep blue overhead" dusk.png
```

Pairs with 02-lighting (the rig lights the scene; the skybox is what
the camera sees and the water reflects) and 07-effects (the moon disc
lands in the pocket this tool reserves, lit by its own moonlight,
pointing the same way as the glow).
