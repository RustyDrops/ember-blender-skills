# wishing_well.py -- old stone wishing well with a wooden roof
# Total height: ~2.28 m (highest point: top corner of roof slabs at ridge), grounded at z=0.
# build_prop() adds the whole prop at the origin when exec'd / called by prop_lab.py.
# No factory reset, no rendering here. Blender Python API only.
#
# PARTS LIST (every part, and what it touches):
# - Footing (flared cone ring, sunk to z=-0.09): touches ground plane below z=0;
#   its top (z=0.13) is overlapped by the well wall and by the post feet.
# - WellWall (circular coursed-stone ring, z=-0.04..0.98, r_out 0.68 / r_in 0.52):
#   bottom sunk into Footing; overlapped at top by WellRim; bore walls touch WaterDisc
#   edge. Wall/rim carry a SIMPLE Subdivision level 2 (render) over subdivided ring
#   geometry so the stone material's true displacement has vertices to carry it.
# - WellRim (stone coping ring, z=0.90..1.02, r_out 0.72 / r_in 0.50): overlaps WellWall top;
#   its top face seats both Posts (socket overlap below, see Posts).
# - WaterDisc (dark disc, top z=0.78): radius 0.535 overlaps WellWall bore (r_in 0.52), seated inset.
# - PostLeft / PostRight (0.13 sq wood, x=+-0.62, z=0.94..2.20): feet socket 0.08 m into the
#   WellRim top (rim top z=1.02), hidden inside the rim annulus -- no post wood on the outside
#   face of the wall/rim and nothing below the rim outside; tops overlap RidgeBeam and enter
#   the roof slabs at the ridge. Top ends, roller height and total height unchanged.
# - RoofSlabFront / RoofSlabBack (pitched 28 deg, 1.76 x 0.92 x 0.055): inner edges cross and
#   overlap each other at the ridge; undersides overlap RidgeBeam and the Post tops.
# - RidgeBeam (z=2.095..2.205): overlaps both roof slabs near the ridge and both Post tops.
# - Roller (axis X at z=1.62, r=0.055, x=-0.71..0.71): ends enter both Posts.
# - CrankArm + CrankGrip: arm overlaps Roller +X end outside the right post; grip overlaps arm.
# - RopeCoils (3 tori on Roller at x=-0.035,0,0.035): touch Roller surface.
# - Rope (vertical, x=y=0): top enters Roller/RopeCoils, bottom overlaps BucketHandle top.
# - Bucket (14-stave tapered wooden bucket, dia 0.27 bottom / 0.33 top, 0.26 tall, z=0.84..1.10):
#   hangs inside the well bore just above WaterDisc (water top 0.78), held only by Rope->handle.
# - BucketBandLower / BucketBandUpper (dark metal tori): minor radius embeds into Bucket staves.
# - BucketHandle (8 tube segments in an arch): end segments enter Bucket side walls;
#   top segment is touched by the bottom of Rope.
#
# MATERIALS (signal structure matches the surface; SAME signal drives colour/roughness/bump):
# - Stone (wall, rim, footing): Brick texture (laid coursed rows, offset 0.5) in UV space
#   (u = around, v = metres up) lightly distorted by noise, so courses are level but joints
#   are irregular. Brick Color (per-stone Color1/Color2 variation, widened) multiplied by a
#   low-freq Noise grey ramp (per-stone/per-area variation) and by a Brick-Fac ramp (dark
#   mortar recesses at Fac~0, lighter worn stone at Fac=1). Roughness from Brick Fac
#   (mortar rougher). Bump height = Brick Fac (strong mortar grooves) + noise detail, PLUS
#   true Cycles displacement from the INVERTED Brick Fac (1.0 - Fac, Math SUBTRACT ->
#   Displacement node -> material output, displacement method set to
#   displacement-only/"TRUE" as available, Scale 0.009, Midlevel 0.56, so stones sit
#   ~+4 mm proud and mortar sinks ~9 mm below the stone face) carried by the wall/rim
#   SIMPLE Subdivision level 2 over subdivided ring geometry. NO large-scale Voronoi anywhere.
# - Roof wood: Wave bands (direction Y = grain runs along slab length X) fed from Generated
#   coords DISTORTED by a Noise vector (plus the wave's own internal distortion/detail),
#   moderate scale (5 bands across the slab), through a 5-stop brown ramp (dark grain lines,
#   mid browns, lighter worn). Same wave Fac drives bump (modest) and roughness.
#   Noise distortion breaks the regular zebra pattern of the failed version.
# - Post wood: same wood builder, distinct stops (darker, browner-grey), bands direction X
#   (grain runs up the post), slightly stronger bump, rougher.
# - Bucket wood: Brick texture re-purposed as vertical staves in UV space (14 columns around,
#   single tall row, dark narrow mortar = stave gaps) + UV noise grain multiply + Fac recess
#   ramp; bump from the same Brick Fac. Geometry is a 14-facet stave frustum to match.
# - Rope: high-scale Noise -> tan ramp, bump from same noise.
# - Water: low-scale Noise -> dark slate ramp, low roughness.
# - Metal (bands, crank arm): plain dark principled metal (small hardware).

import bpy
import math
from mathutils import Vector

PREFIX = "WishingWell_"


# ---------------------------------------------------------------- materials

def _new_mat(name):
    mat = bpy.data.materials.new(name=name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    if mat.node_tree is None:
        mat.node_tree = bpy.data.node_groups.new(name + "Tree", "ShaderNodeTree")
    return mat


def _bsdf(mat):
    for n in mat.node_tree.nodes:
        if n.type == "BSDF_PRINCIPLED":
            return n
    bsdf = mat.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
    out = mat.node_tree.nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return bsdf


def _link(tree, out_sock, in_sock):
    tree.links.new(out_sock, in_sock)


def _ramp(tree, x, y, stops):
    """stops: list of (position, (r,g,b,a)). Returns ValToRGB node."""
    node = tree.nodes.new("ShaderNodeValToRGB")
    node.location = (x, y)
    ramp = node.color_ramp
    ramp.elements[0].position = stops[0][0]
    ramp.elements[0].color = stops[0][1]
    ramp.elements[1].position = stops[-1][0]
    ramp.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        el = ramp.elements.new(pos)
        el.color = col
    return node


def _math(tree, op, x, y, v0=None, v1=None, v2=None):
    node = tree.nodes.new("ShaderNodeMath")
    node.operation = op
    node.location = (x, y)
    if v0 is not None:
        node.inputs[0].default_value = v0
    if v1 is not None:
        node.inputs[1].default_value = v1
    if v2 is not None:
        node.inputs[2].default_value = v2
    return node


def _vecmath(tree, op, x, y):
    node = tree.nodes.new("ShaderNodeVectorMath")
    node.operation = op
    node.location = (x, y)
    return node


def _noise(tree, x, y, scale, detail=4.0, rough=0.6):
    node = tree.nodes.new("ShaderNodeTexNoise")
    node.location = (x, y)
    node.inputs["Scale"].default_value = scale
    node.inputs["Detail"].default_value = detail
    if "Roughness" in node.inputs:
        node.inputs["Roughness"].default_value = rough
    return node


def _mapping(tree, x, y, scale):
    node = tree.nodes.new("ShaderNodeMapping")
    node.location = (x, y)
    node.inputs["Scale"].default_value = scale
    return node


def _bump(tree, x, y, strength, distance):
    node = tree.nodes.new("ShaderNodeBump")
    node.location = (x, y)
    node.inputs["Strength"].default_value = strength
    node.inputs["Distance"].default_value = distance
    return node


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


def _add_simple_subdiv(obj, level=2):
    """SIMPLE Subdivision at a fixed level: splits faces without smoothing, so the
    cylinder silhouette, sharp rim edges and the duplicated UV-seam column are
    preserved exactly while giving material displacement vertices to work with.
    (Catmull-Clark would shrink/round the ring and open the seam into a crack.)"""
    mod = obj.modifiers.new(name="SubdivSimple", type="SUBSURF")
    try:
        mod.subdivision_type = "SIMPLE"
    except Exception:
        pass
    mod.levels = level
    mod.render_levels = level
    return mod


def make_stone_mat():
    """Old coursed stone: Brick signal (level courses, offset joints) in UV space.
    UV layout expected: u = around the ring (already scaled), v = metres of height."""
    mat = _new_mat("StoneOld")
    tree = mat.node_tree
    bsdf = _bsdf(mat)

    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    # Small noise distortion of the brick coordinates: joints stay coursed but irregular.
    distort_noise = _noise(tree, -900, -250, 3.0, detail=3.0, rough=0.55)
    _link(tree, tc.outputs["UV"], distort_noise.inputs["Vector"])
    scale_n = _vecmath(tree, "SCALE", -700, -250)
    scale_n.inputs["Scale"].default_value = 0.035
    _link(tree, distort_noise.outputs["Color"], scale_n.inputs[0])
    brick_coord = _vecmath(tree, "ADD", -520, -250)
    _link(tree, tc.outputs["UV"], brick_coord.inputs[0])
    _link(tree, scale_n.outputs["Vector"], brick_coord.inputs[1])

    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.location = (-340, -150)
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.squash = 1.0
    brick.squash_frequency = 2
    # Widened per-stone separation (was 0.47 vs 0.34, read as one flat grey):
    # light worn stones vs noticeably darker stones, same course layout/Bias.
    brick.inputs["Color1"].default_value = (0.57, 0.55, 0.51, 1.0)
    brick.inputs["Color2"].default_value = (0.26, 0.25, 0.23, 1.0)
    brick.inputs["Mortar"].default_value = (0.21, 0.20, 0.18, 1.0)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.028
    brick.inputs["Mortar Smooth"].default_value = 0.04
    brick.inputs["Bias"].default_value = 0.35
    brick.inputs["Brick Width"].default_value = 0.62
    brick.inputs["Row Height"].default_value = 0.18
    _link(tree, brick_coord.outputs["Vector"], brick.inputs["Vector"])

    # Per-stone / per-area variation: low-frequency noise grey ramp around 1.0.
    var_map = _mapping(tree, -900, 250, (5.0, 1.4, 1.0))
    _link(tree, tc.outputs["UV"], var_map.inputs["Vector"])
    var_noise = _noise(tree, -700, 250, 1.8, detail=4.0, rough=0.65)
    _link(tree, var_map.outputs["Vector"], var_noise.inputs["Vector"])
    var_ramp = _ramp(tree, -500, 250, [
        (0.0, (0.62, 0.61, 0.58, 1.0)),
        (0.35, (0.84, 0.83, 0.81, 1.0)),
        (0.65, (1.02, 1.02, 1.0, 1.0)),
        (1.0, (1.17, 1.16, 1.13, 1.0)),
    ])
    _link(tree, var_noise.outputs["Fac"], var_ramp.inputs["Fac"])

    # Recess / worn ramp from the SAME Brick Fac: dark mortar, lighter worn stone faces.
    recess_ramp = _ramp(tree, -500, 450, [
        (0.0, (0.40, 0.39, 0.37, 1.0)),
        (0.12, (0.55, 0.54, 0.52, 1.0)),
        (0.30, (0.82, 0.81, 0.79, 1.0)),
        (0.55, (1.0, 1.0, 1.0, 1.0)),
        (1.0, (1.07, 1.06, 1.03, 1.0)),
    ])
    _link(tree, brick.outputs["Fac"], recess_ramp.inputs["Fac"])

    mul1 = _vecmath(tree, "MULTIPLY", -280, 100)
    _link(tree, brick.outputs["Color"], mul1.inputs[0])
    _link(tree, var_ramp.outputs["Color"], mul1.inputs[1])
    mul2 = _vecmath(tree, "MULTIPLY", -80, 100)
    _link(tree, mul1.outputs["Vector"], mul2.inputs[0])
    _link(tree, recess_ramp.outputs["Color"], mul2.inputs[1])
    _link(tree, mul2.outputs["Vector"], bsdf.inputs["Base Color"])

    # Roughness from Brick Fac: mortar (Fac 0) rougher, worn faces (Fac 1) smoother.
    rough = _math(tree, "MULTIPLY_ADD", -80, -120, v0=None, v1=-0.12, v2=0.96)
    _link(tree, brick.outputs["Fac"], rough.inputs[0])
    _link(tree, rough.outputs["Value"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    # Bump: strong mortar grooves from Brick Fac + a little noise detail, same signals.
    bump_detail = _math(tree, "MULTIPLY", -500, -420, v1=0.22)
    _link(tree, var_noise.outputs["Fac"], bump_detail.inputs[0])
    bump_h = _math(tree, "ADD", -280, -420)
    _link(tree, brick.outputs["Fac"], bump_h.inputs[0])
    _link(tree, bump_detail.outputs["Value"], bump_h.inputs[1])
    bump = _bump(tree, -80, -320, strength=0.6, distance=0.025)
    _link(tree, bump_h.outputs["Value"], bump.inputs["Height"])
    _link(tree, bump.outputs["Normal"], bsdf.inputs["Normal"])

    # True displacement from the INVERTED Brick Fac (clean courses; noise kept out so
    # grooves stay level, not spiky). Round 3: in this build the mortar side of Brick
    # Fac is the HIGH side (feeding Fac directly made mortar bulge proud as light
    # piping), so Height = 1.0 - Fac: stone (Fac ~0) -> Height ~1 (high), mortar
    # (Fac ~1) -> Height ~0 (low). Displacement = Scale * (Height - Midlevel):
    # stone 0.009 * (1 - 0.56) = +4.0 mm proud; mortar 0.009 * (0 - 0.56) = -5.0 mm
    # nominal, i.e. 9 mm below the stone face (9 mm total relief, eased from 16 mm).
    # Bump above is unchanged (still driven by the un-inverted Fac). Carried by
    # wall/rim SIMPLE subdiv level 2 over subdivided ring geometry (see
    # make_ring/build_prop).
    disp_inv = _math(tree, "SUBTRACT", -40, -460, v0=1.0)
    _link(tree, brick.outputs["Fac"], disp_inv.inputs[1])
    disp = tree.nodes.new("ShaderNodeDisplacement")
    disp.location = (120, -320)
    disp.inputs["Scale"].default_value = 0.009
    disp.inputs["Midlevel"].default_value = 0.56
    _link(tree, disp_inv.outputs["Value"], disp.inputs["Height"])
    out_node = None
    for n in tree.nodes:
        if n.type == "OUTPUT_MATERIAL":
            out_node = n
            break
    if out_node is None:
        out_node = tree.nodes.new("ShaderNodeOutputMaterial")
        out_node.location = (320, -100)
        _link(tree, bsdf.outputs["BSDF"], out_node.inputs["Surface"])
    _link(tree, disp.outputs["Displacement"], out_node.inputs["Displacement"])
    _enable_true_displacement(mat)
    return mat


def make_wood_mat(name, stops, wave_scale, direction, bump_strength, rough_base):
    """Irregular wood grain: Wave bands distorted by a Noise vector, one ramp for colour;
    the same wave Fac drives roughness and a modest bump."""
    mat = _new_mat(name)
    tree = mat.node_tree
    bsdf = _bsdf(mat)

    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    distort_noise = _noise(tree, -900, -250, 3.0, detail=4.0, rough=0.7)
    _link(tree, tc.outputs["Generated"], distort_noise.inputs["Vector"])
    scale_n = _vecmath(tree, "SCALE", -700, -250)
    scale_n.inputs["Scale"].default_value = 0.22
    _link(tree, distort_noise.outputs["Color"], scale_n.inputs[0])
    wave_coord = _vecmath(tree, "ADD", -520, -250)
    _link(tree, tc.outputs["Generated"], wave_coord.inputs[0])
    _link(tree, scale_n.outputs["Vector"], wave_coord.inputs[1])

    wave = tree.nodes.new("ShaderNodeTexWave")
    wave.location = (-340, -150)
    wave.wave_type = "BANDS"
    wave.bands_direction = direction
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = wave_scale
    wave.inputs["Distortion"].default_value = 1.4
    wave.inputs["Detail"].default_value = 3.0
    wave.inputs["Detail Scale"].default_value = 2.0
    wave.inputs["Detail Roughness"].default_value = 0.7
    wave.inputs["Phase Offset"].default_value = 0.0
    _link(tree, wave_coord.outputs["Vector"], wave.inputs["Vector"])

    ramp = _ramp(tree, -140, 100, stops)
    _link(tree, wave.outputs["Fac"], ramp.inputs["Fac"])

    # Subtle large-scale tone variation so no face reads as a flat print.
    tone_map = _mapping(tree, -900, 300, (2.0, 2.0, 2.0))
    _link(tree, tc.outputs["Generated"], tone_map.inputs["Vector"])
    tone_noise = _noise(tree, -700, 300, 2.0, detail=3.0, rough=0.6)
    _link(tree, tone_map.outputs["Vector"], tone_noise.inputs["Vector"])
    tone_ramp = _ramp(tree, -500, 300, [
        (0.0, (0.88, 0.88, 0.88, 1.0)),
        (0.5, (1.0, 1.0, 1.0, 1.0)),
        (1.0, (1.06, 1.06, 1.06, 1.0)),
    ])
    _link(tree, tone_noise.outputs["Fac"], tone_ramp.inputs["Fac"])
    mul = _vecmath(tree, "MULTIPLY", -40, 160)
    _link(tree, ramp.outputs["Color"], mul.inputs[0])
    _link(tree, tone_ramp.outputs["Color"], mul.inputs[1])
    _link(tree, mul.outputs["Vector"], bsdf.inputs["Base Color"])

    rough = _math(tree, "MULTIPLY_ADD", -140, -120, v1=0.12, v2=rough_base)
    _link(tree, wave.outputs["Fac"], rough.inputs[0])
    _link(tree, rough.outputs["Value"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    bump = _bump(tree, -40, -260, strength=bump_strength, distance=0.012)
    _link(tree, wave.outputs["Fac"], bump.inputs["Height"])
    _link(tree, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_bucket_mat():
    """Bucket staves: Brick texture as 14 vertical columns in UV space (u around the
    bucket, v up), dark narrow mortar lines = stave gaps; per-stave colour from the
    brick Color1/Color2 bias, multiplied by UV noise grain and a Fac recess ramp.
    Bump comes from the same Brick Fac."""
    mat = _new_mat("BucketWood")
    tree = mat.node_tree
    bsdf = _bsdf(mat)

    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)

    stave_map = _mapping(tree, -720, -150, (14.0, 1.0, 1.0))
    _link(tree, tc.outputs["UV"], stave_map.inputs["Vector"])
    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.location = (-520, -150)
    brick.offset = 0.0
    brick.offset_frequency = 2
    brick.squash = 1.0
    brick.squash_frequency = 2
    brick.inputs["Color1"].default_value = (0.50, 0.34, 0.19, 1.0)
    brick.inputs["Color2"].default_value = (0.35, 0.23, 0.13, 1.0)
    brick.inputs["Mortar"].default_value = (0.17, 0.11, 0.07, 1.0)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.055
    brick.inputs["Mortar Smooth"].default_value = 0.03
    brick.inputs["Bias"].default_value = 0.5
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 3.0
    _link(tree, stave_map.outputs["Vector"], brick.inputs["Vector"])

    grain_map = _mapping(tree, -900, 250, (18.0, 3.0, 1.0))
    _link(tree, tc.outputs["UV"], grain_map.inputs["Vector"])
    grain_noise = _noise(tree, -700, 250, 2.0, detail=4.0, rough=0.65)
    _link(tree, grain_map.outputs["Vector"], grain_noise.inputs["Vector"])
    grain_ramp = _ramp(tree, -500, 250, [
        (0.0, (0.82, 0.82, 0.82, 1.0)),
        (0.5, (1.0, 1.0, 1.0, 1.0)),
        (1.0, (1.08, 1.08, 1.08, 1.0)),
    ])
    _link(tree, grain_noise.outputs["Fac"], grain_ramp.inputs["Fac"])

    recess_ramp = _ramp(tree, -500, 450, [
        (0.0, (0.48, 0.48, 0.48, 1.0)),
        (0.2, (0.80, 0.80, 0.80, 1.0)),
        (0.5, (1.0, 1.0, 1.0, 1.0)),
        (1.0, (1.03, 1.03, 1.03, 1.0)),
    ])
    _link(tree, brick.outputs["Fac"], recess_ramp.inputs["Fac"])

    mul1 = _vecmath(tree, "MULTIPLY", -280, 100)
    _link(tree, brick.outputs["Color"], mul1.inputs[0])
    _link(tree, grain_ramp.outputs["Color"], mul1.inputs[1])
    mul2 = _vecmath(tree, "MULTIPLY", -80, 100)
    _link(tree, mul1.outputs["Vector"], mul2.inputs[0])
    _link(tree, recess_ramp.outputs["Color"], mul2.inputs[1])
    _link(tree, mul2.outputs["Vector"], bsdf.inputs["Base Color"])

    rough = _math(tree, "MULTIPLY_ADD", -80, -120, v1=-0.08, v2=0.88)
    _link(tree, brick.outputs["Fac"], rough.inputs[0])
    _link(tree, rough.outputs["Value"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0

    bump = _bump(tree, -80, -320, strength=0.45, distance=0.01)
    _link(tree, brick.outputs["Fac"], bump.inputs["Height"])
    _link(tree, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_rope_mat():
    """Rope: high-scale noise -> muted tan ramp; bump from the same noise."""
    mat = _new_mat("RopeTan")
    tree = mat.node_tree
    bsdf = _bsdf(mat)
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 0)
    noise = _noise(tree, -500, 0, 14.0, detail=5.0, rough=0.75)
    _link(tree, tc.outputs["Generated"], noise.inputs["Vector"])
    ramp = _ramp(tree, -280, 100, [
        (0.0, (0.34, 0.27, 0.17, 1.0)),
        (0.45, (0.48, 0.39, 0.26, 1.0)),
        (0.8, (0.58, 0.48, 0.33, 1.0)),
        (1.0, (0.64, 0.54, 0.38, 1.0)),
    ])
    _link(tree, noise.outputs["Fac"], ramp.inputs["Fac"])
    _link(tree, ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Metallic"].default_value = 0.0
    bump = _bump(tree, -280, -200, strength=0.4, distance=0.008)
    _link(tree, noise.outputs["Fac"], bump.inputs["Height"])
    _link(tree, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_water_mat():
    """Dark water: low-scale noise -> dark slate ramp, glossy."""
    mat = _new_mat("WaterDark")
    tree = mat.node_tree
    bsdf = _bsdf(mat)
    tc = tree.nodes.new("ShaderNodeTexCoord")
    tc.location = (-700, 0)
    noise = _noise(tree, -500, 0, 2.5, detail=3.0, rough=0.5)
    _link(tree, tc.outputs["Object"], noise.inputs["Vector"])
    ramp = _ramp(tree, -280, 100, [
        (0.0, (0.025, 0.050, 0.060, 1.0)),
        (0.5, (0.045, 0.075, 0.085, 1.0)),
        (1.0, (0.075, 0.110, 0.120, 1.0)),
    ])
    _link(tree, noise.outputs["Fac"], ramp.inputs["Fac"])
    _link(tree, ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Metallic"].default_value = 0.0
    bump = _bump(tree, -280, -200, strength=0.08, distance=0.004)
    _link(tree, noise.outputs["Fac"], bump.inputs["Height"])
    _link(tree, bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_metal_mat():
    """Dark metal hardware (bucket bands, crank arm): plain principled metal."""
    mat = _new_mat("MetalDark")
    bsdf = _bsdf(mat)
    bsdf.inputs["Base Color"].default_value = (0.055, 0.055, 0.060, 1.0)
    bsdf.inputs["Metallic"].default_value = 0.85
    bsdf.inputs["Roughness"].default_value = 0.45
    return mat


# ---------------------------------------------------------------- geometry

def _finish(obj, name, mat):
    obj.name = PREFIX + name
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def add_box(name, loc, dims, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc)
    obj = bpy.context.active_object
    obj.scale = dims
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler = rot
    return _finish(obj, name, mat)


def add_cylinder(name, loc, radius, depth, mat, rot=(0.0, 0.0, 0.0), vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat)


def add_torus(name, loc, major, minor, mat, rot=(0.0, 0.0, 0.0)):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor,
        major_segments=40, minor_segments=12, location=loc, rotation=rot)
    return _finish(bpy.context.active_object, name, mat)


def add_tube(name, p1, p2, radius, mat):
    """Cylinder stretched between two world points (bucket handle segments)."""
    a, b = Vector(p1), Vector(p2)
    mid = (a + b) * 0.5
    length = (b - a).length
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=12, radius=radius, depth=length, location=mid)
    obj = bpy.context.active_object
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0.0, 0.0, 1.0)).rotation_difference((b - a).normalized())
    return _finish(obj, name, mat)


def _mesh_obj(name, verts, faces, uvs, smooth_faces, mat):
    mesh = bpy.data.meshes.new(PREFIX + name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        uv_layer.data[loop.index].uv = uvs[loop.vertex_index]
    for poly, sm in zip(mesh.polygons, smooth_faces):
        poly.use_smooth = sm
    obj = bpy.data.objects.new(PREFIX + name, mesh)
    bpy.context.collection.objects.link(obj)
    if mat is not None:
        mesh.materials.append(mat)
    return obj


def make_ring(name, r_out, r_in, z_bot, z_top, mat, segments=48, rows=1, radial_steps=1):
    """Hollow cylinder ring with a duplicated UV seam column.
    UV: u = angle fraction * 6 (around), v = height in metres (stone courses level).
    rows = subdivisions up each wall face, radial_steps = across top/bottom faces.
    Defaults (1, 1) reproduce the original 4-point profile exactly; callers pass
    larger values so a SIMPLE Subdivision level 2 can carry mortar displacement
    (base segment ~0.05 m up the wall x 4 from subdiv ~= 13 mm render spacing)."""
    # Closed (r, z) profile, traversed: outer wall up, top in, inner wall down,
    # bottom out. One (r, z) per profile point; segment kinds by index range.
    profile = [(r_out, z_bot + (z_top - z_bot) * k / rows) for k in range(rows + 1)]
    profile += [(r_out + (r_in - r_out) * k / radial_steps, z_top)
                for k in range(1, radial_steps + 1)]
    profile += [(r_in, z_top - (z_top - z_bot) * k / rows)
                for k in range(1, rows + 1)]
    profile += [(r_in + (r_out - r_in) * k / radial_steps, z_bot)
                for k in range(1, radial_steps)]
    n_prof = len(profile)  # == 2*rows + 2*radial_steps
    # Smooth only the outer/inner wall segments; top/bottom stay flat-shaded.
    seg_smooth = ([True] * rows + [False] * radial_steps +
                  [True] * rows + [False] * radial_steps)
    verts, uvs, faces, smooth = [], [], [], []
    for i in range(segments + 1):
        t = 2.0 * math.pi * i / segments
        c, s = math.cos(t), math.sin(t)
        u = 6.0 * i / segments
        for (r, z) in profile:
            verts.append((r * c, r * s, z))
            uvs.append((u, z))
    for i in range(segments):
        a, b = n_prof * i, n_prof * (i + 1)
        for j in range(n_prof):
            j2 = (j + 1) % n_prof
            faces.append((a + j, b + j, b + j2, a + j2))
            smooth.append(seg_smooth[j])
    return _mesh_obj(name, verts, faces, uvs, smooth, mat)


def make_bucket(name, z_bot, z_top, r_out_bot, r_out_top, r_in_top, r_in_bot, mat, segments=14):
    """Open tapered stave bucket: outer wall, inner wall, top rim, exterior bottom,
    interior floor. UV: u = around (0..1), v = 0 bottom .. 1 top on the outer wall."""
    z_floor = z_bot + 0.035
    verts, uvs, faces, smooth = [], [], [], []
    for i in range(segments + 1):
        t = 2.0 * math.pi * i / segments
        c, s = math.cos(t), math.sin(t)
        u = i / segments
        verts += [(r_out_bot * c, r_out_bot * s, z_bot),
                  (r_out_top * c, r_out_top * s, z_top),
                  (r_in_top * c, r_in_top * s, z_top),
                  (r_in_bot * c, r_in_bot * s, z_floor)]
        uvs += [(u, 0.0), (u, 1.0), (u, 1.0), (u, 0.12)]
    c_bot = len(verts); verts.append((0.0, 0.0, z_bot)); uvs.append((0.5, 0.0))
    c_in = len(verts); verts.append((0.0, 0.0, z_floor)); uvs.append((0.5, 0.12))
    for i in range(segments):
        a, b = 4 * i, 4 * (i + 1)
        ob_a, ot_a, it_a, ib_a = a, a + 1, a + 2, a + 3
        ob_b, ot_b, it_b, ib_b = b, b + 1, b + 2, b + 3
        faces.append((ob_a, ob_b, ot_b, ot_a)); smooth.append(False)   # outer staves (flat facets)
        faces.append((ib_a, it_a, it_b, ib_b)); smooth.append(False)   # inner
        faces.append((ot_a, ot_b, it_b, it_a)); smooth.append(False)   # top rim
        faces.append((c_bot, ob_b, ob_a)); smooth.append(False)        # exterior bottom
        faces.append((c_in, ib_a, ib_b)); smooth.append(False)         # interior floor
    return _mesh_obj(name, verts, faces, uvs, smooth, mat)


# ---------------------------------------------------------------- build

def build_prop():
    # Idempotency: remove only this prop's own previous objects (never the stage).
    for obj in list(bpy.data.objects):
        if obj.name.startswith(PREFIX):
            bpy.data.objects.remove(obj, do_unlink=True)

    stone = make_stone_mat()
    roof_wood = make_wood_mat(
        "RoofWood",
        stops=[
            (0.0, (0.17, 0.095, 0.05, 1.0)),
            (0.32, (0.33, 0.20, 0.11, 1.0)),
            (0.58, (0.47, 0.30, 0.17, 1.0)),
            (0.82, (0.60, 0.41, 0.25, 1.0)),
            (1.0, (0.68, 0.50, 0.32, 1.0)),
        ],
        wave_scale=5.0, direction="Y", bump_strength=0.3, rough_base=0.78)
    post_wood = make_wood_mat(
        "PostWood",
        stops=[
            (0.0, (0.13, 0.085, 0.05, 1.0)),
            (0.35, (0.24, 0.16, 0.10, 1.0)),
            (0.62, (0.34, 0.23, 0.14, 1.0)),
            (0.85, (0.44, 0.31, 0.20, 1.0)),
            (1.0, (0.51, 0.37, 0.25, 1.0)),
        ],
        wave_scale=4.0, direction="X", bump_strength=0.38, rough_base=0.86)
    bucket_wood = make_bucket_mat()
    rope_mat = make_rope_mat()
    water_mat = make_water_mat()
    metal = make_metal_mat()

    # Footing: flared cone sunk below z=0 (bottom -0.09, top 0.13). UV rescaled so the
    # shared stone material reads at the same metre scale as the wall (u around x6, v in m).
    bpy.ops.mesh.primitive_cone_add(
        vertices=48, radius1=0.94, radius2=0.80, depth=0.22,
        end_fill_type="NGON", location=(0.0, 0.0, 0.02))
    footing = _finish(bpy.context.active_object, "Footing", stone)
    uv_layer = footing.data.uv_layers.active
    if uv_layer is not None:
        for loop_data in uv_layer.data:
            loop_data.uv = (loop_data.uv.x * 6.0, loop_data.uv.y * 0.22 - 0.09)

    # Coursed-stone well wall sunk into the footing, plus an overlapping coping rim.
    # Subdivided rings (96 around; wall 16 rows up / 2 across the top, rim 4 rows /
    # 2 across) + SIMPLE Subdivision level 2 in viewport and render: the modifier
    # is not applied, so the saved mesh stays small while displacement at render
    # gets ~13 mm (up) x ~11 mm (around) spacing to sink the mortar grooves.
    wall = make_ring("WellWall", 0.68, 0.52, -0.04, 0.98, stone,
                     segments=96, rows=16, radial_steps=2)
    _add_simple_subdiv(wall, level=2)
    rim = make_ring("WellRim", 0.72, 0.50, 0.90, 1.02, stone,
                    segments=96, rows=4, radial_steps=2)
    _add_simple_subdiv(rim, level=2)

    # Dark water disc seated in the bore (radius overlaps the wall inner face), below the rim.
    add_cylinder("WaterDisc", (0.0, 0.0, 0.76), 0.535, 0.04, water_mat, vertices=40)

    # Posts: shortened so NO wood runs down the outside of the stone wall. Feet end
    # at z=0.94, an 0.08 m socket into the rim top (z=1.02) -- inside the rim annulus
    # (post footprint radial extent ~0.56..0.69 m vs rim 0.50..0.72 m), so the socket
    # is hidden inside the rim top and still overlaps it for the seat checker. The
    # rim/brickwork never intersects a post. Tops stay at z=2.20 (heightened centre
    # 1.57, height 1.26): roller height, roof bearing and total height unchanged.
    add_box("PostLeft", (-0.62, 0.0, 1.57), (0.13, 0.13, 1.26), post_wood)
    add_box("PostRight", (0.62, 0.0, 1.57), (0.13, 0.13, 1.26), post_wood)

    # Pitched roof: slabs cross and overlap each other at the ridge (inner edges pass
    # the centreline), undersides overlap the ridge beam and post tops.
    roof_angle = math.radians(28.0)
    add_box("RoofSlabFront", (0.0, 0.34, 2.04), (1.76, 0.92, 0.055), roof_wood,
            rot=(-roof_angle, 0.0, 0.0))
    add_box("RoofSlabBack", (0.0, -0.34, 2.04), (1.76, 0.92, 0.055), roof_wood,
            rot=(roof_angle, 0.0, 0.0))
    add_box("RidgeBeam", (0.0, 0.0, 2.15), (1.84, 0.13, 0.11), post_wood)

    # Roller between the posts, ends entering both posts; wound rope coils on it at centre.
    add_cylinder("Roller", (0.0, 0.0, 1.62), 0.055, 1.42, post_wood,
                 rot=(0.0, math.radians(90.0), 0.0), vertices=24)
    for k, cx in enumerate((-0.035, 0.0, 0.035)):
        add_torus("RopeCoil%d" % (k + 1), (cx, 0.0, 1.62), 0.058, 0.014, rope_mat,
                  rot=(0.0, math.radians(90.0), 0.0))

    # Crank on the +X roller end: metal arm overlapping the roller end, wooden grip on the arm.
    add_box("CrankArm", (0.72, 0.0, 1.53), (0.06, 0.055, 0.22), metal)
    add_cylinder("CrankGrip", (0.83, 0.0, 1.45), 0.024, 0.20, post_wood,
                 rot=(0.0, math.radians(90.0), 0.0), vertices=16)

    # Bucket: big 14-stave wooden bucket hanging inside the bore just above the water
    # (bottom z=0.84, water top z=0.78), top and handle rising above the rim line.
    b_bot, b_top = 0.84, 1.10
    make_bucket("Bucket", b_bot, b_top, 0.135, 0.165, 0.148, 0.118, bucket_wood)
    # Dark metal bands: torus minor radius embeds into the staves at each height.
    add_torus("BucketBandLower", (0.0, 0.0, b_bot + 0.06), 0.140, 0.014, metal)
    add_torus("BucketBandUpper", (0.0, 0.0, b_bot + 0.19), 0.153, 0.014, metal)

    # Arched handle: tube segments along a semicircle in the XZ plane; the first/last
    # points duck down into the bucket side walls so the ends enter the staves.
    h_cz, h_r = b_top - 0.05, 0.16
    pts = [(-0.140, 0.0, h_cz - 0.04)]
    for k in range(9):
        a = math.pi * k / 8.0
        pts.append((h_r * math.cos(a), 0.0, h_cz + h_r * math.sin(a)))
    pts.append((0.140, 0.0, h_cz - 0.04))
    for k in range(len(pts) - 1):
        add_tube("BucketHandleSeg%d" % (k + 1), pts[k], pts[k + 1], 0.012, metal)

    # Rope: from inside the roller/coils (top z=1.66) down to the handle top (z=1.19,
    # handle apex z = h_cz + h_r = 1.21, tube radius 0.012).
    add_cylinder("Rope", (0.0, 0.0, 1.425), 0.022, 0.47, rope_mat, vertices=16)


build_prop()
