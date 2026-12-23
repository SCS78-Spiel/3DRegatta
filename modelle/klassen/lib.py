# Gemeinsame Blender-Werkzeuge für die Bootsmodelle.
# Blender-Achsen: X = Steuerbord, Y = vorn (Bug +Y), Z = oben. Wasserlinie Z = 0.
import bpy, math, json, base64
import numpy as np
from mathutils import Vector

MATN = ["hull", "deck", "dark", "metal", "strap", "foil", "inner", "rub", "carbon", "net", "glass", "wood", "grey", "bag"]
MCOL = {"hull": (0.92, 0.93, 0.94), "deck": (0.8, 0.81, 0.8), "dark": (0.03, 0.03, 0.035), "metal": (0.75, 0.76, 0.78), "strap": (0.05, 0.18, 0.55),
        "foil": (0.93, 0.93, 0.92), "inner": (0.9, 0.91, 0.91), "rub": (0.15, 0.17, 0.2), "carbon": (0.06, 0.065, 0.075), "net": (0.12, 0.13, 0.15),
        "glass": (0.02, 0.04, 0.07), "wood": (0.55, 0.34, 0.16), "grey": (0.35, 0.37, 0.4), "bag": (0.95, 0.5, 0.08)}

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def spline(xs, ys, x):
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            p0 = ys[max(0, i - 1)]; p1 = ys[i]; p2 = ys[i + 1]; p3 = ys[min(len(ys) - 1, i + 2)]
            return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)

def mesh_obj(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = smooth
    ob["mat"] = MATN.index(mat)
    return ob

def subdiv(ob, levels=1):
    m = ob.modifiers.new("sub", 'SUBSURF'); m.levels = levels; m.render_levels = levels; return ob

class Hull:
    """Rumpfform aus Stütztabellen. t: 0 = Bug, 1 = Spiegel."""
    def __init__(self, L, TS, HB, SH, KD, style="round", rake=0.0, x0=0.0, chineH=0.3, flare=0.03, bowT=False, a=(0.62, 1.0), b=(1.05, 1.8)):
        self.L, self.TS, self.HBt, self.SHt, self.KDt = L, TS, HB, SH, KD
        self.style, self.rake, self.x0, self.chineH, self.flare, self.bowT, self.a, self.b = style, rake, x0, chineH, flare, bowT, a, b
    def hb(self, t): return max(0.004, spline(self.TS, self.HBt, t))
    def sh(self, t): return spline(self.TS, self.SHt, t)
    def kd(self, t): return spline(self.TS, self.KDt, t)
    def y(self, t, hfrac):
        y = self.L / 2 - self.L * t
        if t < 0.12: y += self.rake * hfrac * (1 - t / 0.12)
        return y
    def section(self, t, q):
        w, s, d = self.hb(t), self.sh(t), self.kd(t)
        if self.style == "chine":
            qc = 0.45; zc = s - (s + d) * (1 - self.chineH)
            if q <= qc:
                u = q / qc; x = w * (1 + self.flare * (1 - u)) * (1 - 0.04 * u); z = s - (s - zc) * u
            else:
                u = (q - qc) / (1 - qc); x = w * 0.96 * (1 - u) ** 0.75; z = zc - (zc + d) * (u ** 1.7)
        else:
            a = self.a[0] + (self.a[1] - self.a[0]) * min(1, t / 0.45)
            b = self.b[0] + (self.b[1] - self.b[0]) * min(1, max(0, (t - 0.2) / 0.6))
            ph = q * math.pi / 2
            x = w * (math.cos(ph) ** a) * (1 + self.flare * (1 - q))
            z = s - (s + d) * (math.sin(ph) ** b)
        hfrac = (z + d) / (s + d + 1e-6)
        return x, self.y(t, hfrac), z
    def build(self, name="Rumpf", NT=56, NQ=14, mat="hull", sub=1):
        verts, faces, idx = [], [], {}
        tl = [(i / NT) ** 1.12 for i in range(NT + 1)]
        for i, t in enumerate(tl):
            for side in (1, -1):
                for j in range(NQ + 1):
                    if side == -1 and j == NQ: continue
                    x, y, z = self.section(t, j / NQ)
                    idx[(i, side, j)] = len(verts); verts.append((self.x0 + side * x, y, z))
        def vid(i, side, j): return idx[(i, 1, NQ)] if j == NQ else idx[(i, side, j)]
        for i in range(NT):
            for side in (1, -1):
                for j in range(NQ):
                    q = (vid(i, side, j), vid(i + 1, side, j), vid(i + 1, side, j + 1), vid(i, side, j + 1))
                    faces.append(q if side == 1 else q[::-1])
        def cap(i, flip):
            k = vid(i, 1, NQ)
            for side in (1, -1):
                for j in range(NQ - 1):
                    f = (k, vid(i, side, j + 1), vid(i, side, j)) if side == 1 else (k, vid(i, side, j), vid(i, side, j + 1))
                    faces.append(f[::-1] if flip else f)
            f = (vid(i, 1, 0), vid(i, -1, 0), k); faces.append(f[::-1] if flip else f)
        cap(NT, False)
        if self.bowT: cap(0, True)
        ob = mesh_obj(name, verts, faces, mat)
        if sub: subdiv(ob, sub)
        ob["hull"] = True
        return ob
    def deck(self, name="Deck", t0=0.0, t1=1.0, camber=0.03, recesses=(), NT=40, NX=14, inset=0.985, mat="deck", lift=0.0, wall_mat="inner", floor_mat="deck"):
        """Gewölbtes Deck; recesses: (x0, x1, t0, t1, zBoden) – ausgesparte Wannen (Cockpit, Pods) mit Wänden und Boden."""
        Wm = max(self.hb(t) for t in np.linspace(t0, t1, 50)) * inset
        xs = sorted(set([round(v, 5) for v in np.linspace(-Wm, Wm, NX + 1)] + [round(r[k], 5) for r in recesses for k in (0, 1)]))
        ts = sorted(set([round(v, 5) for v in np.linspace(t0, t1, NT + 1)] + [round(r[k], 5) for r in recesses for k in (2, 3)]))
        def dz(x, t):
            w = self.hb(t) * inset; xc = max(-w, min(w, x))
            return self.x0 + xc, self.y(t, 1.0), self.sh(t) + lift + camber * (1 - (xc / w) ** 2)
        verts, faces = [], []
        for t in ts:
            for x in xs: verts.append(dz(x, t))
        nx = len(xs)
        for i in range(len(ts) - 1):
            for k in range(nx - 1):
                xc, tc = (xs[k] + xs[k + 1]) / 2, (ts[i] + ts[i + 1]) / 2
                if any(r[0] < xc < r[1] and r[2] < tc < r[3] for r in recesses): continue
                a = i * nx + k; faces.append((a, a + 1, a + nx + 1, a + nx))
        ob = mesh_obj(name, verts, faces, mat)
        outs = [ob]
        for n, (rx0, rx1, rt0, rt1, zf) in enumerate(recesses):
            wv, wf = [], []
            edges = []
            tt = [t for t in ts if rt0 <= t <= rt1]; xx = [x for x in xs if rx0 <= x <= rx1]
            edges.append([(rx0, t) for t in tt]); edges.append([(rx1, t) for t in tt][::-1])
            edges.append([(x, rt0) for x in xx][::-1]); edges.append([(x, rt1) for x in xx])
            for e in edges:
                for m in range(len(e) - 1):
                    p0 = dz(*e[m]); p1 = dz(*e[m + 1]); b0 = len(wv)
                    wv += [p0, p1, (p1[0], p1[1], zf), (p0[0], p0[1], zf)]; wf.append((b0, b0 + 1, b0 + 2, b0 + 3))
            outs.append(mesh_obj(name + "Wand%d" % n, wv, wf, wall_mat, False))
            c = [dz(rx0, rt0), dz(rx1, rt0), dz(rx1, rt1), dz(rx0, rt1)]
            outs.append(mesh_obj(name + "Boden%d" % n, [(p[0], p[1], zf) for p in c], [(0, 1, 2, 3)[::-1]], floor_mat, False))
        return outs

def tube(name, pts, r, mat, sides=10, caps=True):
    verts, faces = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p); tg = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        ref = Vector((0, 0, 1)) if abs(tg.z) < 0.9 else Vector((1, 0, 0))
        nx = tg.cross(ref).normalized(); ny = nx.cross(tg).normalized()
        rr = r[i] if isinstance(r, (list, tuple)) else r
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(tuple(p + (nx * math.cos(a) + ny * math.sin(a)) * rr))
    for i in range(n - 1):
        for k in range(sides):
            a = i * sides + k; b = i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    if caps:
        faces.append(tuple(range(sides))[::-1]); faces.append(tuple(range((n - 1) * sides, n * sides)))
    return mesh_obj(name, verts, faces, mat)

def box(name, size, loc, mat, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        m = ob.modifiers.new("bev", 'BEVEL'); m.width = bevel; m.segments = 3; m.limit_method = 'ANGLE'
    for p in ob.data.polygons: p.use_smooth = True
    ob["mat"] = MATN.index(mat); return ob

def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object; ob.name = name; ob["mat"] = MATN.index(mat)
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def ellipsoid(name, c, r, mat, nu=20, nv=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=nu, ring_count=nv, location=c)
    ob = bpy.context.active_object; ob.name = name; ob.scale = r
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    for p in ob.data.polygons: p.use_smooth = True
    ob["mat"] = MATN.index(mat); return ob

def foil(name, chord, span, thick, loc, mat, taper=0.7, rot=(0, 0, 0), sweep=0.0):
    NC, NS = 16, 8; verts, faces = [], []
    for s in range(NS + 1):
        f = s / NS; c = chord * (1 - (1 - taper) * f) * (0.92 if s == NS else 1)
        for k in range(NC):
            u = k / NC * 2 * math.pi; xc = 0.5 * (1 - math.cos(u))
            yt = 5 * thick * (0.2969 * math.sqrt(xc + 1e-9) - 0.126 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)
            side = 1 if u < math.pi else -1
            verts.append((side * yt * c, -sweep * f - (xc - 0.3) * c, -span * f))
    for s in range(NS):
        for k in range(NC):
            a = s * NC + k; b = s * NC + (k + 1) % NC; faces.append((a, b, b + NC, a + NC))
    faces.append(tuple(range(NS * NC, NS * NC + NC))); faces.append(tuple(range(NC))[::-1])
    ob = mesh_obj(name, verts, faces, mat); ob.location = loc; ob.rotation_euler = rot
    return ob

def net(name, x0, x1, y0, y1, z, mat="net"):
    return mesh_obj(name, [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 1, 2, 3)], mat, False)

def materials(objs):
    mats = []
    for name in MATN:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True; bsdf = m.node_tree.nodes.get("Principled BSDF"); c = MCOL[name]
        bsdf.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1)
        bsdf.inputs["Roughness"].default_value = 0.2 if name in ("hull", "foil", "glass", "metal") else 0.6
        if name == "metal": bsdf.inputs["Metallic"].default_value = 1.0
        mats.append(m)
    for ob in objs:
        ob.data.materials.clear(); ob.data.materials.append(mats[ob["mat"]])
        if "deckstrip" in ob:
            ob.data.materials.append(mats[1]); R = ob["deckstrip"]
            for p in ob.data.polygons: p.material_index = 1 if p.index % R == 0 else 0

def export(path, L, RP=None):
    """Spielformat: Blender (X, Y, Z) -> Spiel (x, y, z) = (X, Z, -Y). UV: Seitenprojektion je Blickrichtung."""
    dg = bpy.context.evaluated_depsgraph_get()
    def collect(objs, origin):
        tris = {k: [] for k in range(len(MATN))}
        for ob in objs:
            ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
            M = ob.matrix_world; N3 = M.to_3x3().inverted().transposed(); cn = me.corner_normals
            for lt in me.loop_triangles:
                mi = MATN.index(me.materials[lt.material_index].name.split('.')[0]) if me.materials else 0
                tri = []
                for li in lt.loops:
                    p = M @ me.vertices[me.loops[li].vertex_index].co; n = (N3 @ cn[li].vector).normalized()
                    tri.append((p.x - origin[0], p.y - origin[1], p.z - origin[2], n.x, n.y, n.z))
                tris[mi].append(tri)
            ev.to_mesh_clear()
        return tris
    def pack(tris, uvy):
        rows, groups = [], []
        for mi in range(len(MATN)):
            if not tris[mi]: continue
            s = len(rows)
            for t in tris[mi]: rows.extend(t)
            groups.append([s, len(rows) - s, mi])
        A = np.array(rows, dtype=np.float64)
        P = np.stack([A[:, 0], A[:, 2], -A[:, 1]], 1); Nn = np.stack([A[:, 3], A[:, 5], -A[:, 4]], 1)
        stb = Nn[:, 0] >= 0
        u = np.where(stb, (L / 2 - P[:, 2]) / L, (P[:, 2] + L / 2) / L)
        v = np.clip((P[:, 1] - uvy[0]) / (uvy[1] - uvy[0]), 0, 1) * 0.5 + stb * 0.5
        UV = np.stack([u, v], 1)
        gid = np.repeat(np.arange(len(groups)), [g[1] for g in groups])
        key = np.concatenate([np.round(P, 4), np.round(Nn, 2), np.round(UV, 4), gid[:, None]], 1)
        uq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        b64 = lambda a: base64.b64encode(a.tobytes()).decode()
        idx = inv.astype(np.uint32 if len(uq) > 65535 else np.uint16)
        return {'pos': b64(P[first].astype(np.float32)), 'nrm': b64((np.clip(Nn[first], -1, 1) * 127).round().astype(np.int8)), 'uv': b64(UV[first].astype(np.float32)),
                'idx': b64(idx), 'i32': bool(idx.dtype == np.uint32), 'n': int(len(uq)), 'groups': groups}
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    stat = [o for o in meshes if not o.get('rudder')]; rud = [o for o in meshes if o.get('rudder')]
    hulls = [o for o in meshes if o.get('hull')]
    zs = []
    wl = 0.0
    for h in hulls:
        me = h.evaluated_get(dg).to_mesh()
        for vtx in me.vertices: zs.append(vtx.co.z)
        x0 = h.get('x0', 0.0)
        for e in me.edges:
            a = me.vertices[e.vertices[0]].co; b = me.vertices[e.vertices[1]].co
            if (a.z > 0) != (b.z > 0):
                f = a.z / (a.z - b.z); wl = max(wl, abs(a.x + (b.x - a.x) * f - x0))
    uvy = [min(zs), max(zs)]
    S = pack(collect(stat, (0, 0, 0)), uvy)
    data = {'static': S, 'mats': MATN, 'rig': {'wlHalf': wl, 'uvY': uvy}}
    if rud:
        data['rudder'] = pack(collect(rud, RP), uvy); data['rig']['rudPivot'] = [RP[0], RP[2], -RP[1]]
    open(path, 'w').write(json.dumps(data))
    print(path, 'verts', S['n'], 'tris', sum(g[1] for g in S['groups']) // 3, 'wl', round(wl, 3), 'uvY', [round(v, 2) for v in uvy], 'KB', len(json.dumps(data)) // 1024)

def render(path_prefix, views, L, water=True, res=(900, 560)):
    import sys
    sc = bpy.context.scene
    if water:
        bpy.ops.mesh.primitive_plane_add(size=max(40, L * 6), location=(0, 0, 0)); w = bpy.context.active_object
        wm = bpy.data.materials.new("water"); wm.use_nodes = True; bb = wm.node_tree.nodes["Principled BSDF"]
        bb.inputs["Base Color"].default_value = (0.02, 0.12, 0.18, 1); bb.inputs["Roughness"].default_value = 0.1
        w.data.materials.append(wm)
    world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.7, 0.9, 1)
    bpy.ops.object.light_add(type='SUN', location=(3, 4, 6)); s = bpy.context.active_object; s.data.energy = 3.5
    s.rotation_euler = (math.radians(40), math.radians(20), math.radians(130))
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 20; sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    cd = bpy.data.cameras.new("c"); cd.lens = 40; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
    for name, (pos, tgt) in views.items():
        cam.location = pos; d = Vector(tgt) - Vector(pos); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = f"{path_prefix}_{name}.png"; bpy.ops.render.render(write_still=True)
