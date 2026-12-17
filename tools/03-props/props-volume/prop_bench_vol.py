# prop_bench.py - "rustic wooden garden bench"
# Size: 0.87 m tall (top of top back plank), 1.50 m long (X), seat at 0.45 m.
# Front faces +Y. Ground z=0 (leg bottoms sunk 0.01).
# Contract: Ann execs this file on a pre-lit stage, then calls build_prop().
# Do NOT call read_factory_settings, do NOT render, do NOT touch lights/camera.
# VOLUME version: identical geometry/parts/materials design to the original,
# plus true Cycles displacement (Scale 0.009, Midlevel 0.56 -> raised +4.0 mm,
# recess -5.0 mm, 9 mm total) on the hero surfaces only, carried by a SIMPLE
# Subdivision level 2 (not applied) on those meshes. Object/material names are
# Vol_-prefixed so both versions can build in one scene; build_prop() cleans
# up its own Vol_ objects first (idempotent). See DONE.txt for this round.
import bpy
import math


def _link(nt, a, b):
    nt.links.new(a, b)


def _mat(name):
    m = bpy.data.materials.new("Vol_" + name)
    m.use_nodes = True
    return m


def _princ(mat):
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    return None


def _signal(mat, mapping_scale, rot=(0.0, 0.0, 0.0), noise_scale=1.0, detail=5.0):
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = mapping_scale
    mp.inputs["Rotation"].default_value = rot
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    if "Detail" in ns.inputs:
        ns.inputs["Detail"].default_value = detail
    if "Roughness" in ns.inputs:
        ns.inputs["Roughness"].default_value = 0.72
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    _link(nt, mp.outputs["Vector"], ns.inputs["Vector"])
    return ns


def _ramp(mat, stops, src_socket):
    nt = mat.node_tree
    r = nt.nodes.new("ShaderNodeValToRGB")
    cr = r.color_ramp
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = (stops[0][1][0], stops[0][1][1], stops[0][1][2], 1.0)
    cr.elements[1].position = stops[-1][0]
    cr.elements[1].color = (stops[-1][1][0], stops[-1][1][1], stops[-1][1][2], 1.0)
    for p, c in stops[1:-1]:
        e = cr.elements.new(p)
        e.color = (c[0], c[1], c[2], 1.0)
    _link(nt, src_socket, r.inputs["Fac"])
    return r


def _bump(mat, src_socket, strength, distance):
    nt = mat.node_tree
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = strength
    b.inputs["Distance"].default_value = distance
    _link(nt, src_socket, b.inputs["Height"])
    _link(nt, b.outputs["Normal"], _princ(mat).inputs["Normal"])
    return b


# --- volume (true displacement) helpers, following the wishing-well final form ---
def _enable_true_displacement(mat):
    """Ask Cycles for true (geometric) displacement on this material, defensively.

    Blender renamed this setting across versions, so pick the best identifier this
    build actually offers (introspected from bl_rna, never assumed): prefer the
    displacement-only value ("TRUE" in older builds), fall back to any
    displacement-only spelling, then to bump-and-displacement (which also evaluates
    displacement in Cycles). Also request the Cycles EXPERIMENTAL feature set,
    without which true displacement is silently ignored at render time. Every step
    is guarded: a missing/renamed setting leaves the material bump-only, no crash.
    """
    try:
        prop = mat.bl_rna.properties.get("displacement_method")
    except Exception:
        prop = None
    if prop is not None:
        try:
            ids = [item.identifier for item in prop.enum_items]
        except Exception:
            ids = []
        for cand in ("TRUE", "DISPLACE_ONLY", "DISPLACEMENT_ONLY", "DISPLACE",
                     "DISPLACEMENT", "DISPLACE_BUMP", "BUMP_AND_DISPLACE",
                     "BUMP_AND_DISPLACEMENT"):
            if cand in ids:
                try:
                    mat.displacement_method = cand
                except Exception:
                    pass
                break
    try:
        scene = bpy.context.scene
        cycles = getattr(scene, "cycles", None) if scene is not None else None
        if cycles is not None and hasattr(cycles, "bl_rna"):
            prop = cycles.bl_rna.properties.get("feature_set")
            if prop is not None:
                ids = [item.identifier for item in prop.enum_items]
                if "EXPERIMENTAL" in ids:
                    cycles.feature_set = "EXPERIMENTAL"
    except Exception:
        pass


def _add_displacement(mat, src_socket, scale=0.009, midlevel=0.56, invert=False):
    """True Cycles displacement from the SAME signal that drives colour/bump.

    Displacement = Scale * (Height - Midlevel). Direction is verified by
    construction at each call site: src_socket's recess side (dark grain lows /
    mortar / dark patches in that material's ramp) must be its LOW value so
    recesses sink and the raised surface stands proud. Only pass invert=True
    (Math SUBTRACT 1.0 - x, the wishing well's round-3 fix) if the recess side
    were the signal's high value. With Scale 0.009 / Midlevel 0.56:
    Height 1.0 -> +4.0 mm, Height 0.0 -> -5.0 mm (9 mm total relief).
    Bump is unchanged and keeps its own Height wiring in the caller.
    """
    nt = mat.node_tree
    sock = src_socket
    if invert:
        inv = nt.nodes.new("ShaderNodeMath")
        inv.operation = "SUBTRACT"
        inv.inputs[0].default_value = 1.0
        _link(nt, src_socket, inv.inputs[1])
        sock = inv.outputs["Value"]
    disp = nt.nodes.new("ShaderNodeDisplacement")
    disp.inputs["Scale"].default_value = scale
    disp.inputs["Midlevel"].default_value = midlevel
    _link(nt, sock, disp.inputs["Height"])
    out_node = None
    for n in nt.nodes:
        if n.type == "OUTPUT_MATERIAL":
            out_node = n
            break
    if out_node is None:
        out_node = nt.nodes.new("ShaderNodeOutputMaterial")
        _link(nt, _princ(mat).outputs["BSDF"], out_node.inputs["Surface"])
    _link(nt, disp.outputs["Displacement"], out_node.inputs["Displacement"])
    _enable_true_displacement(mat)
    return disp


def _add_simple_subdiv(obj, level=2):
    """SIMPLE Subdivision at a fixed level (not applied): splits faces without
    smoothing/shrinking, so silhouettes and proportions are preserved exactly
    while giving material displacement vertices to work with. Add only to the
    hero meshes that carry displacement in this volume version."""
    mod = obj.modifiers.new(name="SubdivSimple", type="SUBSURF")
    try:
        mod.subdivision_type = "SIMPLE"
    except Exception:
        pass
    mod.levels = level
    mod.render_levels = level
    return mod


def _cleanup_vol():
    """Idempotency for THIS volume version only: remove previous Vol_-prefixed
    objects/materials/meshes so build_prop() can be re-run, and so these objects
    never collide with the original (non-Vol_) prop built in the same scene."""
    for ob in list(bpy.data.objects):
        if ob.name.startswith("Vol_"):
            bpy.data.objects.remove(ob, do_unlink=True)
    for me in list(bpy.data.meshes):
        if me.name.startswith("Vol_"):
            bpy.data.meshes.remove(me)
    for mt in list(bpy.data.materials):
        if mt.name.startswith("Vol_"):
            bpy.data.materials.remove(mt)



# Weathered oak, same family as on the lantern post and signpost: stretched
# noise grain, dark grey-brown lows, paler grey-brown worn highs.
# Slight per-batch rotation so planks do not all grain identically.
# Colour + roughness + bump from the same noise signal.
def make_wood(name, grain_rot):
    mat = _mat(name)
    p = _princ(mat)
    ns = _signal(mat, (1.6, 7.0, 1.6), rot=grain_rot, noise_scale=1.4, detail=6.0)
    col = _ramp(mat, [
        (0.00, (0.030, 0.020, 0.012)),
        (0.35, (0.105, 0.070, 0.042)),
        (0.68, (0.210, 0.145, 0.090)),
        (1.00, (0.320, 0.255, 0.175)),
    ], ns.outputs["Fac"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.86, 0.86, 0.86)), (1.0, (0.96, 0.96, 0.96))],
                  ns.outputs["Fac"])
    _link(mat.node_tree, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, ns.outputs["Fac"], 0.30, 0.015)
    # Volume: displacement from the SAME noise Fac (recess side = LOW Fac, dark
    # grain lows at Fac 0; no inversion). Covers both wood batches made here
    # (side-frame wood and plank wood); realised on every bench part (below).
    _add_displacement(mat, ns.outputs["Fac"])
    return mat


# --- geometry helpers -------------------------------------------------------
def _finish(obj, name, mat, bevel=0.006):
    obj.name = name if name.startswith("Vol_") else "Vol_" + name
    try:
        obj.data.name = obj.name + "_mesh"
    except Exception:
        pass
    if mat is not None:
        obj.data.materials.append(mat)
    if bevel > 0.0:
        mod = obj.modifiers.new("edge_soften", "BEVEL")
        mod.width = bevel
        mod.segments = 2
    return obj


def box(name, loc, dims, mat, rot=(0.0, 0.0, 0.0), bevel=0.006):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.scale = (dims[0], dims[1], dims[2])
    try:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    except Exception:
        pass
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, bevel=bevel)


# --- the prop ---------------------------------------------------------------
# Parts (each touches its neighbours; joins overlap, nothing hovers):
#  front_leg / rear_leg (x2 sides) - ground to seat height, tops in seat planks
#  side_stretcher (x2)   - ends embedded in front+rear legs of its side frame
#  arm_post (x2)         - bottom in front_leg top, top in armrest
#  armrest (x2)          - front nose past front leg, rear end in rear support
#  rear_support (x2)     - one reclined (10deg) post per side: bottom sunk at
#                          ground overlapping rear_leg, passes seat back edge,
#                          carries armrest rear end and both back planks
#  seat_plank x4         - lengthwise, small gaps, bottoms overlapping leg
#                          tops; each touches BOTH side frames at x=+/-0.60
#  back_plank x2         - lengthwise, reclined with rear supports, backs
#                          embedded 0.015 into support front faces; each
#                          touches BOTH rear supports at x=+/-0.60
#  front_stretcher       - ends embedded in both front legs
def build_prop():
    _cleanup_vol()
    wood_a = make_wood("WishingWell_WeatheredOak", (0.0, 0.0, 0.3))
    wood_b = make_wood("WishingWell_WeatheredOakPlank", (0.0, 0.5, 1.1))

    for side, sx in (("left", -0.60), ("right", 0.60)):
        _add_simple_subdiv(box(side + "_front_leg", (sx, 0.20, 0.22), (0.07, 0.09, 0.46), wood_a,
            bevel=0.007))
        _add_simple_subdiv(box(side + "_rear_leg", (sx, -0.20, 0.22), (0.07, 0.09, 0.46), wood_a,
            bevel=0.007))
        _add_simple_subdiv(box(side + "_side_stretcher", (sx, 0.0, 0.16), (0.05, 0.42, 0.07), wood_a,
            bevel=0.005))
        _add_simple_subdiv(box(side + "_arm_post", (sx, 0.20, 0.54), (0.06, 0.07, 0.20), wood_a,
            bevel=0.006))
        _add_simple_subdiv(box(side + "_armrest", (sx, 0.0, 0.63), (0.075, 0.60, 0.045), wood_a,
            bevel=0.007))
        # reclined rear support: bottom end sunk at (y~-0.20, z~0), top z=0.853
        _add_simple_subdiv(box(side + "_rear_support", (sx, -0.276, 0.42), (0.07, 0.08, 0.88),
            wood_a, rot=(10.0, 0.0, 0.0), bevel=0.007))

    _add_simple_subdiv(box("front_stretcher", (0.0, 0.20, 0.18), (1.20, 0.05, 0.07), wood_a,
        bevel=0.005))

    # seat: 4 planks, 0.015 gaps, top z = 0.4525, spanning both side frames
    for i, y in enumerate((0.21, 0.09, -0.03, -0.15)):
        _add_simple_subdiv(box("seat_plank_%d" % i, (0.0, y, 0.435), (1.50, 0.105, 0.035), wood_b,
            bevel=0.006))

    # back: 2 planks reclined 10deg, backs embedded in rear-support front faces
    _add_simple_subdiv(box("back_plank_lower", (0.0, -0.273, 0.634), (1.50, 0.13, 0.03), wood_b,
        rot=(10.0, 0.0, 0.0), bevel=0.006))
    _add_simple_subdiv(box("back_plank_upper", (0.0, -0.302, 0.796), (1.50, 0.13, 0.03), wood_b,
        rot=(10.0, 0.0, 0.0), bevel=0.006))
    return None
