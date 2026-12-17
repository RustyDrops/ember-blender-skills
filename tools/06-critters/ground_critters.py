"""ground_critters.py - reusable ground critters for Blender scenes.

Ground cousins of birds.py: same low-poly primitive-mesh style, same
plain() material pattern, same exact-loop construction as birds.flap()
(whole cycles across frames 1..frames, final key at `frames` reusing the
first key's angle, so rotation at `frames` == rotation at frame 1).

Critters live at edges (fence lines, path borders, under bushes), never
centre stage. Ears, tails and heads carry the read at distance; one
clear gesture beats ten details. Every critter gets firm ground contact:
parts are built under an inner Body empty that is shifted so the lowest
point sits at exactly z=0 (no floating, no sinking).

    from ground_critters import make_rabbit, make_cat, make_chicken
    from ground_critters import make_generic, add_ground_group, SPECS

Specific builders (honest real-world scale at scale=1.0):
    make_rabbit(name, mat=None, scale=1.0, pose="listening", frames=240)
        poses: "listening" (ears up, head up), "grazing" (head down, ears back)
    make_cat(name, mat=None, scale=1.0, pose="sitting", frames=240)
        poses: "sitting" (haunches down, front legs straight, tail curled)
    make_chicken(name, mat=None, scale=1.0, pose="standing", frames=240)
        poses: "standing" (round body, beak+comb, tail feathers up)

Generic builder (ANY critter from one line, see NEW_CRITTER.md):
    make_generic(spec, name=None, mat=None, scale=1.0, frames=240)
        spec is a plain dict -- see SPECS below for worked examples.
        A new species is a NEW SPEC ONLY, no new builder code.

Group placement:
    add_ground_group(specs, frames=240, seed=7)
        specs: [{"kind": "rabbit", "pose": "grazing", "at": (x, y)}, ...]
        kinds: rabbit/cat/chicken (dedicated builders) or any key of
        SPECS (frog/owl/fox, via make_generic). Base at z=0 exactly,
        varied natural heading. Returns the list of root objects.
"""
import bpy, copy, math, random
from mathutils import Vector


# ---------------------------------------------------------------- materials
def plain(name, rgb, rough=0.9):
    """Same helper pattern as birds.dark_mat / critter_lab.plain."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m


def _mat(key, rgb):
    return plain("GC_" + key, rgb)


# ------------------------------------------------------------ part builders
def _link(obj, parent, name, loc):
    obj.name = name
    obj.parent = parent
    obj.location = loc
    return obj


def _sphere(name, parent, loc, radii, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8,
                                         radius=1.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.scale = radii
    o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return _link(o, parent, name, loc)


def _cube(name, parent, loc, size, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=(0, 0, 0))
    o = bpy.context.active_object
    o.dimensions = size
    o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return _link(o, parent, name, loc)


def _cone(name, parent, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0),
          radius2=0.0):
    bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=radius,
                                     radius2=radius2, depth=depth,
                                     location=(0, 0, 0))
    o = bpy.context.active_object
    o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return _link(o, parent, name, loc)


def _cyl(name, parent, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=radius,
                                         depth=depth, location=(0, 0, 0))
    o = bpy.context.active_object
    o.rotation_euler = rot
    if mat:
        o.data.materials.append(mat)
    return _link(o, parent, name, loc)


def _hinge(name, parent, loc, rot=(0.0, 0.0, 0.0)):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    return o


def _root_body(name, s):
    """Root empty (the placed object) + inner Body empty (ground shifted)."""
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    body = _hinge(name + "Body", root, (0, 0, 0))
    body.scale = (s, s, s)
    return root, body


def _ground(root, body):
    """Shift Body so the lowest point of the whole critter is at z=0."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    lo = None
    for o in root.children_recursive:
        if o.type != "MESH":
            continue
        eo = o.evaluated_get(dg)
        for c in eo.bound_box:
            w = eo.matrix_world @ Vector(c)
            lo = w.z if lo is None else min(lo, w.z)
    if lo is not None:
        body.location.z -= lo
    bpy.context.view_layer.update()
    return root


# ------------------------------------------------------- exact-loop idle
def action_fcurves(action):
    # Same helper as birds.py (Blender 5.3 layered actions).
    if hasattr(action, "fcurves") and not callable(getattr(action, "fcurves")):
        return list(action.fcurves)
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            for cb in getattr(strip, "channelbags", []):
                out.extend(cb.fcurves)
    return out


def _idle(obj, axis, degrees, frames=240, cycles=6, phase=0.25):
    """Key a subtle rocking idle on one rotation axis, looping exactly.

    Same construction as birds.flap(): the interval 1..frames is divided
    into a whole number of cycles, keyed at quarter points, and the
    final key at `frames` reuses the first key's angle, so rotation at
    `frames` equals rotation at frame 1 by construction. The motion is
    a cosine through the whole interval, so it never holds constant.
    `base` is the object's current rotation on that axis (pose kept).
    """
    if frames is None or int(frames) < 2:
        return obj
    idx = {"x": 0, "y": 1, "z": 2}[axis]
    base = list(obj.rotation_euler)
    amp = math.radians(degrees)
    first = base[idx] + amp * math.cos(2.0 * math.pi * phase)
    steps = 4
    total = max(1, int(cycles)) * steps
    span = float(int(frames) - 1)
    for j in range(total + 1):
        if j == 0 or j == total:
            ang, f = first, (1.0 if j == 0 else float(int(frames)))
        else:
            ang = base[idx] + amp * math.cos(
                2.0 * math.pi * (phase + j / steps))
            f = 1.0 + span * j / total
        rot = list(base)
        rot[idx] = ang
        obj.rotation_euler = rot
        obj.keyframe_insert("rotation_euler", frame=f)
    obj.rotation_euler = base
    if obj.animation_data and obj.animation_data.action:
        for fc in action_fcurves(obj.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "SINE"
    return obj


def _check_pose(kind, pose, allowed):
    if pose not in allowed:
        raise ValueError("%s pose must be one of %s, got %r"
                         % (kind, list(allowed), pose))


# ------------------------------------------------------------- rabbit
def make_rabbit(name, mat=None, scale=1.0, pose="listening", frames=240):
    """Rabbit, ~0.38 m nose-to-tail at scale=1.0. Ears are the read.

    listening: ears up, head up (gesture: alert at the fence line).
    grazing:   head down toward the ground, ears laid back.
    Idle: ear twitch (few degrees, exact loop) + tiny head bob.
    """
    _check_pose("rabbit", pose, ("listening", "grazing"))
    body_mat = mat or _mat("Rabbit", (0.52, 0.44, 0.36))
    pale = _mat("RabbitPale", (0.78, 0.72, 0.64))
    dark = _mat("Dark", (0.10, 0.09, 0.09))
    root, body = _root_body(name, scale)
    # Body and haunches (crouched, length along Y, head at +Y).
    _sphere(name + "Torso", body, (0, -0.01, 0.12),
            (0.085, 0.13, 0.095), body_mat)
    _sphere(name + "Haunch", body, (0, -0.07, 0.11),
            (0.095, 0.095, 0.085), body_mat)
    _sphere(name + "Tail", body, (0, -0.145, 0.14),
            (0.04, 0.04, 0.04), pale)
    # Front legs straight to the ground; long hind feet flat on it.
    for side, sx in (("L", -1), ("R", 1)):
        _cyl(name + "LegF" + side, body, (sx * 0.055, 0.07, 0.06),
             0.018, 0.12, body_mat)
        _sphere(name + "FootF" + side, body, (sx * 0.055, 0.09, 0.018),
                (0.028, 0.045, 0.018), body_mat)
        _sphere(name + "FootH" + side, body, (sx * 0.075, -0.05, 0.02),
                (0.035, 0.075, 0.02), body_mat)
    # Head hinge: pose lives here (down for grazing, up for listening).
    grazing = pose == "grazing"
    head = _hinge(name + "HeadHinge", body,
                  (0, 0.13, 0.14) if grazing else (0, 0.095, 0.20),
                  rot=(-1.6, 0, 0) if grazing else (0.0, 0, 0))
    _sphere(name + "Head", head, (0, 0.02, 0.015),
            (0.062, 0.068, 0.062), body_mat)
    _sphere(name + "Snout", head, (0, 0.065, 0.0),
            (0.04, 0.035, 0.035), pale)
    for side, sx in (("L", -1), ("R", 1)):
        _sphere(name + "Eye" + side, head, (sx * 0.052, 0.045, 0.03),
                (0.011, 0.011, 0.011), dark)
    # Long ears: the read. Up and slightly out, or laid back when grazing.
    ears = []
    for side, sx in (("L", -1), ("R", 1)):
        erot = (2.6, 0, -sx * 0.18) if grazing else (0.0, 0, -sx * 0.18)
        ear = _hinge(name + "EarHinge" + side, head,
                     (sx * 0.03, -0.005, 0.055), rot=erot)
        _sphere(name + "Ear" + side, ear, (0, 0, 0.075),
                (0.022, 0.028, 0.085), body_mat)
        ears.append(ear)
    # Idle: ear twitch + head bob, exact loop, a few degrees.
    for ear in ears:
        _idle(ear, "x", 5.0, frames, cycles=12)
    _idle(head, "x", 3.0, frames, cycles=6)
    return _ground(root, body)


# ------------------------------------------------------------- cat
def make_cat(name, mat=None, scale=1.0, pose="sitting", frames=240):
    """Sitting cat, ~0.49 m tall (ear tips) at scale=1.0.

    Gesture: sitting upright at the path edge, front legs straight,
    long tail curled around the side (the read). Idle: tail-tip sway.
    """
    _check_pose("cat", pose, ("sitting",))
    body_mat = mat or _mat("Cat", (0.23, 0.23, 0.25))
    pale = _mat("CatPale", (0.45, 0.44, 0.44))
    dark = _mat("Dark", (0.10, 0.09, 0.09))
    root, body = _root_body(name, scale)
    # Haunches grounded, chest upright.
    _sphere(name + "Haunch", body, (0, -0.05, 0.12),
            (0.13, 0.14, 0.12), body_mat)
    _sphere(name + "Chest", body, (0, 0.02, 0.24),
            (0.10, 0.10, 0.16), body_mat)
    _sphere(name + "ChestPatch", body, (0, 0.09, 0.22),
            (0.06, 0.045, 0.12), pale)
    # Front legs straight down, feet flat.
    for side, sx in (("L", -1), ("R", 1)):
        _cyl(name + "LegF" + side, body, (sx * 0.05, 0.09, 0.09),
             0.022, 0.18, body_mat)
        _sphere(name + "Foot" + side, body, (sx * 0.05, 0.11, 0.018),
                (0.03, 0.045, 0.018), body_mat)
    # Head with two triangle ears.
    head = _hinge(name + "HeadHinge", body, (0, 0.03, 0.36))
    _sphere(name + "Head", head, (0, 0.01, 0.01),
            (0.09, 0.085, 0.075), body_mat)
    _sphere(name + "Muzzle", head, (0, 0.075, -0.015),
            (0.045, 0.035, 0.032), pale)
    for side, sx in (("L", -1), ("R", 1)):
        _sphere(name + "Eye" + side, head, (sx * 0.038, 0.075, 0.025),
                (0.012, 0.01, 0.016), dark)
        _cone(name + "Ear" + side, head, (sx * 0.052, -0.005, 0.095),
              0.034, 0.07, body_mat, rot=(0, sx * 0.22, 0))
    # Long tail curled around the right side on the ground (the read);
    # the tip segment hangs off a hinge for the idle sway.
    arc = [(0.12, -0.14), (0.16, -0.08), (0.17, 0.0), (0.16, 0.08),
           (0.12, 0.14)]
    for i, (tx, ty) in enumerate(arc):
        _sphere(name + "Tail%d" % i, body, (tx, ty, 0.025),
                (0.026, 0.045, 0.025), body_mat,
                rot=(0, 0, math.atan2(ty, tx)))
    tip = _hinge(name + "TailTipHinge", body, (0.12, 0.14, 0.025))
    _sphere(name + "TailTip", tip, (-0.015, 0.04, 0.0),
            (0.022, 0.04, 0.021), body_mat)
    _idle(tip, "z", 6.0, frames, cycles=4)
    return _ground(root, body)


# ------------------------------------------------------------- chicken
def make_chicken(name, mat=None, scale=1.0, pose="standing", frames=240):
    """Chicken, ~0.39 m tall (comb top) at scale=1.0.

    Gesture: standing proud, round body, tail feathers angled up.
    The read is head + beak + red comb. Idle: head peck-bob.
    """
    _check_pose("chicken", pose, ("standing",))
    body_mat = mat or _mat("Chicken", (0.85, 0.78, 0.68))
    rust = _mat("ChickenRust", (0.62, 0.36, 0.20))
    red = _mat("Comb", (0.72, 0.12, 0.10))
    beak_mat = _mat("Beak", (0.85, 0.55, 0.15))
    dark = _mat("Dark", (0.10, 0.09, 0.09))
    root, body = _root_body(name, scale)
    # Round body, wings at the sides, tail feathers angled up at the back.
    _sphere(name + "Body", body, (0, 0, 0.17), (0.11, 0.13, 0.11), body_mat)
    for side, sx in (("L", -1), ("R", 1)):
        _sphere(name + "Wing" + side, body, (sx * 0.10, -0.01, 0.18),
                (0.035, 0.09, 0.08), rust, rot=(0, 0, sx * 0.15))
        _sphere(name + "TailFeather" + side, body,
                (sx * 0.045, -0.13, 0.25), (0.028, 0.035, 0.10), rust,
                rot=(0.7, 0, sx * 0.35))
    _sphere(name + "TailFeatherC", body, (0, -0.14, 0.27),
            (0.03, 0.035, 0.11), rust, rot=(0.75, 0, 0))
    # Two thin legs, feet flat on the ground.
    for side, sx in (("L", -1), ("R", 1)):
        _cyl(name + "Leg" + side, body, (sx * 0.045, 0.01, 0.05),
             0.011, 0.10, beak_mat)
        _sphere(name + "Foot" + side, body, (sx * 0.045, 0.03, 0.008),
                (0.038, 0.05, 0.008), beak_mat)
    # Head on a short neck: beak (cone forward) and red comb are the read.
    head = _hinge(name + "HeadHinge", body, (0, 0.09, 0.26))
    _cyl(name + "Neck", head, (0, -0.02, -0.045), 0.032, 0.09, body_mat,
         rot=(0.5, 0, 0))
    _sphere(name + "Head", head, (0, 0.03, 0.04),
            (0.055, 0.06, 0.055), body_mat)
    _cone(name + "Beak", head, (0, 0.105, 0.035), 0.022, 0.055, beak_mat,
          rot=(math.radians(-90), 0, 0))
    _sphere(name + "Wattle", head, (0, 0.075, -0.02),
            (0.022, 0.025, 0.035), red)
    for i, dz in enumerate((0.0, 0.022, 0.01)):
        _sphere(name + "Comb%d" % i, head, (0, 0.015 + i * 0.028, 0.10 + dz),
                (0.014, 0.018, 0.026), red)
    for side, sx in (("L", -1), ("R", 1)):
        _sphere(name + "Eye" + side, head, (sx * 0.048, 0.045, 0.055),
                (0.01, 0.01, 0.01), dark)
    # Idle: gentle peck-bob of the head, exact loop.
    _idle(head, "x", 6.0, frames, cycles=8)
    return _ground(root, body)


# ------------------------------------------------------------- generic
# Spec schema (plain dict, see NEW_CRITTER.md for the full procedure):
#   species, pose ("standing"|"sitting"|"perched"|"squat"), gesture (str),
#   body_length_m or height_m, body {radii, center},
#   head {radii, snout {kind: pointed|long|beak|round|none, length_m,
#        radius_m}, ears {kind: pointed|long|tufts|horns|round|none,
#        length_m, tilt_deg}, eyes {style: side|front|top, radius_m}},
#   tail {kind: long|bushy|curled|short|feathers|none, length_m,
#        thickness_m, tip}, legs {count, length_m, stance_m, radius_m,
#        folded_back}, wings (bool), colours/colors {body, accent, pale},
#   idle {part: head|tail_tip|ears|tail, axis: x|y|z, degrees, cycles},
#   parts [extra {kind: sphere|cube|cone|cylinder, loc, radii|size|
#        radius+depth, rot (deg), parent: body|head, mat: body|accent|
#        pale|dark|rgb list}] -- the escape hatch for anything the
#   named fields cannot express.

def _spec_part(name, parent, p, mats):
    kind = p.get("kind", "sphere")
    loc = tuple(p.get("loc", (0, 0, 0)))
    rot = tuple(math.radians(d) for d in p.get("rot", (0, 0, 0)))
    mk = p.get("mat", "body")
    mat = mats[mk] if isinstance(mk, str) else _mat(name + "P", tuple(mk))
    if kind == "sphere":
        return _sphere(name, parent, loc, tuple(p["radii"]), mat, rot)
    if kind == "cube":
        return _cube(name, parent, loc, tuple(p["size"]), mat, rot)
    if kind == "cone":
        return _cone(name, parent, loc, p["radius"], p["depth"], mat, rot)
    if kind == "cylinder":
        return _cyl(name, parent, loc, p["radius"], p["depth"], mat, rot)
    raise ValueError("unknown part kind %r" % (kind,))


def _generic_tail(name, body, spec, mats, rear_y, rear_z):
    """Tail segments behind the body; returns the animated tip hinge."""
    t = spec.get("tail") or {}
    kind = t.get("kind", "none")
    mats_body, pale = mats["body"], mats["pale"]
    if kind == "none":
        return None
    if kind == "short":
        _sphere(name + "Tail", body, (0, rear_y - 0.03, rear_z),
                (0.035, 0.05, 0.035), mats_body)
        return None
    if kind == "feathers":
        hinge = _hinge(name + "TailHinge", body, (0, rear_y, rear_z))
        for i, sx in enumerate((-1, 0, 1)):
            _sphere(name + "TailF%d" % i, hinge, (sx * 0.04, -0.07, 0.06),
                    (0.028, 0.035, 0.10), mats_body, rot=(0.7, 0, sx * 0.3))
        return hinge
    if kind == "curled":
        hinge = _hinge(name + "TailTipHinge", body, (0.10, 0.13, 0.025))
        for i, (tx, ty) in enumerate([(0.11, -0.13), (0.15, -0.07),
                                      (0.16, 0.0), (0.15, 0.07),
                                      (0.105, 0.12)]):
            _sphere(name + "Tail%d" % i, body, (tx, ty, 0.025),
                    (0.026, 0.045, 0.025), mats_body,
                    rot=(0, 0, math.atan2(ty, tx)))
        _sphere(name + "TailTip", hinge, (-0.01, 0.035, 0),
                (0.022, 0.038, 0.021), mats_body)
        return hinge
    # long / bushy: tapering (long) or swelling (bushy) segment chain.
    length = t.get("length_m", 0.35)
    thick = t.get("thickness_m", 0.045)
    segs = 5
    hinge = None
    for i in range(segs):
        f = i / float(segs - 1)
        y = rear_y - 0.02 - f * length
        z = rear_z + (0.05 * f + 0.025 * math.sin(f * 1.8)
                      if kind == "bushy" else -0.05 * f)
        r = thick * (0.55 + (0.9 * math.sin(math.pi * (0.25 + 0.6 * f))
                             if kind == "bushy" else (1.0 - 0.5 * f)))
        last = i == segs - 1
        mat = pale if (last and t.get("tip") == "pale") else mats_body
        if last:
            hinge = _hinge(name + "TailTipHinge", body, (0, y, z))
            _sphere(name + "TailTip", hinge, (0, -thick * 0.8, 0),
                    (r, r * 1.5, r), mat)
        else:
            _sphere(name + "Tail%d" % i, body, (0, y, z),
                    (r, max(r, length / segs * 0.62), r), mat)
    return hinge


def make_generic(spec, name=None, mat=None, scale=1.0, frames=240):
    """Build ANY critter from a plain-dict species spec (see SPECS)."""
    spec = copy.deepcopy(spec)
    name = name or spec.get("name") or spec.get("species") or "Critter"
    pal = spec.get("colours") or spec.get("colors") or {}
    mats = {
        "body": mat or _mat(name + "Body", tuple(pal.get("body", (0.5, 0.45, 0.4)))),
        "accent": _mat(name + "Accent", tuple(pal.get("accent", (0.3, 0.22, 0.16)))),
        "pale": _mat(name + "Pale", tuple(pal.get("pale", (0.78, 0.72, 0.64)))),
        "dark": _mat("Dark", (0.10, 0.09, 0.09)),
    }
    pose = spec.get("pose", "standing")
    if pose not in ("standing", "sitting", "perched", "squat"):
        raise ValueError("generic pose must be standing/sitting/perched/"
                         "squat, got %r" % (pose,))
    L = spec.get("body_length_m") or spec.get("height_m") or 0.4
    bspec = spec.get("body") or {}
    br = tuple(bspec.get("radii", (L * 0.26, L * 0.48, L * 0.30)))
    legs = spec.get("legs") or {}
    leg_len = legs.get("length_m", L * 0.32)
    root, body = _root_body(name, scale * spec.get("scale", 1.0))
    ear_hinges, tail_hinge, head = [], None, None

    if pose == "standing":
        bc = tuple(bspec.get("center", (0, 0, leg_len + br[2] * 0.75)))
        _sphere(name + "Body", body, bc, br, mats["body"])
        # Legs to the ground, feet flat.
        count = int(legs.get("count", 4))
        stance = legs.get("stance_m", br[0] * 1.15)
        lr = legs.get("radius_m", L * 0.045)
        # Optional leg/foot overrides (defaults = the plain cylinder leg
        # with a dark accent foot sized off lr, as before):
        #   taper_m   bottom (foot-end) radius; leg becomes a truncated
        #             cone, radius_m at the top, taper_m at the ground.
        #   foot_mat  material key ("body"|"accent"|"pale"|"dark").
        #   foot_radii explicit paw radii; centre z = radii[2], so the
        #             paw bottom sits at z=0 like the leg end.
        taper = legs.get("taper_m")
        foot_radii = legs.get("foot_radii")
        foot_mat = mats.get(legs.get("foot_mat", "accent"), mats["accent"])
        spots = []
        if count >= 4:
            spots = [(-1, 1), (1, 1), (-1, -1), (1, -1)]
        elif count == 2:
            spots = [(-1, 0), (1, 0)]
        for i, (sx, sy) in enumerate(spots):
            y = sy * br[1] * 0.55
            if taper is not None:
                _cone(name + "Leg%d" % i, body, (sx * stance, y, leg_len / 2),
                      taper, leg_len, mats["body"], radius2=lr)
            else:
                _cyl(name + "Leg%d" % i, body, (sx * stance, y, leg_len / 2),
                     lr, leg_len, mats["body"])
            fr = (tuple(foot_radii) if foot_radii is not None
                  else (lr * 1.3, lr * 1.9, lr * 0.55))
            _sphere(name + "Foot%d" % i, body,
                    (sx * stance, y + 0.02, fr[2]), fr, foot_mat)
        head_at = (0, bc[1] + br[1] * 0.85, bc[2] + br[2] * 0.45)
        tail_hinge = _generic_tail(name, body, spec, mats,
                                   bc[1] - br[1], bc[2] + br[2] * 0.2)
    elif pose == "sitting":
        _sphere(name + "Haunch", body, (0, -L * 0.04, L * 0.20),
                (br[0] * 1.15, br[1] * 0.8, br[2] * 0.85), mats["body"])
        _sphere(name + "Chest", body, (0, L * 0.02, L * 0.42),
                (br[0] * 0.85, br[1] * 0.6, br[2] * 1.1), mats["body"])
        for i, sx in enumerate((-1, 1)):
            _cyl(name + "LegF%d" % i, body, (sx * L * 0.14, L * 0.16, L * 0.16),
                 L * 0.06, L * 0.32, mats["body"])
            _sphere(name + "Foot%d" % i, body, (sx * L * 0.14, L * 0.19, L * 0.05),
                    (L * 0.08, L * 0.12, L * 0.05), mats["body"])
        head_at = (0, L * 0.05, L * 0.68)
        tail_hinge = _generic_tail(name, body, spec, mats, 0, L * 0.15)
    elif pose == "perched":
        bc = tuple(bspec.get("center", (0, 0, br[2] + 0.02)))
        _sphere(name + "Body", body, bc, br, mats["body"])
        if spec.get("wings"):
            for i, sx in enumerate((-1, 1)):
                _sphere(name + "Wing%d" % i, body,
                        (sx * (br[0] * 0.92), -0.01, bc[2] + 0.01),
                        (br[0] * 0.32, br[1] * 0.8, br[2] * 0.75),
                        mats["accent"], rot=(0, 0, sx * 0.12))
        for i, sx in enumerate((-1, 1)):  # feet flat at the base, grounded
            _sphere(name + "Foot%d" % i, body, (sx * br[0] * 0.4, br[1] * 0.35, 0.015),
                    (br[0] * 0.32, br[1] * 0.4, 0.015), mats["accent"])
        head_at = (0, br[1] * 0.3, bc[2] + br[2] * 0.75)
        tail_hinge = _generic_tail(name, body, spec, mats,
                                   bc[1] - br[1] * 0.8, bc[2] - br[2] * 0.55)
    else:  # squat: wide, low, no neck (frog plan)
        bc = tuple(bspec.get("center", (0, 0, br[2] * 0.9)))
        _sphere(name + "Body", body, bc, br, mats["body"])
        if legs.get("folded_back"):
            for i, sx in enumerate((-1, 1)):
                _sphere(name + "FoldLeg%d" % i, body,
                        (sx * (br[0] * 0.98), -br[1] * 0.1, br[2] * 0.85),
                        (br[0] * 0.34, br[1] * 0.95, br[2] * 0.8),
                        mats["body"], rot=(0, 0, -sx * 0.45))
        for i, sx in enumerate((-1, 1)):
            _cyl(name + "LegF%d" % i, body,
                 (sx * br[0] * 0.55, br[1] * 0.75, br[2] * 0.45),
                 L * 0.07, br[2] * 0.9, mats["body"], rot=(0.35, 0, 0))
            _sphere(name + "Foot%d" % i, body,
                    (sx * br[0] * 0.6, br[1] * 0.9, 0.012),
                    (br[0] * 0.3, br[1] * 0.35, 0.012), mats["body"])
        head_at = (0, br[1] * 0.6, bc[2] + br[2] * 0.55)

    # Head hinge (idle motion and pose pivots here), then attachments.
    hspec = spec.get("head") or {}
    hr = tuple(hspec.get("radii", (L * 0.17, L * 0.19, L * 0.17)))
    head = _hinge(name + "HeadHinge", body, tuple(head_at))
    _sphere(name + "Head", head, (0, 0.01, 0.01), hr, mats["body"])
    snout = hspec.get("snout") or {}
    skind = snout.get("kind", "none")
    slen = snout.get("length_m", L * 0.18)
    srad = snout.get("radius_m", hr[0] * 0.55)
    smat = mats["accent"] if skind == "beak" else mats["body"]
    if skind in ("pointed", "long", "beak"):
        _cone(name + "Snout", head, (0, hr[1] + slen * 0.32, -hr[2] * 0.1),
              srad, slen, smat, rot=(math.radians(-90), 0, 0))
    elif skind == "round":
        _sphere(name + "Snout", head, (0, hr[1] * 0.85, -hr[2] * 0.15),
                (srad, slen * 0.45, srad * 0.8), mats["pale"])
    espec = hspec.get("eyes") or {}
    er = espec.get("radius_m", 0.012)
    emat = mats["accent"] if espec.get("mat") == "accent" else mats["dark"]
    estyle = espec.get("style", "side")
    for i, sx in enumerate((-1, 1)):
        if estyle == "front":
            eloc = (sx * hr[0] * 0.42, hr[1] * 0.82, hr[2] * 0.25)
        elif estyle == "top":
            eloc = (sx * hr[0] * 0.55, hr[1] * 0.25, hr[2] + er * 0.55)
        else:
            eloc = (sx * hr[0] * 0.92, hr[1] * 0.35, hr[2] * 0.3)
        _sphere(name + "Eye%d" % i, head, eloc, (er, er, er), emat)
        if estyle == "top":  # eye bump carrying the eye (frog read)
            _sphere(name + "EyeBump%d" % i, head,
                    (eloc[0], eloc[1] - 0.005, eloc[2] - er * 0.7),
                    (er * 1.25, er * 1.25, er * 1.1), mats["body"])
    aspec = hspec.get("ears") or {}
    akind = aspec.get("kind", "none")
    alen = aspec.get("length_m", L * 0.22)
    atilt = math.radians(aspec.get("tilt_deg", 15))
    if akind != "none":
        for i, sx in enumerate((-1, 1)):
            hinge = _hinge(name + "EarHinge%d" % i, head,
                           (sx * hr[0] * 0.55, -hr[1] * 0.1, hr[2] * 0.8))
            ear_hinges.append((hinge, sx))
            if akind == "long":
                _sphere(name + "Ear%d" % i, hinge, (0, 0, alen * 0.45),
                        (alen * 0.13, alen * 0.17, alen * 0.5), mats["body"],
                        rot=(0, 0, -sx * atilt))
            elif akind == "round":
                _sphere(name + "Ear%d" % i, hinge, (sx * alen * 0.3, 0, alen * 0.3),
                        (alen * 0.45, alen * 0.3, alen * 0.45), mats["body"])
            else:  # pointed / tufts / horns: cone, tip up and out
                _cone(name + "Ear%d" % i, hinge, (0, 0, alen * 0.42),
                      alen * 0.34, alen * 0.85, mats["body"],
                      rot=(math.radians(aspec.get("back_deg", 0)),
                           sx * atilt, 0))
    for p in spec.get("parts") or []:
        parent = head if p.get("parent") == "head" else body
        _spec_part(name + "Extra_" + str(p.get("name", "Part")), parent, p, mats)
    # Idle from the spec: one part, one axis, a few degrees, exact loop.
    idle = spec.get("idle") or {}
    part = idle.get("part", "head")
    target = {"head": head, "tail": tail_hinge,
              "tail_tip": tail_hinge}.get(part)
    if part == "ears" and ear_hinges:
        for hinge, sx in ear_hinges:
            _idle(hinge, idle.get("axis", "x"),
                  idle.get("degrees", 5), frames,
                  cycles=idle.get("cycles", 6))
    elif target is not None:
        _idle(target, idle.get("axis", "x"), idle.get("degrees", 5),
              frames, cycles=idle.get("cycles", 6))
    return _ground(root, body)


# ------------------------------------------------------------- species specs
# Worked specs for make_generic -- a new species is a new entry like
# these, with NO new builder code. Frog/owl/fox have no dedicated
# builder functions; they are built purely from these dicts.
SPECS = {
    "frog": {
        "species": "frog", "pose": "squat", "body_length_m": 0.20,
        "body": {"radii": (0.105, 0.09, 0.05)},
        "head": {"radii": (0.085, 0.06, 0.04),
                 "snout": {"kind": "round", "length_m": 0.05, "radius_m": 0.055},
                 "ears": {"kind": "none"},
                 "eyes": {"style": "top", "radius_m": 0.028}},
        "tail": {"kind": "none"},
        "legs": {"folded_back": True},
        "parts": [
            # Darker folded thighs outside the body silhouette (the read
            # alongside the eyes on top); bodies stay honest-size.
            {"kind": "sphere", "name": "ThighL", "loc": (-0.108, -0.035, 0.042),
             "radii": (0.036, 0.082, 0.040), "rot": (0, 0, 28),
             "mat": "accent"},
            {"kind": "sphere", "name": "ThighR", "loc": (0.108, -0.035, 0.042),
             "radii": (0.036, 0.082, 0.040), "rot": (0, 0, -28),
             "mat": "accent"},
        ],
        "colours": {"body": (0.35, 0.48, 0.25), "accent": (0.2, 0.3, 0.16),
                    "pale": (0.72, 0.78, 0.58)},
        "gesture": "wide squat stillness at the pond edge, big eyes on top",
        "idle": {"part": "head", "axis": "x", "degrees": 3, "cycles": 3},
    },
    "owl": {
        "species": "owl", "pose": "perched", "height_m": 0.38,
        "body": {"radii": (0.105, 0.095, 0.12)},
        "head": {"radii": (0.10, 0.09, 0.09),
                 "snout": {"kind": "beak", "length_m": 0.035, "radius_m": 0.016},
                 "ears": {"kind": "tufts", "length_m": 0.055, "tilt_deg": 28,
                          "back_deg": -12},
                 "eyes": {"style": "front", "radius_m": 0.023, "mat": "accent"}},
        "tail": {"kind": "short"},
        "wings": True,
        "colours": {"body": (0.42, 0.32, 0.22), "accent": (0.85, 0.62, 0.18),
                    "pale": (0.74, 0.66, 0.54)},
        "gesture": "round body, big head with ear tufts, perched still",
        "idle": {"part": "head", "axis": "z", "degrees": 7, "cycles": 3},
        "parts": [
            {"kind": "sphere", "name": "Face", "loc": (0, 0.04, 0.01),
             "radii": (0.078, 0.04, 0.072), "parent": "head", "mat": "pale"},
        ],
    },
    "fox": {
        # Elongated horizontal torso (0.62 m) on thin tapered legs set
        # UNDER the body corners (stance 0.075 m < torso half-width
        # 0.115 m): leg radius 0.024 m at the top tapering to 0.018 m at
        # the foot over 0.22 m, torso centre lowered to z=0.27 m so the
        # belly sits 0.15 m off the ground (shoulder ~0.39 m, ear tips
        # ~0.48 m). Hind tops are buried in enlarged haunch ellipsoids at
        # the rump corners, so the back leg reads thigh-then-shin, not a
        # post; feet are small flat body-coloured paws (see legs below).
        # Head low at the front with a pointed snout, dark nose and tall
        # pointed ears, bushy tail swelling to ~0.20 m across with a pale
        # tip, carried slightly up. Total nose-to-tail-tip ~1.20 m.
        "species": "fox", "pose": "standing", "body_length_m": 0.70,
        "body": {"radii": (0.115, 0.31, 0.12), "center": (0, 0, 0.27)},
        "head": {"radii": (0.07, 0.085, 0.065),
                 "snout": {"kind": "pointed", "length_m": 0.15, "radius_m": 0.038},
                 "ears": {"kind": "pointed", "length_m": 0.13, "tilt_deg": 16},
                 "eyes": {"style": "side", "radius_m": 0.014}},
        "tail": {"kind": "bushy", "length_m": 0.24, "thickness_m": 0.07,
                 "tip": "pale"},
        "legs": {"count": 4, "length_m": 0.22, "stance_m": 0.075,
                 "radius_m": 0.024, "taper_m": 0.018,
                 "foot_mat": "body", "foot_radii": (0.024, 0.042, 0.011)},
        "colours": {"body": (0.62, 0.34, 0.16), "accent": (0.25, 0.18, 0.13),
                    "pale": (0.82, 0.74, 0.64)},
        "gesture": "alert stance, pointed ears up, long bushy tail trailing",
        "idle": {"part": "tail_tip", "axis": "z", "degrees": 5, "cycles": 4},
        "parts": [
            {"kind": "sphere", "name": "Chest", "loc": (0, 0.22, 0.23),
             "radii": (0.07, 0.08, 0.10), "mat": "pale"},
            {"kind": "sphere", "name": "HipFL", "loc": (-0.075, 0.17, 0.24),
             "radii": (0.05, 0.065, 0.08), "mat": "body"},
            {"kind": "sphere", "name": "HipFR", "loc": (0.075, 0.17, 0.24),
             "radii": (0.05, 0.065, 0.08), "mat": "body"},
            # Haunches: enlarged thigh masses at the rump corners (span
            # z 0.105-0.295 m, out to x=+-0.135 m); the thin tapered hind
            # leg (x=+-0.075 m) emerges from under them.
            {"kind": "sphere", "name": "HipHL", "loc": (-0.08, -0.18, 0.20),
             "radii": (0.055, 0.09, 0.095), "mat": "body"},
            {"kind": "sphere", "name": "HipHR", "loc": (0.08, -0.18, 0.20),
             "radii": (0.055, 0.09, 0.095), "mat": "body"},
            {"kind": "sphere", "name": "Nose", "loc": (0, 0.205, -0.008),
             "radii": (0.017, 0.02, 0.015), "parent": "head", "mat": "accent"},
        ],
    },
}


# ------------------------------------------------------------- group placement
_BUILDERS = {"rabbit": make_rabbit, "cat": make_cat, "chicken": make_chicken}
_ALIASES = {"bunny": "rabbit", "hen": "chicken", "owl": "owl",
            "frog": "frog", "fox": "fox", "toad": "frog"}
_DEFAULT_POSE = {"rabbit": "listening", "cat": "sitting",
                 "chicken": "standing"}


def add_ground_group(specs, frames=240, seed=7):
    """Place a group of ground critters at the edges of the scene.

    Each spec: {"kind": ..., "pose": ..., "at": (x, y), "name": ...,
    "scale": ...}. Kinds rabbit/cat/chicken use their dedicated
    builders; any other kind is looked up in SPECS and built with
    make_generic (or pass a full "spec" dict for a brand-new species).
    Every critter's base sits at z=0 exactly with a varied natural
    heading. Returns the list of root objects.
    """
    rng = random.Random(seed)
    roots = []
    for i, entry in enumerate(specs):
        kind = str(entry.get("kind", "")).lower()
        kind = _ALIASES.get(kind, kind)
        at = entry.get("at", (0.0, 0.0))
        cname = entry.get("name") or ("%s%d" % (kind or "critter", i))
        cscale = entry.get("scale", 1.0)
        if kind in _BUILDERS:
            root = _BUILDERS[kind](cname, scale=cscale,
                                   pose=entry.get("pose",
                                                  _DEFAULT_POSE[kind]),
                                   frames=frames)
        elif kind in SPECS:
            spec = copy.deepcopy(SPECS[kind])
            if "pose" in entry:
                spec["pose"] = entry["pose"]
            if "idle" in entry:
                spec["idle"] = entry["idle"]
            root = make_generic(spec, name=cname, scale=cscale,
                                frames=frames)
        elif entry.get("spec"):
            root = make_generic(entry["spec"], name=cname, scale=cscale,
                                frames=frames)
        else:
            raise ValueError("unknown critter kind %r (known: %s, or pass "
                             "a 'spec' dict for make_generic)"
                             % (kind, sorted(_BUILDERS) + sorted(SPECS)))
        root.location = (float(at[0]), float(at[1]), 0.0)
        root.rotation_euler = (0, 0, rng.uniform(0, 2.0 * math.pi))
        roots.append(root)
    if frames and int(frames) >= 2:
        bpy.context.scene.frame_start = 1
        bpy.context.scene.frame_end = int(frames)
    return roots




