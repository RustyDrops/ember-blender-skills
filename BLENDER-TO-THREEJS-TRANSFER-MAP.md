# Blender to Three.js Transfer Map
For our one-line tools in `blender-one-line-tools/` (Dec 17 to 18, 2026)

## Short answer

Blender and Three.js are not the same program, but they speak the same 3D language: meshes, UVs, PBR materials, lights, cameras, and animation over time.

- Blender is the authoring tool. Offline, heavy, exact.
- Three.js is the delivery tool. Real time in a browser, light, 60 fps or it fails.
- The bridge is glTF / GLB: build in Blender, export, load in Three.js.
- The other path is a procedural rebuild: rewrite the same recipe in JavaScript and GLSL, using the Blender tool as the spec.

Verdicts used below:
- **Direct**: the idea and most of the recipe carry over as-is.
- **Translate**: same result, different API or material setup.
- **Rebuild**: keep the lesson and the look, write new code in Three.js.
- **Bake**: do it in Blender first, ship the baked result.

## The map, tool by tool

### 01 Textures
- Blender: procedural shader node graphs. 14 builders: wood, beam, stone, stucco, shingle, brick, concrete, marble, iron, brass, glow, water, foliage, ground. One line in, material out.
- Three.js equivalent: `MeshStandardMaterial` with generated canvas textures, or a custom `ShaderMaterial` / `onBeforeCompile` for true procedural work. Repeat wrapping replaces mapping nodes.
- Verdict: **Translate, partly Rebuild.** Simple builders (stone, wood, brick) become canvas textures or small GLSL noise patterns. Complex node graphs do not export, so do not try to port the graph. Port the recipe: base color, roughness variation, bump from the same pattern.
- Watch out: Blender procedural textures are infinite resolution. In Three.js, pick a texture size (512 or 1024 is usually enough) and watch download size.
- House rule still holds: texture from shaders, geometry for silhouette and edges. UV space for masks that hug a mesh, in both tools.

### 02 Lighting
- Blender: one line builds a full rig: sun, sky, air, exposure. Lessons: one key light carries the scene, a hot rig washes materials pastel, night is not day turned down, the moment tints shadows and ground too.
- Three.js equivalent: `DirectionalLight` as the sun or moon key, `HemisphereLight` or `AmbientLight` as sky fill, `scene.fog` for air, renderer tone mapping (`ACESFilmicToneMapping`) and exposure for the AgX role.
- Verdict: **Direct.** This is the easiest transfer. The rig values translate almost 1 to 1, and the lessons matter even more in real time.
- Watch out: real time means few lights. One directional with shadows, one fill, emissive materials for the rest. Shadow map size is the quality dial.

### 03 Props
- Blender: one line builds a prop with modelled joins, designed ground contact, and trim that never hides a gap. Checked from a low camera.
- Three.js equivalent: two routes. (1) Build in Blender, export GLB, load with `GLTFLoader`. (2) Build procedurally from boxes, cylinders, and lathe / extrude geometry in code, for simple props.
- Verdict: **Bake for detailed props, Rebuild for simple ones.** The design rules (joins modelled, contact designed, low camera tells the truth) are Direct.
- Watch out: apply modifiers and transforms before export. Keep poly counts low and merge where a prop does not move.

### 04 Seating Check
- Blender: raycasts down from each part and reports SEATED, NEAR, or FLOATING, with median gap.
- Three.js equivalent: `Raycaster` pointed down from each mesh, same thresholds (under 2 mm seated, 2 to 15 mm near, over 15 mm floating). Can run in the browser scene itself, or headless on the GLB before shipping.
- Verdict: **Direct, and easier.** This is pure math, not rendering. It should become a standard pre-flight check on every exported scene.
- Watch out: run it after final placement, not on the Blender file alone, because export and loader offsets can introduce new gaps.

### 05 Age It (and Grow)
- Blender: a transform on existing materials, not a rebuild: desaturate, dirt in recesses, roughness and bump up, metals protected. Grow adds real geometry: moss patches, grass tufts, ivy.
- Three.js equivalent: Age It becomes a material pass: swap in aged canvas textures, raise roughness, add a dirt overlay texture multiplied in recesses (use the baked AO map as the dirt mask). Grow becomes instanced geometry: `InstancedMesh` for tufts and moss patches.
- Verdict: **Bake the surface pass, Rebuild Grow with instancing.** The judgment (patches not tints, metals weather differently) is Direct.
- Watch out: per-object material edits get expensive fast in Three.js. Bake ageing into textures in Blender where you can, and use instancing, never hundreds of separate meshes, for growth.

### 06 Critters
- Blender: birds on lateral flight paths, exact-loop flaps, varied height, speed, size, phase. Ground critters with idle loops that match frame 1 at the end, scale checked against a door.
- Three.js equivalent: same critters as GLB with baked animation clips played by `AnimationMixer`, or simple code-built critters animated in the render loop. Flight paths become curves (`CatmullRomCurve3`) the critter follows.
- Verdict: **Direct for behaviour, Bake for models.** Every behaviour lesson transfers word for word: never fly at the camera, obey scene time, check scale against a known object.
- Watch out: loop exactness matters even more on the web, where a bad loop is a visible pop every few seconds. Keep bone counts and clip counts low.

### 07 Effects
- Blender: fireflies (soft, small, dim, varied, never hard dots, glow without lighting the scene), a clear full moon with no halo ring, rain as streaks plus wet surfaces.
- Three.js equivalent: fireflies as `Points` with a soft sprite texture and additive blending, or small instanced planes. Moon as a textured disc or sprite placed in the sky pocket. Rain as `Points` or line streaks, plus higher env reflection and lower roughness on ground materials for the wet look.
- Verdict: **Rebuild, lessons Direct.** The code is new, the failure list is identical. Hard round firefly dots fail in Three.js exactly like they failed in Blender.
- Watch out: particles are cheap, per-particle lights are not. Effects should almost never add real lights.

### 08 Theme
- Blender: two layers. A surface pass (posterize, palette tint, grain, halftone) and a design layer (real redesign moves per theme: paper fold tabs, comic ink frames, gothic arches, steampunk pipes and gears). Geometry, camera, layout untouched.
- Three.js equivalent: surface pass becomes material swaps, a palette object applied scene-wide, and optional post-processing (posterize is a cheap shader pass). Design layer becomes extra GLB parts toggled per theme, or code-built add-ons.
- Verdict: **Translate the surface pass, Bake or Rebuild the design layer.** The core rule is Direct: a theme is a redesign, not a tint, and re-theme from the pristine scene, never stack themes.
- Watch out: post-processing costs frame time on weak devices. Prefer material-level theming, keep post passes to one.

### 09 Skyboxes
- Blender: a World shader: gradient first, horizon glow in one azimuth only, glow gated so it colours the sky more than it lights the scene, stars fading at the horizon, broken cloud bands, a reserved clear pocket for the Effects moon.
- Three.js equivalent: a big sphere with a gradient `ShaderMaterial` (side: BackSide), or a canvas gradient texture, plus `Points` for stars on a dome. That matches our own Blender lesson: geometry stars worked, shader stars failed nine versions.
- Verdict: **Direct.** The sky spec (zenith, horizon, glow colour / azimuth / width, stars, clouds, moon pocket) can be one shared JSON used by both tools.
- Watch out: one source per reflection and one direction agreement still apply. The sky, the key light, and the moon disc must all agree, and water in Three.js will show a mismatch instantly.

### 10 Overlap Check
- Blender: reports EMBEDDED, INTERSECT, SAME_BUILD, and GROUND pairs between meshes.
- Three.js equivalent: bounding box and bounding sphere tests first (`Box3.intersectsBox`), then closer mesh checks only for flagged pairs. Runs in seconds on a loaded GLB.
- Verdict: **Direct.** Like seating, it is math, not rendering, and it belongs in the same pre-flight pass as 04.
- Watch out: bounding boxes over-report on rotated and irregular shapes. Treat it as a flag list for a human or a closer check, not a verdict.

## Global differences to respect

| Blender habit | Three.js reality |
|---|---|
| Cycles quality, wait for the render | Real time budget, about 16 ms per frame |
| Unlimited lights and bounces | 1 to 3 real lights, fake the rest with emissive and baked AO |
| Procedural nodes at render time | Textures baked ahead, or small custom shaders |
| Millions of polygons are fine | Aim low: reuse geometry, instance repeats, merge statics |
| Compositor for glow and grade | Tone mapping and at most one post pass |
| File size does not matter | Every MB is download time; compress textures, reuse materials |

## Recommended port order

1. **04 Seating Check and 10 Overlap Check** - pure math, immediate QA win on every GLB.
2. **02 Lighting and 09 Skyboxes** - one shared rig plus sky spec, sets the look of everything else.
3. **01 Textures** - port the 14 recipes as canvas textures first, custom shaders only where a recipe truly needs them.
4. **07 Effects** - points and sprites, high visible payoff for little code.
5. **03 Props via GLB** - no new code needed, just a clean export checklist.
6. **06 Critters** - behaviour spec first, then the simplest critter that proves the loop.
7. **05 Age It / Grow and 08 Theme** - last, because both are transforms on a good base. The base has to exist and pass QA first.

## Pipeline checklist (Blender to Three.js)

1. Build in Blender with the one-line tools, render, view at full size, fix there.
2. Apply modifiers and transforms. Name objects clearly.
3. Bake AO and any complex material detail into textures.
4. Export GLB, textures embedded or packed sensibly, animations as clips.
5. Load in Three.js, apply the lighting rig and sky spec.
6. Run seating and overlap checks on the loaded scene.
7. View at phone size, light and dark where it applies, and play it, not just screenshot it.
8. Check frame rate on a normal device before calling it done.

## Bottom line

Everything we learned transfers. About half of it transfers as knowledge and rules with no new code, about a third as baked Blender output shipped through GLB, and the rest as small Three.js rebuilds where the Blender lesson is the spec and the failure list.
