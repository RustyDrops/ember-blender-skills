"""prop_lab.py - a stage for judging props: ground, soft light, 3 views.

Usage:
    blender -b --python prop_lab.py -- prop_script.py out_prefix
prop_script.py must define build_prop() which adds the prop at the origin,
grounded at z=0. Renders out_prefix-front.png, -side.png, -low.png.
The low camera sits near the ground aimed at the base: it exists to catch
floating parts and bad joins, the defects full-frame views miss.
"""
import bpy, math, os, sys
from mathutils import Vector

def plain_mat(name, rgb, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m

def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_circle_add(radius=9, vertices=48, fill_type="NGON", location=(0, 0, 0))
    g = bpy.context.object; g.name = "Stage"
    g.data.materials.append(plain_mat("StageGround", (0.30, 0.34, 0.26)))
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.5, 0.6, 0.75, 1.0); bg.inputs[1].default_value = 0.55
    sun = bpy.data.lights.new("Sun", "SUN"); s = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(s); sun.energy = 2.6; sun.angle = 0.08
    s.rotation_euler = (math.radians(48), 0, math.radians(30))
    fill = bpy.data.lights.new("Fill", "AREA"); f = bpy.data.objects.new("Fill", fill)
    bpy.context.collection.objects.link(f); fill.energy = 220; fill.shape = "DISK"; fill.size = 5
    f.location = (-4, -3, 5)
    f.rotation_euler = (Vector((0, 0, 0.8)) - f.location).to_track_quat("-Z", "Y").to_euler()
    cam = bpy.data.cameras.new("cam"); c = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(c); bpy.context.scene.camera = c
    return c

def aim(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

def render(out):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    script = argv[0]; prefix = argv[1] if len(argv) > 1 else "prop"
    cam = stage()
    exec(compile(open(script).read(), script, "exec"), globals())
    build_prop()
    aim(cam, (3.4, -4.2, 2.2), (0, 0, 0.8)); render(prefix + "-front.png")
    aim(cam, (4.6, 0.6, 1.6), (0, 0, 0.8)); render(prefix + "-side.png")
    aim(cam, (1.5, -1.7, 0.35), (0, 0, 0.25)); render(prefix + "-low.png")
