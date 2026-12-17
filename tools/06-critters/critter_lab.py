"""critter_lab.py - a stage for critters: sky backdrop, reference cottage
corner (door-height post + roofline block) for scale, ground strip.

Usage:
    blender -b --python critter_lab.py -- critter_script.py out_prefix
critter_script.py defines build() which adds the critters. Renders frame 1
and a mid frame (scene frame_end // 2) from a fixed wide camera.
"""
import bpy, math, sys
from mathutils import Vector

def plain(name, rgb, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m

def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0))
    g = bpy.context.object; g.name = "Ground"
    g.data.materials.append(plain("GroundM", (0.30, 0.36, 0.26)))
    bpy.ops.mesh.primitive_cube_add(size=2, location=(-16, 20, 1.05))
    post = bpy.context.object; post.name = "DoorPost"; post.scale = (0.18, 0.18, 1.05)
    post.data.materials.append(plain("WoodM", (0.40, 0.27, 0.14)))
    bpy.ops.mesh.primitive_cube_add(size=2, location=(-16, 20, 2.6))
    roof = bpy.context.object; roof.name = "Roofline"; roof.scale = (1.6, 1.1, 0.25)
    roof.rotation_euler = (0, math.radians(18), 0)
    roof.data.materials.append(plain("RoofM", (0.35, 0.20, 0.14)))
    w = bpy.data.worlds.new("W"); bpy.context.scene.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.45, 0.58, 0.78, 1.0); bg.inputs[1].default_value = 0.6
    sun = bpy.data.lights.new("Sun", "SUN"); s = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(s); sun.energy = 2.6
    s.rotation_euler = (math.radians(50), 0, math.radians(30))
    cam = bpy.data.cameras.new("cam"); c = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(c)
    # Low and close, aimed up/left at the (now nearer) flock path, so
    # the birds read at full size while the door post and roofline,
    # moved back/left to (-16, 20), still sit fully in frame lower-left
    # and the sky above stays dominant.
    cam.lens = 22
    c.location = (0, -14, 3.1)
    c.rotation_euler = (Vector((-1.5, -4, 7.8)) - c.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c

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
    stage()
    exec(compile(open(argv[0]).read(), argv[0], "exec"), globals())
    build()
    sc = bpy.context.scene
    sc.frame_set(1); render(argv[1] + "-start.png")
    sc.frame_set(max(2, sc.frame_end // 2)); render(argv[1] + "-mid.png")
