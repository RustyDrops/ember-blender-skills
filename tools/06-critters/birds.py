"""birds.py - a simple articulated bird + flock, the cottage-proven way.

One bird: stretched body, head, tail fan, two wing planes hinged at the
body. The flap is keyed at every quarter cycle across the whole shot
and wraps exactly at the final frame (see flap()). A flock places
birds on lateral crossings at varied x slot, height, depth, size, phase.

    blender -b --python birds.py -- out.blend [frames]
Renders nothing by itself; critter_lab.py is the stage. Import and call
add_flock(count, area, height, frames) from your own script, or run
standalone to build the demo flock scene.
"""
import bpy, math, random, sys
from mathutils import Vector

def dark_mat(name="BirdDark", rgb=(0.08, 0.08, 0.10)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = 0.9
    return m

def make_bird(name, mat, scale=1.0):
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    def part(mesh_name, verts, faces, parent, loc=(0, 0, 0)):
        me = bpy.data.meshes.new(mesh_name)
        me.from_pydata(verts, [], faces); me.update()
        o = bpy.data.objects.new(mesh_name, me)
        bpy.context.collection.objects.link(o)
        o.parent = parent; o.location = loc
        me.materials.append(mat)
        return o
    # Geometry below is in arbitrary units; 0.60 makes the body ~0.43 m
    # and the wingspan ~0.80 m at scale 1.0 (~0.54 m / ~1.01 m at 1.25).
    s = scale * 0.60
    body_v = [(0, 0.42, 0), (0.09, 0.1, 0.05), (-0.09, 0.1, 0.05), (0, -0.30, 0.02),
              (0, 0.10, -0.07), (0.07, -0.28, -0.02), (-0.07, -0.28, -0.02)]
    body_f = [(0, 1, 4), (0, 4, 2), (0, 2, 3), (0, 3, 1), (1, 3, 5), (2, 6, 3),
              (4, 1, 5), (4, 5, 6), (4, 6, 2), (1, 4, 6), (1, 6, 5), (2, 3, 6)]
    part(name + "Body", [tuple(c * s for c in v) for v in body_v], body_f, root)
    tail_v = [(0, -0.28, 0.01), (0.14, -0.48, 0.03), (-0.14, -0.48, 0.03)]
    part(name + "Tail", [tuple(c * s for c in v) for v in tail_v], [(0, 1, 2)], root)
    wings = {}
    for side, sign in (("L", 1), ("R", -1)):
        hinge = bpy.data.objects.new(name + "Hinge" + side, None)
        bpy.context.collection.objects.link(hinge)
        hinge.parent = root; hinge.location = (sign * 0.05 * s, 0.05 * s, 0.03 * s)
        wv = [(0, 0.16, 0), (0, -0.20, 0.01), (sign * 0.62, -0.10, 0.02), (sign * 0.62, 0.10, 0.01)]
        part(name + "Wing" + side, [tuple(c * s for c in v) for v in wv], [(0, 1, 2), (0, 2, 3)], hinge)
        wings[side] = hinge
    return root, wings

def action_fcurves(action):
    # Blender 5.3 layered actions: fcurves live on strip.channelbags[0].
    if hasattr(action, "fcurves") and not callable(getattr(action, "fcurves")):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out

def flap(wings, start, period, phase=0.0, frames_end=None):
    """Key a repeating flap from `start` to `frames_end` inclusive.

    The interval start..frames_end is divided into a whole number of
    cycles (`cycles`, derived from the requested period), each cycle
    keyed at its quarter points. The final key sits exactly at
    frames_end and reuses the first key's angle, so rotation at
    frames_end equals rotation at start by construction (the interval
    need not be a multiple of any integer-frame period). `phase`
    (in cycles) shifts the flap angle only, so birds flap out of sync
    while every bird still wraps exactly.
    """
    if frames_end is None:
        frames_end = start + int(period) * 4
    span_frames = float(frames_end - start)
    cycles = max(1, round(span_frames / period)) if span_frames > 0 else 1
    steps_per_cycle = 4
    total_steps = cycles * steps_per_cycle
    # 0.05 + 0.50*cos(...) passes through +0.55 (up), +0.05, -0.45 (down).
    first_ang = 0.05 + 0.50 * math.cos(2.0 * math.pi * phase)
    for side, hinge in wings.items():
        base = 0.15 if side == "L" else -0.15
        sign = 1.0 if side == "L" else -1.0
        for j in range(total_steps + 1):
            if j == 0:
                ang, f = first_ang, float(start)
            elif j == total_steps:
                ang, f = first_ang, float(frames_end)
            else:
                ang = 0.05 + 0.50 * math.cos(
                    2.0 * math.pi * (phase + j / steps_per_cycle))
                f = start + span_frames * j / total_steps
            hinge.rotation_euler = (0, 0, base + sign * ang)
            hinge.keyframe_insert("rotation_euler", frame=f)
        if hinge.animation_data and hinge.animation_data.action:
            for fc in action_fcurves(hinge.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "SINE"

def add_flock(count=6, span=26.0, height=(6.0, 10.0), frames=240, seed=7, mat=None):
    rng = random.Random(seed)
    mat = mat or dark_mat()
    flock = []
    # Ordered x slots at frame 1 and at the final frame. Both slot rows
    # increase with bird index and the jitter is capped below half a
    # slot gap, so x stays distinct and ordered for the whole crossing
    # (linear interpolation between two ordered rows stays ordered).
    # Frame 1 starts inside the frame (left-of-centre, spread out);
    # by mid-crossing the rows are averaged, still spread and unfinished.
    start_lo, start_hi = -0.30 * span, 0.02 * span
    end_lo, end_hi = 0.02 * span, 0.44 * span
    if count > 1:
        gap = min((start_hi - start_lo), (end_hi - end_lo)) / (count - 1)
        jitter = 0.10 * gap
    else:
        jitter = 0.0
    for i in range(count):
        bird, wings = make_bird(f"Bird{i}", mat, scale=rng.uniform(0.8, 1.25))
        y = rng.uniform(-10.0, -7.0)
        z = rng.uniform(*height)
        if count > 1:
            frac = i / (count - 1)
        else:
            frac = 0.5
        x0 = start_lo + frac * (start_hi - start_lo) + rng.uniform(-jitter, jitter)
        x1 = end_lo + frac * (end_hi - end_lo) + rng.uniform(-jitter, jitter)
        bird.location = (x0, y, z)
        bird.rotation_euler = (0, 0, math.radians(-90))
        bird.keyframe_insert("location", frame=1)
        bird.location = (x1, y + rng.uniform(-1.2, 1.2), z + rng.uniform(-0.7, 0.7))
        bird.keyframe_insert("location", frame=frames)
        if bird.animation_data and bird.animation_data.action:
            for fc in action_fcurves(bird.animation_data.action):
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
        # Golden-ratio phase spread (plus small jitter): random phases
        # can cluster, leaving every bird at the same flap pose on a
        # given frame; this keeps poses spread across the cycle.
        phase = (i * 0.61803398875 + rng.uniform(-0.04, 0.04)) % 1.0
        flap(wings, 1, period=rng.choice([18, 20, 22, 24]),
             phase=phase, frames_end=frames)
        flock.append(bird)
    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = frames
    return flock

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[0] if argv else "flock.blend"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    add_flock()
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print("FLOCK SAVED", out)
