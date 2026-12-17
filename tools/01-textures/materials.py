"""Procedural material library, distilled from the Ember shader-kit cottage builds (v3-v7).
Every material is pure shader nodes: texture comes from nodes, never from geometry.
Rules baked in from hard lessons:
  - Masks that must hug a mesh use UV space (Object coords silently break on offset meshes: the pond bug).
  - Tint/scale/roughness are post-build transforms on the node graph, so one builder serves many looks.
"""
import bpy, math
from mathutils import Vector

def new_mat(name, base=(0.5,0.5,0.5,1), rough=0.8, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location=(900,0)
    pr = nt.nodes.new('ShaderNodeBsdfPrincipled'); pr.location=(600,0)
    pr.inputs['Base Color'].default_value = base
    pr.inputs['Roughness'].default_value = rough
    pr.inputs['Metallic'].default_value = metal
    nt.links.new(pr.outputs['BSDF'], out.inputs['Surface'])
    return m, pr

def coord_map(m, scale=(2,2,2), loc=(-900,0)):
    nt=m.node_tree
    tc=nt.nodes.new('ShaderNodeTexCoord'); tc.location=loc
    mp=nt.nodes.new('ShaderNodeMapping'); mp.location=(loc[0]+200,loc[1])
    mp.inputs['Scale'].default_value = (*scale[:3],) if len(scale)==3 else (scale[0],scale[1],scale[2])
    # Mapping Scale is vector 3
    mp.inputs['Scale'].default_value = Vector(scale)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp

def ramp(m, loc, stops):
    # stops: list (pos, (r,g,b,a))
    nt=m.node_tree; r=nt.nodes.new('ShaderNodeValToRGB'); r.location=loc
    # first two elements exist
    r.color_ramp.elements[0].position=stops[0][0]; r.color_ramp.elements[0].color=stops[0][1]
    r.color_ramp.elements[1].position=stops[-1][0]; r.color_ramp.elements[1].color=stops[-1][1]
    for pos,col in stops[1:-1]:
        e=r.color_ramp.elements.new(pos); e.color=col
    return r

def bump_link(m, pr, height_node_out, strength=0.5, dist=0.05, loc=(350,300)):
    nt=m.node_tree; b=nt.nodes.new('ShaderNodeBump'); b.location=loc
    b.inputs['Strength'].default_value=strength; b.inputs['Distance'].default_value=dist
    nt.links.new(height_node_out, b.inputs['Height'])
    nt.links.new(b.outputs['Normal'], pr.inputs['Normal'])
    return b

def noise_node(m, scale=5, detail=5, rough=0.7, distortion=0, loc=(-600,100)):
    n=m.node_tree.nodes.new('ShaderNodeTexNoise'); n.location=loc
    n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=detail
    n.inputs['Roughness'].default_value=rough
    if 'Distortion' in n.inputs: n.inputs['Distortion'].default_value=distortion
    return n

def link(m, a, b):
    m.node_tree.links.new(a,b)

def set_in(node, name, val):
    if name in node.inputs: node.inputs[name].default_value=val

# ---------- 1 WoodPlank ----------
def make_wood(name, dark=False):
    if dark:
        stops=[(0,(0.08,0.045,0.02,1)),(0.35,(0.18,0.10,0.045,1)),(0.7,(0.28,0.16,0.07,1)),(0.85,(0.09,0.05,0.02,1)),(1,(0.22,0.13,0.06,1))]
        rough_stops=[(0,(0.75,0.75,0.75,1)),(1,(0.96,0.96,0.96,1))]
        wave_scale=9; bump_s=0.95
    else:
        stops=[(0,(0.32,0.19,0.09,1)),(0.35,(0.52,0.33,0.16,1)),(0.65,(0.62,0.40,0.20,1)),(0.82,(0.36,0.21,0.10,1)),(1,(0.55,0.35,0.17,1))]
        rough_stops=[(0,(0.5,0.5,0.5,1)),(1,(0.82,0.82,0.82,1))]
        wave_scale=7; bump_s=0.7
    m,pr=new_mat(name, base=(0.5,0.3,0.15,1), rough=0.7)
    mp=coord_map(m,(0.6,1,2.5) if not dark else (0.5,1,3.0),(-900,0))
    # wave grain streaks along X (bands varying across Y -> streaks along X)
    wv=m.node_tree.nodes.new('ShaderNodeTexWave'); wv.location=(-650,120)
    wv.wave_type='BANDS'; 
    try: wv.bands_direction='Z'
    except Exception: pass
    wv.wave_profile='SIN'
    set_in(wv,'Scale',wave_scale*0.45); set_in(wv,'Distortion',2.4 if not dark else 3.2); set_in(wv,'Detail',4); set_in(wv,'Detail Scale',2.5)
    link(m, mp.outputs['Vector'], wv.inputs['Vector'])
    # noise to perturb via distortion already internal; add fine noise mix into color via ramp second
    nz=noise_node(m, scale=6, detail=6, loc=(-650,-200)); link(m, mp.outputs['Vector'], nz.inputs['Vector'])
    cr=ramp(m,(-350,150),stops); link(m,wv.outputs['Fac'],cr.inputs['Fac'])
    # darken grooves: multiply ramp with noise fac slightly using Mix? Use ramp base directly (groove stops dark)
    link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    # plank grooves: second wave larger scale sharp ramp -> bump combined
    wv2=m.node_tree.nodes.new('ShaderNodeTexWave'); wv2.location=(-650,-80)
    wv2.wave_type='BANDS'
    try: wv2.bands_direction='Z'
    except Exception: pass
    set_in(wv2,'Scale',0.55); set_in(wv2,'Distortion',0.0); set_in(wv2,'Detail',1)
    link(m,mp.outputs['Vector'],wv2.inputs['Vector'])
    # Math add wave fac + noise fac*0.4 -> bump height ; grooves emphasised by wv2
    math1=m.node_tree.nodes.new('ShaderNodeMath'); math1.operation='ADD'; math1.location=(-300,-80)
    link(m,wv2.outputs['Fac'],math1.inputs[0])
    mul=m.node_tree.nodes.new('ShaderNodeMath'); mul.operation='MULTIPLY'; mul.inputs[1].default_value=0.5; mul.location=(-450,-200)
    link(m,nz.outputs['Fac'],mul.inputs[0]); link(m,mul.outputs[0],math1.inputs[1])
    gr=ramp(m,(300,-150),rough_stops)
    # roughness driven by grain (wv fac)
    link(m,wv.outputs['Fac'],gr.inputs['Fac']); link(m,gr.outputs['Color'],pr.inputs['Roughness'])
    bump_link(m,pr,math1.outputs[0],strength=bump_s,dist=0.06 if not dark else 0.09,loc=(350,250))
    return m


# variants at different scale (copies)
def scaled_variant(src, newname, factor):
    m=src.copy(); m.name=newname
    for n in m.node_tree.nodes:
        if n.type=='MAPPING':
            s=n.inputs['Scale'].default_value
            n.inputs['Scale'].default_value=(s.x*factor,s.y*factor,s.z*factor)
    return m

# ---------- 3 StoneBlock ----------
def make_stone(name="StoneBlock"):
    m,pr=new_mat(name, base=(0.45,0.42,0.38,1), rough=0.85)
    mp=coord_map(m,(2.2,2.2,2.2),(-900,0))
    vor=m.node_tree.nodes.new('ShaderNodeTexVoronoi'); vor.location=(-650,150)
    try: vor.feature='DISTANCE_TO_EDGE'
    except Exception: pass
    set_in(vor,'Scale',1.6); set_in(vor,'Randomness',0.85)
    link(m,mp.outputs['Vector'],vor.inputs['Vector'])
    # distance output name varies: 'Distance'
    dout = vor.outputs['Distance'] if 'Distance' in vor.outputs else vor.outputs[0]
    hout = vor.outputs['Distance'] if 'Distance' in vor.outputs else vor.outputs[0]
    cr=ramp(m,(-350,150),[(0,(0.14,0.13,0.11,1)),(0.05,(0.30,0.28,0.25,1)),(0.16,(0.60,0.56,0.49,1)),(0.28,(0.50,0.46,0.40,1)),(1,(0.44,0.41,0.36,1))])
    link(m,dout,cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    nz=noise_node(m,scale=14,detail=6,loc=(-650,-150)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    # pitted bump: noise + voronoi distance
    add=m.node_tree.nodes.new('ShaderNodeMath'); add.operation='ADD'; add.location=(-300,-100)
    link(m,nz.outputs['Fac'],add.inputs[0]); link(m,hout,add.inputs[1])
    bump_link(m,pr,add.outputs[0],strength=0.85,dist=0.07,loc=(350,250))
    rr=ramp(m,(300,-200),[(0,(0.65,0.65,0.65,1)),(1,(0.95,0.95,0.95,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    return m

# ---------- 4 StuccoCream ----------
def make_stucco():
    m,pr=new_mat("StuccoCream",base=(0.90,0.85,0.74,1),rough=0.9)
    mp=coord_map(m,(3,3,3))
    nz=noise_node(m,scale=16,detail=5,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    cr=ramp(m,(-350,100),[(0,(0.72,0.65,0.52,1)),(0.5,(0.90,0.85,0.72,1)),(1,(0.80,0.74,0.60,1))])
    link(m,nz.outputs['Fac'],cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    bump_link(m,pr,nz.outputs['Fac'],strength=0.5,dist=0.04,loc=(350,200))
    rr=ramp(m,(300,-150),[(0,(0.78,0.78,0.78,1)),(1,(0.96,0.96,0.96,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    return m

# ---------- 5 RoofShingle (shader only) ----------
def make_shingle():
    m,pr=new_mat("RoofShingle",base=(0.35,0.30,0.28,1),rough=0.75)
    mp=coord_map(m,(0.95,0.95,0.95),(-900,0)); mp.inputs['Rotation'].default_value=(math.radians(90),0,0)
    br=m.node_tree.nodes.new('ShaderNodeTexBrick'); br.location=(-650,150)
    set_in(br,'Scale',1.5); set_in(br,'Mortar Size',0.02); set_in(br,'Mortar Smooth',0.08)
    set_in(br,'Bias',0.0); set_in(br,'Brick Width',0.50); set_in(br,'Row Height',0.24)
    # colors inputs if exist
    try:
        br.inputs['Color1'].default_value=(0.32,0.28,0.26,1)
        br.inputs['Color2'].default_value=(0.42,0.36,0.30,1)
        br.inputs['Mortar'].default_value=(0.18,0.16,0.14,1)
    except Exception: pass
    try: br.offset=0.5; br.offset_frequency=2
    except Exception: pass
    link(m,mp.outputs['Vector'],br.inputs['Vector'])
    cr=ramp(m,(-350,150),[(0,(0.13,0.11,0.10,1)),(0.45,(0.25,0.20,0.17,1)),(0.7,(0.19,0.22,0.25,1)),(1,(0.12,0.10,0.09,1))])
    # Brick Fac: mortar etc
    link(m,br.outputs['Fac'],cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    nz=noise_node(m,scale=10,detail=5,loc=(-650,-150)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    add=m.node_tree.nodes.new('ShaderNodeMath'); add.operation='MULTIPLY'; add.inputs[1].default_value=0.9; add.location=(-450,-50)
    link(m,br.outputs['Fac'],add.inputs[0])
    bump_link(m,pr,add.outputs[0],strength=1.0,dist=0.08,loc=(350,250))
    rr=ramp(m,(300,-200),[(0,(0.55,0.55,0.55,1)),(1,(0.9,0.9,0.9,1))])
    link(m,br.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    return m

# ---------- 6 IronMetal ----------
def make_iron():
    m,pr=new_mat("IronMetal",base=(0.16,0.16,0.17,1),rough=0.35,metal=1.0)
    mp=coord_map(m,(4,4,4))
    nz=noise_node(m,scale=9,detail=6,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    # scratch wave
    wv=m.node_tree.nodes.new('ShaderNodeTexWave'); wv.location=(-650,-120); wv.wave_type='BANDS'
    try: wv.bands_direction='X'
    except Exception: pass
    set_in(wv,'Scale',18); set_in(wv,'Distortion',4); set_in(wv,'Detail',3)
    link(m,mp.outputs['Vector'],wv.inputs['Vector'])
    cr=ramp(m,(-350,100),[(0,(0.16,0.16,0.17,1)),(0.7,(0.30,0.30,0.31,1)),(1,(0.20,0.20,0.21,1))])
    link(m,nz.outputs['Fac'],cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    # roughness base ~0.35 driven by noise+wave
    add=m.node_tree.nodes.new('ShaderNodeMath'); add.operation='ADD'; add.location=(-350,-100)
    link(m,nz.outputs['Fac'],add.inputs[0]); link(m,wv.outputs['Fac'],add.inputs[1])
    rr=ramp(m,(100,-200),[(0,(0.22,0.22,0.22,1)),(0.5,(0.35,0.35,0.35,1)),(1,(0.52,0.52,0.52,1))])
    link(m,add.outputs[0],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    bump_link(m,pr,wv.outputs['Fac'],strength=0.35,dist=0.03,loc=(350,200))
    pr.inputs['Metallic'].default_value=1.0
    return m

# ---------- 7 BrassWarm ----------
def make_brass():
    m,pr=new_mat("BrassWarm",base=(0.72,0.48,0.16,1),rough=0.22,metal=1.0)
    mp=coord_map(m,(3,3,3))
    nz=noise_node(m,scale=7,detail=5,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    cr=ramp(m,(-350,100),[(0,(0.42,0.24,0.04,1)),(0.5,(0.72,0.46,0.11,1)),(1,(0.58,0.35,0.07,1))])
    link(m,nz.outputs['Fac'],cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    rr=ramp(m,(100,-150),[(0,(0.09,0.09,0.09,1)),(0.5,(0.17,0.17,0.17,1)),(1,(0.28,0.28,0.28,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    bump_link(m,pr,nz.outputs['Fac'],strength=0.18,dist=0.02,loc=(350,200))
    pr.inputs['Metallic'].default_value=1.0
    return m

# ---------- 8 WindowGlow ----------
def make_glow():
    m,pr=new_mat("WindowGlow",base=(0.25,0.12,0.02,1),rough=0.3)
    mp=coord_map(m,(2,2,2))
    nz=noise_node(m,scale=4,detail=3,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    cr=ramp(m,(-350,100),[(0,(1.0,0.42,0.04,1)),(1,(1.0,0.60,0.12,1))])
    link(m,nz.outputs['Fac'],cr.inputs['Fac'])
    # Emission color input name in 5.x
    ename='Emission Color' if 'Emission Color' in pr.inputs else 'Emission'
    link(m,cr.outputs['Color'],pr.inputs[ename])
    pr.inputs['Emission Strength'].default_value=3.2
    link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    rr=ramp(m,(100,-150),[(0,(0.2,0.2,0.2,1)),(1,(0.45,0.45,0.45,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    bump_link(m,pr,nz.outputs['Fac'],strength=0.08,dist=0.01,loc=(350,200))
    return m

# ---------- 9 WaterGloss ----------
def make_water():
    # V4-D4 fix: diagnosis v1-v3: very dark base + mirror roughness (0.03-0.26) reflected dark
    # dusk world = black; ripple features ~2.5cm denoised away at hero distance; perfect ellipse rim.
    # Fix: lighter blue base, Fresnel sky tint at grazing, roughness 0.12-0.38, two ripple scales
    # (medium ~8cm lobes + fine ~2-3cm), wider noise-perturbed soft alpha rim, softer coat.
    m,pr=new_mat("WaterGloss",base=(0.07,0.22,0.28,1),rough=0.22)
    mp=coord_map(m,(5,5,5))
    # medium lobes (~8cm: mapping 5 x noise scale 2.2 ~= 11/m) drive colour + bump
    nz_med=noise_node(m,scale=2.2,detail=4,loc=(-650,250)); link(m,mp.outputs['Vector'],nz_med.inputs['Vector'])
    # fine ripple (~2-3cm: mapping 5 x noise scale 7 ~= 35/m)
    nz=noise_node(m,scale=7,detail=5,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    cr=ramp(m,(-350,250),[(0,(0.05,0.17,0.23,1)),(0.5,(0.08,0.24,0.31,1)),(1,(0.13,0.34,0.41,1))])
    link(m,nz_med.outputs['Fac'],cr.inputs['Fac'])
    # Fresnel sky tint: mix base toward lighter sky blue at grazing angles so dusk never goes black
    fres=m.node_tree.nodes.new('ShaderNodeFresnel'); fres.location=(-350,-80)
    try: fres.inputs['IOR'].default_value=1.33
    except Exception: pass
    fmul=m.node_tree.nodes.new('ShaderNodeMath'); fmul.operation='MULTIPLY'; fmul.location=(-200,-80); fmul.inputs[1].default_value=0.75
    link(m,fres.outputs['Fac'],fmul.inputs[0])
    sky=m.node_tree.nodes.new('ShaderNodeMixRGB'); sky.blend_type='MIX'; sky.location=(-80,180); sky.inputs['Fac'].default_value=0.0
    link(m,fmul.outputs[0],sky.inputs['Fac'])
    link(m,cr.outputs['Color'],sky.inputs[1]); sky.inputs[2].default_value=(0.30,0.48,0.66,1)
    link(m,sky.outputs['Color'],pr.inputs['Base Color'])
    rr=ramp(m,(100,-150),[(0,(0.12,0.12,0.12,1)),(1,(0.38,0.38,0.38,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    # ripple height: medium noise lobes + coarse distorted wave rings (scale 2.5 x mapping 5 ~= 12/m, ~8cm) + fine noise
    wv=m.node_tree.nodes.new('ShaderNodeTexWave'); wv.location=(-650,-350); wv.wave_type='RINGS'
    try: wv.rings_direction='Z'
    except Exception: pass
    set_in(wv,'Scale',2.5); set_in(wv,'Distortion',4); set_in(wv,'Detail',3); set_in(wv,'Detail Scale',2.0)
    link(m,mp.outputs['Vector'],wv.inputs['Vector'])
    hmed=m.node_tree.nodes.new('ShaderNodeMath'); hmed.operation='MULTIPLY'; hmed.location=(-450,0); hmed.inputs[1].default_value=0.7
    link(m,nz_med.outputs['Fac'],hmed.inputs[0])
    hwav=m.node_tree.nodes.new('ShaderNodeMath'); hwav.operation='MULTIPLY'; hwav.location=(-450,-250); hwav.inputs[1].default_value=0.0  # V5 fix (Rusty): rings read as a fingerprint from above; noise-only ripple
    link(m,wv.outputs['Fac'],hwav.inputs[0])
    hadd=m.node_tree.nodes.new('ShaderNodeMath'); hadd.operation='ADD'; hadd.location=(100,-100)
    link(m,hmed.outputs[0],hadd.inputs[0]); link(m,hwav.outputs[0],hadd.inputs[1])
    hadd2=m.node_tree.nodes.new('ShaderNodeMath'); hadd2.operation='ADD'; hadd2.location=(220,-100)
    link(m,hadd.outputs[0],hadd2.inputs[0])
    hfine=m.node_tree.nodes.new('ShaderNodeMath'); hfine.operation='MULTIPLY'; hfine.location=(100,-250); hfine.inputs[1].default_value=0.5
    link(m,nz.outputs['Fac'],hfine.inputs[0]); link(m,hfine.outputs[0],hadd2.inputs[1])
    bump_link(m,pr,hadd2.outputs[0],strength=1.0,dist=0.04,loc=(350,200))
    # V5 Batch B (DIAGNOSIS.md proven): radial alpha in UV space, origin-proof.
    # normalized = (UV-0.5)*2 on both axes; length 0 at centre, 1 at rim.
    # Rim perturbation (rfac below) and 0.70-0.98 alpha ramp unchanged; nothing else changes.
    tc2=m.node_tree.nodes.new('ShaderNodeTexCoord'); tc2.location=(-900,-600)
    vlen=m.node_tree.nodes.new('ShaderNodeVectorMath'); vlen.operation='LENGTH'; vlen.location=(-500,-600)
    sepw=m.node_tree.nodes.new('ShaderNodeSeparateXYZ'); sepw.location=(-700,-700)
    combw=m.node_tree.nodes.new('ShaderNodeCombineXYZ'); combw.location=(-560,-650)
    subx=m.node_tree.nodes.new('ShaderNodeMath'); subx.operation='SUBTRACT'; subx.location=(-700,-780); subx.inputs[1].default_value=0.5; link(m,sepw.outputs['X'],subx.inputs[0])
    suby=m.node_tree.nodes.new('ShaderNodeMath'); suby.operation='SUBTRACT'; suby.location=(-700,-880); suby.inputs[1].default_value=0.5; link(m,sepw.outputs['Y'],suby.inputs[0])
    mx=m.node_tree.nodes.new('ShaderNodeMath'); mx.operation='MULTIPLY'; mx.location=(-620,-780); mx.inputs[1].default_value=2.0; link(m,subx.outputs[0],mx.inputs[0])
    my=m.node_tree.nodes.new('ShaderNodeMath'); my.operation='MULTIPLY'; my.location=(-620,-880); my.inputs[1].default_value=2.0; link(m,suby.outputs[0],my.inputs[0])
    link(m,tc2.outputs['UV'],sepw.inputs['Vector'])
    link(m,mx.outputs[0],combw.inputs['X']); link(m,my.outputs[0],combw.inputs['Y'])
    combw.inputs['Z'].default_value=0.0
    link(m,combw.outputs['Vector'],vlen.inputs[0])
    # radius factor 1.08 - 0.18*medium_noise (0.90..1.08), applied to normalised length
    rinv=m.node_tree.nodes.new('ShaderNodeMath'); rinv.operation='MULTIPLY'; rinv.location=(-620,-500); rinv.inputs[1].default_value=-0.18
    link(m,nz_med.outputs['Fac'],rinv.inputs[0])
    rfac=m.node_tree.nodes.new('ShaderNodeMath'); rfac.operation='ADD'; rfac.location=(-500,-500); rfac.inputs[1].default_value=1.08
    # note: ADD inputs are (value, value); link rinv into input 0
    # (remove default confusion by re-linking)
    link(m,rinv.outputs[0],rfac.inputs[0])
    rlen=m.node_tree.nodes.new('ShaderNodeMath'); rlen.operation='MULTIPLY'; rlen.location=(-350,-560)
    link(m,vlen.outputs['Value'],rlen.inputs[0]); link(m,rfac.outputs[0],rlen.inputs[1])
    aramp=ramp(m,(-180,-620),[(0,(1,1,1,1)),(0.70,(1,1,1,1)),(0.98,(0,0,0,1))])
    link(m,rlen.outputs[0],aramp.inputs['Fac'])
    bw2=m.node_tree.nodes.new('ShaderNodeRGBToBW'); bw2.location=(-80,-620); link(m,aramp.outputs['Color'],bw2.inputs['Color'])
    link(m,bw2.outputs['Val'],pr.inputs['Alpha'])
    try: m.blend_method='BLEND'
    except Exception: pass
    set_in(pr,'Coat Weight',0.35); set_in(pr,'Coat Roughness',0.25)
    set_in(pr,'Specular IOR Level',0.7)
    return m

# ---------- 10 FoliageGreen ----------
def make_foliage():
    m,pr=new_mat("FoliageGreen",base=(0.15,0.32,0.10,1),rough=0.8)
    mp=coord_map(m,(4,4,4))
    nz=noise_node(m,scale=9,detail=6,loc=(-650,100)); link(m,mp.outputs['Vector'],nz.inputs['Vector'])
    cr=ramp(m,(-350,100),[(0,(0.025,0.09,0.02,1)),(0.45,(0.06,0.19,0.045,1)),(0.75,(0.11,0.28,0.07,1)),(1,(0.04,0.13,0.03,1))])
    link(m,nz.outputs['Fac'],cr.inputs['Fac']); link(m,cr.outputs['Color'],pr.inputs['Base Color'])
    rr=ramp(m,(300,-150),[(0,(0.65,0.65,0.65,1)),(1,(0.92,0.92,0.92,1))])
    link(m,nz.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    bump_link(m,pr,nz.outputs['Fac'],strength=0.5,dist=0.04,loc=(350,200))
    set_in(pr,'Sheen Weight',0.25); set_in(pr,'Sheen Roughness',0.6)
    try: pr.inputs['Sheen Color'].default_value=(0.3,0.5,0.2,1)
    except Exception: pass
    set_in(pr,'Specular IOR Level',0.6)
    return m

# V4-D1 ground cover (new material; replaces flat grey GroundGravel on the ground plane only)
def make_ground_cover():
    m,pr=new_mat("GroundCover",base=(0.16,0.26,0.10,1),rough=0.92)
    mp=coord_map(m,(1,1,1),(-900,0))  # metric Object coords (plane at origin: 1 unit = 1 m)
    # large soft blotches (~1.5-2 m)
    nz_big=noise_node(m,scale=0.55,detail=4,loc=(-650,150)); link(m,mp.outputs['Vector'],nz_big.inputs['Vector'])
    # medium patches (~0.3 m)
    nz_med=noise_node(m,scale=3.0,detail=5,loc=(-650,-50)); link(m,mp.outputs['Vector'],nz_med.inputs['Vector'])
    # fine grain (~2-3 cm)
    nz_fine=noise_node(m,scale=38,detail=4,loc=(-650,-300)); link(m,mp.outputs['Vector'],nz_fine.inputs['Vector'])
    # base: earth <-> grass from large blotches
    cr=ramp(m,(-350,150),[(0,(0.20,0.16,0.10,1)),(0.38,(0.27,0.24,0.13,1)),(0.55,(0.16,0.28,0.09,1)),(0.8,(0.12,0.24,0.07,1)),(1,(0.19,0.31,0.11,1))])
    link(m,nz_big.outputs['Fac'],cr.inputs['Fac'])
    # medium patch multiply (dry/worn patches darken)
    medr=ramp(m,(-350,-50),[(0,(0.72,0.72,0.68,1)),(0.5,(1.0,1.0,0.96,1)),(1,(0.82,0.84,0.74,1))])
    link(m,nz_med.outputs['Fac'],medr.inputs['Fac'])
    mix1=m.node_tree.nodes.new('ShaderNodeMixRGB'); mix1.blend_type='MULTIPLY'; mix1.location=(-100,80); mix1.inputs['Fac'].default_value=1.0
    link(m,cr.outputs['Color'],mix1.inputs[1]); link(m,medr.outputs['Color'],mix1.inputs[2])
    # fine grain multiply
    finer=ramp(m,(-350,-300),[(0,(0.78,0.78,0.78,1)),(1,(1.08,1.08,1.08,1))])
    link(m,nz_fine.outputs['Fac'],finer.inputs['Fac'])
    mix2=m.node_tree.nodes.new('ShaderNodeMixRGB'); mix2.blend_type='MULTIPLY'; mix2.location=(120,80); mix2.inputs['Fac'].default_value=1.0
    link(m,mix1.outputs['Color'],mix2.inputs[1]); link(m,finer.outputs['Color'],mix2.inputs[2])
    # V5 Batch C4: soft procedural contact masks in GroundCover only (no new geometry).
    # Object coords here are world metres (ground plane at origin, mapping scale 1).

    def _gn(typ,op=None,loc=(0,0),bval=None):
        n=m.node_tree.nodes.new(typ); n.location=loc
        if op: n.operation=op
        if bval is not None: n.inputs[1].default_value=bval
        return n
    def _gl(a,b): m.node_tree.links.new(a,b)
    def _band(sock,stops,loc):
        r=_gn('ShaderNodeValToRGB',None,loc); _gl(sock,r.inputs['Fac'])
        els=r.color_ramp.elements
        els[0].position,els[0].color=stops[0][0],(*stops[0][1],1)
        els[1].position,els[1].color=stops[-1][0],(*stops[-1][1],1)
        for pos,col in stops[1:-1]:
            e=els.new(pos); e.color=(*col,1)
        bw=_gn('ShaderNodeRGBToBW',None,(loc[0]+140,loc[1]-60)); _gl(r.outputs['Color'],bw.inputs['Color'])
        return bw.outputs['Val']
    def _dist(cx,cy,loc,ex=1.0,ey=1.0):
        dx=_gn('ShaderNodeMath','SUBTRACT',loc,bval=cx); _gl(sepg.outputs['X'],dx.inputs[0])
        dy=_gn('ShaderNodeMath','SUBTRACT',(loc[0],loc[1]-90),bval=cy); _gl(sepg.outputs['Y'],dy.inputs[0])
        sx=_gn('ShaderNodeMath','MULTIPLY',(loc[0]+110,loc[1])); sx.inputs[1].default_value=ex; _gl(dx.outputs[0],sx.inputs[0])
        sy=_gn('ShaderNodeMath','MULTIPLY',(loc[0]+110,loc[1]-90)); sy.inputs[1].default_value=ey; _gl(dy.outputs[0],sy.inputs[0])
        x2=_gn('ShaderNodeMath','MULTIPLY',(loc[0]+220,loc[1])); _gl(sx.outputs[0],x2.inputs[0]); _gl(sx.outputs[0],x2.inputs[1])
        y2=_gn('ShaderNodeMath','MULTIPLY',(loc[0]+220,loc[1]-90)); _gl(sy.outputs[0],y2.inputs[0]); _gl(sy.outputs[0],y2.inputs[1])
        ad=_gn('ShaderNodeMath','ADD',(loc[0]+330,loc[1]-45)); _gl(x2.outputs[0],ad.inputs[0]); _gl(y2.outputs[0],ad.inputs[1])
        sq=_gn('ShaderNodeMath','SQRT',(loc[0]+430,loc[1]-45)); _gl(ad.outputs[0],sq.inputs[0]); return sq.outputs[0]
    sepg=m.node_tree.nodes.new('ShaderNodeSeparateXYZ'); sepg.location=(-700,-700); _gl(mp.outputs['Vector'],sepg.inputs['Vector'])
    # 1) earthier thin zone along foundation front (front face y=0.50, x -0.05..2.15; strip y~0.30-0.50)
    myb=_band(sepg.outputs['Y'],[(0.08,(0,0,0)),(0.30,(1,1,1)),(0.50,(1,1,1)),(0.64,(0,0,0))],(-500,-700))
    mxb=_band(sepg.outputs['X'],[(-0.45,(0,0,0)),(-0.10,(1,1,1)),(2.15,(1,1,1)),(2.55,(0,0,0))],(-500,-880))
    fm=_gn('ShaderNodeMath','MULTIPLY',(-160,-760)); _gl(myb,fm.inputs[0]); _gl(mxb,fm.inputs[1])
    ff=_gn('ShaderNodeMath','MULTIPLY',(-60,-760),bval=0.55); _gl(fm.outputs[0],ff.inputs[0])
    mixf=m.node_tree.nodes.new('ShaderNodeMixRGB'); mixf.blend_type='MIX'; mixf.location=(180,120)
    _gl(ff.outputs[0],mixf.inputs['Fac']); _gl(mix2.outputs['Color'],mixf.inputs[1]); mixf.inputs[2].default_value=(0.34,0.26,0.14,1)
    # 2) subtle wear around path stones + doorstep (centres incl. adjusted stone0 and doorstep)
    wear=None; wy=-1150
    for (cx,cy) in [(0.42,-0.06),(0.30,-0.42),(0.48,-1.02),(0.34,-1.62),(0.46,-2.22),(0.43,0.30)]:
        dd=_dist(cx,cy,(-900,wy))
        mm=_band(dd,[(0.0,(1,1,1)),(0.30,(0.9,0.9,0.9)),(0.58,(0,0,0))],(-320,wy))
        if wear is None: wear=mm
        else:
            mx2=_gn('ShaderNodeMath','MAXIMUM',(-180,wy)); _gl(wear,mx2.inputs[0]); _gl(mm,mx2.inputs[1]); wear=mx2.outputs[0]
        wy-=170
    wf=_gn('ShaderNodeMath','MULTIPLY',(40,-1150),bval=0.38); _gl(wear,wf.inputs[0])
    mixw=m.node_tree.nodes.new('ShaderNodeMixRGB'); mixw.blend_type='MIX'; mixw.location=(300,40)
    _gl(wf.outputs[0],mixw.inputs['Fac']); _gl(mixf.outputs['Color'],mixw.inputs[1]); mixw.inputs[2].default_value=(0.36,0.29,0.17,1)
    # 3) darker damp ring adjacent to puddle (centre 1.60,-0.17; elliptical radii 0.95x0.48 -> ring at ~1.18x0.62)
    pd=_dist(1.60,-0.17,(-900,-300),ex=1/1.18,ey=1/0.62)
    pm=_band(pd,[(0.55,(0,0,0)),(1.05,(1,1,1)),(1.55,(0.65,0.65,0.65)),(2.30,(0,0,0))],(-260,-300))  # V5 fix: wider feather so the ring blends
    pf=_gn('ShaderNodeMath','MULTIPLY',(80,-300),bval=0.45)  # V5 fix: weaker damp ring; _gl(pm,pf.inputs[0])
    mixp=m.node_tree.nodes.new('ShaderNodeMixRGB'); mixp.blend_type='MIX'; mixp.location=(420,-40)
    _gl(pf.outputs[0],mixp.inputs['Fac']); _gl(mixw.outputs['Color'],mixp.inputs[1]); mixp.inputs[2].default_value=(0.07,0.10,0.05,1)
    link(m,mixp.outputs['Color'],pr.inputs['Base Color'])
    rr=ramp(m,(300,-150),[(0,(0.82,0.82,0.82,1)),(1,(0.98,0.98,0.98,1))])
    link(m,nz_fine.outputs['Fac'],rr.inputs['Fac']); link(m,rr.outputs['Color'],pr.inputs['Roughness'])
    # gentle bump: medium + fine grain
    hadd=m.node_tree.nodes.new('ShaderNodeMath'); hadd.operation='ADD'; hadd.location=(100,-250)
    link(m,nz_med.outputs['Fac'],hadd.inputs[0])
    hf=m.node_tree.nodes.new('ShaderNodeMath'); hf.operation='MULTIPLY'; hf.location=(-100,-350); hf.inputs[1].default_value=0.5
    link(m,nz_fine.outputs['Fac'],hf.inputs[0]); link(m,hf.outputs[0],hadd.inputs[1])
    bump_link(m,pr,hadd.outputs[0],strength=0.45,dist=0.03,loc=(350,200))
    set_in(pr,'Specular IOR Level',0.3)
    return m
gm=make_ground_cover()


# ================= v2 HOUSE APPLICATION SYSTEM =================
from mathutils import Matrix, Euler
import json

# ---------- post-build transforms (one builder, many looks) ----------
def _ramps(m):
    return [n for n in m.node_tree.nodes if n.type == 'VALTORGB']

def _principled(m):
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            return n
    return None

def apply_tint(m, tint, strength=1.0):
    """Multiply every colour-ramp stop by tint (r,g,b), lerped by strength.
    The base-colour ramp carries the look. Metals and stucco take a gentler tint."""
    pr = _principled(m)
    # find the ramp feeding Base Color by following the link
    target = None
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB':
            for o in n.outputs:
                for lk in o.links:
                    if lk.to_node.type == 'BSDF_PRINCIPLED' and lk.to_socket.name == 'Base Color':
                        target = n
    ramps = [target] if target is not None else _ramps(m)[:1]
    for r in ramps:
        if r is None:
            continue
        for e in r.color_ramp.elements:
            c = e.color
            t = (min(1.0, c[0]*tint[0]*2.2), min(1.0, c[1]*tint[1]*2.2), min(1.0, c[2]*tint[2]*2.2))
            e.color = (c[0] + (t[0]-c[0])*strength, c[1] + (t[1]-c[1])*strength, c[2] + (t[2]-c[2])*strength, c[3])
    return m

def apply_scale(m, factor):
    for n in m.node_tree.nodes:
        if n.type == 'MAPPING':
            s = n.inputs['Scale'].default_value
            n.inputs['Scale'].default_value = (s.x*factor, s.y*factor, s.z*factor)
    return m

def apply_rough_shift(m, shift):
    """Shift the roughness ramp (the one feeding Principled Roughness) by shift (-1..1)."""
    pr = _principled(m)
    if pr is None:
        return m
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB':
            for o in n.outputs:
                for lk in o.links:
                    if lk.to_node.type == 'BSDF_PRINCIPLED' and lk.to_socket.name == 'Roughness':
                        for e in n.color_ramp.elements:
                            c = e.color
                            v = max(0.03, min(1.0, c[0] + shift))
                            e.color = (v, v, v, c[3])
    if not pr.inputs['Roughness'].links:
        pr.inputs['Roughness'].default_value = max(0.03, min(1.0, pr.inputs['Roughness'].default_value + shift))
    return m

def apply_weathering(m, amount=0.5):
    """More bump, more roughness, slightly desaturated: reads as age and wear."""
    for n in m.node_tree.nodes:
        if n.type == 'BUMP':
            n.inputs['Strength'].default_value = min(1.0, n.inputs['Strength'].default_value * (1.0 + amount))
    apply_rough_shift(m, 0.18 * amount * 2)
    return m

# ---------- three extra builders in the same house style ----------
def make_brick(name="BrickWall"):
    m, pr = new_mat(name, base=(0.45, 0.22, 0.14, 1), rough=0.85)
    mp = coord_map(m, (1.1, 1.1, 1.1)); mp.inputs['Rotation'].default_value = (math.radians(90), 0, 0)
    br = m.node_tree.nodes.new('ShaderNodeTexBrick'); br.location = (-650, 150)
    set_in(br, 'Scale', 1.4); set_in(br, 'Mortar Size', 0.015); set_in(br, 'Mortar Smooth', 0.06)
    set_in(br, 'Brick Width', 0.46); set_in(br, 'Row Height', 0.17)
    try:
        br.offset = 0.5; br.offset_frequency = 2
    except Exception:
        pass
    link(m, mp.outputs['Vector'], br.inputs['Vector'])
    # Fac (0 at mortar, 1 at brick heart) through a ramp: dark mortar, warm varied brick.
    cr = ramp(m, (-350, 150), [(0, (0.30, 0.27, 0.24, 1)), (0.25, (0.26, 0.10, 0.05, 1)), (0.6, (0.34, 0.13, 0.06, 1)), (1, (0.28, 0.11, 0.05, 1))])
    link(m, br.outputs['Fac'], cr.inputs['Fac'])
    deep = m.node_tree.nodes.new('ShaderNodeMixRGB'); deep.blend_type = 'MULTIPLY'; deep.location = (-80, 150)
    deep.inputs['Fac'].default_value = 1.0; deep.inputs[2].default_value = (0.42, 0.13, 0.07, 1)
    link(m, cr.outputs['Color'], deep.inputs[1]); link(m, deep.outputs['Color'], pr.inputs['Base Color'])
    nz = noise_node(m, scale=12, detail=5, loc=(-650, -150)); link(m, mp.outputs['Vector'], nz.inputs['Vector'])
    bump_link(m, pr, br.outputs['Fac'], strength=0.9, dist=0.05, loc=(350, 250))
    return m

def make_concrete(name="Concrete"):
    m, pr = new_mat(name, base=(0.55, 0.55, 0.54, 1), rough=0.92)
    mp = coord_map(m, (2.5, 2.5, 2.5))
    nz = noise_node(m, scale=7, detail=6, loc=(-650, 100)); link(m, mp.outputs['Vector'], nz.inputs['Vector'])
    nz2 = noise_node(m, scale=30, detail=4, loc=(-650, -200)); link(m, mp.outputs['Vector'], nz2.inputs['Vector'])
    cr = ramp(m, (-350, 100), [(0, (0.42, 0.42, 0.41, 1)), (0.5, (0.56, 0.56, 0.55, 1)), (1, (0.50, 0.50, 0.49, 1))])
    link(m, nz.outputs['Fac'], cr.inputs['Fac']); link(m, cr.outputs['Color'], pr.inputs['Base Color'])
    add = m.node_tree.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.location = (-300, -100)
    link(m, nz.outputs['Fac'], add.inputs[0]); link(m, nz2.outputs['Fac'], add.inputs[1])
    bump_link(m, pr, add.outputs[0], strength=0.4, dist=0.03, loc=(350, 200))
    return m

def make_marble(name="Marble"):
    m, pr = new_mat(name, base=(0.92, 0.92, 0.90, 1), rough=0.15)
    mp = coord_map(m, (1.6, 1.6, 1.6))
    wv = noise_node(m, scale=2.6, detail=7, rough=0.9, distortion=1.6, loc=(-650, 100))
    cr = ramp(m, (-350, 100), [(0, (0.93, 0.93, 0.91, 1)), (0.38, (0.95, 0.95, 0.93, 1)), (0.47, (0.42, 0.42, 0.45, 1)), (0.52, (0.22, 0.22, 0.25, 1)), (0.58, (0.90, 0.90, 0.88, 1)), (1, (0.94, 0.94, 0.92, 1))])
    link(m, wv.outputs['Fac'], cr.inputs['Fac']); link(m, cr.outputs['Color'], pr.inputs['Base Color'])
    bump_link(m, pr, wv.outputs['Fac'], strength=0.12, dist=0.01, loc=(350, 200))
    return m

# ---------- registry: one entry point ----------
BUILDERS = {
    'wood':      lambda name: make_wood(name, dark=False),
    'beam':      lambda name: make_wood(name, dark=True),
    'stone':     lambda name: make_stone(name),
    'stucco':    lambda name: make_stucco(),
    'shingle':   lambda name: make_shingle(),
    'iron':      lambda name: make_iron(),
    'brass':     lambda name: make_brass(),
    'glow':      lambda name: make_glow(),
    'water':     lambda name: make_water(),
    'foliage':   lambda name: make_foliage(),
    'ground':    lambda name: make_ground_cover(),
    'brick':     lambda name: make_brick(name),
    'concrete':  lambda name: make_concrete(name),
    'marble':    lambda name: make_marble(name),
}

def build_material(kind, name=None, tint=None, scale=1.0, rough_shift=0.0, weather=0.0):
    """Build one material by kind with optional look transforms. Returns the material."""
    name = name or (kind.capitalize() + "Mat")
    m = BUILDERS[kind](name)
    m.name = name
    if scale != 1.0:
        apply_scale(m, scale)
    if tint is not None:
        strength = 0.5 if kind in ('iron', 'brass') else (0.55 if kind == 'stucco' else 1.0)
        apply_tint(m, tint, strength)
    if rough_shift:
        apply_rough_shift(m, rough_shift)
    if weather:
        if kind in ('iron', 'brass'):
            # metals: keep the sheen, weather the bump only (full weathering reads as clay)
            for n in m.node_tree.nodes:
                if n.type == 'BUMP':
                    n.inputs['Strength'].default_value = min(1.0, n.inputs['Strength'].default_value * 1.5)
            apply_rough_shift(m, 0.08)
        else:
            apply_weathering(m, weather)
    return m
