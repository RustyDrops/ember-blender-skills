"""effects.py - fireflies, moon, and rain, the cottage-proven way.

    blender -b scene.blend --python effects.py -- fireflies out.blend
    blender -b scene.blend --python effects.py -- moon out.blend
    blender -b scene.blend --python effects.py -- rain out.blend

Each effect lands in its own "Effects" collection. Fireflies are soft
sprites (radial-gradient image generated in Blender, alpha falloff),
small, dim, varied, drifting low. The moon is a fully clear disc with a
procedural maria/crater surface and a matching cool directional light,
and NO halo. Rain is instanced slanted streaks in a volume over the
scene; pair it with the texture tool's wet direction on the ground.
"""
import bpy, math, random, sys
from mathutils import Vector

def effects_collection():
    coll = bpy.data.collections.get("Effects") or bpy.data.collections.new("Effects")
    if coll.name not in [c.name for c in bpy.context.scene.collection.children]:
        bpy.context.scene.collection.children.link(coll)
    return coll

def glow_sprite_image(size=64):
    img = bpy.data.images.get("FireflyGlow") or bpy.data.images.new("FireflyGlow", size, size, alpha=True)
    px = []
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - size / 2, y - size / 2) / (size / 2)
            a = max(0.0, 1.0 - d) ** 2.2
            px += [1.0, 0.85, 0.45, a]
    img.pixels = px
    return img

def add_fireflies(count=70, area=(-7, 7, -5, 5), height=(0.3, 1.6), seed=7, frames=240):
    # v2 (2026-12-17, failed-test fix): v1 planes at 0.05-0.13 m and emission
    # 2.2 rendered as huge bright orbs in the cottage night scene. Real scale
    # is the scene's own fireflies: ~0.02-0.04 m across. Sprites must FACE
    # the scene camera (v1 laid them flat, x-rot 90) and brightness must vary
    # per fly, so three dim materials, not one bright one.
    coll = effects_collection()
    img = glow_sprite_image()
    rng = random.Random(seed)
    mats = []
    for strength in (0.55, 0.9, 1.35):
        mat = bpy.data.materials.new(f"FireflyMat{strength}"); mat.use_nodes = True
        nt = mat.node_tree
        bsdf = nt.nodes["Principled BSDF"]
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.8, 0.35, 1.0)
        bsdf.inputs["Emission Strength"].default_value = strength
        bsdf.inputs["Alpha"].default_value = 0.0
        tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = img
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        mat.blend_method = "BLEND"
        mats.append(mat)
    cam = bpy.context.scene.camera
    face = tuple(cam.rotation_euler) if cam else (math.radians(90), 0, 0)
    for i in range(count):
        bpy.ops.mesh.primitive_plane_add(size=rng.uniform(0.02, 0.045))
        o = bpy.context.object; o.name = f"Firefly{i}"
        bpy.context.collection.objects.unlink(o); coll.objects.link(o)
        o.data.materials.append(rng.choice(mats))
        o.rotation_euler = face
        x, y = rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3])
        z = rng.uniform(*height)
        o.location = (x, y, z)
        o.keyframe_insert("location", frame=1)
        o.location = (x + rng.uniform(-1.2, 1.2), y + rng.uniform(-1.2, 1.2), z + rng.uniform(-0.3, 0.3))
        o.keyframe_insert("location", frame=frames)
        if rng.random() < 0.3:
            o.scale = (rng.uniform(1.4, 2.0), 1.0, 1.0)
    bpy.context.scene.frame_end = frames
    print(f"FIREFLIES {count} v2 small/dim/camera-facing")
    return coll

def moon_location_from_camera(ndc=(-0.55, 0.72), distance=55.0):
    """Place the moon inside the scene camera's frame at normalized device
    coords (x right, y up, -1..1). v1's fixed (18, 26, 17) was OUTSIDE the
    cottage camera's frame entirely; a moon nobody can see is not placed."""
    cam = bpy.context.scene.camera
    if cam is None:
        return (18, 26, 17)
    rot = cam.matrix_world.to_3x3()
    right = rot @ Vector((1, 0, 0)); up = rot @ Vector((0, 1, 0)); fwd = rot @ Vector((0, 0, -1))
    tx = math.tan(cam.data.angle_x / 2); ty = math.tan(cam.data.angle_y / 2)
    loc = Vector(cam.location) + fwd * distance + right * (ndc[0] * tx * distance) + up * (ndc[1] * ty * distance)
    return tuple(loc)

def add_moon(location=None, radius=3.0, ndc=(-0.55, 0.72), distance=55.0):
    # v2 (2026-12-17, failed-test fix): surface is the cottage creation's own
    # proven MoonSurface stack, ported node for node from final-night.blend:
    # GENERATED coords (v1 used Object and rendered flat, pixel stdev 0.002),
    # steep blue-dark noise ramp for maria, voronoi ramp mixed in, the mix
    # feeding BOTH base color and emission (v1's flat emission washed it
    # out), and two chained bumps. Placement defaults to the camera frame.
    coll = effects_collection()
    if location is None:
        location = moon_location_from_camera(ndc, distance)
    m = bpy.data.materials.new("MoonSurfaceTool"); m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Emission Strength"].default_value = 0.65
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 3.2; noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Generated"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.42
    ramp.color_ramp.elements[0].color = (0.16, 0.20, 0.34, 1)
    ramp.color_ramp.elements[1].position = 0.58
    ramp.color_ramp.elements[1].color = (0.86, 0.88, 0.94, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 9.0
    nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
    ramp2 = nt.nodes.new("ShaderNodeValToRGB")
    ramp2.color_ramp.elements[0].position = 0.18
    ramp2.color_ramp.elements[0].color = (0.45, 0.49, 0.62, 1)
    ramp2.color_ramp.elements[1].position = 0.72
    ramp2.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    nt.links.new(vor.outputs["Distance"], ramp2.inputs["Fac"])
    mix1 = nt.nodes.new("ShaderNodeMixRGB"); mix1.blend_type = "MULTIPLY"  # original stack MULTIPLIES the ramps; MIX averages them pale (v2 bug)
    mix1.inputs["Fac"].default_value = 0.55
    nt.links.new(ramp.outputs["Color"], mix1.inputs["Color1"])
    nt.links.new(ramp2.outputs["Color"], mix1.inputs["Color2"])
    mix2 = nt.nodes.new("ShaderNodeMixRGB"); mix2.blend_type = "MULTIPLY"
    mix2.inputs["Fac"].default_value = 0.35
    mix2.inputs["Color2"].default_value = (0.82, 0.88, 1.0, 1)
    nt.links.new(mix1.outputs["Color"], mix2.inputs["Color1"])
    nt.links.new(mix2.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(mix2.outputs["Color"], bsdf.inputs["Emission Color"])
    bump1 = nt.nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 0.65; bump1.inputs["Distance"].default_value = 0.35
    nt.links.new(vor.outputs["Distance"], bump1.inputs["Height"])
    bump2 = nt.nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.35; bump2.inputs["Distance"].default_value = 0.2
    nt.links.new(noise.outputs["Fac"], bump2.inputs["Height"])
    nt.links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    nt.links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=location, segments=64, ring_count=48)
    moon = bpy.context.object; moon.name = "MoonTool"
    bpy.context.collection.objects.unlink(moon); coll.objects.link(moon)
    moon.data.materials.append(m)
    for p in moon.data.polygons: p.use_smooth = True
    light = bpy.data.lights.new("Moonlight", "SUN")
    lo = bpy.data.objects.new("Moonlight", light); coll.objects.link(lo)
    light.energy = 0.55; light.color = (0.65, 0.75, 1.0); light.angle = 0.02
    lo.rotation_euler = (Vector((0, 0, 0)) - Vector(location)).to_track_quat("-Z", "Y").to_euler()
    print("MOON v2 placed at", tuple(round(v, 2) for v in location), "ndc", ndc, "no halo")
    return coll

def add_rain(count=900, area=(-9, 9, -7, 7), top=9.0, slant=0.18, seed=7, frames=48):
    coll = effects_collection()
    rng = random.Random(seed)
    m = bpy.data.materials.new("RainMat"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.75, 0.82, 0.95, 1.0)
    b.inputs["Alpha"].default_value = 0.35
    m.blend_method = "BLEND"
    import bmesh
    me = bpy.data.meshes.new("RainStreaks"); bm = bmesh.new()
    for i in range(count):
        x, y = rng.uniform(area[0], area[1]), rng.uniform(area[2], area[3])
        z = rng.uniform(0, top)
        L = rng.uniform(0.25, 0.45)
        v1 = bm.verts.new((x, y, z)); v2 = bm.verts.new((x + slant * L, y, z - L))
        v3 = bm.verts.new((x + 0.008, y, z)); v4 = bm.verts.new((x + slant * L + 0.008, y, z - L))
        bm.faces.new((v1, v3, v4, v2))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new("RainStreaks", me); coll.objects.link(o)
    me.materials.append(m)
    o.keyframe_insert("location", frame=1)
    o.location = (0, 0, -top)
    o.keyframe_insert("location", frame=frames)
    if o.animation_data and o.animation_data.action:
        act = o.animation_data.action
        fcurves = list(act.fcurves) if (hasattr(act, "fcurves") and not callable(getattr(act, "fcurves"))) else [
            fc for layer in act.layers for strip in layer.strips
            for cb in getattr(strip, "channelbags", []) for fc in cb.fcurves]
        for fc in fcurves:
            fc.modifiers.new("CYCLES")
    bpy.context.scene.frame_end = frames
    print(f"RAIN {count} streaks, loop {frames} frames")
    return coll

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    which = argv[0] if argv else "fireflies"
    out = argv[1] if len(argv) > 1 else "effects.blend"
    {"fireflies": add_fireflies, "moon": add_moon, "rain": add_rain}[which]()
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("EFFECTS SAVED", out)
