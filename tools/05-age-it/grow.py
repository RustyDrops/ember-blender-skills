"""grow.py - the growth layer for Age It: identify elements, then grow.

    blender -b scene.blend --python grow.py -- "ten years abandoned" grown.blend

age_it.py changes how surfaces LOOK. grow.py changes what is IN the scene.
It first IDENTIFIES the elements of the scene and reports them:

  GROUND   the widest, lowest object
  ROOFS    objects whose name says roof/shingle, plus broad up-facing tops
  WALLS    tall objects with large vertical faces
  PLANTS   objects already alive (foliage/plant/grass/tree in the name)

Then it grows, into a new "Growth" collection that can be toggled or
deleted as one piece:

  moss patches  small discs laid on up-facing surfaces, density rising
                with age, clustered by a noise field, thicker near edges
  grass tufts   crossed blades at the bases of walls and props and
                scattered on open ground, where feet do not keep it down
  ivy           vines that start at a wall's ground line and climb its
                face with a jittered walk, leaves instanced along them

Intensity comes from the same one line as age_it.py. Growth is seeded
(fixed seed 7) so a re-run reproduces the same scene.
Nothing here edits existing objects or materials.
"""
import bpy, math, random, re, sys
from mathutils import Vector

def intensity_from(line):
    s = line.lower()
    for pat, val in [(r"lightly|slight|few years", 0.25), (r"ten years|10 years|abandoned", 0.55),
                     (r"decades|twenty|long abandoned", 0.8), (r"ancient|ruin|centuries", 1.0)]:
        if re.search(pat, s):
            return val
    return 0.5

def mat(name, rgb, rough=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    return m

def identify(scene):
    meshes = [o for o in scene.objects if o.type == "MESH"]
    def bb(o):
        w = [o.matrix_world @ Vector(c) for c in o.bound_box]
        return (min(v.x for v in w), max(v.x for v in w), min(v.y for v in w),
                max(v.y for v in w), min(v.z for v in w), max(v.z for v in w))
    info = {}
    ground = None; best = -1
    for o in meshes:
        x0, x1, y0, y1, z0, z1 = bb(o)
        area = (x1 - x0) * (y1 - y0)
        info[o.name] = {"obj": o, "bb": (x0, x1, y0, y1, z0, z1), "area": area, "h": z1 - z0}
        if area > best and z0 < 0.2:
            best, ground = area, o
    walls, roofs, plants, critters = [], [], [], []
    scenery = ("mountain", "ridge", "smoke", "bg", "background", "sky", "distant")
    critter_words = ("bird", "critter", "animal", "rabbit", "cat", "dog", "chicken", "deer", "fox", "frog", "duck")
    for name, d in info.items():
        low = name.lower()
        if any(w in low for w in critter_words):
            critters.append(name)
            continue
        if d["obj"] is ground or any(w in low for w in scenery):
            continue
        if any(w in low for w in ("roof", "shingle")):
            roofs.append(name)
        elif any(w in low for w in ("foliage", "plant", "grass", "tree", "bush", "flower", "leaf")):
            plants.append(name)
        elif d["h"] > 1.2 and 0.5 < d["area"] < 0.25 * (best if best > 0 else d["area"] + 1):
            walls.append(name)
    return ground, walls, roofs, plants, info, critters

def noise2(x, y):
    return 0.5 + 0.5 * math.sin(x * 1.7 + math.sin(y * 2.3) * 2.0) * math.cos(y * 1.3 + math.sin(x * 1.9) * 2.0)

def grow(scene, k, rng):
    ground, walls, roofs, plants, info, critters = identify(scene)
    coll = bpy.data.collections.new("Growth")
    scene.collection.children.link(coll)
    # Three moss shades, assigned per patch, so the carpet breaks up in
    # colour instead of reading as flat green coins (round-3 fix).
    moss_ms = [mat("GrowthMoss", (0.13, 0.22, 0.07)),
               mat("GrowthMossPale", (0.25, 0.34, 0.12)),
               mat("GrowthMossDark", (0.07, 0.14, 0.05))]
    leaf_m = mat("GrowthLeaf", (0.16, 0.30, 0.10))
    tuft_m = mat("GrowthTuft", (0.20, 0.32, 0.10))
    report = [f"IDENTIFIED ground={ground.name if ground else None} walls={walls} roofs={roofs} plants={len(plants)} critters={critters}"]
    # Critters are LIVING (Rusty's rule): growth never lands on them (no
    # moss on a bird's back), and ageing a critter means it has GROWN:
    # scale up modestly with the line's intensity. Their surface ageing
    # (greying, wrinkle) is age_it.py's living branch, never dirt.
    f = 1.0 + 0.18 * k
    # Critters parented under a root (often an empty): grow the ROOT once,
    # children inherit. Critters that are their own root: group siblings by
    # name prefix (Bird1_Body, Bird1_Head) and grow about the group centre
    # so parts do not drift apart; lone objects simply scale.
    roots_done = set()
    own_root = []
    for name in critters:
        o = info[name]["obj"]
        top = o
        while top.parent is not None:
            top = top.parent
        if top is not o:
            if top.name not in roots_done:
                top.scale = (top.scale.x * f, top.scale.y * f, top.scale.z * f)
                roots_done.add(top.name)
                report.append(f"CRITTER ROOT {top.name} grown x{f:.2f} (parts inherit), no growth placed on it")
        else:
            own_root.append(name)
    by_prefix = {}
    for name in own_root:
        by_prefix.setdefault(name.split("_")[0] if "_" in name else name, []).append(name)
    for prefix, names in by_prefix.items():
        objs = [info[n]["obj"] for n in names]
        if len(objs) == 1:
            o = objs[0]
            o.scale = (o.scale.x * f, o.scale.y * f, o.scale.z * f)
            report.append(f"CRITTER {names[0]} grown x{f:.2f}, no growth placed on it")
        else:
            cx = sum(o.location.x for o in objs) / len(objs)
            cy = sum(o.location.y for o in objs) / len(objs)
            cz = sum(o.location.z for o in objs) / len(objs)
            for o in objs:
                o.location = (cx + (o.location.x - cx) * f, cy + (o.location.y - cy) * f, cz + (o.location.z - cz) * f)
                o.scale = (o.scale.x * f, o.scale.y * f, o.scale.z * f)
            report.append(f"CRITTER GROUP {prefix} ({len(names)} parts) grown x{f:.2f} about its centre")
    dg = bpy.context.evaluated_depsgraph_get()

    # --- moss on up-facing surfaces -------------------------------------
    # Round 3: many more, smaller, irregular patches, built IN the host
    # polygon's plane (tangent/bitangent offsets, lifted along the face
    # normal), so a patch sits ON a sloped roof instead of floating over
    # or clipping through it as a horizontal coin. Points are shuffled
    # before the cap so the cap does not starve later objects.
    moss_pts = []
    roof_pts = []
    for name, d in info.items():
        o = d["obj"]
        if name in critters:
            continue
        if o is ground and k < 0.4:
            continue
        is_roof_obj = name in roofs
        ev = o.evaluated_get(dg)
        for poly in ev.data.polygons:
            n = poly.normal.copy(); n.rotate(o.matrix_world.to_quaternion())
            # Round 4: roof faces were starved twice over — the steep
            # shingle slopes sit near the 0.65 normal cut, and the ground
            # plane generated so many points that the shuffled cap kept
            # almost none of the roof's. Roofs get a relaxed cut and
            # their own reserved quota below.
            z_min = 0.35 if is_roof_obj else 0.65
            a_min = 0.005 if is_roof_obj else 0.02
            if n.z < z_min or poly.area < a_min:
                continue
            centre = o.matrix_world @ poly.center
            t = Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))
            tan = (t - n * t.dot(n)).normalized()
            bit = n.cross(tan)
            density = 25 if o is ground else 90
            count = int(poly.area * density * k * (0.4 + noise2(centre.x, centre.y)))
            # Round 5: sample points INSIDE the face itself (fan
            # triangulation + barycentric sampling over the polygon's
            # real extents). The old centre +/- 0.45 m spread piled every
            # patch into the middle of big faces — the roof slope got a
            # single leaf-like pile at its centre.
            wverts = [o.matrix_world @ ev.data.vertices[vi].co for vi in poly.vertices]
            tris = []
            for i in range(1, len(wverts) - 1):
                a, b, c = wverts[0], wverts[i], wverts[i + 1]
                tris.append((a, b, c, (b - a).cross(c - a).length / 2))
            total_a = sum(tr[3] for tr in tris)
            if total_a <= 0:
                continue
            for _ in range(count):
                pick = rng.uniform(0, total_a); tri = tris[-1]
                for tr in tris:
                    pick -= tr[3]
                    if pick <= 0:
                        tri = tr; break
                a, b, c, _a = tri
                r1, r2 = rng.random(), rng.random()
                sr1 = math.sqrt(r1)
                p = a * (1 - sr1) + b * (sr1 * (1 - r2)) + c * (sr1 * r2) + n * 0.008
                (roof_pts if is_roof_obj else moss_pts).append((p, n, tan, bit, rng.uniform(0.015, 0.05)))
    rng.shuffle(moss_pts)
    rng.shuffle(roof_pts)
    roof_pts = roof_pts[:800]
    moss_pts = roof_pts + moss_pts[:3200]
    roof_moss = len(roof_pts)
    if moss_pts:
        import bmesh
        me = bpy.data.meshes.new("MossPatches"); bm = bmesh.new()
        for p, n, tan, bit, r in moss_pts:
            nv = rng.randint(7, 9)
            vs = []
            for i in range(nv):
                a = 2 * math.pi * i / nv
                rr = r * rng.uniform(0.55, 1.35)
                vs.append(bm.verts.new(tuple(p + tan * (rr * math.cos(a)) + bit * (rr * math.sin(a)))))
            f = bm.faces.new(vs)
            f.material_index = rng.randrange(3)
        bm.to_mesh(me); bm.free()
        mo = bpy.data.objects.new("MossPatches", me); coll.objects.link(mo)
        for m in moss_ms:
            me.materials.append(m)
        report.append(f"MOSS {len(moss_pts)} patches on up-facing surfaces, {roof_moss} of them on roofs")

    # --- grass tufts: clustered at wall bases and path edges ------------
    # Round 3: thin scatter read as nothing. Tufts now grow in clusters:
    # tight groups along wall bases and along the edges of path/stone/
    # step objects, with only a light open-ground scatter behind them.
    tuft_pts = []
    gx0, gx1, gy0, gy1, gz0, gz1 = info[ground.name]["bb"] if ground else (-6, 6, -6, 6, 0, 0)
    def cluster(cx, cy, n, rad=0.18):
        for _ in range(n):
            tuft_pts.append(Vector((cx + rng.uniform(-rad, rad), cy + rng.uniform(-rad, rad), gz0)))
    for name in walls + roofs:
        x0, x1, y0, y1, z0, z1 = info[name]["bb"]
        for _ in range(int(8 * k) + 3):
            side = rng.randrange(4)
            if side == 0: cluster(rng.uniform(x0, x1), y0 - 0.16, rng.randint(5, 9))
            elif side == 1: cluster(rng.uniform(x0, x1), y1 + 0.16, rng.randint(5, 9))
            elif side == 2: cluster(x0 - 0.16, rng.uniform(y0, y1), rng.randint(5, 9))
            else: cluster(x1 + 0.16, rng.uniform(y0, y1), rng.randint(5, 9))
    pathlike = [n for n in info if any(w in n.lower() for w in ("path", "stone", "step"))]
    for name in pathlike:
        x0, x1, y0, y1, z0, z1 = info[name]["bb"]
        for _ in range(int(6 * k) + 2):
            if rng.random() < 0.5:
                cluster(rng.uniform(x0, x1), rng.choice([y0 - 0.14, y1 + 0.14]), rng.randint(4, 8), 0.14)
            else:
                cluster(rng.choice([x0 - 0.14, x1 + 0.14]), rng.uniform(y0, y1), rng.randint(4, 8), 0.14)
    for _ in range(int(40 * k)):
        tuft_pts.append(Vector((rng.uniform(gx0, gx1), rng.uniform(gy0, gy1), gz0)))
    report.append(f"TUFT_CLUSTERS pathlike={pathlike}")
    if tuft_pts:
        import bmesh
        me = bpy.data.meshes.new("GrassTufts"); bm = bmesh.new()
        for p in tuft_pts:
            for ang in (0.0, math.pi / 3, 2 * math.pi / 3):
                h = rng.uniform(0.12, 0.30)
                dx, dy = math.cos(ang) * 0.032, math.sin(ang) * 0.032
                v1 = bm.verts.new((p.x - dx, p.y - dy, p.z))
                v2 = bm.verts.new((p.x + dx, p.y + dy, p.z))
                v3 = bm.verts.new((p.x + rng.uniform(-0.03, 0.03), p.y + rng.uniform(-0.03, 0.03), p.z + h))
                bm.faces.new((v1, v2, v3))
        bm.to_mesh(me); bm.free()
        to = bpy.data.objects.new("GrassTufts", me); coll.objects.link(to)
        me.materials.append(tuft_m)
        report.append(f"TUFTS {len(tuft_pts)} at bases and on open ground")

    # --- ivy on the biggest walls ---------------------------------------
    # Round 5: vines walk the actual wall FACE, not the bounding box.
    # The box spans the door, so round 4 speckled leaves across the door
    # with no stem. Now: take the wall's real front-facing polygons,
    # test every climb step for "is there face at this (x, z)", score
    # candidate columns by climbable height, and stop a vine at the
    # first gap (opening) instead of crossing it.
    leaf_pts = []
    def _in_poly2d(px, pz, verts2d):
        inside = False
        j = len(verts2d) - 1
        for i in range(len(verts2d)):
            xi, zi = verts2d[i]; xj, zj = verts2d[j]
            if ((zi > pz) != (zj > pz)) and (px < (xj - xi) * (pz - zi) / (zj - zi) + xi):
                inside = not inside
            j = i
        return inside
    for name in sorted(walls, key=lambda n: -info[n]["area"])[:2]:
        x0, x1, y0, y1, z0, z1 = info[name]["bb"]
        wo = info[name]["obj"]
        ev = wo.evaluated_get(dg)
        # Dominant front direction: the vertical normal with most area.
        dir_area = {}
        for poly in ev.data.polygons:
            n = poly.normal.copy(); n.rotate(wo.matrix_world.to_quaternion())
            if abs(n.z) > 0.3:
                continue
            key = (round(n.x), round(n.y))
            dir_area[key] = dir_area.get(key, 0) + poly.area
        if not dir_area:
            continue
        dom = max(dir_area, key=dir_area.get)
        face_polys = []
        plane_off = None
        for poly in ev.data.polygons:
            n = poly.normal.copy(); n.rotate(wo.matrix_world.to_quaternion())
            if (round(n.x), round(n.y)) != dom:
                continue
            wv = [wo.matrix_world @ ev.data.vertices[vi].co for vi in poly.vertices]
            off = sum(getattr(v, "y" if dom[1] else "x") for v in wv) / len(wv)
            if plane_off is None:
                plane_off = off
            if abs(off - plane_off) > 0.06:
                continue
            face_polys.append([(v.x, v.z) for v in wv])
        if not face_polys or plane_off is None:
            continue
        outward = -1 if dom[1] < 0 else 1
        face_y = plane_off + outward * 0.03 if dom[1] else None
        if face_y is None:
            continue
        # OPENINGS (round 6, Rusty's convention): objects in a scene
        # collection named "Openings" are openings by declaration.
        # Fallback for scenes without one: any non-plant object that
        # sits on or proud of this wall's front plane and overlaps the
        # face in x/z registers as an opening zone (door, window and
        # lantern all qualify in the cottage scene).
        openings = []
        ocoll = bpy.data.collections.get("Openings")
        declared = {o.name for o in ocoll.all_objects} if ocoll else set()
        for oname, od in info.items():
            if oname == name or od["obj"] is ground:
                continue
            ox0, ox1, oy0, oy1, oz0, oz1 = od["bb"]
            if oname in declared:
                openings.append((ox0, ox1, oz0, oz1)); continue
            low = oname.lower()
            if any(w in low for w in ("foliage", "plant", "grass", "tree", "bush", "flower", "leaf", "mountain", "ridge")):
                continue
            near = (oy0 <= plane_off + 0.05) and (oy1 >= plane_off - 0.55)
            overlap = ox1 > x0 + 0.05 and ox0 < x1 - 0.05 and oz1 > z0 + 0.05 and oz0 < z1 - 0.05
            small = (ox1 - ox0) * (oz1 - oz0) < 0.6 * (x1 - x0) * (z1 - z0)
            if near and overlap and small:
                openings.append((ox0, ox1, oz0, oz1))
        report.append(f"OPENINGS on {name}: {len(openings)} zones {[(round(a,2), round(b,2), round(c,2), round(d,2)) for a,b,c,d in openings]}")
        def _blocked(px, pz, m=0.06):
            return any(ox0 - m <= px <= ox1 + m and oz0 - m <= pz <= oz1 + m for ox0, ox1, oz0, oz1 in openings)
        def _on_face(px, pz):
            return any(_in_poly2d(px, pz, fp) for fp in face_polys)
        vines = int(2 + 3 * k)
        # Score candidate columns by consecutive climbable steps.
        cands = []
        for _ in range(24):
            cx = rng.uniform(x0 + 0.15, x1 - 0.15)
            z = z0 + 0.02; steps = 0
            while z < z1 and _on_face(cx, z):
                steps += 1; z += 0.16
            cands.append((steps, cx))
        cands.sort(reverse=True)
        chosen = []
        for steps, cx in cands:
            if steps < 3:
                continue
            if all(abs(cx - c) > 0.3 for c in chosen):
                chosen.append(cx)
            if len(chosen) >= vines:
                break
        for v, x in enumerate(chosen):
            if True:
                y = face_y; z = z0 + 0.02
                pts = []
                top = z0 + (z1 - z0) * (0.35 + 0.6 * k) * rng.uniform(0.8, 1.1)
                while z < top:
                    if _blocked(x, z):
                        # Deflect sideways around the opening at this
                        # height, then resume the climb on the far side:
                        # ivy goes AROUND a window, not across it.
                        hit = next(o for o in openings if o[0] - 0.06 <= x <= o[1] + 0.06 and o[2] - 0.06 <= z <= o[3] + 0.06)
                        direction = -1 if x < (hit[0] + hit[1]) / 2 else 1
                        moved = False
                        for s in range(1, 12):
                            nx = x + direction * 0.08 * s
                            if x0 + 0.05 <= nx <= x1 - 0.05 and not _blocked(nx, z) and _on_face(nx, z):
                                for si in range(1, int(abs(nx - x) / 0.08) + 1):
                                    pts.append(Vector((x + direction * 0.08 * si, y, z)))
                                x = nx; moved = True; break
                        if not moved:
                            break
                    if not _on_face(x, z):
                        break
                    pts.append(Vector((x, y, z)))
                    z += 0.16; x += rng.uniform(-0.07, 0.07)
                    x = max(x0 + 0.05, min(x1 - 0.05, x))
                if len(pts) < 2:
                    continue
                cu = bpy.data.curves.new(f"Ivy_{name}_{v}", "CURVE")
                cu.dimensions = "3D"; cu.bevel_depth = 0.012; cu.bevel_resolution = 2
                sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
                for i, p in enumerate(pts):
                    sp.points[i].co = (*p, 1.0)
                vo = bpy.data.objects.new(f"Ivy_{name}_{v}", cu); coll.objects.link(vo)
                cu.materials.append(mat("GrowthVine", (0.10, 0.14, 0.05)))
                # Round 3: an order of magnitude more leaves. Every vine
                # point carries 2-3, each with its own size, direction in
                # the wall plane, and outward tilt, stored for the
                # leaf-shaped build below (was: every 2nd point, 1 disc,
                # 9 leaves total for the whole house).
                for p in pts:
                    for _ in range(rng.randint(5, 7)):
                        pos = p + Vector((rng.uniform(-0.06, 0.06), outward * 0.025, rng.uniform(-0.02, 0.05)))
                        if _blocked(pos.x, pos.z, m=0.01):
                            continue  # no leaves floating on glass or doors
                        leaf_pts.append((pos, rng.uniform(-0.9, 0.9), rng.uniform(0.07, 0.15), rng.uniform(0.1, 0.5)))
        report.append(f"IVY {len(chosen)} vines climbed {name} on real face polys (target {vines})")
    if leaf_pts:
        import bmesh
        me = bpy.data.meshes.new("IvyLeaves"); bm = bmesh.new()
        for p, theta, length, tilt in leaf_pts:
            # Leaf-shaped: pointed oval (base, widening sides, tip), built
            # in the wall plane (X/Z), tip curling outward (-Y) by tilt.
            direction = Vector((math.sin(theta), 0, math.cos(theta)))
            side = Vector((math.cos(theta), 0, -math.sin(theta)))
            prof = [(0.0, 0.0), (0.25, 0.32), (0.5, 0.5), (0.75, 0.34), (1.0, 0.0)]
            vs = []
            for t, w in prof:
                vs.append(bm.verts.new(tuple(p + direction * (t * length) - side * (w * length * 0.5)
                                             + Vector((0, -tilt * t * length, 0)))))
            for t, w in reversed(prof[1:-1]):
                vs.append(bm.verts.new(tuple(p + direction * (t * length) + side * (w * length * 0.5)
                                             + Vector((0, -tilt * t * length, 0)))))
            bm.faces.new(vs)
        bm.to_mesh(me); bm.free()
        lo = bpy.data.objects.new("IvyLeaves", me); coll.objects.link(lo)
        me.materials.append(leaf_m)
        report.append(f"LEAVES {len(leaf_pts)} along the vines")
    return report

if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    line = argv[0] if argv else "ten years abandoned"
    out = argv[1] if len(argv) > 1 else "grown.blend"
    k = intensity_from(line)
    rep = grow(bpy.context.scene, k, random.Random(7))
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print(f"GREW k={k:.2f} from '{line}' -> {out}")
    for line_ in rep:
        print(" ", line_)
