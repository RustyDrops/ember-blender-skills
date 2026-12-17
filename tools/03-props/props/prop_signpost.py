# prop_signpost.py - "weathered wooden signpost with two hanging signs"
# Height: 1.91 m (ground z=0 to top of post cap). Signs point +X and -X.
# Contract: Ann execs this file on a pre-lit stage, then calls build_prop().
# Do NOT call read_factory_settings, do NOT render, do NOT touch lights/camera.
import bpy
import math
import bmesh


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


# Weathered oak, same family as the lantern post and bench: stretched noise
# grain, dark grey-brown in the lows, paler grey-brown worn highs.
# Colour + roughness + bump all come from this one noise signal.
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
    return mat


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
    scaled = mat.node_tree.nodes.new("ShaderNodeMath")
    scaled.operation = "MULTIPLY"
    _link(mat.node_tree, mask.outputs["Color"], scaled.inputs[0])
    scaled.inputs[1].default_value = 0.82
    mixed = mat.node_tree.nodes.new("ShaderNodeMath")
    mixed.operation = "ADD"
    mixed.use_clamp = True
    _link(mat.node_tree, scaled.outputs["Value"], mixed.inputs[0])
    _link(mat.node_tree, ns.outputs["Fac"], mixed.inputs[1])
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


def cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=28):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc)
    o = bpy.context.active_object
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, smooth=True)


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


def sphere(name, loc, radius, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius,
                                         location=loc)
    o = bpy.context.active_object
    return _finish(o, name, mat, smooth=True)


def pointed_plank(name, loc, length, height, thick, mat, rotz=0.0):
    """Plank in local XZ (length X, height Z) with pointed far (+X) end,
    extruded along Y (thickness), so the broad face looks along +/-Y."""
    hx = length * 0.5
    px = hx - height * 0.62
    outline = [(-hx, -height * 0.5), (px, -height * 0.5), (hx, 0.0),
               (px, height * 0.5), (-hx, height * 0.5)]
    n = len(outline)
    verts = [(x, thick * 0.5, y) for x, y in outline]
    verts += [(x, -thick * 0.5, y) for x, y in outline]
    faces = [tuple(range(n)), tuple(reversed(range(n, 2 * n)))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    mesh = bpy.data.meshes.new(name + "_mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, math.radians(rotz))
    return _finish(obj, name, mat, bevel=0.004)


def hang_chain(prefix, x, z_arm_under, z_sign_top, metal):
    """Eyebolt in the arm, 3 interlinked rings, eyebolt in the sign top.
    Every ring overlaps its neighbours, so both hang points connect."""
    torus(prefix + "_arm_eye", (x, 0.0, z_arm_under - 0.005), 0.020, 0.006, metal,
          rot=(90.0, 0.0, 0.0))
    torus(prefix + "_sign_eye", (x, 0.0, z_sign_top + 0.010), 0.020, 0.006, metal,
          rot=(90.0, 0.0, 0.0))
    z0 = z_arm_under - 0.040
    z1 = z_sign_top + 0.050
    for i, f in enumerate((0.0, 0.5, 1.0)):
        rot = (90.0, 0.0, 0.0) if i % 2 == 0 else (0.0, 90.0, 0.0)
        torus("%s_link_%d" % (prefix, i), (x, 0.0, z0 + (z1 - z0) * f),
              0.021, 0.0055, metal, rot=rot)


# --- the prop ---------------------------------------------------------------
# Parts (each touches its neighbours; joins overlap, nothing hovers):
#  stone_foot        - flared cone sunk 0.03 into ground, carries collar+post
#  stone_collar      - overlaps foot, sockets the post bottom
#  post              - bottom inside collar, carries arms, band, cap
#  post_band         - collar band around post mid-height (overlaps post)
#  post_cap          - 4-sided cone seated on post top (top = 1.91 m)
#  arm_plus_x        - tenoned through post at z=1.60, tail+wedge out -X side
#  arm_minus_x       - tenoned through post at z=1.36, tail+wedge out +X side
#  arm_knob_plus/minus - balls on arm end faces (overlap arm ends)
#  sign_plus_x       - pointed plank hung under arm_plus_x on 2 chains
#  chains (sign_plus_x) - arm eyebolt -> 3 rings -> sign eyebolt, at 2 x points
#  sign_minus_x      - pointed plank hung under arm_minus_x on 2 chains
#  chains (sign_minus_x) - same construction, both hang points connected
# Signs hang level (a believable hang; a tilt would break one hang point).
def build_prop():
    wood = make_wood("WishingWell_WeatheredOak", (0.0, 0.0, 0.3))
    wood_sign = make_wood("WishingWell_WeatheredOakSign", (0.0, 0.0, 1.4))
    stone = make_stone()
    metal = make_rusty_metal()

    cone("stone_foot", (0.0, 0.0, 0.04), 0.27, 0.16, 0.14, stone)
    cyl("stone_collar", (0.0, 0.0, 0.13), 0.13, 0.10, stone)
    box("post", (0.0, 0.0, 0.95), (0.12, 0.12, 1.74), wood, bevel=0.008)
    box("post_band", (0.0, 0.0, 0.55), (0.145, 0.145, 0.05), metal, bevel=0.004)
    cone("post_cap", (0.0, 0.0, 1.86), 0.11, 0.012, 0.10, wood,
         rot=(0.0, 0.0, 45.0), verts=4)

    box("arm_plus_x", (0.28, 0.0, 1.60), (0.88, 0.07, 0.10), wood, bevel=0.007)
    box("arm_plus_x_wedge", (-0.19, 0.0, 1.60), (0.07, 0.045, 0.06), wood,
        bevel=0.004)
    sphere("arm_knob_plus_x", (0.73, 0.0, 1.60), 0.052, wood)
    box("arm_minus_x", (-0.24, 0.0, 1.36), (0.80, 0.07, 0.10), wood, bevel=0.007)
    box("arm_minus_x_wedge", (0.19, 0.0, 1.36), (0.07, 0.045, 0.06), wood,
        bevel=0.004)
    sphere("arm_knob_minus_x", (-0.65, 0.0, 1.36), 0.052, wood)

    # +X sign: arm underside z=1.55, sign top z=1.365
    pointed_plank("sign_plus_x", (0.47, 0.0, 1.28), 0.66, 0.17, 0.032, wood_sign)
    hang_chain("chain_plus_a", 0.38, 1.55, 1.365, metal)
    hang_chain("chain_plus_b", 0.62, 1.55, 1.365, metal)
    # -X sign: arm underside z=1.31, sign top z=1.14 (point flipped to -X)
    pointed_plank("sign_minus_x", (-0.43, 0.0, 1.06), 0.60, 0.16, 0.032, wood_sign,
                  rotz=180.0)
    hang_chain("chain_minus_a", -0.28, 1.31, 1.14, metal)
    hang_chain("chain_minus_b", -0.55, 1.31, 1.14, metal)
    return None
