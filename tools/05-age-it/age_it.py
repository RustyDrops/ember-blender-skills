"""age_it.py - weather every material in a scene by one line.

    blender -b scene.blend --python age_it.py -- "ten years abandoned" out.blend

The line sets the intensity: lightly worn / a few years / ten years /
decades / ancient ruin. The pass is a transform, not a rebuild (the house
rule from the texture work): for each material with a Principled BSDF it
inserts an ageing chain in front of the existing colour:

  colour -> desaturate + warm-grey shift -> dirt mix (Geometry Pointiness
  as the recess proxy, broken up by noise) -> Base Color
  roughness -> raised and varied by the same dirt signal
  bump -> strengthened where a bump already exists

Metals are protected per the house rule: their roughness rises only a
whisper and no dirt mixes into the colour, or the metallic read dies.
Materials already aged by this tool (an AgeChain node present) are
skipped, so the pass never double-applies.
"""
import bpy, re, sys

LEVELS = [
    (r"lightly|slight|a little|few years|couple", 0.25),
    (r"ten years|10 years|abandoned", 0.55),
    (r"decades|twenty years|20 years|long abandoned", 0.8),
    (r"ancient|ruin|centuries", 1.0),
]
RESTORE = r"like new|brand new|restored|renovated|freshly built|newer|make it new"

def intensity_from(line):
    s = line.lower()
    if re.search(RESTORE, s):
        return -0.6
    for pat, val in LEVELS:
        if re.search(pat, s):
            return val
    return 0.5

def strip_age_chain(mat):
    """Remove an existing AgeChain and reconnect the original colour.

    Round 4: the double-apply guard made RESTORE a hard no-op on aged
    scenes (0 materials, pixel-identical render). A negative pass now
    strips the chain first, then falls through and applies itself as a
    fresh pass at the reduced state.
    Returns True if a chain was stripped.
    """
    nt = mat.node_tree
    chain = [n for n in nt.nodes if n.name.startswith("AgeChain")]
    if not chain:
        return False
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    # Walk Mix -> Tone -> original source.
    orig_socket, orig_colour = None, None
    mix = next((n for n in chain if n.name == "AgeChainMix"), None)
    tone = next((n for n in chain if n.name == "AgeChainTone"), None)
    if tone is not None and tone.inputs["Color"].links:
        src = tone.inputs["Color"].links[0].from_socket
        if src.node.name.startswith("AgeChain"):
            orig_colour = src.default_value  # AgeChainBase held the flat colour
        else:
            orig_socket = src
    for link in list(bsdf.inputs["Base Color"].links):
        nt.links.remove(link)
    if orig_socket is not None:
        nt.links.new(orig_socket, bsdf.inputs["Base Color"])
    elif orig_colour is not None:
        bsdf.inputs["Base Color"].default_value = orig_colour
    for n in chain:
        nt.nodes.remove(n)
    return True

def age_material(mat, k):
    if not mat.use_nodes:
        return False
    nt = mat.node_tree
    if any(n.name.startswith("AgeChain") for n in nt.nodes):
        if k >= 0:
            return False
        strip_age_chain(mat)
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return False
    metallic = bsdf.inputs["Metallic"].default_value
    is_metal = metallic > 0.5 or bool(bsdf.inputs["Metallic"].links)
    col_link = bsdf.inputs["Base Color"].links
    if not col_link:
        base = bsdf.inputs["Base Color"].default_value
        tex = nt.nodes.new("ShaderNodeRGB"); tex.name = "AgeChainBase"
        tex.outputs[0].default_value = base
        src = tex.outputs[0]
    else:
        src = col_link[0].from_socket
        nt.links.remove(col_link[0])
    # Material class, by name: foliage and roof get their own treatment
    # below instead of the general pass (round-2 QA fix).
    lname = mat.name.lower()
    is_foliage = any(w in lname for w in ("foliage", "grass", "plant", "stem", "groundcover", "ground_cover", "flower", "leaf"))
    is_roof = any(w in lname for w in ("roof", "shingle"))
    is_critter = any(w in lname for w in ("bird", "critter", "animal", "rabbit", "cat", "dog",
                                           "chicken", "deer", "fox", "fur", "feather", "frog", "duck"))
    if is_critter:
        # LIVING AGE (Rusty's rule, Dec 17 2026): critters do not age like
        # environmental stuff. No dirt chain, no taint, no recess grime.
        # A critter ages by looking GROWN and a little WRINKLED: slight
        # greying of the coat, a touch more roughness, bump (wrinkle)
        # strengthened. Size growth is grow.py's job (scale), not a filter.
        hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.name = "AgeChainTone"
        hs.inputs["Saturation"].default_value = 1.0 - 0.10 * k
        hs.inputs["Value"].default_value = 1.0
        nt.links.new(src, hs.inputs["Color"])
        nt.links.new(hs.outputs["Color"], bsdf.inputs["Base Color"])
        marker = nt.nodes.new("ShaderNodeRGB"); marker.name = "AgeChainLiving"
        rough = bsdf.inputs["Roughness"]
        rough.default_value = max(0.03, min(1.0, rough.default_value + 0.08 * k))
        for n in nt.nodes:
            if n.type == "BUMP":
                n.inputs["Strength"].default_value = max(0.0, min(1.0, n.inputs["Strength"].default_value * (1.0 + 0.35 * k)))
        return True
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.name = "AgeChainTone"
    # Round 2: the global tone hit is a whisper only. At 0.45/0.12 it was
    # doing most of the visible work and read as an even colour grade.
    sat_cut = 0.08 * k if is_foliage else 0.15 * k
    hs.inputs["Saturation"].default_value = 1.0 - sat_cut
    hs.inputs["Value"].default_value = 1.0 - 0.04 * k
    nt.links.new(src, hs.inputs["Color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry"); geo.name = "AgeChainGeo"
    recess = nt.nodes.new("ShaderNodeValToRGB"); recess.name = "AgeChainRecess"
    # Round 3, recalibrated for boxy geometry (was 0.30-0.56): red-dirt
    # debug proved Pointiness reads near 1 on low-poly box faces (every
    # vertex is a convex corner), so the old ramp output 0 on every wall,
    # door and foundation face. White now holds to ~0.65 and black is at
    # ~0.95: face interiors collect dirt, true edges/corners stay cleaner,
    # real cavities (pointiness < 0.65) collect it fully.
    recess.color_ramp.elements[0].position = 0.65
    recess.color_ramp.elements[0].color = (1, 1, 1, 1)
    recess.color_ramp.elements[1].position = 0.95
    recess.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(geo.outputs["Pointiness"], recess.inputs["Fac"])
    if is_foliage or is_roof:
        # Foliage dying and roof staining live on open faces, not only in
        # recesses, so their recess term is a constant: 1.0 for foliage
        # (patch noise alone decides live vs dying), 0.7 for roof.
        c = 1.0 if is_foliage else 0.7
        recess.color_ramp.elements[0].color = (c, c, c, 1)
        recess.color_ramp.elements[1].color = (c, c, c, 1)
    noise = nt.nodes.new("ShaderNodeTexNoise"); noise.name = "AgeChainNoise"
    # Round 2, second iteration: the noise is driven by world Position,
    # not per-object Generated coords. Generated made patch size depend
    # on object grouping: separate tree canopies patched nicely while the
    # single house mesh fell entirely inside one below-threshold patch
    # and got no dirt at all. World-space scale is in metres: larger
    # patches for roof, finer break-up for foliage, mid for the rest.
    noise.inputs["Scale"].default_value = 0.6 if is_roof else (1.4 if is_foliage else 0.9)
    noise.inputs["Detail"].default_value = 4.0
    tc = nt.nodes.new("ShaderNodeTexCoord"); tc.name = "AgeChainCoord"
    nt.links.new(geo.outputs["Position"], noise.inputs["Vector"])
    # Threshold the noise into distinct patches instead of a smooth wash.
    patch = nt.nodes.new("ShaderNodeValToRGB"); patch.name = "AgeChainPatch"
    patch.color_ramp.elements[0].position = 0.35
    patch.color_ramp.elements[0].color = (0, 0, 0, 1)
    patch.color_ramp.elements[1].position = 0.65
    patch.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(noise.outputs["Fac"], patch.inputs["Fac"])
    # Round 2: the dirt factor is now a plain product, recess x patch,
    # boosted and clamped. The old Mix-MULTIPLY construct returned a high
    # baseline everywhere (mix(A, A*B, recess) is ~0.4 even on clean flat
    # faces), which is why the dirt read as an even wash instead of
    # collecting in recesses. (The 5.3 Mix socket fix from round 1 is
    # superseded by this simpler, direction-correct wiring.)
    def _math(name, op, in1=None, clamp=True):
        n = nt.nodes.new("ShaderNodeMath"); n.name = name
        n.operation = op; n.use_clamp = clamp
        if in1 is not None:
            n.inputs[1].default_value = in1
        return n
    mixf = _math("AgeChainMixF", "MULTIPLY")
    nt.links.new(recess.outputs["Color"], mixf.inputs[0])
    nt.links.new(patch.outputs["Color"], mixf.inputs[1])
    # Round 4: house masonry (stucco, stone, foundation, chimney,
    # concrete) gets a much stronger dirt boost — the mechanism passed
    # in round 3 but the house read a few years old, not ten. The
    # recalibrated ramp is untouched; only this multiplier moves.
    is_masonry = any(w in lname for w in ("stucco", "stone", "foundation", "chimney", "concrete", "plaster", "brick"))
    # Round 5: roof stain boost joins masonry at 3.2 — in round 4 the
    # roof lagged the walls because its boost stayed at 1.5 out of scope.
    boost_val = 3.2 if (is_masonry or is_roof) else (1.6 if is_foliage else 1.9)
    boost = _math("AgeChainDirtBoost", "MULTIPLY", in1=boost_val * (0.4 + 0.6 * k))
    nt.links.new(mixf.outputs[0], boost.inputs[0])
    # Ground line: dirt also collects at the bottom of each object
    # (Generated Z near 0), patch-broken, independent of pointiness.
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); sep.name = "AgeChainSepZ"
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    gramp = nt.nodes.new("ShaderNodeValToRGB"); gramp.name = "AgeChainGround"
    gramp.color_ramp.elements[0].position = 0.0
    gramp.color_ramp.elements[0].color = (1, 1, 1, 1)
    gramp.color_ramp.elements[1].position = 0.28
    gramp.color_ramp.elements[1].color = (0, 0, 0, 1)
    nt.links.new(sep.outputs["Z"], gramp.inputs["Fac"])
    gmix = _math("AgeChainGroundMix", "MULTIPLY")
    nt.links.new(gramp.outputs["Color"], gmix.inputs[0])
    nt.links.new(patch.outputs["Color"], gmix.inputs[1])
    gboost = _math("AgeChainGroundBoost", "MULTIPLY", in1=0.9)
    nt.links.new(gmix.outputs[0], gboost.inputs[0])
    finalf = _math("AgeChainDirtFinal", "MAXIMUM")
    nt.links.new(boost.outputs[0], finalf.inputs[0])
    nt.links.new(gboost.outputs[0], finalf.inputs[1])
    dirt = nt.nodes.new("ShaderNodeRGB"); dirt.name = "AgeChainDirt"
    # Dying yellow-brown for foliage, dark stain for roof, soil for the rest.
    dirt_col = (0.42, 0.32, 0.10, 1.0) if is_foliage else ((0.09, 0.085, 0.075, 1.0) if is_roof else (0.16, 0.13, 0.09, 1.0))
    dirt.outputs[0].default_value = dirt_col
    # ShaderNodeMixRGB checked against Blender 5.3: inputs[0]=Fac VALUE,
    # [1]=Color1 RGBA, [2]=Color2 RGBA, outputs[0]=Color — unchanged, correct.
    mix = nt.nodes.new("ShaderNodeMixRGB"); mix.name = "AgeChainMix"
    mix.blend_type = "MIX"
    mix.inputs[0].default_value = 0.0 if is_metal else max(0.0, 0.75 * k)
    nt.links.new(hs.outputs["Color"], mix.inputs[1])
    nt.links.new(dirt.outputs[0], mix.inputs[2])
    # Restore direction (k < 0): the dirt chain is never linked in, so a
    # "like new" pass only lifts tone and polish, it adds no dirt.
    nt.links.new(finalf.outputs[0], mix.inputs[0]) if (not is_metal and k >= 0) else None
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    rough = bsdf.inputs["Roughness"]
    rough.default_value = max(0.03, min(1.0, rough.default_value + (0.06 if is_metal else 0.28) * k))
    for n in nt.nodes:
        if n.type == "BUMP":
            n.inputs["Strength"].default_value = max(0.0, min(1.0, n.inputs["Strength"].default_value * (1.0 + 0.5 * k)))
    return True

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    line = argv[0] if argv else "ten years abandoned"
    out = argv[1] if len(argv) > 1 else "aged.blend"
    k = intensity_from(line)
    done = []
    for mat in bpy.data.materials:
        if age_material(mat, k):
            done.append(mat.name)
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"AGED k={k:.2f} from '{line}': {len(done)} materials -> {out}")
    for name in done:
        print("  aged:", name)
