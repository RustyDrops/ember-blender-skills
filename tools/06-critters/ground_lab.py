"""ground_lab.py - a stage for ground critters, mirroring critter_lab.py.

Ground plane, the same 2.1 m door-height post for scale, a simple fence
(3 posts + 2 rails) along the back edge, sky/sun, and a fixed camera at
ground-critter height framing the fence line and the post fully.
Critters belong at the fence line / path edge, never centre stage --
place them with add_ground_group() at y near the fence.

Usage:
    blender -b --python ground_lab.py -- critter_script.py out_prefix
critter_script.py defines build() which adds the critters. Renders frame 1
and a mid frame (scene frame_end // 2) from the fixed camera.
"""
import bpy, math, sys
from mathutils import Vector


def plain(name, rgb, rough=0.9):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m


def stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 6, 0))
    g = bpy.context.object
    g.name = "Ground"
    g.data.materials.append(plain("GroundM", (0.30, 0.36, 0.26)))
    wood = plain("WoodM", (0.40, 0.27, 0.14))
    # Door-height reference post, 2.1 m tall, beside the fence line.
    bpy.ops.mesh.primitive_cube_add(size=2, location=(4.6, 4.4, 1.05))
    post = bpy.context.object
    post.name = "DoorPost"
    post.scale = (0.18, 0.18, 1.05)  # 2 * 1.05 = 2.1 m, as in critter_lab
    post.data.materials.append(wood)
    # Fence along the back edge: 3 posts + 2 rails.
    fence_y = 4.4
    for i, fx in enumerate((-4.0, 0.0, 4.0)):
        bpy.ops.mesh.primitive_cube_add(size=2, location=(fx, fence_y, 0.55))
        p = bpy.context.object
        p.name = "FencePost%d" % i
        p.scale = (0.06, 0.06, 0.55)  # 1.1 m tall
        p.data.materials.append(wood)
    for i, rz in enumerate((0.45, 0.85)):
        bpy.ops.mesh.primitive_cube_add(size=2, location=(0, fence_y, rz))
        r = bpy.context.object
        r.name = "FenceRail%d" % i
        r.scale = (4.15, 0.035, 0.07)  # spans past both outer posts
        r.data.materials.append(wood)
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.45, 0.58, 0.78, 1.0)
    bg.inputs[1].default_value = 0.6
    sun = bpy.data.lights.new("Sun", "SUN")
    s = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(s)
    sun.energy = 2.6
    s.rotation_euler = (math.radians(50), 0, math.radians(30))
    cam = bpy.data.cameras.new("cam")
    c = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(c)
    # Ground-critter height (0.7 m), long lens down the fence line from
    # the west. A straight-on shot cannot make 0.4 m critters read at
    # 640x480 while a 9.2 m test group fits across the frame (that caps
    # at ~65 px/m, ~26 px per rabbit); looking along the line instead,
    # the group spreads in depth (~19-28 m from here) inside a narrow
    # telephoto frame. Pinhole simulation at 640x480, sensor 36 mm:
    # lens 210 mm at (-23.3, -0.5, 0.7) aimed at (-0.6, 3.6, 0.75) puts
    # the listening rabbit ~73 px, cat ~74 px, chicken ~57 px, fox ~99 px
    # tall, with the whole group, the fence (y=4.4) and the full 2.1 m
    # post inside the frame (worst margin: fence rail end ~44 px from
    # the left edge, post top ~64 px from the top).
    cam.lens = 210
    c.location = (-23.3, -0.5, 0.7)
    target = Vector((-0.6, 3.6, 0.75))
    c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c


def render(out):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 32
    sc.render.resolution_x = 640
    sc.render.resolution_y = 480
    sc.view_settings.view_transform = "AgX"
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) < 2:
        print("usage: blender -b --python ground_lab.py -- "
              "critter_script.py out_prefix")
        raise SystemExit(2)
    stage()
    exec(compile(open(argv[0]).read(), argv[0], "exec"), globals())
    build()
    sc = bpy.context.scene
    sc.frame_set(1)
    render(argv[1] + "-start.png")
    sc.frame_set(max(2, sc.frame_end // 2))
    render(argv[1] + "-mid.png")
