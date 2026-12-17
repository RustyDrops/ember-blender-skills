"""light_lab.py - a neutral test scene for judging lighting rigs.

The scene is deliberately plain: matte ground, a plaster cube, a sphere, a
cylinder, and a low wall, in honest mid-tone materials. Whatever a rig does
to light, shadow, and mood shows here without a fancy material hiding it.

Usage:
    blender -b --python light_lab.py -- [rig.py] out.png
With no rig.py, renders a plain midday baseline.
"""
import bpy, math, os, sys
from mathutils import Vector

BL = os.path.expanduser("~/workspace/tools/blender-5.3.0-linux-x64/blender")

def plain_mat(name, rgb, rough=0.85, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    return m

def build_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground = bpy.data.meshes.new("g"); g = bpy.data.objects.new("Ground", ground)
    bpy.context.collection.objects.link(g)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_circle(bm, cap_ends=True, radius=14, segments=48)
    bm.to_mesh(ground); bm.free()
    g.data.materials.append(plain_mat("GroundMat", (0.32, 0.36, 0.28)))
    def add(op, name, loc, mat, **kw):
        op(location=loc, **kw); o = bpy.context.object; o.name = name
        if mat: o.data.materials.append(mat)
        return o
    plaster = plain_mat("Plaster", (0.82, 0.80, 0.76))
    wood = plain_mat("WoodPlain", (0.45, 0.30, 0.16))
    metal = plain_mat("MetalPlain", (0.55, 0.56, 0.58), rough=0.35, metallic=0.9)
    add(bpy.ops.mesh.primitive_cube_add, "Cube", (-1.6, 0.4, 1.0), plaster, size=2.0)
    add(bpy.ops.mesh.primitive_uv_sphere_add, "Sphere", (1.4, -0.6, 1.0), plaster, radius=1.0)
    add(bpy.ops.mesh.primitive_cylinder_add, "Post", (0.4, 1.8, 1.25), wood, radius=0.32, depth=2.5)
    add(bpy.ops.mesh.primitive_cube_add, "Wall", (2.8, 2.2, 0.75), metal, size=1.5)
    cam = bpy.data.cameras.new("cam"); c = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(c)
    c.location = (7.5, -8.5, 4.6)
    c.rotation_euler = (Vector((0, 0, 0.6)) - c.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = c
    return c

def render(out_png):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 32
    sc.render.resolution_x, sc.render.resolution_y = 640, 480
    sc.render.filepath = out_png
    sc.view_settings.view_transform = "AgX"
    bpy.ops.render.render(write_still=True)
    print("RENDERED", out_png)

def baseline_lighting():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.55, 0.65, 0.80, 1.0); bg.inputs[1].default_value = 0.6
    sun = bpy.data.lights.new("Sun", "SUN"); s = bpy.data.objects.new("Sun", sun)
    bpy.context.collection.objects.link(s)
    sun.energy = 3.0; sun.angle = 0.05
    s.rotation_euler = (math.radians(50), 0, math.radians(35))

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    build_scene()
    if argv and argv[0].endswith(".py"):
        exec(compile(open(argv.pop(0)).read(), "rig", "exec"), globals())
    else:
        baseline_lighting()
    render(argv[0] if argv else "light-baseline.png")
