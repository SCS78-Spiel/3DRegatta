# 470er-Jolle, prozedural in Blender modelliert.
# Koordinaten: X = Steuerbord, Y = vorne (Bug +Y), Z = oben, Wasserlinie Z = 0, Länge 4,70 m.
import bpy, bmesh, math
from mathutils import Vector, Matrix

L = 4.70
Y0 = L / 2  # Bug bei +Y0, Spiegel bei -Y0

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def spline(xs, ys, x):
    # Catmull-Rom durch Stützpunkte
    if x <= xs[0]: return ys[0]
    if x >= xs[-1]: return ys[-1]
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            t = (x - xs[i]) / (xs[i + 1] - xs[i])
            p0 = ys[max(0, i - 1)]; p1 = ys[i]; p2 = ys[i + 1]; p3 = ys[min(len(ys) - 1, i + 2)]
            return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)

TS = [0.0, 0.04, 0.12, 0.25, 0.40, 0.55, 0.70, 0.85, 1.0]
HB = [0.012, 0.16, 0.40, 0.64, 0.80, 0.84, 0.82, 0.75, 0.64]   # halbe Breite an der Deckskante
SH = [0.58, 0.56, 0.52, 0.48, 0.45, 0.43, 0.41, 0.39, 0.38]    # Höhe Deckskante über WL
KD = [-0.10, 0.01, 0.09, 0.15, 0.185, 0.18, 0.15, 0.10, 0.05]  # Kieltiefe unter WL
def hb(t): return max(0.004, spline(TS, HB, t))
def sh(t): return spline(TS, SH, t)
def kd(t): return spline(TS, KD, t)
def ycoord(t, hfrac):
    # leicht nach vorn fallender Steven: oben weiter vorn
    y = Y0 - L * t
    if t < 0.1: y += 0.10 * hfrac * (1 - t / 0.1)
    return y

def section(t, q):
    """Punkt der Außenhaut: q=0 Deckskante, q=1 Kiel (Mitte)."""
    a = 0.62 + 0.38 * min(1, t / 0.45)          # vorn V-förmiger, achtern runder
    b = 1.05 + 0.75 * min(1, max(0, (t - 0.2) / 0.6))  # achtern flacher Boden, festere Kimm
    ph = q * math.pi / 2
    w, s, d = hb(t), sh(t), kd(t)
    x = w * (math.cos(ph) ** a) * (1 + 0.02 * (1 - q))
    z = s - (s + d) * (math.sin(ph) ** b)
    hfrac = (z + d) / (s + d + 1e-6)
    return x, ycoord(t, hfrac), z

def mesh_obj(name, verts, faces, mat_index=0, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = smooth
        p.material_index = 0
    ob["mat"] = mat_index
    return ob

def hull():
    NT, NQ = 60, 14
    verts, faces = [], []
    idx = {}
    for i in range(NT + 1):
        t = (i / NT) ** 1.15  # mehr Stationen am Bug
        for side in (1, -1):
            for j in range(NQ + 1):
                if side == -1 and j == NQ: continue
                x, y, z = section(t, j / NQ)
                idx[(i, side, j)] = len(verts)
                verts.append((side * x, y, z))
    def vid(i, side, j):
        if j == NQ: return idx[(i, 1, NQ)]
        return idx[(i, side, j)]
    for i in range(NT):
        for side in (1, -1):
            for j in range(NQ):
                a, b, c, d = vid(i, side, j), vid(i + 1, side, j), vid(i + 1, side, j + 1), vid(i, side, j + 1)
                faces.append((a, b, c, d) if side == 1 else (a, d, c, b))
    # Spiegel (ebene Fläche, Fächer vom Kielpunkt)
    i = NT; k = vid(i, 1, NQ)
    tr = []
    for side in (1, -1):
        for j in range(NQ - 1):
            f = (k, vid(i, side, j + 1), vid(i, side, j)) if side == 1 else (k, vid(i, side, j), vid(i, side, j + 1))
            faces.append(f)
    faces.append((vid(i, 1, 0), vid(i, -1, 0), k))
    ob = mesh_obj("Rumpf", verts, faces, 0)
    return ob

def ribbon_tube(name, pts, r, mat, sides=10, closed=False):
    """Rohr entlang einer Punktliste (z. B. Scheuerleiste)."""
    verts, faces = [], []
    n = len(pts)
    for i, p in enumerate(pts):
        p = Vector(p)
        tng = (Vector(pts[min(n - 1, i + 1)]) - Vector(pts[max(0, i - 1)])).normalized()
        up = Vector((0, 0, 1))
        nx = tng.cross(up)
        if nx.length < 1e-4: nx = Vector((1, 0, 0))
        nx.normalize(); ny = nx.cross(tng).normalized()
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(tuple(p + (nx * math.cos(a) + ny * math.sin(a)) * r))
    for i in range(n - 1):
        for k in range(sides):
            a = i * sides + k; b = i * sides + (k + 1) % sides
            faces.append((a, b, b + sides, a + sides))
    # Enden schließen
    faces.append(tuple(range(sides))[::-1]); faces.append(tuple(range((n - 1) * sides, n * sides)))
    return mesh_obj(name, verts, faces, mat)

def box(name, size, loc, mat, bevel=0.01, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.active_object; ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        m = ob.modifiers.new("bev", 'BEVEL'); m.width = bevel; m.segments = 3; m.limit_method = 'ANGLE'
    ob["mat"] = mat
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def cyl(name, r, depth, loc, mat, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    ob = bpy.context.active_object; ob.name = name; ob["mat"] = mat
    for p in ob.data.polygons: p.use_smooth = True
    return ob

def foil(name, chord, span, thick, loc, mat, taper=0.7, rot=(0, 0, 0), sweep=0.0):
    """Tragflächen-Profil (NACA-ähnlich), Spannweite nach unten (-Z)."""
    NC, NS = 16, 8
    verts, faces = [], []
    for s in range(NS + 1):
        f = s / NS
        c = chord * (1 - (1 - taper) * f)
        zz = -span * f
        yoff = -sweep * f
        # Endkante leicht abrunden
        if s == NS: c *= 0.92
        for k in range(NC):
            u = k / NC * 2 * math.pi
            xc = 0.5 * (1 - math.cos(u))  # 0..1..0
            yt = 5 * thick * (0.2969 * math.sqrt(xc + 1e-9) - 0.126 * xc - 0.3516 * xc ** 2 + 0.2843 * xc ** 3 - 0.1036 * xc ** 4)
            side = 1 if u < math.pi else -1
            verts.append((side * yt * c, yoff - (xc - 0.3) * c, zz))
    for s in range(NS):
        for k in range(NC):
            a = s * NC + k; b = s * NC + (k + 1) % NC
            faces.append((a, b, b + NC, a + NC))
    faces.append(tuple(range(NS * NC, NS * NC + NC)))
    faces.append(tuple(range(NC))[::-1])
    ob = mesh_obj(name, verts, faces, mat)
    ob.location = loc; ob.rotation_euler = rot
    return ob

def subdiv(ob, levels=1):
    m = ob.modifiers.new("sub", 'SUBSURF'); m.levels = levels; m.render_levels = levels
    return ob

def build():
    clear()
    parts = []
    h = hull(); subdiv(h, 1); parts.append(h)
    # --- Deck: Vordeck mit Bucht, schmale Seitendecks, Seitentanks, Cockpitboden
    t_fd = 0.40
    NT, NX = 24, 10
    v, f = [], []
    for i in range(NT + 1):
        t = t_fd * i / NT
        w = hb(t) * 0.985
        for k in range(NX + 1):
            u = -1 + 2 * k / NX
            x = u * w
            z = sh(t) + 0.035 * (1 - u * u) * min(1, t / 0.08 + 0.2)
            v.append((x, ycoord(t, 1.0) - 0.004 * (1 - abs(u)), z))
    for i in range(NT):
        for k in range(NX):
            a = i * (NX + 1) + k
            f.append((a, a + NX + 1, a + NX + 2, a + 1))
    fd = mesh_obj("Vordeck", v, f, 1); subdiv(fd, 1); parts.append(fd)
    # Wellenbrecher-Kante am hinteren Vordeck
    pts = []
    for k in range(21):
        u = -1 + 2 * k / 20
        w = hb(t_fd) * 0.9
        pts.append((u * w, ycoord(t_fd, 1) + 0.0, sh(t_fd) + 0.035 * (1 - u * u) + 0.012))
    parts.append(ribbon_tube("Wellenbrecher", pts, 0.014, 6, 8))
    # Seitendecks + schräge Tankwände + Boden
    z_floor = 0.12
    NT2 = 40
    sd_w = 0.15
    for side in (1, -1):
        v, f = [], []
        for i in range(NT2 + 1):
            t = t_fd + (1 - t_fd) * i / NT2
            w = hb(t) * 0.985; y = ycoord(t, 1)
            xo = w; xi = w - sd_w
            xf = max(0.30, w - 0.36)      # Fußpunkt der Tankwand am Boden
            ring = [(xo, y, sh(t)), (xi, y, sh(t) - 0.005), (xi - 0.03, y, sh(t) - 0.05), (xf + 0.03, y, z_floor + 0.04), (xf, y, z_floor)]
            for p in ring: v.append((side * p[0], p[1], p[2]))
        R = 5
        for i in range(NT2):
            for k in range(R - 1):
                a = i * R + k
                q = (a, a + R, a + R + 1, a + 1)
                f.append(q if side == 1 else q[::-1])
        ob = mesh_obj("Seite%d" % side, v, f, 6)
        # Deckfläche (erste Quad-Reihe) bekommt Antirutsch
        ob["deckstrip"] = R - 1
        parts.append(ob)
    # Cockpitboden
    v, f = [], []
    NB = 30
    for i in range(NB + 1):
        t = t_fd + 0.015 + (1 - t_fd - 0.015) * i / NB
        xf = max(0.30, hb(t) * 0.985 - 0.36)
        y = ycoord(t, 1)
        for k in range(9):
            u = -1 + 2 * k / 8
            v.append((u * xf, y, z_floor + 0.012 * (1 - u * u)))
    for i in range(NB):
        for k in range(8):
            a = i * 9 + k
            f.append((a, a + 9, a + 10, a + 1)[::-1])
    parts.append(mesh_obj("Boden", v, f, 1))
    # Schott vorn (unter dem Vordeck) und Innenseite Spiegel
    tb = t_fd + 0.015; yb = ycoord(tb, 1)
    xs = max(0.30, hb(tb) - 0.36); w = hb(tb) * 0.985
    parts.append(mesh_obj("Schott", [(-xs, yb, z_floor), (xs, yb, z_floor), (w - 0.15, yb, sh(tb)), (-(w - 0.15), yb, sh(tb))], [(0, 1, 2, 3)], 6, False))
    w = hb(1) * 0.985; xs = max(0.30, w - 0.36); yt = ycoord(1, 1) + 0.012
    parts.append(mesh_obj("SpiegelInnen", [(-xs, yt, z_floor), (-(w - 0.15), yt, sh(1)), (w - 0.15, yt, sh(1)), (xs, yt, z_floor)], [(0, 1, 2, 3)], 6, False))
    # Scheuerleiste (Wulst an der Deckskante)
    for side in (1, -1):
        pts = []
        for i in range(61):
            t = (i / 60) ** 1.1
            pts.append((side * hb(t) * 1.0, ycoord(t, 1), sh(t) - 0.012))
        parts.append(ribbon_tube("Scheuerleiste%d" % side, pts, 0.018, 7, 8))
    # Schwertkasten mit Deckel
    parts.append(box("Schwertkasten", (0.07, 1.25, 0.30), (0, -0.05, z_floor + 0.15), 6, 0.02))
    parts.append(box("KastenDeckel", (0.10, 1.27, 0.025), (0, -0.05, z_floor + 0.31), 2, 0.008))
    # Ducht quer über dem Kasten (Vorschoter-Sitz / Großschot-Brücke)
    parts.append(box("Ducht", (2 * (hb(0.6) - 0.36) + 0.02, 0.22, 0.03), (0, ycoord(0.60, 1), 0.34), 6, 0.012))
    # Mastfuß, Mastring, Pütting, Vorstagbeschlag
    ym = 2.35 - 1.80
    parts.append(cyl("Mastfuss", 0.06, 0.04, (0, ym, sh(0.383) + 0.04), 3))
    for side in (1, -1):
        parts.append(box("Puetting%d" % side, (0.012, 0.05, 0.10), (side * (hb(0.42) + 0.005), ycoord(0.42, 1), sh(0.42) + 0.02), 3, 0.004))
    parts.append(box("Vorstag", (0.03, 0.06, 0.03), (0, Y0 - 0.06, sh(0.01) + 0.02), 3, 0.006))
    parts.append(cyl("Bugauge", 0.012, 0.05, (0, Y0 + 0.08, 0.15), 3, (math.pi / 2, 0, 0)))
    # Fockschienen und Klemmen auf den Seitentanks
    for side in (1, -1):
        xr = hb(0.52) - 0.22
        parts.append(box("Fockschiene%d" % side, (0.025, 0.45, 0.012), (side * xr, ycoord(0.52, 1), sh(0.52) - 0.07), 3, 0.003, (side * -0.25, 0, 0)))
        parts.append(box("Fockklemme%d" % side, (0.04, 0.06, 0.035), (side * (xr - 0.02), ycoord(0.62, 1), sh(0.62) - 0.09), 2, 0.008))
        parts.append(cyl("Fockblock%d" % side, 0.022, 0.03, (side * xr, ycoord(0.50, 1), sh(0.50) - 0.04), 2, (0, math.pi / 2, 0)))
    # Großschot-Traveller und Blöcke auf dem Kasten
    parts.append(box("Traveller", (0.5, 0.03, 0.02), (0, ycoord(0.62, 1), 0.37), 3, 0.004))
    parts.append(cyl("Grossschotblock", 0.035, 0.04, (0, ycoord(0.62, 1), 0.41), 2, (0, math.pi / 2, 0)))
    parts.append(cyl("Ratsche", 0.03, 0.035, (0, ycoord(0.52, 1), z_floor + 0.34), 2, (0, math.pi / 2, 0)))
    # Ausreitgurte (blau) vom Spiegel zur Ducht, beidseits des Kastens
    for side in (1, -1):
        for xo in (0.16, 0.28):
            pts = [(side * xo, ycoord(0.98, 1), z_floor + 0.05), (side * xo, ycoord(0.86, 1), z_floor + 0.11), (side * xo, ycoord(0.74, 1), z_floor + 0.13), (side * xo, ycoord(0.63, 1), z_floor + 0.06)]
            parts.append(ribbon_tube("Gurt%d_%d" % (side, int(xo * 100)), pts, 0.016, 4, 6))
    # Lenzklappen am Spiegel und Lenzer im Boden
    for side in (1, -1):
        parts.append(box("Lenzklappe%d" % side, (0.14, 0.01, 0.10), (side * 0.24, -Y0 - 0.006, 0.08), 2, 0.004))
        parts.append(box("Lenzer%d" % side, (0.08, 0.14, 0.012), (side * 0.18, ycoord(0.80, 1), z_floor + 0.012), 2, 0.004))
    # Schwert (abgesenkt) durch den Kastenschlitz
    cb = foil("Schwert", 0.36, 0.95, 0.10, (0, 0.20, -0.10), 5, taper=0.8)
    parts.append(cb)
    # Ruderanlage: Ruderkopf, Blatt, Pinne – eigene Gruppe (dreht sich)
    rud = []
    RP = (0, -Y0 - 0.05, 0.54)  # Drehpunkt (Pinnenansatz)
    rud.append(box("Ruderkopf", (0.06, 0.16, 0.30), (0, -Y0 - 0.10, 0.36), 2, 0.012))
    rud.append(foil("Ruderblatt", 0.24, 0.85, 0.10, (0, -Y0 - 0.12, 0.22), 5, taper=0.75, sweep=-0.05))
    t_pts = [(0, -Y0 - 0.06, 0.48), (0, -Y0 + 0.4, 0.56), (0, -Y0 + 1.05, 0.62)]
    rud.append(ribbon_tube("Pinne", t_pts, 0.02, 6, 10))
    for zz in (0.18, 0.34):
        parts.append(box("Ruderbeschlag%d" % int(zz * 100), (0.08, 0.03, 0.025), (0, -Y0 - 0.02, zz), 3, 0.004))
    return parts, rud, RP

# Materialien: 0 Rumpf, 1 Antirutsch, 2 schwarz, 3 Edelstahl, 4 Gurt, 5 Foil, 6 Innen-Gelcoat, 7 Scheuerleiste
MATS = [("hull", (0.92, 0.93, 0.94, 1), 0.15), ("deck", (0.80, 0.81, 0.80, 1), 0.7), ("dark", (0.03, 0.03, 0.035, 1), 0.35),
        ("metal", (0.75, 0.76, 0.78, 1), 0.2), ("strap", (0.05, 0.18, 0.55, 1), 0.8), ("foil", (0.93, 0.93, 0.92, 1), 0.25),
        ("inner", (0.90, 0.91, 0.91, 1), 0.3), ("rub", (0.15, 0.17, 0.2, 1), 0.5)]
def materials(objs):
    mats = []
    for name, col, rough in MATS:
        m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        m.use_nodes = True; bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = col; bsdf.inputs["Roughness"].default_value = rough
        if name == "metal": bsdf.inputs["Metallic"].default_value = 1.0
        mats.append(m)
    for ob in objs:
        ob.data.materials.clear()
        ob.data.materials.append(mats[ob["mat"]])
        if "deckstrip" in ob:
            ob.data.materials.append(mats[1]); R = ob["deckstrip"]
            for p in ob.data.polygons: p.material_index = 1 if p.index % R == 0 else 0
        else:
            for p in ob.data.polygons: p.material_index = 0

if __name__ == "__main__":
    import sys
    parts, rud, RP = build()
    materials(parts + rud)
    for o in rud: o["rudder"] = True
    bpy.context.scene["RP"] = RP
    bpy.ops.wm.save_as_mainfile(filepath="/tmp/m470/470.blend")
    print("parts", len(parts), "rudder", len(rud))
