# Segler-Figur in Blender: segmentiert passend zu den Gelenken im Spiel.
# Alle Maße in Spielkoordinaten des jeweiligen Gelenks (x = links des Seglers, y = oben, z = vorn).
# In Blender: X = x, Y = -z, Z = y.
import bpy, math, json, base64, sys
import numpy as np
from mathutils import Vector

ROLES = ["suit", "top", "vest", "skin", "helmet", "hair", "dark", "glove", "sole", "metal", "reflect", "lens"]

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def B(p): return (p[0], -p[2], p[1])

def new_obj(name, verts, faces, role, seg, smooth=True, sub=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([B(v) for v in verts], [], faces); me.update()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = smooth
    ob["role"] = role; ob["seg"] = seg
    if sub: m = ob.modifiers.new("s", 'SUBSURF'); m.levels = sub; m.render_levels = sub
    return ob

def loft(name, secs, role, seg, n=14, cap0=True, cap1=True, sub=0, power=2.0, grooves=None):
    """secs: Liste (y, rx, rz, cx, cz[, front]) – Superellipsen-Querschnitte entlang y.
    front: zusätzliche Wölbung nach vorn (Brust/Bauch)."""
    verts, faces = [], []
    for s in secs:
        y, rx, rz, cx, cz = s[:5]; fr = s[5] if len(s) > 5 else 0
        for k in range(n):
            a = 2 * math.pi * k / n
            c, sn = math.cos(a), math.sin(a)
            e = 2.0 / power
            x = rx * math.copysign(abs(c) ** e, c)
            z = rz * math.copysign(abs(sn) ** e, sn)
            if z > 0: z += fr * (abs(sn) ** 2)
            if grooves:
                gfac = grooves(y, a)
                x *= gfac; z *= gfac
            verts.append((cx + x, y, cz + z))
    m = len(secs)
    for i in range(m - 1):
        for k in range(n):
            a = i * n + k; b = i * n + (k + 1) % n
            faces.append((a, a + n, b + n, b))
    if cap0:
        c0 = len(verts); verts.append((secs[0][3], secs[0][0], secs[0][4]))
        for k in range(n): faces.append((c0, k, (k + 1) % n))
    if cap1:
        c1 = len(verts); verts.append((secs[-1][3], secs[-1][0], secs[-1][4])); o = (m - 1) * n
        for k in range(n): faces.append((c1, o + (k + 1) % n, o + k))
    return new_obj(name, verts, faces, role, seg, sub=sub)

def ell(name, c, r, role, seg, nu=16, nv=10, part=1.0, sub=0):
    """Ellipsoid (optional nur oberer Teil: part<1)."""
    verts, faces = [], []
    for j in range(nv + 1):
        th = math.pi * part * j / nv
        for k in range(nu):
            ph = 2 * math.pi * k / nu
            verts.append((c[0] + r[0] * math.sin(th) * math.cos(ph), c[1] + r[1] * math.cos(th), c[2] + r[2] * math.sin(th) * math.sin(ph)))
    for j in range(nv):
        for k in range(nu):
            a = j * nu + k; b = j * nu + (k + 1) % nu
            faces.append((a, b, b + nu, a + nu))
    if part < 1:
        cc = len(verts); verts.append((c[0], c[1] + r[1] * math.cos(math.pi * part), c[2])); o = nv * nu
        for k in range(nu): faces.append((cc, o + (k + 1) % nu, o + k))
    return new_obj(name, verts, faces, role, seg, sub=sub)

def boxo(name, size, c, role, seg, rot=(0, 0, 0), bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=B(c))
    ob = bpy.context.active_object; ob.name = name
    ob.scale = (size[0], size[2], size[1]); ob.rotation_euler = (rot[0], -rot[2], rot[1])
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if bevel: m = ob.modifiers.new("b", 'BEVEL'); m.width = bevel; m.segments = 2
    for p in ob.data.polygons: p.use_smooth = True
    ob["role"] = role; ob["seg"] = seg
    return ob

def tube(name, pts, r, role, seg, sides=8):
    verts, faces = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p); t = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        nx = t.cross(ref).normalized(); ny = nx.cross(t).normalized()
        rr = r[i] if isinstance(r, (list, tuple)) else r
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(tuple(p + (nx * math.cos(a) + ny * math.sin(a)) * rr))
    for i in range(n - 1):
        for k in range(sides):
            a = i * sides + k; b = i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    c0 = len(verts); verts.append(tuple(pts[0])); c1 = len(verts); verts.append(tuple(pts[-1]))
    for k in range(sides):
        faces.append((c0, (k + 1) % sides, k)); o = (n - 1) * sides; faces.append((c1, o + k, o + (k + 1) % sides))
    return new_obj(name, verts, faces, role, seg, sub=0)

def build():
    clear()
    # ---------- Becken (Gelenk "body": Hüfte) ----------
    loft("Becken", [(-0.11, 0.06, 0.05, 0, 0), (-0.09, 0.125, 0.095, 0, 0), (-0.03, 0.158, 0.11, 0, 0.005), (0.04, 0.152, 0.105, 0, 0.0), (0.10, 0.135, 0.095, 0, 0), (0.12, 0.09, 0.06, 0, 0)], "suit", "pelvis", power=2.3)
    # Trapezgurt mit Spreizbügel und Haken (nur Trapezsegler)
    loft("Gurt", [(-0.02, 0.168, 0.122, 0, 0.004), (0.06, 0.163, 0.118, 0, 0.004)], "dark", "harness", cap0=False, cap1=False, power=2.3, n=20)
    boxo("Spreizbuegel", (0.2, 0.03, 0.025), (0, 0.0, 0.13), "metal", "harness")
    tube("Haken", [(0, 0.0, 0.15), (0, 0.05, 0.17), (0, 0.075, 0.155), (0, 0.065, 0.14)], 0.009, "metal", "harness")
    for sx in (1, -1):
        tube("Beinschlaufe%d" % sx, [(sx * 0.07, -0.02, 0.12), (sx * 0.12, -0.10, 0.06), (sx * 0.1, -0.12, -0.05)], 0.018, "dark", "harness")
    # ---------- Oberkörper (Gelenk "spine") ----------
    def tor_sec(y):
        # Breite / Tiefe des Oberkörpers je Höhe (Taille -> Brust -> Schultern)
        rx = np.interp(y, [0.0, 0.12, 0.28, 0.40, 0.48, 0.55, 0.60], [0.13, 0.135, 0.16, 0.18, 0.19, 0.15, 0.07])
        rz = np.interp(y, [0.0, 0.12, 0.28, 0.40, 0.48, 0.55, 0.60], [0.095, 0.092, 0.10, 0.11, 0.105, 0.09, 0.06])
        fr = np.interp(y, [0.0, 0.2, 0.36, 0.48, 0.6], [0.0, 0.0, 0.018, 0.01, 0])
        cz = np.interp(y, [0.0, 0.3, 0.6], [0.0, 0.006, -0.01])
        return (y, float(rx), float(rz), 0.0, float(cz), float(fr))
    loft("Oberkoerper", [tor_sec(y) for y in np.linspace(-0.05, 0.62, 13)], "top", "spine", n=18, power=2.2)
    # Kragen der Segeljacke
    loft("Kragen", [(0.56, 0.075, 0.07, 0, -0.005), (0.62, 0.07, 0.065, 0, -0.005), (0.64, 0.072, 0.066, 0, -0.005)], "top", "spine", n=14, cap0=False, cap1=False, sub=1)
    # Schwimmweste: geschäumte Kammern als Querrippen
    def grooves(y, a):
        return 1.0 - 0.035 * (math.cos((y - 0.17) / 0.095 * 2 * math.pi) * 0.5 + 0.5) if math.sin(a) > -0.2 else 1.0
    vs = []
    for y in np.linspace(0.16, 0.545, 14):
        s = tor_sec(y); vs.append((y, s[1] + 0.028, s[2] + 0.03, 0, s[4], s[5] + 0.006))
    loft("Weste", vs, "vest", "spine", n=20, cap0=False, cap1=False, power=2.25, grooves=grooves)
    boxo("Reissverschluss", (0.014, 0.34, 0.012), (0, 0.355, 0.178), "dark", "spine")
    boxo("Tasche", (0.15, 0.08, 0.03), (0.0, 0.25, 0.168), "vest", "spine", bevel=0.008)
    boxo("Reflex1", (0.30, 0.018, 0.012), (0, 0.46, 0.165), "reflect", "spine")
    for sx in (1, -1):
        boxo("Schultergurt%d" % sx, (0.065, 0.03, 0.26), (sx * 0.105, 0.555, 0.0), "vest", "spine", bevel=0.008)
        boxo("Schnalle%d" % sx, (0.035, 0.03, 0.012), (sx * 0.19, 0.24, 0.12), "dark", "spine", rot=(0, sx * 0.9, 0))
        boxo("Seitengurt%d" % sx, (0.012, 0.03, 0.14), (sx * 0.2, 0.24, 0.05), "dark", "spine")
    # Hals
    loft("Hals", [(0.58, 0.05, 0.052, 0, 0.0), (0.70, 0.045, 0.048, 0, 0.005)], "skin", "spine", n=12)
    # ---------- Kopf (Gelenk "neck", 0.66 über der Taille) ----------
    ell("Schaedel", (0, 0.11, -0.005), (0.088, 0.112, 0.102), "skin", "head", 18, 12)
    ell("Kiefer", (0, 0.045, 0.03), (0.072, 0.06, 0.075), "skin", "head", 14, 8)
    tube("Nase", [(0, 0.1, 0.1), (0, 0.08, 0.112), (0, 0.07, 0.106)], [0.009, 0.012, 0.009], "skin", "head")
    for sx in (1, -1):
        ell("Ohr%d" % sx, (sx * 0.09, 0.1, -0.005), (0.012, 0.026, 0.02), "skin", "head", 8, 6)
    # Sportbrille (gebogen)
    pts = [(0.09 * math.sin(a), 0.108, 0.05 + 0.055 * math.cos(a)) for a in np.linspace(-1.35, 1.35, 13)]
    tube("Brille", pts, 0.019, "lens", "head", 6)
    tube("Buegel", [(0.088, 0.111, 0.03), (0.092, 0.115, -0.04)], 0.004, "dark", "head", 5)
    tube("Buegel2", [(-0.088, 0.111, 0.03), (-0.092, 0.115, -0.04)], 0.004, "dark", "head", 5)
    ell("Haar", (0, 0.105, -0.03), (0.094, 0.1, 0.09), "hair", "head", 14, 8, part=0.8)
    # Segelhelm mit Ohrschutz und Lüftungsschlitzen
    ell("Helmschale", (0, 0.12, -0.008), (0.118, 0.128, 0.13), "helmet", "helmet", 20, 12, part=0.52)
    for sx in (1, -1):
        ell("Ohrschutz%d" % sx, (sx * 0.102, 0.085, -0.01), (0.022, 0.05, 0.052), "helmet", "helmet", 10, 8)
    for i, a in enumerate([-0.5, 0, 0.5]):
        boxo("Lueftung%d" % i, (0.012, 0.006, 0.06), (0.11 * math.sin(a) * 0.4, 0.245, 0.02 + 0.02 * math.cos(a)), "dark", "helmet", rot=(0.3, a * 0.5, 0))
    tube("Kinnriemen", [(0.095, 0.07, 0.0), (0.06, 0.0, 0.03), (0, -0.015, 0.045), (-0.06, 0.0, 0.03), (-0.095, 0.07, 0.0)], 0.005, "dark", "helmet", 5)
    tube("Helmkante", [(0.118 * math.sin(a), 0.128, -0.008 + 0.13 * math.cos(a)) for a in np.linspace(-math.pi, math.pi, 25)], 0.007, "dark", "helmet", 6)
    # Kappe (Alternative zum Helm)
    ell("Kappe", (0, 0.13, -0.008), (0.104, 0.1, 0.108), "helmet", "cap", 18, 10, part=0.5)
    loft("Schirm", [(0.135, 0.085, 0.01, 0, 0.11), (0.137, 0.08, 0.008, 0, 0.12)], "helmet", "cap", n=16, power=2.0)
    # ---------- Arm links (Gelenk "sh"; rechts wird gespiegelt) ----------
    ell("Schulter", (0.0, 0.0, 0.0), (0.07, 0.066, 0.064), "top", "uarm", 12, 8)
    loft("Oberarm", [(0.0, 0.058, 0.056, 0, 0), (-0.06, 0.06, 0.055, 0.004, 0), (-0.14, 0.052, 0.05, 0, 0.003), (-0.24, 0.045, 0.044, 0, 0), (-0.29, 0.046, 0.045, 0, 0)], "top", "uarm", n=12)
    ell("Ellbogen", (0, 0, 0), (0.047, 0.05, 0.047), "top", "farm", 10, 8)
    loft("Unterarm", [(0.0, 0.045, 0.044, 0, 0), (-0.07, 0.049, 0.045, 0, 0.003), (-0.18, 0.041, 0.037, 0, 0), (-0.235, 0.036, 0.031, 0, 0)], "top", "farm", n=12)
    loft("Buendchen", [(-0.225, 0.04, 0.035, 0, 0), (-0.255, 0.039, 0.034, 0, 0)], "dark", "farm", n=12, cap0=False, cap1=False)
    # Handschuh: Handfläche mit gekrümmten Fingern (Greifhaltung) und Daumen
    loft("Handflaeche", [(0.0, 0.034, 0.028, 0, 0), (-0.04, 0.042, 0.02, 0, 0.004), (-0.085, 0.043, 0.017, 0, 0.006)], "glove", "hand", n=12, power=2.6)
    for i, fx in enumerate([0.03, 0.01, -0.01, -0.028]):
        ln = [0.085, 0.095, 0.09, 0.075][i]
        pts = [(fx, -0.08, 0.004), (fx, -0.08 - ln * 0.45, 0.018), (fx, -0.08 - ln * 0.7, 0.045), (fx, -0.08 - ln * 0.6, 0.065)]
        tube("Finger%d" % i, pts, 0.0095, "glove", "hand", 7)
    tube("Daumen", [(0.04, -0.03, 0.012), (0.05, -0.06, 0.035), (0.04, -0.08, 0.05)], 0.011, "glove", "hand", 7)
    # ---------- Bein links (Gelenk "th"; rechts gespiegelt) ----------
    loft("Oberschenkel", [(0.0, 0.085, 0.085, 0, 0), (-0.1, 0.09, 0.088, 0, 0.005), (-0.25, 0.075, 0.075, 0, 0.004), (-0.4, 0.06, 0.06, 0, 0), (-0.45, 0.058, 0.058, 0, 0)], "suit", "thigh", n=14)
    # Ausreitpolster hinten am Oberschenkel (gewölbte Platte)
    loft("Polster", [(-0.08, 0.075, 0.03, 0, -0.07), (-0.2, 0.085, 0.035, 0, -0.075), (-0.33, 0.07, 0.03, 0, -0.06)], "dark", "thigh", n=12, power=3.0)
    ell("Knie", (0, 0, 0.0), (0.06, 0.062, 0.064), "suit", "shin", 12, 8)
    boxo("Knieschutz", (0.085, 0.09, 0.03), (0, -0.02, 0.055), "dark", "shin", bevel=0.012)
    loft("Unterschenkel", [(0.0, 0.058, 0.06, 0, 0), (-0.1, 0.06, 0.064, 0, -0.006), (-0.25, 0.048, 0.05, 0, 0), (-0.36, 0.042, 0.045, 0, 0)], "suit", "shin", n=12)
    # Segelstiefel mit Sohle und Knöchelriemen
    loft("Stiefel", [(-0.33, 0.05, 0.055, 0, 0.0), (-0.42, 0.052, 0.07, 0, 0.03), (-0.48, 0.05, 0.13, 0, 0.065), (-0.5, 0.048, 0.135, 0, 0.07)], "dark", "shin", n=14, power=2.6)
    boxo("Sohle", (0.105, 0.025, 0.29), (0, -0.507, 0.065), "sole", "shin", bevel=0.01)
    loft("Riemen", [(-0.40, 0.056, 0.064, 0, 0.012), (-0.425, 0.057, 0.067, 0, 0.016)], "reflect", "shin", n=14, cap0=False, cap1=False)

ROLE_COL = {"suit": (0.08, 0.09, 0.11), "top": (0.1, 0.2, 0.4), "vest": (0.95, 0.7, 0.05), "skin": (0.75, 0.55, 0.42), "helmet": (0.95, 0.95, 0.95),
            "hair": (0.15, 0.09, 0.05), "dark": (0.03, 0.03, 0.035), "glove": (0.08, 0.08, 0.09), "sole": (0.85, 0.85, 0.85), "metal": (0.7, 0.72, 0.75),
            "reflect": (0.8, 0.8, 0.78), "lens": (0.02, 0.03, 0.06)}

def materials():
    mats = {}
    for r in ROLES:
        m = bpy.data.materials.new(r); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]; c = ROLE_COL[r]
        b.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1); b.inputs["Roughness"].default_value = 0.6
        if r in ("metal",): b.inputs["Metallic"].default_value = 1
        if r in ("helmet", "lens"): b.inputs["Roughness"].default_value = 0.15
        mats[r] = m
    for ob in bpy.data.objects:
        if ob.type != 'MESH': continue
        ob.data.materials.clear(); ob.data.materials.append(mats[ob["role"]])

# ---------- Export ins Spielformat (je Segment eigene Geometrie mit Rollen-Gruppen) ----------
def export(path):
    dg = bpy.context.evaluated_depsgraph_get()
    segs = {}
    for ob in bpy.data.objects:
        if ob.type != 'MESH': continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        M = ob.matrix_world; N3 = M.to_3x3().inverted().transposed(); cn = me.corner_normals
        role = ROLES.index(ob["role"]); rows = segs.setdefault(ob["seg"], {})
        for lt in me.loop_triangles:
            tri = []
            for li in lt.loops:
                p = M @ me.vertices[me.loops[li].vertex_index].co; n = (N3 @ cn[li].vector).normalized()
                tri.append((p.x, p.z, -p.y, n.x, n.z, -n.y))   # zurück in Spielkoordinaten
            rows.setdefault(role, []).append(tri)
        ev.to_mesh_clear()
    out = {}
    total = 0
    for seg, byrole in segs.items():
        rows = []; groups = []
        for r in sorted(byrole):
            s = len(rows)
            for t in byrole[r]: rows.extend(t)
            groups.append([s, len(rows) - s, r])
        A = np.array(rows)
        gid = np.repeat(np.arange(len(groups)), [g[1] for g in groups])
        key = np.concatenate([np.round(A, 4), gid[:, None]], 1)
        u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
        pos = A[first, :3].astype(np.float32); nrm = (np.clip(A[first, 3:6], -1, 1) * 127).round().astype(np.int8)
        b64 = lambda a: base64.b64encode(a.tobytes()).decode()
        out[seg] = {'pos': b64(pos), 'nrm': b64(nrm), 'idx': b64(inv.astype(np.uint16)), 'groups': groups}
        total += len(inv) // 3; print('  ', seg, len(inv) // 3)
    open(path, 'w').write('const CREWMODEL = ' + json.dumps({'roles': ROLES, 'segs': out}) + ';\n')
    print('segments', list(out), 'tris total', total, 'KB', len(json.dumps(out)) // 1024)

if __name__ == "__main__":
    build(); materials()
    bpy.ops.wm.save_as_mainfile(filepath="/tmp/crew/crew.blend")
    export("/tmp/crew/crew.js")
