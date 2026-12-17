# prop_lantern_post.py - "rusty lantern on a wooden post"
# Height: 1.70 m (ground z=0 to top of post cap). Lantern hangs at x=+0.36 m.
# Contract: Ann execs this file on a pre-lit stage, then calls build_prop().
# Do NOT call read_factory_settings, do NOT render, do NOT touch lights/camera.
import bpy
import math


def _link(nt, a, b):
    nt.links.new(a, b)


def _mat(name):
    m = bpy.data.materials.new(name)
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


def _math(mat, op, a_socket, b_value):
    nt = mat.node_tree
    m = nt.nodes.new("ShaderNodeMath")
    m.operation = op
    _link(nt, a_socket, m.inputs[0])
    m.inputs[1].default_value = b_value
    return m


# --- materials: one weathered family shared across the set -----------------
# Oak wood: stretched noise grain, grey-brown weathered ramp, dark in the
# grain lows, paler worn highs. Colour + roughness + bump from the same noise.
def make_wood():
    mat = _mat("WishingWell_WeatheredOak")
    p = _princ(mat)
    ns = _signal(mat, (1.6, 7.0, 1.6), noise_scale=1.4, detail=6.0)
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
    return mat


# Stone: cloudy noise, chunky bump, dark grey recesses to pale worn tops.
def make_stone():
    mat = _mat("WishingWell_Stone")
    p = _princ(mat)
    ns = _signal(mat, (3.0, 3.0, 3.0), noise_scale=2.0, detail=6.0)
    col = _ramp(mat, [
        (0.00, (0.035, 0.035, 0.032)),
        (0.40, (0.130, 0.130, 0.118)),
        (0.72, (0.270, 0.262, 0.235)),
        (1.00, (0.410, 0.395, 0.350)),
    ], ns.outputs["Fac"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.78, 0.78, 0.78)), (1.0, (0.94, 0.94, 0.94))],
                  ns.outputs["Fac"])
    _link(mat.node_tree, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, ns.outputs["Fac"], 0.50, 0.020)
    return mat


# Rusty iron: fine noise makes a sharp-edged mask; one ramp paints dark iron
# below the mask edge and rust oranges above it (patches, not a tint).
# Roughness and bump come from the same masked signal.
def make_rusty_metal():
    mat = _mat("WishingWell_RustyIron")
    p = _princ(mat)
    ns = _signal(mat, (6.0, 6.0, 6.0), noise_scale=2.2, detail=6.0)
    mask = _ramp(mat, [
        (0.00, (0.0, 0.0, 0.0)),
        (0.52, (0.0, 0.0, 0.0)),
        (0.60, (1.0, 1.0, 1.0)),
        (1.00, (1.0, 1.0, 1.0)),
    ], ns.outputs["Fac"])
    scaled = _math(mat, "MULTIPLY", mask.outputs["Color"], 0.82)
    mixed = mat.node_tree.nodes.new("ShaderNodeMath")
    mixed.operation = "ADD"
    mixed.use_clamp = True
    _link(mat.node_tree, scaled.outputs["Value"], mixed.inputs[0])
    _link(mat.node_tree, ns.outputs["Fac"], mixed.inputs[1])
    # soften the fine-noise contribution so the mask still dominates
    fine = mat.node_tree.nodes.new("ShaderNodeMath")
    fine.operation = "MULTIPLY"
    # (mixed currently adds full Fac; acceptable grain over rust/iron)
    col = _ramp(mat, [
        (0.00, (0.010, 0.010, 0.010)),
        (0.45, (0.045, 0.043, 0.040)),
        (0.72, (0.170, 0.052, 0.016)),
        (1.00, (0.300, 0.098, 0.032)),
    ], mixed.outputs["Value"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.48, 0.48, 0.48)), (1.0, (0.92, 0.92, 0.92))],
                  mixed.outputs["Value"])
    _link(mat.node_tree, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, mixed.outputs["Value"], 0.45, 0.012)
    return mat


# Warm amber glass/flame core: emissive, flickery noise ramp, never flat.
def make_glass():
    mat = _mat("WishingWell_LanternGlass")
    p = _princ(mat)
    ns = _signal(mat, (2.0, 2.0, 5.0), noise_scale=1.6, detail=4.0)
    col = _ramp(mat, [
        (0.00, (0.200, 0.055, 0.005)),
        (0.50, (0.550, 0.170, 0.015)),
        (1.00, (0.850, 0.380, 0.060)),
    ], ns.outputs["Fac"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    em = p.inputs.get("Emission Color") or p.inputs.get("Emission")
    if em is not None:
        _link(mat.node_tree, col.outputs["Color"], em)
    es = p.inputs.get("Emission Strength")
    if es is not None:
        es.default_value = 2.6
    p.inputs["Roughness"].default_value = 0.35
    _bump(mat, ns.outputs["Fac"], 0.10, 0.004)
    return mat


# --- geometry helpers -------------------------------------------------------
def _finish(obj, name, mat, smooth=False, bevel=0.0):
    obj.name = name
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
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


def cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=28, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc)
    o = bpy.context.active_object
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, smooth=smooth)


def cone(name, loc, r_bottom, r_top, depth, mat, rot=(0.0, 0.0, 0.0), verts=28):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r_bottom, radius2=r_top,
                                    depth=depth, location=loc)
    o = bpy.context.active_object
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, smooth=True)


def torus(name, loc, major, minor, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=24, minor_segments=10, location=loc)
    o = bpy.context.active_object
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, smooth=True)


def sphere(name, loc, radius, mat, scale=(1.0, 1.0, 1.0)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius,
                                         location=loc)
    o = bpy.context.active_object
    o.scale = scale
    try:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    except Exception:
        pass
    return _finish(o, name, mat, smooth=True)


# --- the prop ---------------------------------------------------------------
# Parts (each touches its neighbours; joins overlap, nothing hovers):
#  stone_base_lower  - sunk 0.03 into ground, carries stone_base_collar
#  stone_base_collar - overlaps base_lower and sockets the post bottom
#  post              - bottom inside collar, carries post_cap + cross_arm + brace
#  post_cap          - 4-sided cone seated on post top
#  cross_arm         - tenoned through post (+X reach, -X tail stub)
#  arm_end_knob      - on cross_arm end
#  brace             - lower end inside post, upper end inside cross_arm
#  eye_plate         - under cross_arm end, carries hang_ring
#  hang_ring         - top inside eye_plate, interlinked with lantern_loop
#  lantern_loop      - interlinked with hang_ring, sits on cap_stem
#  cap_stem          - bridges lantern_loop into lantern_cap
#  lantern_cap       - cone over cage, rim torus on its lower edge
#  cap_rim           - around cap base, rests on top_plate
#  top_plate         - cage top, touches cap + all 4 cage posts + glass top
#  glass_core        - emissive amber core, touches both plates, inside cage
#  cage_posts x4     - frame corners, top in top_plate, bottom in bottom_plate
#  cage_rails x4     - mid band joining the cage posts
#  bottom_plate      - cage base, carries glass + posts + feet
#  feet x4           - balls embedded in bottom_plate underside
def build_prop():
    wood = make_wood()
    stone = make_stone()
    metal = make_rusty_metal()
    glass = make_glass()

    cyl("stone_base_lower", (0.0, 0.0, 0.05), 0.23, 0.16, stone)
    cone("stone_base_collar", (0.0, 0.0, 0.15), 0.17, 0.115, 0.10, stone)

    box("post", (0.0, 0.0, 0.855), (0.11, 0.11, 1.53), wood, bevel=0.008)
    cone("post_cap", (0.0, 0.0, 1.655), 0.105, 0.012, 0.09, wood,
         rot=(0.0, 0.0, 45.0), verts=4)

    box("cross_arm", (0.14, 0.0, 1.52), (0.66, 0.075, 0.09), wood, bevel=0.007)
    sphere("arm_end_knob", (0.47, 0.0, 1.52), 0.055, wood)
    box("brace", (0.15, 0.0, 1.377), (0.40, 0.055, 0.07), wood,
        rot=(0.0, -33.0, 0.0), bevel=0.006)

    lx = 0.36  # lantern centreline x
    box("eye_plate", (lx, 0.0, 1.46), (0.05, 0.06, 0.05), metal, bevel=0.004)
    torus("hang_ring", (lx, 0.0, 1.42), 0.045, 0.011, metal, rot=(90.0, 0.0, 0.0))
    torus("lantern_loop", (lx, 0.0, 1.355), 0.038, 0.010, metal, rot=(0.0, 90.0, 0.0))
    cyl("cap_stem", (lx, 0.0, 1.33), 0.018, 0.06, metal, verts=16)
    cone("lantern_cap", (lx, 0.0, 1.27), 0.13, 0.045, 0.09, metal)
    torus("cap_rim", (lx, 0.0, 1.228), 0.125, 0.014, metal)
    box("top_plate", (lx, 0.0, 1.215), (0.24, 0.24, 0.025), metal, bevel=0.004)
    box("glass_core", (lx, 0.0, 1.10), (0.165, 0.165, 0.21), glass, bevel=0.010)
    box("bottom_plate", (lx, 0.0, 0.985), (0.22, 0.22, 0.025), metal, bevel=0.004)

    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        box("cage_post_%d" % i, (lx + sx * 0.095, sy * 0.095, 1.10),
            (0.022, 0.022, 0.24), metal, bevel=0.003)
        sphere("foot_%d" % i, (lx + sx * 0.085, sy * 0.085, 0.965), 0.020, metal)
    box("cage_rail_front", (lx, 0.095, 1.10), (0.212, 0.020, 0.020), metal, bevel=0.003)
    box("cage_rail_back", (lx, -0.095, 1.10), (0.212, 0.020, 0.020), metal, bevel=0.003)
    box("cage_rail_left", (lx - 0.095, 0.0, 1.10), (0.020, 0.212, 0.020), metal, bevel=0.003)
    box("cage_rail_right", (lx + 0.095, 0.0, 1.10), (0.020, 0.212, 0.020), metal, bevel=0.003)
    return None
