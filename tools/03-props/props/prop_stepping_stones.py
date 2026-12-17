# prop_stepping_stones.py - "a short path of flat stepping stones"
# Footprint: five stones, centres spanning 2.56 m along X (path length
# ~2.6 m with stone radii), gentle S-curve in Y. Origin at the middle stone.
# Each stone ~0.07 m thick, top at z=0.05, sunk 0.02 into the ground (z=0).
# Radii 0.28-0.31 m (spec range 0.28-0.40), x-scaled ellipse 0.82 in Y, yawed.
# Neighbour centre distance 0.64 m > max neighbour radius sum 0.59*1.03=0.61,
# so no two stones overlap; small gaps remain between neighbours.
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
    o.name = name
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
    centres = [(-1.28, -0.22), (-0.64, -0.17), (0.0, 0.0), (0.64, 0.17),
               (1.28, 0.22)]
    radii = [0.29, 0.28, 0.31, 0.28, 0.30]
    yaws = [14.0, -22.0, 8.0, 31.0, -12.0]
    for i in range(5):
        mat = make_stone("WishingWell_SteppingStone_%d" % i, STOPS[i],
                         (3.2, 3.2, 3.2),
                         (0.0, 0.0, 0.6 * i + 0.2 * i * i))
        x, y = centres[i]
        irregular_disc("stepping_stone_%d" % i, (x, y, 0.015), radii[i], 0.07,
                       mat, yaws[i], seed=1.7 * i + 0.9)
    return None
