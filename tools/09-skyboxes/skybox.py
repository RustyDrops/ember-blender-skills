"""skybox.py - a whole sky from one line, the pond/cottage-proven way.

    blender -b scene.blend --python skybox.py -- "dusk over a pond" out.blend
    blender -b --python skybox.py -- lab "clear moon night" preview.png

Builds a World shader: zenith-to-horizon gradient, ONE horizon glow in
ONE azimuth gated by Light Path so it colours the camera's sky far
more than it lights the scene (pond round 3), stars that fade toward
the horizon and the moon pocket, and a broken cloud band. It adds NO
disc and NO directional light: the Effects tool owns the moon and its
moonlight, and the two must agree in direction or water doubles them.

parse_line() turns the one line into a SkySpec dict; build_sky(spec)
applies it. Specs are plain dicts so Ember/Luna can emit one directly.
"""
import bpy, math, sys
from mathutils import Vector

# name, zenith, horizon, glow, glow_azimuth_deg (0=+X east, 90=+Y north,
# 180=-X west), glow_width, stars 0..1, clouds 0..1, strength
PRESETS = {
    "dusk":  dict(zenith=(0.006, 0.020, 0.085), horizon=(0.055, 0.085, 0.200),
                  glow=(1.00, 0.380, 0.080), glow_az=180.0, glow_width=0.55,
                  stars=0.15, clouds=0.25, strength=0.85),
    "night": dict(zenith=(0.001, 0.003, 0.012), horizon=(0.008, 0.018, 0.048),
                  glow=(0.300, 0.430, 0.750), glow_az=90.0, glow_width=0.35,
                  stars=0.90, clouds=0.12, strength=0.38, glow_strength=0.22),
    "dawn":  dict(zenith=(0.045, 0.090, 0.190), horizon=(0.260, 0.240, 0.220),
                  glow=(1.00, 0.550, 0.240), glow_az=0.0, glow_width=0.55,
                  stars=0.0, clouds=0.30, strength=0.70),
    "day":   dict(zenith=(0.060, 0.180, 0.480), horizon=(0.360, 0.460, 0.560),
                  glow=(1.00, 0.900, 0.700), glow_az=90.0, glow_width=0.80,
                  stars=0.0, clouds=0.35, strength=1.00),
    "storm": dict(zenith=(0.030, 0.036, 0.045), horizon=(0.110, 0.120, 0.130),
                  glow=(0.500, 0.540, 0.580), glow_az=90.0, glow_width=1.20,
                  stars=0.0, clouds=0.90, strength=0.60),
    "sunset": dict(zenith=(0.030, 0.035, 0.120), horizon=(0.200, 0.100, 0.120),
                   glow=(1.00, 0.300, 0.080), glow_az=180.0, glow_width=0.65,
                   stars=0.05, clouds=0.35, strength=0.60),
}

def parse_line(line):
    """One line in, SkySpec dict out. Adjectives tune the base moment."""
    t = line.lower()
    base = "day"
    for key in ("storm", "sunset", "dusk", "night", "dawn", "day"):
        if key in t or (key == "night" and ("moon" in t or "star" in t)):
            base = key; break
    if "moon" in t and base == "day": base = "night"
    s = dict(PRESETS[base]); s["name"] = base; s["line"] = line
    if "west" in t: s["glow_az"] = 180.0
    if "east" in t: s["glow_az"] = 0.0
    if "clear" in t: s["clouds"] = min(s["clouds"], 0.08)
    if "overcast" in t or "rolling in" in t: s["clouds"] = max(s["clouds"], 0.75)
    if "a few stars" in t: s["stars"] = 0.25
    if "milky way" in t: s["stars"] = 1.0
    if "no stars" in t: s["stars"] = 0.0
    if "thin cloud" in t: s["clouds"] = 0.18
    # The clear pocket the Effects moon must land in (camera NDC + radius).
    s["pocket"] = (0.48, 0.69, 0.058) if ("moon" in t or base == "night") else None
    print("SKYSPEC", {k: s[k] for k in ("name", "glow_az", "stars", "clouds", "strength", "pocket")})
    return s

def _mix(nt, a, b, fac, x, y):
    n = nt.nodes.new("ShaderNodeMixRGB"); n.location = (x, y)
    nt.links.new(a, n.inputs["Color1"]); nt.links.new(b, n.inputs["Color2"])
    if isinstance(fac, (float, int)): n.inputs["Fac"].default_value = fac
    else: nt.links.new(fac, n.inputs["Fac"])
    return n.outputs["Color"]

def build_sky(spec):
    w = bpy.context.scene.world or bpy.data.worlds.new("World")
    bpy.context.scene.world = w; w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); out.location = (900, 0)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.location = (700, 0)
    bg.inputs["Strength"].default_value = spec["strength"]
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.location = (-900, 0)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.location = (-720, 0)
    nt.links.new(tc.outputs["Normal"], sep.inputs["Vector"])
    # gradient: horizon at z~0 -> zenith at z=1
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.location = (-540, 120)
    mr.inputs["From Min"].default_value = -0.08; mr.inputs["From Max"].default_value = 0.85
    mr.clamp = True
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    grad = nt.nodes.new("ShaderNodeMixRGB"); grad.location = (-320, 120)
    grad.inputs["Color1"].default_value = (*spec["horizon"], 1.0)
    grad.inputs["Color2"].default_value = (*spec["zenith"], 1.0)
    nt.links.new(mr.outputs["Result"], grad.inputs["Fac"])
    sky = grad.outputs["Color"]
    # below horizon: dark ground haze, never sky colour
    below = nt.nodes.new("ShaderNodeMixRGB"); below.location = (-100, 220)
    below.inputs["Color2"].default_value = (0.010, 0.010, 0.012, 1.0)
    nt.links.new(sky, below.inputs["Color1"])
    ramp_b = nt.nodes.new("ShaderNodeMapRange"); ramp_b.location = (-320, 320)
    ramp_b.inputs["From Min"].default_value = -0.25; ramp_b.inputs["From Max"].default_value = 0.0
    ramp_b.clamp = True; nt.links.new(sep.outputs["Z"], ramp_b.inputs["Value"])
    nt.links.new(ramp_b.outputs["Result"], below.inputs["Fac"])
    sky = below.outputs["Color"]

    # horizon glow: dot(dir, glow_dir) powered, banded to the horizon,
    # and gated by Light Path so the camera sees more of it than the
    # scene is lit by (pond round 3: ungated amber washed everything).
    # PROVEN by probe renders (2026-12-17): the World TexCoord Normal
    # points from the sky TOWARD the origin, opposite the view ray, so
    # azimuth must be negated or west glow renders in the east.
    az = math.radians(spec["glow_az"]); gdir = (-math.cos(az), -math.sin(az), 0.0)
    comb = nt.nodes.new("ShaderNodeCombineXYZ"); comb.location = (-720, -260)
    comb.inputs["Z"].default_value = 0.12
    for axis, val in (("X", gdir[0]), ("Y", gdir[1])):
        c = nt.nodes.new("ShaderNodeValue"); c.location = (-880, -260)
        c.outputs[0].default_value = val; nt.links.new(c.outputs[0], comb.inputs[axis])
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    dot.location = (-540, -260)
    nt.links.new(tc.outputs["Normal"], dot.inputs[0]); nt.links.new(comb.outputs["Vector"], dot.inputs[1])
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.location = (-360, -260)
    pw.inputs[1].default_value = max(1.6, 3.6 - 2.2 * spec["glow_width"])
    nt.links.new(dot.outputs["Value"], pw.inputs[0])
    band = nt.nodes.new("ShaderNodeMath"); band.operation = "MULTIPLY"; band.location = (-360, -420)
    band.inputs[1].default_value = 1.0
    absz = nt.nodes.new("ShaderNodeMath"); absz.operation = "ABSOLUTE"; absz.location = (-540, -420)
    nt.links.new(sep.outputs["Z"], absz.inputs[0])
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.location = (-450, -420)
    inv.inputs[0].default_value = 0.35; nt.links.new(absz.outputs[0], inv.inputs[1])
    # normalize: 1.0 at the horizon, 0 at |z| = 0.35. v3 probe bug: the
    # unnormalized 0.35 peak plus the 2.6 gain turned the night glow
    # into a broad pale wash across the whole middle of the frame.
    bandn = nt.nodes.new("ShaderNodeMath"); bandn.operation = "MULTIPLY"
    bandn.location = (-420, -420); bandn.inputs[1].default_value = 1.0 / 0.35
    nt.links.new(inv.outputs[0], bandn.inputs[0])
    clampn = nt.nodes.new("ShaderNodeClamp"); clampn.location = (-400, -420)
    nt.links.new(bandn.outputs[0], clampn.inputs["Value"])
    nt.links.new(clampn.outputs["Result"], band.inputs[0])
    glowfac = nt.nodes.new("ShaderNodeMath"); glowfac.operation = "MULTIPLY"
    glowfac.location = (-180, -300)
    nt.links.new(pw.outputs[0], glowfac.inputs[0]); nt.links.new(band.outputs[0], glowfac.inputs[1])
    lp = nt.nodes.new("ShaderNodeLightPath"); lp.location = (-360, -560)
    gate = nt.nodes.new("ShaderNodeMath"); gate.operation = "MULTIPLY_ADD"
    gate.location = (-60, -380); gate.inputs[1].default_value = 1.0; gate.inputs[2].default_value = 0.25
    nt.links.new(lp.outputs["Is Camera Ray"], gate.inputs[0])
    gain = nt.nodes.new("ShaderNodeMath"); gain.operation = "MULTIPLY"
    gain.location = (-40, -300); gain.inputs[1].default_value = 1.4
    nt.links.new(glowfac.outputs[0], gain.inputs[0])
    gclamp = nt.nodes.new("ShaderNodeClamp"); gclamp.location = (20, -300)
    nt.links.new(gain.outputs[0], gclamp.inputs["Value"])
    gated = nt.nodes.new("ShaderNodeMath"); gated.operation = "MULTIPLY"
    gated.location = (60, -340)
    nt.links.new(gclamp.outputs["Result"], gated.inputs[0]); nt.links.new(gate.outputs[0], gated.inputs[1])
    # per-moment glow strength (v3 isolation probes: with stars and
    # clouds OFF, the night sky still washed pale blue; the culprit was
    # the glow itself at fac ~1 across a narrow-FOV frame. A moonlit
    # haze is not a sunset: night carries glow_strength 0.30.)
    gstr = nt.nodes.new("ShaderNodeMath"); gstr.operation = "MULTIPLY"
    gstr.location = (120, -340); gstr.inputs[1].default_value = spec.get("glow_strength", 1.0)
    nt.links.new(gated.outputs[0], gstr.inputs[0])
    gclamp2 = nt.nodes.new("ShaderNodeClamp"); gclamp2.location = (180, -340)
    nt.links.new(gstr.outputs[0], gclamp2.inputs["Value"])
    glowcol = nt.nodes.new("ShaderNodeMixRGB"); glowcol.location = (240, -120)
    glowcol.inputs["Color2"].default_value = (*spec["glow"], 1.0)
    nt.links.new(sky, glowcol.inputs["Color1"]); nt.links.new(gclamp2.outputs["Result"], glowcol.inputs["Fac"])
    sky = glowcol.outputs["Color"]

    # Stars are NOT built here. v1-v7 shader attempts all failed in
    # viewed renders: voronoi F1 ramps gave an inverted ramp, sub-pixel
    # dots the denoiser erased, and soft bokeh orbs; White Noise in a
    # World shader returned a constant (probe-proven, Cycles evaluates
    # it once). Stars are geometry: see add_stars().
    if spec["clouds"] > 0.01:
        noise = nt.nodes.new("ShaderNodeTexNoise"); noise.location = (-540, 500)
        noise.inputs["Scale"].default_value = 2.2; noise.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Normal"], noise.inputs["Vector"])
        cramp = nt.nodes.new("ShaderNodeValToRGB"); cramp.location = (-320, 500)
        lo = 0.62 - 0.35 * spec["clouds"]
        cramp.color_ramp.elements[0].position = lo; cramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        cramp.color_ramp.elements[1].position = min(0.98, lo + 0.22)
        cramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(noise.outputs["Fac"], cramp.inputs["Fac"])
        cfac = nt.nodes.new("ShaderNodeMath"); cfac.operation = "MULTIPLY"
        cfac.location = (-60, 560); cfac.inputs[1].default_value = spec["clouds"] * 0.55
        nt.links.new(cramp.outputs["Color"], cfac.inputs[0])
        cband = nt.nodes.new("ShaderNodeMath"); cband.operation = "MULTIPLY"
        cband.location = (60, 560)
        nt.links.new(cfac.outputs[0], cband.inputs[0]); nt.links.new(mr.outputs["Result"], cband.inputs[1])
        cloud_col = tuple(min(1.0, c * 1.6 + 0.04) for c in spec["horizon"])
        cn = nt.nodes.new("ShaderNodeMixRGB"); cn.location = (300, 380)
        cn.inputs["Color2"].default_value = (*cloud_col, 1.0)
        nt.links.new(sky, cn.inputs["Color1"]); nt.links.new(cband.outputs[0], cn.inputs["Fac"])
        sky = cn.outputs["Color"]
    nt.links.new(sky, bg.inputs["Color"])
    print("SKY BUILT", spec["name"], "pocket", spec.get("pocket"))
    return w

def add_stars(spec, radius=90.0, seed=11):
    """Geometry stars on a dome: tiny emissive octahedra, one mesh, in
    the Skybox collection. Brightness varies per star via vertex
    colour; stars fade out toward the horizon and keep clear of the
    moon pocket. Density follows spec['stars'] (0..1)."""
    import bmesh, random
    density = spec.get("stars", 0.0)
    if density <= 0.01:
        return None
    coll = bpy.data.collections.get("Skybox") or bpy.data.collections.new("Skybox")
    if coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)
    rng = random.Random(seed)
    count = int(120 + 700 * density)
    az = math.radians(spec.get("glow_az", 90.0))
    pocket_dir = Vector((math.cos(az), math.sin(az), 0.55)).normalized()
    me = bpy.data.meshes.new("Stars"); bm = bmesh.new()
    brights = []
    kept = 0
    tries = 0
    while kept < count and tries < count * 30:
        tries += 1
        u, v = rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)
        if u < 0.10:  # nothing below ~6 degrees elevation
            continue
        s = math.sqrt(1 - u * u)
        d = Vector((s * math.cos(v), s * math.sin(v), u))
        if spec.get("pocket") and d.angle(pocket_dir) < 0.16:
            continue  # keep the moon pocket clear
        fade = min(1.0, max(0.15, (u - 0.10) / 0.35))
        bright = (0.25 + 0.75 * rng.random() ** 2) * fade
        # v8 lesson: 0.3-0.7 m octahedra read as floating DIAMONDS, not
        # stars. At 0.1-0.25 m (2-5 px in the lab frame) the silhouette
        # stops mattering and a point is a point.
        r = radius * rng.uniform(0.0012, 0.0028)
        center = d * radius
        base = len(bm.verts)
        verts = []
        for off in ((r, 0, 0), (-r, 0, 0), (0, r, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)):
            verts.append(bm.verts.new(center + Vector(off)))
        for a, b, c in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4),
                        (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)):
            bm.faces.new((verts[a], verts[b], verts[c]))
        kept += 1
        brights += [bright] * 6
    bm.to_mesh(me); bm.free()
    col = me.color_attributes.new(name="StarBright", type="FLOAT_COLOR", domain="POINT")
    for i, b in enumerate(brights[:len(col.data)]):
        col.data[i].color = (b, b, b * 1.05, 1.0)
    mat = bpy.data.materials.new("StarMat"); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "StarBright"
    nt.links.new(vc.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 2.4
    bsdf.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    me.materials.append(mat)
    o = bpy.data.objects.new("Stars", me); coll.objects.link(o)
    print("STARS", kept, "geometry points on dome r", radius)
    return o

def sky_lab(spec):
    """Neutral stage: reflective water disc + silhouette rim + camera,
    so a sky can be judged on gradient, glow and reflection alone."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 32; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 960, 540
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Base Contrast"
    build_sky(spec)
    add_stars(spec)
    m = bpy.data.materials.new("LabWater"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.008, 0.014, 0.024, 1.0)
    b.inputs["Roughness"].default_value = 0.15; b.inputs["Metallic"].default_value = 0.0
    bpy.ops.mesh.primitive_circle_add(radius=30, fill_type="NGON", location=(0, 0, 0))
    wtr = bpy.context.object; wtr.data.materials.append(m)
    rim = bpy.data.materials.new("Rim"); rim.use_nodes = True
    rim.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.004, 0.006, 0.010, 1.0)
    rim.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    import random; rng = random.Random(4)
    for i in range(14):
        a = math.radians(28 + i * 9 + rng.uniform(-3, 3)); r = rng.uniform(20, 27)
        h = rng.uniform(2.2, 5.0)
        bpy.ops.mesh.primitive_cone_add(radius1=rng.uniform(1.0, 1.9), radius2=0.0,
            depth=h, location=(r * math.cos(a), r * math.sin(a), h / 2))
        bpy.context.object.data.materials.append(rim)
    bpy.ops.object.camera_add(location=(0, -13, 2.2), rotation=(math.radians(86), 0, 0))
    sc.camera = bpy.context.object
    sun = bpy.data.lights.new("SkyAgreeSun", "SUN")
    so = bpy.data.objects.new("SkyAgreeSun", sun); sc.collection.objects.link(so)
    az = math.radians(spec["glow_az"])
    so.rotation_euler = (Vector((0, 0, 3)) - Vector((math.cos(az) * 10, math.sin(az) * 10, 3))).to_track_quat("-Z", "Y").to_euler()
    sun.energy = 0.4; sun.color = spec["glow"]
    return sc

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if argv and argv[0] == "lab":
        line = argv[1] if len(argv) > 1 else "dusk over a pond"
        out = argv[2] if len(argv) > 2 else "sky-preview.png"
        sc = sky_lab(parse_line(line))
        sc.render.filepath = out; bpy.ops.render.render(write_still=True)
        print("SKY LAB RENDERED", out)
    else:
        line = argv[0] if argv else "dusk over a pond"
        out = argv[1] if len(argv) > 1 else "sky.blend"
        spec = parse_line(line)
        build_sky(spec); add_stars(spec)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print("SKY SAVED", out)
