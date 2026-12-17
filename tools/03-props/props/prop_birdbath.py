# prop_birdbath.py - "old stone birdbath" (with one small bird on the rim)
# Height: 0.85 m to the bowl rim crown (ground z=0); bird head top ~1.00 m.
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


def _noise(mat, mapping_scale, noise_scale, detail=6.0, space="Object"):
    nt = mat.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = mapping_scale
    ns = nt.nodes.new("ShaderNodeTexNoise")
    ns.inputs["Scale"].default_value = noise_scale
    if "Detail" in ns.inputs:
        ns.inputs["Detail"].default_value = detail
    if "Roughness" in ns.inputs:
        ns.inputs["Roughness"].default_value = 0.72
    _link(nt, tc.outputs[space], mp.inputs["Vector"])
    _link(nt, mp.outputs["Vector"], ns.inputs["Vector"])
    return ns, tc


# Stone: cloudy noise, dark recess grey to pale worn grey, chunky bump.
# Colour + roughness + bump from the same noise signal (bowl/foot version).
def make_stone():
    mat = _mat("WishingWell_Stone")
    p = _princ(mat)
    ns, _tc = _noise(mat, (3.0, 3.0, 3.0), 2.0)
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


# Mossy stone for the pedestal/foot: the SAME stone noise is boosted near the
# bottom (Generated Z gradient ramp, white at the base fading by mid-height),
# and the boosted signal drives a ramp whose top stops are moss greens.
# So green appears only as noise patches low down. Bump uses the same boosted
# signal. (Generated coords are per-object 0..1, so the fade is by height
# fraction of each pedestal part - exactly "low on the pedestal".)
def make_mossy_stone():
    mat = _mat("WishingWell_StoneMossy")
    p = _princ(mat)
    ns, tc = _noise(mat, (3.0, 3.0, 3.0), 2.0)
    sep = mat.node_tree.nodes.new("ShaderNodeSeparateXYZ")
    _link(mat.node_tree, tc.outputs["Generated"], sep.inputs["Vector"])
    low = _ramp(mat, [
        (0.00, (1.0, 1.0, 1.0)),
        (0.45, (0.35, 0.35, 0.35)),
        (0.65, (0.0, 0.0, 0.0)),
        (1.00, (0.0, 0.0, 0.0)),
    ], sep.outputs["Z"])
    boost = mat.node_tree.nodes.new("ShaderNodeMath")
    boost.operation = "MULTIPLY"
    _link(mat.node_tree, low.outputs["Color"], boost.inputs[0])
    boost.inputs[1].default_value = 0.55
    combined = mat.node_tree.nodes.new("ShaderNodeMath")
    combined.operation = "ADD"
    combined.use_clamp = True
    _link(mat.node_tree, ns.outputs["Fac"], combined.inputs[0])
    _link(mat.node_tree, boost.outputs["Value"], combined.inputs[1])
    col = _ramp(mat, [
        (0.00, (0.035, 0.035, 0.032)),
        (0.38, (0.125, 0.125, 0.114)),
        (0.62, (0.255, 0.248, 0.222)),
        (0.80, (0.250, 0.300, 0.170)),
        (1.00, (0.055, 0.115, 0.035)),
    ], combined.outputs["Value"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.78, 0.78, 0.78)), (1.0, (0.97, 0.97, 0.97))],
                  combined.outputs["Value"])
    _link(mat.node_tree, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, combined.outputs["Value"], 0.50, 0.020)
    return mat


def make_water():
    mat = _mat("WishingWell_BirdbathWater")
    p = _princ(mat)
    ns, _tc = _noise(mat, (10.0, 10.0, 10.0), 1.2, detail=3.0)
    col = _ramp(mat, [
        (0.00, (0.030, 0.050, 0.052)),
        (0.55, (0.080, 0.115, 0.108)),
        (1.00, (0.150, 0.185, 0.165)),
    ], ns.outputs["Fac"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.06
    _bump(mat, ns.outputs["Fac"], 0.08, 0.004)
    return mat


def make_bird():
    # plain weathered grey-brown silhouette bird, stone-textured like the set
    mat = _mat("WishingWell_BirdStone")
    p = _princ(mat)
    ns, _tc = _noise(mat, (14.0, 14.0, 14.0), 2.0, detail=5.0)
    col = _ramp(mat, [
        (0.00, (0.045, 0.040, 0.036)),
        (0.55, (0.130, 0.118, 0.105)),
        (1.00, (0.240, 0.225, 0.200)),
    ], ns.outputs["Fac"])
    _link(mat.node_tree, col.outputs["Color"], p.inputs["Base Color"])
    rough = _ramp(mat, [(0.0, (0.80, 0.80, 0.80)), (1.0, (0.95, 0.95, 0.95))],
                  ns.outputs["Fac"])
    _link(mat.node_tree, rough.outputs["Color"], p.inputs["Roughness"])
    _bump(mat, ns.outputs["Fac"], 0.25, 0.006)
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


def box(name, loc, dims, mat, rot=(0.0, 0.0, 0.0), bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    o = bpy.context.active_object
    o.scale = (dims[0], dims[1], dims[2])
    try:
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    except Exception:
        pass
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, bevel=bevel)


def cyl(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth,
                                        location=loc)
    o = bpy.context.active_object
    o.rotation_euler = tuple(math.radians(a) for a in rot)
    return _finish(o, name, mat, smooth=True)


def cone(name, loc, r_bottom, r_top, depth, mat, verts=32):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r_bottom, radius2=r_top,
                                    depth=depth, location=loc)
    o = bpy.context.active_object
    return _finish(o, name, mat, smooth=True)


def torus(name, loc, major, minor, mat):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=36, minor_segments=12, location=loc)
    o = bpy.context.active_object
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


def lathe_bowl(name, profile, mat, segments=36):
    """Revolve (radius, z) profile points about Z. Profile runs from the
    underside centre, out and up over the rim, then inside down to the
    inner floor centre - one open stone bowl surface, no caps to hide water."""
    verts = []
    for r, z in profile:
        for i in range(segments):
            a = 2.0 * math.pi * i / segments
            verts.append((r * math.cos(a), r * math.sin(a), z))
    faces = []
    np_ = len(profile)
    for j in range(np_ - 1):
        for i in range(segments):
            i2 = (i + 1) % segments
            faces.append((j * segments + i, j * segments + i2,
                          (j + 1) * segments + i2, (j + 1) * segments + i))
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
    return _finish(obj, name, mat, smooth=True)


# --- the prop ---------------------------------------------------------------
# Parts (each touches its neighbours; joins overlap, nothing hovers):
#  stone_foot       - disc sunk 0.03 into ground, carries base flare+pedestal
#  base_flare       - cone overlapping foot top and pedestal bottom
#  pedestal_bead    - torus collar embedded in pedestal surface (low)
#  pedestal         - tapered cone foot->bowl, top inside bowl underside
#  bowl             - lathed open bowl, underside overlaps pedestal top
#  water_disc       - seated on bowl inner floor (edges into inner wall),
#                     top 0.068 below rim crown
#  bird_feet x2     - flat pads on rim crown at radius 0.315, 38deg and 52deg
#  bird_legs x2     - feet up into body underside
#  bird_body        - scaled sphere over legs
#  bird_head        - sphere overlapping body front-top
#  bird_beak        - cone embedded in head, pointing +X
#  bird_tail        - flattened box embedded in body rear, tipped up
# Bird perch point: rim crown radius ~0.315 at z~0.84; both feet sit on it.
def build_prop():
    stone = make_stone()
    mossy = make_mossy_stone()
    water = make_water()
    bird_mat = make_bird()

    cyl("stone_foot", (0.0, 0.0, 0.02), 0.24, 0.10, mossy)
    cone("base_flare", (0.0, 0.0, 0.09), 0.17, 0.135, 0.08, mossy)
    cone("pedestal", (0.0, 0.0, 0.36), 0.135, 0.095, 0.58, mossy)
    torus("pedestal_bead", (0.0, 0.0, 0.16), 0.130, 0.025, mossy)

    profile = [
        (0.001, 0.625), (0.090, 0.625), (0.130, 0.650), (0.220, 0.720),
        (0.310, 0.790), (0.345, 0.825), (0.330, 0.845), (0.300, 0.840),
        (0.260, 0.800), (0.200, 0.770), (0.100, 0.765), (0.001, 0.765),
    ]
    lathe_bowl("bowl", profile, stone)
    cyl("water_disc", (0.0, 0.0, 0.771), 0.24, 0.012, water)

    # bird on the rim, facing +X, feet at 38deg / 52deg on radius 0.315
    for i, ang in enumerate((38.0, 52.0)):
        a = math.radians(ang)
        fx, fy = 0.315 * math.cos(a), 0.315 * math.sin(a)
        box("bird_foot_%d" % i, (fx, fy, 0.843), (0.050, 0.030, 0.012), bird_mat,
            rot=(0.0, 0.0, ang - 90.0), bevel=0.003)
        cyl("bird_leg_%d" % i, (fx, fy, 0.875), 0.006, 0.060, bird_mat, verts=10)
    sphere("bird_body", (0.221, 0.221, 0.915), 0.055, bird_mat,
           scale=(1.25, 0.85, 0.95))
    sphere("bird_head", (0.285, 0.221, 0.965), 0.038, bird_mat)
    bpy.ops.mesh.primitive_cone_add(vertices=16, radius1=0.016, radius2=0.0,
                                    depth=0.050, location=(0.332, 0.221, 0.962))
    beak = bpy.context.active_object
    beak.rotation_euler = (0.0, math.radians(90.0), 0.0)  # cone tip (+Z local) -> +X
    _finish(beak, "bird_beak", bird_mat, smooth=True)
    box("bird_tail", (0.145, 0.221, 0.945), (0.090, 0.035, 0.012), bird_mat,
        rot=(0.0, 35.0, 0.0), bevel=0.003)
    return None

