"""One-line texture maker.

Usage:
  blender -b --python one_line.py -- "weathered grey stone" [out.png]
  blender -b --python one_line.py -- --apply scene.blend "ObjectName" "rusty iron" [out.blend]

A one-line description becomes a procedural material from materials.py:
  - a material word picks the builder (wood, stone, brick, water, marble, ...)
  - a colour word tints it
  - finish words adjust it (dark, light, polished, rough, weathered, glowing, big, fine)
The default mode builds a small demo scene (bevelled cube + sphere on a ground
disc), applies the material, and renders a preview so the result is CHECKED,
not assumed. --apply mode puts the material on a named object in your scene.
"""
import bpy, math, sys, os
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import materials as M

# ---------------- prompt parsing ----------------
KINDS = [
    (('shingle', 'roof', 'shake'), 'shingle'),
    (('wood', 'plank', 'timber', 'oak', 'pine wood', 'barnwood'), 'wood'),
    (('beam',), 'beam'),
    (('stone', 'rock', 'boulder', 'cobble', 'granite'), 'stone'),
    (('stucco', 'plaster', 'adobe'), 'stucco'),
    (('brick',), 'brick'),
    (('concrete', 'cement', 'sidewalk'), 'concrete'),
    (('marble',), 'marble'),
    (('iron', 'steel', 'metal', 'cast iron'), 'iron'),
    (('brass', 'bronze'), 'brass'),
    (('copper',), 'brass'),
    (('gold', 'golden metal'), 'brass'),
    (('water', 'pond', 'lake', 'puddle'), 'water'),
    (('foliage', 'leaves', 'leaf', 'bush', 'hedge', 'ivy'), 'foliage'),
    (('grass', 'ground', 'earth', 'dirt', 'lawn', 'soil'), 'ground'),
    (('glow', 'lantern', 'lamp', 'window light', 'lit window'), 'glow'),
    (('glass',), 'glow'),
]

TINTS = {
    'red': (0.85, 0.25, 0.18), 'crimson': (0.7, 0.12, 0.16),
    'brown': (0.55, 0.36, 0.22), 'tan': (0.76, 0.60, 0.42),
    'grey': (0.52, 0.52, 0.52), 'gray': (0.52, 0.52, 0.52),
    'white': (0.95, 0.95, 0.93), 'cream': (0.92, 0.85, 0.70),
    'black': (0.16, 0.16, 0.17), 'charcoal': (0.25, 0.25, 0.27),
    'blue': (0.25, 0.42, 0.80), 'teal': (0.15, 0.55, 0.55),
    'green': (0.30, 0.62, 0.25), 'moss': (0.35, 0.55, 0.28),
    'yellow': (0.90, 0.72, 0.20), 'golden': (0.85, 0.60, 0.18),
    'orange': (0.88, 0.48, 0.16), 'rust': (0.72, 0.36, 0.16),
    'purple': (0.50, 0.32, 0.75), 'pink': (0.90, 0.55, 0.65),
    'silver': (0.75, 0.76, 0.78), 'copper': (0.80, 0.45, 0.25),
}

def parse(prompt):
    p = ' ' + prompt.lower() + ' '
    kind = 'stone'
    for words, k in KINDS:
        if any((' ' + w + ' ') in p or p.strip().startswith(w) for w in words):
            kind = k
            break
    tint = None
    for word, rgb in TINTS.items():
        if (' ' + word + ' ') in p or (' ' + word) in p:
            tint = rgb
            break
    opts = {'kind': kind, 'tint': tint, 'scale': 1.0, 'rough_shift': 0.0, 'weather': 0.0}
    if 'dark' in p or 'deep ' in p:
        if tint is not None:
            opts['tint'] = tuple(v * 0.55 for v in tint)
        else:
            opts['tint'] = (0.4, 0.4, 0.4)
    if 'light ' in p or 'pale' in p or 'bright' in p:
        if tint is not None:
            opts['tint'] = tuple(min(1.0, v * 1.5 + 0.12) for v in tint)
        else:
            opts['tint'] = (0.85, 0.85, 0.85)
    if 'polished' in p or 'shiny' in p or 'glossy' in p or 'smooth' in p:
        opts['rough_shift'] -= 0.35
    if 'rough' in p or 'matte' in p or 'dull' in p:
        opts['rough_shift'] += 0.25
    if 'weathered' in p or 'old' in p or 'worn' in p or 'aged' in p or 'rusty' in p or 'mossy' in p:
        opts['weather'] = 0.7
    if 'rusty' in p and tint is None:
        opts['tint'] = TINTS['rust']
    if 'mossy' in p and tint is None:
        opts['tint'] = TINTS['moss']
    if 'big' in p or 'large' in p or 'coarse' in p:
        opts['scale'] = 0.55
    if 'small' in p or 'fine' in p or 'tiny' in p:
        opts['scale'] = 2.2
    if 'glow' in p and kind != 'glow':
        opts['glow'] = True
    return opts

# ---------------- demo scene ----------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def demo_scene(mat):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = 32
    sc.render.resolution_x = 640
    sc.render.resolution_y = 480
    # world: soft sky so metals and water have something to reflect
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.55, 0.65, 0.80, 1)
    bg.inputs[1].default_value = 0.55
    # ground disc
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=6, fill_type='NGON', location=(0, 0, 0))
    gnd = bpy.context.object
    gm = M.build_material('ground', name='DemoGround')
    gnd.data.materials.append(gm)
    # bevelled cube
    bpy.ops.mesh.primitive_cube_add(size=1.6, location=(-1.05, 0, 0.95))
    cube = bpy.context.object
    mod = cube.modifiers.new('bev', 'BEVEL'); mod.width = 0.09; mod.segments = 3
    cube.data.materials.append(mat)
    # sphere
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.78, location=(1.05, 0.1, 0.78))
    sph = bpy.context.object
    for p in sph.data.polygons:
        p.use_smooth = True
    sph.data.materials.append(mat)
    # UVs for both (several builders read Object coords; UV keeps masks honest)
    for ob in (cube, sph):
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.uv.smart_project(angle_limit=1.15)
        bpy.ops.object.mode_set(mode='OBJECT')
    # lights
    def area(name, loc, energy, size=4.0):
        d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.shape = 'DISK'; d.size = size
        o = bpy.data.objects.new(name, d); o.location = loc
        sc.collection.objects.link(o)
        o.rotation_euler = (Vector((0, 0, 1.2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        return o
    area('Key', (-4, -4, 6), 500)
    area('Fill', (5, -2, 3), 180)
    # camera
    cd = bpy.data.cameras.new('Cam'); cd.lens = 42
    cam = bpy.data.objects.new('Cam', cd); cam.location = (0.2, -6.4, 3.1)
    sc.collection.objects.link(cam)
    cam.rotation_euler = (Vector((0, 0, 1.1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam
    return sc

def main():
    argv = sys.argv[sys.argv.index('--') + 1:]
    if not argv:
        print('usage: one_line.py -- "prompt" [out.png]  |  -- --apply scene.blend ObjectName "prompt" [out.blend]')
        return
    if argv[0] == '--apply':
        _, blend, objname, prompt = argv[0], argv[1], argv[2], argv[3]
        out = argv[4] if len(argv) > 4 else blend
        bpy.ops.wm.open_mainfile(filepath=blend)
        opts = parse(prompt)
        mat = M.build_material(opts['kind'], tint=opts['tint'], scale=opts['scale'],
                               rough_shift=opts['rough_shift'], weather=opts['weather'])
        ob = bpy.data.objects[objname]
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print('APPLIED', opts, '->', objname, 'saved', out)
        return
    prompt = argv[0]
    out = argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'previews', 'preview.png')
    opts = parse(prompt)
    reset_scene()
    mat = M.build_material(opts['kind'], tint=opts['tint'], scale=opts['scale'],
                           rough_shift=opts['rough_shift'], weather=opts['weather'])
    if opts.get('glow'):
        pr = [n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
        ename = 'Emission Color' if 'Emission Color' in pr.inputs else 'Emission'
        pr.inputs[ename].default_value = (1.0, 0.55, 0.15, 1)
        pr.inputs['Emission Strength'].default_value = 1.6
    sc = demo_scene(mat)
    sc.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print('RENDERED', opts, '->', out)

main()
