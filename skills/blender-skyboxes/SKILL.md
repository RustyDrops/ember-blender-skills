---
name: blender_skyboxes
description: One-line skyboxes for Blender scenes. Use when Rusty asks for a sky, skybox, dusk/night/dawn/storm sky, or a moon sky in a Blender scene. The tool lives at ~/workspace/blender-one-line-tools/09-skyboxes/: a master prompt carrying the pond dusk and cottage moon lessons, plus a working parse_line/build_sky World-shader builder and a reflective-water sky lab.
---

# Blender Skyboxes

The toolkit lives at `~/workspace/blender-one-line-tools/09-skyboxes/`:
- `CREATE_PROMPT.md` — the master prompt. Hand it, plus the user's line, to the builder model (Ember 1.1 via Muse Code on VM1 for scene work).
- `skybox.py` — `parse_line(line)` returns a SkySpec; `build_sky(spec)` builds the World shader (gradient, gated horizon glow, fading stars, cloud band, dark below-horizon haze). `sky_lab(spec)` renders a sky on a reflective water disc with a silhouette rim for judging.
- `README.md` — usage and how it pairs with 02-lighting and 07-effects.

Blender on this VM: `~/workspace/tools/blender-5.3.0-linux-x64/blender` (Cycles CPU; EEVEE crashes headless).

## Rules that are not negotiable

1. Gradient first, glow second: one horizon glow, in one azimuth, as a narrow band. A glow that washes the whole frame fails (pond round 2).
2. The glow is Light Path gated: the camera sees more of it than the scene is lit by (pond round 3 fix). If every material looks pastel, check the sky/lighting exposure before the materials.
3. One source, one reflection: the skybox owns background, gradient and glow only. No disc, no directional light inside it. The Effects moon and its moonlight must share the glow's azimuth/elevation, or water shows doubles.
4. Reserve the clear pocket: the spec states the camera-frame pocket (NDC + radius) for the moon disc, stars and clouds stay out of it, and there is never a halo ring.
5. Stars are GEOMETRY (add_stars(): tiny emissive octahedra on a dome, per-star vertex-colour brightness, horizon fade, pocket excluded), never a World shader: voronoi ramps render soft orbs or denoise away, and White Noise returns a constant in a World shader (v1-v9 all viewed). At 0.3 m+ they read as diamonds; 0.1-0.25 m at 90 m is the size. Clouds are a broken, horizontally stretched band, never zenith-pinch cover (storm cover is the stated exception).
6. Below the horizon is dark ground haze, never sky colour.

## QA gate

Render on the sky lab (or in the scene) and view at phone size first (moment reads in one glance, sky not shouting), then full size (banding, star uniformity, cloud pinch, glow leaking outside its azimuth, one clean reflection path). State defects plainly; unverifiable means UNCHECKED DRAFT. Nothing posts without Rusty's approval of the exact version.
