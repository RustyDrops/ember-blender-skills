"""seat_check.py - find parts that float, gap, or barely touch.

For every mesh object in a scene, samples points across its underside and
raycasts straight down. The distance to the first hit below is the gap.
Verdicts per object:
  SEATED   gap <= 2 mm at most sample points (or interpenetration)
  NEAR     gap 2-15 mm: touching tolerance, worth a look
  FLOATING gap > 15 mm at most points, or nothing below at all
Ground-plane objects (the lowest, widest thing) are reported as GROUND.

Usage:
    blender -b scene.blend --python seat_check.py -- report.txt
    blender -b --python seat_check.py -- --make-test test.blend report.txt
--make-test builds a scene with known cases first: a seated box, a sunk
post, and a floating plate (the cottage chimney flashing, recreated).
"""
import bpy, sys
from mathutils import Vector

SEATED_MM, FLOAT_MM = 2.0, 15.0

def underside_points(obj, dg):
    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    xs = sorted({round(v.x, 3) for v in bb}); ys = sorted({round(v.y, 3) for v in bb})
    zmin = min(v.z for v in bb)
    pts = []
    for x in (xs[0], sum(xs) / len(xs), xs[-1]):
        for y in (ys[0], sum(ys) / len(ys), ys[-1]):
            pts.append(Vector((x, y, zmin + 0.001)))
    return pts

def check_scene():
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    meshes = [o for o in sc.objects if o.type == "MESH" and o.visible_get()]
    if not meshes:
        return ["NO MESH OBJECTS"]
    def footprint(o):
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (max(v.x for v in bb) - min(v.x for v in bb)) * (max(v.y for v in bb) - min(v.y for v in bb))
    ground = max(meshes, key=footprint)
    lines = []
    for o in sorted(meshes, key=lambda o: o.name):
        if o is ground:
            lines.append(f"GROUND   {o.name}")
            continue
        gaps = []
        for p in underside_points(o, dg):
            hit, loc, *_ = sc.ray_cast(dg, p, Vector((0, 0, -1)), distance=50.0)
            gaps.append((p.z - loc.z) if hit else None)
        hit_gaps = [g for g in gaps if g is not None]
        if not hit_gaps:
            lines.append(f"FLOATING {o.name}  nothing below any sample point")
            continue
        med = sorted(hit_gaps)[len(hit_gaps) // 2] * 1000.0
        if med <= SEATED_MM:
            verdict = "SEATED"
        elif med <= FLOAT_MM:
            verdict = "NEAR"
        else:
            verdict = "FLOATING"
        lines.append(f"{verdict:8s} {o.name}  median gap {med:.1f} mm over {len(hit_gaps)}/{len(gaps)} points")
    return lines

def make_test(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, 0))
    bpy.context.object.name = "GroundPlane"
    bpy.ops.mesh.primitive_cube_add(size=2, location=(0, 0, 1.0))
    bpy.context.object.name = "SeatedBox"
    bpy.ops.mesh.primitive_cylinder_add(radius=0.3, depth=2.4, location=(3, 0, 1.0))
    bpy.context.object.name = "SunkPost"
    bpy.ops.mesh.primitive_cube_add(size=1.4, location=(-3, 0, 2.35))
    plate = bpy.context.object; plate.name = "FloatingPlate"
    plate.scale = (1.0, 1.0, 0.06)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print("TEST SCENE SAVED", path)

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    report = "seat-report.txt"
    if argv and argv[0] == "--make-test":
        make_test(argv[1]); report = argv[2] if len(argv) > 2 else report
    elif argv:
        report = argv[0]
    lines = check_scene()
    out = "\n".join(lines) + "\n"
    open(report, "w").write(out)
    print(out)
