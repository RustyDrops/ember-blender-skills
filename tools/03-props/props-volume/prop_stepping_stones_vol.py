# prop_stepping_stones.py - "a short path of flat stepping stones"
# Footprint: five stones, centres spanning 2.56 m along X (path length
# ~2.6 m with stone radii), gentle S-curve in Y. Origin at the middle stone.
# Each stone ~0.07 m thick, top at z=0.05, sunk 0.02 into the ground (z=0).
# Radii 0.28-0.31 m (spec range 0.28-0.40), x-scaled ellipse 0.82 in Y, yawed.
# Neighbour centre distance 0.64 m > max neighbour radius sum 0.59*1.03=0.61,
# so no two stones overlap; small gaps remain between neighbours.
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



# Stone, same family as the birdbath stone: cloudy noise, dark recess grey
# to pale worn grey, chunky bump, all from the one noise signal.
# Per-stone tone variation: each stone gets its own ramp stops (shifted
# darker/paler/warmer) and its own noise rotation/scale, so no two match.
def make_stone(name, stops, mapping_scale, rot):
    mat = _mat(name)
    p = _princ(mat)
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = mapping_scale
    mp.inputs["Rotation"].default_value = rot
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = 2.0
    if "Detail" in ns.inputs:
        ns.inputs["Detail"].default_value = 6.0
    if "Roughness" in ns.inputs:
        ns.inputs["Roughness"].default_value = 0.72
    _link(nt, tc.outputs["Object"], mp.inputs["Vector"])
    _link(nt, mp.outputs["Vector"], ns.inputs["Vector"])
    col = _ramp(mat, stops, ns.outputs["Fac"])
    _link(nt, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.78, 0.78, 0.78)), (1.0, (0.94, 0.94, 0.94))],
                  ns.outputs["Fac"])
    _link(nt, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, ns.outputs["Fac"], 0.50, 0.020)
    # Volume: displacement from the SAME noise Fac (recess side = LOW Fac, dark
    # recess grey at Fac 0; no inversion). Applied per-stone (each stone has
    # its own material/stops). Displacement is along surface normals only:
    # top rises at most +4.0 mm, sides move horizontally, and the bottom face
    # (original bottom z=-0.02, sunk in the ground) moves at most +5.0 mm
    # toward the surface -> z >= -0.015, so no stone lifts off z=0 and no rim
    # is pushed below ground oddly; bottoms keep their original z.
    _add_displacement(mat, ns.outputs["Fac"])
    return mat


STOPS = [
    # stone 0: plain mid grey (base family stops)
    [(0.00, (0.035, 0.035, 0.032)), (0.40, (0.130, 0.130, 0.118)),
     (0.72, (0.270, 0.262, 0.235)), (1.00, (0.410, 0.395, 0.350))],
    # stone 1: darker, cooler
    [(0.00, (0.026, 0.028, 0.030)), (0.40, (0.098, 0.104, 0.106)),
     (0.72, (0.205, 0.214, 0.212)), (1.00, (0.315, 0.328, 0.322))],
    # stone 2: paler, warmer (middle stone)
    [(0.00, (0.042, 0.038, 0.030)), (0.40, (0.152, 0.142, 0.120)),
     (0.72, (0.308, 0.292, 0.248)), (1.00, (0.460, 0.438, 0.375))],
    # stone 3: mid, faintly warm-green cast
    [(0.00, (0.032, 0.036, 0.028)), (0.40, (0.120, 0.132, 0.112)),
     (0.72, (0.252, 0.272, 0.224)), (1.00, (0.385, 0.410, 0.335))],
    # stone 4: darkest of the set
    [(0.00, (0.024, 0.024, 0.022)), (0.40, (0.088, 0.088, 0.080)),
     (0.72, (0.185, 0.182, 0.162)), (1.00, (0.290, 0.282, 0.248))],
]


# --- geometry ---------------------------------------------------------------
def irregular_disc(name, loc, radius, thickness, mat, yaw_deg, seed):
    """Flattened cylinder, side verts jittered radially by a deterministic
    sine wobble (max +3% radius) so the outline is irregular but the stone
    keeps its stated radius bound. Y-squash 0.82 applied as object scale."""
    bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=radius,
                                        depth=thickness, location=loc)
    o = bpy.context.active_object
    for v in o.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r > radius * 0.5:
            a = math.atan2(v.co.y, v.co.x)
            f = 1.0 + 0.045 * math.sin(seed + a * 3.0) \
                    + 0.035 * math.sin(seed * 1.7 + a * 5.0 + 1.3)
            f = max(0.93, min(1.03, f))
            v.co.x *= f
            v.co.y *= f
    o.data.update()
    o.scale = (1.0, 0.82, 1.0)
    o.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    o.name = "Vol_" + name
    o.data.name = o.name + "_mesh"
    o.data.materials.append(mat)
    for poly in o.data.polygons:
        poly.use_smooth = True
    return o


# --- the prop ---------------------------------------------------------------
# Parts (each stone sunk 0.02 into z=0; stones touch only the ground):
#  stepping_stone_0 - west end,  centre (-1.28, -0.22), radius 0.29
#  stepping_stone_1 -           centre (-0.64, -0.17), radius 0.28
#  stepping_stone_2 - middle,   centre ( 0.00,  0.00), radius 0.31 (origin)
#  stepping_stone_3 -           centre (+0.64, +0.17), radius 0.28
#  stepping_stone_4 - east end, centre (+1.28, +0.22), radius 0.30
# Centres follow y = 0.22*sin(1.35*x) at the five stations (rounded above);
# neighbour centre distance >= 0.64 > radius sums, so
# stones never overlap and small gaps sit between neighbours.
# Thickness 0.07, centre z = 0.015: top 0.05, bottom -0.02 (in the ground).
def build_prop():
    _cleanup_vol()
    centres = [(-1.28, -0.22), (-0.64, -0.17), (0.0, 0.0), (0.64, 0.17),
               (1.28, 0.22)]
    radii = [0.29, 0.28, 0.31, 0.28, 0.30]
    yaws = [14.0, -22.0, 8.0, 31.0, -12.0]
    for i in range(5):
        mat = make_stone("WishingWell_SteppingStone_%d" % i, STOPS[i],
                         (3.2, 3.2, 3.2),
                         (0.0, 0.0, 0.6 * i + 0.2 * i * i))
        x, y = centres[i]
        _add_simple_subdiv(irregular_disc("stepping_stone_%d" % i, (x, y, 0.015), radii[i], 0.07,
                       mat, yaws[i], seed=1.7 * i + 0.9))
    return None
